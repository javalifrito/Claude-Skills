#!/usr/bin/env python3
"""List the skills each LLM tool can load, as a Markdown verdict table.

Usage: python3 -I inventory.py [--tool codex|antigravity|claude|gemini|all]
       [--home DIR] [--json]

Marks each skill HUB (anything directly inside ~/.agents/skills, link or
real folder: canonical, never a candidate), SYSTEM (under a .system folder:
tool built-in, never a candidate), LINK->hub (a link into the hub), LINK->other
or REAL, and finds duplicates by SHA-256 of the folder contents. Verdict is left as ? for the LLM. Read-only, offline, standard
library only (Python 3.9+)."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HUB = ".agents/skills"
TOOL_DIRS = {
    "codex": [".agents/skills", ".codex/skills"],
    "antigravity": [".gemini/config/skills", ".gemini/antigravity/skills"],
    "claude": [".claude/skills"],
    "gemini": [".gemini/skills"],
}


def folder_hash(path):
    h = hashlib.sha256()
    for p in sorted(Path(path).rglob("*")):
        if ".git" in p.parts or "__pycache__" in p.parts or not p.is_file():
            continue
        h.update(str(p.relative_to(path)).encode("utf-8") + b"\0")
        try:
            h.update(p.read_bytes())
        except OSError:
            h.update(b"<unreadable>")
    return h.hexdigest()


def skill_folders(base):
    """Children with SKILL.md; also one level inside dot-folders (e.g. .system)."""
    out = []
    if not base.is_dir():
        return out
    for child in sorted(base.iterdir()):
        if (child / "SKILL.md").is_file():
            out.append(child)
        elif child.is_dir() and not child.is_symlink() and child.name.startswith("."):
            out.extend(c for c in sorted(child.iterdir()) if (c / "SKILL.md").is_file())
    return out


def kind_of(path, hub):
    """SYSTEM: under a .system folder (tool built-in). HUB: directly inside the hub, link or
    real folder (canonical). LINK->hub: a link whose first hop is a hub entry.
    LINK->other: any other link. REAL: a real folder elsewhere."""
    if ".system" in path.parts:
        return "SYSTEM"
    if os.path.abspath(str(path.parent)) == os.path.abspath(str(hub)):
        return "HUB"
    if not path.is_symlink():
        return "REAL"
    first = os.readlink(str(path))
    if not os.path.isabs(first):
        first = os.path.join(str(path.parent), first)
    first = os.path.abspath(first)
    hubs = {os.path.abspath(str(hub)), os.path.realpath(str(hub))}
    if os.path.dirname(first) in hubs:
        return "LINK->hub"
    final = os.path.realpath(str(path))
    if os.path.dirname(final) in hubs:
        return "LINK->hub"
    return "LINK->other"


def tilde(path, home):
    s, h = str(path), str(home).rstrip("/")
    return "~" + s[len(h):] if s.startswith(h + "/") else s


def collect(home, tools):
    home = Path(home)
    hub = home / HUB
    rows, seen = [], set()
    for tool in tools:
        for rel in TOOL_DIRS[tool]:
            for p in skill_folders(home / rel):
                key = str(p)
                if key in seen:
                    continue
                seen.add(key)
                rows.append({"tool": tool, "name": p.name, "path": tilde(p, home),
                             "kind": kind_of(p, hub), "hash": folder_hash(p)})
    groups = {}
    for r in rows:
        groups.setdefault(r["hash"], []).append(r)
    for r in rows:
        r["duplicates"] = [x["path"] for x in groups[r["hash"]] if x is not r]
        r["canonical"] = [x["path"] for x in groups[r["hash"]] if x is not r and x["kind"] == "HUB"]
    return rows


def disposition(r):
    if r["kind"] == "SYSTEM":
        return "[SYSTEM] tool built-in, never a candidate"
    if r["kind"] in ("HUB", "LINK->hub"):
        return "[{}] canonical shared copy, never trash".format(r["kind"])
    text = "[{}]".format(r["kind"])
    canon = r.get("canonical") or []
    if canon:
        text += " duplicate of canonical HUB copy " + ", ".join("`{}`".format(d) for d in canon)
    others = [d for d in r["duplicates"] if d not in canon]
    if others:
        text += " same content as " + ", ".join("`{}`".format(d) for d in others)
    return text


def table(rows):
    lines = ["| Skill | Path | Source | Last useful | Verdict | Overlap or disposition |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| {} | `{}` | ? | Unknown | ? | {} |".format(r["name"], r["path"], disposition(r)))
    return "\n".join(lines)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tool", default="all", choices=sorted(TOOL_DIRS) + ["all"])
    ap.add_argument("--home", default=str(Path.home()))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv[1:])
    tools = sorted(TOOL_DIRS) if a.tool == "all" else [a.tool]
    rows = collect(a.home, tools)
    if a.json:
        print(json.dumps(rows, indent=2))
    else:
        print(table(rows))
        real = sum(1 for r in rows if r["kind"] == "REAL")
        print("\n{} skills, {} REAL (candidates for review)".format(len(rows), real))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
