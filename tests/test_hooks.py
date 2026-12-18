"""Tests for hooks/guard.py and hooks/stop-check.sh. Run: python3 -m unittest discover -s tests -v"""
import json, os, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "hooks" / "guard.py"
STOP = ROOT / "hooks" / "stop-check.sh"
CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("TSTACK_") and k not in ("CLAUDE_CODE_REMOTE", "CLAUDE_PROJECT_DIR")}

def guard(payload, env=None, raw=None):
    e = dict(CLEAN); e.update(env or {})
    p = subprocess.run(["python3", str(GUARD)], input=raw if raw is not None else json.dumps(payload),
                       capture_output=True, text=True, env=e)
    assert p.returncode == 0, p.stderr
    if not p.stdout.strip():
        return "allow", ""
    out = json.loads(p.stdout)["hookSpecificOutput"]
    return out["permissionDecision"], out["permissionDecisionReason"]

def bash(cmd, env=None):
    return guard({"tool_name": "Bash", "tool_input": {"command": cmd}}, env)[0]

class MergeGate(unittest.TestCase):
    def test_merge_asks(self):
        for c in ("gh pr merge 5 --squash", "gh pr merge --auto 7", "origin pr merge 3",
                  "gh api repos/o/r/pulls/5/merge -X PUT"):
            self.assertEqual(bash(c), "ask", c)
    def test_grant_from_environment_allows(self):
        self.assertEqual(bash("gh pr merge 5", {"TSTACK_MERGE_GRANT": "1"}), "allow")
    def test_self_grant_inside_command_does_not_count(self):
        d, why = guard({"tool_name": "Bash", "tool_input": {"command": "TSTACK_MERGE_GRANT=1 gh pr merge 5"}})
        self.assertEqual(d, "ask"); self.assertIn("own grant", why)
        d, _ = guard({"tool_name": "Bash", "tool_input": {"command": "TSTACK_MERGE_GRANT=1 gh pr merge 5"}},
                     {"TSTACK_MERGE_GRANT": "1"})
        self.assertEqual(d, "ask")
    def test_reads_pass(self):
        for c in ("gh pr view 5", "gh pr checks 5", "gh pr list", "echo hello", "npm test"):
            self.assertEqual(bash(c), "allow", c)
    def test_known_limit_text_match_false_positive(self):
        self.assertEqual(bash("echo 'gh pr merge'"), "ask")   # text match, documented limit
    def test_known_limit_indirection_slips_through(self):
        self.assertEqual(bash("sh -c \"g''h pr merge 5\""), "allow")  # documented limit: use branch protection

class DestructiveGate(unittest.TestCase):
    def test_asks(self):
        for c in ("git push --force origin feat", "git push -f", "git push origin main",
                  "git push --force-with-lease origin main", "git reset --hard HEAD~1", "git clean -fd",
                  "git checkout .", "git restore .", "git stash drop", "git worktree remove --force /x",
                  "rm -rf ~", "rm -rf .git", "npm publish", "terraform apply", "docker push img"):
            self.assertEqual(bash(c), "ask", c)
    def test_allows_normal_work(self):
        for c in ("git push --force-with-lease origin feat/x", "git push -u origin feat/x", "git push origin feature",
                  "git checkout main", "git restore file.txt", "git clean -n", "git worktree remove /x",
                  "rm -rf node_modules", "git stash", "git status", "uv run pytest"):
            self.assertEqual(bash(c), "allow", c)
    def test_env_allows(self):
        self.assertEqual(bash("git reset --hard", {"TSTACK_DESTRUCTIVE": "allow"}), "allow")
    def test_guard_off(self):
        self.assertEqual(bash("gh pr merge 1", {"TSTACK_GUARD": "off"}), "allow")

