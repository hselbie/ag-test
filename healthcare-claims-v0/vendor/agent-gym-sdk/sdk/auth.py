"""Client-side OIDC authentication provider for ADK and LangChain remote agents.

Resolves Google-signed OIDC identity tokens bound to a mandatory Cloud Run
target audience across explicit environment variables, service-account
impersonation, the GCP Compute Metadata Server, local gcloud CLI credentials,
and cross-cloud Workload Identity Federation (WIF).
"""

from __future__ import annotations

import base64
import http.client
import inspect
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings

_METADATA_IDENTITY_URL = (
    "http://metadata.google.internal/computeMetadata/v1/instance/"
    "service-accounts/default/identity"
)
_METADATA_HEADERS = {"Metadata-Flavor": "Google"}
_CLOUD_PLATFORM_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
_AGENT_IDENTITY_CERT_PATH = (
    "/var/run/secrets/workload-spiffe-credentials/certificates.pem"
)

_TOKEN_CACHE_LOCK = threading.Lock()
# Maps (target_audience, service_account) -> (token, exp_timestamp - 300).
_TOKEN_CACHE: dict[tuple[str, str], tuple[str, float]] = {}
# Maps (target_audience, service_account) -> Event for single-flight refresh.
_IN_FLIGHT_REFRESHES: dict[tuple[str, str], threading.Event] = {}

ENV_TOKEN_VARS = (
    "AGENT_GYM_AUTH_TOKEN",
    "ADJUDICATION_AUTH_TOKEN",
    "IDENTITY_TOKEN",
    "KNOWLEDGE_SERVICE_AUTH_TOKEN",
)
ENV_IMPERSONATE_SA_VARS = (
    "AGENT_GYM_IMPERSONATE_SERVICE_ACCOUNT",
    "AGENT_GYM_IMPERSONATE_SA",
    "IMPERSONATE_SERVICE_ACCOUNT",
)
# Backward-compatible aliases for internal callers across the stack.
_ENV_TOKEN_VARS = ENV_TOKEN_VARS
_ENV_IMPERSONATE_SA_VARS = ENV_IMPERSONATE_SA_VARS


def _resolve_env_token() -> str | None:
  """Returns an explicit bearer token from the environment if configured."""
  primary = ENV_TOKEN_VARS[0]
  for idx, var_name in enumerate(ENV_TOKEN_VARS):
    val = os.getenv(var_name)
    if val and val.strip():
      if idx > 0:
        warnings.warn(
            f"Environment variable '{var_name}' is deprecated; use"
            f" '{primary}' instead.",
            DeprecationWarning,
            stacklevel=3,
        )
      return val.strip()
  return None


def _resolve_impersonate_sa(sa: str | None = None) -> str | None:
  """Resolves the target service account email from argument or environment."""
  if sa and str(sa).strip():
    return str(sa).strip()
  primary = ENV_IMPERSONATE_SA_VARS[0]
  for idx, var_name in enumerate(ENV_IMPERSONATE_SA_VARS):
    val = os.getenv(var_name)
    if val and val.strip():
      if idx > 0:
        warnings.warn(
            f"Environment variable '{var_name}' is deprecated; use"
            f" '{primary}' instead.",
            DeprecationWarning,
            stacklevel=3,
        )
      return val.strip()
  return None


def _decode_jwt_claims(token: str) -> dict[str, object]:
  """Decodes a JWT payload without verifying signatures, or returns {}."""
  parts = token.split(".") if token else []
  if len(parts) >= 2 and parts[1].strip():
    b64 = parts[1].strip()
    padded = b64 + ("=" * (-len(b64) % 4))
    try:
      claims = json.loads(
          base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
      )
      if isinstance(claims, dict):
        return claims
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
      pass
  return {}


def _extract_jwt_exp(token: str, default_exp: float) -> float:
  """Extracts the numeric 'exp' claim from a JWT payload, or default_exp."""
  claims = _decode_jwt_claims(token)
  exp_val = claims.get("exp")
  if isinstance(exp_val, (int, float)) and not isinstance(exp_val, bool):
    return float(exp_val)
  return default_exp


def _is_certificate_bound_jwt(token: str) -> bool:
  """True when the JWT carries an RFC 8705 certificate-binding `cnf` claim."""
  cnf = _decode_jwt_claims(token).get("cnf")
  return isinstance(cnf, dict) and bool(cnf)


