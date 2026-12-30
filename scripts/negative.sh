#!/usr/bin/env bash
# Deliberately corrupt one branch in a temporary copy. A syntax error is not a pass.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp -R engine "$tmp/engine"
sed -i 's/if current == up { 0 }/if current == up { 1 }/' "$tmp/engine/src/cell.rt"
if rattle-run --name wrong_tie --proved --threads "${THREADS:-4}" --build-only "$tmp/engine" > "$tmp/log" 2>&1; then
    echo "Incorrect tie rule was accepted" >&2
    exit 1
fi
grep -F 'cell-direction' "$tmp/log" | grep -F 'has goals that' || { head -n 25 "$tmp/log" >&2; exit 1; }
echo "Control passed: the proof rejected the incorrect direction."
