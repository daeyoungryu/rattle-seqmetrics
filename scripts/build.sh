#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
runner="$(readlink -f "$(command -v rattle-run)")"
home="${RATTLE_HOME:-$(dirname "$(dirname "$runner")")}"
commit=3237c1496bb7566637d2bacf51c67d8c984d4e56
[[ "$(uname -sm)" == "Linux x86_64" ]] || { echo "Expected x86-64 Linux" >&2; exit 1; }
[[ "$(cat "$home/UPSTREAM_COMMIT")" == "$commit" ]] || { echo "Unexpected toolchain revision" >&2; exit 1; }
test -s "$home/notices/rattle/LICENSE"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$runner" --name metrics --proved --release --threads "${THREADS:-4}" --build-only -o "$tmp/worker" engine
pkg=rattle_seqmetrics
mkdir -p "$pkg/notices/rattle"
cp -R "$home"/notices/rattle/{LICENSE,NOTICE,library} "$pkg/notices/rattle/"
printf '%s\n' 'Rattle' 'Copyright 2026 Anthropic PBC' 'This product includes software developed at Anthropic PBC.' > "$pkg/notices/NOTICE"
install -m 755 "$tmp/worker" "$pkg/_seqmetrics"
sha256sum "$pkg/_seqmetrics"
