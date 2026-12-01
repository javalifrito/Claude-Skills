# One copy of every skill, for every LLM

Every skill lives once on the computer. Each LLM tool sees it through a symlink, so there are no duplicate skill files to keep in step.

```
~/Projects/javali-skills/skills/<name>/      our own skills (this repo)
~/.agents/vendor/<owner>__<repo>/            third-party repos, pinned to the audited commit
        │
        ▼
~/.agents/skills/<name>   → the real folder     the hub (Codex reads it directly)
        │
        ├── ~/.claude/skills/<name>          → hub   Claude Code
        ├── ~/.gemini/config/skills/<name>   → hub   Antigravity
        └── ~/.gemini/skills/<name>          → hub   Gemini CLI (only if installed)
```

All of it is driven by [`shared-skills.json`](shared-skills.json) and [`tools/sync_skills.py`](tools/sync_skills.py) (Python 3.9+, standard library only).

## Use

```bash
cd ~/Projects/javali-skills && git pull
python3 tools/sync_skills.py --dry-run   # shows every link it would make
python3 tools/sync_skills.py             # applies; safe to run again any time
python3 tools/sync_skills.py --adopt     # also replaces old duplicate copies (moved to ~/.agents/trash/<date>/)
```

Restart the LLM tool afterwards so it rescans its skills.

- **Add a third-party skill:** audit it with `skill-security-audit`, add a `sources` entry (repo, full commit SHA as `ref`, `path` to the skill or to a folder of skills), add a CATALOG row, run the script.
- **Update one:** audit the new commit, change its `ref`, run the script.
- **Add our own skill:** put it in `skills/<name>/`, run the script.
- **Remove one:** delete its entry or folder, run the script; it removes only the links it made.

Rules the script keeps: it never deletes a real folder (only `--adopt` moves one to the dated trash, with a README naming the purge date); it fails if two sources ship a skill with the same name; it only creates links for tools that are installed.

## What stays tool-specific

- **claude.ai and Claude cloud sessions** cannot read the Mac. They use the skills synced to the Claude account (uploaded zips and plugins such as `zizi-skills`, `design-superpowers`). Those are managed in claude.ai and cannot be symlinked; to have a shared skill there too, upload its zip (Settings, Capabilities, Skills) or install its official plugin.
- **Plugin extras** (hooks, slash commands, agents) only exist when a tool installs the plugin. A shared skill folder gives every tool the skill itself, not the plugin's hooks. Superpowers and Impeccable both work as plain skills.
- **Explicit-only skills** need a per-tool switch (Claude front matter, Codex `agents/openai.yaml`). We do not edit third-party files, so shared third-party skills are auto-invoked everywhere.
- **Gemini app, ChatGPT app, Grok:** no skills; use the vault adapter paste line.
