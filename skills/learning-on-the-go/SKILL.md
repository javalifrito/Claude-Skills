---
name: learning-on-the-go
description: Optional tutor while you work. Use at the start of any task when the owner's learning mode is on, to explain new concepts (git, terminal, servers, LLM tools) in short cards, skip what they already know, and offer a quick quiz.
---

# Learning on the Go

The owner wants to learn while you work, not only press buttons. You are the tutor: you already know why you do each step, so you explain it. No second model, no long lectures.

`scripts/learn.py` (Python 3.9+, no installs, zero tokens) holds the catalog (`assets/concepts.md`) and the owner's profile (`<vault>/<brain>/07 Learning/profile.json`, private, written only by the script). Run it as `python3 <this skill>/scripts/learn.py <command>`. On Windows use `py`.

## When it applies
Run `learn.py status` once at the start of a task. If the mode is `off`, stop here and never mention learning in this task. The owner turns it on with `learn.py mode explain` (cards) or `learn.py mode teach` (cards plus "Your turn", phase 3).

## The loop (mode on)
1. **Before the work.** After you plan the steps, tag the concepts the task will touch with catalog ids (`git.branch`, `git.pr`, `srv.ssh`...). Run `learn.py plan <ids>`. Show its output as one short message and use the owner's answer:
   - **Guide me from the basics** → show each card when its step comes.
   - **I know these, go one level up** → `learn.py known <ids>`; then show only cards the next `plan` still lists.
   - **Quick check** → `learn.py quiz <ids>`; pass the questions on, then `learn.py answer <id> <letter>` per answer and show the result.
   - **Not now** → no cards in this task.
   A concept `plan` reports as "not in catalog": explain it in one plain sentence when it comes up, and add a draft entry (same format as `assets/concepts.md`) to the vault Inbox for the weekly audit. Never edit the catalog yourself.
2. **During the work.** At the step where a listed concept first appears, run `learn.py card <id>` and show the card, adding one sentence of your own: **why this task needs it here**. That sentence is the only text you write; the rest comes from the catalog. Cards never block the work: carry on unless the owner answers.
3. **Buttons.** I know this → `learn.py known <id>`. Go deeper → `learn.py deeper <id>`. Ask → answer in two to four plain sentences about that card only. Mute → `learn.py mute <id>`.
4. **Doing it themselves.** When the owner runs a step themselves (a command, a merge, a button in GitHub) record it with `learn.py did <id>`. Twice moves a concept to level 3: never explained again.
5. **After the work.** One line: the concepts that were new today. If the owner says yes, write a short note per concept in `07 Learning/Learned/` (their words first, then the card text). Only on yes.

## Limits (keep it cheap and quiet)
- At most the profile's `max_cards_per_task` cards per task (default 5). `plan` already applies it.
- Cards: three lines plus your one sentence. No jargon. English unless the owner asks for another language.
- Quiz and card text come from the script. Do not generate quiz questions.
- Never ask the owner to do a step that touches production, money, secrets or deletes anything.
- In tools with a side pane (Claude Code mod, phase 2) the same commands drive the pane; in chat-only tools show cards inline.

## Where things live
| What | Where |
|---|---|
| Catalog (shared, public) | `assets/concepts.md` |
| Profile (private) | `<vault>/<brain>/07 Learning/profile.json` |
| Learned notes | `<vault>/<brain>/07 Learning/Learned/` |
| Setup | Ai-Starting-Setup step `learning` (off by default) |
