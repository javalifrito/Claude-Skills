#!/usr/bin/env python3
"""Status log helper: check, count and export each project's `92 Status log/01 Board.md`.

The board is a Markdown table per milestone, written by people and LLMs:

    ## M1 · Setup
    | # | Task | St | 💬 You | Result → next | Learn |
    |---|---|---|---|---|---|
    | 3 | Write the script | 🔨 | | | |

This script does only the mechanical parts (zero tokens):
  check   IDs unique, statuses valid, `→ #ID` targets exist, ❌/🔀 rows have Learn,
          and (with --base REF) every changed row has a `02 Log.md` entry; 💬 changes are listed.
  counts  rewrite the board frontmatter counters (open, working, needs_owner, done,
          rejected, refocused, next) and `next_step` in the project's `00 Start here.md`.
  export  write the board as a tracker checklist (JSON) to --out, merging an existing
          file by step id (keeps agents, evidence, slugs, header fields).
  seed    first board from an existing `Tracker checklist.json` (never overwrites a board).

Hub-ready: one-line JSON summary on stdout, exit 0 ok / 1 check failed / 2 usage or missing file.
Stdlib only, Python 3.9+.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

SLOT = "92 Status log"
BOARD = "01 Board.md"
LOG = "02 Log.md"
START = "00 Start here.md"

# emoji -> (tracker state, kanban column, counter key)
STATUSES = {
    "⏳": ("Open", "planned", "open"),
    "🔨": ("Working", "dev", "working"),
    "🙋": ("Needs you", "dev", "needs_owner"),
    "⏸": ("On Hold", "planned", "on_hold"),
    "🧱": ("Blocked", "dev", "blocked"),
    "🔍": ("Validating", "dev", "working"),
    "✅": ("Done", "done", "done"),
    "❌": ("Rejected", "done", "rejected"),
    "🔀": ("Refocused", "done", "refocused"),
}
STATE_TO_EMOJI = {v[0]: k for k, v in STATUSES.items()}
COUNTERS = ["open", "working", "needs_owner", "on_hold", "blocked", "done", "rejected", "refocused"]
ACTIVE_ORDER = ["🙋", "🔨", "🔍", "🧱", "⏳", "⏸"]
NEXT_RE = re.compile(r"(?:→|->)\s*((?:#\d+[\s,]*)+)")
ID_RE = re.compile(r"#(\d+)")


def next_ids(text):
    return [int(i) for m in NEXT_RE.findall(text or "") for i in ID_RE.findall(m)]
HEADER = ["#", "Task", "St", "💬 You", "Result → next", "Learn"]


def norm(s):
    return s.replace("\ufe0f", "").strip()


class Row(object):
    def __init__(self, rid, task, st, you, result, learn, group, line):
        self.id, self.task, self.st, self.you = rid, task, st, you
        self.result, self.learn, self.group, self.line = result, learn, group, line

    def key(self):
        return (self.task, self.st, self.you, self.result, self.learn)


def split_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    # `\|` stays inside a cell
    parts = re.split(r"(?<!\\)\|", s)
    return [p.strip() for p in parts]


def split_frontmatter(text):
    """(frontmatter or None, body). The closing line must be exactly `---`."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines(True)
    if lines and lines[0].rstrip("\r\n") == "---":
        for i in range(1, len(lines)):
            if lines[i].rstrip("\r\n") == "---":
                return "".join(lines[1:i]).rstrip("\r\n"), "".join(lines[i + 1:])
    return None, text


