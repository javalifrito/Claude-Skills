# Script register

Every script and zero-token job, and every routine task an LLM still does that a script could do. One list for all projects and all LLMs. Rule: Shared rules, Script first.

- **Status:** `candidate` (not built) · `building` · `live` · `retired` (keep the row).
- **Trigger:** `by hand`, `schedule` (launchd, cron, Task Scheduler, GitHub Actions), `on event` (commit, file drop).
- **Tokens:** `0` = pure script; `LLM` = an LLM run does it today (the cost to remove).
- **Dry-run:** ✓ when the script has `--dry-run`. Never put secrets or client data here.

## Live and building
| ID | Script | What it does | Project | Trigger | Where | Tokens | Dry-run | Status |
|---|---|---|---|---|---|---|---|---|
| S01 | vault-sync | Vault ↔ GitHub, every 5 min | Brain | schedule | this computer | 0 | ✗ | live |
| S02 | vault-backup | Vault → Google Drive, 30-day versions | Brain | schedule (hourly) | this computer | 0 | ✓ | live |
| S03 | health-check | Checks S01/S02, writes an alert note in `05 Inbox` | Brain | schedule (hourly) | this computer | 0 | ✗ | live |
| S04 | secret scan | Blocks commits that contain secrets | Brain | on event (commit) | vault `.githooks/` | 0 | n/a | live |

## Candidates
| ID | Task | Who does it today | Why a script | Next step | Status |
|---|---|---|---|---|---|
