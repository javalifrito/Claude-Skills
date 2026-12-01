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
Asked: <YYYY-MM-DD> by <LLM>. Unticked items stay "ask first"; rule: 02 Autonomy and consent, section 1b.
- [x] Merge my own PRs when checks pass
- [ ] Create repositories (private)
- [ ] Rename repositories
- [ ] Rename or move files and folders
- [ ] Issues, labels, milestones, release tags
- [ ] Publish releases or zips
- [ ] Install/update skills after skill-reviewer audit
- [ ] Schedule jobs
- [ ] Spend up to a stated cap
- [ ] Send outside the project
- Other: <the owner's words>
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
