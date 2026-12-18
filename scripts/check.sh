#!/bin/bash
# The one command that decides "done" for tstack itself. Used by CI and by the Stop hook.
set -u
cd "$(dirname "$0")/.." || exit 2
failed=()
run() { echo "== $*"; "$@" || failed+=("$*"); }

run python3 -I scripts/lint_plugin.py
run python3 -I -m unittest discover -s tests
if command -v bun >/dev/null 2>&1; then
  d=$(mktemp -d); cp -R skills/tstack-mode/scripts "$d/scripts"
  run bash -c "cd '$d/scripts' && bun install --frozen-lockfile >/dev/null 2>&1 && bun test watch-pr"
else
  echo "== skipped: watch-pr tests (bun not installed)"
fi
if command -v claude >/dev/null 2>&1; then run claude plugin validate .; fi

if [ "${#failed[@]}" -gt 0 ]; then echo; echo "FAILED:"; printf ' - %s\n' "${failed[@]}"; exit 1; fi
echo "all checks passed"
