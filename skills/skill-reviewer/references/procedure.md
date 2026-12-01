# Procedure details

## Verdict table (inventory)

| Skill | Path | Source | Last useful | Verdict | Overlap or disposition |
|---|---|---|---|---|---|

- Source: upstream repo, or `ours`, or `unknown`.
- Last useful: a date with task evidence, else `Unknown`.
- Verdict: KEEP+SHARE, DUPLICATE (already shared, or identical hash to another folder), USELESS (never used, outdated, overlaps a better shared skill, or fetches mutable remote rules).
- Never trash `HUB` rows (anything directly inside `~/.agents/skills`: the canonical copy) or `SYSTEM` rows (under a `.system` folder: tool built-ins). A `REAL` folder with the same hash as a `HUB` row is the duplicate; the HUB copy is canonical.
- Disposition: what happened (`Canonical shared link`, `Moved to trash 2026-01-01`, `Overlaps <skill>`).

## Trash README

`~/.agents/trash/<YYYY-MM-DD>/README.txt`: what was moved, why, and `Purge after: <date + 21 days>`. Purge only with the owner's OK.

## Audit column wording

`APPROVE <date>: <license>, <reason>` or `APPROVE WITH CONDITIONS <date>: <conditions>` or `REJECT <date>: <reason>`. Pin: full commit SHA in `shared-skills.json` `ref`.

## Private patterns

`public_check.py` hard-codes no personal words. Put one regex per line (comments with `#`) in `~/.second-brain/private-patterns.txt`; it is read by default when present. Use `--no-default-patterns` to skip it.

## Review output

```
Skill: <name>   Verdict: PASS | FIX
Fixes: <numbered list, or none>
Done when:
- [x] lint clean: <command, result>
- [x] public check clean: <command, result>
- [x] tests pass: <command, result>
- [x] explicit-only flags as intended: <Claude, Codex>
- [x] CATALOG row present
- [x] token cost acceptable: <n> tokens
Reviewed by: <model>, not the builder
```
