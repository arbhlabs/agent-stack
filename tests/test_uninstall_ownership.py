import json
import pathlib
import tempfile
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install_core  # noqa: E402


class TestUninstallOwnership(unittest.TestCase):
    def test_uninstall_restores_original_and_keeps_brain_and_unrelated_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            claude_md = home / ".claude" / "CLAUDE.md"
            original_md = "# My personal rules\nKeep this untouched.\n"
            claude_md.write_text(original_md, encoding="utf-8")

            settings = home / ".claude" / "settings.json"
            original_settings = json.dumps({"keep": True}, indent=2) + "\n"
            settings.write_text(original_settings, encoding="utf-8")

            unrelated = home / ".claude" / "my-own-note.md"
            unrelated.write_text("unrelated", encoding="utf-8")

            install_report = install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "claude,codex,copilot,antigravity", "--brain", "markdown"])
            )
            self.assertEqual(install_report["status"], "ok")
            self.assertIn("AGENT-STACK:START", claude_md.read_text(encoding="utf-8"))

            uninst = install_core.run_install(install_core.parse_args(["--profile-root", str(home), "--uninstall"]))
            self.assertEqual(uninst["status"], "ok")
            self.assertEqual(claude_md.read_text(encoding="utf-8"), original_md)
            self.assertEqual(settings.read_text(encoding="utf-8"), original_settings)
            self.assertTrue(unrelated.exists())
            self.assertTrue((home / "AgentStackBrain" / "BRAIN_CONTEXT.md").exists())
            self.assertFalse((home / ".agent-stack").exists())


if __name__ == "__main__":
    unittest.main()
