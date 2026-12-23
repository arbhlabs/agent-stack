#!/usr/bin/env python3
"""Portable checkpoint save and restore-once helper for any agent client.

Works where lifecycle hooks are unavailable, such as Freebuff CLI and Desktop.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core import checkpoint_engine  # noqa: E402


def _split_items(values: list[str] | None) -> list[str]:
    items: list[str] = []
    for value in values or []:
        for part in value.split(";;"):
            text = part.strip()
            if text:
                items.append(text)
    return items


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Save or restore-once an Yap checkpoint.")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--brain", default=None, help="Brain folder (default: $YAP_BRAIN or ~/YapBrain).")
        p.add_argument("--client", default="freebuff", help="Client label for the checkpoint folder (default: freebuff).")
        p.add_argument("--session", default="default", help="Session identifier (default: default).")
        p.add_argument("--cwd", default=os.getcwd(), help="Working directory bound to the session.")
        p.add_argument("--json", action="store_true", help="Print JSON output.")

    save = sub.add_parser("save", help="Write a structured checkpoint.")
    add_common(save)
    save.add_argument("--goal", default="", help="One-sentence outcome or current goal.")
    save.add_argument("--decision", action="append", default=[], help="Decision (repeatable; separate with ;;).")
    save.add_argument("--file", action="append", default=[], help="Changed file path (repeatable).")
    save.add_argument("--test", action="append", default=[], help="Test result (repeatable).")
    save.add_argument("--next", dest="next_steps", action="append", default=[], help="Next step (repeatable).")
    save.add_argument("--model", default="", help="Selected model name.")

    restore = sub.add_parser("restore", help="Restore the checkpoint once for a matching session.")
    add_common(restore)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    brain = pathlib.Path(
        args.brain
        or os.environ.get("YAP_BRAIN")
        or os.environ.get("AGENT_STACK_BRAIN")
        or pathlib.Path.home() / "YapBrain"
    ).resolve()
    if args.command == "save":
        result: dict[str, Any] = checkpoint_engine.save_checkpoint(
            brain,
            client=args.client,
            session_id=args.session,
            cwd=args.cwd,
            goal=args.goal,
            decisions=_split_items(args.decision),
            files=_split_items(args.file),
            tests=_split_items(args.test),
            next_steps=_split_items(args.next_steps),
            model=args.model,
        )
    else:
        result = checkpoint_engine.restore_checkpoint(
            brain,
            client=args.client,
            session_id=args.session,
            cwd=args.cwd,
        )

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.command == "save":
        print(f"Checkpoint saved: generation {result['generation']} -> {result['note']}")
    elif result["restored"]:
        print(result["content"])
    else:
        print(f"No new checkpoint to restore (generation {result['generation']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
