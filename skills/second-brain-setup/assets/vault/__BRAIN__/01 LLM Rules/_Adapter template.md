# Adapter template (one per tool)

Copy into `01 LLM Rules/<TOOL>/<Tool> rules.md` under a heading `## Adapter` and answer each question in one or two lines from the tool's own docs.

1. **Always-on rules:** which file or setting does the tool load every session (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, a settings box)? It holds only a pointer to the vault.
2. **Vault reach:** local folder, the vault's GitHub repo, upload, or none (paste line only)?
3. **Skills:** does it support Agent Skills (`SKILL.md`)? User and project paths?
4. **Sub-agents and parallel work:** what does it offer, and how is cost seen?
5. **Models:** its T1, T2 and T3 models (row in Model map).
6. **Reviewer:** a built-in review command, or a separate session?
