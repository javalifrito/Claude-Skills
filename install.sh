#!/usr/bin/env bash
# javali-skills installer (macOS/Linux). Never uses sudo, never deletes anything, never overwrites a non-empty folder.
#   curl -fsSL https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.sh | bash
# Flags (pass with: ... | bash -s -- --yes): --yes, --dir DIR, --ref REF (tag or commit)
set -euo pipefail

REPO_URL="https://github.com/javalifrito/javali-skills"
DIR="${JAVALI_SKILLS_DIR:-$HOME/Projects/javali-skills}"
REF=""
YES=0

say() { printf '%s\n' "$*"; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

dir_not_empty() { [ -e "$DIR" ] && [ -n "$(ls -A "$DIR" 2>/dev/null)" ]; }

sha256_of() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}'
  elif command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
  else die "shasum or sha256sum is required to verify the download."
  fi
}

fetch_zip() {
  command -v curl >/dev/null 2>&1 || die "git is missing and so is curl; install one of them."
  command -v unzip >/dev/null 2>&1 || die "git is missing and so is unzip; install one of them."
  dir_not_empty && die "$DIR exists and is not empty. Use --dir to pick a new or empty folder."
  local base tmp want got
  if [ -n "$REF" ]; then
    base="$REPO_URL/releases/download/$REF"
  else
    base="$REPO_URL/releases/latest/download"
  fi
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  say "git not found; downloading $base/javali-skills-full.zip"
  curl -fsSL "$base/javali-skills-full.zip" -o "$tmp/full.zip"
  curl -fsSL "$base/SHA256SUMS.txt" -o "$tmp/SHA256SUMS.txt"
  want="$(awk '$2 == "javali-skills-full.zip" {print $1}' "$tmp/SHA256SUMS.txt")"
  [ -n "$want" ] || die "javali-skills-full.zip is not listed in SHA256SUMS.txt."
  got="$(sha256_of "$tmp/full.zip")"
  [ "$want" = "$got" ] || die "checksum mismatch (expected $want, got $got). Nothing was unpacked."
  say "Checksum OK ($got)"
  mkdir -p "$DIR"
  unzip -q "$tmp/full.zip" -d "$DIR"
  rm -rf "$tmp"
  trap - EXIT
}

main() {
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
  case "$REF" in
    -*|*[!A-Za-z0-9._/-]*) die "--ref must be a tag or commit (letters, digits, . _ / -)." ;;
  esac

  command -v python3 >/dev/null 2>&1 || die "python3 is required (https://www.python.org/downloads/)."

  if command -v git >/dev/null 2>&1; then
    if [ -d "$DIR/.git" ]; then
      say "Updating $DIR"
      git -C "$DIR" fetch --tags --quiet origin
      if [ -n "$REF" ]; then
        git -C "$DIR" checkout --quiet "$REF" --
      else
        # An earlier --ref leaves a detached HEAD; return to main before pulling.
        if ! git -C "$DIR" symbolic-ref -q HEAD >/dev/null; then
          git -C "$DIR" checkout --quiet main --
        fi
        git -C "$DIR" pull --ff-only --quiet
      fi
    elif dir_not_empty; then
      die "$DIR exists and is not a javali-skills clone. Use --dir to pick another folder."
    else
      say "Cloning into $DIR"
      mkdir -p "$(dirname "$DIR")"
      git clone --quiet -- "$REPO_URL" "$DIR"
      if [ -n "$REF" ]; then git -C "$DIR" checkout --quiet "$REF" --; fi
    fi
  else
    fetch_zip
  fi

  [ -f "$DIR/tools/sync_skills.py" ] || die "tools/sync_skills.py not found in $DIR."

  say ""
  say "Dry run (nothing is changed yet):"
  python3 "$DIR/tools/sync_skills.py" --dry-run

  local APPLY=0 ANSWER=""
  if [ "$YES" -eq 1 ]; then
    APPLY=1
  elif { : < /dev/tty; } 2>/dev/null; then
    printf 'Apply? [y/N] ' > /dev/tty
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
}

main "$@"
