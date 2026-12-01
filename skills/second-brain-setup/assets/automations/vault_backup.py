#!/usr/bin/env python3
"""Incremental backup of the Obsidian vault into Google Drive (no LLM, no tokens).

Layout inside the backup root (default: <My Drive>/{{backup_folder}}/):
  current/                 live mirror of the vault (only new/changed files are copied)
  versions/<stamp>/        the previous copy of every file that was overwritten or deleted
  full/<stamp>.zip         full snapshots (one per day at most, newest KEEP_FULL kept)
  manifests/<stamp>.json   what each run saw and did
  state.json               file sizes + mtimes from the last run (change detection)

Every run that changes something appends an entry to the vault log
({{brain}}/06 Bridge/05 Backup log.md). Restore guide:
{{brain}}/04 Knowledge/06 Playbooks/01 Restore from backup.md.

Python 3.9+, standard library only. Exit codes: 0 ok, 1 failed, 4 already running.
"""
import argparse
import datetime as dt
import fnmatch
import glob
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

KEEP_FULL = 3            # full zip snapshots kept (plus the live mirror in current/)
FULL_EVERY_HOURS = 24    # at most one full snapshot per day
KEEP_VERSIONS_DAYS = 30  # old copies of changed/deleted files
LOG_ENTRIES = 60         # entries kept in the vault log
LOG_FILES_SHOWN = 25     # files listed per entry (full list in the manifest)

LOG_REL = "{{bridge}}/05 Backup log.md"
DEFAULT_VAULT = Path("{{vault}}")
DRIVE_ROOT = "{{drive_root}}"  # empty: found automatically
BACKUP_FOLDER = "{{backup_folder}}"
LOCK_DIR = Path("{{log_dir}}")
EXCLUDE_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".trash",
                ".pytest_cache", ".mypy_cache", "02_private",
                ".claude", ".playwright-mcp"}  # session worktrees and browser caches: copies, not sources
EXCLUDE_FILES = [".DS_Store", "*.pyc", "workspace.json", "workspace-mobile.json",
                 ".~lock.*", "*.tmp", "*.swp",
                 # secrets and local state never leave this computer (kept in line with .gitignore).
                 # *.kdbx is NOT excluded on purpose: the encrypted KeePass file is the offsite copy.
                 "*.local.json", ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.p8",
                 "*.enc", "*.enc.*", "id_rsa*", "id_ed25519*", "*.db"]
KEEP_FILES = [".env.example"]  # templates with no values


def excluded(name, is_dir):
    if is_dir:
        # client projects (`NN <name> [client]`) keep their own private repos
        return name in EXCLUDE_DIRS or name.endswith("[client]")
    if name in KEEP_FILES:
        return False
    return any(fnmatch.fnmatch(name, p) for p in EXCLUDE_FILES)

STAMP_FMT = "%Y-%m-%d_%H%M%S"
MARK_START = "<!-- backups:start -->"
MARK_END = "<!-- backups:end -->"
ENTRIES_MARK = "<!-- entries below -->"


def now():
    return dt.datetime.now().replace(microsecond=0)


def default_target():
    """<My Drive>/<BACKUP_FOLDER>, found without hardcoding the account (macOS, Windows)."""
    if DRIVE_ROOT:
        return Path(DRIVE_ROOT).expanduser() / BACKUP_FOLDER
    hits = sorted(glob.glob(str(Path.home() / "Library" / "CloudStorage" / "GoogleDrive-*" / "My Drive")))
    hits += [str(p) for p in (Path("G:/My Drive"), Path.home() / "Google Drive" / "My Drive") if p.exists()]
    if not hits:
        return None
    return Path(hits[0]) / BACKUP_FOLDER


def scan(vault):
    """{relative posix path: [size, mtime_ns]} for every file to back up."""
    files = {}
    for root, dirs, names in os.walk(vault):
        dirs[:] = sorted(d for d in dirs if not excluded(d, True))
        for n in names:
            if excluded(n, False):
                continue
            p = Path(root) / n
            if p.is_symlink() or not p.is_file():
                continue
            st = p.stat()
            rel = p.relative_to(vault).as_posix()
            if rel != LOG_REL:  # the log is copied after each run, so it never triggers a run itself
                files[rel] = [st.st_size, st.st_mtime_ns]
    return files


