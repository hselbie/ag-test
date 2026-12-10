"""Brownfield HTTP server wiring ADK Runner directly on root_agent (no App)."""

from __future__ import annotations

import os
import uuid
from typing import Any

from fastapi import FastAPI
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import BaseModel

from healthcare_agent.agent import root_agent
from healthcare_agent.tools import AUDIT_FLAGS, DECISIONS_LEDGER, SYNTHETIC_CLAIMS

APP_NAME = "healthcare_agent"
fastapi_app = FastAPI(title="Apex Health Operations Agent")
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)


class AdjudicateRequest(BaseModel):
    message: str
    user_id: str = "ops-user"
    session_id: str | None = None


@fastapi_app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": os.getenv("K_SERVICE", "local"),
        "root_agent": root_agent.name,
        "sub_agents": [sa.name for sa in (root_agent.sub_agents or [])],
    }


@fastapi_app.get("/claims")
async def list_claims() -> dict[str, Any]:
    return {
        "claims": SYNTHETIC_CLAIMS,
        "decisions": DECISIONS_LEDGER,
        "audit_flags": AUDIT_FLAGS,
    }


@fastapi_app.post("/adjudicate")
async def adjudicate(req: AdjudicateRequest) -> dict[str, Any]:
    session_id = req.session_id or f"sess-{uuid.uuid4().hex[:8]}"
    existing = await session_service.get_session(
        app_name=APP_NAME, user_id=req.user_id, session_id=session_id
    )
    if existing is None:
        await session_service.create_session(
            app_name=APP_NAME, user_id=req.user_id, session_id=session_id
        )

    user_msg = types.Content(role="user", parts=[types.Part(text=req.message)])
    tool_calls: list[dict[str, Any]] = []
    authors: list[str] = []
    final_texts: list[str] = []

    async for event in runner.run_async(
        user_id=req.user_id,
        session_id=session_id,
        new_message=user_msg,
    ):
        author = getattr(event, "author", None)
        if author and author != "user" and (not authors or authors[-1] != author):
            authors.append(author)
        content = getattr(event, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            fc = getattr(part, "function_call", None)
            if fc is not None:
                tool_calls.append({"author": author, "name": fc.name, "args": dict(fc.args or {})})
            txt = getattr(part, "text", None)
            if txt and author != "user":
                final_texts.append(txt)

    return {
        "session_id": session_id,
        "authors": authors,
        "response": "\n".join(final_texts).strip(),
        "tool_calls": tool_calls,
        "decisions": DECISIONS_LEDGER,
        "audit_flags": AUDIT_FLAGS,
    }
