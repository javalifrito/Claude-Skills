import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_release as b  # noqa: E402

ROOT = b.ROOT


def skill_names():
    return sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


class BuildReleaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "dist"

    def tearDown(self):
        self.tmp.cleanup()

    def test_each_skill_zip_has_top_folder(self):
        b.build(self.out)
        names = skill_names()
        self.assertTrue(names)
        for n in names:
            with zipfile.ZipFile(str(self.out / (n + ".zip"))) as z:
                members = z.namelist()
                self.assertIn(n + "/SKILL.md", members)
                self.assertTrue(all(m.startswith(n + "/") for m in members), n)

    def test_no_junk_and_full_zip_contents(self):
        b.build(self.out)
        for z in self.out.glob("*.zip"):
            for m in zipfile.ZipFile(str(z)).namelist():
                self.assertNotIn("__pycache__", m)
                self.assertFalse(m.endswith(".pyc") or m.endswith(".DS_Store"), m)
                self.assertFalse(m.startswith("dist/") or ".git/" in m, m)
        full = zipfile.ZipFile(str(self.out / "javali-skills-full.zip")).namelist()
        for need in ("tools/sync_skills.py", "shared-skills.json", "CATALOG.md", "install.sh"):
            self.assertIn(need, full)

    def test_deterministic(self):
        b.build(self.out)
        first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.out.iterdir()}
        shutil.rmtree(str(self.out))
        b.build(self.out)
        second = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.out.iterdir()}
        self.assertEqual(first, second)

    def test_sums_match(self):
        b.build(self.out)
        lines = (self.out / "SHA256SUMS.txt").read_text().splitlines()
        self.assertEqual(len(lines), len(skill_names()) + 1)
        for line in lines:
            digest, name = line.split("  ")
            self.assertEqual(digest, hashlib.sha256((self.out / name).read_bytes()).hexdigest())

    def test_name_mismatch_exits_1(self):
        root = Path(self.tmp.name) / "repo"
        d = root / "skills" / "foo"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: bar\ndescription: x\n---\n")
        with self.assertRaises(ValueError):
            b.build(self.out, root)

    def test_install_sh_syntax(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash not available")
        r = subprocess.run([bash, "-n", str(ROOT / "install.sh")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
