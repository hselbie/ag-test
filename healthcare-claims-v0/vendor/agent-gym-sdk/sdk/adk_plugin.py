"""ADK plugin and MCP toolset helper for attaching Agent Gym Phase 0 to ADK agents.

This module is intentionally NOT re-exported from `sdk/__init__.py` so non-ADK
callers of the SDK do not import `google-adk`.
"""

import asyncio
from collections.abc import Mapping, Sequence
import logging
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, List, Optional
import urllib.error
from urllib.parse import urlparse
import urllib.request

from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams
from google.adk.tools.tool_context import ToolContext
from sdk.auth import AgentIdentityAuthProvider

logger = logging.getLogger("agent_gym.adk_plugin")

_BUNDLED_ESCALATION_SKILL_PATH = (
    Path(__file__).resolve().parent
    / "skills"
    / "agent-gym-escalation"
    / "SKILL.md"
)
_ESCALATE_TOOL_NAME = "escalate_to_agent_gym"
_TOOL_EVIDENCE_STATE_KEY = "_agent_gym_tool_evidence"
_AVAILABLE_TOOLS_STATE_KEY = "_agent_gym_available_tools"
_MAX_EVIDENCE_ITEMS = 10
_MAX_AVAILABLE_TOOLS = 40
_MAX_TOOL_DESCRIPTION_CHARS = 240
_MAX_TOOL_PARAMS = 20
_RULE_COUNT_WARNING_THRESHOLD = 30
_DEFAULT_REFRESH_TTL_SECONDS = 30.0
_DEFAULT_REFRESH_TIMEOUT_SECONDS = 5.0
_RULES_SKILL_ENDPOINT_PATH = "/rules/skill.md"


def _is_localhost_url(url: str) -> bool:
  parsed = urlparse(url)
  return parsed.hostname in {"localhost", "127.0.0.1", "::1"}


def _extract_user_text(user_content: Any) -> str:
  """Extracts plain text from an ADK Content-like object."""
  if user_content is None:
    return ""
  parts = getattr(user_content, "parts", None)
  if not parts:
    return str(user_content).strip() if isinstance(user_content, str) else ""
  texts: List[str] = []
  for part in parts:
    text = getattr(part, "text", None)
    if text:
      texts.append(str(text))
  return "\n".join(texts).strip()


def _extract_tool_parameters(tool: Any) -> List[str]:
  """Extracts parameter names from an ADK BaseTool declaration, if available."""
  decl_fn = getattr(tool, "_get_declaration", None)
  if not callable(decl_fn):
    return []
  try:
    decl = decl_fn()
  except Exception:  # pylint: disable=broad-exception-caught
    return []
  if decl is None:
    return []

  schema = getattr(decl, "parameters_json_schema", None)
  if isinstance(schema, Mapping):
    props = schema.get("properties")
    if isinstance(props, Mapping):
      return [str(k) for k in list(props.keys())[:_MAX_TOOL_PARAMS]]

  params = getattr(decl, "parameters", None)
  props = getattr(params, "properties", None) if params is not None else None
  if isinstance(props, Mapping):
    return [str(k) for k in list(props.keys())[:_MAX_TOOL_PARAMS]]
  return []


def _extract_available_tools(llm_request: Any) -> List[Dict[str, Any]]:
  """Summarizes non-escalation tools declared on an ADK LlmRequest."""
  tools_dict = getattr(llm_request, "tools_dict", None)
  if not isinstance(tools_dict, Mapping):
    return []

  summaries: List[Dict[str, Any]] = []
  for key, tool in tools_dict.items():
    tool_name = str(getattr(tool, "name", None) or key or "").strip()
    if not tool_name or tool_name == _ESCALATE_TOOL_NAME:
      continue
    raw_desc = str(getattr(tool, "description", "") or "").strip()
    desc = " ".join(raw_desc.split())[:_MAX_TOOL_DESCRIPTION_CHARS]
    params = _extract_tool_parameters(tool)
    entry: Dict[str, Any] = {"name": tool_name}
    if desc:
      entry["description"] = desc
    if params:
      entry["parameters"] = params
    summaries.append(entry)
    if len(summaries) >= _MAX_AVAILABLE_TOOLS:
      break
  return summaries


_RULE_HEADING_RE = re.compile(r"^##\s+Rule:\s+\S+", re.MULTILINE)


def _count_and_warn_rules(content: str, source_label: str) -> int:
  """Counts `## Rule:` headings and logs Phase 0 advisory warning above 30."""
  rule_count = len(_RULE_HEADING_RE.findall(content))
  if rule_count > _RULE_COUNT_WARNING_THRESHOLD:
    logger.warning(
        "AgentGymPlugin loaded %d learned rules from %s (exceeds Phase 0"
        " advisory ceiling of %d rules).",
        rule_count,
        source_label,
        _RULE_COUNT_WARNING_THRESHOLD,
    )
  return rule_count


