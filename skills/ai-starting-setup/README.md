# Ai-Starting-Setup (`ai-starting-setup`)

Builds, checks or repairs a **second brain that every LLM shares**: one Obsidian vault with shared rules, three copies (your computer, a private GitHub repo, Google Drive), zero-token sync and backup jobs with alerts, and one shared copy of every skill. Works with Claude, Codex/ChatGPT, Antigravity/Gemini and any tool that reads `AGENTS.md` or Agent Skills.

It checks every step first and skips what is done. Anything that exists but looks different is shown to you, never changed without your yes. Nothing is ever deleted: replaced files go to a dated trash.

## Start
1. Get this folder (download the repo, or clone it):
```
git clone https://github.com/javalifrito/javali-skills
```
2. Open your LLM tool in that folder and say:
```
Read skills/ai-starting-setup/SKILL.md and set up my second brain step by step.
```
3. Prefer no explanations? Say "explanations off" at any point.

Chat apps without a terminal (claude.ai, ChatGPT, Gemini app): upload `SKILL.md` and `references/steps.md` and follow the steps by hand.

## What you get
| Part | What |
|---|---|
| Vault | `<Name>'s Brain/` (rules, resources, profile, knowledge, inbox, bridge, owner-only), `Projects/`, `98 Trash/` |
| Rules for every LLM | Shared rules (answer style, advisor principles, token cost, model check, sync, findings, skills, safety), Autonomy and consent, Operating model (orchestrator, developer, reviewer), Model map, one rules file per tool |
| Three copies | Computer (master), private GitHub repo (sync every 5 min with a secret scan), Google Drive (hourly, 30 days of versions, 3 daily zips) |
| Alerts | Health check writes `05 Inbox/HEALTH ALERT.md` when a job has a problem |
| Skills | One copy in `~/.agents/skills`, linked into every tool |

Systems: macOS (full), Linux (cron), Windows (Task Scheduler command printed for you). Needs Python 3.9+ and git; nothing else to install for the script.
