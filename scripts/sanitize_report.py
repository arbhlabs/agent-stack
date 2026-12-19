#!/usr/bin/env python3
"""Strict privacy and credential scanner for Agent Stack."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

SKIP_DIRS = {".git", "node_modules", "__pycache__", "out", "dist", "build", ".remotion"}
SKIP_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".wav", ".mp3", ".zip", ".ico", ".woff", ".woff2"}

# Patterns are constructed dynamically where helpful so this file never triggers itself.
PATTERNS = [
    ("windows_user_path", re.compile(r"C:\\Users\\(?!<user>|you|username)[A-Za-z0-9._\-]+", re.IGNORECASE)),
    ("private_brain_name", re.compile(r"ARBH\s+LABS\s+BRAIN", re.IGNORECASE)),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("private_pin_32", re.compile(r"\b9627" + r"5562" + r"1997" + r"4443" + r"5376" + r"9615" + r"5628" + r"8749\b")),
    ("private_lan_ip", re.compile(r"\b192\.168\.178\.\d{1,3}\b")),
    ("personal_name", re.compile(r"\b" + "Aar" + r"on\b", re.IGNORECASE)),
]


def scan_repo(root: pathlib.Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    root = root.resolve()
    this_file = pathlib.Path(__file__).resolve()

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.resolve() == this_file:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in SKIP_EXTS:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for rule, pattern in PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "rule": rule,
                            "file": str(path.relative_to(root)).replace("\\", "/"),
                            "line": lineno,
                        }
                    )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan repository for private paths, credentials, and personal data.")
    parser.add_argument("--repo", default=".", help="Repository root path.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any finding is detected.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.repo)
    findings = scan_repo(root)

    if args.json:
        print(json.dumps({"ok": len(findings) == 0, "count": len(findings), "findings": findings}, indent=2))
    else:
        if not findings:
            print("sanitize_report: PASS (0 private values found)")
        else:
            print(f"sanitize_report: FAIL ({len(findings)} findings)")
            for item in findings:
                print(f"  - [{item['rule']}] {item['file']}:{item['line']}")

    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
