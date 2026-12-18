# templates

Files `harden-repo` proposes for a target repo. Copy, edit the placeholders, review the diff, commit.
`settings.json` references `.claude/hooks/on-stop.sh`: copy `hooks/stop-check.sh` there.
`sandbox.json` and `auto-mode.json` belong in `~/.claude/settings.json` (user level), not in the repo, and does not travel to cloud sessions.
Add the deny rules last, in one edit: they apply immediately and will block your own edits to those paths.