def _load_learned_rules_block(rules_dir: Path) -> tuple[str, int]:
  """Reads `<rules_dir>/SKILL.md` (or direct file path) and counts rules."""
  skill_file = rules_dir if rules_dir.is_file() else rules_dir / "SKILL.md"
  if not skill_file.is_file():
    return "", 0

  content = skill_file.read_text(encoding="utf-8").strip()
  rule_count = _count_and_warn_rules(content, str(skill_file))
  return content, rule_count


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


class AgentGymPlugin(BasePlugin):
  """Loads escalation + learned-rules skills on every ADK model turn.

  Always caches the local `<rules_dir>/SKILL.md` as cold-start and outage
  fallback. When `gym_url` is supplied, checks `{gym_url}/rules/skill.md` with
  conditional `If-None-Match` on `refresh_ttl_seconds` so merged GitHub rule PRs
  take effect without restarting or redeploying the agent.
  """

  def __init__(
      self,
      rules_dir: str | Path,
      target_agents: Optional[Sequence[str]] = None,
      *,
      agent_name: Optional[str] = None,
      gym_url: Optional[str] = None,
      refresh_ttl_seconds: Optional[float] = None,
      auth_provider: Optional[AgentIdentityAuthProvider] = None,
      enable_auth: Optional[bool] = None,
      refresh_timeout_seconds: float = _DEFAULT_REFRESH_TIMEOUT_SECONDS,
      name: str = "agent_gym",
      escalation_skill_path: Optional[str | Path] = None,
  ) -> None:
    super().__init__(name=name)
    self._rules_dir = Path(rules_dir)
    scoped_names: List[str] = []
    if agent_name is not None and str(agent_name).strip():
      scoped_names.append(str(agent_name).strip())
    if target_agents:
      scoped_names.extend(
          str(a).strip() for a in target_agents if str(a).strip()
      )
    self._target_agents: Optional[frozenset[str]] = (
        frozenset(scoped_names) if scoped_names else None
    )

    skill_path = (
        Path(escalation_skill_path)
        if escalation_skill_path is not None
        else _BUNDLED_ESCALATION_SKILL_PATH
    )
    if not skill_path.is_file():
      raise FileNotFoundError(
          f"Escalation skill file not found at {skill_path}"
      )

    # Read local fallback once at startup for deterministic prefix caching and
    # outage resilience when remote hot-reload is disabled or unreachable.
    self._escalation_skill = skill_path.read_text(encoding="utf-8").strip()
    self._learned_rules_block, self._rule_count = _load_learned_rules_block(
        self._rules_dir
    )

    clean_gym_url = str(gym_url or "").strip().rstrip("/")
    self._rules_endpoint_url: Optional[str] = (
        f"{clean_gym_url}{_RULES_SKILL_ENDPOINT_PATH}"
        if clean_gym_url
        else None
    )
    self._refresh_ttl_seconds: float = _resolve_refresh_ttl(refresh_ttl_seconds)
    self._refresh_timeout_seconds: float = max(
        0.5, float(refresh_timeout_seconds)
    )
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
    self._last_refresh_check: float = 0.0
    self._has_refreshed_once: bool = False

  @property
  def rule_count(self) -> int:
    return self._rule_count

  @property
  def escalation_skill(self) -> str:
    return self._escalation_skill

  @property
  def learned_rules_block(self) -> str:
    return self._learned_rules_block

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
    """Checks `{gym_url}/rules/skill.md` via ETag and hot-swaps rules on 200.

    Returns `True` when `_learned_rules_block` changed in memory. Any network,
    timeout, 404, or auth error is logged and ignored so the agent keeps running
    with its last-known-good local or previously synced rules.
    """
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
              "AgentGymPlugin failed minting OIDC token for rules refresh"
              " (keeping cached rules): %s",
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
        if exc.code == 304:
          return False
        if exc.code == 404:
          logger.debug(
              "AgentGymPlugin remote rules not found at %s (404); keeping"
              " local fallback rules.",
              self._rules_endpoint_url,
          )
          return False
        logger.warning(
            "AgentGymPlugin rules refresh failed with HTTP %s from %s"
            " (keeping cached rules).",
            exc.code,
            self._rules_endpoint_url,
        )
        return False
      except Exception as exc:  # pylint: disable=broad-exception-caught
        self._last_refresh_check = time.monotonic()
        self._has_refreshed_once = True
        logger.warning(
            "AgentGymPlugin rules refresh failed from %s (keeping cached"
            " rules): %s",
            self._rules_endpoint_url,
            exc,
        )
        return False

      self._last_refresh_check = time.monotonic()
      self._has_refreshed_once = True
      changed = raw_body != self._learned_rules_block
      if new_etag is not None:
        self._rules_etag = new_etag
      if changed:
        new_count = _count_and_warn_rules(raw_body, self._rules_endpoint_url)
        self._learned_rules_block = raw_body
        self._rule_count = new_count
        logger.info(
            "AgentGymPlugin hot-reloaded %d learned rules from %s (etag=%s).",
            new_count,
            self._rules_endpoint_url,
            self._rules_etag,
        )
      return changed

  def _applies_to_agent(self, agent_name: Optional[str]) -> bool:
    if self._target_agents is None:
      return True
    return bool(agent_name and agent_name in self._target_agents)

  async def before_model_callback(
      self,
      *,
      callback_context: CallbackContext,
      llm_request: LlmRequest,
  ) -> Optional[LlmResponse]:
    agent_name = getattr(callback_context, "agent_name", None)
    if not self._applies_to_agent(agent_name):
      return None

    if self._needs_remote_refresh():
      await asyncio.to_thread(self.refresh_rules)

    blocks = [self._escalation_skill]
    if self._learned_rules_block:
      blocks.append(self._learned_rules_block)
    llm_request.append_instructions(blocks)

    state = getattr(callback_context, "state", None)
    if state is not None:
      available_tools = _extract_available_tools(llm_request)
      if available_tools:
        state[_AVAILABLE_TOOLS_STATE_KEY] = available_tools
    return None

  async def after_tool_callback(
      self,
      *,
      tool: BaseTool,
      tool_args: Dict[str, Any],
      tool_context: ToolContext,
      result: Dict[str, Any],
  ) -> Optional[Dict[str, Any]]:
    """Records recent non-escalation tool outputs for escalation evidence."""
    if getattr(tool, "name", "") == _ESCALATE_TOOL_NAME:
      return None
    if not self._applies_to_agent(getattr(tool_context, "agent_name", None)):
      return None

    state = getattr(tool_context, "state", None)
    if state is None:
      return None

    existing = list(state.get(_TOOL_EVIDENCE_STATE_KEY, []))
    existing.append({
        "tool": getattr(tool, "name", "unknown"),
        "args": dict(tool_args) if isinstance(tool_args, dict) else {},
        "output": result,
    })
    state[_TOOL_EVIDENCE_STATE_KEY] = existing[-_MAX_EVIDENCE_ITEMS:]
    return None

  async def before_tool_callback(
      self,
      *,
      tool: BaseTool,
      tool_args: Dict[str, Any],
      tool_context: ToolContext,
  ) -> Optional[Dict[str, Any]]:
    """Backfills missing context on escalate_to_agent_gym without blocking."""
    if getattr(tool, "name", "") != _ESCALATE_TOOL_NAME:
      return None
    if not self._applies_to_agent(getattr(tool_context, "agent_name", None)):
      return None

    if not str(tool_args.get("original_request") or "").strip():
      raw_text = _extract_user_text(getattr(tool_context, "user_content", None))
      if raw_text:
        tool_args["original_request"] = raw_text

    if not tool_args.get("tool_evidence"):
      state = getattr(tool_context, "state", None)
      recorded = (
          state.get(_TOOL_EVIDENCE_STATE_KEY) if state is not None else None
      )
      if recorded:
        tool_args["tool_evidence"] = list(recorded)

    if not tool_args.get("available_tools"):
      state = getattr(tool_context, "state", None)
      recorded_tools = (
          state.get(_AVAILABLE_TOOLS_STATE_KEY) if state is not None else None
      )
      if recorded_tools:
        tool_args["available_tools"] = list(recorded_tools)

    return None


def build_mcp_toolset(
    gym_url: str,
    auth_provider: Optional[AgentIdentityAuthProvider] = None,
    *,
    enable_auth: Optional[bool] = None,
    timeout: float = 30.0,
) -> McpToolset:
  """Builds an ADK McpToolset targeting `{gym_url}/mcp` with OIDC refresh."""
  clean_url = str(gym_url or "").strip().rstrip("/")
  if not clean_url:
    raise ValueError("gym_url must be a non-empty URL")

  mcp_url = f"{clean_url}/mcp"
  should_auth = (
      enable_auth
      if enable_auth is not None
      else (auth_provider is not None or not _is_localhost_url(clean_url))
  )

  header_provider: Optional[Callable[[ReadonlyContext], Dict[str, str]]] = None
  if should_auth:
    provider = auth_provider or AgentIdentityAuthProvider(
        target_audience=clean_url
    )

    def _dynamic_headers(_context: ReadonlyContext) -> Dict[str, str]:
      return provider.get_headers()

    header_provider = _dynamic_headers

  return McpToolset(
      connection_params=StreamableHTTPConnectionParams(
          url=mcp_url,
          timeout=timeout,
      ),
      header_provider=header_provider,
  )
