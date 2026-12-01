#!/usr/bin/env python3
"""Flag personal or secret data before publishing to a public repo.

Usage: python3 -I public_check.py <dir> [--extra-pattern REGEX ...]
       [--patterns-file FILE] [--no-default-patterns]

Checks: emails, absolute home paths, likely secrets, plus user patterns.
No personal words are hard-coded: put them (one regex per line, # comments)
in --patterns-file, default ~/.second-brain/private-patterns.txt if present.
Exit 1 on hits. Read-only, offline, standard library only (Python 3.9+)."""
import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".claude", "dist"}
PLACEHOLDERS = {"user", "users", "you", "name", "me", "username", "yourname", "example", "x", "home", "someone"}
DEFAULT_PATTERNS_FILE = "~/.second-brain/private-patterns.txt"

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
HOME_PATHS = [
    re.compile(r"/Users/([A-Za-z0-9._-]+)"),
    re.compile(r"/home/([A-Za-z0-9._-]+)"),
    re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)"),
]
SECRETS = [
    ("private key header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("known token prefix", re.compile(
        r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}"
        r"|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})")),
    ("key/token assignment", re.compile(
        r"(?i)(api[_-]?key|secret|token|passwd|password|auth)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_/+=.-]{16,}")),
    ("long hex assignment", re.compile(r"[:=]\s*[\"']?[0-9a-fA-F]{32,}\b")),
    ("long base64 assignment", re.compile(r"[:=]\s*[\"']?[A-Za-z0-9+/]{40,}={0,2}[\"']?\s*$")),
]


# A 40-hex value under ref/sha/commit (JSON or YAML) is a pinned git commit, not a secret.
PINNED_COMMIT = re.compile(
    r"(?i)[\"']?\b(ref|sha|commit)[\"']?\s*[:=]\s*[\"']?[0-9a-f]{40}[\"']?\s*,?\s*(#.*)?$")
COMMIT_SENSITIVE = ("long hex assignment", "long base64 assignment")


def load_patterns(patterns_file, extra, use_default):
    pats = []
    path = None
    if patterns_file:
        path = Path(patterns_file).expanduser()
    elif use_default:
        cand = Path(DEFAULT_PATTERNS_FILE).expanduser()
        if cand.is_file():
            path = cand
    if path is not None:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(("private pattern", re.compile(line, re.I)))
    for e in extra or []:
        pats.append(("extra pattern", re.compile(e, re.I)))
    return pats, path


def is_text(path):
    try:
        with open(str(path), "rb") as fh:
            return b"\0" not in fh.read(2048)
    except OSError:
        return False


def scan_text(text, user_patterns):
    """Yield (lineno, kind, excerpt)."""
    for n, line in enumerate(text.splitlines(), 1):
        for m in EMAIL.finditer(line):
            domain = m.group(0).split("@", 1)[1].lower()
            if domain.split(".")[0] != "example":
                yield n, "email", m.group(0)
        for rx in HOME_PATHS:
            for m in rx.finditer(line):
                if m.group(1).lower() not in PLACEHOLDERS:
                    yield n, "home path", m.group(0)
        pinned = bool(PINNED_COMMIT.search(line))
        for kind, rx in SECRETS:
            if pinned and kind in COMMIT_SENSITIVE:
                continue
            if rx.search(line):
                yield n, "possible secret (" + kind + ")", "[redacted]"
        for kind, rx in user_patterns:
            m = rx.search(line)
            if m:
                yield n, kind, m.group(0)


def scan_dir(root, user_patterns):
    root = Path(root)
    hits = []
    files = [root] if root.is_file() else sorted(root.rglob("*"))
    for p in files:
        rel_parts = p.relative_to(root).parts if root.is_dir() else ()
        if not p.is_file() or p.is_symlink() or SKIP_DIRS & set(rel_parts):
            continue
        if not is_text(p):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for n, kind, ex in scan_text(text, user_patterns):
            hits.append((str(p.relative_to(root)) if root.is_dir() else p.name, n, kind, ex))
    return hits


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dir")
    ap.add_argument("--extra-pattern", action="append", default=[])
    ap.add_argument("--patterns-file")
    ap.add_argument("--no-default-patterns", action="store_true")
    a = ap.parse_args(argv[1:])
    try:
        pats, used = load_patterns(a.patterns_file, a.extra_pattern, not a.no_default_patterns)
    except (OSError, re.error) as e:
        print("ERROR bad patterns: {}".format(e), file=sys.stderr)
        return 2
    print("patterns file: {}".format(used if used else "none (skipped)"))
    hits = scan_dir(a.dir, pats)
    for f, n, kind, ex in hits:
        print("HIT {}:{}  {}  {}".format(f, n, kind, ex))
    print("RESULT {}".format("FAIL ({} hits)".format(len(hits)) if hits else "OK"))
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
