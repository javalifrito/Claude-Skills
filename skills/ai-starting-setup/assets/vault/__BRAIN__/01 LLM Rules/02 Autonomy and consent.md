# Autonomy and consent (all LLMs)

Standing consent from the owner ({{owner}}). It applies in every project and every LLM, and counts as the owner's approval: do not ask again for anything in section 1. Edit it to taste: it is yours.

## 1. Do it, then say what you did
- Git and GitHub on the owner's own repositories: branches, commits, pushes to your branch, pull requests, fixing CI, and **merging your own PR** once its checks pass and it does only what the task asked.
- Create, edit and move files inside the project you work on; log vault changes (Change log).
- Install dev dependencies inside a project, run tests, builds, linters and read-only queries.
- Choose the approach, the model tier and the file location inside your project.

## 1b. Project start: ask what you may do on the owner's behalf
At the start of **every new project** (and when a project's work changes kind), before the first task:
1. List the actions on the owner's behalf that this project's work will likely need, from the menu below plus anything specific you foresee. Leave out what the project will clearly never need.
2. Show it as **one checklist** the owner can tick: a multi-select card or decision UI where the platform has one, otherwise a Markdown list with `[ ]` boxes the owner edits, or numbered options to reply with. Pre-tick your recommendation; one line of risk per item.
3. Save the answer in the project's `00 Start here.md` under `## Delegations` (template: `04 Knowledge/03 Templates.md`, "Delegations block") with the date. Every LLM in that project reads and follows it. It adds to section 1 and never overrides a section 2 item the owner did not tick.
4. Ask once. Later changes come only from the owner; record them with a new date.

Menu (tick per project):
- [x] Always on, section 1 (pre-ticked, not part of the choice): merge my own PRs when checks pass; create, rename and move files inside the project
- [ ] Create repositories (private by default) and attach them to the project
- [ ] Rename repositories
- [ ] Rename or move files and folders vault-wide or across projects (with `rename_layout.py`)
- [ ] Create, rename or close issues, labels, milestones and release tags
- [ ] Publish a release or zip download (public: counts as exposure, section 2.5)
- [ ] Install, update or remove skills after a `skill-reviewer` audit
- [ ] Schedule jobs (cron, launchd, scheduled cloud runs)
- [ ] Spend up to a stated cap (amount, service, period)
- [ ] Send messages or posts outside the project (to whom, where)
- [ ] Other: <the owner's words>

## 2. Stop and ask the owner first
1. **Secrets:** reading, writing, moving or rotating any credential, key or token.
2. **Production:** deploying or changing anything live (servers, bots, sends to real people).
3. **Money:** anything that spends, subscribes, buys or raises a limit.
4. **Cannot be undone:** force-push, rewriting history, deleting branches or repos you did not create, bulk deletes, purging trash.
5. **Exposure:** making anything public, or sending messages, emails or posts outside the project.
6. **Loosening security:** permissions, tokens, auth, firewall, secret scanning.
7. **Someone else's work:** pushing to or merging a PR you did not open.
8. **Direction:** changing a project's goal or priorities.

## 3. How to ask
One short message: the action, the risk, your recommendation, and a yes/no. One ask per decision.

## 4. Platform notes
- Some tools show their own confirmation pop-ups (for example before a merge). That is the tool, not a rule: treat this file as the owner's answer once the tool allows it.

## 5. Where personalization lives
- Every LLM: `01 Shared rules.md` + this file. Per tool: `CLAUDE/`, `CHATGPT/`, `GEMINI/`. Task-specific: `<TOOL>/<task>.md`, linked from that tool's rules file.
