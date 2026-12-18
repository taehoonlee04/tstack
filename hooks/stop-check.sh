#!/bin/bash
# tstack Stop hook: run the repo's own scripts/check.sh before Claude is allowed to stop.
#   exit 0  checks passed (or not applicable)   -> Claude stops
#   exit 2  checks failed                        -> stderr goes back to Claude, which keeps working
# Runs only when scripts/check.sh exists AND (this is a cloud session OR TSTACK_STOP_CHECK=1),
# because hooks run outside the sandbox and on a laptop the checks could reach everything.
# After three failed tries it lets Claude stop and says so (a check that cannot pass must not
# hold a session forever). That means failing code can still get past this hook: rerun the checks
# before merging, and keep CI as the gate that does not depend on the agent.
[ -n "$TSTACK_STOP_DISABLE" ] && exit 0
root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || echo "$PWD")}"
[ -f "$root/scripts/check.sh" ] || exit 0
[ "$CLAUDE_CODE_REMOTE" = "true" ] || [ "$TSTACK_STOP_CHECK" = "1" ] || exit 0
cd "$root" || exit 2

key=$(printf '%s' "$root" | shasum | cut -c1-12)
tries="/tmp/tstack-stop-$key.tries"
log="/tmp/tstack-stop-$key.log"

if bash scripts/check.sh > "$log" 2>&1 < /dev/null; then
  rm -f "$tries"; exit 0
fi

echo try >> "$tries"
if [ "$(wc -l < "$tries")" -gt 3 ]; then
  rm -f "$tries"
  echo '{"systemMessage": "tstack: scripts/check.sh is still failing after three tries; letting Claude stop. Rerun it before merging."}'
  exit 0
fi

{
  echo "scripts/check.sh failed (try $(wc -l < "$tries") of 3):"
  tail -n 80 "$log" | tail -c 8000
  echo "If a check is wrong or you cannot reach something, do not work around it. Say what is blocking you."
} >&2
echo "Checks failed"
exit 2
