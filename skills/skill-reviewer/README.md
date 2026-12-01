# skill-reviewer

One reviewer for every LLM (Claude Code, Codex, Antigravity, Gemini CLI): audit third-party skills (via `skill-security-audit`), inventory and trash duplicates, share to this repo, review our own skills before merging.

- Modes and rules: `SKILL.md`. Table and wording: `references/procedure.md`.
- Scripts (Python 3.9+, stdlib, offline, read-only): `lint_skill.py`, `public_check.py`, `inventory.py`. Run with `python3 -I`.
- Tests: `python3 -I -m unittest discover -s skills/skill-reviewer/scripts/tests`.
- Codex: explicit-only (`agents/openai.yaml`). Claude: implicit, so it triggers before installs.
- Personal words never go in this repo. Optional: to have `public_check.py` also catch your own names, project names or private repo names, create `~/.second-brain/private-patterns.txt` yourself, one regex per line (`#` for comments). It is read by default when present; skip it with `--no-default-patterns`. Nothing breaks without it.
