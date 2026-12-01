#!/bin/bash
# Hourly launcher (installed by second-brain-setup): Drive backup, then the health check.
# Zero tokens. Logs: {{log_dir}}/vault-backup.log and vault-health.log
BIN="{{bin_dir}}"
PY="{{python}}"
LOG="{{log_dir}}/vault-backup.log"
mkdir -p "{{log_dir}}"
pgrep -f "vault_backup.py" >/dev/null 2>&1 && { echo "$(date -u +%FT%TZ) previous run still active, skipping" >> "$LOG"; exit 0; }
"$PY" "$BIN/vault_backup.py" >> "$LOG" 2>&1; rc=$?
[ $rc -ne 0 ] && echo "$(date -u +%FT%TZ) backup exited with code $rc" >> "$LOG"
"$PY" "$BIN/health_check.py" --backup-rc $rc >/dev/null 2>>"$LOG"
exit 0
