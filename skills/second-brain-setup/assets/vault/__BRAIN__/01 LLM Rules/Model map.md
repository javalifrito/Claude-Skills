# Model map

Rules refer to tiers, never to model names, so a new model changes one row here. Fill each cell from the vendor's own page.

| Tier | Use for | Claude | ChatGPT / Codex | Gemini / Antigravity | Others |
|---|---|---|---|---|---|
| T1 lookup | Lookups, status, logs, moves, config edits, running tests | smallest (Haiku) | TO FILL | Flash | TO FILL |
| T2 build | Coding to a clear plan, known-cause fixes, refactors, tests | Sonnet | TO FILL | Pro | TO FILL |
| T3 design | Architecture, unknown-cause bugs, security, big plans | Opus | TO FILL | Pro, high thinking | TO FILL |
| T4 last resort | T3 failed twice; owner's OK every time | another vendor's T3 | same | same | same |

## Rules
- Never a bigger tier than the part needs. On failure: retry once, then one tier up, then ask the owner.
- Reviewers never run below T2.
