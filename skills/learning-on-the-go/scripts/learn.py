#!/usr/bin/env python3
"""Learning on the Go: the tutor's memory and question bank. No model, no network, no tokens.

An agent calls this script to decide which lesson cards to show, prints the output into the chat, and
records what the owner knows in a small profile file. Levels: 0 new, 1 heard of it, 2 can explain it,
3 can do it alone (only reachable by doing it, never by a button).

  python3 learn.py [--profile PATH] [--catalog PATH] <command> [args]

Commands:
  status                    mode, card cap, concepts per level, muted list
  mode [off|explain|teach]  show or set the mode
  plan <ids...>             which concepts of a task to explain (prerequisites first, capped)
  card <id>                 the lesson card for the next level to learn
  deeper <id>               the next level up, without changing the level
  known <ids...>            "I know this": level +1, capped at 2
  did <id>                  the owner did it themselves; twice = level 3
  mute <id> / unmute <id>   stop or resume cards for one concept
  quiz <ids...>             questions from the fixed bank (max 6)
  answer <id> <letter>      check one answer
  reset <id>                back to level 0
  validate                  check the catalog file

Profile file: --profile, else env LEARN_PROFILE, else "<brain folder>/07 Learning/profile.json" in the
vault named by ~/.second-brain/vault-path, else ~/.second-brain/learning-profile.json.

Python 3.9+, standard library only. Exit codes: 0 ok, 2 bad input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

HERE = Path(__file__).resolve().parent
DEFAULT_CATALOG = HERE.parent / "assets" / "concepts.md"
MODES = ("off", "explain", "teach")
MAX_QUIZ = 6
ID_RE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")
FIELDS = ("area", "needs", "L1", "L2", "L3", "Q", "A")
ENTRY_KEYS = ("level", "source", "seen", "did", "last", "muted")


class UserError(Exception):
    """Bad input: printed as 'error: ...', exit code 2."""


# ---------------------------------------------------------------- catalog

def parse_catalog(path: Path) -> Dict[str, dict]:
    """Read the catalog. The header (everything before the first '## id' outside a code fence) is ignored."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise UserError("cannot read catalog %s: %s" % (path, e))
    out: Dict[str, dict] = {}
    cur: Optional[dict] = None
    fenced = False
    for n, raw in enumerate(lines, 1):
        line = raw.strip()
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("## "):
            cid = line[3:].strip()
            if not ID_RE.match(cid):
                raise UserError("catalog line %d: bad concept id %r" % (n, cid))
            if cid in out:
                raise UserError("catalog line %d: duplicate concept %s" % (n, cid))
            cur = {"id": cid, "line": n, "lines": {}}
            out[cid] = cur
            continue
        if cur is None or not line:
            continue
        m = re.match(r"^(area|needs|L1|L2|L3|Q|A):\s*(.*)$", line)
        if not m:
            raise UserError("catalog line %d (%s): unexpected text %r" % (n, cur["id"], line[:40]))
        if m.group(1) in cur["lines"]:
            raise UserError("catalog line %d (%s): field %s twice" % (n, cur["id"], m.group(1)))
        cur["lines"][m.group(1)] = (n, m.group(2).strip())
    for c in out.values():
        _finish(c)
    return out


def _finish(c: dict) -> None:
    f = c.pop("lines")
    for k in FIELDS:
        if k not in f:
            raise UserError("catalog line %d (%s): missing field %s" % (c["line"], c["id"], k))
    for k in ("area", "L1", "L2", "L3", "A"):
        if not f[k][1]:
            raise UserError("catalog line %d (%s): field %s is empty" % (f[k][0], c["id"], k))
    c["area"] = f["area"][1]
    c["needs"] = [x.strip() for x in f["needs"][1].split(",") if x.strip()]
    c["L"] = {1: f["L1"][1], 2: f["L2"][1], 3: f["L3"][1]}
    c["A"] = f["A"][1]
    qn, qt = f["Q"]
    parts = [p.strip() for p in qt.split("|")]
    if len(parts) < 3:
        raise UserError("catalog line %d (%s): Q needs a question and at least two options" % (qn, c["id"]))
    c["question"], opts = parts[0], parts[1:]
    right = [i for i, o in enumerate(opts) if o.endswith("(*)")]
    if len(right) != 1:
        raise UserError("catalog line %d (%s): Q needs exactly one (*) right option, found %d"
                        % (qn, c["id"], len(right)))
    c["options"] = [o[:-3].strip() if o.endswith("(*)") else o for o in opts]
    c["right"] = right[0]
    if not c["question"] or not all(c["options"]):
        raise UserError("catalog line %d (%s): empty question or option" % (qn, c["id"]))


