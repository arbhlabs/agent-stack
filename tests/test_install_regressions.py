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


class TestInstallRegressions(unittest.TestCase):
    def test_rollback_keeps_brain_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".codex").mkdir()
            report = install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "codex", "--brain", "markdown"])
            )
            self.assertEqual(report["status"], "ok")
            manifest = report["manifest"]
            self.assertTrue(manifest)
            brain_context = home / "YapBrain" / "BRAIN_CONTEXT.md"
            self.assertTrue(brain_context.exists())

            rb = install_core.run_install(install_core.parse_args(["--rollback", manifest]))
            self.assertEqual(rb["status"], "ok")
            self.assertTrue(brain_context.exists(), "rollback must not delete Brain files")
            self.assertTrue((home / "YapBrain" / "Playbooks" / "when-stuck.md").exists())
            self.assertFalse((home / ".codex" / "AGENTS.md").exists())

    def test_partial_failure_still_writes_manifest_and_uninstalls_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".gemini" / "config").mkdir(parents=True)
            (home / ".gemini" / "config" / "skills.json").write_text("{broken json", encoding="utf-8")
            (home / ".codex").mkdir()

            report = install_core.run_install(
                install_core.parse_args(
                    ["--profile-root", str(home), "--clients", "antigravity,codex", "--brain", "none"]
                )
            )
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["failed"][0]["client"], "antigravity")
            self.assertTrue(report["manifest"], "partial install must still record a manifest")
            self.assertTrue((home / "YapBrain").exists() is False)
            self.assertTrue((home / ".codex" / "AGENTS.md").exists())

            uninst = install_core.run_install(install_core.parse_args(["--profile-root", str(home), "--uninstall"]))
            self.assertEqual(uninst["status"], "ok")
            self.assertFalse((home / ".codex" / "AGENTS.md").exists())
            self.assertFalse((home / ".gemini" / "GEMINI.md").exists())
            self.assertFalse((home / ".yap").exists())

    def test_uninstall_after_edit_and_reinstall_restores_true_original(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            claude_md = home / ".claude" / "CLAUDE.md"
            original = "# My own rules\nKeep this.\n"
            claude_md.write_text(original, encoding="utf-8")

            argv = ["--profile-root", str(home), "--clients", "claude", "--brain", "none"]
            first = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(first["status"], "ok")
            self.assertIn("YAP:START", claude_md.read_text(encoding="utf-8"))

            # User edits their file after the first install, then reinstalls.
            claude_md.write_text(claude_md.read_text(encoding="utf-8") + "\nUser note after install.\n", encoding="utf-8")
            second = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(second["status"], "ok")
            self.assertEqual(second["changed_count"], 1)

            uninst = install_core.run_install(install_core.parse_args(["--profile-root", str(home), "--uninstall"]))
            self.assertEqual(uninst["status"], "ok")
            self.assertEqual(claude_md.read_text(encoding="utf-8"), original)

    def test_auto_clients_with_no_agents_is_a_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            report_args = install_core.parse_args(
                ["--profile-root", str(home), "--clients", "auto", "--brain", "none"]
            )
            # Clear PATH so host tools cannot be detected for this isolated profile.
            old_path = install_core.detect_clients
            install_core.detect_clients = lambda h: []
            try:
                with self.assertRaises(ValueError) as ctx:
                    install_core.run_install(report_args)
            finally:
                install_core.detect_clients = old_path
            self.assertIn("No supported agent", str(ctx.exception))

    def test_install_cleans_legacy_marker_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            claude_md = home / ".claude" / "CLAUDE.md"
            legacy_start = "<!-- " + "AGENT-STACK:START -->"
            legacy_end = "<!-- " + "AGENT-STACK:END -->"
            claude_md.write_text(
                f"# Mine\nKeep.\n\n{legacy_start}\n# Old rules\n{legacy_end}\n", encoding="utf-8"
            )
            report = install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "claude", "--brain", "none"])
            )
            self.assertEqual(report["status"], "ok")
            text = claude_md.read_text(encoding="utf-8")
            self.assertNotIn(legacy_start, text)
            self.assertIn("<!-- YAP:START -->", text)
            self.assertIn("# Mine\nKeep.", text)

    def test_uninstall_handles_legacy_state_directory_and_manifests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            claude_md = home / ".claude" / "CLAUDE.md"
            original = "# Original\n"
            legacy_state = home / ("." + "agent-stack")
            backup = legacy_state / "backups" / "20260101-000000" / ".claude" / "CLAUDE.md"
            backup.parent.mkdir(parents=True)
            backup.write_text(original, encoding="utf-8")
            claude_md.write_text("# Original\n\n<!-- " + "AGENT-STACK:START -->\nold\n<!-- " + "AGENT-STACK:END -->\n", encoding="utf-8")
            manifest = legacy_state / "manifests" / "20260101-000000.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                json.dumps(
                    {
                        "version": "0.1.0",
                        "timestamp": "20260101-000000",
                        "clients": ["claude"],
                        "changes": [
                            {
                                "path": str(claude_md),
                                "owner": "claude:rules",
                                "existed": True,
                                "backup": str(backup),
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (legacy_state / "latest.json").write_text(json.dumps({"manifest": str(manifest)}), encoding="utf-8")

            # Old installs are still visible to doctor.
            doc = doctor.inspect_profile(home)
            claude_check = [c for c in doc["checks"] if c["client"] == "claude"][0]
            self.assertTrue(claude_check["ok"])

            uninst = install_core.run_install(install_core.parse_args(["--profile-root", str(home), "--uninstall"]))
            self.assertEqual(uninst["status"], "ok")
            self.assertEqual(claude_md.read_text(encoding="utf-8"), original)
            self.assertFalse(legacy_state.exists())


if __name__ == "__main__":
    unittest.main()
