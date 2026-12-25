#!/usr/bin/env python3
"""Onboarding helpers: write the user's profile into the Brain and register Obsidian vaults."""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import shutil
import sys
import time
import urllib.parse
from typing import Any

TEMPLATE_FOCUS_LINE = "- Describe your current project or milestone here."
ABOUT_TEMPLATE = """# About me

Yap fills this page in during setup so your agent knows who you are.
Edit it any time.

- Name: {name}
- Work: {work}
- Wants help with: {help_with}
- Agents installed: {agents}
- Password manager: {manager}
- Updated: {date}

> Never write passwords, API keys or patient data on this page.
"""

START_HERE_TEMPLATE = """# Start here

Your agent now knows your name and work from `Rules/About me.md`.
It reads your Brain on the first message of every chat, before it replies, so you do not have to repeat yourself or tell it to read your Brain.

## Your first chat
1. Open your agent (Yap menu → Start, or type `yap talk`).
2. Press Win+H, talk, and press Enter to send.
3. Try one of these:
{examples}
"""


def _clean(text: str, limit: int = 160) -> str:
    return " ".join(str(text or "").split())[:limit]


def apply_profile(
    brain_path: pathlib.Path | None,
    profile: dict[str, str] | None,
    agents: list[str] | None = None,
    password_manager: str | None = None,
) -> dict[str, Any]:
    """Write About me, update BRAIN_CONTEXT and create a Start here note.

    Returns the list of written files. Never raises on a missing Brain folder.
    """
    result: dict[str, Any] = {"written": [], "updated_context": False}
    if not brain_path:
        return result
    brain = pathlib.Path(brain_path)
    if not brain.exists():
        return result
    profile = profile or {}
    name = _clean(profile.get("name", ""), 80)
    work = _clean(profile.get("work", ""), 160)
    help_with = _clean(profile.get("help_with", ""), 240)
    has_profile = bool(name or work or help_with)
    agent_labels = [a for a in (agents or [])]
    agent_text = ", ".join(agent_labels) if agent_labels else "Not set yet"

    written: list[str] = []
    if has_profile:
        about = brain / "Rules" / "About me.md"
        about.parent.mkdir(parents=True, exist_ok=True)
        about.write_text(
            ABOUT_TEMPLATE.format(
                name=name or "Not set yet",
                work=work or "Not set yet",
                help_with=help_with or "Not set yet",
                agents=agent_text,
                manager=password_manager or "Not set yet",
                date=dt.date.today().isoformat(),
            ),
            encoding="utf-8",
            newline="\n",
        )
        written.append(str(about))

        context_path = brain / "BRAIN_CONTEXT.md"
        context_text = context_path.read_text(encoding="utf-8", errors="replace") if context_path.exists() else ""
        if TEMPLATE_FOCUS_LINE in context_text:
            before, _, _ = context_text.partition("## Active focus")
            focus_lines = []
            if help_with:
                focus_lines.append(f"- {help_with}")
            if work:
                focus_lines.append(f"- Work: {work}")
            if name:
                focus_lines.append(f"- Ask for {name} by name and keep answers short and clear.")
            if not focus_lines:
                focus_lines.append("- Ask the user what they want to work on today.")
            new_context = (
                before.rstrip()
                + "\n\n## Active focus\n"
                + "\n".join(focus_lines)
                + "\n"
                + context_text.split(TEMPLATE_FOCUS_LINE, 1)[1]
            )
            if not new_context.endswith("\n"):
                new_context += "\n"
            context_path.write_text(new_context, encoding="utf-8", newline="\n")
            result["updated_context"] = True
            written.append(str(context_path))

    start_here = brain / "Projects" / "Start here.md"
    if not start_here.exists():
        examples = [
            "- \"Help me plan a small project step by step.\"",
            "- \"What do you remember about me and my work?\"",
        ]
        if work:
            examples.append(f"- \"I am a {work}. Help me with my next task and ask for the details you need.\"")
        if help_with:
            examples.append(f"- \"Help me with this: {help_with}\"")
        start_here.parent.mkdir(parents=True, exist_ok=True)
        start_here.write_text(START_HERE_TEMPLATE.format(examples="\n".join(examples)), encoding="utf-8", newline="\n")
        written.append(str(start_here))

    result["written"] = written
    return result


def obsidian_config_path(appdata_dir: pathlib.Path | None = None) -> pathlib.Path:
    if appdata_dir is not None:
        return pathlib.Path(appdata_dir) / "obsidian" / "obsidian.json"
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        base = pathlib.Path(appdata) if appdata else pathlib.Path.home() / "AppData" / "Roaming"
        return base / "obsidian" / "obsidian.json"
    if sys.platform == "darwin":
        return pathlib.Path.home() / "Library" / "Application Support" / "obsidian" / "obsidian.json"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = pathlib.Path(xdg) if xdg else pathlib.Path.home() / ".config"
    return base / "obsidian" / "obsidian.json"


def register_obsidian_vault(
    vault_path: pathlib.Path,
    appdata_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Add the vault to Obsidian's vault list so it opens on first launch.

    Preserves other vaults and settings. Makes a one-time backup of the old file.
    """
    vault = pathlib.Path(vault_path).resolve()
    config_path = obsidian_config_path(appdata_dir)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {}
    backup_path: pathlib.Path | None = None
    if config_path.exists():
        raw = config_path.read_text(encoding="utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw.strip() else {}
            data = parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            data = {}
        backup = config_path.with_name(config_path.name + ".yap-backup")
        if not backup.exists():
            try:
                shutil.copy2(config_path, backup)
                backup_path = backup
            except OSError:
                pass
    vaults = data.get("vaults")
    if not isinstance(vaults, dict):
        vaults = {}
    for vault_id, entry in vaults.items():
        if isinstance(entry, dict) and str(entry.get("path") or "").rstrip("\\/").lower() == str(vault).rstrip("\\/").lower():
            data["vaults"] = vaults
            result = {"registered": True, "already": True, "id": vault_id, "config": str(config_path)}
            if backup_path:
                result["backup"] = str(backup_path)
            return result

    vault_id = os.urandom(8).hex()
    vaults[vault_id] = {"path": str(vault), "ts": int(time.time() * 1000), "open": True}
    data["vaults"] = vaults
    config_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    result = {"registered": True, "already": False, "id": vault_id, "config": str(config_path)}
    if backup_path:
        result["backup"] = str(backup_path)
    return result


def open_obsidian_vault(vault_path: pathlib.Path, vault_id: str | None = None) -> bool:
    """Ask Obsidian to open the registered vault. Returns False when it cannot."""
    uri = "obsidian://open?vault=" + urllib.parse.quote(str(vault_id or pathlib.Path(vault_path).name))
    try:
        if os.name == "nt":
            os.startfile(uri)  # type: ignore[attr-defined]
            return True
        if sys.platform == "darwin":
            import subprocess

            subprocess.Popen(["open", uri])
            return True
        import subprocess

        subprocess.Popen(["xdg-open", uri])
        return True
    except Exception:
        return False