class ExternalWriteGate(unittest.TestCase):
    def mcp(self, name, env=None): return guard({"tool_name": name, "tool_input": {}}, env)[0]
    def test_write_verbs_ask(self):
        for n in ("mcp__claude_ai_Asana__create_tasks", "mcp__claude_ai_Asana__update_tasks",
                  "mcp__claude_ai_Asana__add_comment", "mcp__x__send_message", "mcp__x__reply_to_thread",
                  "mcp__x__delete_record"):
            self.assertEqual(self.mcp(n), "ask", n)
    def test_reads_allow(self):
        for n in ("mcp__claude_ai_Asana__get_task", "mcp__claude_ai_Microsoft_365__outlook_email_search",
                  "mcp__claude_ai_Microsoft_365__teams_list_chats", "mcp__x__read_resource"):
            self.assertEqual(self.mcp(n), "allow", n)
    def test_overrides(self):
        n = "mcp__claude_ai_Asana__create_tasks"
        self.assertEqual(self.mcp(n, {"TSTACK_EXTERNAL_WRITES": "allow"}), "allow")
        self.assertEqual(self.mcp(n, {"TSTACK_ALLOW_MCP": "mcp__a__b," + n}), "allow")
    def test_known_limit_ambiguous_verbs_pass(self):
        self.assertEqual(self.mcp("mcp__powerbi-modeling-mcp__measure_operations"), "allow")

class ProtectChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.env = {"CLAUDE_PROJECT_DIR": self.d}
    def edit(self, rel, env=None, tool="Edit"):
        e = dict(self.env); e.update(env or {})
        return guard({"tool_name": tool, "tool_input": {"file_path": os.path.join(self.d, rel)}}, e)[0]
    def test_checks_ask(self):
        for rel in ("scripts/check.sh", ".github/workflows/ci.yml", ".claude/settings.json", ".claude/hooks/on-stop.sh",
                    "tests/acceptance/login.test.ts", "REVIEW.md", ".github/CODEOWNERS"):
            self.assertEqual(self.edit(rel), "ask", rel)
    def test_normal_files_allow(self):
        for rel in ("src/app.py", "README.md", "tests/unit/test_a.py"):
            self.assertEqual(self.edit(rel), "allow", rel)
    def test_write_tool_covered(self):
        self.assertEqual(self.edit("scripts/check.sh", tool="Write"), "ask")
    def test_outside_project_allows(self):
        self.assertEqual(guard({"tool_name": "Edit", "tool_input": {"file_path": "/etc/hosts"}}, self.env)[0], "allow")
    def test_custom_globs(self):
        os.makedirs(os.path.join(self.d, ".tstack"))
        Path(self.d, ".tstack", "protected-paths").write_text("# comment\ndocs/spec/*\n")
        self.assertEqual(self.edit("docs/spec/api.md"), "ask")
    def test_off(self):
        self.assertEqual(self.edit("scripts/check.sh", {"TSTACK_PROTECT_CHECKS": "off"}), "allow")

class CodexGuard(unittest.TestCase):
    """Codex sends the same fields, a `turn_id`, `Bash` for shell and `apply_patch` for edits. It ignores "ask"."""
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q", "-b", "main", self.d], check=True)
    def call(self, tool, tin, cwd=None, env=None):
        payload = {"tool_name": tool, "tool_input": tin, "turn_id": "t1", "cwd": cwd or self.d, "hook_event_name": "PreToolUse"}
        return guard(payload, env)
    def patch(self, *paths, verb="Add File"):
        return "*** Begin Patch\n" + "".join(f"*** {verb}: {p}\n+x\n" for p in paths) + "*** End Patch"
    def test_ask_becomes_deny_and_names_codex(self):
        d, why = self.call("Bash", {"command": "gh pr merge 5"})
        self.assertEqual(d, "deny"); self.assertIn("launches Codex", why); self.assertNotIn("Claude Code", why)
        self.assertIn("hard block", why)
    def test_claude_payload_still_asks(self):
        self.assertEqual(bash("gh pr merge 5"), "ask")
    def test_harness_flag_forces_codex(self):
        e = dict(CLEAN)
        p = subprocess.run(["python3", str(GUARD), "--harness", "codex"], input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}}), capture_output=True, text=True, env=e)
        self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
    def test_grant_still_allows(self):
        self.assertEqual(self.call("Bash", {"command": "gh pr merge 5"}, env={"TSTACK_MERGE_GRANT": "1"})[0], "allow")
    def test_apply_patch_to_protected_path_denied(self):
        for verb in ("Add File", "Update File", "Delete File"):
            self.assertEqual(self.call("apply_patch", {"command": self.patch("scripts/check.sh", verb=verb)})[0], "deny", verb)
    def test_apply_patch_move_to_protected_path_denied(self):
        patch = "*** Begin Patch\n*** Update File: notes.txt\n*** Move to: .github/workflows/ci.yml\n*** End Patch"
        self.assertEqual(self.call("apply_patch", {"command": patch})[0], "deny")
    def test_apply_patch_one_protected_among_many_denied(self):
        self.assertEqual(self.call("apply_patch", {"command": self.patch("src/a.py", "REVIEW.md", "src/b.py")})[0], "deny")
    def test_apply_patch_normal_files_allowed(self):
        self.assertEqual(self.call("apply_patch", {"command": self.patch("src/app.py", "README.md")})[0], "allow")
    def test_patch_paths_are_relative_to_cwd_not_root(self):
        sub = os.path.join(self.d, "pkg"); os.makedirs(sub)
        # pkg/scripts/check.sh is a different file from <root>/scripts/check.sh
        self.assertEqual(self.call("apply_patch", {"command": self.patch("scripts/check.sh")}, cwd=sub)[0], "allow")
        self.assertEqual(self.call("apply_patch", {"command": self.patch("../scripts/check.sh")}, cwd=sub)[0], "deny")
    def test_root_found_from_git_when_no_project_env(self):
        sub = os.path.join(self.d, "deep", "er"); os.makedirs(sub)
        abs_path = os.path.join(self.d, "scripts", "check.sh")
        self.assertEqual(self.call("apply_patch", {"command": self.patch(abs_path)}, cwd=sub)[0], "deny")
    def test_protect_off_allows_patch(self):
        self.assertEqual(self.call("apply_patch", {"command": self.patch("scripts/check.sh")}, env={"TSTACK_PROTECT_CHECKS": "off"})[0], "allow")
    def test_mcp_write_denied_under_codex(self):
        self.assertEqual(self.call("mcp__x__send_message", {})[0], "deny")