def catalog_problems(cat: Dict[str, dict]) -> List[str]:
    """Things parse_catalog cannot see: needs pointing nowhere, cycles."""
    probs = []
    for c in cat.values():
        for n in c["needs"]:
            if n not in cat:
                probs.append("%s: needs unknown concept %s" % (c["id"], n))
    state: Dict[str, int] = {}

    def visit(cid: str, stack: List[str]) -> None:
        if state.get(cid) == 2:
            return
        if state.get(cid) == 1:
            probs.append("cycle: " + " -> ".join(stack[stack.index(cid):] + [cid]))
            return
        state[cid] = 1
        for n in cat[cid]["needs"]:
            if n in cat:
                visit(n, stack + [cid])
        state[cid] = 2

    for cid in cat:
        visit(cid, [])
    return probs


# ---------------------------------------------------------------- profile

def _expand(p: str, home: Path) -> Path:
    if p == "~" or p.startswith("~/"):
        return home / p[2:]
    return Path(p)


def resolve_profile(arg: Optional[str], env: Dict[str, str], home: Path) -> Path:
    if arg:
        return _expand(arg, home)
    if env.get("LEARN_PROFILE"):
        return _expand(env["LEARN_PROFILE"], home)
    ptr = home / ".second-brain" / "vault-path"
    try:
        vault_s = ptr.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    except (OSError, IndexError):
        vault_s = ""
    if vault_s:
        vault = _expand(vault_s, home)
        brain, numbered = "My Brain", True
        try:
            cfg = json.loads((vault / ".second-brain" / "config.json").read_text(encoding="utf-8"))
            brain = cfg.get("brain_folder") or brain
            numbered = bool((cfg.get("organization") or {}).get("numbering", True))
        except (OSError, ValueError, AttributeError):
            pass
        return vault / brain / ("07 Learning" if numbered else "Learning") / "profile.json"
    return home / ".second-brain" / "learning-profile.json"


def default_profile() -> dict:
    return {"version": 1, "mode": "off", "max_cards_per_task": 5, "concepts": {}}


def load_profile(path: Path) -> dict:
    prof = default_profile()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return prof
    except (OSError, ValueError) as e:
        raise UserError("profile %s is not valid JSON (%s); fix or move it" % (path, e))
    if not isinstance(data, dict):
        raise UserError("profile %s is not a JSON object" % path)
    if data.get("mode") in MODES:
        prof["mode"] = data["mode"]
    if isinstance(data.get("max_cards_per_task"), int) and data["max_cards_per_task"] > 0:
        prof["max_cards_per_task"] = data["max_cards_per_task"]
    for cid, e in (data.get("concepts") or {}).items():
        if isinstance(e, dict):
            prof["concepts"][cid] = _entry(e)
    return prof


def _entry(e: Optional[dict] = None) -> dict:
    e = e or {}
    d = {"level": 0, "source": "", "seen": 0, "did": 0, "last": "", "muted": False}
    for k in ENTRY_KEYS:
        if k in e:
            d[k] = e[k]
    return d


def save_profile(path: Path, prof: dict) -> None:
    """Atomic write: temp file in the same folder, then os.replace. Order is stable, concepts sorted by id."""
    out = {"version": 1, "mode": prof["mode"], "max_cards_per_task": prof["max_cards_per_task"],
           "concepts": {k: _entry(prof["concepts"][k]) for k in sorted(prof["concepts"])}}
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".profile-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, str(path))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- commands

def today() -> str:
    return dt.date.today().isoformat()


def need(cat: Dict[str, dict], cid: str) -> dict:
    if cid not in cat:
        raise UserError("not in catalog: %s (add a draft to your Inbox)" % cid)
    return cat[cid]


def ent(prof: dict, cid: str) -> dict:
    return prof["concepts"].setdefault(cid, _entry())