def _has_agent_identity_runtime() -> bool:
  """True when running inside a runtime with Google Cloud Agent Identity."""
  if os.getenv("AGENT_GYM_USE_AGENT_IDENTITY", "").strip().lower() in (
      "1",
      "true",
      "yes",
  ):
    return True
  if os.getenv("SPIFFE_ENDPOINT_SOCKET", "").strip():
    return True
  return os.path.isfile(_AGENT_IDENTITY_CERT_PATH)


def _is_gcp_managed_runtime() -> bool:
  """True when running on Cloud Run or Vertex AI Agent Runtime."""
  return any(
      os.getenv(var, "").strip()
      for var in ("K_SERVICE", "CLOUD_RUN_JOB", "GOOGLE_CLOUD_AGENT_ENGINE_ID")
  )


def _fetch_google_auth_id_token_with_error(
    target_audience: str,
    *,
    bind_id_token: bool = False,
) -> tuple[str | None, Exception | None]:
  """Mints an OIDC ID token via google-auth (supports Agent Identity)."""
  try:
    # pylint: disable=g-import-not-at-top
    from google.auth.transport import requests as google_auth_requests
    from google.oauth2 import id_token as google_id_token
    # pylint: enable=g-import-not-at-top

    req = google_auth_requests.Request()
    params = inspect.signature(google_id_token.fetch_id_token).parameters
    accepts_bind = "bind_id_token" in params or any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
    )
    if accepts_bind:
      try:
        token = google_id_token.fetch_id_token(
            req, target_audience, bind_id_token=bind_id_token
        )
      except TypeError as exc:
        if "bind_id_token" not in str(exc):
          raise
        token = google_id_token.fetch_id_token(req, target_audience)
    else:
      token = google_id_token.fetch_id_token(req, target_audience)
    if isinstance(token, str) and token.strip():
      return token.strip(), None
    return None, None
  except Exception as exc:  # pylint: disable=broad-exception-caught
    return None, exc


def clear_token_cache() -> None:
  """Clears the module-level OIDC token cache and in-flight refresh state."""
  with _TOKEN_CACHE_LOCK:
    _TOKEN_CACHE.clear()
    _IN_FLIGHT_REFRESHES.clear()


def _fetch_metadata_server_token_with_error(
    target_audience: str, timeout: float = 1.5
) -> tuple[str | None, Exception | None]:
  """Queries the GCP Compute Metadata Server and returns (token, error)."""
  encoded_aud = urllib.parse.quote(target_audience, safe="")
  url = f"{_METADATA_IDENTITY_URL}?audience={encoded_aud}&format=full"
  req = urllib.request.Request(url, headers=_METADATA_HEADERS, method="GET")
  try:
    with urllib.request.urlopen(req, timeout=timeout) as resp:
      if resp.status == 200:
        token = resp.read().decode("utf-8").strip()
        if token:
          return token, None
  except (
      OSError,
      urllib.error.URLError,
      http.client.HTTPException,
      ValueError,
  ) as exc:
    return None, exc
  return None, None


def _fetch_metadata_server_token(
    target_audience: str, timeout: float = 1.5
) -> str | None:
  """Queries the GCP Compute Metadata Server for an audience-bound token."""
  token, _ = _fetch_metadata_server_token_with_error(
      target_audience, timeout=timeout
  )
  return token


def _fetch_gcloud_cli_token_with_error(
    target_audience: str, impersonate_service_account: str | None = None
) -> tuple[str | None, Exception | None]:
  """Acquires an OIDC token via gcloud CLI and returns (token, last_error)."""
  sa = _resolve_impersonate_sa(impersonate_service_account)
  cmd = ["gcloud", "auth", "print-identity-token"]
  if sa:
    cmd.extend([f"--impersonate-service-account={sa}", "--include-email"])
  if target_audience:
    cmd.append(f"--audiences={target_audience}")
  last_error: Exception | None = None
  for candidate_cmd in (
      (cmd,) if sa or not target_audience else (cmd, cmd[:3])
  ):
    try:
      out = (
          subprocess.check_output(
              candidate_cmd, stderr=subprocess.DEVNULL, timeout=10.0
          )
          .decode("utf-8")
          .strip()
      )
      if out:
        return out, None
    except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as exc:
      last_error = exc
  return None, last_error


def _fetch_gcloud_cli_token(
    target_audience: str, impersonate_service_account: str | None = None
) -> str | None:
  """Acquires an OIDC token via gcloud CLI with optional SA impersonation."""
  token, _ = _fetch_gcloud_cli_token_with_error(
      target_audience,
      impersonate_service_account=impersonate_service_account,
  )
  return token


