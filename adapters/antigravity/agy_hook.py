#!/usr/bin/env python3
"""Antigravity lifecycle hook bridge for Yap."""

from __future__ import annotations

import json
import os
import pathlib
import sys
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import checkpoint_engine  # noqa: E402

FRAMEWORK_MARKER = "YAP_ANTIGRAVITY_ACTIVE"


def translate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    workspace_paths = payload.get("workspacePaths") or []
    cwd = str(payload.get("cwd") or (workspace_paths[0] if workspace_paths else os.getcwd()))
    return {
        "hook_event_name": str(payload.get("hookEventName") or payload.get("hook_event_name") or "").strip(),
        "session_id": str(payload.get("conversationId") or payload.get("session_id") or "unknown"),
        "timestamp": str(payload.get("timestamp") or ""),
        "cwd": cwd,
        "initialPrompt": str(payload.get("lastUserInput") or payload.get("summary") or ""),
        "modelName": str(payload.get("modelName") or ""),
    }


def handle_payload(
    payload: dict[str, Any],
    *,
    vault: pathlib.Path,
    brain_context_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    event = translate_payload(payload)
    result = checkpoint_engine.handle_event(
        event,
        vault=vault,
        client="antigravity",
        brain_context_path=brain_context_path,
    )
    if checkpoint_engine.normalize_event_name(event) != "sessionstart":
        return {}
    message = f"{FRAMEWORK_MARKER}\n\n{result.get('additionalContext', '')}".strip()
    return {"injectSteps": [{"systemMessage": {"systemMessage": message}}]}


def main() -> int:
    try:
        vault = pathlib.Path(
            os.environ.get("YAP_BRAIN")
            or os.environ.get("AGENT_STACK_BRAIN")
            or pathlib.Path.home() / "YapBrain"
        )
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("hook input must be a JSON object")
        print(json.dumps(handle_payload(payload, vault=vault), ensure_ascii=False))
        return 0
    except Exception as error:
        print(f"Yap Antigravity hook failed open: {type(error).__name__}", file=sys.stderr)
        print("{}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
