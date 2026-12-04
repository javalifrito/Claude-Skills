import datetime as dt
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ai_log  # noqa: E402

NOW = dt.datetime(2026, 12, 4, 6, 30)


class AiLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name) / "vault"
        self.vault.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_ev(self, ev, *extra):
        return ai_log.main(["--vault", str(self.vault), "--strict"] + list(extra),
                           stdin=io.StringIO(json.dumps(ev)), now=NOW)

    def log(self):
        f = self.vault / ai_log.LOG_DIR / "2026-12-04.md"
        return f.read_text() if f.exists() else ""

    def test_edit_in_vault_logs_relative_path(self):
        target = self.vault / "Projects" / "a.md"
        ev = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": "abcdef123456",
              "tool_input": {"file_path": str(target), "old_string": "secret", "new_string": "x"}}
        self.assertEqual(self.run_ev(ev), 0)
        self.assertIn("06:30 · claude-code · abcdef12 · edit · Projects/a.md", self.log())
        self.assertNotIn("secret", self.log())

    def test_read_tool_is_ignored(self):
        self.run_ev({"tool_name": "Read", "tool_input": {"file_path": "/x"}})
        self.assertEqual(self.log(), "")

    def test_outside_vault_uses_repo_name(self):
        repo = Path(self.tmp.name) / "repo"
        ev = {"tool_name": "Write", "cwd": str(repo), "tool_input": {"file_path": str(repo / "src" / "m.py")}}
        self.run_ev(ev, "--agent", "codex")
        self.assertIn("codex · - · write · repo:src/m.py", self.log())

    def test_stop_event(self):
        self.run_ev({"hook_event_name": "Stop", "session_id": "s1", "cwd": str(self.vault)})
        self.assertIn("turn-end · vault", self.log())

    def test_bad_input_never_breaks_the_hook(self):
        code = ai_log.main(["--vault", str(self.vault)], stdin=io.StringIO("not json"), now=NOW)
        self.assertEqual(code, 0)
        code = ai_log.main(["--vault", "/nope"], stdin=io.StringIO("{}"), now=NOW)
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
