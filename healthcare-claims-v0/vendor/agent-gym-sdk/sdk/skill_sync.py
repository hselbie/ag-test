"""Framework-agnostic Agent Gym skill loader, ETag hot-reloader, and tool summary helper.

Zero ADK or LangChain dependencies: any Python agent framework (LangChain,
LangGraph, plain google-genai, custom loops) can load the bundled escalation
skill + live-refreshed learned rules and report its available tools for
capability-aware SME coaching.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Dict, Iterable, List, Optional
import urllib.error
from urllib.parse import urlparse
import urllib.request

from sdk.auth import AgentIdentityAuthProvider

logger = logging.getLogger("agent_gym.skill_sync")

_BUNDLED_ESCALATION_SKILL_PATH = (
    Path(__file__).resolve().parent
    / "skills"
    / "agent-gym-escalation"
    / "SKILL.md"
)
_RULES_SKILL_ENDPOINT_PATH = "/rules/skill.md"
_DEFAULT_REFRESH_TTL_SECONDS = 30.0
_DEFAULT_REFRESH_TIMEOUT_SECONDS = 5.0
_RULE_COUNT_WARNING_THRESHOLD = 30
_MAX_AVAILABLE_TOOLS = 40
_MAX_TOOL_DESCRIPTION_CHARS = 240
_MAX_TOOL_PARAMS = 20


def _is_localhost_url(url: str) -> bool:
  parsed = urlparse(url)
  return parsed.hostname in {"localhost", "127.0.0.1", "::1"}


def _count_rules(content: str) -> int:
  return len(re.findall(r"(?m)^##\s+", content))


def _load_local_rules(rules_dir: Optional[str | Path]) -> tuple[str, int]:
  if rules_dir is None:
    return "", 0
  path = Path(rules_dir)
  skill_file = path if path.is_file() else path / "SKILL.md"
  if not skill_file.is_file():
    return "", 0
  content = skill_file.read_text(encoding="utf-8").strip()
  return content, _count_rules(content)


def _resolve_refresh_ttl(refresh_ttl_seconds: Optional[float]) -> float:
  if refresh_ttl_seconds is not None:
    return max(0.0, float(refresh_ttl_seconds))
  raw = os.getenv("AGENT_GYM_RULES_REFRESH_TTL_SECONDS", "").strip()
  if not raw:
    return _DEFAULT_REFRESH_TTL_SECONDS
  try:
    return max(0.0, float(raw))
  except ValueError:
    return _DEFAULT_REFRESH_TTL_SECONDS


def summarize_available_tools(
    tools: Iterable[Any],
    *,
    exclude_names: Iterable[str] = ("escalate_to_agent_gym",),
) -> List[Dict[str, Any]]:
  """Normalizes LangChain tools, callables, or dicts into `available_tools` metadata."""
  excluded = {str(n).strip() for n in exclude_names if str(n).strip()}
  summaries: List[Dict[str, Any]] = []
  for tool in tools:
    if len(summaries) >= _MAX_AVAILABLE_TOOLS:
      break
    if isinstance(tool, dict):
      name = str(tool.get("name", "")).strip()
      desc = str(tool.get("description", "")).strip()
      params = [str(p) for p in tool.get("parameters") or []][:_MAX_TOOL_PARAMS]
    else:
      name = str(
          getattr(tool, "name", None) or getattr(tool, "__name__", "")
      ).strip()
      desc = str(
          getattr(tool, "description", None) or getattr(tool, "__doc__", "")
      ).strip()
      params = []
      args_schema = getattr(tool, "args_schema", None)
      if args_schema is not None:
        model_fields = getattr(args_schema, "model_fields", None)
        if isinstance(model_fields, dict):
          params = [
              str(k) for k in list(model_fields.keys())[:_MAX_TOOL_PARAMS]
          ]
        elif isinstance(args_schema, dict):
          props = args_schema.get("properties")
          if isinstance(props, dict):
            params = [str(k) for k in list(props.keys())[:_MAX_TOOL_PARAMS]]

    if not name or name in excluded:
      continue
    desc = " ".join(desc.split())
    if len(desc) > _MAX_TOOL_DESCRIPTION_CHARS:
      desc = desc[: _MAX_TOOL_DESCRIPTION_CHARS - 3].rstrip() + "..."
    entry: Dict[str, Any] = {"name": name}
    if desc:
      entry["description"] = desc
    if params:
      entry["parameters"] = params
    summaries.append(entry)
  return summaries


class SkillSyncClient:
  """Loads Agent Gym escalation + learned-rules skills with ETag hot-reload."""

  def __init__(
      self,
      *,
      rules_dir: Optional[str | Path] = None,
      gym_url: Optional[str] = None,
      refresh_ttl_seconds: Optional[float] = None,
      auth_provider: Optional[AgentIdentityAuthProvider] = None,
      enable_auth: Optional[bool] = None,
      refresh_timeout_seconds: float = _DEFAULT_REFRESH_TIMEOUT_SECONDS,
      escalation_skill_path: Optional[str | Path] = None,
  ) -> None:
    skill_path = (
        Path(escalation_skill_path)
        if escalation_skill_path is not None
        else _BUNDLED_ESCALATION_SKILL_PATH
    )
    if not skill_path.is_file():
      raise FileNotFoundError(
          f"Escalation skill file not found at {skill_path}"
      )

    self._escalation_skill = skill_path.read_text(encoding="utf-8").strip()
    self._learned_rules_block, self._rule_count = _load_local_rules(rules_dir)

    clean_gym_url = str(gym_url or "").strip().rstrip("/")
    self._rules_endpoint_url: Optional[str] = (
        f"{clean_gym_url}{_RULES_SKILL_ENDPOINT_PATH}"
        if clean_gym_url
        else None
    )
    self._refresh_ttl_seconds = _resolve_refresh_ttl(refresh_ttl_seconds)
    self._refresh_timeout_seconds = max(0.5, float(refresh_timeout_seconds))
    self._auth_provider: Optional[AgentIdentityAuthProvider] = None
    if self._rules_endpoint_url:
      should_auth = (
          enable_auth
          if enable_auth is not None
          else (
              auth_provider is not None or not _is_localhost_url(clean_gym_url)
          )
      )
      if should_auth:
        self._auth_provider = auth_provider or AgentIdentityAuthProvider(
            target_audience=clean_gym_url
        )

    self._refresh_lock = threading.Lock()
    self._rules_etag: Optional[str] = None
    self._last_refresh_check = 0.0
    self._has_refreshed_once = False

  @property
  def escalation_skill(self) -> str:
    return self._escalation_skill

  @property
  def learned_rules_block(self) -> str:
    return self._learned_rules_block

  @property
  def rule_count(self) -> int:
    return self._rule_count

  @property
  def rules_etag(self) -> Optional[str]:
    return self._rules_etag

  def _needs_remote_refresh(self) -> bool:
    if not self._rules_endpoint_url:
      return False
    if self._refresh_ttl_seconds <= 0.0 and self._has_refreshed_once:
      return False
    if not self._has_refreshed_once:
      return True
    return (
        time.monotonic() - self._last_refresh_check
    ) >= self._refresh_ttl_seconds

  def refresh_rules(self, *, force: bool = False) -> bool:
    """Fetches `{gym_url}/rules/skill.md` with ETag and updates cached rules."""
    if not self._rules_endpoint_url:
      return False
    with self._refresh_lock:
      now = time.monotonic()
      if (
          not force
          and self._has_refreshed_once
          and (
              self._refresh_ttl_seconds <= 0.0
              or (now - self._last_refresh_check) < self._refresh_ttl_seconds
          )
      ):
        return False

      headers: Dict[str, str] = {"Accept": "text/markdown, text/plain"}
      if self._rules_etag:
        headers["If-None-Match"] = self._rules_etag
      if self._auth_provider is not None:
        try:
          auth_headers = self._auth_provider.get_headers()
          if "Authorization" in auth_headers:
            headers["Authorization"] = auth_headers["Authorization"]
        except Exception as exc:  # pylint: disable=broad-exception-caught
          logger.warning(
              "SkillSyncClient failed minting OIDC token (keeping cached"
              " rules): %s",
              exc,
          )
          self._last_refresh_check = time.monotonic()
          self._has_refreshed_once = True
          return False

      req = urllib.request.Request(
          self._rules_endpoint_url, headers=headers, method="GET"
      )
      try:
        with urllib.request.urlopen(
            req, timeout=self._refresh_timeout_seconds
        ) as resp:
          raw_body = resp.read().decode("utf-8").strip()
          new_etag = (
              resp.headers.get("ETag") or resp.headers.get("etag") or ""
          ).strip() or None
      except urllib.error.HTTPError as exc:
        self._last_refresh_check = time.monotonic()
        self._has_refreshed_once = True
        if exc.code in (304, 404):
          return False
        logger.warning(
            "SkillSyncClient rules refresh failed with HTTP %s (keeping cached"
            " rules).",
            exc.code,
        )
        return False
      except Exception as exc:  # pylint: disable=broad-exception-caught
        self._last_refresh_check = time.monotonic()
        self._has_refreshed_once = True
        logger.warning(
            "SkillSyncClient rules refresh failed (keeping cached rules): %s",
            exc,
        )
        return False

      self._last_refresh_check = time.monotonic()
      self._has_refreshed_once = True
      changed = raw_body != self._learned_rules_block
      if new_etag is not None:
        self._rules_etag = new_etag
      if changed:
        new_count = _count_rules(raw_body)
        if new_count > _RULE_COUNT_WARNING_THRESHOLD:
          logger.warning(
              "SkillSyncClient loaded %d rules (> %d threshold).",
              new_count,
              _RULE_COUNT_WARNING_THRESHOLD,
          )
        self._learned_rules_block = raw_body
        self._rule_count = new_count
      return changed

  def compose_system_prompt(
      self, base_instruction: str, *, auto_refresh: bool = True
  ) -> str:
    """Combines an untouched base prompt with escalation + learned-rules skills."""
    if auto_refresh and self._needs_remote_refresh():
      self.refresh_rules()
    parts = [base_instruction.strip(), self._escalation_skill]
    if self._learned_rules_block:
      parts.append(self._learned_rules_block)
    return "\n\n".join(p for p in parts if p)
