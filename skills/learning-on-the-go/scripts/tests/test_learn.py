"""Tests for learn.py: catalog, plan, cards, levels, quiz, profile resolution, atomic write.

Run: python3 -m unittest discover -s skills/learning-on-the-go/scripts/tests -v
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import learn  # noqa: E402

REAL = HERE.parent.parent / "assets" / "concepts.md"

SMALL = """# Header

```
## git.fake
Q: this fenced example must be ignored
```

## a.one
area: Test
needs:
L1: one text.
L2: two text.
L3: three text.
Q: Which? | wrong | right (*) | wrong too
A: Because right.

## a.two
area: Test
needs: a.one
L1: two one.
L2: two two.
L3: two three.
Q: Which two? | yes (*) | no
A: Because yes.

## a.three
area: Test
needs: a.two, a.one
L1: three one.
L2: three two.
L3: three three.
Q: Which three? | no | no2 | yes (*)
A: Because three.
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cat = self.root / "concepts.md"
        self.cat.write_text(SMALL, encoding="utf-8")
        self.profile = self.root / "p" / "profile.json"
        self.home = self.root / "home"
        self.home.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *argv, catalog=None, env=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = learn.main(["--profile", str(self.profile), "--catalog", str(catalog or self.cat)] + list(argv),
                            home=self.home, env=env or {})
        return rc, out.getvalue(), err.getvalue()

    def prof(self):
        return json.loads(self.profile.read_text(encoding="utf-8"))

    def set_mode(self, m="explain"):
        self.assertEqual(self.run_cmd("mode", m)[0], 0)


class CatalogTests(Base):
    def test_real_catalog_has_41_and_validates(self):
        cat = learn.parse_catalog(REAL)
        self.assertEqual(len(cat), 41)
        self.assertEqual(learn.catalog_problems(cat), [])
        rc, out, _ = self.run_cmd("validate", catalog=REAL)
        self.assertEqual((rc, out.strip()), (0, "OK (41 concepts)"))
        for c in cat.values():
            self.assertEqual(len(c["options"]), 3, c["id"])

    def test_small_catalog_parses_and_ignores_header_fence(self):
        cat = learn.parse_catalog(self.cat)
        self.assertEqual(list(cat), ["a.one", "a.two", "a.three"])
        self.assertEqual(cat["a.one"]["right"], 1)
        self.assertEqual(cat["a.three"]["needs"], ["a.two", "a.one"])

    def test_two_right_answers_reports_line(self):
        self.cat.write_text(SMALL.replace("wrong | right (*) | wrong too", "wrong (*) | right (*) | x"), encoding="utf-8")
        rc, _, err = self.run_cmd("status")
        self.assertEqual(rc, 2)
        self.assertIn("line", err)
        self.assertIn("exactly one", err)

    def test_missing_field_and_unknown_need_and_cycle(self):
        self.cat.write_text(SMALL.replace("A: Because right.\n", ""), encoding="utf-8")
        self.assertEqual(self.run_cmd("status")[0], 2)
        self.cat.write_text(SMALL.replace("needs: a.one\n", "needs: a.nope\n"), encoding="utf-8")
        rc, out, _ = self.run_cmd("validate")
        self.assertEqual(rc, 2)
        self.assertIn("a.nope", out)
        self.cat.write_text(SMALL.replace("area: Test\nneeds:\nL1: one", "area: Test\nneeds: a.three\nL1: one"),
                            encoding="utf-8")
        rc, out, _ = self.run_cmd("validate")
        self.assertEqual(rc, 2)
        self.assertIn("cycle", out)


