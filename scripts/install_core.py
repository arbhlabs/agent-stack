#!/usr/bin/env python3
"""Agent Stack installer, uninstaller, and rollback manager.

Never requires administrator rights. Makes timestamped backups and a SHA-256
rollback manifest before every user-file change. Preserves unrelated settings.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import shutil
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core import checkpoint_engine  # noqa: E402

MARKER_START = "<!-- AGENT-STACK:START -->"
MARKER_END = "<!-- AGENT-STACK:END -->"
SUPPORTED_CLIENTS = ("claude", "codex", "copilot", "antigravity", "freebuff")
BRAIN_DIRS = ("Daily", "Decisions", "Projects", "Rules", "Playbooks", "Jobs")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json_safe(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return data


def detect_clients(home: pathlib.Path) -> list[str]:
    found: list[str] = []
    if (home / ".claude").exists() or shutil.which("claude"):
        found.append("claude")
    if (home / ".codex").exists() or shutil.which("codex"):
        found.append("codex")
    if (home / ".copilot").exists() or shutil.which("gh"):
        found.append("copilot")
    if (home / ".gemini").exists() or shutil.which("agy"):
        found.append("antigravity")
    if (
        (home / ".freebuff").exists()
        or (home / ".config" / "freebuff-desktop").exists()
        or (home / ".config" / "manicode").exists()
        or shutil.which("freebuff")
    ):
        found.append("freebuff")
    return found


def resolve_clients(spec: str, home: pathlib.Path) -> list[str]:
    cleaned = spec.strip().lower()
    if cleaned == "auto":
        return detect_clients(home)
    out: list[str] = []
    for item in cleaned.split(","):
        name = item.strip()
        if not name:
            continue
        if name not in SUPPORTED_CLIENTS:
            raise ValueError(f"Unsupported client '{name}'. Choose from: {', '.join(SUPPORTED_CLIENTS)}")
        if name not in out:
            out.append(name)
    return out


def merge_markdown_block(existing: str, block: str) -> str:
    block_clean = block.strip()
    if not block_clean.startswith(MARKER_START):
        block_clean = f"{MARKER_START}\n{block_clean}\n{MARKER_END}"
    if MARKER_START in existing and MARKER_END in existing:
        before, rest = existing.split(MARKER_START, 1)
        _, after = rest.split(MARKER_END, 1)
        return (before + block_clean + after).rstrip() + "\n"
    if not existing.strip():
        return block_clean + "\n"
    return existing.rstrip() + "\n\n" + block_clean + "\n"


def remove_markdown_block(existing: str) -> str:
    if MARKER_START not in existing or MARKER_END not in existing:
        return existing
    before, rest = existing.split(MARKER_START, 1)
    _, after = rest.split(MARKER_END, 1)
    combined = (before.rstrip() + "\n\n" + after.lstrip()).strip()
    return (combined + "\n") if combined else ""


class Transaction:
    """Tracks planned edits, backups, and a SHA-256 rollback manifest."""

    def __init__(self, home: pathlib.Path, dry_run: bool, operation: str = "install") -> None:
        self.home = home.resolve()
        self.dry_run = dry_run
        self.operation = operation
        self.timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
        self.state_dir = self.home / ".agent-stack"
        self.backup_dir = self.state_dir / "backups" / self.timestamp
        self.manifest_dir = self.state_dir / "manifests"
        self.manifest_path = self.manifest_dir / f"{self.timestamp}.json"
        self.changes: list[dict[str, Any]] = []
        self.backed_up: list[str] = []
        self.created_dirs: list[str] = []

    def _record_and_write(self, target: pathlib.Path, content: str, owner: str) -> bool:
        target = target.resolve()
        existed = target.exists()
        old_hash = sha256_file(target) if existed else None
        new_bytes = content.encode("utf-8")
        new_hash = hashlib.sha256(new_bytes).hexdigest()

        if existed and old_hash == new_hash:
            return False

        entry: dict[str, Any] = {
            "path": str(target),
            "owner": owner,
            "existed": existed,
            "old_sha256": old_hash,
            "new_sha256": new_hash,
            "backup": None,
        }
        if not self.dry_run:
            if existed:
                rel = target.relative_to(self.home) if target.is_relative_to(self.home) else pathlib.Path(target.name)
                bkp = self.backup_dir / rel
                bkp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, bkp)
                entry["backup"] = str(bkp)
                self.backed_up.append(str(target))
            checkpoint_engine.atomic_write(target, content)
        elif existed:
            self.backed_up.append(str(target))

        self.changes.append(entry)
        return True

    def write_text(self, target: pathlib.Path, content: str, owner: str) -> bool:
        return self._record_and_write(target, content, owner)

    def copy_file(self, src: pathlib.Path, dest: pathlib.Path, owner: str) -> bool:
        return self._record_and_write(dest, src.read_text(encoding="utf-8"), owner)

    def save_manifest(self, clients: list[str], brain_mode: str, brain_path: pathlib.Path | None) -> pathlib.Path | None:
        if self.dry_run:
            return None
        self.manifest_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": "0.1.0",
            "operation": self.operation,
            "timestamp": self.timestamp,
            "home": str(self.home),
            "clients": clients,
            "brain_mode": brain_mode,
            "brain_path": str(brain_path) if brain_path else None,
            "changes": self.changes,
        }
        with checkpoint_engine.file_lock(self.state_dir / "state.lock"):
            checkpoint_engine.atomic_write(self.manifest_path, json.dumps(payload, indent=2) + "\n")
            latest = self.state_dir / "latest.json"
            checkpoint_engine.atomic_write(
                latest,
                json.dumps(
                    {
                        "manifest": str(self.manifest_path),
                        "timestamp": self.timestamp,
                        "clients": clients,
                        "brain_mode": brain_mode,
                        "brain_path": str(brain_path) if brain_path else None,
                    },
                    indent=2,
                )
                + "\n",
            )
        return self.manifest_path


def _install_skills(tx: Transaction, dest_dir: pathlib.Path, private_skills: pathlib.Path | None, owner: str) -> int:
    count = 0
    src_root = REPO_ROOT / "core" / "skills"
    if src_root.exists():
        for skill_dir in sorted(p for p in src_root.iterdir() if p.is_dir()):
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                if tx.copy_file(skill_md, dest_dir / skill_dir.name / "SKILL.md", owner):
                    count += 1
    if private_skills and private_skills.exists() and private_skills.is_dir():
        for skill_dir in sorted(p for p in private_skills.iterdir() if p.is_dir()):
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                if tx.copy_file(skill_md, dest_dir / skill_dir.name / "SKILL.md", f"{owner}:private"):
                    count += 1
    return count


def _setup_brain(tx: Transaction, home: pathlib.Path, mode: str) -> pathlib.Path | None:
    if mode == "none":
        return None
    brain_path = home / ("AgentStackVault" if mode == "obsidian" else "AgentStackBrain")
    if not tx.dry_run:
        for sub in BRAIN_DIRS:
            (brain_path / sub).mkdir(parents=True, exist_ok=True)
        if mode == "obsidian":
            (brain_path / ".obsidian").mkdir(parents=True, exist_ok=True)

    template_dir = REPO_ROOT / "core" / "brain"
    mappings = [
        (template_dir / "BRAIN_CONTEXT.md", brain_path / "BRAIN_CONTEXT.md"),
        (template_dir / "START_HERE.md", brain_path / "START_HERE.md"),
        (template_dir / "DECISIONS.md", brain_path / "Decisions" / "DECISIONS.md"),
    ]
    for src, dest in mappings:
        if src.exists() and not dest.exists():
            tx.copy_file(src, dest, "brain")
    return brain_path


def _install_rules(tx: Transaction, target: pathlib.Path, owner: str, addendum: str | None = None) -> bool:
    rule_text = (REPO_ROOT / "core" / "rules" / "GLOBAL_RULES.md").read_text(encoding="utf-8")
    if addendum:
        addendum_path = REPO_ROOT / "core" / "rules" / addendum
        if addendum_path.exists():
            extra = addendum_path.read_text(encoding="utf-8").strip()
            if extra.startswith(MARKER_START):
                extra = extra[len(MARKER_START):].strip()
            if extra.endswith(MARKER_END):
                extra = extra[: -len(MARKER_END)].strip()
            rule_text = rule_text.replace(MARKER_END, f"\n{extra}\n{MARKER_END}")
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    merged = merge_markdown_block(existing, rule_text)
    return tx.write_text(target, merged, owner)


def install_client(
    tx: Transaction,
    client: str,
    home: pathlib.Path,
    *,
    hooks: bool,
    private_skills: pathlib.Path | None,
) -> dict[str, Any]:
    changed = False
    if client == "claude":
        changed |= _install_rules(tx, home / ".claude" / "CLAUDE.md", "claude:rules")
        changed |= _install_skills(tx, home / ".claude" / "skills", private_skills, "claude:skill") > 0
        if hooks:
            settings_path = home / ".claude" / "settings.json"
            data = load_json_safe(settings_path)
            hook_entry = {
                "name": "agent-stack",
                "enabled": True,
                "engine": str(REPO_ROOT / "core" / "checkpoint_engine.py"),
            }
            hooks_map = data.setdefault("agentStackHooks", {})
            if not isinstance(hooks_map, dict):
                raise ValueError(f"Expected object for 'agentStackHooks' in {settings_path}")
            hooks_map["checkpoint"] = hook_entry
            changed |= tx.write_text(settings_path, json.dumps(data, indent=2) + "\n", "claude:hooks")
        return {"client": client, "changed": changed, "status": "ok"}

    if client == "codex":
        changed |= _install_rules(tx, home / ".codex" / "AGENTS.md", "codex:rules")
        changed |= _install_skills(tx, home / ".agents" / "skills", private_skills, "codex:skill") > 0
        return {"client": client, "changed": changed, "status": "ok"}

    if client == "freebuff":
        changed |= _install_rules(tx, home / ".AGENTS.md", "freebuff:rules", addendum="FREEBUFF_ADDENDUM.md")
        changed |= _install_skills(tx, home / ".agents" / "skills", private_skills, "freebuff:skill") > 0
        return {
            "client": client,
            "changed": changed,
            "status": "ok",
            "notes": "Rules at ~/.AGENTS.md, lazy skills at ~/.agents/skills. Freebuff SDK hooks are not supported; use scripts/checkpoint.py for portable checkpoint/resume.",
        }

    if client == "copilot":
        plugin_dir = home / ".copilot" / "plugins" / "agent-stack"
        changed |= tx.copy_file(REPO_ROOT / "adapters" / "copilot" / "plugin.json", plugin_dir / "plugin.json", "copilot:plugin")
        if hooks:
            changed |= tx.copy_file(
                REPO_ROOT / "adapters" / "copilot" / "copilot_hook.py",
                plugin_dir / "hooks" / "copilot_hook.py",
                "copilot:hook",
            )
        return {"client": client, "changed": changed, "status": "ok"}

    if client == "antigravity":
        changed |= _install_rules(tx, home / ".gemini" / "GEMINI.md", "antigravity:rules")
        skills_path = home / ".gemini" / "config" / "skills.json"
        skills_data = load_json_safe(skills_path)
        paths_list = list(skills_data.get("skillPaths") or [])
        core_skills = str((REPO_ROOT / "core" / "skills").resolve())
        if core_skills not in paths_list:
            paths_list.append(core_skills)
        if private_skills and private_skills.exists():
            ps = str(private_skills.resolve())
            if ps not in paths_list:
                paths_list.append(ps)
        skills_data["skillPaths"] = paths_list
        skills_data["agentStackManaged"] = True
        changed |= tx.write_text(skills_path, json.dumps(skills_data, indent=2) + "\n", "antigravity:skills")

        if hooks:
            hooks_path = home / ".gemini" / "config" / "hooks.json"
            hooks_data = load_json_safe(hooks_path)
            hook_cmd = f'python "{(REPO_ROOT / "adapters" / "antigravity" / "agy_hook.py").resolve()}"'
            hooks_data["agent-stack"] = {
                "enabled": True,
                "SessionStart": hook_cmd,
                "Stop": hook_cmd,
            }
            changed |= tx.write_text(hooks_path, json.dumps(hooks_data, indent=2) + "\n", "antigravity:hooks")
        return {"client": client, "changed": changed, "status": "ok"}

    raise ValueError(f"Unsupported client: {client}")


def uninstall(home: pathlib.Path, dry_run: bool) -> dict[str, Any]:
    state_dir = home / ".agent-stack"
    latest_path = state_dir / "latest.json"
    removed: list[str] = []
    restored: list[str] = []
    skipped: list[str] = []

    if not latest_path.exists():
        return {"status": "nothing_to_uninstall", "removed": removed, "restored": restored, "skipped": skipped}

    latest = load_json_safe(latest_path)
    manifest_file = pathlib.Path(latest.get("manifest") or "")
    if not manifest_file.exists():
        return {"status": "manifest_missing", "manifest": str(manifest_file), "removed": removed, "restored": restored}

    # Walk all manifests from newest to oldest so repeated idempotent installs restore cleanly.
    manifests_dir = state_dir / "manifests"
    manifest_files = sorted(manifests_dir.glob("*.json"), reverse=True) if manifests_dir.exists() else [manifest_file]
    handled: set[str] = set()
    for mfile in manifest_files:
        data = load_json_safe(mfile)
        for entry in reversed(data.get("changes") or []):
            owner = str(entry.get("owner") or "")
            if owner == "brain":
                skipped.append(entry["path"])
                continue
            target = pathlib.Path(entry["path"])
            if str(target) in handled:
                continue
            handled.add(str(target))
            if entry.get("existed") and entry.get("backup"):
                bkp = pathlib.Path(entry["backup"])
                if bkp.exists():
                    if not dry_run:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(bkp, target)
                    restored.append(str(target))
            else:
                if target.exists():
                    if not dry_run:
                        target.unlink(missing_ok=True)
                    removed.append(str(target))
        if not dry_run:
            # Prune empty directories created for owned skills/plugins
            for rel in (
                ".claude/skills",
                ".agents/skills",
                ".copilot/plugins/agent-stack/hooks",
                ".copilot/plugins/agent-stack",
            ):
                base = home / rel
                if base.exists():
                    for sub in sorted(base.rglob("*"), reverse=True):
                        if sub.is_dir() and not any(sub.iterdir()):
                            sub.rmdir()
                    if base.exists() and not any(base.iterdir()):
                        base.rmdir()

    if not dry_run:
        # Remove Agent Stack state metadata (never delete user's Brain vault)
        shutil.rmtree(state_dir, ignore_errors=True)

    return {
        "status": "ok",
        "dry_run": dry_run,
        "restored": restored,
        "removed": removed,
        "skipped_brain": skipped,
    }


def rollback_manifest(manifest_path: pathlib.Path, dry_run: bool) -> dict[str, Any]:
    data = load_json_safe(manifest_path)
    restored: list[str] = []
    removed: list[str] = []
    for entry in reversed(data.get("changes") or []):
        target = pathlib.Path(entry["path"])
        if entry.get("existed") and entry.get("backup"):
            bkp = pathlib.Path(entry["backup"])
            if bkp.exists():
                if not dry_run:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(bkp, target)
                restored.append(str(target))
        elif target.exists():
            if not dry_run:
                target.unlink(missing_ok=True)
            removed.append(str(target))
    return {"status": "ok", "dry_run": dry_run, "restored": restored, "removed": removed}


def run_install(args: argparse.Namespace) -> dict[str, Any]:
    home = pathlib.Path(args.profile_root or args.home or pathlib.Path.home()).resolve()
    if args.rollback:
        return rollback_manifest(pathlib.Path(args.rollback), args.dry_run)
    if args.uninstall:
        return uninstall(home, args.dry_run)

    clients = resolve_clients(args.clients, home)
    private_skills = pathlib.Path(args.private_skills).resolve() if args.private_skills else None
    tx = Transaction(home, dry_run=args.dry_run, operation="install")

    results: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    brain_path = _setup_brain(tx, home, args.brain)

    for client in clients:
        try:
            results.append(
                install_client(
                    tx,
                    client,
                    home,
                    hooks=not args.no_hooks,
                    private_skills=private_skills,
                )
            )
        except Exception as exc:
            failed.append({"client": client, "error": str(exc)})

    manifest_path = None
    if not failed and tx.changes:
        manifest_path = tx.save_manifest(clients, args.brain, brain_path)
    elif not failed and not tx.changes and not args.dry_run and not (home / ".agent-stack" / "latest.json").exists():
        manifest_path = tx.save_manifest(clients, args.brain, brain_path)

    return {
        "status": "error" if failed else "ok",
        "dry_run": args.dry_run,
        "home": str(home),
        "brain_mode": args.brain,
        "brain_path": str(brain_path) if brain_path else None,
        "clients": results,
        "failed": failed,
        "changed_count": len(tx.changes),
        "backed_up": tx.backed_up,
        "manifest": str(manifest_path) if manifest_path else None,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install, uninstall, or roll back Agent Stack.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files.")
    parser.add_argument("--home", default=None, help="Target user home directory.")
    parser.add_argument("--profile-root", default=None, help="Alias for --home (useful for test profiles).")
    parser.add_argument("--brain", choices=("obsidian", "markdown", "none"), default="markdown", help="Brain mode.")
    parser.add_argument("--clients", default="auto", help="auto or comma-separated list of clients.")
    parser.add_argument("--private-skills", default=None, help="Optional user-owned private skills directory.")
    parser.add_argument("--no-hooks", action="store_true", help="Skip installing lifecycle hooks.")
    parser.add_argument("--uninstall", action="store_true", help="Remove entries owned by Agent Stack.")
    parser.add_argument("--rollback", default=None, help="Rollback from a specific manifest JSON path.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON output.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = run_install(args)
    except Exception as exc:
        report = {"status": "error", "error": str(exc)}
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Agent Stack ({'dry-run' if args.dry_run else report['status']}): home={report.get('home', '')}")
        for c in report.get("clients", []):
            state = "changed" if c["changed"] else "unchanged"
            print(f"  - {c['client']}: {state}")
        for f in report.get("failed", []):
            print(f"  - {f['client']}: FAILED ({f['error']})")
        if report.get("manifest"):
            print(f"Manifest: {report['manifest']}")
    return 0 if report.get("status") in {"ok", "nothing_to_uninstall"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