def cmd_status(cat, prof, args, save):
    counts = [0, 0, 0, 0]
    muted = []
    for cid, e in prof["concepts"].items():
        counts[min(max(int(e["level"]), 0), 3)] += 1
        if e["muted"]:
            muted.append(cid)
    counts[0] += max(0, len(cat) - sum(counts[1:]) - counts[0])
    print("Mode: %s · max %d cards per task" % (prof["mode"], prof["max_cards_per_task"]))
    print("Level 0 new: %d · 1 heard of it: %d · 2 can explain: %d · 3 can do it: %d"
          % (counts[0], counts[1], counts[2], counts[3]))
    print("Muted: %s" % (", ".join(sorted(muted)) if muted else "none"))


def cmd_mode(cat, prof, args, save):
    if args.value is None:
        print("Mode: %s" % prof["mode"])
        return
    prof["mode"] = args.value
    save()
    print("Mode set to %s." % args.value)


def order_by_needs(ids: List[str], cat: Dict[str, dict]) -> List[str]:
    """Prerequisites (within the given ids) first; otherwise keep the given order."""
    s = set(ids)
    done: List[str] = []
    seen = set()

    def visit(cid: str) -> None:
        if cid in seen:
            return
        seen.add(cid)
        for n in cat[cid]["needs"]:
            if n in s:
                visit(n)
        done.append(cid)

    for cid in ids:
        visit(cid)
    return done


def cmd_plan(cat, prof, args, save):
    if prof["mode"] == "off":
        print("Learning mode is off.")
        return
    ids = list(dict.fromkeys(args.ids))
    unknown = [i for i in ids if i not in cat]
    for u in unknown:
        print("not in catalog: %s (add a draft to your Inbox)" % u)
    skipped, todo = [], []
    for cid in ids:
        if cid in unknown:
            continue
        e = prof["concepts"].get(cid) or _entry()
        if e["muted"] or int(e["level"]) >= 3:
            skipped.append(cid)
        else:
            todo.append(cid)
    todo = order_by_needs(todo, cat)
    cap = prof["max_cards_per_task"]
    show, rest = todo[:cap], todo[cap:]
    if skipped:
        print("Skipped (known or muted): %s" % ", ".join(skipped))
    if not show:
        print("Nothing new to explain.")
        return
    print("To explain (%d of %d):" % (len(show), len(todo)))
    for cid in show:
        e = prof["concepts"].get(cid) or _entry()
        print("- %s · level %d" % (cid, e["level"]))
    if rest:
        print("Not this time (cap): %s" % ", ".join(rest))
    print("Options: [Guide me from the basics] [I know these, go one level up] [Quick check] [Not now]")


def _blocked(cid: str, e: dict) -> Optional[str]:
    if e["muted"]:
        return "%s is muted, no card." % cid
    if int(e["level"]) >= 3:
        return "%s is at level 3 (you can do it alone), no card." % cid
    return None


def cmd_card(cat, prof, args, save):
    c = need(cat, args.id)
    e = ent(prof, args.id)
    why = _blocked(args.id, e)
    if why:
        print(why)
        return
    n = int(e["level"]) + 1
    print("📘 %s · L%d" % (args.id, n))
    print(c["L"][n])
    print("[I know this] [Go deeper] [Ask] [Mute]")
    if e["level"] == 0:
        e["source"] = "explained"
        e["level"] = 1
    e["seen"] += 1
    e["last"] = today()
    save()


def cmd_deeper(cat, prof, args, save):
    c = need(cat, args.id)
    e = ent(prof, args.id)
    n = min(int(e["level"]) + 1, 3)
    print("📘 %s · L%d" % (args.id, n))
    print(c["L"][n])
    e["seen"] += 1
    e["last"] = today()
    save()


def cmd_known(cat, prof, args, save):
    for cid in args.ids:
        need(cat, cid)
    for cid in args.ids:
        e = ent(prof, cid)
        old = int(e["level"])
        e["level"] = old if old >= 2 else old + 1
        e["source"] = "known"
        e["last"] = today()
        print("%s: level %d -> %d" % (cid, old, e["level"]))
    save()


