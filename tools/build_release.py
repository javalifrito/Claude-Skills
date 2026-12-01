#!/usr/bin/env python3
"""Build release zips for javali-skills (Python 3.9+, standard library only).

Writes into --out (default: dist):
  <skill>.zip               one per skills/<skill>/ with a SKILL.md; top folder is <skill>/
                            (the layout claude.ai Settings > Capabilities > Skills expects)
  javali-skills-full.zip    the whole repo needed to install offline
  SHA256SUMS.txt            checksums of every zip

Deterministic: sorted entries, fixed timestamps, fixed permissions, so the same
tree always gives byte-identical zips.

Usage: python3 tools/build_release.py [--out dist] [--version vX.Y.Z]
Exit codes: 0 ok, 1 a SKILL.md has no `name:` matching its folder.
"""
import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
EXCLUDE_NAMES = {"__pycache__", ".git", "dist", ".DS_Store", ".claude"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
FULL_TOP = ["skills", "packs", "tools"]
# Included only when present (and, in a git checkout, tracked).
FULL_FILES = ["shared-skills.json", "CATALOG.md", "SHARING.md", "README.md",
              "install.sh", "install.ps1", "LICENSE", "LICENSE.md", "LICENSE.txt"]


def skip(rel: Path) -> bool:
    return (any(p in EXCLUDE_NAMES for p in rel.parts)
            or rel.suffix in EXCLUDE_SUFFIXES)


def tracked_files(root: Path):
    """Set of git-tracked posix paths relative to root, or None when root is not in a git repo."""
    try:
        top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        if Path(top).resolve() != Path(root).resolve():
            return None
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                             capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return {n.decode("utf-8", "surrogateescape") for n in out.split(b"\0") if n}


def files_under(base: Path, root: Path, tracked=None):
    """Sorted (posix name relative to root, absolute path) for files under base.
    With `tracked` (a set of git paths) only tracked files are taken."""
    out = []
    for p in base.rglob("*"):
        rel = p.relative_to(root)
        if not p.is_file() or skip(rel):
            continue
        if tracked is not None and rel.as_posix() not in tracked:
            continue
        out.append((rel.as_posix(), p))
    return sorted(out)


def write_zip(dest: Path, entries):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(str(dest), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, path in sorted(entries):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            exe = bool(path.stat().st_mode & 0o111)
            info.external_attr = (0o100755 if exe else 0o100644) << 16
            info.create_system = 3
            z.writestr(info, path.read_bytes())


def skill_name(skill_md: Path):
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return None
    n = re.search(r"^name:\s*(.+?)\s*$", m.group(1), re.M)
    return n.group(1).strip().strip("'\"") if n else None


def build(out: Path, root: Path = ROOT):
    out.mkdir(parents=True, exist_ok=True)
    zips = []
    tracked = tracked_files(root)
    skills_dir = root / "skills"
    for d in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        md = d / "SKILL.md"
        if not md.is_file():
            continue
        name = skill_name(md)
        if name != d.name:
            raise ValueError("{}: `name:` is {!r}, expected {!r}".format(
                md.relative_to(root).as_posix(), name, d.name))
        dest = out / (d.name + ".zip")
        write_zip(dest, files_under(d, skills_dir, None if tracked is None else {
            n[len('skills/'):] for n in tracked if n.startswith('skills/')}))  # names start with <skill>/
        zips.append(dest)
    entries = []
    for t in FULL_TOP:
        if (root / t).is_dir():
            entries += files_under(root / t, root, tracked)
    for f in FULL_FILES:
        if (root / f).is_file() and (tracked is None or f in tracked):
            entries.append((f, root / f))
    full = out / "javali-skills-full.zip"
    write_zip(full, entries)
    zips.append(full)
    sums = out / "SHA256SUMS.txt"
    sums.write_text("".join(
        "{}  {}\n".format(hashlib.sha256(z.read_bytes()).hexdigest(), z.name)
        for z in sorted(zips)), encoding="utf-8")
    return zips + [sums]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="dist")
    ap.add_argument("--version", default="",
                    help="release tag, shown only; zips carry no version so they stay reproducible")
    a = ap.parse_args(argv)
    try:
        made = build(Path(a.out))
    except ValueError as e:
        print("error:", e, file=sys.stderr)
        return 1
    print("javali-skills {}".format(a.version or "(unversioned)"))
    for p in made:
        print("  {:>9,} bytes  {}".format(p.stat().st_size, p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
