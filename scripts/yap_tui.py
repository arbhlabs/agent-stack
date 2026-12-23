#!/usr/bin/env python3
"""Yap terminal GUI: pick your AI agent, install everything, start talking.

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
        # Trim the plain text safely; rich rows are kept shorter than width.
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


# --- state -------------------------------------------------------------------
def new_state(home: pathlib.Path, dry_run: bool = False) -> dict[str, Any]:
    installed = set(yap_setup.installed_agents())
    selected = {c for c in installed if c in yap_setup.CLIENT_ORDER}
    if not selected:
        # One-click default for a fresh machine: the two main choices.
        selected = {"codex", "claude"}
    return {
        "screen": "agents",
        "cursor": 0,
        "selected": selected,
        "detected": installed,
        "brain_mode": yap_setup.detect_brain_mode(home),
        "voice": True,
        "video": "on",
        "option_cursor": 0,
        "steps": [],
        "log": [],
        "done_cursor": 0,
        "done_choices": [],
        "result": None,
        "error": "",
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


def handle_options_key(state: dict[str, Any], key: str) -> str | None:
    """Update options. Returns 'back', 'install', or None."""
    if key in ("ctrl-c",):
        return "back"
    if key == "escape":
        state["screen"] = "agents"
        return "back"
    if key in ("up", "down"):
        state["option_cursor"] = 1 - state["option_cursor"]
    elif key in ("left", "right", "space"):
        row = state["option_cursor"]
        if row == 0:
            idx = BRAIN_CYCLE.index(state["brain_mode"])
            step = -1 if key == "left" else 1
            state["brain_mode"] = BRAIN_CYCLE[(idx + step) % len(BRAIN_CYCLE)]
        else:
            state["voice"] = not state["voice"]
    elif key in ("enter", "tab"):
        state["screen"] = "installing"
        return "install"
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
        "[b]  Step 1 of 2 · Pick your AI agent[/]",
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
        lines.append("")
    return lines


def _options_body(state: dict[str, Any]) -> list[str]:
    brain = state["brain_mode"]
    voice = "On — shows the Win+H talk tip" if state["voice"] else "Off"
    rows = [
        (0, "Brain", BRAIN_LABEL[brain], "a plain folder your agents read and remember"),
        (1, "Voice tips", voice, "how to talk to your agent with Win+H"),
    ]
    lines = ["", "[b]  Step 2 of 2 · Make it yours[/]", ""]
    for idx, label, value, note in rows:
        focused = idx == state["option_cursor"]
        cursor = "[o]▸[/]" if focused else " "
        lbl = f"[b]{label:<11}[/]" if focused else f"{label:<11}"
        lines.append(f"  {cursor}{lbl}[a]◀[/]  {value}  [a]▶[/]")
        lines.append(f"      [m]{note}[/]")
        lines.append("")
    lines.append("  [m]Your Brain folder keeps notes, rules and decisions between chats.[/]")
    lines.append("  [m]Nothing here deletes your files. A backup is made before any change.[/]")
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
        lines.append(f"  {mark} {label}{note}")
    if report:
        lines.append(f"  [g]✓[/] Rules, 13 skills and checkpoints")
        if report.get("brain_path"):
            lines.append(f"  [g]✓[/] Brain folder → [a]{report['brain_path']}[/]")
    if state["error"]:
        lines.append(f"  [r]{state['error']}[/]")
    lines.append("")
    if state["voice"]:
        lines.append(f"  [a]Press Win+H[/] in the agent window to talk. [m]Press Enter to send.[/]")
    lines.append("")
    for idx, (_action, label) in enumerate(state["done_choices"]):
        if idx == state["done_cursor"]:
            lines.append(f"  [o]▸ [b]{label}[/]")
        else:
            lines.append(f"    {label}")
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
        footer = "↑↓ move   ←→ change   Enter install   Esc back"
    elif screen == "installing":
        body = _installing_body(state)
        title = "YAP  ·  installing"
        footer = "Please wait. This can take a few minutes the first time."
    else:
        body = _done_body(state)
        title = "YAP  ·  ready"
        footer = "↑↓ move   Enter choose   Esc quit"

    content: list[str] = []
    content.extend(_logo_lines(inner))
    content.append("")
    content.extend(body)

    # Card rows as markup. Widths below are in plain characters.
    card_rows: list[str] = []
    title_plain = f" {title} "
    card_rows.append(
        "[o]╭─[/]" + title_plain + "[o]" + "─" * max(0, card_w - 3 - len(title_plain)) + "╮[/]"
    )
    for item in content:
        card_rows.append("  " + _fit(item, inner) + "  ")
    footer_row = _center(f"[m]{footer}[/]", inner)
    card_rows.append("  " + _fit(footer_row, inner) + "  ")
    card_rows.append("[o]╰" + "─" * (card_w - 2) + "╯[/]")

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
    out.put(("done", {"ok": all(apps.values()) and ok, "apps": apps, "report": report}))


def _run_install(state: dict[str, Any]) -> None:
    out: "queue.Queue[tuple[str, Any]]" = queue.Queue()
    selected = [c for c in yap_setup.CLIENT_ORDER if c in state["selected"]]
    worker = threading.Thread(
        target=_worker,
        args=(selected, state["brain_mode"], state["dry_run"], state["home"], out),
        daemon=True,
    )
    worker.start()
    steps: list[list[str]] = []
    done_payload: dict[str, Any] | None = None
    while done_payload is None:
        try:
            while True:
                kind, payload = out.get_nowait()
                if kind == "log":
                    state["log"].append(payload)
                elif kind == "step":
                    label, status = payload[0], payload[1]
                    found = False
                    for item in steps:
                        if item[0] == label:
                            item[1] = status
                            found = True
                            break
                    if not found:
                        steps.append([label, status])
                elif kind == "done":
                    done_payload = payload
                    break
        except queue.Empty:
            pass
        state["steps"] = [(s[0], s[1]) for s in steps]
        state["spinner"] += 1
        _draw(state)
        time.sleep(0.1)
    state["steps"] = [(s[0], s[1]) for s in steps]
    state["result"] = done_payload
    report = (done_payload or {}).get("report") or {}
    state["brain_path"] = report.get("brain_path")
    state["error"] = ""
    if not (done_payload or {}).get("ok"):
        failed = report.get("failed") or []
        if failed:
            state["error"] = "Some parts failed: " + "; ".join(f"{f.get('client')}: {f.get('error')}" for f in failed)
        else:
            state["error"] = "Some parts failed. Check the log lines above."
    choices: list[tuple[str, str]] = []
    if not state["dry_run"]:
        for client in selected:
            if client not in yap_setup.AGENT_APPS:
                continue
            spec = yap_setup.AGENT_APPS[client]
            if spec["cli"] and (done_payload or {}).get("apps", {}).get(client) and yap_setup.is_agent_app_installed(client):
                choices.append((f"launch:{client}", f"Start {spec['label']} now"))
        if state["brain_path"] and pathlib.Path(state["brain_path"]).exists():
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
    args = parser.parse_args(argv or [])
    home_path = pathlib.Path(args.home or home or pathlib.Path.home()).resolve()
    state = new_state(home_path, dry_run=args.dry_run)

    action: tuple[str, str] | None = None
    _enter_screen()
    try:
        while action is None:
            _draw(state)
            key = _read_key()
            screen = state["screen"]
            if screen == "agents":
                result = handle_agents_key(state, key)
                if result == "quit":
                    action = ("quit", "")
            elif screen == "options":
                result = handle_options_key(state, key)
                if result == "install":
                    _run_install(state)
            elif screen == "installing":
                pass
            elif screen == "done":
                result = handle_done_key(state, key)
                if result == "quit" or result is None:
                    if result == "quit":
                        action = ("quit", "")
                elif result.startswith("launch:"):
                    action = ("launch", result.split(":", 1)[1])
                elif result == "open_brain":
                    action = ("open_brain", "")
    except KeyboardInterrupt:
        action = ("quit", "")
    finally:
        _leave_screen()

    if action is None or action[0] == "quit":
        print("Yap closed. Type `yap` to open this menu again.")
        return 0
    if action[0] == "open_brain" and state["brain_path"]:
        _open_folder(state["brain_path"])
        print(f"Opened {state['brain_path']}")
        return 0
    if action[0] == "launch":
        return yap_setup.launch_agent(action[1], cwd=str(home_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(run_tui())
