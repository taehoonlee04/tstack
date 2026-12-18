#!/bin/bash
# scripts/check.sh: the one command that decides "done". Runs in cloud sessions, in CI, and from the Stop hook.
# Keep it fast (it runs every time Claude ends a turn). Move slow checks to CI and say so in the list at the end.
# Fill in the commands for this repo. Exit non-zero if anything fails; print a short list of what failed.
set -u
cd "$(dirname "$0")/.." || exit 2
failed=()
run() { echo "== $*"; "$@" || failed+=("$*"); }

# run uv run pytest -q
# run npm test --silent
# run bash tests/acceptance/run.sh

if [ "${#failed[@]}" -gt 0 ]; then
  echo; echo "FAILED:"; printf ' - %s\n' "${failed[@]}"; exit 1
fi
echo "all checks passed"
