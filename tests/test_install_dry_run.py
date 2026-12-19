import pathlib
import tempfile
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install_core  # noqa: E402


class TestInstallDryRun(unittest.TestCase):
    def test_dry_run_makes_no_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            orig_claude = "# Existing user rule\n"
            (home / ".claude" / "CLAUDE.md").write_text(orig_claude, encoding="utf-8")

            args = install_core.parse_args(
                ["--dry-run", "--profile-root", str(home), "--clients", "claude,codex,copilot,antigravity", "--brain", "markdown"]
            )
            report = install_core.run_install(args)
            self.assertEqual(report["status"], "ok")
            self.assertTrue(report["dry_run"])
            self.assertGreater(report["changed_count"], 0)
            self.assertEqual((home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8"), orig_claude)
            self.assertFalse((home / ".agent-stack").exists())
            self.assertFalse((home / "AgentStackBrain").exists())


if __name__ == "__main__":
    unittest.main()
