import json
import pathlib
import queue
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import yap_tui  # noqa: E402
import yap_setup  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class TestYapTui(unittest.TestCase):
    def test_agent_keys_toggle_select_and_advance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["selected"] = set()
            state["cursor"] = 0
            self.assertEqual(yap_tui.handle_agents_key(state, "space"), None)
            self.assertEqual(state["selected"], {"codex"})
            self.assertEqual(yap_tui.handle_agents_key(state, "down"), None)
            self.assertEqual(state["cursor"], 1)
            self.assertEqual(yap_tui.handle_agents_key(state, "space"), None)
            self.assertEqual(state["selected"], {"codex", "claude"})
            self.assertEqual(yap_tui.handle_agents_key(state, "enter"), "next")
            self.assertEqual(state["screen"], "options")
            self.assertEqual(yap_tui.handle_agents_key(state, "escape"), "quit")

            state["screen"] = "agents"
            state["selected"] = set()
            self.assertIsNone(yap_tui.handle_agents_key(state, "enter"))
            self.assertIn("Pick at least one", state["message"])

    def test_option_and_about_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["screen"] = "options"
            state["option_cursor"] = 0
            state["brain_mode"] = "markdown"
            self.assertIsNone(yap_tui.handle_options_key(state, "left"))
            self.assertEqual(state["brain_mode"], "obsidian")
            self.assertIsNone(yap_tui.handle_options_key(state, "right"))
            self.assertEqual(state["brain_mode"], "markdown")

            yap_tui.handle_options_key(state, "down")
            self.assertEqual(state["option_cursor"], 1)
            password = state["password_helper"]
            yap_tui.handle_options_key(state, "space")
            self.assertEqual(state["password_helper"], not password)

            yap_tui.handle_options_key(state, "down")
            self.assertEqual(state["option_cursor"], 2)
            voice = state["voice"]
            yap_tui.handle_options_key(state, "space")
            self.assertEqual(state["voice"], not voice)

            self.assertEqual(yap_tui.handle_options_key(state, "enter"), "next")
            self.assertEqual(state["screen"], "about")
            self.assertEqual(state["about_cursor"], 0)
            # Enter moves through the three fields, then starts the install.
            self.assertIsNone(yap_tui.handle_about_key(state, "enter"))
            self.assertEqual(state["about_cursor"], 1)
            self.assertIsNone(yap_tui.handle_about_key(state, "enter"))
            self.assertEqual(state["about_cursor"], 2)
            self.assertEqual(yap_tui.handle_about_key(state, "enter"), "install")
            self.assertEqual(state["screen"], "installing")

            state["screen"] = "about"
            self.assertEqual(yap_tui.handle_about_key(state, "escape"), "back")
            self.assertEqual(state["screen"], "options")
            self.assertEqual(yap_tui.handle_options_key(state, "escape"), "back")
            self.assertEqual(state["screen"], "agents")

    def test_about_text_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["screen"] = "about"
            for ch in "Mike":
                yap_tui.handle_about_key(state, ch)
            self.assertEqual(state["profile"]["name"], "Mike")
            yap_tui.handle_about_key(state, "backspace")
            self.assertEqual(state["profile"]["name"], "Mik")
            yap_tui.handle_about_key(state, "tab")
            self.assertEqual(state["about_cursor"], 1)
            for ch in "Mechanical Engineer":
                yap_tui.handle_about_key(state, ch)
            self.assertEqual(state["profile"]["work"], "Mechanical Engineer")
            yap_tui.handle_about_key(state, "up")
            self.assertEqual(state["about_cursor"], 0)
            text = "\n".join(ANSI.sub("", line) for line in yap_tui.render_frame(state, 100, 32))
            self.assertIn("So your agent knows you", text)
            self.assertIn("Mechanical Engineer", text)
            self.assertNotIn("[/]", text)

    def test_frames_render_without_raw_markup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["selected"] = {"codex", "claude"}
            state["done_choices"] = [("quit", "Quit")]
            for screen in ("agents", "options", "about", "installing", "done"):
                state["screen"] = screen
                if screen == "installing":
                    state["steps"] = [("Codex", "ok"), ("Claude Code", "running")]
                    state["log"] = ["$ npm install -g @openai/codex"]
                frame = yap_tui.render_frame(state, 100, 30)
                self.assertEqual(len(frame), 30)
                plain = "\n".join(ANSI.sub("", line) for line in frame)
                self.assertNotIn("[o]", plain)
                self.assertNotIn("[/]", plain)
                self.assertIn("YAP", plain)
                self.assertIn("╭", plain)
                for line in plain.splitlines():
                    self.assertLessEqual(len(line), 100)
            state["screen"] = "agents"
            text = "\n".join(ANSI.sub("", line) for line in yap_tui.render_frame(state, 100, 30))
            for label in ("Codex", "Claude Code", "Freebuff", "GitHub Copilot", "Antigravity"):
                self.assertIn(label, text)

    def test_dry_run_worker_makes_no_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            out: "queue.Queue[tuple[str, object]]" = queue.Queue()
            old_which = yap_setup.which
            yap_setup.which = lambda cmd: None
            try:
                yap_tui._worker(["codex"], "markdown", True, home, out)
            finally:
                yap_setup.which = old_which
            events = []
            while not out.empty():
                events.append(out.get_nowait())
            done = [event[1] for event in events if event[0] == "done"]
            self.assertEqual(len(done), 1)
            self.assertTrue(done[0]["ok"])
            self.assertFalse((home / ".yap").exists())
            self.assertFalse((home / "YapBrain").exists())
            logs = [event[1] for event in events if event[0] == "log"]
            self.assertTrue(any("dry-run" in entry for entry in logs))

    def test_run_tui_uses_command_line_args(self) -> None:
        # Regression: --dry-run and --home were ignored when run as a script,
        # so a dev "dry run" did a real install into the real profile.
        with tempfile.TemporaryDirectory() as tmp:
            seen: dict[str, object] = {}
            original = yap_tui.new_state

            def spy(home: pathlib.Path, dry_run: bool = False) -> dict[str, object]:
                seen["home"] = home
                seen["dry_run"] = dry_run
                return original(home, dry_run)

            with mock.patch.object(sys, "argv", ["yap_tui.py", "--dry-run", "--home", tmp]), mock.patch.object(
                yap_tui, "new_state", side_effect=spy
            ), mock.patch.object(yap_tui, "_read_key", return_value="escape"), mock.patch.object(
                yap_tui, "_enter_screen"
            ), mock.patch.object(yap_tui, "_leave_screen"), mock.patch.object(yap_tui, "_draw"):
                rc = yap_tui.run_tui(ROOT)
            self.assertEqual(rc, 0)
            self.assertTrue(seen["dry_run"])
            self.assertEqual(seen["home"], pathlib.Path(tmp).resolve())

    def test_run_install_handles_worker_messages(self) -> None:
        # Regression: the live TUI crashed on Enter after About you because
        # _run_install unpacked 3-item step messages as (kind, payload).
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["selected"] = {"codex", "claude"}
            state["brain_mode"] = "markdown"
            state["password_helper"] = True
            state["profile"] = {"name": "Mike", "work": "Mechanical engineer", "help_with": "SolidWorks"}
            old_which = yap_setup.which
            yap_setup.which = lambda cmd: None
            try:
                yap_tui._run_install(state)
            finally:
                yap_setup.which = old_which
            self.assertEqual(state["screen"], "done")
            self.assertEqual(state["error"], "")
            self.assertTrue(state["result"]["ok"])
            labels = [label for label, _ in state["steps"]]
            self.assertIn("Codex", labels)
            self.assertIn("Claude Code", labels)
            self.assertIn("Rules, skills and Brain", labels)
            self.assertEqual(state["done_choices"], [("quit", "Quit")])

    def test_run_install_does_not_hang_if_worker_stops(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = yap_tui.new_state(pathlib.Path(tmp), dry_run=True)
            state["selected"] = {"codex"}
            old_worker = yap_tui._worker
            yap_tui._worker = lambda *a, **k: None
            try:
                yap_tui._run_install(state)
            finally:
                yap_tui._worker = old_worker
            self.assertEqual(state["screen"], "done")
            self.assertTrue(state["error"])
            self.assertFalse(state["result"]["ok"])

    def test_plan_and_version_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "yap.py"),
                    "plan",
                    "--clients",
                    "codex,claude",
                    "--brain",
                    "markdown",
                    "--home",
                    tmp,
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            plan = json.loads(proc.stdout)
            self.assertEqual(plan["version"], "1.1.1")
            self.assertEqual(plan["clients"], ["codex", "claude"])
            self.assertTrue(plan["brain_dir"].endswith("YapBrain"))
            self.assertEqual([s["client"] for s in plan["steps"] if s["kind"] == "app"], ["codex", "claude"])

        version = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "yap.py"), "version"], capture_output=True, text=True
        )
        self.assertEqual(version.returncode, 0)
        self.assertIn("1.1.1", version.stdout)

    def test_setup_plan_and_dry_run_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = yap_setup.build_plan(["codex", "freebuff"], "obsidian", pathlib.Path(tmp))
            self.assertEqual(plan["brain_mode"], "obsidian")
            self.assertTrue(plan["brain_dir"].endswith("YapVault"))
            lines: list[str] = []
            res = yap_setup.install_agent_app("codex", lines.append, dry_run=True)
            self.assertTrue(res["ok"])
            self.assertTrue(any("dry-run" in line or "already installed" in line for line in lines))
            lines.clear()
            res = yap_setup.install_agent_app("antigravity", lines.append, dry_run=True)
            self.assertTrue(res.get("skipped"))


if __name__ == "__main__":
    unittest.main()