def get_oidc_identity_token(
    target_audience: str | None = None,
    impersonate_service_account: str | None = None,
    *,
    audience: str | None = None,
) -> str:
  """Acquires an OIDC identity token bound to the mandatory target_audience.

  Args:
    target_audience: Canonical URL of the target Cloud Run service.
    impersonate_service_account: Optional service account email to impersonate.
    audience: Keyword-only alias for target_audience.

  Returns:
    A stripped OIDC JWT identity token string.

  Raises:
    ValueError: If neither target_audience nor audience is a non-empty string.
    RuntimeError: If targeting a local HTTP URL without an environment token or
      if all configured credential sources fail.
  """
  aud = target_audience if target_audience is not None else audience
  if not aud or not isinstance(aud, str) or not aud.strip():
    raise ValueError(
        "target_audience is mandatory for Cloud Run OIDC authentication."
    )
  clean_aud = aud.strip().rstrip("/")

  if not (
      impersonate_service_account and str(impersonate_service_account).strip()
  ):
    env_token = _resolve_env_token()
    if env_token:
      return env_token

  sa_override = _resolve_impersonate_sa(impersonate_service_account)
  if not sa_override and clean_aud.startswith(
      ("http://localhost", "http://127.0.0.1")
  ):
    raise RuntimeError(
        "OIDC identity token is not available for local HTTP audience"
        f" '{clean_aud}' without an environment token."
    )

  last_error: Exception | None = None
  if sa_override:
    cli_token, cli_err = _fetch_gcloud_cli_token_with_error(
        clean_aud, impersonate_service_account=sa_override
    )
    if cli_token:
      return cli_token
    last_error = cli_err
  else:
    want_bound = ".mtls.run.app" in clean_aud
    ga_err: Exception | None = None
    tried_google_auth = False
    if _has_agent_identity_runtime():
      tried_google_auth = True
      ga_token, ga_err = _fetch_google_auth_id_token_with_error(
          clean_aud, bind_id_token=want_bound
      )
      if ga_token:
        return ga_token

    meta_token, meta_err = _fetch_metadata_server_token_with_error(clean_aud)
    if meta_token:
      if want_bound or not _is_certificate_bound_jwt(meta_token):
        return meta_token
      if not tried_google_auth:
        tried_google_auth = True
        ga_token, ga_err = _fetch_google_auth_id_token_with_error(
            clean_aud, bind_id_token=False
        )
        if ga_token:
          return ga_token
      return meta_token

    if not tried_google_auth and _is_gcp_managed_runtime():
      ga_token, ga_err = _fetch_google_auth_id_token_with_error(
          clean_aud, bind_id_token=want_bound
      )
      if ga_token:
        return ga_token

    cli_token, cli_err = _fetch_gcloud_cli_token_with_error(
        clean_aud, impersonate_service_account=None
    )
    if cli_token:
      return cli_token
    last_error = cli_err or meta_err or ga_err

  if last_error is not None:
    raise RuntimeError(
        f"Failed to acquire OIDC identity token for audience '{clean_aud}'."
    ) from last_error
  raise RuntimeError(
      f"Failed to acquire OIDC identity token for audience '{clean_aud}'."
  )


def _extract_sa_from_wif_file(credentials_path: str) -> str | None:
  """Reads service_account_impersonation_url from a WIF JSON config file."""
  try:
    with open(str(credentials_path).strip(), "r", encoding="utf-8") as f:
      cred_cfg = json.load(f)
    if isinstance(cred_cfg, dict):
      imp_url = cred_cfg.get("service_account_impersonation_url", "")
      if isinstance(imp_url, str) and imp_url:
        match = re.search(r"serviceAccounts/([^/:]+):generate", imp_url)
        if match:
          return urllib.parse.unquote(match.group(1))
  except (OSError, ValueError, TypeError):
    pass
  return None


