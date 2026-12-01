# LLM handoff: start here (any LLM)

For every LLM that works in this vault. Short on purpose: it points to the master files. If this page and a master file disagree, the master file wins; tell the owner.

**Owner prompt to use:** "Read `{{bridge}}/01 LLM handoff.md` and work by it."

## 1. Read first (in this order)
1. `{{brain}}/01 LLM Rules/01 Shared rules.md`, then your tool family's rules file in `01 LLM Rules/`.
2. Starting, splitting or closing a project? `{{brain}}/01 LLM Rules/04 Operating model.md`.
3. `{{brain}}/00 Start here.md`, then `{{projects}}/00 Start here.md`, then your project's own `00 Start here.md` (its State block first).
4. Your project's open entries in `02 Requests.md` and the open lines of its `91 Findings.md`.

## 2. Handing work to another LLM
- **Leaving work for someone else:** add an entry to `02 Requests.md`: date, from, to (a project, an LLM, or "next LLM"), what, files, done-when. Keep it open until the receiver closes it.
- **Picking work up:** read the entry and the files, check the previous work against its done-when list, write one line saying what you checked, then continue. Builder and reviewer are never the same LLM.
- **Running out of tokens:** stop at a safe point, push, update the project's State block (done, half-done, next step, files touched) and leave a Requests entry "To: next LLM".
- **Every vault change:** one line in `03 Change log.md`, newest first.
- **An idea to improve things:** one line in your project's `91 Findings.md` (cross-project: `91 Findings.md` here).

## 3. Three copies
The computer's vault is the master; the private GitHub repo is the work copy for cloud LLMs; Google Drive is the backup. Sync first, push when done. Conflicts: keep both versions, merge by hand, trash the copy.

## 4. This module can change
How LLMs talk to each other is still evolving. Everything about it lives in this folder (`{{bridge}}/`) and the Shared rules section "Bridge". A better method replaces these files; nothing else in the vault depends on their wording.
