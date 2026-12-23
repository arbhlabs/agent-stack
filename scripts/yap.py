#!/usr/bin/env python3
"""Single entry point for the Yap command.

    yap            open the setup menu
    yap talk       open your agent and talk to it (Win+H); signs in first if needed
    yap signin     sign in to Codex or Claude Code in your browser
    yap doctor     check the installation
    yap install    pass flags to the underlying installer
    yap uninstall  remove Yap-owned entries, keep the Brain
    yap plan       print the install plan as JSON (no changes)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
for _p in (str(SCRIPTS), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import install_core  # noqa: E402
import yap_setup  # noqa: E402


def _cmd_talk(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="yap talk", description="Start an agent so you can talk to it.")
    parser.add_argument("client", nargs="?", choices=sorted(yap_setup.AGENT_APPS), help="Agent to start (default: first installed).")
    parser.add_argument("--cwd", default=None, help="Folder to start the agent in (default: your home folder).")
    parser.add_argument("--dry-run", action="store_true", help="Print what would start without starting it.")
    args = parser.parse_args(argv)
    client = args.client
    if not client:
        installed = [c for c in yap_setup.installed_agents() if yap_setup.AGENT_APPS[c]["cli"]]
        if not installed:
            print("No agent app is installed yet. Run `yap` and pick one.")
            return 1
        client = installed[0]
    if args.dry_run:
        spec = yap_setup.AGENT_APPS[client]
        print(f"Would start {spec['label']} with command: {spec['command']}")
        return 0
    return yap_setup.sign_in_and_launch(client, cwd=args.cwd)


def _cmd_signin(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="yap signin", description="Sign in to an agent in your browser.")
    parser.add_argument("client", nargs="?", choices=sorted(yap_setup.SIGN_IN), help="Agent to sign in to.")
    parser.add_argument("--dry-run", action="store_true", help="Print the command without running it.")
    args = parser.parse_args(argv)
    client = args.client
    if not client:
        installed = [
            c
            for c in yap_setup.SIGN_IN
            if yap_setup.which(str(yap_setup.AGENT_APPS[c]["command"]))
        ]
        if not installed:
            print("No agent app is installed yet. Run `yap` first.")
            return 1
        client = installed[0]
    if args.dry_run:
        print("Would run: " + " ".join(yap_setup.SIGN_IN[client]["args"]))
        return 0
    return yap_setup.sign_in(client)


def _cmd_plan(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="yap plan", description="Print the install plan without changing anything.")
    parser.add_argument("--clients", default="codex", help="Comma-separated agent names.")
    parser.add_argument("--brain", default=yap_setup.detect_brain_mode(), choices=("obsidian", "markdown", "none"))
    parser.add_argument("--home", default=None, help="Target home folder (for tests).")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    args = parser.parse_args(argv)
    clients = [c.strip() for c in args.clients.split(",") if c.strip()]
    home = pathlib.Path(args.home) if args.home else pathlib.Path.home()
    plan = yap_setup.build_plan(clients, args.brain, home)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        for step in plan["steps"]:
            if step["kind"] == "app":
                state = "installed" if step["installed"] else "will install"
                print(f"{step['label']}: {state}")
            else:
                print(f"Stack: {', '.join(step['clients'])} -> Brain: {step['brain_dir'] or 'none'}")
    return 0


def _cmd_menu(argv: list[str]) -> int:
    import yap_tui

    return yap_tui.run_tui(REPO_ROOT, argv)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        return _cmd_menu([])
    command = argv[0]
    rest = argv[1:]
    if command in ("menu", "setup"):
        return _cmd_menu(rest)
    if command == "talk":
        return _cmd_talk(rest)
    if command == "signin":
        return _cmd_signin(rest)
    if command == "plan":
        return _cmd_plan(rest)
    if command in ("install", "uninstall", "rollback"):
        if command == "uninstall":
            rest = ["--uninstall"] + [a for a in rest if a != "--uninstall"]
        return install_core.main(rest)
    if command in ("doctor", "health"):
        import doctor

        return doctor.main(rest)
    if command in ("version", "--version", "-v"):
        print(f"Yap {install_core.VERSION}")
        return 0
    if command in ("--help", "-h", "help"):
        print(__doc__)
        return 0
    print(f"Unknown command: {command}\n", file=sys.stderr)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
