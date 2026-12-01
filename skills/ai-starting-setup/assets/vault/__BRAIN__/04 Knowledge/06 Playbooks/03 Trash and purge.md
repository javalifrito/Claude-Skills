# Trash and purge

Nothing in the vault is deleted by hand.

## Move to trash
1. Make a folder `{{trash}}/<YYYY-MM-DD>/` (today's date) at the vault root.
2. Move the file there. Add or update `README.txt` in that folder: what was moved, why, and the purge date (2-4 weeks later).
3. Log it in `{{bridge}}/03 Change log.md`.

## Purge (only with the owner's OK)
1. List what is due:
```
python3 "<skill folder>/scripts/brain_setup.py" trash
```
2. Show the list to the owner and ask yes/no.
3. On yes, the owner (or the LLM, with that yes) deletes those dated folders. Log it.
