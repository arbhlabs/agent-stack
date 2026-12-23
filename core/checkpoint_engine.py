#!/usr/bin/env python3
"""Client-neutral checkpoint engine with file locking, atomic writes,
secret redaction, and matching-session restore-once semantics."""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import tempfile
import time
from typing import Any, Iterator

SECRET_PATTERNS = [
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._\-]{16,}"),
    re.compile(r"\b(sk-[A-Za-z0-9_\-]{16,})"),
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9_]{16,})"),
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?[^\s'\"]{8,}"),
]

DEFAULT_CONTEXT_LIMIT = 4000


@dataclasses.dataclass(frozen=True)
class CheckpointPaths:
    root: pathlib.Path
    state: pathlib.Path
    note: pathlib.Path
    lock: pathlib.Path


def redact_secrets(text: str) -> str:
    """Replace common token/secret patterns with a redaction marker."""
    result = text
    for pattern in SECRET_PATTERNS:
        result = pattern.sub("[REDACTED]", result)
    return result


def atomic_write(path: pathlib.Path, content: str) -> None:
    """Write text atomically using a sibling temp file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


@contextlib.contextmanager
def file_lock(lock_path: pathlib.Path, timeout: float = 5.0, stale_after: float = 60.0) -> Iterator[None]:
    """Cross-platform exclusive lockfile with stale-lock recovery."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    fd: int | None = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}\n".encode("ascii"))
            break
        except FileExistsError:
            with contextlib.suppress(OSError):
                age = time.time() - lock_path.stat().st_mtime
                if age > stale_after:
                    lock_path.unlink(missing_ok=True)
                    continue
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out acquiring lock: {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        if fd is not None:
            with contextlib.suppress(OSError):
                os.close(fd)
        with contextlib.suppress(OSError):
            lock_path.unlink(missing_ok=True)


def session_key(session_id: str, cwd: str) -> str:
    clean_id = re.sub(r"[^A-Za-z0-9._\-]+", "_", (session_id or "unknown").strip())[:48]
    digest = hashlib.sha256(f"{session_id}|{cwd}".encode("utf-8", errors="replace")).hexdigest()[:12]
    return f"{clean_id}-{digest}"


def checkpoint_paths(vault: pathlib.Path, session_id: str, cwd: str, client: str) -> CheckpointPaths:
    safe_client = re.sub(r"[^A-Za-z0-9._\-]+", "_", (client or "generic").lower())
    key = session_key(session_id, cwd)
    root = vault / "Checkpoints" / safe_client
    return CheckpointPaths(
        root=root,
        state=root / f"{key}.json",
        note=root / f"{key}.md",
        lock=root / f"{key}.lock",
    )


def read_state(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def compact_context(path: pathlib.Path, limit: int = DEFAULT_CONTEXT_LIMIT) -> str:
    if not path.exists():
        return ""
    text = redact_secrets(path.read_text(encoding="utf-8", errors="replace").strip())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "\n\n[Brain context truncated by Agent Stack hook.]"


def normalize_event_name(event: dict[str, Any]) -> str:
    raw = str(event.get("hook_event_name") or event.get("hookEventName") or "").strip().lower()
    return raw.replace("-", "").replace("_", "")


def _now_iso(event: dict[str, Any]) -> str:
    ts = str(event.get("timestamp") or "").strip()
    if ts:
        return ts
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _clean_list(items: list[str] | None, limit: int = 20) -> list[str]:
    cleaned: list[str] = []
    for item in items or []:
        text = redact_secrets(str(item).strip())
        if text:
            cleaned.append(text[:400])
    return cleaned[:limit]


def save_checkpoint(
    vault: pathlib.Path,
    *,
    client: str,
    session_id: str,
    cwd: str,
    goal: str = "",
    decisions: list[str] | None = None,
    files: list[str] | None = None,
    tests: list[str] | None = None,
    next_steps: list[str] | None = None,
    model: str = "",
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Write a concise structured checkpoint (goal, decisions, files, tests, next steps)."""
    ts = timestamp or dt.datetime.now(dt.timezone.utc).isoformat()
    paths = checkpoint_paths(vault, session_id, cwd, client)
    goal_clean = redact_secrets(str(goal).strip())[:600]
    model_clean = str(model).strip()[:120]
    sections = [
        ("Goal", [goal_clean] if goal_clean else []),
        ("Decisions", _clean_list(decisions)),
        ("Changed files", _clean_list(files, 50)),
        ("Test results", _clean_list(tests, 30)),
        ("Next steps", _clean_list(next_steps)),
    ]
    with file_lock(paths.lock):
        state = read_state(paths.state)
        generation = int(state.get("generation") or 0) + 1
        state.update(
            {
                "session_id": session_id,
                "client": client,
                "cwd": cwd,
                "model": model_clean,
                "generation": generation,
                "restored_generation": int(state.get("restored_generation") or 0),
                "updated_at": ts,
                "goal": goal_clean,
                "decisions": sections[1][1],
                "files": sections[2][1],
                "tests": sections[3][1],
                "next_steps": sections[4][1],
            }
        )
        note_lines = [
            f"# {client.capitalize()} checkpoint",
            f"- Updated: {ts}",
            f"- Session: `{session_id}`",
            f"- Generation: {generation}",
        ]
        if model_clean:
            note_lines.append(f"- Model: `{model_clean}`")
        for title, items in sections:
            if not items:
                continue
            note_lines.extend(["", f"## {title}"])
            if title == "Goal":
                note_lines.append(items[0])
            else:
                note_lines.extend(f"- {item}" for item in items)
        atomic_write(paths.note, "\n".join(note_lines) + "\n")
        atomic_write(paths.state, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return {"saved": True, "generation": generation, "client": client, "note": str(paths.note)}


def restore_checkpoint(
    vault: pathlib.Path,
    *,
    client: str,
    session_id: str,
    cwd: str,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Return the saved checkpoint once for a matching session and working directory."""
    ts = timestamp or dt.datetime.now(dt.timezone.utc).isoformat()
    paths = checkpoint_paths(vault, session_id, cwd, client)
    with file_lock(paths.lock):
        state = read_state(paths.state)
        generation = int(state.get("generation") or 0)
        restored_generation = int(state.get("restored_generation") or 0)
        if generation <= restored_generation or not paths.note.exists():
            return {"restored": False, "generation": generation, "client": client, "content": ""}
        content = redact_secrets(paths.note.read_text(encoding="utf-8", errors="replace").strip())
        state["restored_generation"] = generation
        state["restored_at"] = ts
        state["restored_evidence"] = f"{client}_manual_restore"
        atomic_write(paths.state, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return {"restored": True, "generation": generation, "client": client, "content": content}


def handle_event(
    event: dict[str, Any],
    *,
    vault: pathlib.Path,
    client: str,
    brain_context_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Process a normalized hook event with restore-once semantics."""
    name = normalize_event_name(event)
    session_id = str(event.get("session_id") or event.get("conversationId") or "unknown").strip()
    cwd = str(event.get("cwd") or os.getcwd())
    ts = _now_iso(event)
    paths = checkpoint_paths(vault, session_id, cwd, client)

    if name == "sessionstart":
        with file_lock(paths.lock):
            state = read_state(paths.state)
            generation = int(state.get("generation") or 0)
            restored_generation = int(state.get("restored_generation") or 0)
            parts: list[str] = ["AGENT_STACK_ACTIVE"]

            restored = False
            if generation > restored_generation and paths.note.exists():
                note_text = redact_secrets(paths.note.read_text(encoding="utf-8", errors="replace").strip())
                parts.append(f"# {client.capitalize()} checkpoint (gen {generation})\n\n{note_text}")
                state["restored_generation"] = generation
                state["restored_at"] = ts
                state["restored_evidence"] = f"{client}_session_start"
                atomic_write(paths.state, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
                restored = True

            ctx_path = brain_context_path or (vault / "BRAIN_CONTEXT.md")
            ctx = compact_context(ctx_path)
            if ctx:
                parts.append(ctx)

            return {
                "additionalContext": "\n\n".join(parts).strip(),
                "restored": restored,
                "generation": generation,
                "client": client,
            }

    if name in {"stop", "sessionend"}:
        summary = redact_secrets(
            str(event.get("summary") or event.get("initialPrompt") or event.get("lastUserInput") or "").strip()
        )
        model_name = str(event.get("modelName") or "").strip()
        with file_lock(paths.lock):
            state = read_state(paths.state)
            generation = int(state.get("generation") or 0) + 1
            state.update(
                {
                    "session_id": session_id,
                    "client": client,
                    "cwd": cwd,
                    "model": model_name,
                    "generation": generation,
                    "restored_generation": int(state.get("restored_generation") or 0),
                    "updated_at": ts,
                    "summary": summary[:1200],
                }
            )
            note_lines = [
                f"# {client.capitalize()} checkpoint",
                f"- Updated: {ts}",
                f"- Session: `{session_id}`",
                f"- Generation: {generation}",
            ]
            if model_name:
                note_lines.append(f"- Model: `{model_name}`")
            if summary:
                note_lines.extend(["", "## Last context", summary[:1200]])
            atomic_write(paths.note, "\n".join(note_lines) + "\n")
            atomic_write(paths.state, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        return {"saved": True, "generation": generation, "client": client}

    return {"ignored": True, "event": name, "client": client}
