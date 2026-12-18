#!/usr/bin/env python3
"""tstack PreToolUse guard.

Turns four prose rules from the tstack playbooks into code. It answers "ask" (the harness
prompts the human; headless runs treat that as a deny) for:

  1. merge       gh pr merge / origin pr merge / auto-merge        unless TSTACK_MERGE_GRANT=1
  2. destructive force-push, push to trunk, reset --hard, clean -f, worktree remove --force,
                 publish/deploy/apply commands                      unless TSTACK_DESTRUCTIVE=allow
  3. external    MCP tools whose name is a write verb (send, post,  unless TSTACK_EXTERNAL_WRITES=allow
                 create, update, delete, ...)                        or the tool is in TSTACK_ALLOW_MCP
  4. checks      Edit/Write on files that decide what passes        unless TSTACK_PROTECT_CHECKS=off

Honest limits (same as deny rules): Bash matching is on command TEXT, so `sh -c '...'`, aliases or
scripts can slip past. This is a backstop; the real gates are branch protection and required CI
(see templates/). TSTACK_GUARD=off disables everything. The grant variables must be set by the
human in the environment that launches Claude Code; a grant written inside a command does not count.
Unknown tools and unknown verbs are allowed (fail open); an unparseable input asks.
"""
import fnmatch, json, os, re, subprocess, sys

HARNESS = "claude"   # set in main(): "claude" or "codex"

def env(name, default=""):
    return os.environ.get(name, default)

def decide(decision, reason):
    if HARNESS == "codex":
        reason = reason.replace("launches Claude Code", "launches Codex")
        if decision == "ask":
            decision = CODEX_ASK
            reason += " (Codex cannot prompt at this point, so this is a hard block.)"
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": "tstack guard: " + reason}}))
    sys.exit(0)

def allow():
    sys.exit(0)

# Codex 0.172 ignores "ask" and lets the call through (verified live, see docs/harness/codex.md), so under Codex every gate is a hard deny.
CODEX_ASK = "deny"

PROTECTED_BRANCH = r"(?:main|master|trunk|production|prod|release[-/\w.]*)"

MERGE_PATTERNS = [
    r"\bgh\s+pr\s+merge\b",
    r"\borigin\s+pr\s+merge\b",
    r"\bgh\s+api\b[^\n]*\b(?:merge|auto_merge|enablePullRequestAutoMerge)\b",
]

DESTRUCTIVE = [
    (r"\bgit\s+push\b[^\n;&|]*(?:\s--force(?!-with-lease)\b|\s-[a-zA-Z]*f[a-zA-Z]*\b)", "plain force-push"),
    (r"\bgit\s+push\b[^\n;&|]*--force-with-lease[^\n;&|]*\b" + PROTECTED_BRANCH + r"\b", "force-with-lease to a protected branch"),
    (r"\bgit\s+push\b[^\n;&|]*\s(?:origin\s+)?(?:HEAD:)?" + PROTECTED_BRANCH + r"(?:\s|$)", "push to a protected branch"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\b[^\n;&|]*\s-[a-zA-Z]*f", "git clean -f"),
    (r"\bgit\s+(?:checkout|restore)\s+(?:--\s+)?\.(?:\s|$)", "discard all working-tree changes"),
    (r"\bgit\s+stash\s+(?:drop|clear)\b", "git stash drop/clear"),
    (r"\bgit\s+worktree\s+remove\b[^\n;&|]*--force", "git worktree remove --force"),
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?[a-zA-Z]*\s+(?:/|~|\$HOME|\.\.|\.git)(?:\s|/|$)", "rm -rf on a root, home, parent or .git path"),
    (r"\b(?:npm|pnpm|yarn)\s+publish\b|\buv\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgh\s+release\s+create\b", "package or release publish"),
    (r"\bdocker\s+push\b|\bkubectl\s+(?:apply|delete)\b|\bterraform\s+(?:apply|destroy)\b|\baz\s+\S+\s+(?:delete|deploy)\b|\bazd\s+(?:up|deploy)\b", "deploy / infrastructure change"),
]

WRITE_VERBS = ("send", "post", "reply", "forward", "create", "update", "delete", "remove", "write",
               "add", "set", "move", "archive", "publish", "upload", "invite", "share", "draft",
               "edit", "patch", "put", "comment", "complete", "close", "merge", "push", "submit")

DEFAULT_PROTECTED_PATHS = [
    "tests/acceptance/*", "tests/acceptance/**", "scripts/check.sh", "REVIEW.md",
    ".claude/hooks/*", ".claude/settings*.json", ".github/CODEOWNERS", "CODEOWNERS",
    ".github/workflows/*", "hooks/*", "hooks/hooks.json",
]

def protected_globs(root):
    globs = list(DEFAULT_PROTECTED_PATHS)
    cfg = os.path.join(root, ".tstack", "protected-paths")
    try:
        with open(cfg) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    globs.append(line)
    except OSError:
        pass
    return globs

def project_root(data):
    if env("CLAUDE_PROJECT_DIR"):
        return env("CLAUDE_PROJECT_DIR")
    cwd = data.get("cwd") or os.getcwd()
    try:
        out = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return cwd

PATCH_PATHS = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)

