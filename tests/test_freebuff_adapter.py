import json
import pathlib
import tempfile
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import install_core  # noqa: E402
import doctor  # noqa: E402
from core import checkpoint_engine  # noqa: E402


class TestFreebuffAdapter(unittest.TestCase):
    def test_fresh_install_existing_rules_repeat_dry_run_rollback_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".freebuff").mkdir()
            agents_md = home / ".AGENTS.md"
            original = "# My own agent rules\nDo not delete this.\n"
            agents_md.write_text(original, encoding="utf-8")
            unrelated = home / ".agents" / "mine" / "SKILL.md"
            unrelated.parent.mkdir(parents=True)
            unrelated.write_text("---\nname: mine\ndescription: mine\n---\n", encoding="utf-8")
            # Unrelated settings that must survive untouched.
            manicode = home / ".config" / "manicode" / "config.json"
            manicode.parent.mkdir(parents=True)
            manicode.write_text(json.dumps({"theme": "dark"}), encoding="utf-8")
            desktop = home / ".config" / "freebuff-desktop" / "state.json"
            desktop.parent.mkdir(parents=True)
            desktop.write_text(json.dumps({"uiPrefs": {"model": "keep"}}), encoding="utf-8")

            argv = ["--profile-root", str(home), "--clients", "freebuff", "--brain", "markdown"]

            # Dry run changes nothing.
            dry = install_core.run_install(install_core.parse_args(["--dry-run"] + argv))
            self.assertEqual(dry["status"], "ok")
            self.assertTrue(dry["dry_run"])
            self.assertGreater(dry["changed_count"], 0)
            self.assertEqual(agents_md.read_text(encoding="utf-8"), original)
            self.assertFalse((home / "AgentStackBrain").exists())
            self.assertFalse((home / ".agent-stack").exists())

            # Fresh install preserves existing rules and unrelated settings.
            first = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(first["status"], "ok")
            self.assertGreater(first["changed_count"], 0)
            text = agents_md.read_text(encoding="utf-8")
            self.assertIn("Do not delete this.", text)
            self.assertIn("AGENT-STACK:START", text)
            self.assertIn("Freebuff checkpoint and resume", text)
            # Markdown skill discovery: valid SKILL.md frontmatter in ~/.agents/skills.
            skills_dir = home / ".agents" / "skills"
            skill_files = sorted(skills_dir.glob("*/SKILL.md"))
            self.assertGreaterEqual(len(skill_files), 13)
            for skill_md in skill_files:
                content = skill_md.read_text(encoding="utf-8")
                if skill_md.parent.name == "mine" and skill_md == unrelated:
                    continue
                self.assertTrue(content.startswith("---\n"), skill_md)
                self.assertIn("\nname:", content, skill_md)
                self.assertIn("\ndescription:", content, skill_md)
            self.assertTrue(unrelated.exists())
            self.assertEqual(manicode.read_text(encoding="utf-8"), json.dumps({"theme": "dark"}))
            self.assertEqual(desktop.read_text(encoding="utf-8"), json.dumps({"uiPrefs": {"model": "keep"}}))
            self.assertTrue((home / "AgentStackBrain" / "BRAIN_CONTEXT.md").exists())

            # Repeated install is a no-op.
            second = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(second["status"], "ok")
            self.assertEqual(second["changed_count"], 0)

            # Doctor passes for freebuff only.
            doc = doctor.inspect_profile(home)
            self.assertTrue(doc["ok"], doc)
            fb = [c for c in doc["checks"] if c["client"] == "freebuff"][0]
            self.assertTrue(fb["ok"])
            self.assertIn("lazy skills", fb["detail"])

            # Rollback the install manifest returns original rules and removes installed skills.
            manifest = pathlib.Path(first["manifest"])
            rb = install_core.run_install(install_core.parse_args(["--rollback", str(manifest)]))
            self.assertEqual(rb["status"], "ok")
            self.assertEqual(agents_md.read_text(encoding="utf-8"), original)
            self.assertFalse((skills_dir / "verify-before-done" / "SKILL.md").exists())
            self.assertTrue(unrelated.exists())

            # Reinstall then uninstall restores original and keeps Brain and unrelated files.
            again = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(again["status"], "ok")
            uninst = install_core.run_install(install_core.parse_args(["--profile-root", str(home), "--uninstall"]))
            self.assertEqual(uninst["status"], "ok")
            self.assertEqual(agents_md.read_text(encoding="utf-8"), original)
            self.assertTrue((home / "AgentStackBrain" / "BRAIN_CONTEXT.md").exists())
            self.assertTrue(unrelated.exists())
            self.assertFalse((home / ".agent-stack").exists())

    def test_freebuff_and_codex_share_lazy_skills_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            argv = ["--profile-root", str(home), "--clients", "codex,freebuff", "--brain", "none"]
            first = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(first["status"], "ok")
            second = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(second["changed_count"], 0)
            self.assertTrue((home / ".codex" / "AGENTS.md").exists())
            self.assertTrue((home / ".AGENTS.md").exists())
            self.assertTrue((home / ".agents" / "skills" / "checkpoint-resume" / "SKILL.md").exists())

    def test_manual_checkpoint_save_and_restore_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "brain"
            vault.mkdir()
            fake_secret = "sk-" + "b" * 24
            saved = checkpoint_engine.save_checkpoint(
                vault,
                client="freebuff",
                session_id="sess-1",
                cwd=str(vault),
                goal=f"Ship adapter token={fake_secret}",
                decisions=["Use ~/.AGENTS.md", "No invented config keys"],
                files=["adapters/freebuff/adapter.json"],
                tests=["python -m unittest: ok"],
                next_steps=["Update docs"],
                model="deepseek",
            )
            self.assertTrue(saved["saved"])
            self.assertEqual(saved["generation"], 1)
            note = pathlib.Path(saved["note"]).read_text(encoding="utf-8")
            self.assertNotIn(fake_secret, note)
            self.assertIn("[REDACTED]", note)
            for heading in ("## Goal", "## Decisions", "## Changed files", "## Test results", "## Next steps"):
                self.assertIn(heading, note)

            first = checkpoint_engine.restore_checkpoint(vault, client="freebuff", session_id="sess-1", cwd=str(vault))
            self.assertTrue(first["restored"])
            self.assertIn("adapters/freebuff/adapter.json", first["content"])
            second = checkpoint_engine.restore_checkpoint(vault, client="freebuff", session_id="sess-1", cwd=str(vault))
            self.assertFalse(second["restored"])
            other = checkpoint_engine.restore_checkpoint(vault, client="freebuff", session_id="sess-2", cwd=str(vault))
            self.assertFalse(other["restored"])

    def test_manual_checkpoint_cli(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            brain = pathlib.Path(tmp) / "brain"
            brain.mkdir()
            save_cmd = [
                sys.executable,
                str(ROOT / "scripts" / "checkpoint.py"),
                "save",
                "--brain",
                str(brain),
                "--goal",
                "CLI goal",
                "--file",
                "a.py;;b.py",
                "--test",
                "8 passed",
                "--next",
                "Run doctor",
                "--session",
                "cli-sess",
                "--cwd",
                str(brain),
            ]
            proc = subprocess.run(save_cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            restore_cmd = [
                sys.executable,
                str(ROOT / "scripts" / "checkpoint.py"),
                "restore",
                "--brain",
                str(brain),
                "--session",
                "cli-sess",
                "--cwd",
                str(brain),
                "--json",
            ]
            r1 = subprocess.run(restore_cmd, capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            data1 = json.loads(r1.stdout)
            self.assertTrue(data1["restored"])
            self.assertIn("CLI goal", data1["content"])
            r2 = subprocess.run(restore_cmd, capture_output=True, text=True)
            data2 = json.loads(r2.stdout)
            self.assertFalse(data2["restored"])


if __name__ == "__main__":
    unittest.main()
