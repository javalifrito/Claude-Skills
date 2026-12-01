# Tracker checklist format

Keep one `Tracker checklist.json` in the project folder. Any LLM can update it. The tracker displays the file. The header records the project name, links, LLM names, servers, repos and dates. Use `phase: active` with `finished: null` for current projects. For archived projects, use `phase: finished` and the finish date. Dates use `YYYY-MM-DD`. Use `started: null` when the start date is unknown and empty lists or link objects when details are unavailable. Learnings are the open `- [ ]` lines under `## Open` in the adjacent `91 Findings.md`.

Keep milestones in `groups` and tasks in each group's `steps`. Array order sets priority. Each group has a unique non-negative integer `id`. Each step has a positive integer `id` unique across the file. Keep IDs through moves and renames and retire them when removed. The tracker checks ID uniqueness separately from JSON Schema, which validates the type and range.

## Update a step

- **Start.** Find the step by ID. Set `state` to `Working` and usually set the Kanban `status` to `dev`. Add your `agents` entry with your LLM name and the start time in `since`. Set the step's `updated` to the current time. Use RFC 3339 timestamps with a timezone for new updates.
- **Pause or block.** Use `On Hold` for deferred work or `Blocked` for a blocker. Write what is needed to resume in `note`. Use `Needs you` only for an owner action and say exactly what the owner must do in `need` or `note`. Remove your agent entry when you stop and refresh the step timestamp.
- **Finish.** Set `Validating` while checks run. After evidence confirms the step, set `Done` and `status` to `done`, record the evidence and remove your agent entry. Use `Open` for queued work. The workflow state and the Kanban column (`idea`, `planned`, `dev`, `done`) can change independently.
- **Refresh active work.** Refresh the step's `updated` when you report progress. For multiple agents on one step, each also refreshes its own agent `updated`. An agent is stale at four hours since its last update and is shown greyed out and excluded from the working count. Use the agent's `updated` first, the step timestamp for a single agent if available, then `since`. A legacy date-only value has no heartbeat time. Re-read before saving and preserve other agents' changes.
