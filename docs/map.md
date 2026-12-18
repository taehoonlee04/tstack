# tstack map: every pstack skill against the Claude Code best-practices post

One mapping pass, done once, over the unmodified pstack 0.15.51 tree (baseline commit `695d087`, upstream `cursor/plugins@6ddd435`). Five readers each read every file in their slice in full (generated test-corpus files and `bun.lock` excepted; each slice's read log says what was skimmed). Names in this document are **pstack's original names** (`poteto-mode`, `poteto-agent`, `comment-sicko`, `setup-pstack`); tstack renamed them afterwards. The gaps these maps surfaced, and what tstack did about each, are in [gaps.md](./gaps.md).

Compared against: Lydia Hallie, [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) (2026-12-16).

## How rows are labeled

- **Parts of the post:** P1 steering (prune instructions, enforce rules in structure), P2 approving (autonomy policy), P3 saying no (deny rules, reversibility), P4 environment (sandbox, cloud, secrets), P5 checking (acceptance tests, verify skill, Stop hook), P6 protect the checks (CI, CODEOWNERS, branch rules, edit protection), P7 review (fresh reviewer, tiering, nit cap), P8 orchestrating (unattended-run contract, fan-out, audit trail), X not about these.
- **Enforcement:** ADV advisory prose; PROC a procedure the agent runs and polices itself; SCRIPT deterministic code that runs whatever the agent chooses; N/A.

## Totals (parsed from the 108 map rows with the full six columns)

| enforcement | rows |
|---|---|
| ADV | 48 |
| PROC | 48 |
| N/A | 7 |
| SCRIPT | 5 |

| part | rows (a row can carry up to three) |
|---|---|
| P1 | 15 |
| P2 | 10 |
| P3 | 6 |
| P4 | 6 |
| P5 | 40 |
| P6 | 8 |
| P7 | 15 |
| P8 | 30 |
| X | 41 |

The totals come from a simple table parse and the readers' own labels. They are a summary of the readers' judgment, not an independent measurement.

## Core: tstack-mode, playbooks, scripts, agents, help, setup

### Read log

Read in full (via cat, so complete):
- skills/poteto-mode/SKILL.md (11.4k), worker.md (1.4k)
- agents/poteto-agent.md (1.3k), agents/comment-sicko.md (2.2k)
- all 22 playbooks in skills/poteto-mode/playbooks/ (authoring-a-skill, autonomous-run, autopilot-full, autopilot-stack, babysit, bug-fix, eval, feature, hillclimb, investigation, multi-phase-plan, opening-a-pr, pause-safely, perf-issue, prototype, refactoring, runtime-forensics, session-pickup, shipping, trace-forensics, visual-parity, worktree-cleanup)
- skills/poteto-mode/references/bugbot-triage.md (9.6k)
- scripts/bootstrap.ts, package.json, worktree-audit.sh, watch-pr/watch-pr (launcher), watch-pr/cli.ts, watch-pr/tsconfig.json
- skills/poteto-help/SKILL.md (16k), references/prompting.md, references/recipes.md
- skills/setup-pstack/SKILL.md (8.9k)
- Outside slice but read for portability checks: docs/harness/claude-code.md (6k), .claude-plugin/plugin.json, UPSTREAM.md

Read in part (code, ~3.8k lines in watch-pr/):
- watch-pr/github.ts (25.6k): read lines 1-60 and 436-545 in full, plus grep of every `spawn`/`gh`/`git` call and every mutation/HTTP keyword (none). Rest (GraphQL query strings, parsers) not read line by line.
- watch-pr/policy.ts (25.4k): read lines 1-135, 296-330, 423-470; grep of exit codes, case labels, function list. Queue logic (lines ~541-842) not read line by line.
- watch-pr/render.ts (7k): lines 1-60 only (output formatting).
- watch-pr/types.ts (12.7k): head 30 lines only; types.compile.ts head 20; fakes.test-helper.ts head.

Skimmed or not read (generated/test corpus): watch-pr/*.test.ts (cli, github, policy; ~37k, only import headers seen), bun.lock (6.7k, lockfile, not read).

### Map

| item | purpose | parts | enforcement | pstack principle(s) | CC portability |
|---|---|---|---|---|---|
| poteto-mode/SKILL.md | Router: non-negotiables, principle index, Autonomy, subagent/model policy, playbook list | P1, P2, P8 | ADV | never-block-on-the-human, encode-lessons-in-structure (cited, not applied), guard-the-context-window | Cursor names throughout; first line points to docs/harness/claude-code.md which covers Task/AskQuestion/models/paths. Model slugs (`claude-opus-5-5-xhigh-fast`, `gemini-4-neon-xhigh`) mapped by adapter; Gemini seats degrade to session model silently. `disable-model-invocation: true` so only user-typed. |
| worker.md | Operator rules every spawned agent reads first: bar is whole bar, no question tools, stop only for 4 irreversible classes, PR format | P2, P3 | ADV | never-block-on-the-human, prove-it-works | Depends on a spawner putting "Read worker.md" as line 1 of kickoff (prose). No CC issue. |
| agents/poteto-agent.md | Delegate subagent; must read poteto-mode SKILL.md in full first | P8 | ADV | guard-the-context-window | Fallback searches `~/.cursor/plugins/` and `.cursor-plugin/plugin.json`; `model:` is a Cursor slug. Adapter covers both only if the parent read it; this file itself does not say so. No `tools:` field, so inherits all tools. |
| agents/comment-sicko.md | Report-only comment auditor; flags `MUST KILL` | P7 | ADV | laziness-protocol (delete bias) | Says it never edits code, but no `tools:` restriction, so read-only is prose. "Spawn output exactly: Yes... Ha ha ha" is theatrical. References `/why`. Adapter maps the name to `pstack:comment-sicko`. |
| poteto-help/SKILL.md | Router/FAQ for pstack: setup, which skill, fixing runs | X | N/A | encode-lessons-in-structure (pointer to /no-prose) | Install commands/URLs point to upstream `cursor/plugins`, `pstack@cursor-plugins`, `/add-plugin`; fork name tstack not reflected. References many skills outside slice. Adapter mentioned. |
| poteto-help/references/prompting.md, recipes.md | How to word prompts; copyable prompts | X (touches P8 "before stepping away") | N/A | never-block-on-the-human | Mentions `/loop`, `/recall`, Custom Modes (Cursor). |
| setup-pstack/SKILL.md | Detect models, ask budget, write per-role model rule file | P2 (budget/model policy), P4 (what gets written outside repo) | PROC | prove-it-works (validate slugs) | Writes `~/.cursor/rules/pstack-models.mdc`; adapter redirects to `~/.claude/rules/pstack-models.md`. Detection via Agent schema. Step 7/8 invoke other skills. |
| playbook authoring-a-skill | Write/modify a skill; validate frontmatter, links | X | PROC | encode-lessons-in-structure, laziness-protocol | Uses Cursor's built-in `create-skill`; not in Claude Code (real defect, adapter has no row). |
| playbook autonomous-run | Drive to a checkable exit predicate without stopping | P8 | ADV | never-block-on-the-human, sequence-verifiable-units | `/loop` is "Cursor's" but exists in CC as a skill; AskQuestion forbidden. |
| playbook autopilot-full | Verdict owner for a PR queue: one owner per PR, swarm-verify, merge, /loop 1h audit | P2, P7, P8 | ADV | never-block-on-the-human, prove-it-works, separate-before-serializing-shared-state | Owners are "Cursor cloud agents" (adapter: worktree, skip cloud-only steps); `origin` CLI; `/loop 1h`; show-me-your-work store path "in the system prompt". |
| playbook autopilot-stack | Autopilot-full minus merge; hand PRs to operator | P2, P8 | ADV | never-block-on-the-human | Same as above. |
| playbook babysit | Declare mode (drive/threads-only/check); clear conflicts, threads, CI; never merge | P5, P7 | PROC (+SCRIPT status via watch-pr) | prove-it-works | `gh`/`origin` forge commands fine; `watch-pr` needs bun. Bugbot is Cursor-only (adapter says treat as threads). |
| playbook bug-fix | Reproduce on real surface, bisect, delegate fix, failing repro commit first | P5 | PROC | fix-root-causes, prove-it-works, sequence-verifiable-units | Control skills (`control-ui/cli`) are in cursor-team-kit, not shipped here. |
| playbook eval | Blinded A/B skill eval with preregistration, judge from other vendor | P5, P7 | PROC | prove-it-works, explain-the-number | Reads transcripts under `agent-transcripts/`; adapter gives the CC path. Cross-vendor judge needs Gemini, which degrades to session model (breaks the "other vendor" requirement). |
| playbook feature | Plan, architect, 4-item throughput checkpoint, delegate, verify | P8 | PROC | model-the-domain, separate-before-serializing | Arena skill mandatory for multi-shape work. |
| playbook hillclimb | One change, one measurement, keep/revert, frozen harness, decision.tsv | P5, P8 | PROC | build-the-lever, prove-it-works, explain-the-number | Decision log "gitignored" is a prose rule. |
| playbook investigation | Read-only cited explanation | X | ADV | unslop | None. |
| playbook multi-phase-plan | Write a PR-by-PR plan file; stop before implementing | P8, P5 | ADV | sequence-verifiable-units | None. |
| playbook opening-a-pr | Worktree, small commits, `/deslop`, PR ready (not draft), 40-line body | P6 (weak), P7 | ADV | encode-lessons-in-structure (cited, not applied) | `/deslop` is in cursor-team-kit, not shipped. `origin pr create`. |
| playbook pause-safely | Commit `wip:` and write resume note; no push | P2, P3 | PROC | never-block-on-the-human (inverted, explicit-only) | Writes `/tmp/<slug>-resume.md`. |
| playbook perf-issue | Baseline trace, mantras in order, fix, compare | P5 | PROC | explain-the-number | Control skills not shipped. |
| playbook prototype | Throwaway build to settle a design fork | X | PROC | exhaust-the-design-space | CDN deps fetch from the network by design. |
| playbook refactoring | Pin behavior first, subtract, equivalence proof | P5 | PROC | laziness-protocol, subtract-before-you-add, migrate-callers-then-delete | None. |
| playbook runtime-forensics | Instrument live process, cited diagnosis | X | PROC | prove-it-works | CDP eval / hotfix live code: mutates a running process. |
| playbook session-pickup | Resume from prior transcript/branch without redoing | P8 | PROC | guard-the-context-window | Reads transcripts; adapter maps path. |
| playbook shipping | Independent verifier per PR, land contiguous verified run bottom-up, watch-pr | P2, P5, P7 | PROC + SCRIPT (read-only watcher) | prove-it-works, separate-before-serializing | Verifiers are "Cursor cloud agents" (adapter: worktree). `origin pr merge`, `gh pr merge --squash`. |
| playbook trace-forensics | Diagnose from a captured artifact via sqlite | X | PROC | build-the-lever | None. |
| playbook visual-parity | Pixel-diff baseline; no harness/baseline edits | P5, P6 (prose) | ADV | prove-it-works | Control skill + `/loop`. |
| playbook worktree-cleanup | Audit worktrees, delete confirmed set, reclaim simulators/caches | P3 | PROC + SCRIPT (audit only) | build-the-lever, encode-lessons-in-structure | See Gaps 6-7. |
| references/bugbot-triage.md | fix/dismiss/ask rubric and learned skip patterns | P7 | ADV | explain-the-number (verify claims) | Bugbot Cursor-only; threads are generic. |
| scripts/watch-pr (cli, github, policy, render, types) | Bun CLI that polls PR/stack status and emits NDJSON verdicts/exit codes | P5, P8 | SCRIPT | build-the-lever, model-the-domain, type-system-discipline | Needs bun; shells out to `gh` and `git remote get-url origin`. GitHub only. No Cursor dependency. |
| scripts/bootstrap.ts, package.json, bun.lock | First-run `bun install --frozen-lockfile` into scripts/node_modules, re-exec | P4 | SCRIPT | make-operations-idempotent | Network: npm registry (commander 14.0.0; devDeps `bun-types`/`typescript` are `latest`, unpinned). |
| scripts/worktree-audit.sh | Read-only table of worktrees with size/merge/dirty/PR/last-chat and a bucket | P3 | SCRIPT (advisory output) | build-the-lever | Hardcodes `~/.cursor/projects/<slug>/agent-transcripts`; `rg`, `jq`, `gh`/`origin` required. |

## Principles (24) and typescript-best-practices

### Read log

Read in full (via cat):
- skills/principle-*/SKILL.md, all 24 (395-1408 bytes each, ~21 KB total)
- skills/typescript-best-practices/SKILL.md (2765 B) and references/patterns.md (9287 B). These are the only 2 files in that dir.
- skills/poteto-mode/SKILL.md (11426 B), read fully (Principles index lines checked line by line)
- README.md (29043 B): only the principles table (lines 225-257), plus grep hits for "principle" and the typescript row (line 151). Rest of README NOT read (outside slice).
- Checked existence only: docs/harness/claude-code.md (grep for Cursor/disable-model/paths), plugin.json, directory listing (no hooks/, scripts/, .github/, CI at plugin root; skills/poteto-mode/scripts has bootstrap.ts, watch-pr, worktree-audit.sh, not read).
Skimmed/not read: none in slice.

### Map

Legend: Check = checkable by code (lint/test/hook) vs judgment. All 24 leaves have `disable-model-invocation: true`. Portability column "none" means no Cursor names/paths in the file.

| item | purpose | parts | enf | Check? | principle | portability |
|---|---|---|---|---|---|---|
| principle-attack-the-premise | After 2+ fixes sharing a premise fail the same gate, write and test the premise first | P5 | PROC | judgment | attack-the-premise | none |
| principle-boundary-discipline | Validate at system boundaries, trust internal types, keep logic pure | X (P1 weak) | ADV | partly (lint/schema parse), mostly judgment | boundary-discipline | none |
| principle-build-the-lever | For non-trivial work, build a rerunnable tool/skill; "no script in the diff means you didn't apply it" | P5, P8 | PROC | partly: diff contains a script is checkable, not enforced | build-the-lever | none. Claims delegates "cannot edit" the skill; no mechanism |
| principle-encode-lessons-in-structure | Second time you write an instruction, encode it as lint/flag/check/script | P1, P6 | ADV | judgment (trigger), the product is code | encode-lessons-in-structure | none. Body lacks the main rule (see Gaps 2) |
| principle-exhaust-the-design-space | Prototype 2-3 competing designs for novel UI/arch choices | X | ADV | judgment | exhaust-the-design-space | none. Body lacks the main rule |
| principle-experience-first | Prefer user delight to implementation convenience; ship less, polished | X | ADV | judgment | experience-first | none |
| principle-explain-the-number | Before trusting a measured number: decision first, noise floor, limiter, rule out alt explanations | P5 | PROC | partly (benchmark-checklist, run counts) | explain-the-number | none; links ../benchmark-checklist |
| principle-fix-root-causes | Reproduce, trace to first wrong decision, fix pattern not instance | P5 | PROC | judgment (reproduction test is checkable) | fix-root-causes | none |
| principle-foundational-thinking | Data shapes first, scaffold first (CI, tests), isolate shared state, small commits | P1, P6 (CI-first line) | ADV | judgment | foundational-thinking | none |
| principle-guard-the-context-window | Route bulk to subagents; size phases | P8, P1 | ADV | judgment | guard-the-context-window | none. Body has only one bullet, not the described rule |
| principle-laziness-protocol | Consolidate decisions, minimize the diff | X | ADV | diff size is measurable, not enforced | laziness-protocol | none |
| principle-make-operations-idempotent | State-derived steps, stale-marker recognition, temp+rename, "what if it runs twice" | P8 (unattended safety) | ADV | testable (run twice, crash-injection) | make-operations-idempotent | none |
| principle-migrate-callers-then-delete-legacy-apis | Migrate callers and delete old API in one wave | X | ADV | partly (grep for deprecated symbol) | migrate-callers-then-delete-legacy-apis | none. Body lacks main rule |
| principle-minimize-reader-load | Collapse forwarding layers, shrink state scope, 30-second test | X | ADV | judgment | minimize-reader-load | none |
| principle-model-the-domain | Encode domain in state machine/union/registry rather than conditionals | X | ADV | judgment (exhaustiveness is compiler-checkable) | model-the-domain | none |
| principle-never-block-on-the-human | Proceed on reversible work, present after; confirm irreversible | P2, P3, P8 | ADV | judgment | never-block-on-the-human | none, but conflicts with poteto-mode Autonomy (Conflicts 1) |
| principle-outcome-oriented-execution | In planned migrations accept declared intermediate breakage; verify at phase end | P5, P8 | PROC | partly (full static+runtime verification at end) | outcome-oriented-execution | none |
| principle-prove-it-works | Verify real artifact, not proxies; script the check | P5 | PROC | yes, if scripted; the leaf says "script when you can" | prove-it-works | none |
| principle-redesign-from-first-principles | Redesign as if new requirement was foundational; propagate everywhere | X | ADV | judgment | redesign-from-first-principles | none |
| principle-separate-before-serializing-shared-state | Per-actor files/keys; serialize structurally only if needed | P8, P4 (isolation) | ADV | partly (worktree/branch layout, flock) | separate-before-serializing-shared-state | none |
| principle-sequence-verifiable-units | Small units each ending in a check; order commits/PRs to prove work | P5, P7 | PROC | yes per unit (per-unit check) | sequence-verifiable-units | none |
| principle-subtract-before-you-add | Remove dead code/validators first; design for observed usage | X (P1 for "simplify prompts") | ADV | partly (dead-code lint) | subtract-before-you-add | none |
| principle-test-behavior-not-implementation | Mutation-style two-edit test judgment; assert observable behavior | P5, P6 | PROC | partly (mutation testing would check it; plugin ships none) | test-behavior-not-implementation | none |
| principle-type-system-discipline | Brand primitives, parse at boundary, derive from schemas | X | ADV | largely yes (tsc strict, lint no-explicit-any, no-unsafe-*) | type-system-discipline | Only leaf with the "read claude-code.md adapter" line; file itself has no Cursor names. Adapter exists (68 lines) |
| typescript-best-practices (SKILL.md + references/patterns.md) | 15-rule TS table and code examples grounding type-system-discipline | X | ADV | mostly yes (tsc strict, eslint ban-ts-comment, no-explicit-any, consistent-type-assertions, switch-exhaustiveness-check, no-console); none shipped | type-system-discipline, boundary-discipline, test-behavior-not-implementation | "Real tests" row ("leak/disposable checks", "verify UI in a running build") and `openFile`/`startLineNumber`/`focusAgent` examples are VS Code/Cursor-flavored, not Claude Code defects. `paths:` frontmatter is Claude Code-compatible. `isUUID` in the example is undefined (illustrative) |

### Index vs README vs leaf consistency (all 24 checked)
Order and group membership match everywhere (Core 10, Architecture 6, Verification 5, Delegation 2, Meta 1; README count "twenty-four" matches 24 dirs). Slugs match dir names. Disagreements found:

| principle | disagreement |
|---|---|
| sequence-verifiable-units | Name differs three ways. Index: "Sequence Work into Verifiable Units" (explicit `principle-sequence-verifiable-units` override needed because kebab rule would give `...sequence-work-into-verifiable-units`). Leaf H1: "Sequence work into verifiable units". README slug: `sequence-verifiable-units`. Rule text agrees. |
| explain-the-number | README rule: "Apply before you trust, report, or act on a number you measured". Leaf description and index both start "before you measure, and before you trust...". README drops "before you measure" (the pre-registration step, first bullet "Write the decision before you run"). |
| prove-it-works | README rule ends `'it compiles.'.` (double period from pasting the description). Wording otherwise matches leaf. |
| model-the-domain | Index lists structures as "(state machine, typed model, table or registry, reducer, boundary, the right collection)". Leaf lists state machine, typed model, "map, registry, or discriminated union", reducer, "index, queue, or normalized collection". Index adds "boundary" (not in leaf) and omits discriminated union, index, queue. |
| guard-the-context-window | Index and README rule ("Route bulk to subagents; keep summaries in the main thread") appear only in the leaf description. Leaf body has only "Size phases and cap scope". Rule and body diverge. |
| exhaust-the-design-space | Index/README rule ("Build 2-3 competing prototypes and compare") only in leaf description; body is one sentence ("It also applies to product design decisions..."). |
| encode-lessons-in-structure | Index/README rule only in description; body is the fallback case plus a corollary. |
| migrate-callers-then-delete-legacy-apis | Rule only in description; body is a test-update bullet plus an applicability list. |
| README rows for foundational-thinking, attack-the-premise, outcome-oriented-execution, build-the-lever, prove-it-works, sequence-verifiable-units, test-behavior-not-implementation | Pasted verbatim from leaf descriptions (start "Apply ..."), while other rows are rewritten rule summaries. Inconsistent row style (cosmetic). |
| laziness-protocol, redesign, never-block | Index/README text matches leaf in substance. No disagreement. |

## Verification and review (14 skills incl. statechart)

### Read log

Read in full (bytes approx):
- create-verification-skill/SKILL.md (6.7K); references/feature-map-example/README.md (2.6K), create-note.md (2.9K), search.md (3.5K)
- maintain-verification-skill/SKILL.md (5.1K)
- create-formal-verification-skill/SKILL.md (5.8K)
- maintain-formal-verification-skill/SKILL.md (7.2K)
- statechart/SKILL.md (13.3K); statechart/references/render.md (8.5K, mostly CSS); statechart/scripts/statechart (launcher, 1K), package.json
- statechart/scripts/: statechart.ts (8.6K), run.ts (17.9K), worker.ts (2K), janitor.ts, kill.ts, pipeline.ts (2.9K), lean/toolchain.ts (2.7K), lean/run.ts (12.9K)
- tdd (3.1K), interrogate (2.5K), arena (4.8K), swarm (2.9K), blast-radius (3.8K), benchmark-checklist (5K), architect (0.9K), figure-it-out (4.3K), show-me-your-work/SKILL.md (6.7K), references/decision-log-template.tsv, scripts/log.sh (1.4K)

Skimmed or not read:
- statechart/scripts/test/ (about 450 KB: *.test.ts, corpus/ listed only (33 dirs), lean-corpus/, grid/sany.out, charts/): not read, tests and fixtures. Only checked by name.
- statechart/scripts/lean/Extract.lean (58K): not read. Grepped only: it does `IO.FS.readFile` (line 1391) and `IO.FS.writeFile` (line 1457); `import Lean`; no URLs.
- statechart/scripts/ir.ts, lean/ir.ts, frontends/, backends/, passes/, lean/{frontends,backends,passes}/: not read in full. Grepped for `http`, `process.env`, `spawn`, `fetch`, `writeFileSync`, `import(`: no hits outside the files read in full.

### Map

| item | purpose | parts | enforcement | pstack principle(s) | Claude Code portability |
|---|---|---|---|---|---|
| create-verification-skill | Interview the repo, generate a project-local `verify-<app>` skill (launch/doctor/drive/evidence/cleanup) plus a feature map, run it once before handoff | P5 | PROC | prove-it-works; encode-lessons-in-structure (map is the maintained source) | Output path hardcoded `.cursor/skills/verify-<app>/` (lines 12, 28, 39). The adapter maps `.cursor/skills/` to `.claude/skills/` (claude-code.md line 53), but the skill never says so, so it depends on the agent reading the adapter. Generated skill is advisory prose. |
| create-verification-skill/references/feature-map-example | Worked example of a feature-map shape (Notes app, `control-notes` harness) | P5 | N/A | prove-it-works | Example only. `control-notes` is fictional. Not a defect. |
| maintain-verification-skill | Periodic audit: one read-only subagent per feature, serial live pass by coordinator, at most one PR of corrections | P5, P8 | PROC | prove-it-works; separate-before-serializing-shared-state (serial driving) | Cursor path `.cursor/skills/verify-*/`. "read-only" children are only told not to edit. Adapter maps readonly to Explore, which keeps Bash. Adapter says check `git status` afterward, the skill does not. |
| create-formal-verification-skill | Pick highest-cost target, choose tool (TLA+ default), verify a property, leave a project-local verify skill with a sync commit | P5 | PROC | prove-it-works (must see the check fail on a broken variant); never-weaken-the-spec | No Cursor-specific names beyond the adapter line. Links `/statechart` by name. |
| maintain-formal-verification-skill | Re-sync model/harness/properties after code changes; outcomes in sync/updated/bug/blocked; replay counterexamples against real code | P5, P6 (weak) | PROC | prove-it-works; encode-lessons-in-structure (sync commit) | Uses git diff only. Nothing Cursor-specific. Does not name a CI hook. |
| statechart (SKILL.md + scripts) | Run TLC on a TLA+ spec or elaborate a Lean 4 theorem, draw Mermaid charts, report shortest bug paths or audit findings | P5 | SCRIPT (checks and exit codes in code); view-soundness rules are SCRIPT; the hand-off steps are ADV | prove-it-works; encode-lessons-in-structure | Pure Node/Bun/Deno plus mise. Frontmatter `disable-model-invocation: true`. `package.json` name is `@cursor-skill/statechart`. Requires network on first run. No Claude Code defect. |
| statechart/references/render.md | How to render `.mmd` with the npm package `pele@1.9.0` and a CSS block | X | ADV | none | Says "Install the npm package pele@1.9.0 once outside the repo". Version pinned, no checksum or lockfile. Links to pele.run. |
| tdd | Write a failing regression test first for bugs with a cheap test path; skip if impractical | P5 | ADV | prove-it-works; laziness-protocol | No Cursor names. Agent is told not to weaken tests, nothing prevents editing them. |
| interrogate | Parallel adversaries try to break a change; a finding survives only if a rerun by the coordinator reproduces it; report only, no fixes | P7, P5 | PROC | prove-it-works; separate-before-serializing-shared-state (worktrees) | Reuses arena Phases A3, A4, B, F. Cursor `generalPurpose` and `~/.cursor/rules/pstack-models.mdc` mapped by adapter. Model-vendor diversity not achievable (see Gaps). |
| arena | N candidates in parallel, rubric-scored, cross-judge, pick base, graft, verify | P7, P8 | PROC | redesign-from-first-principles; prove-it-works; separate-before-serializing-shared-state | Runner list is Cursor slugs including `gemini-4-neon-xhigh`. Adapter maps non-Claude slugs to the session model. `/tmp/arena-<slug>/` fallback path. Cross-judge "never from the parent's vendor" cannot hold. |
| swarm | Fan out N workers (partition or race), drop results missing SHAs/method, one consolidated report | P8 | PROC | separate-before-serializing-shared-state; prove-it-works | `environment: "cloud"` mapped to `isolation: "worktree"`, which is a local git worktree, not an isolated cloud sandbox. `cloud_base_branch` has no direct equivalent. Worker reports PASS/ISSUES/BLOCKED are self-reports. |
| blast-radius | Find non-grep breakage of a change; prove the one safety fact by running real code; confidence ladder 1-5 | P5, P7 | PROC | prove-it-works (do not trust the writeup) | Refers to `how`, `why`, `unslop` skills not in this slice. For big changes says run as `arena`. No Cursor paths. |
| benchmark-checklist | Seven questions to vet a perf number (limiter, tuning, limits, errors, repeatability, relevance, did-it-happen) | P5 | ADV | prove-it-works | Uses `uptime`, `nproc` (Linux; `nproc` is absent on stock macOS), `strace -c` (Linux only), mentions `perf`. Refers to "Perf issue" and "Hillclimb" playbooks outside this slice. |
| show-me-your-work | Append-only TSV decision log per decision, end-of-run audit against the transcript, cross-model review, "Attention" section in reply | P8, P5 | PROC (log.sh is SCRIPT for formatting only) | encode-lessons-in-structure; prove-it-works; never-block-on-the-human | Transcript path `agent-transcripts/` and `~/.cursor/projects/*/` (Cursor); adapter line 57 maps to `~/.claude/projects/<slug>/<session>.jsonl`. "another vendor's model" not satisfiable. |
| show-me-your-work/scripts/log.sh | Appends one well-formed row, strips tabs/newlines, quote-prefixes `= + - @` cells | P8 | SCRIPT | encode-lessons-in-structure | Bash. Writes only to the path given. Does not enforce append-only (any file can still be edited by hand). |
| architect | Trace affected systems, sketch two shapes, pick one; use arena for contested design | X | ADV | redesign-from-first-principles; foundational-thinking | Adapter line only. |
| figure-it-out | Design an auditable playbook for novel work: frame, design workflow, hypothesis loop, decision log, verify | P8, P5 | PROC | prove-it-works; never-block-on-the-human; encode-lessons-in-structure; sequence-verifiable-units | References **poteto-mode** skill, `architect`, `arena`, `show-me-your-work` (not in slice). |

## Meta, prose and recall (18 skills)

### Read log

Read in full (bytes): no-prose 4520, correct 2478, reflect 1584, automate-me 7458, sharpen 816, reframe 1330, in-your-own-words 315, recall 5364, why 551, how 1395, teach 5558, ketchup 6426, ketchup-video 3887, bro 267, unslop 2380, no-comments 2856, technical-writing 4625, make-bot-ui 4837 (all under skills/<name>/SKILL.md).
Also read for portability checks: docs/harness/claude-code.md (full), ls of skills/, agents/, poteto-mode/playbooks/. Not read: poteto-mode, architect, principle-* bodies (outside slice; only existence checked).

### Map

| item | purpose | parts | enforcement | pstack principle(s) | CC portability |
|---|---|---|---|---|---|
| no-prose | Audit agent-facing prose; convert enforceable claims to code/lints/tests; prune survivors by blinded ablation (3 conditions x 3 replicates, cross-vendor judge) | P1, P5 | PROC | encode-lessons-in-structure, subtract-before-you-add, prove-it-works | Has adapter line. Lists `.cursor/rules/**`, `.cursor/skills/**`; names no `.claude/` or `~/.claude/rules`. Links `../poteto-mode/playbooks/eval.md` (exists). |
| correct | Find repeated agent mistakes; fix at highest level (architecture, types, lint, test, docs last); keep rule->enforcer table | P1, P5, P6 | PROC | encode-lessons-in-structure, redesign-from-first-principles | No adapter line, but no Cursor names. Portable. |
| reflect | Mine active transcript for durable learnings; propose edits to existing skills; wait for approval | P1 | PROC | encode-lessons-in-structure, guard-the-context-window | Adapter line. Writes only to `.cursor/skills/` or `~/.cursor/skills/`; adapter maps these to `.claude/skills`. Mentions `plugins/cache/` (Cursor path). Doesn't say how to find the "active transcript"; adapter gives path. |
| automate-me | Draft/update a personal `-mode` skill by mining workspace transcripts, asking questions, running create-skill + unslop, landing via PR | X (P1 adjacent) | PROC | unslop, subtract-before-you-add | Adapter line. Uses Cursor built-in `create-skill` (no adapter row), `AskQuestion` (mapped), "system prompt names agent-transcripts/" (not true in CC), `.cursor/skills`, worktree+PR (adapter: use forge cmd). |
| sharpen | Ask four deepening questions (expert move, rawest material, methods, outside judge), rewrite prompt | X (P5 adjacent) | ADV | prove-it-works, foundational-thinking | Portable. No adapter line needed. |
| reframe | Teach expert vocabulary for what operator builds; 8-12 terms with verified links; neighboring fields; rewrite description | X | ADV | foundational-thinking | Portable. Requires web access to "open every link"; no fallback if absent. |
| in-your-own-words | One sentence: restate user's goals and problem | X | ADV | minimize-reader-load (inference) | Portable. |
| recall | Rebuild recent working context from own transcripts plus shared record (VCS, tracker, chat, error tracking); output a capsule brief | X (P8 adjacent) | PROC | guard-the-context-window, prove-it-works | Adapter line. Hardcodes `~/.cursor/projects/<slug>/agent-transcripts/<uuid>/<uuid>.jsonl`; adapter maps to `~/.claude/projects/<slug>/<session>.jsonl`. Slug rule differs (recall: only "/"; adapter: "/" and "."). "fast, cheap model" and "readonly strips MCP" are Cursor subagent notions. Refers to `session-pickup` playbook. |
| why | Answer from commits and PR discussions, cite authors, mark inferences | X | ADV | explain-the-number (inference), prove-it-works | Portable, no adapter line. Only 551 bytes; no mention of `git log`/`gh` commands. |
| how | Spawn one read-only subagent to write an architectural explanation; present it | X | PROC | guard-the-context-window | Adapter line. `subagent_type: generalPurpose`+`readonly: true` map to `Explore`, which "reads excerpts", so full-read explanations may be shallower (inference). |
| teach | Explain what/how/why in one plain account by running how + why, with diagram build-up | X | ADV | minimize-reader-load, unslop | Adapter line. "Run `how`/`why` as real skill invocations": adapter says Skill tool refuses most pstack skills, so must Read the files. "image-generation tool" has no CC equivalent. |
| ketchup | Catch up user on chat changes since last message; list calls waiting on them with picks; small visuals | P2 adjacent (surfaces approvals), X | ADV | never-block-on-the-human (inverse: queues decisions), minimize-reader-load | No adapter line. References `/visualize` skill which does not exist in skills/ (FACT: no such dir). "Check each PR, CI run" assumes gh. Read-only by declaration only. |
| ketchup-video | Same as ketchup, but a subtitled mp4 slideshow | X | PROC (frame-vs-hold measurement) | prove-it-works | No adapter line. Tools to render video unspecified (ffmpeg not named). Writes a rendered file "outside the repo", path unspecified. |
| bro | Restate last message in plain language | X | ADV | minimize-reader-load | Portable. |
| unslop | 33-rule catalog of AI-writing tells (gaps in numbering are stable ids) | X | ADV | minimize-reader-load, subtract-before-you-add | Portable. |
| no-comments | Spawn Comment Sicko, vet its findings, fix root causes, offer encodings for "do not remove" constraint comments | P7 (fresh reviewer), P1 | PROC | fix-root-causes, encode-lessons-in-structure, prove-it-works | Adapter line. `Task subagent_type: "comment-sicko"` maps to `pstack:comment-sicko`. Calls `/why`, `/architect` (exist). |
| technical-writing | Diataxis + Google style + STE + Global English writing standard; PR/commit text | X | ADV | minimize-reader-load, unslop | Adapter line (nothing Cursor-specific in body). |
| make-bot-ui | Build a local web UI whose server POSTs to a Cursor Automations webhook routine; expose over Tailscale | P4 (negatively), P8 (webhook-woken runs) | PROC | never-block-on-the-human (secret-request), prove-it-works (probe before "live") | Adapter line, but nearly every step is Cursor-only: `update_state` routine, `SendToUser secret-request`, `api2.cursor.sh/automations/webhook`, Cmd+Shift+I panel, "Grok Bot". Adapter says skip routine/webhook/SendToUser steps with a placeholder. See Gaps 6-8. |

## Docs, README, adapter, cross-checks

### Read log

Read in full (Read tool):
- README.md (29043 B)
- docs/harness/claude-code.md (6020 B)
- docs/guide/README.md (2649), 01-setup.md (5601), 02-poteto-mode.md (8678), 03-understand.md (5062), 04-design.md (8553), 05-build-and-clean.md (5720), 06-verify-and-ship.md (13484), 07-overnight.md (9596), 08-principles.md (5868), 09-make-it-yours.md (8822), 10-recipes-and-pitfalls.md (8784)
- plugin.json (619), .claude-plugin/plugin.json (619; `diff` shows identical), UPSTREAM.md (452)

Not read: docs/guide/images/*.jpg (6 binary images, ~2.3 MB; illustrations). skills/, agents/, scripts/ were only grepped (other readers own them). Grep exclusions: .git, skills/statechart/scripts/test/corpus (and any `test`/`tests` dirs; the `watch-pr/*.test.ts` files are still counted because they are files, not dirs).

Note: the task said "11 chapters"; there are 10 numbered chapters plus guide/README.md = 11 files.

### Map

| item | purpose | parts | enforcement | pstack principle(s) | Claude Code portability |
|---|---|---|---|---|---|
| README.md | Pitch, install, 36 skills table, 22 playbooks table, 24 principles table, automations, "not shipped here" | P1 (steering via principle names), X | N/A | encode-lessons-in-structure (as a described goal), build-the-lever | Written for Cursor. Install lines for Cursor first, CC second. Mentions `/loop`, custom mode (Option+Enter), `cursor-team-kit`, `control-cli/ui`, benny automation (cursor-only, stated). Line 32 references `scripts/generate-pstack-harness-trees.mjs` and "ci fails while the generated copy is out of date": neither exists in this repo (no `scripts/` dir, no CI). |
| docs/harness/claude-code.md | Cursor-to-Claude Code name map: tools, subagent fields, models, setup-pstack, paths, Cursor-only features skip rule | P4 (partial: worktree isolation), P8 (skip-and-continue) | ADV | never-block-on-the-human (skip line, do not stop) | It is the portability layer. Covers Task, AskQuestion, TodoWrite, generalPurpose, readonly, environment, cloud_base_branch, run_in_background, resume, file_attachments, models, `.mdc` rule, paths, transcripts, Automations, Bugbot, cloud agents. Omits several terms (see Gap 6). |
| docs/guide/README.md | Index of 10 chapters; "give a goal and a way to check it" | P5 (finish check), X | N/A | prove-it-works | Cursor wording only in commands (no CC note). |
| 01-setup.md | Install, `/setup-pstack`, models, offer to generate verification skills, cost | P5 (verification skill offer), X | PROC | prove-it-works, build-the-lever | Has one CC paragraph (prefix, `~/.claude/rules/pstack-models.md`). Rest says `~/.cursor/rules/pstack-models.mdc`, `.cursor/skills/verify-<app>/`, Custom Mode, Agents Window. |
| 02-poteto-mode.md | How prompts route to playbooks; five prompt parts; worktrees; "leave it running" | P8, P4 (worktree/cloud isolation), P5 (done check) | ADV | never-block-on-the-human, separate-before-serializing-shared-state | `/in-cloud` and "cloud subagent" are Cursor-only, unmapped. Custom Mode unmapped. |
| 03-understand.md | `/how`, `/why`, `/teach`, `/recall`, investigation, session pickup | X (P1 adjacent: context) | ADV | guard-the-context-window, fix-root-causes | `/recall` reads Cursor transcripts (mapped in harness paths table). |
| 04-design.md | `/architect`, `/arena`, `/swarm`, `/interrogate`, prototypes, README-first, plans | P7 (independent adversaries), P8 (fan-out) | PROC | exhaust-the-design-space, prove-it-works | Cross-vendor judge: "A read-only judge from a different model vendor"; harness says non-Claude slugs map to session model, so CC silently loses the vendor split (the page says the judge is skipped when no other vendor can run). |
| 05-build-and-clean.md | Prompt templates per build playbook, `/tdd`, `/unslop`, `/no-comments` | P5 (tdd), P7 (fresh-eyes comment reviewer), X | PROC | test-behavior-not-implementation, laziness-protocol, subtract-before-you-add | `/deslop` lives in `cursor-team-kit` (not shipped); guide gives a plain-words fallback. |
| 06-verify-and-ship.md | Finish conditions, `/benchmark-checklist`, verification skills, formal verification, statechart, PR, babysit, shipping | P5, P7, P8 | PROC (SCRIPT only for the babysit watcher, per this page) | prove-it-works, explain-the-number, sequence-verifiable-units, build-the-lever | "Origin CLI" and `.cursor/skills/verify-<app>/` are Cursor-flavored. Says verify "ideally from a scheduled automation" (Cursor automation; no CC equivalent given). |
| 07-overnight.md | Trust before loops, overnight contract, `/show-me-your-work` audit, autopilot, Projects, automations | P2, P8, P3 (one line), P5 | ADV (contract is a prompt; one file-based audit log) | never-block-on-the-human, prove-it-works | `/loop` ("Cursor's built-in wake mechanism"), Cursor Projects, cloud subagents, benny automation: none mapped in harness (only Automations/cloud agents are). |
| 08-principles.md | The 24 principles as steering vocabulary | P1 | ADV | all 24 (index) | None. |
| 09-make-it-yours.md | `/automate-me`, `/reflect`, `/correct` (rank: architecture > types/lint/CI > tests > docs), `/no-prose`, eval, `/make-bot-ui` | P1, P5, P6-adjacent | PROC | encode-lessons-in-structure, build-the-lever | `/automate-me` uses Cursor `create-skill` and `.cursor/skills/`; `/no-prose` scope lists `.cursor/rules/**`; `/make-bot-ui` is Grok-bot only. Harness covers paths but not `create-skill`. |
| 10-recipes-and-pitfalls.md | Copy-paste prompts and 14 pitfalls | X | ADV | all | Uses `/loop`; otherwise portable. |
| plugin.json / .claude-plugin/plugin.json | Manifest: name `pstack`, v0.15.51, author Lauren Tan, homepage github.com/cursor/plugins | X | N/A | n/a | Identical copies. Still named `pstack`, so CC commands are `/pstack:*`. No hooks, MCP, settings, or permissions keys. |
| UPSTREAM.md | Provenance: fork of pstack from cursor/plugins `harness/pstack/claude-code` @6ddd435 (2026-12-17), "baseline commit ... unmodified" | X | N/A | n/a | Only file that says "tstack". |
