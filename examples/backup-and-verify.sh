#!/usr/bin/env bash
# Example: nightly backup + integrity verification with termfile.
# Usage: ./backup-and-verify.sh /srv/app /var/backups/app 7
set -euo pipefail

APP_DIR="${1:-/srv/app}"
BACKUP_DIR="${2:-/var/backups/app}"
KEEP="${3:-7}"

# 1. Create a timestamped tar backup via the scripting engine.
termfile --exec ":backup ${APP_DIR} ${BACKUP_DIR}" >/dev/null
echo "backup created in ${BACKUP_DIR}"

# 2. Write a checksum manifest for the app tree.
termfile --exec ":manifest ${APP_DIR}" >/dev/null

# 3. Verify the manifest (exit non-zero on tampering).
if termfile --exec ":verify ${APP_DIR}" | grep -q FAIL; then
  echo "WARNING: integrity check failed for ${APP_DIR}" >&2
  exit 1
fi

# 4. Keep only the newest N backups.
termfile --exec ":prune ${BACKUP_DIR} ${KEEP}" >/dev/null 2>&1 || true
echo "backup rotation kept ${KEEP} archives"

# 5. Quick disk report for the log.
termfile --du "${APP_DIR}"
