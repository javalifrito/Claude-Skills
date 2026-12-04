import datetime as dt
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ingest  # noqa: E402
import registry_notes  # noqa: E402

YT = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <title>Chan A</title>
 <entry>
  <id>yt:video:abc123</id><yt:videoId>abc123</yt:videoId>
  <title>First: video "one"</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=abc123"/>
  <author><name>Chan A</name></author>
  <published>2026-12-01T10:00:00+00:00</published>
  <media:group><media:description>Hello world</media:description></media:group>
 </entry>
 <entry>
  <id>yt:video:def456</id><yt:videoId>def456</yt:videoId>
  <title>Second</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=def456"/>
  <published>2026-12-02T10:00:00+00:00</published>
 </entry>
</feed>"""

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>News X</title>
<item><title>Story</title><link>https://n.example/1</link><guid>n1</guid>
<pubDate>Tue, 01 Dec 2026 08:00:00 GMT</pubDate><description>&lt;p&gt;Body&lt;/p&gt;</description></item>
</channel></rss>"""

NOW = dt.datetime(2026, 12, 4, 7, 10)


def fetch(url):
    if "youtube" in url:
        return YT
    if "bad" in url:
        raise OSError("boom")
    return RSS


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.m = self.root / ingest.MACHINE
        self.m.mkdir(parents=True)
        self.drop = self.root / "drop"
        self.drop.mkdir()
        (self.m / "sources.json").write_text(json.dumps({
            "youtube": [{"name": "Chan A", "channel_id": "UC1"}],
            "news": [{"name": "News X", "url": "https://n.example/feed"}],
            "email": {"drop_dir": str(self.drop)},
        }))

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *extra, now=NOW, f=fetch):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = ingest.main(["--vault", str(self.root)] + list(extra), fetch=f, now=now)
        return code, json.loads(buf.getvalue())

    def notes(self, source):
        return sorted((self.m / ingest.RAW / source).glob("*.md"))

    def test_first_run_writes_then_idempotent(self):
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(len(self.notes("youtube")), 2)
        self.assertEqual(len(self.notes("news")), 1)
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertEqual(sum(r["new"] for r in out["results"]), 0)
        self.assertEqual(len(self.notes("youtube")), 2)
        log = (self.m / ingest.LOGS / "2026-12.md").read_text()
        self.assertEqual(log.count("· youtube ·"), 2)

    def test_dry_run_writes_nothing(self):
        code, out = self.run_main("--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(out["results"][0]["new"], 2)
        self.assertFalse((self.m / ingest.RAW).exists())
        self.assertFalse((self.m / ingest.STATE).exists())

    def test_note_frontmatter_is_safe(self):
        self.run_main("--source", "youtube")
        text = self.notes("youtube")[0].read_text()
        fm = ingest.read_fm(self.notes("youtube")[0])
        self.assertEqual(fm["type"], "ingest")
        self.assertEqual(fm["status"], "raw")
        self.assertEqual(fm["title"], 'First: video "one"')
        self.assertEqual(fm["published_at"], "2026-12-01")
        self.assertIn("https://www.youtube.com/watch?v=abc123", text)

    def test_existing_curated_file_blocks_duplicate_when_state_lost(self):
        self.run_main("--source", "youtube")
        cur = self.m / ingest.CURATED / "youtube"
        cur.mkdir(parents=True)
        for f in self.notes("youtube"):
            f.rename(cur / f.name)
        (self.m / ingest.STATE / "youtube.json").unlink()
        _, out = self.run_main("--source", "youtube")
        self.assertEqual(out["results"][0]["new"], 0)

    def test_bad_feed_reports_error_but_keeps_others(self):
        cfg = json.loads((self.m / "sources.json").read_text())
        cfg["news"].append({"name": "Bad", "url": "https://bad.example/feed"})
        (self.m / "sources.json").write_text(json.dumps(cfg))
        code, out = self.run_main("--source", "news")
        self.assertEqual(code, 1)
        self.assertEqual(out["results"][0]["new"], 1)

    def test_email_digest_converted_and_moved_aside(self):
        (self.drop / "2026-12-03.json").write_text(json.dumps([
            {"id": "m1", "from": "Bank", "subject": "Statement", "date": "2026-12-03", "label": "Bills",
             "link": "https://mail.google.com/mail/u/0/#all/m1"}]))
        code, out = self.run_main("--source", "email")
        self.assertEqual(code, 0)
        self.assertEqual(len(self.notes("email")), 1)
        self.assertTrue((self.drop / "processed" / "2026-12-03.json").exists())

    def test_retention_moves_old_raw_to_trash(self):
        self.run_main("--source", "youtube")
        later = NOW + dt.timedelta(days=31)
        _, out = self.run_main("--source", "youtube", now=later)
        self.assertEqual(out["results"][0]["trashed"], 2)
        self.assertEqual(self.notes("youtube"), [])
        trash = self.root / "98 Trash" / later.date().isoformat()
        self.assertTrue((trash / "README.txt").exists())

    def test_missing_config_exit_2(self):
        (self.m / "sources.json").unlink()
        code, out = self.run_main()
        self.assertEqual(code, 2)


REG = """# Resources registry

## Resources

| ID | Resource | Provider | Plan | Billing | Cost EUR | Billing day / renewal | Scope | Projects | Status | Start | End | Added | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R03 | Gemini | Google | Google AI Pro | yearly | 110 | 2026-11-26 (renews 2027-11-26) | Shared | all | active | 2026-11-26 |  | 2026-11-09 | prepaid |
| R06 | GitHub | GitHub | Free | free | 0 | - | Shared | all | active | 2026-11-09 |  | 2026-11-09 |  |
| R01 | ChatGPT | OpenAI | TO FILL | TO FILL | TO FILL | TO FILL | Shared | all | active | TO FILL |  | 2026-11-09 |  |

## Charges log

| Date | Resource ID | Type | Amount EUR | Project | Note |
|---|---|---|---|---|---|
"""


class RegistryNotesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        p = self.root / registry_notes.REGISTRY
        p.parent.mkdir(parents=True)
        p.write_text(REG)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = registry_notes.main(["--vault", str(self.root)] + list(extra), today="2026-12-04")
        return code, json.loads(buf.getvalue())

    def test_writes_one_note_per_row_and_is_stable(self):
        code, out = self.run_main()
        self.assertEqual((code, out["rows"], out["written"]), (0, 3, 3))
        g = ingest.read_fm(self.root / registry_notes.ITEMS / "R03 Gemini.md")
        self.assertEqual((g["amount"], g["cycle"], g["next_renewal"]), ("110", "year", "2027-11-26"))
        c = ingest.read_fm(self.root / registry_notes.ITEMS / "R01 ChatGPT.md")
        self.assertEqual((c["amount"], c["cycle"]), ("", "to-fill"))
        _, out = self.run_main()
        self.assertEqual(out["written"], 0)

    def test_dry_run(self):
        _, out = self.run_main("--dry-run")
        self.assertEqual(out["written"], 3)
        self.assertFalse((self.root / registry_notes.ITEMS).exists())


if __name__ == "__main__":
    unittest.main()
