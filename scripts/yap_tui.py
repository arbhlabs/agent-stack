#!/usr/bin/env python3
"""Yap terminal GUI: pick your AI agent, tell it about you, install everything, start talking.

Standard library only. Dark slate, orange and amber. Arrow keys, Space, Enter, Esc.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
for _p in (str(SCRIPTS), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import install_core  # noqa: E402
import yap_onboard  # noqa: E402
import yap_setup  # noqa: E402

# --- palette (dark slate + warm orange/amber) --------------------------------
BG = "\x1b[48;2;9;14;26m"
CARD = "\x1b[48;2;20;29;47m"
RAISED = "\x1b[48;2;30;41;62m"
RESET = "\x1b[0m"
COLORS = {
    "o": "\x1b[38;2;249;115;22m\x1b[1m",  # orange, bold
    "a": "\x1b[38;2;245;158;11m",  # amber
    "g": "\x1b[38;2;52;211;153m",  # green
    "r": "\x1b[38;2;248;113;113m",  # red
    "m": "\x1b[38;2;148;163;184m",  # muted
    "t": "\x1b[38;2;226;232;240m",  # text
    "b": "\x1b[38;2;226;232;240m\x1b[1m",  # bold text
}
TOKEN_RE = re.compile(r"\[(/?)([a-z]*)\]")
CARD_WIDTH = 84
SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
VOICE_TIP = "In the agent window, press Win+H and talk. Press Enter to send."

ABOUT_FIELDS = (
    ("name", "Your name", "e.g. Mike", 60),
    ("work", "What you do", "e.g. Mechanical engineer, medical devices", 110),
    ("help_with", "Help me with", "e.g. SolidWorks macros, tolerance checks, FDA research", 130),
)


def _plain(markup: str) -> str:
    return TOKEN_RE.sub("", markup)


def _paint(markup: str) -> str:
    out: list[str] = []
    pos = 0
    active = False
    for match in TOKEN_RE.finditer(markup):
        out.append(markup[pos : match.start()])
        pos = match.end()
        closing = match.group(1) == "/" or match.group(2) == ""
        name = match.group(2)
        if closing:
            out.append("\x1b[0m")
            active = False
        elif name in COLORS:
            out.append(COLORS[name])
            active = True
    out.append(markup[pos:])
    if active:
        out.append("\x1b[0m")
    return "".join(out)


def _fit(markup: str, width: int) -> str:
    plain = _plain(markup)
    if len(plain) > width:
        return plain[: max(0, width - 1)] + "…"
    return markup + " " * (width - len(plain))


def _center(markup: str, width: int) -> str:
    plain = _plain(markup)
    if len(plain) >= width:
        return _fit(markup, width)
    pad = (width - len(plain)) // 2
    return " " * pad + markup + " " * (width - pad - len(plain))


def _enable_vt() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def _enter_screen() -> None:
    _enable_vt()
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    sys.stdout.flush()


def _leave_screen() -> None:
    sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
    sys.stdout.flush()


def _read_key() -> str:
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(code, "")
        if ch == "\x03":
            return "ctrl-c"
        if ch in ("\r", "\n"):
            return "enter"
        if ch == " ":
            return "space"
        if ch == "\x1b":
            return "escape"
        if ch == "\t":
            return "tab"
        return ch.lower()
    try:
        import select
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ready = select.select([sys.stdin], [], [], 0.05)[0]
                if ready:
                    rest = sys.stdin.read(2)
                    return {"[A": "up", "[B": "down", "[C": "right", "[D": "left"}.get(rest, "")
                return "escape"
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        line = sys.stdin.readline()
        return {"\n": "enter", "": "escape"}.get(line, line.strip().lower()[:1])
    if ch == "\x03":
        return "ctrl-c"
    if ch in ("\r", "\n"):
        return "enter"
    if ch == " ":
        return "space"
    return ch.lower()


def _read_key_text() -> str:
    """Read one key for text fields. Returns literal printable characters."""
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            code = msvcrt.getwch()
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(code, "")
        if ch == "\x03":
            return "ctrl-c"
        if ch in ("\r", "\n"):
            return "enter"
        if ch == "\t":
            return "tab"
        if ch in ("\x08", "\x7f"):
            return "backspace"
        if ch == "\x1b":
            return "escape"
        return ch
    try:
        import select
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ready = select.select([sys.stdin], [], [], 0.05)[0]
                if ready:
                    rest = sys.stdin.read(2)
                    return {"[A": "up", "[B": "down", "[C": "right", "[D": "left"}.get(rest, "")
                return "escape"
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        line = sys.stdin.readline()
        if line == "":
            return "escape"
        if line == "\n":
            return "enter"
        return line[0]
    if ch in ("\x7f", "\x08"):
        return "backspace"
    if ch in ("\r", "\n"):
        return "enter"
    if ch == "\t":
        return "tab"
    return ch


# --- state -------------------------------------------------------------------
def new_state(home: pathlib.Path, dry_run: bool = False) -> dict[str, Any]:
    installed = set(yap_setup.installed_agents())
    selected = {c for c in installed if c in yap_setup.CLIENT_ORDER}
    if not selected:
        # One-click default for a fresh machine: the two main choices.
        selected = {"codex", "claude"}
    manager = yap_setup.detect_password_manager(home)
    return {
        "screen": "agents",
        "cursor": 0,
        "selected": selected,
        "detected": installed,
        # Obsidian is the default so the Brain opens as a real notes app.
        "brain_mode": "obsidian",
        "password_helper": True,
        "password_manager": (manager or {}).get("label"),
        "voice": True,
        "option_cursor": 0,
        "about_cursor": 0,
        "profile": {"name": "", "work": "", "help_with": ""},
        "steps": [],
        "log": [],
        "done_cursor": 0,
        "done_choices": [],
        "result": None,
        "error": "",
        "warnings": [],
        "login": {},
        "spinner": 0,
        "dry_run": dry_run,
        "home": home,
        "brain_path": None,
        "message": "",
    }


def handle_agents_key(state: dict[str, Any], key: str) -> str | None:
    """Update agent selection. Returns 'quit', 'next', or None."""
    clients = yap_setup.CLIENT_ORDER
    if key in ("quit", "escape", "ctrl-c", "q"):
        return "quit"
    if key == "up":
        state["cursor"] = (state["cursor"] - 1) % len(clients)
    elif key == "down":
        state["cursor"] = (state["cursor"] + 1) % len(clients)
    elif key == "space":
        name = clients[state["cursor"]]
        if name in state["selected"]:
            state["selected"].discard(name)
        else:
            state["selected"].add(name)
        state["message"] = ""
    elif key == "enter":
        if not state["selected"]:
            state["message"] = "Pick at least one agent. Press Space on Codex or Claude Code."
            return None
        state["screen"] = "options"
        state["option_cursor"] = 0
        return "next"
    return None


BRAIN_CYCLE = ("obsidian", "markdown", "none")
BRAIN_LABEL = {
    "obsidian": "Obsidian vault (YapVault)",
    "markdown": "Simple folder (YapBrain)",
    "none": "No Brain folder",
}


def _password_label(state: dict[str, Any]) -> str:
    if not state.get("password_helper", True):
        return "Off"
    manager = state.get("password_manager")
    if manager:
        return f"On — use your {manager} (never saved in Brain)"
    return "On — install Bitwarden (never saved in Brain)"


def handle_options_key(state: dict[str, Any], key: str) -> str | None:
    """Update options. Returns 'back', 'next', or None."""
    if key in ("ctrl-c",):
        return "back"
    if key == "escape":
        state["screen"] = "agents"
        return "back"
    if key in ("up", "down"):
        state["option_cursor"] = (state["option_cursor"] + (1 if key == "down" else -1)) % 3
    elif key in ("left", "right", "space"):
        row = state["option_cursor"]
        step = -1 if key == "left" else 1
        if row == 0:
            idx = BRAIN_CYCLE.index(state["brain_mode"])
            state["brain_mode"] = BRAIN_CYCLE[(idx + step) % len(BRAIN_CYCLE)]
        elif row == 1:
            state["password_helper"] = not state.get("password_helper", True)
        else:
            state["voice"] = not state["voice"]
    elif key in ("enter", "tab"):
        state["screen"] = "about"
        state["about_cursor"] = 0
        return "next"
    return None


def handle_about_key(state: dict[str, Any], key: str) -> str | None:
    """Edit the About you fields. Returns 'back', 'install', or None."""
    if key in ("escape",):
        state["screen"] = "options"
        return "back"
    if key == "ctrl-c":
        return "back"
    count = len(ABOUT_FIELDS)
    idx = state["about_cursor"]
    field_key, _label, _placeholder, limit = ABOUT_FIELDS[idx]
    if key == "up":
        state["about_cursor"] = (idx - 1) % count
    elif key == "tab":
        state["about_cursor"] = (idx + 1) % count
    elif key == "down":
        if idx < count - 1:
            state["about_cursor"] = idx + 1
    elif key == "enter":
        if idx < count - 1:
            state["about_cursor"] = idx + 1
        else:
            state["screen"] = "installing"
            return "install"
    elif key == "backspace":
        state["profile"][field_key] = state["profile"][field_key][:-1]
    elif len(key) == 1 and key.isprintable():
        current = state["profile"][field_key]
        if len(current) < limit:
            state["profile"][field_key] = current + key
    return None


def handle_done_key(state: dict[str, Any], key: str) -> str | None:
    choices = state["done_choices"]
    if key in ("ctrl-c", "escape", "q"):
        return "quit"
    if not choices:
        return "quit" if key == "enter" else None
    if key == "up":
        state["done_cursor"] = (state["done_cursor"] - 1) % len(choices)
    elif key == "down":
        state["done_cursor"] = (state["done_cursor"] + 1) % len(choices)
    elif key in ("enter", "space"):
        return str(choices[state["done_cursor"]][0])
    return None


# --- frames ------------------------------------------------------------------
def _logo_lines(inner: int) -> list[str]:
    logo = ["╦ ╦ ╔═╗ ╔═╗", "╚╦╝ ╠═╣ ╠═╝", " ╩  ╩ ╩ ╩"]
    lines = [_center(f"[o]{line}[/]", inner) for line in logo]
    lines.append(_center("[m]One command. Then just yap.[/]", inner))
    return lines


def _agents_body(state: dict[str, Any]) -> list[str]:
    lines = [
        "",
        "[b]  Step 1 of 3 · Pick your AI agent[/]",
        "[m]  You can pick more than one. Most people start with Codex or Claude Code.[/]",
        "",
    ]
    for idx, client in enumerate(yap_setup.CLIENT_ORDER):
        spec = yap_setup.AGENT_APPS[client]
        focused = idx == state["cursor"]
        checked = client in state["selected"]
        marker = "[o]▸[/]" if focused else " "
        box = "[g]◉[/]" if checked else "[m]○[/]"
        pad_name = spec["label"] + " " * max(1, 20 - len(spec["label"]))
        name_rich = f"[b]{pad_name}[/]" if focused else pad_name
        if client in state["detected"]:
            state_tag = "[a] installed[/]"
        else:
            state_tag = "[m] will install[/]"
        lines.append(f"  {marker} {box} {name_rich}[m]{spec['maker']} · {spec['blurb']}[/]{state_tag}")
    lines.append("")
    if state["message"]:
        lines.append(f"  [r]{state['message']}[/]")
    else:
        lines.append("  [m]Yap installs the app, sets up memory, and helps you sign in and talk.[/]")
    return lines


def _options_body(state: dict[str, Any]) -> list[str]:
    brain = state["brain_mode"]
    voice = "On — shows the Win+H talk tip" if state["voice"] else "Off"
    rows = [
        (0, "Brain", BRAIN_LABEL[brain], "your notes app; installs Obsidian if missing; agents read it every chat"),
        (1, "Passwords", _password_label(state), "never saved in the Brain; helps you use a password manager"),
        (2, "Voice tips", voice, "how to talk to your agent with Win+H"),
    ]
    lines = ["", "[b]  Step 2 of 3 · Make it yours[/]", ""]
    for idx, label, value, note in rows:
        focused = idx == state["option_cursor"]
        cursor = "[o]▸[/]" if focused else " "
        lbl = f"[b]{label:<11}[/]" if focused else f"{label:<11}"
        lines.append(f"  {cursor}{lbl}[a]◀[/]  {value}  [a]▶[/]")
        lines.append(f"      [m]{note}[/]")
        lines.append("")
    lines.append("  [m]Nothing here deletes your files. A backup is made before any change.[/]")
    return lines


def _about_body(state: dict[str, Any]) -> list[str]:
    lines = [
        "",
        "[b]  Step 3 of 3 · So your agent knows you[/]",
        "[m]  Saved only on this PC, in your Brain folder. You can edit it any time.[/]",
        "",
    ]
    for idx, (field_key, label, placeholder, _limit) in enumerate(ABOUT_FIELDS):
        focused = idx == state["about_cursor"]
        value = state["profile"].get(field_key, "")
        cursor = "[o]▸[/]" if focused else " "
        lbl = f"[b]{label:<13}[/]" if focused else f"{label:<13}"
        if focused:
            shown = f"[b]{value}[/][o]▏[/]" if value else f"[o]▏[/][m]{placeholder}[/]"
        else:
            shown = value if value else f"[m]{placeholder}[/]"
        lines.append(f"  {cursor} {lbl}  {shown}")
        lines.append("")
    lines.append("  [m]Example: Mike · Mechanical engineer · SolidWorks and FDA help[/]")
    lines.append("  [m]Leave a field empty if you want to skip it.[/]")
    return lines


def _installing_body(state: dict[str, Any]) -> list[str]:
    spin = SPINNER[state["spinner"] % len(SPINNER)]
    lines = ["", f"[b]  {spin}  Setting up Yap...[/]", ""]
    for label, status in state["steps"]:
        if status == "running":
            lines.append(f"    [a]{spin}[/] [b]{label}[/]")
        elif status == "ok":
            lines.append(f"    [g]✓[/] {label}")
        elif status == "fail":
            lines.append(f"    [r]✗[/] {label}")
        else:
            lines.append(f"    [m]–[/] {label} [m](skipped)[/]")
    if not state["steps"]:
        lines.append("    [m]starting...[/]")
    lines.append("")
    tail = state["log"][-6:]
    for entry in tail:
        clipped = entry if len(entry) <= 70 else entry[:69] + "…"
        lines.append(f"    [m]{clipped}[/]")
    while len(lines) < 17:
        lines.append("")
    return lines


def _done_body(state: dict[str, Any]) -> list[str]:
    lines = ["", "[b]  You're all set.[/]", ""]
    result = state.get("result") or {}
    report = result.get("report") or {}
    login = state.get("login") or {}
    if state["dry_run"]:
        lines.append("  [a]Dry run finished. Nothing on your computer was changed.[/]")
    for client in yap_setup.CLIENT_ORDER:
        if client not in state["selected"]:
            continue
        label = yap_setup.AGENT_APPS[client]["label"]
        ok = result.get("apps", {}).get(client, True)
        mark = "[g]✓[/]" if ok else "[r]✗[/]"
        note = ""
        if not yap_setup.AGENT_APPS[client]["cli"]:
            note = "  [m]rules and skills only[/]"
        elif not state["dry_run"] and client in login:
            if login.get(client) is True:
                note = "  [g]signed in[/]"
            elif login.get(client) is False:
                note = "  [a]sign-in opens in your browser[/]"
        lines.append(f"  {mark} {label}{note}")
    if report:
        lines.append("  [g]✓[/] Rules, 13 skills and checkpoints")
        if report.get("brain_path"):
            lines.append(f"  [g]✓[/] Brain folder → [a]{report['brain_path']}[/] [m](About me saved)[/]")
    manager = result.get("manager") or state.get("password_manager")
    if state.get("password_helper", True) and manager and not state["dry_run"]:
        lines.append(f"  [g]✓[/] Password helper: {manager}  [m](no passwords saved in Brain)[/]")
    for warning in state.get("warnings") or []:
        lines.append(f"  [a]![/] [m]{warning}[/]")
    if state["error"]:
        lines.append(f"  [r]{state['error']}[/]")
    lines.append("")
    if state["voice"]:
        lines.append("  [a]Press Win+H[/] in the agent window to talk. [m]Press Enter to send.[/]")
    lines.append("")
    for idx, (_action, label) in enumerate(state["done_choices"]):
        if idx == state["done_cursor"]:
            lines.append(f"  [o]▸ [b]{label}[/]")
        else:
            lines.append(f"    {label}")
    if len(state["done_choices"]) <= 3:
        lines.append("")
        lines.append("  [m]You can reopen this menu any time by typing: yap[/]")
    return lines


def render_frame(state: dict[str, Any], cols: int, rows: int) -> list[str]:
    """Return the full screen as a list of ANSI strings, one per terminal row."""
    cols = max(cols, 60)
    rows = max(rows, 22)
    card_w = min(CARD_WIDTH, cols - 2)
    inner = card_w - 4

    screen = state["screen"]
    if screen == "agents":
        body = _agents_body(state)
        title = "YAP  ·  setup"
        footer = "↑↓ move   Space select   Enter continue   Esc quit"
    elif screen == "options":
        body = _options_body(state)
        title = "YAP  ·  setup"
        footer = "↑↓ move   ←→ change   Enter continue   Esc back"
    elif screen == "about":
        body = _about_body(state)
        title = "YAP  ·  about you"
        footer = "Type answer   Tab/↓ next   Enter continue   Esc back"
    elif screen == "installing":
        body = _installing_body(state)
        title = "YAP  ·  installing"
        footer = "Please wait. This can take a few minutes the first time."
    else:
        body = _done_body(state)
        title = "YAP  ·  ready"
        footer = "↑↓ move   Enter choose   Esc quit"

    def build_card(compact: bool) -> list[str]:
        content: list[str] = []
        if compact:
            content.append(_center("[o]YAP[/]  [m]One command. Then just yap.[/]", inner))
        else:
            content.extend(_logo_lines(inner))
        content.append("")
        content.extend(body)
        rows_out: list[str] = []
        title_plain = f" {title} "
        rows_out.append(
            "[o]╭─[/]" + title_plain + "[o]" + "─" * max(0, card_w - 3 - len(title_plain)) + "╮[/]"
        )
        for item in content:
            rows_out.append("  " + _fit(item, inner) + "  ")
        footer_row = _center(f"[m]{footer}[/]", inner)
        rows_out.append("  " + _fit(footer_row, inner) + "  ")
        rows_out.append("[o]╰" + "─" * (card_w - 2) + "╯[/]")
        return rows_out

    card_rows = build_card(False)
    if len(card_rows) + 2 > rows:
        # Small terminal window: drop the big logo so the footer and choices stay visible.
        card_rows = build_card(True)

    left = max(0, (cols - card_w) // 2)
    right = max(0, cols - left - card_w)
    top_pad = max(0, (rows - len(card_rows) - 2) // 2)
    blank_line = BG + " " * cols + RESET
    out: list[str] = []
    for _ in range(top_pad):
        out.append(blank_line)
    out.append(blank_line)
    for row in card_rows:
        out.append(BG + " " * left + CARD + _paint(row) + RESET + BG + " " * right + RESET)
    out.append(blank_line)
    while len(out) < rows:
        out.append(blank_line)
    return out[:rows]


def _draw(state: dict[str, Any]) -> None:
    size = shutil.get_terminal_size((100, 30))
    frame = render_frame(state, size.columns, size.lines)
    sys.stdout.write("\x1b[2J\x1b[H" + "\r\n".join(frame) + "\x1b[0m")
    sys.stdout.flush()


# --- install worker ----------------------------------------------------------
def _worker(
    selected: list[str],
    brain_mode: str,
    dry_run: bool,
    home: pathlib.Path,
    out: "queue.Queue[tuple[str, Any]]",
    profile: dict[str, str] | None = None,
    password_helper: bool = True,
) -> None:
    def emit(text: str) -> None:
        out.put(("log", str(text)))

    apps: dict[str, bool] = {}
    for client in selected:
        label = yap_setup.AGENT_APPS[client]["label"]
        if yap_setup.AGENT_APPS[client].get("package"):
            out.put(("step", label, "running"))
            res = yap_setup.install_agent_app(client, emit, dry_run=dry_run)
            ok = bool(res.get("ok"))
            apps[client] = ok
            out.put(("step", label, "ok" if ok else "fail"))
        else:
            apps[client] = True
            out.put(("step", f"{label} (rules and skills)", "ok"))

    warnings: list[str] = []
    manager_label: str | None = None
    if password_helper:
        out.put(("step", "Password helper", "running"))
        try:
            manager_label = yap_setup.ensure_password_helper(emit, home=home, dry_run=dry_run)
        except Exception as exc:
            emit(f"password helper warning: {exc}")
            manager_label = None
        if dry_run or manager_label:
            out.put(("step", "Password helper", "ok"))
        else:
            out.put(("step", "Password helper", "skip"))
            warnings.append("Password manager did not install. Get Bitwarden from bitwarden.com/download if you want it.")

    obsidian_ok = True
    if brain_mode == "obsidian":
        out.put(("step", "Obsidian", "running"))
        try:
            obsidian_ok = yap_setup.ensure_obsidian(emit, home=home, dry_run=dry_run)
        except Exception as exc:
            emit(f"obsidian warning: {exc}")
            obsidian_ok = False
        out.put(("step", "Obsidian", "ok" if obsidian_ok else "skip"))
        if not obsidian_ok:
            warnings.append("Obsidian did not install. Your vault folder is ready; get Obsidian from obsidian.md/download.")

    out.put(("step", "Rules, skills and Brain", "running"))
    args = ["--clients", ",".join(selected), "--brain", brain_mode, "--profile-root", str(home)]
    if dry_run:
        args.append("--dry-run")
    report: dict[str, Any] | None = None
    try:
        report = install_core.run_install(install_core.parse_args(args))
        ok = report.get("status") == "ok"
        out.put(("step", "Rules, skills and Brain", "ok" if ok else "fail"))
    except Exception as exc:  # keep the GUI alive on any error
        emit(f"error: {exc}")
        ok = False
        out.put(("step", "Rules, skills and Brain", "fail"))

    brain_path = (report or {}).get("brain_path")
    if ok and brain_path:
        out.put(("step", "Your profile in the Brain", "running"))
        try:
            onboard = yap_onboard.apply_profile(
                pathlib.Path(brain_path), profile or {}, selected, manager_label
            )
            if brain_mode == "obsidian" and not dry_run:
                real_home = pathlib.Path.home().resolve()
                appdata = None if home.resolve() == real_home else home / "AppData" / "Roaming"
                yap_onboard.register_obsidian_vault(pathlib.Path(brain_path), appdata_dir=appdata)
            wrote = bool(onboard.get("written"))
            out.put(("step", "Your profile in the Brain", "ok" if wrote else "skip"))
        except Exception as exc:
            emit(f"profile warning: {exc}")
            out.put(("step", "Your profile in the Brain", "fail"))

    login: dict[str, bool | None] = {}
    if not dry_run and ok:
        for client in selected:
            if yap_setup.AGENT_APPS[client]["cli"]:
                try:
                    login[client] = yap_setup.agent_signed_in(client)
                except Exception:
                    login[client] = None
    out.put(
        (
            "done",
            {
                "ok": all(apps.values()) and ok,
                "apps": apps,
                "report": report,
                "login": login,
                "manager": manager_label,
                "warnings": warnings,
                "obsidian_ok": obsidian_ok,
            },
        )
    )


def _run_install(state: dict[str, Any]) -> None:
    out: "queue.Queue[tuple[str, Any]]" = queue.Queue()
    selected = [c for c in yap_setup.CLIENT_ORDER if c in state["selected"]]
    worker = threading.Thread(
        target=_worker,
        args=(
            selected,
            state["brain_mode"],
            state["dry_run"],
            state["home"],
            out,
            dict(state["profile"]),
            bool(state.get("password_helper", True)),
        ),
        daemon=True,
    )
    worker.start()
    steps: list[list[str]] = []
    done_payload: dict[str, Any] | None = None
    while done_payload is None:
        try:
            while True:
                message = out.get_nowait()
                kind = message[0]
                if kind == "log":
                    state["log"].append(str(message[1]))
                elif kind == "step":
                    label, status = message[1], message[2]
                    found = False
                    for item in steps:
                        if item[0] == label:
                            item[1] = status
                            found = True
                            break
                    if not found:
                        steps.append([label, status])
                elif kind == "done":
                    done_payload = message[1]
                    break
        except queue.Empty:
            pass
        if done_payload is None and not worker.is_alive() and out.empty():
            # The worker stopped without a result. Never leave the screen spinning.
            state["error"] = "Setup stopped early. Check the log lines above."
            done_payload = {"ok": False, "apps": {}, "report": {}, "login": {}, "manager": None, "warnings": [], "obsidian_ok": False}
            break
        state["steps"] = [(s[0], s[1]) for s in steps]
        state["spinner"] += 1
        _draw(state)
        time.sleep(0.1)
    state["steps"] = [(s[0], s[1]) for s in steps]
    state["result"] = done_payload
    payload = done_payload or {}
    report = payload.get("report") or {}
    state["brain_path"] = report.get("brain_path")
    state["login"] = payload.get("login") or {}
    state["warnings"] = payload.get("warnings") or []
    state["password_manager"] = payload.get("manager") or state.get("password_manager")
    state["error"] = ""
    if not payload.get("ok"):
        failed = report.get("failed") or []
        if failed:
            state["error"] = "Some parts failed: " + "; ".join(
                f"{f.get('client')}: {f.get('error')}" for f in failed
            )
        else:
            state["error"] = "Some parts failed. Check the log lines above."
    choices: list[tuple[str, str]] = []
    if not state["dry_run"]:
        for client in selected:
            if client not in yap_setup.AGENT_APPS:
                continue
            spec = yap_setup.AGENT_APPS[client]
            if spec["cli"] and payload.get("apps", {}).get(client) and yap_setup.is_agent_app_installed(client):
                signed = state["login"].get(client)
                if signed is False:
                    choices.append((f"launch:{client}", f"Sign in and start {spec['label']} now"))
                else:
                    choices.append((f"launch:{client}", f"Start {spec['label']} now"))
        if state["brain_path"] and pathlib.Path(state["brain_path"]).exists():
            if state["brain_mode"] == "obsidian" and payload.get("obsidian_ok", True):
                choices.append(("open_obsidian", "Open my Brain in Obsidian"))
            choices.append(("open_brain", "Open my Brain folder"))
    choices.append(("quit", "Quit"))
    state["done_choices"] = choices
    state["done_cursor"] = 0
    state["screen"] = "done"


def _open_folder(path: str) -> None:
    try:
        if os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


def run_tui(repo_root: pathlib.Path | None = None, argv: list[str] | None = None, home: pathlib.Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yap", description="Yap terminal setup menu.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the plan without changing files.")
    parser.add_argument("--home", default=None, help="Target home folder (for tests).")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    home_path = pathlib.Path(args.home or home or pathlib.Path.home()).resolve()
    state = new_state(home_path, dry_run=args.dry_run)

    action: tuple[str, str] | None = None
    _enter_screen()
    try:
        while action is None:
            _draw(state)
            screen = state["screen"]
            key = _read_key_text() if screen == "about" else _read_key()
            if screen == "agents":
                result = handle_agents_key(state, key)
                if result == "quit":
                    action = ("quit", "")
            elif screen == "options":
                result = handle_options_key(state, key)
                if result == "next":
                    pass
            elif screen == "about":
                result = handle_about_key(state, key)
                if result == "install":
                    _run_install(state)
            elif screen == "installing":
                pass
            elif screen == "done":
                result = handle_done_key(state, key)
                if result == "quit":
                    action = ("quit", "")
                elif result and result.startswith("launch:"):
                    action = ("launch", result.split(":", 1)[1])
                elif result in ("open_brain", "open_obsidian"):
                    action = (result, "")
    except KeyboardInterrupt:
        action = ("quit", "")
    finally:
        _leave_screen()

    if action is None or action[0] == "quit":
        print("Yap closed. Type `yap` to open this menu again.")
        return 0
    if action[0] == "open_obsidian" and state["brain_path"]:
        if yap_onboard.open_obsidian_vault(pathlib.Path(state["brain_path"])):
            print(f"Opened your Brain in Obsidian: {state['brain_path']}")
        else:
            _open_folder(state["brain_path"])
            print(f"Opened {state['brain_path']} (open it as a vault in Obsidian).")
        return 0
    if action[0] == "open_brain" and state["brain_path"]:
        _open_folder(state["brain_path"])
        print(f"Opened {state['brain_path']}")
        return 0
    if action[0] == "launch":
        return yap_setup.sign_in_and_launch(action[1], cwd=str(home_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(run_tui())