def check_protected(path, root, cwd):
    try:
        rel = os.path.relpath(os.path.realpath(path if os.path.isabs(path) else os.path.join(cwd, path)), os.path.realpath(root))
    except ValueError:
        return
    if rel.startswith(".."):
        return
    for g in protected_globs(root):
        if fnmatch.fnmatch(rel, g):
            decide("ask", f"{rel} decides what passes (a test, check, hook, CI or ownership file). The agent should not edit what judges it without you seeing the change. Set TSTACK_PROTECT_CHECKS=off to disable.")

def main():
    global HARNESS
    if env("TSTACK_GUARD") == "off":
        allow()
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name", "")
        tin = data.get("tool_input") or {}
    except Exception as e:  # unparseable: ask, do not silently pass
        decide("ask", f"could not parse hook input ({e.__class__.__name__}); asking instead of guessing")
    argv = sys.argv[1:]
    if "--harness" in argv and argv.index("--harness") + 1 < len(argv):
        HARNESS = argv[argv.index("--harness") + 1]
    elif "turn_id" in data or tool == "apply_patch":
        HARNESS = "codex"

    if tool == "Bash":
        cmd = tin.get("command", "") or ""
        self_grant = bool(re.search(r"TSTACK_(?:MERGE_GRANT|DESTRUCTIVE|EXTERNAL_WRITES|GUARD)\s*=", cmd))
        for pat in MERGE_PATTERNS:
            if re.search(pat, cmd):
                if env("TSTACK_MERGE_GRANT") == "1" and not self_grant:
                    allow()
                why = "merging to trunk is irreversible and needs the operator's grant."
                if self_grant:
                    why += " The command tried to set its own grant, which does not count."
                decide("ask", why + " Set TSTACK_MERGE_GRANT=1 in the environment that launches Claude Code to pre-authorize.")
        if env("TSTACK_DESTRUCTIVE") != "allow" or self_grant:
            for pat, label in DESTRUCTIVE:
                if re.search(pat, cmd):
                    decide("ask", f"{label} cannot be undone. Set TSTACK_DESTRUCTIVE=allow in the launching environment to pre-authorize.")
        allow()

    if tool.startswith("mcp__"):
        name = tool
        if name in [t.strip() for t in env("TSTACK_ALLOW_MCP").split(",") if t.strip()]:
            allow()
        if env("TSTACK_EXTERNAL_WRITES") == "allow":
            allow()
        verb_part = tool.split("__")[-1].lower()
        tokens = re.split(r"[_\-\s]+", verb_part)
        if any(t in WRITE_VERBS for t in tokens):
            decide("ask", f"{tool} looks like a write to an external system (a message, ticket or record leaves the machine and cannot be recalled). Allow it per call, list it in TSTACK_ALLOW_MCP, or set TSTACK_EXTERNAL_WRITES=allow.")
        allow()

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit", "apply_patch"):
        if env("TSTACK_PROTECT_CHECKS") == "off":
            allow()
        root = project_root(data)
        cwd = data.get("cwd") or root
        if tool == "apply_patch":
            patch = tin.get("command") or tin.get("patch") or tin.get("input") or ""
            for path in PATCH_PATHS.findall(patch if isinstance(patch, str) else ""):
                check_protected(path, root, cwd)
        else:
            path = tin.get("file_path") or tin.get("notebook_path") or ""
            if path:
                check_protected(path, root, cwd)
        allow()

    allow()

if __name__ == "__main__":
    main()
