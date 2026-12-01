# javali-skills

Skills by [@javalifrito](https://github.com/javalifrito) for every LLM (Claude, Codex, Antigravity/Gemini, Hermes). Agent Skills format, one folder per skill in `skills/`, single-subject packs in `packs/`. **Start with [CATALOG.md](CATALOG.md).**

| Skill | What it does |
|---|---|
| [second-brain-setup](skills/second-brain-setup/) | Sets up, checks or repairs a second brain every LLM shares: Obsidian vault, shared rules, private GitHub copy, Google Drive backup, health alerts, shared skills. Newbie-friendly, step by step, never overwrites. |
| [skill-security-audit](skills/skill-security-audit/) | Audits any shared skill, plugin, MCP server or hook before you install it. Returns APPROVE / APPROVE WITH CONDITIONS / REJECT. |

## Install a skill

**All tools, one copy (Mac):** `python3 tools/sync_skills.py`. See [SHARING.md](SHARING.md).


Each skill works on both the Mac and the phone from the same files.

- **Claude Code (Mac/PC):** copy the skill's folder into `~/.claude/skills/`, so you have `~/.claude/skills/<skill-name>/SKILL.md`. Start it with `/<skill-name>` or just ask.
- **Phone / claude.ai:** download `<skill-name>.zip` from the [latest release](../../releases/latest) and upload it at claude.ai → Settings → Capabilities → Skills. It then works on web, desktop and mobile. Start it by asking (e.g. "audit this skill").
