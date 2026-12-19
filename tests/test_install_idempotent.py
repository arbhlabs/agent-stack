import json
import pathlib
import tempfile
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install_core  # noqa: E402
import doctor  # noqa: E402


class TestInstallIdempotent(unittest.TestCase):
    def test_second_install_is_noop_and_preserves_unrelated_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            (home / ".claude" / "settings.json").write_text(
                json.dumps({"theme": "dark", "customKey": 42}),
                encoding="utf-8",
            )
            (home / ".gemini" / "config").mkdir(parents=True)
            (home / ".gemini" / "config" / "skills.json").write_text(
                json.dumps({"skillPaths": ["/user/custom/skills"]}),
                encoding="utf-8",
            )

            argv = ["--profile-root", str(home), "--clients", "claude,codex,copilot,antigravity", "--brain", "obsidian"]
            first = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(first["status"], "ok")
            self.assertGreater(first["changed_count"], 0)

            second = install_core.run_install(install_core.parse_args(argv))
            self.assertEqual(second["status"], "ok")
            self.assertEqual(second["changed_count"], 0)

            settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertEqual(settings["theme"], "dark")
            self.assertEqual(settings["customKey"], 42)
            self.assertIn("agentStackHooks", settings)

            skills_cfg = json.loads((home / ".gemini" / "config" / "skills.json").read_text(encoding="utf-8"))
            self.assertIn("/user/custom/skills", skills_cfg["skillPaths"])

            doc = doctor.inspect_profile(home)
            self.assertTrue(doc["ok"])
            self.assertTrue(all(c["ok"] for c in doc["checks"]))

    def test_malformed_json_fails_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            (home / ".claude" / "settings.json").write_text("{broken json", encoding="utf-8")

            report = install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "claude", "--brain", "none"])
            )
            self.assertEqual(report["status"], "error")
            self.assertEqual(len(report["failed"]), 1)
            self.assertIn("settings.json", report["failed"][0]["error"])


if __name__ == "__main__":
    unittest.main()
