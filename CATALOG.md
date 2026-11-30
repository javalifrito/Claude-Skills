# Skills catalog

The one list of skills for every LLM (Claude, Codex, Antigravity/Gemini, Hermes, others). **Check it before any task. Install only what the task needs, at the narrowest scope.** Procedure: vault `Javali's Brain/01 LLM Rules/Operating model.md`.

- Format: every skill is an [Agent Skills](https://agentskills.io) folder (`SKILL.md` + optional `scripts/`, `references/`, `assets/`), so the same folder works in every tool that supports the standard.
- Layout: `skills/<name>/` for single skills, `packs/<subject>/` for single-subject packs.
- Third-party skills: pass `skill-guard` (today: `skill-security-audit`) before install. Record the verdict here.
- This repo is **public**: no personal data, project details or secrets in any row.

Tools: CL = Claude (Code + claude.ai), CX = Codex/ChatGPT, AG = Antigravity / Gemini CLI, HM = Hermes. Scope: `global`, `explicit` (invoke by name only), `project`.

| Skill | Use when (one line) | Tools | Scope | Source + pin | Audit | Status |
|---|---|---|---|---|---|---|
| skill-security-audit (becoming `skill-guard`) | Before installing or enabling any skill, plugin, MCP server or hook | CL CX AG | global | this repo `skills/skill-security-audit/` | own | v1.1 |
| obsidian-markdown, obsidian-bases, json-canvas | Writing or editing Obsidian vault notes, bases or canvases | CL CX AG | global | [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) v1.2.1 | TO CHECK | installed on CL |
| obsidian-cli | Search, move, rename, backlinks in the vault (Mac, Obsidian open) | CL CX AG | explicit | same repo v1.2.1 | TO CHECK | installed on CL |
| task-router | Split work into pieces and route model + effort per piece | CL (CX variant paused) | explicit | private; not in this repo yet (factory roadmap S4) | own | frozen until roadmap S8 |
| design-craft | UI design craft for Codex projects | CX | explicit | private factory copy | own | v1.0.0 on CX |

## Install

| Tool | User / global | Project |
|---|---|---|
| Claude Code | copy `skills/<name>/` to `~/.claude/skills/<name>/` (plugin shop install once ready) | `<repo>/.claude/skills/<name>/` |
| claude.ai | upload `<name>.zip` from the latest release: Settings, Capabilities, Skills | n/a |
| Codex | `~/.agents/skills/<name>/` | `<repo>/.agents/skills/<name>/` |
| Antigravity | `~/.gemini/config/skills/<name>/` | `<repo>/.agents/skills/<name>/` (shared with Codex) |
| Gemini app, Grok | no skills: use the paste line in the vault adapter | n/a |

Explicit-only: Claude `disable-model-invocation: true` in the front matter; Codex `policy.allow_implicit_invocation: false` in `agents/openai.yaml`.

## Close-out outcomes
At the end of a project each skill it made or installed gets one outcome, recorded in its row: **Drop**, **Memory** (lesson kept in the vault, skill dropped), **Pack** (moved to `packs/<subject>/`), or **Tweak** (folded into an installed skill).