def parse_board(text):
    """Return (rows, errors). Rows keep their milestone (last `## ` heading)."""
    _, body = split_frontmatter(text)
    rows, errors, group, fenced = [], [], "", False
    for n, line in enumerate(body.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("## "):
            group = line[3:].strip()
            continue
        if not line.lstrip().startswith("|"):
            continue
        cells = split_cells(line)
        if not cells or cells[0] in ("#", "") or set(cells[0]) <= set("-: "):
            continue
        if len(cells) < 6:
            cells += [""] * (6 - len(cells))
        rid = cells[0].lstrip("#").strip()
        if not rid.isdigit():
            errors.append("line %d: ID %r is not a number" % (n, cells[0]))
            continue
        rows.append(Row(int(rid), cells[1], norm(cells[2]), cells[3], cells[4], cells[5], group, n))
    return rows, errors


def check_rows(rows):
    errors, seen = [], {}
    ids = {r.id for r in rows}
    for r in rows:
        if r.id in seen:
            errors.append("#%d used twice (lines %d and %d)" % (r.id, seen[r.id], r.line))
        seen.setdefault(r.id, r.line)
        if r.st not in STATUSES:
            errors.append("#%d: unknown status %r" % (r.id, r.st))
        if not r.task:
            errors.append("#%d: empty task" % r.id)
        for t in next_ids(r.result):
            if t not in ids:
                errors.append("#%d: → #%s does not exist" % (r.id, t))
        if r.st in ("❌", "🔀") and not r.learn:
            errors.append("#%d: %s needs a Learn link (91 Findings line)" % (r.id, r.st))
        if r.st == "🔀" and not next_ids(r.result):
            errors.append("#%d: 🔀 needs the new task in Result (→ #ID)" % r.id)
    return errors


def git_show(repo, ref, path):
    try:
        rel = path.resolve().relative_to(repo.resolve()).as_posix()
        out = subprocess.run(["git", "-C", str(repo), "show", "%s:%s" % (ref, rel)],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
        return out.stdout.decode("utf-8")
    except (subprocess.CalledProcessError, ValueError, OSError):
        return None


def git_root(d):
    try:
        out = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
        return Path(out.stdout.decode("utf-8").strip())
    except (subprocess.CalledProcessError, OSError):
        return d


def diff_against(base_text, rows, log_text):
    """Changed rows need a log entry mentioning `#ID`; 💬 changes are reported."""
    errors, owner = [], []
    old = {r.id: r for r in parse_board(base_text)[0]} if base_text is not None else {}
    logged = set(int(x) for h in re.findall(r"^###[^\n]*", log_text or "", re.M) for x in ID_RE.findall(h))
    for r in rows:
        o = old.get(r.id)
        if o is not None and o.you != r.you:
            owner.append(r.id)
        if (o is None or o.key() != r.key()) and r.id not in logged:
            errors.append("#%d changed but %s has no entry for it" % (r.id, LOG))
    return errors, owner


def compute(rows):
    c = dict((k, 0) for k in COUNTERS)
    for r in rows:
        if r.st in STATUSES:
            c[STATUSES[r.st][2]] += 1
    nxt = ""
    for em in ACTIVE_ORDER:
        hit = [r for r in rows if r.st == em]
        if hit:
            nxt = "#%d %s" % (hit[0].id, re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", hit[0].task))
            break
    c["next"] = nxt
    return c


def yq(v):
    if isinstance(v, str) and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def set_fields(text, fields):
    """Set top-level `key: value` lines in the frontmatter (adds one if missing)."""
    fm, body = split_frontmatter(text)
    lines = fm.splitlines() if fm else []
    for k, v in fields.items():
        new = "%s: %s" % (k, yq(v))
        for i, l in enumerate(lines):
            if re.match(r"^%s\s*:" % re.escape(k), l):
                j = i + 1
                while j < len(lines) and lines[j][:1] in (" ", "\t"):
                    j += 1
                lines[i:j] = [new]
                break
        else:
            lines.append(new)
    return "---\n" + "\n".join(lines) + "\n---\n" + body


def board_paths(args):
    out = []
    for p in args.project or []:
        out.append(Path(p) / SLOT / BOARD)
    if args.vault:
        for d in sorted(Path(args.vault, args.projects_folder).iterdir()):
            if (d / SLOT / BOARD).exists():
                out.append(d / SLOT / BOARD)
    return out


def cmd_check(args):
    report, failed = [], False
    for b in board_paths(args):
        if not b.exists():
            report.append({"board": str(b), "errors": ["missing"]})
            failed = True
            continue
        text = b.read_text(encoding="utf-8")
        rows, errs = parse_board(text)
        errs += check_rows(rows)
        owner = []
        if args.base:
            repo = Path(args.repo) if args.repo else git_root(b.parent)
            log = b.parent / LOG
            e2, owner = diff_against(git_show(repo, args.base, b), rows,
                                     log.read_text(encoding="utf-8") if log.exists() else "")
            errs += e2
        failed = failed or bool(errs)
        report.append({"board": str(b), "rows": len(rows), "errors": errs, "owner_comment_changed": owner})
    print(json.dumps({"ok": not failed, "boards": report}, ensure_ascii=False))
    return 1 if failed else 0


def cmd_counts(args):
    done = []
    for b in board_paths(args):
        if not b.exists():
            continue
        text = b.read_text(encoding="utf-8")
        rows, _ = parse_board(text)
        c = compute(rows)
        c["updated"] = dt.date.today().isoformat() if not args.date else args.date
        new = set_fields(text, c)
        start = b.parents[1] / START
        changed = []
        if new != text:
            changed.append(str(b))
            if not args.dry_run:
                b.write_text(new, encoding="utf-8")
        if start.exists():
            st = start.read_text(encoding="utf-8")
            if split_frontmatter(st)[0] is not None:
                st2 = set_fields(st, {"next_step": c["next"] or "none open"})
                if st2 != st:
                    changed.append(str(start))
                    if not args.dry_run:
                        start.write_text(st2, encoding="utf-8")
        done.append({"board": str(b), "counts": c, "changed": changed})
    print(json.dumps({"ok": True, "dry_run": args.dry_run, "boards": done}, ensure_ascii=False))
    return 0


def to_checklist(rows, existing):
    data = dict(existing or {})
    old_steps, old_groups, old_gdict = {}, {}, {}
    for g in data.get("groups", []):
        old_groups[g.get("title")] = g.get("id")
        old_gdict[g.get("title")] = g
        for s in g.get("steps", []):
            old_steps[s.get("id")] = s
    used = set(v for v in old_groups.values() if isinstance(v, int))
    groups, order = [], []
    for r in rows:
        r.group = r.group or "Tasks"
        if r.group not in order:
            order.append(r.group)
    for title in order:
        gid = old_groups.get(title)
        if gid is None:
            gid = 0
            while gid in used:
                gid += 1
            used.add(gid)
        steps = []
        for r in [x for x in rows if x.group == title]:
            state, col, _ = STATUSES.get(r.st, ("Open", "planned", ""))
            s = dict(old_steps.get(r.id, {}))
            s.update({"id": r.id, "label": r.task, "state": state, "status": col})
            note = " · ".join(x for x in (r.result, ("Owner: " + r.you) if r.you else "") if x)
            for key in ("note", "next", "learn"):
                s.pop(key, None)
            if note:
                s["note"] = note
            nxt = next_ids(r.result)
            if nxt:
                s["next"] = nxt
            if r.learn:
                s["learn"] = r.learn
            if state in ("Done", "Rejected", "Refocused"):
                s.pop("agents", None)
            steps.append(s)
        g = dict(old_gdict.get(title, {}))
        g.update({"id": gid, "title": title, "steps": steps})
        groups.append(g)
    data["groups"] = groups
    return data


def cmd_export(args):
    b = board_paths(args)
    if len(b) != 1 or not b[0].exists():
        print(json.dumps({"ok": False, "error": "export needs exactly one existing board (--project)"}))
        return 2
    rows, errs = parse_board(b[0].read_text(encoding="utf-8"))
    errs += check_rows(rows)
    if errs:
        print(json.dumps({"ok": False, "errors": errs}, ensure_ascii=False))
        return 1
    out = Path(args.out)
    existing = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    data = to_checklist(rows, existing)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if not args.dry_run:
        out.write_text(text, encoding="utf-8")
    print(json.dumps({"ok": True, "out": str(out), "steps": len(rows), "dry_run": args.dry_run}))
    return 0


def esc(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def board_from_checklist(data, project):
    lines = []
    for g in data.get("groups", []):
        lines += ["", "## " + (g.get("title") or "Tasks"), "| " + " | ".join(HEADER) + " |",
                  "|---|---|---|---|---|---|"]
        for s in g.get("steps", []):
            em = STATE_TO_EMOJI.get(s.get("state"), "✅" if s.get("status") == "done" else "⏳")
            result = esc(s.get("evidence") or s.get("note") or s.get("need") or "")
            lines.append("| %s | %s | %s |  | %s | %s |" % (
                s.get("id"), esc(s.get("label")), em, result, esc(s.get("learn", ""))))
    return lines


def cmd_seed(args):
    b = board_paths(args)
    if len(b) != 1:
        print(json.dumps({"ok": False, "error": "seed needs exactly one --project"}))
        return 2
    board = b[0]
    if board.exists():
        print(json.dumps({"ok": False, "error": "board exists, not overwritten", "board": str(board)}))
        return 2
    src = Path(args.from_json)
    data = json.loads(src.read_text(encoding="utf-8"))
    tpl = Path(args.template).read_text(encoding="utf-8")
    project = board.parents[1].name
    text = tpl.replace("<project>", project).rstrip("\n") + "\n" + "\n".join(board_from_checklist(data, project)) + "\n"
    rows, errs = parse_board(text)
    text = set_fields(text, dict(compute(rows), updated=dt.date.today().isoformat()))
    if not args.dry_run:
        board.parent.mkdir(parents=True, exist_ok=True)
        board.write_text(text, encoding="utf-8")
    print(json.dumps({"ok": True, "board": str(board), "rows": len(rows), "dry_run": args.dry_run}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    for name in ("check", "counts", "export", "seed"):
        p = sub.add_parser(name)
        p.add_argument("--vault", help="vault root: every Projects/*/92 Status log/01 Board.md")
        p.add_argument("--project", action="append", help="one project folder (repeatable)")
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--projects-folder", default="Projects")
        if name == "check":
            p.add_argument("--base", help="git ref to compare against (changed rows need a log entry)")
            p.add_argument("--repo", help="git repo root for --base (default: --vault)")
        if name == "counts":
            p.add_argument("--date", help="value for `updated` (default today)")
        if name == "export":
            p.add_argument("--out", required=True, help="tracker checklist JSON to write/merge")
        if name == "seed":
            p.add_argument("--from-json", required=True)
            p.add_argument("--template", required=True, help="01 Board.md template")
    args = ap.parse_args(argv)
    if not args.cmd or not (args.vault or args.project):
        ap.print_help()
        return 2
    return {"check": cmd_check, "counts": cmd_counts, "export": cmd_export, "seed": cmd_seed}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
