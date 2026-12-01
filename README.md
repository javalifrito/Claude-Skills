# javali-skills

Skills by [@javalifrito](https://github.com/javalifrito) for every LLM (Claude, Codex, Antigravity/Gemini, Hermes). Agent Skills format, one folder per skill in `skills/`, single-subject packs in `packs/`. **Start with [CATALOG.md](CATALOG.md).**

## Install

One command gets you everything: the Ai-Starting-Setup skill plus the shared skills, linked into every LLM tool you have (Claude Code, Codex, Antigravity, Gemini CLI).

**macOS / Linux** (needs `python3`; `git` recommended):

```bash
curl -fsSL https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.sh | bash
```

Prefer to read it first? Download, read, then run:

```bash
curl -fsSLO https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.sh
less install.sh
bash install.sh
```

**Windows** (PowerShell, needs Python from python.org):

```powershell
irm https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.ps1 | iex
```

**Claude on the web / phone (claude.ai):** download `<skill-name>.zip` from the [latest release](../../releases/latest) (for example `ai-starting-setup.zip`) and upload it at Settings, Capabilities, Skills. Each zip has the skill folder as its top level, as claude.ai expects. Check downloads against `SHA256SUMS.txt` in the same release.

**Offline:** download `javali-skills-full.zip` from the latest release, unzip it, then run `python3 tools/sync_skills.py --dry-run` and `python3 tools/sync_skills.py` from the unzipped folder.

**What the installer does:** clones the repo to `~/Projects/javali-skills` (or pulls updates with `--ff-only`; without git it downloads the full zip), shows a dry run of every link it would make, and asks `Apply? [y/N]`. With no terminal it stops after the dry run and prints the command. Options: `--yes`, `--dir DIR`, `--ref TAG_OR_COMMIT` (or the `JAVALI_SKILLS_DIR` variable). Pass them through the pipe with `... | bash -s -- --yes`. On Windows, download `install.ps1` first and use `-Yes`, `-Dir`, `-Ref`.

**What it never does:** use sudo or admin rights, delete or overwrite your files, touch anything outside the skills folders of tools you have installed, or send data anywhere.

**Next step:** open your LLM tool in your vault folder and say "run the ai-starting-setup skill". Or run `python3 ~/Projects/javali-skills/skills/ai-starting-setup/scripts/brain_setup.py check`.

Maintainers: `python3 tools/build_release.py --out dist` builds the zips; pushing a `v*` tag publishes them as a GitHub release.

## Skills

| Skill | What it does |
|---|---|
| [ai-starting-setup](skills/ai-starting-setup/) | Sets up, checks or repairs a second brain every LLM shares: Obsidian vault, shared rules, private GitHub copy, Google Drive backup, health alerts, shared skills. Newbie-friendly, step by step, never overwrites. |
| [skill-security-audit](skills/skill-security-audit/) | Audits any shared skill, plugin, MCP server or hook before you install it. Returns APPROVE / APPROVE WITH CONDITIONS / REJECT. |

Manual install of one skill (Claude Code): copy its folder to `~/.claude/skills/<skill-name>/`. For all tools at once see [SHARING.md](SHARING.md).
