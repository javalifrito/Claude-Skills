import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sync_skills as s  # noqa: E402


def make_skill(folder: Path, name: str) -> Path:
    d = folder / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: {}\ndescription: x\n---\n".format(name))
    return d


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / ".claude").mkdir()
        vendor = self.home / ".agents" / "vendor"
        make_skill(vendor / "obra__superpowers" / "skills", "brainstorming")
        make_skill(vendor / "obra__superpowers" / "skills", "writing-plans")
        make_skill(vendor / "rebelytics__obs" / "skills", "task-observer")
        self.cfg = self.home / "cfg.json"
        self.cfg.write_text(json.dumps({
            "hub": "~/.agents/skills",
            "vendor_dir": "~/.agents/vendor",
            "targets": [
                {"tool": "Claude Code", "dir": "~/.claude/skills", "when": "~/.claude"},
                {"tool": "Antigravity", "dir": "~/.gemini/config/skills", "when": "~/.gemini/config"},
            ],
            "sources": [
                {"name": "superpowers", "repo": "https://github.com/obra/superpowers",
                 "ref": "a" * 40, "path": "skills"},
                {"name": "task-observer", "repo": "https://github.com/rebelytics/obs",
                 "ref": "b" * 40, "path": "skills/task-observer"},
            ],
        }))

    def tearDown(self):
        self.tmp.cleanup()

    def sync(self, *flags):
        return s.run(["--no-fetch"] + list(flags), home=self.home, config=self.cfg)

    def test_links_hub_and_present_tools_only(self):
        n, log = self.sync()
        hub = self.home / ".agents" / "skills"
        self.assertGreaterEqual(n, 3)
        self.assertTrue((hub / "task-observer" / "SKILL.md").is_file())
        cl = self.home / ".claude" / "skills" / "brainstorming"
        self.assertTrue(cl.is_symlink())
        self.assertEqual(os.readlink(str(cl)), str(hub / "brainstorming"))
        self.assertFalse((self.home / ".gemini").exists())
        self.assertTrue(any(l.startswith("absent  Antigravity") for l in log))

    def test_idempotent(self):
        self.sync()
        _, log = self.sync()
        self.assertEqual([l for l in log if not l.startswith(("absent", "local"))], [])

    def test_dry_run_changes_nothing(self):
        self.sync("--dry-run")
        self.assertFalse((self.home / ".agents" / "skills").exists())

    def test_real_folder_kept_unless_adopt(self):
        real = make_skill(self.home / ".claude" / "skills", "writing-plans")
        _, log = self.sync()
        self.assertFalse(real.is_symlink())
        self.assertTrue(any(l.startswith("SKIP") for l in log))
        self.sync("--adopt")
        self.assertTrue(real.is_symlink())
        trashed = list((self.home / ".agents" / "trash").rglob("writing-plans/SKILL.md"))
        self.assertEqual(len(trashed), 1)

    def test_prunes_only_own_links(self):
        self.sync()
        other = self.home / ".claude" / "skills" / "my-own"
        other.symlink_to(self.home / "elsewhere")
        import shutil
        shutil.rmtree(str(self.home / ".agents" / "vendor" / "rebelytics__obs"))
        self.sync()
        self.assertFalse((self.home / ".claude" / "skills" / "task-observer").is_symlink())
        self.assertTrue(other.is_symlink())

    def test_reports_local_only_skills(self):
        make_skill(self.home / ".claude" / "skills", "codex-web-helper")
        _, log = self.sync()
        self.assertTrue(any(l.startswith("local") and "codex-web-helper" in l for l in log))

    def test_duplicate_names_fail(self):
        make_skill(self.home / ".agents" / "vendor" / "rebelytics__obs" / "skills", "brainstorming")
        cfg = json.loads(self.cfg.read_text())
        cfg["sources"][1]["path"] = "skills"
        self.cfg.write_text(json.dumps(cfg))
        with self.assertRaises(SystemExit):
            self.sync()


if __name__ == "__main__":
    unittest.main()
