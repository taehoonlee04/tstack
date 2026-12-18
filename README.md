# tstack

A Claude Code and Codex plugin for rigorous, parallelizable agent work. It is a fork of **pstack** by Lauren Tan (MIT), with the enforcement layer that Anthropic's [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) says long unattended sessions need.

<!-- count:skills=62 --> <!-- count:playbooks=22 --> <!-- count:principles=26 -->

## Where this comes from

- **pstack** ([cursor/plugins](https://github.com/cursor/plugins), `pstack/`, version 0.15.51, commit `6ddd435`) supplies the skills, playbooks, principles and the `watch-pr` tool. It was written for Cursor; its Claude Code build is a generated copy plus an adapter document. Credit and the MIT license are in [LICENSE](./LICENSE) and [UPSTREAM.md](./UPSTREAM.md). The first commit in this repo is that tree, unmodified, so `git diff 695d087..HEAD` is exactly what tstack changed.
- **The post** (Lydia Hallie, 2026-12-16) argues that best practice moved from the prompt to the setup: wherever you leave the loop, the model, the harness or the environment must take over, and hard rules belong in deny rules, hooks and CI, not prose.

## What I found

I read all 60 pstack skills, the playbooks, the scripts and the docs against the post ([docs/map.md](./docs/map.md)). The result, from the readers' own labels: of 108 mapped items, 5 are enforced by deterministic code, 48 are procedures the agent polices itself, and 48 are advisory prose. pstack's principle *encode lessons in structure* ("the instruction is the symptom") was not applied to pstack. Its autonomy rules also contradicted each other, and several of its guarantees quietly failed under Claude Code. [docs/gaps.md](./docs/gaps.md) lists 30 gaps and the status of each, including what I did not fix.

## What tstack adds

| Addition | What it does | How it was checked |
|---|---|---|
| `hooks/guard.py` (PreToolUse) | Asks before merging to trunk, force-pushing or pushing to trunk, `reset --hard`, publish/deploy, writing to an outside system through an MCP tool, or editing a file that decides what passes. Grants come from the environment that launches Claude Code; a command cannot grant itself. | 41 unit tests (29 Claude Code, 12 Codex); eight deliberate breakages each fail the suite; run live with `claude -p --plugin-dir` and with `codex exec` (blocked, then allowed with the grant). |
| `hooks/stop-check.sh` (Stop) | Runs the repo's `scripts/check.sh` before Claude may stop; exit 2 sends the output back. Gives up after three tries. | Unit tests, and live: Claude was sent back and refused to fabricate a file to pass. |
| `scripts/audit_repo.py` | Read-only audit of a repo: deny rules, protected checks, check script, Stop hook, CI on pull requests, CODEOWNERS, REVIEW.md, branch protection. Reads a git ref, so stale or uncommitted state shows up. Reports UNKNOWN, never "fine", when it cannot see GitHub. | 8 unit tests. On two real repos it matched what I had found by hand. |
| `/tstack:harden-repo` | Runs the audit, then proposes fixes one at a time from `templates/` and waits for approval. | Run live on a scratch repo; it changed nothing. |
| `templates/` | `settings.json` (deny rules and Stop hook), `check.sh`, `CODEOWNERS`, `ci.yml` (pull-request trigger, no `if`), `REVIEW.md` (nit cap), `sandbox.json`, `auto-mode.json`, an unattended-run prompt. | JSON validated; the audit tests use the same patterns. |
| Principles `reversibility-gate`, `protect-the-checks` | Name the two things the post adds that pstack's 24 principles did not cover. | Lint requires every principle to be listed and non-stub. |
| One autonomy policy in `tstack-mode` | Replaces three contradicting statements with one list of gated actions and one rule: a gate that says no is a dead end, not a puzzle. | Read against the three files that disagreed. |
| `autonomous-run` preflight and cap | Confirm the gates exist, set an iteration or time cap, commit the decision log on the branch. | Text only; the default cap (20 iterations, 4 hours) is my choice and untested. |
| Claude Code fixes | `worktree-audit.sh` now reads Claude Code transcripts and marks nothing safe when it cannot tell (a test found it silently treating a missing `rg` as "no chat"); adapter rows for the Cursor built-ins pstack leans on; `comment-reviewer` gets a real read-only tool list; `make-bot-ui` removed (it ran `curl \| sudo sh` and bound `0.0.0.0`). | 3 script tests, plugin validator. |
| `.codex-plugin/`, `.agents/plugins/`, `scripts/codex_hooks.py`, `docs/harness/codex.md` | Makes the repo a Codex plugin (62 skills) and installs the hooks into Codex's `hooks.json` by script, with a backup, a `# tstack` marker and no trust state written. Under Codex every gate is a hard deny, because Codex ignores "ask". | 12 guard tests, 8 installer tests; live in an isolated `CODEX_HOME`: marketplace install lists 62 `tstack:` skills, hooks block a merge and a protected-file patch and allow other work, Stop hook blocks three times then lets Codex finish, `harden-repo` runs read-only. |
| `scripts/lint_plugin.py`, `scripts/check.sh`, CI | Manifest (Claude and Codex kept in sync), frontmatter, links, leftover names, README counts, index and stub checks, then hook tests, script tests, 54 `watch-pr` tests and `claude plugin validate`. | Passes locally and on GitHub Actions (Ubuntu, one run at `06527c5`: lint, 40 unit tests, 54 `watch-pr` tests). The runner has no `claude` CLI, so the plugin validator is skipped there. |

## Install and use

```bash
claude --plugin-dir /path/to/tstack        # load for one session
```

### Codex

```bash
codex plugin marketplace add /path/to/tstack
codex plugin add tstack@tstack
python3 scripts/codex_hooks.py install        # then review and trust the hooks in Codex (/hooks)
```

Skills load as `tstack:<skill>`. In Codex 0.172 hooks shipped inside a plugin did not fire in my tests, so the hooks are installed by that script. Codex ignores a hook's "ask", so each gate is a hard block: set a grant (for example `TSTACK_MERGE_GRANT=1`) before launching Codex if you want the action allowed. What was and was not verified is in [docs/harness/codex.md](./docs/harness/codex.md). Subagent-heavy skills (`swarm`, `arena`, `interrogate`) are untested under Codex.

### Claude Code

Commands take a `tstack:` prefix: `/tstack:tstack-mode`, `/tstack:harden-repo`, `/tstack:interrogate`. Start work with `/tstack:tstack-mode`; read [docs/harness/claude-code.md](./docs/harness/claude-code.md) once per session (it maps pstack's Cursor names).

The hooks are active whenever the plugin is. Grant what you intend, in the environment that launches Claude Code:

| Variable | Effect |
|---|---|
| `TSTACK_MERGE_GRANT=1` | allows `gh pr merge`, `origin pr merge` |
| `TSTACK_DESTRUCTIVE=allow` | allows the force-push, reset, clean, publish and deploy commands the guard watches |
| `TSTACK_EXTERNAL_WRITES=allow` or `TSTACK_ALLOW_MCP=tool1,tool2` | allows MCP write tools, all or by name |
| `TSTACK_PROTECT_CHECKS=off` | stops asking before edits to check-deciding files; add globs in `.tstack/protected-paths` |
| `TSTACK_STOP_CHECK=1` | runs `scripts/check.sh` at Stop on a laptop (cloud sessions run it by default) |
| `TSTACK_GUARD=off` | disables the guard |

A headless run treats "ask" as "no". That is intended: an unattended run should not merge unless you said so before you left.

## What this does not do

- The guard matches command text, as deny rules do. `sh -c '...'` or a script can slip past it. Branch protection and required CI on the forge are the gates that do not depend on the agent, and only you can set those.
- It cannot make a second vendor exist. Where a skill wants one and none can run, the report must say `vendor check did not run`.
- The Stop hook gives up after three tries, so failing code can still get through it. Rerun the checks before merging.
- The guide chapters are still written for Cursor. 4 of 30 gaps are not done and 3 are documented only; see [docs/gaps.md](./docs/gaps.md).
- The hooks have only been exercised in headless runs (Claude Code and Codex), not interactive sessions or auto mode. Under Codex, subagent spawning, MCP tool names and the `$tstack:` invocation syntax are not verified. GitHub-side settings (branch protection, required checks) are not configured on this repo.

## Layout

`skills/` (62 skills: 35 pstack workflow skills, 24 pstack principles, 2 new principles, `harden-repo`), `agents/`, `hooks/`, `scripts/`, `templates/`, `tests/`, `docs/` (`map.md`, `gaps.md`, pstack's guide, the Claude Code and Codex notes), `.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`. Run `bash scripts/check.sh` to check the repo.
