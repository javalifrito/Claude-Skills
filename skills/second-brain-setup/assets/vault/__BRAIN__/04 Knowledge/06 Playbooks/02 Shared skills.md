# Shared skills

One copy of every skill on the computer; every LLM tool sees it through links. Source: your skills repo (`{{skills_repo}}`) at `{{skills_path}}`.

## Start rule (first session of the day, any LLM)
```
git -C {{skills_path}} pull
```
```
python3 {{skills_path}}/tools/sync_skills.py
```
Every `local` line it prints is a skill only one tool has: share it (add it to the repo) or trash it.

## Add a skill
- Third-party: audit it first, then add a pinned entry to `shared-skills.json` and run the sync.
- Your own: copy its folder into `skills/` of the repo, run the sync, open a PR. Keep private skills out of a public repo.