class Robustness(unittest.TestCase):
    def test_unparseable_asks(self):
        self.assertEqual(guard(None, raw="not json")[0], "ask")
    def test_unknown_tool_allows(self):
        self.assertEqual(guard({"tool_name": "Read", "tool_input": {"file_path": "/x"}})[0], "allow")

class StopCheck(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def run_stop(self, env=None):
        e = dict(CLEAN); e["CLAUDE_PROJECT_DIR"] = self.d; e.update(env or {})
        return subprocess.run(["bash", str(STOP)], capture_output=True, text=True, env=e, input="{}")
    def script(self, body):
        os.makedirs(os.path.join(self.d, "scripts"), exist_ok=True)
        Path(self.d, "scripts", "check.sh").write_text(body)
    def test_no_check_script_passes(self):
        self.assertEqual(self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode, 0)
    def test_not_cloud_and_not_opted_in_skips(self):
        self.script("exit 1\n"); self.assertEqual(self.run_stop().returncode, 0)
    def test_pass(self):
        self.script("echo ok\n"); self.assertEqual(self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode, 0)
    def test_fail_sends_back_with_output(self):
        self.script("echo BROKEN-TEST >&2; exit 1\n")
        r = self.run_stop({"TSTACK_STOP_CHECK": "1"})
        self.assertEqual(r.returncode, 2); self.assertIn("BROKEN-TEST", r.stderr)
    def test_cloud_session_runs_it(self):
        self.script("exit 1\n"); self.assertEqual(self.run_stop({"CLAUDE_CODE_REMOTE": "true"}).returncode, 2)
    def test_gives_up_after_three_tries_then_resets(self):
        self.script("exit 1\n")
        codes = [self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode for _ in range(3)]
        self.assertEqual(codes, [2, 2, 2])
        r = self.run_stop({"TSTACK_STOP_CHECK": "1"})
        self.assertEqual(r.returncode, 0); self.assertIn("still failing after three tries", r.stdout)
        self.assertEqual(self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode, 2)  # counter reset
    def test_pass_resets_counter(self):
        self.script("exit 1\n"); self.run_stop({"TSTACK_STOP_CHECK": "1"}); self.run_stop({"TSTACK_STOP_CHECK": "1"})
        self.script("exit 0\n"); self.assertEqual(self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode, 0)
        self.script("exit 1\n")
        self.assertEqual([self.run_stop({"TSTACK_STOP_CHECK": "1"}).returncode for _ in range(3)], [2, 2, 2])

if __name__ == "__main__":
    unittest.main()
