import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import status_board as sb  # noqa: E402

TPL = Path(__file__).resolve().parents[2] / "skills/ai-starting-setup/assets/project/92 Status log/01 Board.md"

BOARD = """---
type: status
project: "04 Test"
open: 0
---
# Board · 04 Test

## M2 · Rollout
| # | Task | St | 💬 You | Result → next | Learn |
|---|---|---|---|---|---|
| 4 | Write the script | 🔨 | | | |
| 3 | Plan it | ✅ | make it short | approved → #4 | |
| 2 | Old idea | 🔀 | do the news first | → #4 | [F](../91%20Findings.md) |

## M1 · Setup
| # | Task | St | 💬 You | Result → next | Learn |
|---|---|---|---|---|---|
| 1 | Ask owner | 🙋 | | | |
| 5 | Too heavy | ❌ | no | dropped | [L](x.md) |
"""


def run(*argv):
    buf = StringIO()
    with redirect_stdout(buf):
        rc = sb.main(list(argv))
    return rc, json.loads(buf.getvalue())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name)
        self.proj = self.vault / "Projects/04 Test"
        (self.proj / sb.SLOT).mkdir(parents=True)
        self.board = self.proj / sb.SLOT / sb.BOARD
        self.board.write_text(BOARD, encoding="utf-8")
        (self.proj / sb.START).write_text('---\ntype: project\nnext_step: "old"\n---\n# Test\n', encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()


class Parse(Base):
    def test_parse_and_check_ok(self):
        rows, errs = sb.parse_board(BOARD)
        self.assertEqual(errs, [])
        self.assertEqual([r.id for r in rows], [4, 3, 2, 1, 5])
        self.assertEqual(rows[0].group, "M2 · Rollout")
        self.assertEqual(sb.check_rows(rows), [])
        rc, out = run("check", "--vault", str(self.vault))
        self.assertEqual(rc, 0)
        self.assertEqual(out["boards"][0]["rows"], 5)

    def test_check_errors(self):
        bad = BOARD.replace("| 5 | Too heavy | ❌ | no | dropped | [L](x.md) |", "| 4 | Too heavy | ❌ | no | dropped | |")
        bad = bad.replace("approved → #4", "approved → #9").replace("| 1 | Ask owner | 🙋 |", "| 1 | Ask owner | 🤷 |")
        errs = sb.check_rows(sb.parse_board(bad)[0])
        text = "\n".join(errs)
        self.assertIn("#4 used twice", text)
        self.assertIn("→ #9 does not exist", text)
        self.assertIn("needs a Learn link", text)
        self.assertIn("unknown status", text)

    def test_hash_outside_arrow_and_fences(self):
        rows, _ = sb.parse_board("| 3 | x | ✅ | | PR #12 merged → #3 | |\n```\n| 9 | fenced | ⏳ | | | |\n```\n")
        self.assertEqual([r.id for r in rows], [3])
        self.assertEqual(sb.check_rows(rows), [])
        self.assertEqual(sb.next_ids("done → #4, #5"), [4, 5])

    def test_frontmatter_edges(self):
        self.assertEqual(sb.split_frontmatter("---\n---\nbody\n"), ("", "body\n"))
        self.assertEqual(sb.split_frontmatter("---\na: 1\n----\nb: 2\n---\nx")[0], "a: 1\n----\nb: 2")
        out = sb.set_fields("---\nnext_step: >\n  long\n  more\nz: 1\n---\nB", {"next_step": "n"})
        self.assertEqual(out, '---\nnext_step: "n"\nz: 1\n---\nB')

    def test_variation_selector_and_pipes(self):
        rows, _ = sb.parse_board("| 7 | a \\| b | ⏸️ | | | |\n")
        self.assertEqual(rows[0].st, "⏸")
        self.assertEqual(rows[0].task, "a \\| b")
        self.assertEqual(sb.check_rows(rows), [])


class Counts(Base):
    def test_counts_and_next_step(self):
        rc, out = run("counts", "--vault", str(self.vault), "--date", "2026-12-04")
        self.assertEqual(rc, 0)
        text = self.board.read_text(encoding="utf-8")
        for line in ("open: 0", "working: 1", "needs_owner: 1", "done: 1", "rejected: 1", "refocused: 1",
                     'next: "#1 Ask owner"', "updated: 2026-12-04", 'project: "04 Test"'):
            self.assertIn(line, text)
        self.assertIn("| 4 | Write the script |", text)  # body untouched
        self.assertIn('next_step: "#1 Ask owner"', (self.proj / sb.START).read_text(encoding="utf-8"))
        rc, out = run("counts", "--vault", str(self.vault), "--date", "2026-12-04")
        self.assertEqual(out["boards"][0]["changed"], [])  # idempotent

    def test_dry_run_writes_nothing(self):
        run("counts", "--vault", str(self.vault), "--dry-run")
        self.assertEqual(self.board.read_text(encoding="utf-8"), BOARD)


class Export(Base):
    def test_export_merges_existing(self):
        out = self.vault / "Tracker checklist.json"
        out.write_text(json.dumps({"name": "Test", "groups": [{"id": 7, "title": "M1 · Setup", "slug": "setup", "steps": [
            {"id": 1, "label": "old", "state": "Open", "status": "planned", "evidence": "e1", "note": "stale",
             "agents": [{"name": "Claude"}]}]}]}), encoding="utf-8")
        rc, res = run("export", "--project", str(self.proj), "--out", str(out))
        self.assertEqual(rc, 0)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "Test")
        g = {x["title"]: x for x in data["groups"]}
        self.assertEqual(g["M1 · Setup"]["id"], 7)
        self.assertNotEqual(g["M2 · Rollout"]["id"], 7)
        s1 = g["M1 · Setup"]["steps"][0]
        self.assertEqual((s1["label"], s1["state"], s1["evidence"]), ("Ask owner", "Needs you", "e1"))
        self.assertIn("agents", s1)
        self.assertNotIn("note", s1)
        s5 = g["M1 · Setup"]["steps"][1]
        self.assertEqual((s5["state"], s5["status"], s5["learn"]), ("Rejected", "done", "[L](x.md)"))
        self.assertEqual(g["M1 · Setup"].get("slug"), "setup")
        s3 = g["M2 · Rollout"]["steps"][1]
        self.assertEqual(s3["next"], [4])
        self.assertIn("Owner: make it short", s3["note"])

    def test_export_refuses_bad_board(self):
        self.board.write_text(BOARD.replace("🔨", "??"), encoding="utf-8")
        rc, res = run("export", "--project", str(self.proj), "--out", str(self.vault / "x.json"))
        self.assertEqual(rc, 1)
        self.assertFalse((self.vault / "x.json").exists())


