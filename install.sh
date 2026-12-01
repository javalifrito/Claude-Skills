#!/usr/bin/env bash
# javali-skills installer (macOS/Linux). Never uses sudo, never deletes anything.
#   curl -fsSL https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.sh | bash
# Flags (pass with: ... | bash -s -- --yes): --yes, --dir DIR, --ref REF (tag or commit)
set -euo pipefail

REPO_URL="https://github.com/javalifrito/javali-skills"
DIR="${JAVALI_SKILLS_DIR:-$HOME/Projects/javali-skills}"
REF=""
YES=0

while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y) YES=1 ;;
    --dir) shift; DIR="${1:?--dir needs a folder}" ;;
    --ref) shift; REF="${1:?--ref needs a tag or commit}" ;;
    -h|--help) echo "Usage: install.sh [--yes] [--dir DIR] [--ref REF]"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

say() { printf '%s\n' "$*"; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

command -v python3 >/dev/null 2>&1 || die "python3 is required (https://www.python.org/downloads/)."

fetch_zip() {
  command -v curl >/dev/null 2>&1 || die "git is missing and so is curl; install one of them."
  command -v unzip >/dev/null 2>&1 || die "git is missing and so is unzip; install one of them."
  local url tmp
  if [ -n "$REF" ]; then
    url="$REPO_URL/releases/download/$REF/javali-skills-full.zip"
  else
    url="$REPO_URL/releases/latest/download/javali-skills-full.zip"
  fi
  tmp="$(mktemp -d)"
  say "git not found; downloading $url"
  curl -fsSL "$url" -o "$tmp/full.zip"
  mkdir -p "$DIR"
  unzip -q -o "$tmp/full.zip" -d "$DIR"
  rm -rf "$tmp"
}

if command -v git >/dev/null 2>&1; then
  if [ -d "$DIR/.git" ]; then
    say "Updating $DIR"
    git -C "$DIR" fetch --tags --quiet origin
    if [ -n "$REF" ]; then
      git -C "$DIR" checkout --quiet "$REF"
    else
      git -C "$DIR" pull --ff-only --quiet
    fi
  elif [ -e "$DIR" ] && [ -n "$(ls -A "$DIR" 2>/dev/null)" ]; then
    die "$DIR exists and is not a javali-skills clone. Use --dir to pick another folder."
  else
    say "Cloning into $DIR"
    mkdir -p "$(dirname "$DIR")"
    git clone --quiet "$REPO_URL" "$DIR"
    if [ -n "$REF" ]; then git -C "$DIR" checkout --quiet "$REF"; fi
  fi
else
  fetch_zip
fi

[ -f "$DIR/tools/sync_skills.py" ] || die "tools/sync_skills.py not found in $DIR."

say ""
say "Dry run (nothing is changed yet):"
python3 "$DIR/tools/sync_skills.py" --dry-run

APPLY=0
if [ "$YES" -eq 1 ]; then
  APPLY=1
elif { : < /dev/tty; } 2>/dev/null; then
  printf 'Apply? [y/N] ' > /dev/tty
  ANSWER=""
  read -r ANSWER < /dev/tty || ANSWER=""
  case "$ANSWER" in y|Y|yes|YES) APPLY=1 ;; esac
else
  say ""
  say "No terminal to ask on, so nothing was applied. To apply, run:"
  say "  python3 \"$DIR/tools/sync_skills.py\""
fi

if [ "$APPLY" -eq 1 ]; then
  python3 "$DIR/tools/sync_skills.py"
  say ""
  say "Done. Restart your LLM tool so it rescans its skills."
fi

say ""
say "Next step: open your LLM tool in your vault folder and say:"
say "  run the ai-starting-setup skill"
say "Or run the check directly:"
say "  python3 \"$DIR/skills/ai-starting-setup/scripts/brain_setup.py\" check"
