import json
import pathlib
import queue
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import install_core  # noqa: E402
import yap_onboard  # noqa: E402
import yap_setup  # noqa: E402
import yap_tui  # noqa: E402


class TestMemoryAndOnboarding(unittest.TestCase):
    def test_rules_include_brain_path_and_brain_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".claude").mkdir()
            (home / ".codex").mkdir()
            report = install_core.run_install(
                install_core.parse_args(
                    ["--profile-root", str(home), "--clients", "claude,codex", "--brain", "markdown"]
                )
            )
            self.assertEqual(report["status"], "ok")
            brain = home / "YapBrain"
            self.assertTrue((brain / "Rules" / "About me.md").exists())
            self.assertTrue((brain / "Playbooks" / "Passwords.md").exists())
            self.assertTrue((brain / "Playbooks" / "when-stuck.md").exists())
            for rules_file in (home / ".claude" / "CLAUDE.md", home / ".codex" / "AGENTS.md"):
                text = rules_file.read_text(encoding="utf-8")
                self.assertIn("Brain folder:", text)
                self.assertIn(str(brain), text)
                self.assertIn("About me.md", text)
                self.assertIn("First message: read the Brain before you reply.", text)
                self.assertIn("before you answer it", text)
                self.assertIn(f"{brain}/BRAIN_CONTEXT.md", text)
                self.assertIn(f"{brain}/Rules/About me.md", text)
                self.assertIn("Never ask the user to paste a password", text)
                self.assertNotIn("{{BRAIN_PATH}}", text)
            second = install_core.run_install(
                install_core.parse_args(
                    ["--profile-root", str(home), "--clients", "claude,codex", "--brain", "markdown"]
                )
            )
            self.assertEqual(second["changed_count"], 0)

    def test_no_brain_omits_brain_path_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / ".codex").mkdir()
            install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "codex", "--brain", "none"])
            )
            text = (home / ".codex" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertNotIn("{{BRAIN_PATH}}", text)
            self.assertNotIn("Brain folder:", text)
            self.assertNotIn("First message: read the Brain", text)

    def test_apply_profile_writes_about_and_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "codex", "--brain", "markdown"])
            )
            brain = home / "YapBrain"
            result = yap_onboard.apply_profile(
                brain,
                {"name": "Mike", "work": "Mechanical engineer, medical devices", "help_with": "FDA research and SolidWorks"},
                ["codex", "claude"],
                "Bitwarden",
            )
            self.assertTrue(result["updated_context"])
            about = (brain / "Rules" / "About me.md").read_text(encoding="utf-8")
            self.assertIn("- Name: Mike", about)
            self.assertIn("Mechanical engineer, medical devices", about)
            self.assertIn("Bitwarden", about)
            context = (brain / "BRAIN_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("Mike", context)
            self.assertIn("FDA research and SolidWorks", context)
            self.assertNotIn(yap_onboard.TEMPLATE_FOCUS_LINE, context)
            self.assertIn("Passwords.md", context)
            start = (brain / "Projects" / "Start here.md").read_text(encoding="utf-8")
            self.assertIn("Win+H", start)
            self.assertIn("Mechanical engineer", start)
            self.assertIn("first message", start)
            self.assertNotIn("Read my Brain", start)
            context_template = (brain / "BRAIN_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("on the first message of every chat", context_template.lower())

            # A later edit to About me is not overwritten by a second context pass.
            (brain / "BRAIN_CONTEXT.md").write_text(context + "\nMy own note.\n", encoding="utf-8")
            again = yap_onboard.apply_profile(brain, {"name": "Mike"}, ["codex"])
            self.assertFalse(again["updated_context"])
            self.assertIn("My own note.", (brain / "BRAIN_CONTEXT.md").read_text(encoding="utf-8"))

    def test_apply_profile_with_empty_fields_keeps_template(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            install_core.run_install(
                install_core.parse_args(["--profile-root", str(home), "--clients", "codex", "--brain", "markdown"])
            )
            brain = home / "YapBrain"
            result = yap_onboard.apply_profile(brain, {"name": "", "work": "", "help_with": ""}, ["codex"])
            self.assertFalse(result["updated_context"])
            self.assertIn("(not set yet)", (brain / "Rules" / "About me.md").read_text(encoding="utf-8"))
            self.assertIn(yap_onboard.TEMPLATE_FOCUS_LINE, (brain / "BRAIN_CONTEXT.md").read_text(encoding="utf-8"))
            self.assertTrue((brain / "Projects" / "Start here.md").exists())

    def test_register_obsidian_vault_preserves_existing_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            appdata = home / "AppData" / "Roaming"
            config_dir = appdata / "obsidian"
            config_dir.mkdir(parents=True)
            config_file = config_dir / "obsidian.json"
            existing = {
                "vaults": {"1111222233334444": {"path": r"D:\Notes\OtherVault", "ts": 123}},
                "frame": "custom",
            }
            config_file.write_text(json.dumps(existing), encoding="utf-8")
            vault = home / "YapVault"
            vault.mkdir()

            first = yap_onboard.register_obsidian_vault(vault, appdata_dir=appdata)
            self.assertTrue(first["registered"])
            self.assertFalse(first["already"])
            self.assertEqual(len(first["id"]), 16)
            data = json.loads(config_file.read_text(encoding="utf-8"))
            self.assertIn("1111222233334444", data["vaults"])
            self.assertEqual(data["frame"], "custom")
            entry = data["vaults"][first["id"]]
            self.assertEqual(entry["path"], str(vault.resolve()))
            self.assertTrue(entry["open"])
            self.assertTrue(config_file.with_name("obsidian.json.yap-backup").exists())

            second = yap_onboard.register_obsidian_vault(vault, appdata_dir=appdata)
            self.assertTrue(second["already"])
            self.assertEqual(second["id"], first["id"])
            data2 = json.loads(config_file.read_text(encoding="utf-8"))
            self.assertEqual(len(data2["vaults"]), 2)

    def test_register_obsidian_vault_recovers_from_corrupt_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            appdata = home / "AppData" / "Roaming"
            config_dir = appdata / "obsidian"
            config_dir.mkdir(parents=True)
            config_file = config_dir / "obsidian.json"
            config_file.write_text("{broken", encoding="utf-8")
            vault = home / "YapVault"
            vault.mkdir()
            result = yap_onboard.register_obsidian_vault(vault, appdata_dir=appdata)
            self.assertTrue(result["registered"])
            data = json.loads(config_file.read_text(encoding="utf-8"))
            self.assertIn(result["id"], data["vaults"])
            self.assertTrue(config_file.with_name("obsidian.json.yap-backup").exists())

    def test_password_and_obsidian_detection_and_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            self.assertIsNone(yap_setup.detect_password_manager(home, check_path=False))
            bw = home / "AppData" / "Local" / "Programs" / "Bitwarden" / "Bitwarden.exe"
            bw.parent.mkdir(parents=True)
            bw.write_text("", encoding="utf-8")
            found = yap_setup.detect_password_manager(home, check_path=False)
            self.assertIsNotNone(found)
            self.assertEqual(found["label"], "Bitwarden")
            plan = yap_setup.build_plan(["codex"], "markdown", home)
            self.assertEqual(plan["version"], "1.1.2")
            self.assertEqual(plan["options"]["password_manager"], "Bitwarden")
            self.assertFalse(plan["options"]["obsidian_installed"])

            self.assertFalse(yap_setup.is_obsidian_installed(home, check_path=False))
            obsidian = home / "AppData" / "Local" / "Programs" / "Obsidian" / "Obsidian.exe"
            obsidian.parent.mkdir(parents=True)
            obsidian.write_text("", encoding="utf-8")
            self.assertTrue(yap_setup.is_obsidian_installed(home, check_path=False))

            lines: list[str] = []
            manager = yap_setup.ensure_password_helper(lines.append, home=home, dry_run=True)
            self.assertEqual(manager, "Bitwarden")
            self.assertTrue(any("never stores passwords" in line for line in lines))

        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            lines = []
            manager = yap_setup.ensure_password_helper(lines.append, home=home, dry_run=True)
            self.assertEqual(manager, "Bitwarden (planned)")
            self.assertTrue(any("winget install" in line and "Bitwarden.Bitwarden" in line for line in lines))
            lines = []
            self.assertTrue(yap_setup.ensure_obsidian(lines.append, home=home, dry_run=True))
            self.assertTrue(any("Obsidian.Obsidian" in line for line in lines))

    def test_sign_in_status_commands(self) -> None:
        fake = mock.Mock(returncode=0)
        with mock.patch.object(yap_setup, "which", return_value=r"C:\fake\codex.exe"), mock.patch.object(
            yap_setup.subprocess, "run", return_value=fake
        ) as run:
            self.assertTrue(yap_setup.agent_signed_in("codex"))
            args = run.call_args[0][0]
            self.assertEqual(args[-2:], ["login", "status"])
        fake.returncode = 1
        with mock.patch.object(yap_setup, "which", return_value=r"C:\fake\claude.exe"), mock.patch.object(
            yap_setup.subprocess, "run", return_value=fake
        ) as run:
            self.assertFalse(yap_setup.agent_signed_in("claude"))
            args = run.call_args[0][0]
            self.assertEqual(args[-2:], ["auth", "status"])
            self.assertTrue(args[0].lower().endswith("claude.exe"))
        with mock.patch.object(yap_setup, "which", return_value=None):
            self.assertFalse(yap_setup.agent_signed_in("codex"))
        self.assertIsNone(yap_setup.agent_signed_in("freebuff"))

    def test_worker_writes_profile_registers_vault_and_reports_sign_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            out: "queue.Queue[tuple[str, object]]" = queue.Queue()
            with mock.patch.object(yap_setup, "install_agent_app", return_value={"ok": True}) as install_app, mock.patch.object(
                yap_setup, "ensure_password_helper", return_value="Bitwarden"
            ), mock.patch.object(yap_setup, "ensure_obsidian", return_value=True), mock.patch.object(
                yap_setup, "agent_signed_in", return_value=False
            ):
                yap_tui._worker(
                    ["codex"],
                    "obsidian",
                    False,
                    home,
                    out,
                    profile={"name": "Mike", "work": "Mechanical engineer", "help_with": "Medical devices"},
                    password_helper=True,
                )
            install_app.assert_called_once()
            events = []
            while not out.empty():
                events.append(out.get_nowait())
            done = [e[1] for e in events if e[0] == "done"][0]
            self.assertTrue(done["ok"], events)
            self.assertEqual(done["manager"], "Bitwarden")
            self.assertEqual(done["login"], {"codex": False})
            vault = home / "YapVault"
            self.assertTrue((vault / "Rules" / "About me.md").exists())
            about = (vault / "Rules" / "About me.md").read_text(encoding="utf-8")
            self.assertIn("Mike", about)
            self.assertIn("Bitwarden", about)
            context = (vault / "BRAIN_CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("Mechanical engineer", context)
            obsidian_json = home / "AppData" / "Roaming" / "obsidian" / "obsidian.json"
            self.assertTrue(obsidian_json.exists())
            data = json.loads(obsidian_json.read_text(encoding="utf-8"))
            self.assertIn(str(vault.resolve()), [v["path"] for v in data["vaults"].values()])
            rules = (home / ".codex" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn(str(vault), rules)

    def test_yap_signin_dry_run_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "yap.py"), "signin", "codex", "--dry-run"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("codex login", proc.stdout)
        proc2 = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "yap.py"), "signin", "claude", "--dry-run"],
            capture_output=True,
            text=True,
        )
        self.assertIn("claude auth login", proc2.stdout)


if __name__ == "__main__":
    unittest.main()