class Seed(Base):
    def test_seed_from_checklist(self):
        p = self.vault / "Projects/05 New"
        p.mkdir(parents=True)
        src = self.vault / "c.json"
        src.write_text(json.dumps({"groups": [{"id": 0, "title": "Setup", "steps": [
            {"id": 1, "label": "A | B", "state": "Done", "status": "done", "evidence": "PR 1"},
            {"id": 2, "label": "C", "state": "Validating", "status": "dev"}]}]}), encoding="utf-8")
        rc, res = run("seed", "--project", str(p), "--from-json", str(src), "--template", str(TPL))
        self.assertEqual(rc, 0)
        text = (p / sb.SLOT / sb.BOARD).read_text(encoding="utf-8")
        self.assertIn("# Board · 05 New", text)
        self.assertIn("| 1 | A \\| B | ✅ |  | PR 1 |  |", text)
        self.assertIn("done: 1", text)
        rows, errs = sb.parse_board(text)
        self.assertEqual((len(rows), errs, sb.check_rows(rows)), (2, [], []))
        rc, res = run("seed", "--project", str(p), "--from-json", str(src), "--template", str(TPL))
        self.assertEqual(rc, 2)  # never overwrites


class GitBase(Base):
    def test_changed_row_needs_log_entry(self):
        def git(*a):
            subprocess.run(["git", "-C", str(self.vault)] + list(a), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        git("init", "-q")
        git("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
        self.board.write_text(BOARD.replace("| 4 | Write the script | 🔨 | |", "| 4 | Write the script | ✅ | ok now |"),
                              encoding="utf-8")
        rc, out = run("check", "--vault", str(self.vault), "--base", "HEAD")
        self.assertEqual(rc, 1)
        self.assertIn("#4 changed", out["boards"][0]["errors"][0])
        self.assertEqual(out["boards"][0]["owner_comment_changed"], [4])
        (self.proj / sb.SLOT / sb.LOG).write_text("### 2026-12-04 10:00 · #3 #4 · Claude · 🔨 → ✅\n", encoding="utf-8")
        rc, out = run("check", "--vault", str(self.vault), "--base", "HEAD")
        self.assertEqual(rc, 0)


class Template(unittest.TestCase):
    def test_template_board_is_valid(self):
        rows, errs = sb.parse_board(TPL.read_text(encoding="utf-8"))
        self.assertEqual((rows, errs), ([], []))


if __name__ == "__main__":
    unittest.main()