def get_federated_oidc_token(
    credentials_path: str,
    target_audience: str,
    target_service_account: str | None = None,
) -> str:
  """Exchanges cross-cloud WIF external credentials for an OIDC ID token.

  Args:
    credentials_path: Path to the Google Cloud WIF external_account JSON file.
    target_audience: Canonical URL of the target Cloud Run service.
    target_service_account: Optional GCP service account email to impersonate.

  Returns:
    A Google-signed OIDC ID token string bound to target_audience.

  Raises:
    ValueError: If credentials_path, target_audience, or target service account
      cannot be resolved.
    RuntimeError: If the WIF token exchange returns an empty token.
  """
  if not credentials_path or not str(credentials_path).strip():
    raise ValueError("credentials_path is mandatory for WIF.")
  if not target_audience or not str(target_audience).strip():
    raise ValueError("target_audience is mandatory for WIF.")
  clean_aud = str(target_audience).strip().rstrip("/")

  # pylint: disable=g-import-not-at-top
  import google.auth
  from google.auth import impersonated_credentials
  from google.auth.transport import requests as google_auth_requests
  # pylint: enable=g-import-not-at-top

  creds, _ = google.auth.load_credentials_from_file(
      str(credentials_path).strip()
  )
  cred_cls = impersonated_credentials.Credentials
  is_imp = isinstance(creds, cred_cls) if isinstance(cred_cls, type) else False

  if not is_imp:
    sa_email = (
        _resolve_impersonate_sa(target_service_account)
        or getattr(creds, "service_account_email", None)
        or _extract_sa_from_wif_file(credentials_path)
    )
    if not sa_email:
      raise ValueError(
          "target_service_account is required for external_account credentials."
      )
    impersonated_creds = impersonated_credentials.Credentials(
        source_credentials=creds,
        target_principal=sa_email,
        target_scopes=[_CLOUD_PLATFORM_SCOPE],
    )
  else:
    impersonated_creds = creds

  id_token_creds = impersonated_credentials.IDTokenCredentials(
      target_credentials=impersonated_creds,
      target_audience=clean_aud,
      include_email=True,
  )
  id_token_creds.refresh(google_auth_requests.Request())
  token = getattr(id_token_creds, "token", None)
  if not token or not str(token).strip():
    raise RuntimeError(
        f"Failed to mint federated OIDC ID token for audience '{clean_aud}'."
    )
  return str(token).strip()


class AgentIdentityAuthProvider:
  """Thread-safe OIDC token provider with per-(audience, SA) caching."""

  def __init__(
      self,
      target_audience: str,
      impersonate_service_account: str | None = None,
      cache_ttl_seconds: float = 3600.0,
      refresh_window_seconds: float = 300.0,
  ) -> None:
    """Initializes the provider for a target audience and service account.

    Args:
      target_audience: Canonical HTTPS URL of the target service.
      impersonate_service_account: Optional service account to impersonate.
      cache_ttl_seconds: Default cache TTL in seconds when token lacks 'exp'.
      refresh_window_seconds: Seconds before 'exp' at which to refresh token.

    Raises:
      ValueError: If target_audience is empty or whitespace.
    """
    if (
        not target_audience
        or not isinstance(target_audience, str)
        or not target_audience.strip()
    ):
      raise ValueError(
          "target_audience is mandatory for AgentIdentityAuthProvider."
      )
    self.target_audience = target_audience.strip().rstrip("/")
    self.impersonate_service_account = (
        impersonate_service_account.strip()
        if impersonate_service_account
        and str(impersonate_service_account).strip()
        else None
    )
    self.cache_ttl_seconds = float(cache_ttl_seconds)
    self.refresh_window_seconds = float(refresh_window_seconds)
    self._cached_token: str | None = None
    self._refresh_at: float = 0.0

  def _cache_key(self) -> tuple[str, str]:
    return (
        self.target_audience,
        _resolve_impersonate_sa(self.impersonate_service_account) or "",
    )

  def get_token(self, force_refresh: bool = False) -> str:
    """Returns a cached OIDC token or fetches a fresh one within 300s of expiry.

    Uses per-(target_audience, service_account) single-flight synchronization so
    the global cache lock is held only for sub-millisecond dict operations and
    never across network or subprocess I/O.

    Args:
      force_refresh: If True, bypasses the cached entry and fetches a new token.

    Returns:
      A valid OIDC bearer token string.
    """
    if not self.impersonate_service_account and not force_refresh:
      env_token = _resolve_env_token()
      if env_token:
        return env_token

    now = time.time()
    key = self._cache_key()

    with _TOKEN_CACHE_LOCK:
      if not force_refresh:
        cached_entry = _TOKEN_CACHE.get(key)
        if (
            cached_entry is not None
            and cached_entry[0]
            and now < cached_entry[1]
        ):
          self._cached_token, self._refresh_at = cached_entry
          return cached_entry[0]

      inflight_event = _IN_FLIGHT_REFRESHES.get(key)
      if inflight_event is None:
        inflight_event = threading.Event()
        _IN_FLIGHT_REFRESHES[key] = inflight_event
        is_leader = True
      else:
        is_leader = False

    if not is_leader:
      inflight_event.wait(timeout=15.0)
      with _TOKEN_CACHE_LOCK:
        cached_entry = _TOKEN_CACHE.get(key)
        if cached_entry is not None and cached_entry[0]:
          self._cached_token, self._refresh_at = cached_entry
          return cached_entry[0]

    try:
      token = get_oidc_identity_token(
          target_audience=self.target_audience,
          impersonate_service_account=self.impersonate_service_account,
      )
      exp_ts = _extract_jwt_exp(token, default_exp=now + self.cache_ttl_seconds)
      refresh_at = exp_ts - self.refresh_window_seconds
      with _TOKEN_CACHE_LOCK:
        _TOKEN_CACHE[key] = (token, refresh_at)
        self._cached_token, self._refresh_at = token, refresh_at
      return token
    finally:
      if is_leader:
        with _TOKEN_CACHE_LOCK:
          if _IN_FLIGHT_REFRESHES.get(key) is inflight_event:
            _IN_FLIGHT_REFRESHES.pop(key, None)
        inflight_event.set()

  def get_headers(
      self, extra_headers: dict[str, str] | None = None
  ) -> dict[str, str]:
    """Constructs HTTP headers with a single Authorization: Bearer <token>.

    Args:
      extra_headers: Optional additional HTTP headers to merge.

    Returns:
      A dictionary of HTTP request headers.
    """
    headers = {
        "Authorization": f"Bearer {self.get_token()}",
        "Content-Type": "application/json",
    }
    if extra_headers:
      headers.update(extra_headers)
    return headers