def diff(old, new):
    added = sorted(k for k in new if k not in old)
    changed = sorted(k for k in new if k in old and list(old[k]) != list(new[k]))
    deleted = sorted(k for k in old if k not in new)
    return added, changed, deleted


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(p, data):
    """Write JSON via a LOCAL temp file, then copy it onto p (retrying).

    The target may live in Google Drive for desktop, whose file provider can raise
    EDEADLK ("Resource deadlock avoided") on open/rename of a *.tmp inside Drive.
    So no temp file is ever created next to the target."""
    import tempfile, time
    fd, local = tempfile.mkstemp(prefix="vault_backup_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=1, sort_keys=True))
        last = None
        for attempt in range(4):
            try:
                shutil.copyfile(local, str(p))
                return
            except OSError as e:
                last = e
                time.sleep(2 * (attempt + 1))
        raise last
    finally:
        try:
            os.unlink(local)
        except OSError:
            pass


def keep_old(target, rel, stamp):
    """Move the current mirror copy of rel into versions/<stamp>/ (if there is one)."""
    src = target / "current" / rel
    if src.exists():
        dst = target / "versions" / stamp / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return True
    return False


def full_snapshot(vault, files, target, stamp):
    out = target / "full" / (stamp + ".zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files) + ([LOG_REL] if (vault / LOG_REL).exists() else []):
            try:
                z.write(vault / rel, rel)
            except OSError:
                pass  # file vanished mid-run; the next run catches it
    with zipfile.ZipFile(tmp) as z:
        bad = z.testzip()
    if bad:
        tmp.unlink()
        raise RuntimeError("full snapshot failed its check at " + bad)
    os.replace(tmp, out)
    return out


def prune(target, today):
    removed = []
    zips = sorted((target / "full").glob("*.zip"))
    for z in zips[:-KEEP_FULL] if len(zips) > KEEP_FULL else []:
        z.unlink()
        removed.append("full/" + z.name)
    cutoff = today - dt.timedelta(days=KEEP_VERSIONS_DAYS)
    vdir = target / "versions"
    if vdir.exists():
        for d in sorted(vdir.iterdir()):
            try:
                when = dt.datetime.strptime(d.name, STAMP_FMT)
            except ValueError:
                continue
            if d.is_dir() and when < cutoff:
                shutil.rmtree(d)
                removed.append("versions/" + d.name)
    mdir = target / "manifests"
    if mdir.exists():
        for m in sorted(mdir.glob("*.json")):
            try:
                when = dt.datetime.strptime(m.stem, STAMP_FMT)
            except ValueError:
                continue
            if when < cutoff:
                m.unlink()
    return removed


def short_path(p):
    """Path without the Google account part (no email in the vault log)."""
    s = str(p)
    return "My Drive" + s.split("My Drive", 1)[1] if "My Drive" in s else s


def stored_block(target, files_n, run):
    zips = sorted((target / "full").glob("*.zip"), reverse=True)
    vers = sorted([d.name for d in (target / "versions").iterdir() if d.is_dir()]
                  if (target / "versions").exists() else [])
    lines = [MARK_START,
             "Updated: " + run + " · backup root: `" + short_path(target) + "`",
             "",
             "- **current/**: live mirror, " + str(files_n) + " files (latest state).",
             "- **full/** (newest first, " + str(KEEP_FULL) + " kept): "
             + (", ".join("`" + z.name + "` (" + "{:.1f}".format(z.stat().st_size / 1e6) + " MB)" for z in zips) or "none yet") + ".",
             "- **versions/**: " + (str(len(vers)) + " runs, `" + vers[0] + "` → `" + vers[-1] + "`"
                                    if vers else "none yet") + " (old copies kept " + str(KEEP_VERSIONS_DAYS) + " days).",
             MARK_END]
    return "\n".join(lines)


LOG_HEADER = """# Backup log

Written by `vault_backup.py` (second-brain-setup, runs hourly). Don't edit by hand.
One entry per run that found changes or failed, newest first. Full file lists: `manifests/<stamp>.json` in the backup root.
To restore anything: `{{brain}}/04 Knowledge/06 Playbooks/01 Restore from backup.md`.

## Stored backups

{block}

## Runs

{mark}
"""


def write_log(vault, target, entry, files_n, when):
    p = vault / LOG_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    if target is not None and target.exists():
        block = stored_block(target, files_n, when)
    elif target is None and p.exists():
        block = None  # entry from another tool: keep the stored-backups block as it is
    else:
        block = MARK_START + "\nBackup root not reachable.\n" + MARK_END
    if p.exists():
        text = p.read_text(encoding="utf-8")
    else:
        text = LOG_HEADER.format(block=block or MARK_START + "\nNo backup yet.\n" + MARK_END, mark=ENTRIES_MARK)
    if block is not None and MARK_START in text and MARK_END in text:
        a, rest = text.split(MARK_START, 1)
        text = a + block + rest.split(MARK_END, 1)[1]
    if ENTRIES_MARK not in text:
        text = text.rstrip() + "\n\n" + ENTRIES_MARK + "\n"
    head, body = text.split(ENTRIES_MARK, 1)
    old = [e.strip() for e in re.split(r"\n(?=### )", body) if e.strip().startswith("### ")]
    entries = [entry.strip()] + old[:LOG_ENTRIES - 1]
    text = head + ENTRIES_MARK + "\n\n" + "\n\n".join(entries) + "\n"
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)


def listing(title, items):
    if not items:
        return []
    shown = ["  - `" + i + "`" for i in items[:LOG_FILES_SHOWN]]
    more = len(items) - LOG_FILES_SHOWN
    if more > 0:
        shown.append("  - … +" + str(more) + " more (see manifest)")
    return ["- " + title + " (" + str(len(items)) + "):"] + shown


def stat_of(p):
    st = p.stat()
    return [st.st_size, st.st_mtime_ns]


def pull_from_drive(vault, target, state, stamp):
    """Fallback for work done straight in Drive (phone, other LLMs, computer off): files changed or
    added in current/ since this script last wrote them are copied into the vault.
    If the vault file changed too, the vault keeps its version and the Drive one is saved
    in versions/<stamp>-drive/ (listed as a conflict). Deletions in Drive are ignored."""
    mirror, old = state.get("mirror"), state.get("files", {})
    cur = target / "current"
    if mirror is None or not cur.exists():
        return [], []
    pulled, conflicts = [], []
    for rel, st in sorted(scan(cur).items()):
        if mirror.get(rel) == st or (rel not in mirror and rel in old):
            continue
        vp = vault / rel
        if vp.exists() and stat_of(vp) != old.get(rel):
            if vp.read_bytes() != (cur / rel).read_bytes():
                dst = target / "versions" / (stamp + "-drive") / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(cur / rel), str(dst))
                conflicts.append(rel)
            continue
        if vp.exists() and vp.read_bytes() == (cur / rel).read_bytes():
            mirror[rel] = st  # only Drive's timestamp moved; nothing to pull
            continue
        if vp.exists():
            dst = target / "versions" / stamp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(vp), str(dst))
        vp.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(cur / rel), str(vp))
        old[rel] = stat_of(vp)
        mirror[rel] = st
        pulled.append(rel)
    return pulled, conflicts


