import pathlib
import tempfile
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import checkpoint_engine  # noqa: E402
from adapters.antigravity import agy_hook  # noqa: E402


class TestCheckpointRestoreOnce(unittest.TestCase):
    def test_restore_once_and_secret_redaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            vault.mkdir()
            (vault / "BRAIN_CONTEXT.md").write_text("# BRAIN_CONTEXT\nCompact summary.", encoding="utf-8")

            fake_secret = "sk-" + "a" * 24
            stop_payload = {
                "hookEventName": "Stop",
                "conversationId": "conv-123",
                "cwd": str(vault),
                "lastUserInput": f"Finished step 1 with token={fake_secret}",
                "modelName": "gemini-helium-medium",
                "timestamp": "2026-12-20T00:00:00Z",
            }
            out_stop = agy_hook.handle_payload(stop_payload, vault=vault)
            self.assertEqual(out_stop, {})

            start_payload = {
                "hookEventName": "SessionStart",
                "conversationId": "conv-123",
                "cwd": str(vault),
                "timestamp": "2026-12-20T00:01:00Z",
            }
            first_start = agy_hook.handle_payload(start_payload, vault=vault)
            msg1 = first_start["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("AGENT_STACK_ANTIGRAVITY_ACTIVE", msg1)
            self.assertIn("checkpoint (gen 1)", msg1)
            self.assertNotIn(fake_secret, msg1)
            self.assertIn("[REDACTED]", msg1)

            second_start = agy_hook.handle_payload(start_payload, vault=vault)
            msg2 = second_start["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertNotIn("checkpoint (gen 1)", msg2)

    def test_different_session_does_not_restore_other_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vault = pathlib.Path(tmp) / "vault"
            vault.mkdir()
            checkpoint_engine.handle_event(
                {"hook_event_name": "Stop", "session_id": "s1", "cwd": str(vault), "summary": "private s1"},
                vault=vault,
                client="copilot",
            )
            res = checkpoint_engine.handle_event(
                {"hook_event_name": "SessionStart", "session_id": "s2", "cwd": str(vault)},
                vault=vault,
                client="copilot",
            )
            self.assertFalse(res["restored"])
            self.assertNotIn("private s1", res["additionalContext"])


if __name__ == "__main__":
    unittest.main()