def get_cached_oidc_token(
    target_audience: str,
    impersonate_service_account: str | None = None,
    force_refresh: bool = False,
) -> str:
  """Acquires a cached OIDC token from the per-(audience, SA) cache.

  Args:
    target_audience: Canonical URL of the target Cloud Run service.
    impersonate_service_account: Optional service account email to impersonate.
    force_refresh: If True, forces a fresh token lookup.

  Returns:
    A valid OIDC bearer token string.
  """
  return AgentIdentityAuthProvider(
      target_audience=target_audience,
      impersonate_service_account=impersonate_service_account,
  ).get_token(force_refresh=force_refresh)


def create_adk_agent_headers(
    target_audience: str, impersonate_service_account: str | None = None
) -> dict[str, str]:
  """Generates authenticated HTTP headers for Google ADK remote agents.

  Args:
    target_audience: Canonical URL of the target Cloud Run service.
    impersonate_service_account: Optional ADK service account email override.

  Returns:
    Headers dictionary containing Authorization and X-Agent-Framework.
  """
  sa = impersonate_service_account or os.getenv("ADK_AGENT_SA")
  return AgentIdentityAuthProvider(
      target_audience=target_audience, impersonate_service_account=sa
  ).get_headers({"X-Agent-Framework": "google-adk"})


def create_langchain_agent_headers(
    target_audience: str, impersonate_service_account: str | None = None
) -> dict[str, str]:
  """Generates authenticated HTTP headers for LangChain remote agents.

  Args:
    target_audience: Canonical URL of the target Cloud Run service.
    impersonate_service_account: Optional LangChain service account override.

  Returns:
    Headers dictionary containing Authorization and X-Agent-Framework.
  """
  sa = impersonate_service_account or os.getenv("LANGCHAIN_AGENT_SA")
  return AgentIdentityAuthProvider(
      target_audience=target_audience, impersonate_service_account=sa
  ).get_headers({"X-Agent-Framework": "langchain"})


def get_id_token_headers(
    target_audience: str,
    auth_token: str | None = None,
    impersonate_service_account: str | None = None,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, str]:
  """Returns HTTP headers with a single Authorization: Bearer <token>.

  Args:
    target_audience: Canonical URL of the target Cloud Run service.
    auth_token: Optional pre-fetched OIDC bearer token.
    impersonate_service_account: Optional service account email to impersonate.
    extra_headers: Optional additional HTTP headers to merge.

  Returns:
    A dictionary of HTTP request headers.
  """
  if auth_token and str(auth_token).strip():
    headers = {
        "Authorization": f"Bearer {str(auth_token).strip()}",
        "Content-Type": "application/json",
    }
    if extra_headers:
      headers.update(extra_headers)
    return headers
  return AgentIdentityAuthProvider(
      target_audience=target_audience,
      impersonate_service_account=impersonate_service_account,
  ).get_headers(extra_headers)
