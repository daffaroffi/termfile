#!/usr/bin/env bash
# Example: pre-deploy safety checklist with termfile.
# Run from the release directory before shipping.
set -uo pipefail

TARGET="${1:-.}"
FAILED=0

echo "== 1. Integrity: checksum manifest =="
if [ -f "${TARGET}/MANIFEST.sha256" ]; then
  termfile --exec ":verify ${TARGET}" | tail -1
else
  echo "no manifest yet, creating one..."
  termfile --exec ":manifest ${TARGET}"
fi

echo "== 2. Security audit =="
termfile --exec ":audit ${TARGET}" | tail -1

echo "== 3. Empty directories =="
termfile --exec ":emptydirs ${TARGET}" | tail -1

echo "== 4. Duplicate files =="
termfile --exec ":dupes ${TARGET}" | tail -1

echo "== 5. Top-level size report =="
termfile --du "${TARGET}"

echo "== 6. World-writable check =="
WW=$(termfile --exec ":audit ${TARGET}" | grep -c world-writable || true)
if [ "${WW}" -gt 0 ]; then
  echo "WARNING: ${WW} world-writable entr(y/ies) found" >&2
  FAILED=1
fi

if [ "${FAILED}" -eq 1 ]; then
  echo "checklist finished with warnings" >&2
  exit 1
fi
echo "checklist passed"
