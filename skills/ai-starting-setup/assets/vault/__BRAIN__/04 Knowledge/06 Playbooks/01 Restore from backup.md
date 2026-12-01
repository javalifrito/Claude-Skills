# Restore from backup

When a vault file is lost, broken or wrongly edited. Check the backup log first: `{{bridge}}/05 Backup log.md`.

## Where each copy is
| Need | Look in |
|---|---|
| Latest good copy of a file | Drive `{{backup_folder}}/current/<same path>` |
| An earlier version (up to 30 days) | `versions/<stamp>/<same path>` |
| A whole earlier state of the vault | `full/<stamp>.zip` (3 newest kept, one per day) |
| A file edited in Drive and in the vault at once | `versions/<stamp>-drive/<same path>`: merge by hand |
| Any older state | the vault's GitHub history |

## Steps
1. Find the file in the backup log. Pick the newest copy from before the problem.
2. Never overwrite blind: move the vault's current file to `{{trash}}/<YYYY-MM-DD>/` first.
3. Copy the backup copy into its place.
4. Log the restore in `{{bridge}}/03 Change log.md`: file, which backup, why.

## If the backup itself fails
- A `FAILED` entry in the log means that run changed nothing. Usual causes: Google Drive for desktop not running, or (Mac) the job lacks Full Disk Access.
- Never delete anything in the backup folder by hand. The script prunes old copies itself.
