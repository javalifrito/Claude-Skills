#!/usr/bin/env python3
"""Lint an Agent Skills folder. Usage: python3 -I lint_skill.py <skill-dir>
Exit 1 on errors. Read-only, offline, standard library only (Python 3.9+)."""
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9-]{1,64}$")
REF_RE = re.compile(r"(?<![\w/.-])((?:scripts|references|assets|agents)/[A-Za-z0-9_./-]*[A-Za-z0-9_])")
TOKEN_WARN = 5000


def split_front_matter(text):
    if not text.startswith("---"):
        return None, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not m:
        return None, text
    fm = {}
    key = None
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if km:
            key = km.group(1)
            fm[key] = km.group(2).strip()
        elif key and line.strip():
            fm[key] = (fm[key] + " " + line.strip()).strip()
    for k, v in fm.items():
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            fm[k] = v[1:-1]
    return fm, m.group(2)


def lint(skill_dir):
    """Return (errors, warnings, info) lists of strings."""
    errors, warnings, info = [], [], []
    root = Path(skill_dir)
    skill_md = root / "SKILL.md"
    if not root.is_dir():
        return ["not a directory: {}".format(root)], warnings, info
    if not skill_md.is_file():
        return ["SKILL.md missing"], warnings, info
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fm, body = split_front_matter(text)
    if fm is None:
        errors.append("front matter missing or not closed with ---")
        fm = {}
    name = fm.get("name", "")
    if not name:
        errors.append("front matter: name missing")
    else:
        if not NAME_RE.match(name):
            errors.append("name {!r} does not match ^[a-z0-9-]{{1,64}}$".format(name))
        if name != root.resolve().name:
            errors.append("name {!r} must equal folder name {!r}".format(name, root.resolve().name))
    desc = fm.get("description", "")
    if not desc:
        errors.append("front matter: description missing")
    else:
        if len(desc) > 1024:
            errors.append("description is {} chars (max 1024)".format(len(desc)))
        if "<" in desc or ">" in desc:
            errors.append("description contains angle brackets")
    tokens = len(body) // 4
    info.append("body: {} chars, ~{} tokens (chars/4)".format(len(body), tokens))
    if tokens > TOKEN_WARN:
        warnings.append("body is ~{} tokens (over {})".format(tokens, TOKEN_WARN))
    seen = set()
    for m in REF_RE.finditer(body):
        ref = m.group(1)
        if ref in seen:
            continue
        seen.add(ref)
        if not (root / ref).exists():
            errors.append("referenced path does not exist: {}".format(ref))
    files = sorted(str(p.relative_to(root)) for p in root.rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts)
    info.append("files ({}): {}".format(len(files), ", ".join(files)))
    return errors, warnings, info


def main(argv):
    if len(argv) != 2:
        print("usage: lint_skill.py <skill-dir>", file=sys.stderr)
        return 2
    errors, warnings, info = lint(argv[1])
    for line in info:
        print("INFO  " + line)
    for line in warnings:
        print("WARN  " + line)
    for line in errors:
        print("ERROR " + line)
    print("RESULT {}".format("FAIL" if errors else "OK"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
