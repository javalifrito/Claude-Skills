#!/bin/bash
# Two-way sync: Obsidian vault <-> its private GitHub repo. Keeps BOTH versions on conflict.
# Installed by second-brain-setup (source: assets/automations/vault-sync.sh). Zero tokens.
V="{{vault}}"
LOG="{{log_dir}}/vault-sync.log"
LAST="{{log_dir}}/vault-sync-last.txt"
CONF="{{inbox}}/SYNC CONFLICT.md"
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
mkdir -p "{{log_dir}}"
cd "$V" || exit 1
# Lock: only one run at a time (two overlapping runs can roll back a merge)
LOCK="{{log_dir}}/vault-sync.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +15 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null; mkdir "$LOCK" 2>/dev/null || { log "locked, skipping"; exit 0; }
  else log "another run in progress, skipping"; exit 0; fi
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT
G=$(git rev-parse --git-dir)
if [ -d "$G/rebase-merge" ] || [ -d "$G/rebase-apply" ] || [ -f "$G/MERGE_HEAD" ]; then log "merge/rebase in progress, skipping"; exit 0; fi
git add -A
if ! git diff --cached --quiet; then
  git commit -q -m "auto: sync $(date -u +%FT%TZ)" >>"$LOG" 2>&1 || { log "commit blocked (pre-commit hook or error), no push"; exit 1; }
fi
git fetch -q origin >>"$LOG" 2>&1 || { log "fetch failed"; exit 1; }
if git rev-parse -q --verify origin/main >/dev/null; then
  if ! git pull -q --rebase --autostash origin main >>"$LOG" 2>&1; then
    FILES=$(git diff --name-only --diff-filter=U)
    git rebase --abort >>"$LOG" 2>&1
    STAMP=$(date +"%Y-%m-%d %H%M")
    mkdir -p "$(dirname "$CONF")"
    { echo "# Sync conflict $STAMP"; echo; echo "Both versions were kept. Local file is unchanged; GitHub's version is saved next to it."; echo; } > "$CONF"
    printf '%s\n' "$FILES" | while IFS= read -r f; do
      [ -z "$f" ] && continue
      ext="${f##*.}"; base="${f%.*}"; copy="$base (GitHub copy $STAMP).$ext"
      if git show "origin/main:$f" > "$copy" 2>/dev/null; then echo "- [[$f]] <-> [[$copy]]" >> "$CONF"; else rm -f "$copy"; echo "- $f (deleted on GitHub, kept locally)" >> "$CONF"; fi
    done
    git add -A
    git commit -q -m "auto: conflict, both versions kept" >>"$LOG" 2>&1 || { log "conflict commit failed"; exit 1; }
    git pull -q --no-rebase -X ours --no-edit origin main >>"$LOG" 2>&1 || { git merge --abort >/dev/null 2>&1; log "merge -X ours failed, no push"; exit 1; }
    log "conflict handled, both versions kept"
  fi
fi
if git push -q origin main >>"$LOG" 2>&1; then date -u +%FT%TZ > "$LAST"; log "push ok"; else log "push failed"; exit 1; fi
