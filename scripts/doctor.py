#!/usr/bin/env python3
"""Health check for an installed Yap profile."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

MARKER_START = "<!-- YAP:START -->"
LEGACY_MARKER_START = "<!-- " + "AGENT-STACK:START -->"
LEGACY_STATE_DIR = "." + "agent-stack"


def _check_json(path: pathlib.Path, required_key: str) -> tuple[bool, str]:
    if not path.exists():
        return False, f"missing {path.name}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return False, f"malformed JSON: {exc}"
    if required_key in data:
        return True, "ok"
    return False, f"missing key '{required_key}'"


def _check_marker(path: pathlib.Path) -> tuple[bool, str]:
    if not path.exists():
        return False, f"missing {path.name}"
    text = path.read_text(encoding="utf-8", errors="replace")
    if MARKER_START in text:
        return True, "ok"
    if LEGACY_MARKER_START in text:
        return True, "ok (old name; re-run install to update)"
    return False, "marker not found"


def inspect_profile(home: pathlib.Path) -> dict[str, Any]:
    home = home.resolve()
    latest_path = home / ".yap" / "latest.json"
    if not latest_path.exists():
        latest_path = home / LEGACY_STATE_DIR / "latest.json"
    installed_meta: dict[str, Any] = {}
    if latest_path.exists():
        try:
            installed_meta = json.loads(latest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            installed_meta = {}

    checks: list[dict[str, Any]] = []

    c_ok, c_msg = _check_marker(home / ".claude" / "CLAUDE.md")
    checks.append({"client": "claude", "ok": c_ok, "detail": c_msg, "path": str(home / ".claude" / "CLAUDE.md")})

    x_ok, x_msg = _check_marker(home / ".codex" / "AGENTS.md")
    checks.append({"client": "codex", "ok": x_ok, "detail": x_msg, "path": str(home / ".codex" / "AGENTS.md")})

    p_path = home / ".copilot" / "plugins" / "yap" / "plugin.json"
    p_ok, p_msg = _check_json(p_path, "name")
    checks.append({"client": "copilot", "ok": p_ok, "detail": p_msg, "path": str(p_path)})

    g_ok, g_msg = _check_marker(home / ".gemini" / "GEMINI.md")
    s_ok, s_msg = _check_json(home / ".gemini" / "config" / "skills.json", "skillPaths")
    a_ok = g_ok and s_ok
    a_msg = "ok" if a_ok else "; ".join(m for ok, m in ((g_ok, g_msg), (s_ok, s_msg)) if not ok)
    checks.append({"client": "antigravity", "ok": a_ok, "detail": a_msg, "path": str(home / ".gemini" / "GEMINI.md")})

    f_ok, f_msg = _check_marker(home / ".AGENTS.md")
    fb_skills = home / ".agents" / "skills"
    fb_skill_count = len(list(fb_skills.glob("*/SKILL.md"))) if fb_skills.exists() else 0
    if fb_skill_count <= 0:
        f_ok = False
        f_msg = f"{f_msg}; no SKILL.md under ~/.agents/skills" if f_msg != "ok" else "no SKILL.md under ~/.agents/skills"
    elif f_ok:
        f_msg = f"ok ({fb_skill_count} lazy skills in ~/.agents/skills)"
    selected_clients = set(installed_meta.get("clients") or [])
    freebuff_present = (
        (bool(selected_clients) and "freebuff" in selected_clients)
        or (home / ".AGENTS.md").exists()
        or (home / ".freebuff").exists()
        or (home / ".config" / "freebuff-desktop").exists()
    )
    if freebuff_present:
        checks.append({"client": "freebuff", "ok": f_ok, "detail": f_msg, "path": str(home / ".AGENTS.md")})

    brain_path_str = installed_meta.get("brain_path")
    brain_ok = True
    brain_detail = "none"
    if brain_path_str:
        bp = pathlib.Path(brain_path_str)
        brain_ok = (bp / "BRAIN_CONTEXT.md").exists()
        brain_detail = "ok" if brain_ok else f"missing {bp / 'BRAIN_CONTEXT.md'}"

    selected = selected_clients
    if selected:
        overall_ok = all(c["ok"] for c in checks if c["client"] in selected) and brain_ok
    else:
        overall_ok = any(c["ok"] for c in checks) and brain_ok

    return {
        "ok": overall_ok,
        "home": str(home),
        "installed": bool(installed_meta),
        "brain": {"ok": brain_ok, "detail": brain_detail, "path": brain_path_str},
        "checks": checks,
        "manifest": installed_meta.get("manifest"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect an Yap installation.")
    parser.add_argument("--home", default=None, help="Target user home directory.")
    parser.add_argument("--profile-root", default=None, help="Alias for --home.")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args(argv)

    home = pathlib.Path(args.profile_root or args.home or pathlib.Path.home())
    report = inspect_profile(home)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Yap doctor: {'PASS' if report['ok'] else 'WARN'} ({report['home']})")
        for c in report["checks"]:
            mark = "PASS" if c["ok"] else "SKIP"
            print(f"  [{mark}] {c['client']}: {c['detail']}")
        print(f"  [{'PASS' if report['brain']['ok'] else 'WARN'}] brain: {report['brain']['detail']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
