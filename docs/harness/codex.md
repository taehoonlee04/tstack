# tstack in Codex

Tested with `codex-cli 0.172.0` on 2026-12-18. Everything marked **verified** was run, in an isolated `CODEX_HOME`. Everything marked **not verified** is a gap, not a promise.

## Install

```bash
codex plugin marketplace add /path/to/tstack      # or the git URL of this repo
codex plugin add tstack@tstack
```

Start a new Codex session afterwards. The skills show up namespaced as `tstack:<skill>` (**verified** with a test plugin using the same layout; `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json` are the two files that make this repo loadable). `<tstack>` in the skills means the plugin's installed folder, which `codex plugin add` prints (for example `$CODEX_HOME/plugins/cache/tstack/tstack/0.1.0`), or your checkout if you run the scripts from there.

How to invoke a skill by name inside Codex (`$name`) follows your other Codex plugins; **not verified** for the `tstack:` namespace.

## Hooks: installed by script, not by the plugin

In this Codex version, hooks shipped in a plugin's `hooks/hooks.json` did **not** fire in my tests (with the hooks file declared in the manifest, with an absolute path, and with trust bypassed), while hooks in `$CODEX_HOME/hooks.json` did. So the plugin manifest declares `"hooks": {}` and the hooks are installed explicitly:

```bash
python3 scripts/codex_hooks.py install             # guard: merge, destructive, outside writes, protected files
python3 scripts/codex_hooks.py install --stop-check   # also run scripts/check.sh at Stop (needs TSTACK_STOP_CHECK=1)
python3 scripts/codex_hooks.py status
python3 scripts/codex_hooks.py uninstall
```

The script merges into `~/.codex/hooks.json` (or `$CODEX_HOME/hooks.json`), keeps your other hooks, backs the file up, and tags its entries with `# tstack`. It never writes trust state. Codex keeps a trust hash for each hook, so review and trust the new hooks in Codex (`/hooks`) before they run. Re-run `install` if you move the checkout.

### Differences from Claude Code (all **verified** live)

| | Claude Code | Codex |
|---|---|---|
| Shell tool name in the hook payload | `Bash` | `Bash` |
| File edits | `Edit`, `Write`, `MultiEdit` with `file_path` | `apply_patch` with the patch text in `tool_input.command` |
| `"ask"` from a hook | prompts you (headless: treated as no) | **ignored: the call goes through.** I ran a merge-text command and a protected-file edit through the guard with `"ask"` and both succeeded. |
| What tstack does | `ask` | **`deny`** for every gate. The block message is returned to the model. |
| Patch paths | absolute `file_path` | relative to the session `cwd`, so the guard resolves them against `cwd` and compares to the repo root |
| Stop hook, exit 2 | sends the output back, Claude keeps working | same; after three tries the hook lets Codex stop (verified: three blocks, then completed) |

Because Codex cannot prompt at a gate, a gate you want open has to be opened **before** you launch Codex:

```bash
TSTACK_MERGE_GRANT=1 codex ...        # allow gh pr merge
TSTACK_DESTRUCTIVE=allow codex ...
TSTACK_EXTERNAL_WRITES=allow codex ...
```

The other `TSTACK_*` variables in the README work the same way.

## Skills that assume Claude Code tools

The skills were written for Cursor and then adapted to Claude Code through [claude-code.md](./claude-code.md). Under Codex:

| Skill text says | In Codex |
|---|---|
| `Agent` / `Task` (spawn a subagent) | Codex multi-agent features exist but are mixed in 0.172 (`multi_agent` deprecated and on, `multi_agent_v2` stable and off). **Not verified** that a skill can spawn workers. If you cannot spawn a separate agent, say so, do the steps one after another in this session, and write `independent review did not run` beside any verdict that needed one. Affected: `swarm`, `arena`, `interrogate`, `no-comments`, `tstack-agent`, the verification-skill generators, `autopilot-*`. |
| `AskUserQuestion` | Ask in plain text. |
| `TodoWrite` | Keep the list in your reply. |
| "Run another tstack skill" | Read its `SKILL.md` under `<tstack>/skills/<name>/` and follow it. |
| Another vendor's model for review | If the `claude` CLI is installed it can be the other vendor (the reverse of the Claude Code adapter's `codex` fallback). **Not verified.** If not, write `vendor check did not run`. |
| MCP tool names `mcp__server__tool` | The guard assumes the same shape in Codex. **Not verified**: I did not call an MCP tool under Codex. |
| Chat transcripts (`recall`, `reflect`, `automate-me`, `worktree-audit.sh`) | They look in Claude Code and Cursor locations only. In Codex the audit script finds none and marks nothing safe; the others are not adapted. |

## Not verified

MCP tool names under the guard, subagent spawning, `$tstack:` invocation syntax, hooks delivered by a marketplace install, the Codex desktop app, Windows.
