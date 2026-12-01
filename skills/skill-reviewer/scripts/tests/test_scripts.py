import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SKILL = SCRIPTS.parent


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", str(SCRIPTS / script)] + [str(a) for a in args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def make_skill(root, name="demo", desc="Does a thing.", body="# Demo\n", fm_name=None):
    d = Path(root) / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        "---\nname: {}\ndescription: {}\n---\n{}".format(fm_name or name, desc, body))
    return d


class LintTests(unittest.TestCase):
    def test_ok(self):
        with tempfile.TemporaryDirectory() as t:
            d = make_skill(t)
            code, out = run("lint_skill.py", d)
            self.assertEqual(code, 0, out)
            self.assertIn("tokens", out)

    def test_name_mismatch_and_bad_chars(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(run("lint_skill.py", make_skill(t, "a", fm_name="b"))[0], 1)
            self.assertEqual(run("lint_skill.py", make_skill(t, "Bad_Name"))[0], 1)

    def test_description_rules(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(run("lint_skill.py", make_skill(t, "a", desc="uses <b> tags"))[0], 1)
            self.assertEqual(run("lint_skill.py", make_skill(t, "b", desc="x" * 1025))[0], 1)

    def test_missing_front_matter_and_ref(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "nofm"
            d.mkdir()
            (d / "SKILL.md").write_text("# no front matter\n")
            self.assertEqual(run("lint_skill.py", d)[0], 1)
            d2 = make_skill(t, "refs", body="See `references/missing.md`.\n")
            code, out = run("lint_skill.py", d2)
            self.assertEqual(code, 1)
            self.assertIn("missing.md", out)

    def test_token_warning(self):
        with tempfile.TemporaryDirectory() as t:
            d = make_skill(t, body="word " * 5000)
            code, out = run("lint_skill.py", d)
            self.assertEqual(code, 0)
            self.assertIn("WARN", out)


class PublicCheckTests(unittest.TestCase):
    def check(self, content, *args):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "f.md").write_text(content)
            return run("public_check.py", t, "--no-default-patterns", *args)

    def test_clean(self):
        code, out = self.check("Hello, see ~/.agents and /Users/<name>/x, a@example.com\n")
        self.assertEqual(code, 0, out)

    def test_email_and_paths(self):
        self.assertEqual(self.check("mail " + "jo" + "e@corp" + ".io\n")[0], 1)
        self.assertEqual(self.check("path /Users/" + "alice/Documents\n")[0], 1)
        self.assertEqual(self.check("path /home/" + "bob/x\n")[0], 1)
        self.assertEqual(self.check("path C:\\Users\\" + "carol\\x\n")[0], 1)

    def test_secrets(self):
        self.assertEqual(self.check("api_key = " + "abcd1234" * 3 + "\n")[0], 1)
        self.assertEqual(self.check("-----BEGIN RSA " + "PRIVATE KEY-----\n")[0], 1)
        self.assertEqual(self.check("t: ghp_" + "A1b2C3d4" * 4 + "\n")[0], 1)
        self.assertEqual(self.check("hash = " + "ab" * 20 + "\n")[0], 1)

    def test_user_patterns(self):
        self.assertEqual(self.check("my secret word zebrafish\n", "--extra-pattern", "zebra[a-z]+")[0], 1)
        with tempfile.TemporaryDirectory() as t:
            pf = Path(t) / "p.txt"
            pf.write_text("# comment\nquokka\n")
            d = Path(t) / "d"
            d.mkdir()
            (d / "a.md").write_text("a Quokka here\n")
            code, out = run("public_check.py", d, "--patterns-file", pf)
            self.assertEqual(code, 1, out)

    def test_pinned_commit_not_flagged(self):
        sha = "ab12" * 10
        for line in ('"ref": "%s",\n' % sha, "ref: %s\n" % sha, "sha: '%s'\n" % sha,
                     '  "commit": "%s"\n' % sha):
            code, out = self.check(line)
            self.assertEqual(code, 0, line + out)
        self.assertEqual(self.check("hash = " + sha + "\n")[0], 1)
        self.assertEqual(self.check("token: " + sha + "\n")[0], 1)

    def test_skips_tool_dirs(self):
        with tempfile.TemporaryDirectory() as t:
            for d in (".claude", ".git", "dist", "__pycache__", ".venv"):
                (Path(t) / d).mkdir()
                (Path(t) / d / "f.md").write_text("mail " + "jo" + "e@corp" + ".io\n")
            code, out = run("public_check.py", t, "--no-default-patterns")
            self.assertEqual(code, 0, out)

    def test_redacts_secret_output(self):
        secret = "ghp_" + "Zz9Yy8Xx" * 4
        code, out = self.check("t: " + secret + "\n")
        self.assertEqual(code, 1)
        self.assertNotIn(secret, out)


class InventoryTests(unittest.TestCase):
    def test_table_links_and_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t)
            vendor = home / "vendor" / "shared"
            vendor.mkdir(parents=True)
            (vendor / "SKILL.md").write_text("---\nname: shared\ndescription: x\n---\n")
            hub = home / ".agents" / "skills"
            hub.mkdir(parents=True)
            (hub / "shared").symlink_to(vendor)
            claude = home / ".claude" / "skills"
            claude.mkdir(parents=True)
            (claude / "shared").symlink_to(hub / "shared")
            for tool_dir in (home / ".codex" / "skills", home / ".gemini" / "skills"):
                s = tool_dir / "dup"
                s.mkdir(parents=True)
                (s / "SKILL.md").write_text("---\nname: dup\ndescription: same\n---\n")
            code, out = run("inventory.py", "--home", home)
            self.assertEqual(code, 0, out)
            self.assertIn("| Skill | Path | Source | Last useful | Verdict | Overlap or disposition |", out)
            self.assertIn("[HUB]", out)
            self.assertIn("[LINK->hub]", out)
            self.assertIn("[REAL] same content as", out)
            self.assertIn("| ? |", out)
            code, out = run("inventory.py", "--home", home, "--tool", "claude", "--json")
            self.assertEqual(code, 0)
            self.assertIn('"kind": "LINK->hub"', out)

    def test_hub_real_folder_and_system(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t)
            body = "---\nname: {}\ndescription: x\n---\n"
            hub = home / ".agents" / "skills"
            (hub / "mine").mkdir(parents=True)
            (hub / "mine" / "SKILL.md").write_text(body.format("mine"))
            (hub / ".system" / "builtin").mkdir(parents=True)
            (hub / ".system" / "builtin" / "SKILL.md").write_text(body.format("builtin"))
            copy = home / ".claude" / "skills" / "mine"
            copy.mkdir(parents=True)
            (copy / "SKILL.md").write_text(body.format("mine"))
            code, out = run("inventory.py", "--home", home, "--json")
            self.assertEqual(code, 0, out)
            import json
            rows = {(r["tool"], r["name"]): r for r in json.loads(out)}
            self.assertEqual(rows[("codex", "mine")]["kind"], "HUB")
            self.assertEqual(rows[("codex", "builtin")]["kind"], "SYSTEM")
            self.assertEqual(rows[("claude", "mine")]["kind"], "REAL")
            code, out = run("inventory.py", "--home", home)
            self.assertIn("duplicate of canonical HUB copy `~/.agents/skills/mine`", out)
            self.assertIn("[SYSTEM] tool built-in", out)
            self.assertIn("1 REAL", out)

    def test_empty_home(self):
        with tempfile.TemporaryDirectory() as t:
            code, out = run("inventory.py", "--home", t)
            self.assertEqual(code, 0)
            self.assertIn("0 skills", out)


class SelfTests(unittest.TestCase):
    def test_skill_passes_lint(self):
        code, out = run("lint_skill.py", SKILL)
        self.assertEqual(code, 0, out)

    def test_skill_passes_public_check(self):
        code, out = run("public_check.py", SKILL, "--no-default-patterns")
        self.assertEqual(code, 0, out)

    def test_codex_explicit_only(self):
        text = (SKILL / "agents" / "openai.yaml").read_text()
        self.assertIn("allow_implicit_invocation: false", text)
        self.assertNotIn("disable-model-invocation", (SKILL / "SKILL.md").read_text().split("---")[1])


if __name__ == "__main__":
    unittest.main()