class PlanTests(Base):
    def test_mode_off_prints_only_that(self):
        rc, out, _ = self.run_cmd("plan", "a.one")
        self.assertEqual((rc, out.strip()), (0, "Learning mode is off."))

    def test_order_prerequisites_first_and_unknown(self):
        self.set_mode()
        rc, out, _ = self.run_cmd("plan", "a.three", "a.two", "a.one", "zzz.x")
        self.assertEqual(rc, 0)
        self.assertIn("not in catalog: zzz.x (add a draft to your Inbox)", out)
        self.assertLess(out.index("- a.one"), out.index("- a.two"))
        self.assertLess(out.index("- a.two"), out.index("- a.three"))
        self.assertIn("Options: [Guide me from the basics] [I know these, go one level up] [Quick check] [Not now]", out)

    def test_cap_and_skips(self):
        self.set_mode()
        p = self.prof()
        p["max_cards_per_task"] = 1
        self.profile.write_text(json.dumps(p), encoding="utf-8")
        _, out, _ = self.run_cmd("plan", "a.three", "a.one")
        self.assertIn("- a.one", out)
        self.assertNotIn("- a.three", out)
        self.assertIn("Not this time (cap): a.three", out)
        self.run_cmd("mute", "a.one")
        self.run_cmd("did", "a.two")
        self.run_cmd("did", "a.two")
        _, out, _ = self.run_cmd("plan", "a.one", "a.two", "a.three")
        self.assertIn("Skipped (known or muted): a.one, a.two", out)
        self.assertIn("- a.three", out)


class LevelTests(Base):
    def test_card_progression(self):
        rc, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("📘 a.one · L1", out)
        self.assertIn("one text.", out)
        self.assertIn("[I know this] [Go deeper] [Ask] [Mute]", out)
        e = self.prof()["concepts"]["a.one"]
        self.assertEqual((e["level"], e["source"], e["seen"]), (1, "explained", 1))
        self.assertTrue(e["last"])
        _, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("L2", out)
        self.assertEqual(self.prof()["concepts"]["a.one"]["level"], 1)
        self.run_cmd("known", "a.one")
        _, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("L3", out)
        self.run_cmd("did", "a.one")
        self.run_cmd("did", "a.one")
        _, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("level 3", out)
        self.assertNotIn("📘", out)

    def test_deeper_keeps_level(self):
        _, out, _ = self.run_cmd("deeper", "a.one")
        self.assertIn("L1", out)
        _, out, _ = self.run_cmd("deeper", "a.one")
        self.assertIn("L1", out)  # level still 0, so next above is L1
        e = self.prof()["concepts"]["a.one"]
        self.assertEqual((e["level"], e["seen"]), (0, 2))

    def test_known_caps_at_2(self):
        for _ in range(4):
            self.assertEqual(self.run_cmd("known", "a.one", "a.two")[0], 0)
        p = self.prof()["concepts"]
        self.assertEqual((p["a.one"]["level"], p["a.one"]["source"]), (2, "known"))
        self.assertEqual(p["a.two"]["level"], 2)

    def test_did_reaches_3_after_two(self):
        self.run_cmd("did", "a.one")
        e = self.prof()["concepts"]["a.one"]
        self.assertEqual((e["level"], e["did"]), (0, 1))
        self.run_cmd("did", "a.one")
        e = self.prof()["concepts"]["a.one"]
        self.assertEqual((e["level"], e["source"], e["did"]), (3, "did_it", 2))
        self.run_cmd("known", "a.one")
        self.assertEqual(self.prof()["concepts"]["a.one"]["level"], 3)  # never lowered

    def test_mute_skips_card_and_unmute(self):
        self.run_cmd("mute", "a.one")
        _, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("muted", out)
        self.assertNotIn("📘", out)
        self.run_cmd("unmute", "a.one")
        _, out, _ = self.run_cmd("card", "a.one")
        self.assertIn("📘", out)

    def test_reset_and_status(self):
        self.set_mode()
        self.run_cmd("known", "a.one")
        self.run_cmd("mute", "a.two")
        _, out, _ = self.run_cmd("status")
        self.assertIn("Mode: explain", out)
        self.assertIn("1 heard of it: 1", out)
        self.assertIn("Muted: a.two", out)
        self.run_cmd("reset", "a.one")
        self.assertEqual(self.prof()["concepts"]["a.one"]["level"], 0)

    def test_unknown_id_is_exit_2(self):
        rc, _, err = self.run_cmd("card", "nope.x")
        self.assertEqual(rc, 2)
        self.assertIn("not in catalog", err)