def cmd_did(cat, prof, args, save):
    need(cat, args.id)
    e = ent(prof, args.id)
    e["did"] += 1
    e["last"] = today()
    if e["did"] >= 2:
        e["level"] = 3
        e["source"] = "did_it"
        print("%s: done %d times, now level 3." % (args.id, e["did"]))
    else:
        print("%s: done %d time. One more and it is level 3." % (args.id, e["did"]))
    save()


def cmd_mute(cat, prof, args, save):
    need(cat, args.id)
    ent(prof, args.id)["muted"] = True
    save()
    print("%s muted." % args.id)


def cmd_unmute(cat, prof, args, save):
    need(cat, args.id)
    ent(prof, args.id)["muted"] = False
    save()
    print("%s unmuted." % args.id)


def cmd_quiz(cat, prof, args, save):
    ids = list(dict.fromkeys(args.ids))
    if len(ids) > MAX_QUIZ:
        raise UserError("quiz takes at most %d ids" % MAX_QUIZ)
    for cid in ids:
        need(cat, cid)
    for i, cid in enumerate(ids, 1):
        c = cat[cid]
        print("%d. [%s] %s" % (i, cid, c["question"]))
        for j, o in enumerate(c["options"]):
            print("   %s) %s" % ("abcdefgh"[j], o))


def cmd_answer(cat, prof, args, save):
    c = need(cat, args.id)
    letter = args.letter.strip().lower().rstrip(")")
    if len(letter) != 1 or "abcdefgh".find(letter) < 0 or "abcdefgh".index(letter) >= len(c["options"]):
        raise UserError("answer must be one of: %s" % ", ".join("abcdefgh"[:len(c["options"])]))
    e = ent(prof, args.id)
    e["last"] = today()
    if "abcdefgh".index(letter) == c["right"]:
        if int(e["level"]) < 2:
            e["level"] = int(e["level"]) + 1
        e["source"] = "quiz"
        print("Right. " + c["A"])
    else:
        r = c["right"]
        print("Not quite. Right answer: %s) %s." % ("abcdefgh"[r], c["options"][r]))
        print(c["A"])
        print(c["L"][1])
    save()


def cmd_reset(cat, prof, args, save):
    need(cat, args.id)
    ent(prof, args.id)["level"] = 0
    save()
    print("%s reset to level 0." % args.id)


def cmd_validate(cat, prof, args, save):
    probs = catalog_problems(cat)
    if probs:
        print("Catalog problems:")
        for p in probs:
            print("- " + p)
        return 2
    print("OK (%d concepts)" % len(cat))


COMMANDS = {"status": cmd_status, "mode": cmd_mode, "plan": cmd_plan, "card": cmd_card, "deeper": cmd_deeper,
            "known": cmd_known, "did": cmd_did, "mute": cmd_mute, "unmute": cmd_unmute, "quiz": cmd_quiz,
            "answer": cmd_answer, "reset": cmd_reset, "validate": cmd_validate}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="learn.py", description="Learning on the Go: tutor memory and quiz bank.")
    ap.add_argument("--profile", help="profile.json path (default: LEARN_PROFILE or the vault)")
    ap.add_argument("--catalog", help="concepts.md path (default: next to this script)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    m = sub.add_parser("mode")
    m.add_argument("value", nargs="?", choices=MODES)
    for name in ("plan", "known", "quiz"):
        sub.add_parser(name).add_argument("ids", nargs="+")
    for name in ("card", "deeper", "did", "mute", "unmute", "reset"):
        sub.add_parser(name).add_argument("id")
    a = sub.add_parser("answer")
    a.add_argument("id")
    a.add_argument("letter")
    sub.add_parser("validate")
    return ap


def main(argv: Optional[List[str]] = None, home: Optional[Path] = None, env: Optional[Dict[str, str]] = None) -> int:
    args = build_parser().parse_args(argv)
    home = home if home is not None else Path(os.path.expanduser("~"))
    env = os.environ if env is None else env
    try:
        cat = parse_catalog(Path(args.catalog) if args.catalog else DEFAULT_CATALOG)
        if args.cmd == "validate":
            prof, save = default_profile(), (lambda: None)
        else:
            path = resolve_profile(args.profile, env, home)
            prof = load_profile(path)
            save = lambda: save_profile(path, prof)  # noqa: E731
        return COMMANDS[args.cmd](cat, prof, args, save) or 0
    except UserError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    sys.exit(main())