def run(vault, target, force_full=False, dry_run=False, today=None):
    today = today or now()
    stamp = today.strftime(STAMP_FMT)
    when = today.strftime("%Y-%m-%d %H:%M")
    if target is None:
        raise RuntimeError("Google Drive folder not found (is Google Drive for desktop running?)")
    if not target.parent.parent.exists():
        raise RuntimeError("backup drive not reachable: " + str(target.parent.parent))
    files = scan(vault)
    state = load_json(target / "state.json", {"files": {}, "last_full": None})
    pulled, conflicts = ([], []) if dry_run else pull_from_drive(vault, target, state, stamp)
    if pulled:
        files = scan(vault)
    added, changed, deleted = diff(state.get("files", {}), files)
    last_full = state.get("last_full")
    full_due = force_full or not last_full or \
        today - dt.datetime.strptime(last_full, STAMP_FMT) >= dt.timedelta(hours=FULL_EVERY_HOURS)
    if dry_run:
        return {"added": added, "changed": changed, "deleted": deleted, "full_due": full_due, "logged": False}
    if state.get("mirror") is None and state.get("files"):
        state["mirror"] = {r: stat_of(target / "current" / r) for r in state["files"]
                           if (target / "current" / r).exists()}  # one-time upgrade
        write_json(target / "state.json", state)
    if not (added or changed or deleted or full_due or pulled or conflicts):
        return {"added": [], "changed": [], "deleted": [], "full_due": False, "logged": False,
                "pulled": [], "conflicts": []}

    (target / "current").mkdir(parents=True, exist_ok=True)
    kept = 0
    for rel in changed + deleted:
        kept += keep_old(target, rel, stamp)
    copied = []
    for rel in added + changed:
        dst = target / "current" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(str(vault / rel), str(dst))
            copied.append(rel)
        except OSError:
            files.pop(rel, None)  # vanished mid-run; retried next run
    zip_path = full_snapshot(vault, files, target, stamp) if full_due else None
    removed = prune(target, today)

    manifest = {"stamp": stamp, "vault": str(vault), "files_total": len(files),
                "added": added, "changed": changed, "deleted": deleted,
                "pulled_from_drive": pulled, "drive_conflicts": conflicts, "old_copies_kept": kept, "full_snapshot": zip_path.name if zip_path else None,
                "pruned": removed}
    (target / "manifests").mkdir(exist_ok=True)
    write_json(target / "manifests" / (stamp + ".json"), manifest)
    mirror = {r: stat_of(target / "current" / r) for r in files if (target / "current" / r).exists()}
    write_json(target / "state.json", {"files": files, "mirror": mirror,
                                       "last_full": stamp if zip_path else last_full, "last_run": stamp})

    lines = ["### " + when + " · OK · " + str(len(added)) + " new, " + str(len(changed))
             + " changed, " + str(len(deleted)) + " deleted" + (" · full snapshot" if zip_path else "")
             + (" · " + str(len(pulled)) + " pulled from Drive" if pulled else "")
             + (" · " + str(len(conflicts)) + " CONFLICT" if conflicts else "")]
    lines += ["- Process: scanned " + str(len(files)) + " files; copied " + str(len(copied))
              + " to `current/`; " + str(kept) + " old copies moved to `versions/" + stamp + "/`"
              + ("; full snapshot `full/" + zip_path.name + "` (checked)" if zip_path else "")
              + ("; pruned " + ", ".join("`" + r + "`" for r in removed) if removed else "") + "."]
    lines += listing("Pulled from Drive into the vault (old vault copy in versions/)", pulled)
    lines += listing("CONFLICT: changed in Drive and in the vault; vault kept, Drive copy in versions/"
                     + stamp + "-drive/", conflicts)
    lines += listing("New", added) + listing("Changed", changed) + listing("Deleted (old copy in versions/)", deleted)
    lines.append("- Manifest: `manifests/" + stamp + ".json`")
    write_log(vault, target, "\n".join(lines), len(files), when)
    log_copy = target / "current" / LOG_REL
    log_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(vault / LOG_REL), str(log_copy))
    return dict(manifest, logged=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    ap.add_argument("--target", type=Path, default=None, help="backup root (default: My Drive/{{backup_folder}})")
    ap.add_argument("--full", action="store_true", help="make a full snapshot now")
    ap.add_argument("--dry-run", action="store_true", help="show what would be backed up; change nothing")
    a = ap.parse_args(argv)
    target = a.target or default_target()
    lock = LOCK_DIR / "vault-backup.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        age = dt.datetime.now().timestamp() - lock.stat().st_mtime
        if age < 3 * 3600:
            print("already running")
            return 4
        lock.unlink()  # stale lock from a crashed run
        return main(argv)
    try:
        r = run(a.vault, target, force_full=a.full, dry_run=a.dry_run)
        print("{} new, {} changed, {} deleted, full snapshot: {}".format(
            len(r["added"]), len(r["changed"]), len(r["deleted"]),
            r.get("full_snapshot") or ("due" if r.get("full_due") else "no")))
        if a.dry_run:
            for k in ("added", "changed", "deleted"):
                for f in r[k][:50]:
                    print(k[0].upper(), f)
        return 0
    except Exception as e:  # report every failure in the vault log
        when = now().strftime("%Y-%m-%d %H:%M")
        try:
            write_log(a.vault, target, "### " + when + " · FAILED\n- Error: " + str(e)
                      + "\n- Nothing in the vault was changed. Previous backups are untouched.", 0, when)
        except Exception:
            pass
        print("FAILED: " + str(e), file=sys.stderr)
        return 1
    finally:
        try:
            lock.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
