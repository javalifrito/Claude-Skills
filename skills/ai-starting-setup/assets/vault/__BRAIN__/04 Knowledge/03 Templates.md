# Templates

## State block
Top of every project's `00 Start here.md`:
```
## State
- Status: <one line: live / building step 3 of 5 / paused, why>
- Next step: <the single next action, and who does it>
- Open questions: <for the owner, or "none">
- Updated: <YYYY-MM-DD> by <LLM or owner>
```

## Delegations block
In each project's `00 Start here.md`:
```
## Delegations (what agents may do on my behalf)
Asked: <YYYY-MM-DD> by <LLM>. Rule: 02 Autonomy and consent, section 1b.
- [x] Merge my own PRs when checks pass (always on, section 1)
- [x] Create, rename and move files inside the project (always on, section 1)
- [ ] Create repositories (create-repos)
- [ ] Rename repositories (rename-repos)
- [ ] Rename or move files and folders vault-wide or across projects (rename-files)
- [ ] Issues, labels, milestones, release tags (issues-releases)
- [ ] Publish releases or zips (publish-releases)
- [ ] Install/update skills after skill-reviewer audit (install-skills)
- [ ] Schedule jobs (schedule-jobs)
- [ ] Spend up to a stated cap (spend-cap)
- [ ] Send outside the project (send-outside)
- Other: <the owner's words>
Unticked items stay ask-first. Always-on items come from section 1.
```

## Brief
```
Goal: <one line>
Context: <links, not copies>
Constraints: <what not to touch>
Done when: <checklist>
Chunks: <objective · output · tier · role · skill>, one line each
```

## Findings line
```
- [ ] YYYY-MM-DD · <LLM> · repeat | rule-gap | mistake | cost | idea · <what you saw> · → <suggested home>
```

## Capture block
From an LLM that cannot write to the vault; the owner pastes it into `05 Inbox/`:
```
CAPTURE · <YYYY-MM-DD> · <LLM> · <project or general>
Type: decision | lesson | playbook | idea | task
What: <2-5 lines>
Why it matters: <1 line>
```
