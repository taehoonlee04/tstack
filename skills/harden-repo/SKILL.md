---
name: harden-repo
description: "Audit a repo against the Claude Code best-practices checklist (deny rules, protected checks, check script, Stop hook, CI on PRs, CODEOWNERS, REVIEW.md, branch protection), then propose fixes one at a time. Read-only until you approve each change. Use for /harden-repo."
disable-model-invocation: true
---

# Harden repo

Make a repo safe to hand a long unattended task. Audit first, change nothing until the operator approves each change.

`<tstack>` is the folder that holds `skills/` and `scripts/` (see the Claude Code adapter).

## 1. Audit (read-only)

Run `python3 <tstack>/scripts/audit_repo.py <repo> --user` and read its table. It reads from a git ref (the remote default branch), so uncommitted edits do not count and a stale checkout is flagged.

- **UNKNOWN is not "fine" and not "missing".** If GitHub items are UNKNOWN, `gh` cannot see the repo. Say which account it used and which account the operator's SSH key reaches (`ssh -T git@github.com`), and ask the operator to authenticate `gh` as that account. Do not guess.
- Report the three riskiest gaps and why, then the full table. Name what you could not check.

## 2. Propose, riskiest first

For each gap, say in two sentences what it protects against, show the diff against the matching file in `<tstack>/templates/`, and wait for a yes. Fill the placeholders from the repo (test commands from CI and README, owners from the operator). A small setup the operator understands beats a complete one.

- Add the deny rules last, in one edit: they apply immediately and block your own edits to those paths.
- Copy `<tstack>/hooks/stop-check.sh` to `.claude/hooks/on-stop.sh` when adding the repo-level Stop hook.
- Never push, change GitHub settings, or edit the operator's user-level settings. Give the exact snippet or steps instead.
- Add CI with a `pull_request` trigger and no `if` on the required job. Tell the operator the job name to require.

## 3. Prove it

In a fresh clone in a temp folder: run `scripts/check.sh` as is, then with one test broken on purpose, and show the exit codes (0 then 2 through the hook). Check the deny rules appear under `/permissions` in a new session. Use fake secrets, and nothing that publishes, pushes or deploys.

## 4. Report

What changed, what the operator must do (GitHub branch rules, required check name, `claude.ai` environment), and what remains UNKNOWN. Re-run the audit and show the table again.