class QuizTests(Base):
    def test_quiz_lists_without_answers(self):
        rc, out, _ = self.run_cmd("quiz", "a.one", "a.three")
        self.assertEqual(rc, 0)
        self.assertIn("a) wrong", out)
        self.assertIn("b) right", out)
        self.assertNotIn("(*)", out)
        self.assertNotIn("Because", out)

    def test_quiz_max_six(self):
        rc, _, err = self.run_cmd("quiz", *["a.one"] * 1, "a.two", "a.three", "x.1", "x.2", "x.3", "x.4")
        self.assertEqual(rc, 2)

    def test_answer_right_and_wrong(self):
        rc, out, _ = self.run_cmd("answer", "a.one", "b")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("Right."))
        self.assertIn("Because right.", out)
        e = self.prof()["concepts"]["a.one"]
        self.assertEqual((e["level"], e["source"]), (1, "quiz"))
        self.run_cmd("answer", "a.one", "b")
        self.run_cmd("answer", "a.one", "b")
        self.assertEqual(self.prof()["concepts"]["a.one"]["level"], 2)  # capped
        _, out, _ = self.run_cmd("answer", "a.two", "b")
        self.assertIn("Not quite. Right answer: a) yes.", out)
        self.assertIn("Because yes.", out)
        self.assertIn("two one.", out)
        self.assertEqual(self.prof()["concepts"]["a.two"]["level"], 0)

    def test_bad_letter(self):
        self.assertEqual(self.run_cmd("answer", "a.two", "z")[0], 2)
        self.assertEqual(self.run_cmd("answer", "a.two", "c")[0], 2)  # only two options


class ProfileTests(Base):
    def resolve(self, arg=None, env=None):
        return learn.resolve_profile(arg, env or {}, self.home)

    def test_arg_then_env(self):
        self.assertEqual(self.resolve("/x/p.json", {"LEARN_PROFILE": "/y/p.json"}), Path("/x/p.json"))
        self.assertEqual(self.resolve(None, {"LEARN_PROFILE": "/y/p.json"}), Path("/y/p.json"))

    def test_fallback_without_vault(self):
        self.assertEqual(self.resolve(), self.home / ".second-brain" / "learning-profile.json")

    def make_vault(self, cfg=None):
        vault = self.root / "vault"
        (vault / ".second-brain").mkdir(parents=True)
        if cfg is not None:
            (vault / ".second-brain" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        ptr = self.home / ".second-brain"
        ptr.mkdir()
        (ptr / "vault-path").write_text(str(vault) + "\n", encoding="utf-8")
        return vault

    def test_vault_default_brain_numbered(self):
        vault = self.make_vault()
        self.assertEqual(self.resolve(), vault / "My Brain" / "07 Learning" / "profile.json")

    def test_vault_config_brain_and_numbering_off(self):
        vault = self.make_vault({"brain_folder": "Alex's Brain", "organization": {"numbering": False}})
        self.assertEqual(self.resolve(), vault / "Alex's Brain" / "Learning" / "profile.json")

    def test_tilde_pointer(self):
        ptr = self.home / ".second-brain"
        ptr.mkdir()
        (ptr / "vault-path").write_text("~/V\n", encoding="utf-8")
        self.assertEqual(self.resolve(), self.home / "V" / "My Brain" / "07 Learning" / "profile.json")

    def test_main_uses_resolved_vault_path(self):
        vault = self.make_vault({"brain_folder": "B"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = learn.main(["--catalog", str(self.cat), "mode", "teach"], home=self.home, env={})
        self.assertEqual(rc, 0)
        self.assertTrue((vault / "B" / "07 Learning" / "profile.json").exists())

    def test_missing_profile_defaults_and_atomic_write(self):
        self.assertFalse(self.profile.exists())
        _, out, _ = self.run_cmd("status")
        self.assertIn("Mode: off", out)
        self.assertFalse(self.profile.exists())  # reading never writes
        self.run_cmd("known", "a.one")
        d = self.prof()
        self.assertEqual(list(d), ["version", "mode", "max_cards_per_task", "concepts"])
        self.assertEqual(list(d["concepts"]["a.one"]), ["level", "source", "seen", "did", "last", "muted"])
        self.assertEqual([p.name for p in self.profile.parent.iterdir()], ["profile.json"])  # no temp left
        self.assertTrue(self.profile.read_text(encoding="utf-8").startswith('{\n  "version"'))

    def test_corrupt_profile_is_error_not_overwritten(self):
        self.profile.parent.mkdir(parents=True)
        self.profile.write_text("{oops", encoding="utf-8")
        rc, _, err = self.run_cmd("known", "a.one")
        self.assertEqual(rc, 2)
        self.assertEqual(self.profile.read_text(encoding="utf-8"), "{oops")


if __name__ == "__main__":
    unittest.main()
