"""scripts/audit_repo.py: reads a git ref, never mistakes 'cannot see' for 'absent'."""
import json, os, subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "audit_repo.py"
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

def make_repo(files):
    d = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", "-b", "main", d], check=True, env=ENV)
    for rel, text in files.items():
        p = Path(d, rel); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=ENV)
    subprocess.run(["git", "-C", d, "commit", "-qm", "i"], check=True, env=ENV)
    return d

def audit(files, *extra):
    d = make_repo(files)
    p = subprocess.run(["python3", str(SCRIPT), d, "--no-github", "--json", *extra], capture_output=True, text=True, env=ENV)
    assert p.returncode == 0, p.stderr
    return {r["check"]: r for r in json.loads(p.stdout)["rows"]}

FULL = {
    "CLAUDE.md": "use uv\n",
    ".claude/settings.json": json.dumps({"permissions": {"deny": [
        "Read(/.env)", "Bash(gh pr merge *)", "Bash(git * --hard*)",
        "Edit(/.claude/hooks/**)", "Edit(/.claude/settings*.json)", "Edit(/scripts/check.sh)", "Edit(/tests/acceptance/**)"]},
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "bash"}]}]}}),
    "scripts/check.sh": "exit 0\n", "tests/acceptance/a.sh": "x",
    ".github/workflows/ci.yml": "on:\n  pull_request:\njobs:\n  check:\n    runs-on: ubuntu-latest\n    steps:\n      - run: bash scripts/check.sh\n",
    ".github/CODEOWNERS": "/.github/ @a\n/.claude/ @a\n/scripts/check.sh @a\n/tests/ @a\n",
    "REVIEW.md": "Nit: report five at most\n",
}

class Audit(unittest.TestCase):
    def test_empty_repo_is_missing_not_present(self):
        r = audit({"README.md": "x"})
        for k in ("deny rules", "check script", "CI on pull requests", "CODEOWNERS", "REVIEW.md", "Stop hook"):
            self.assertEqual(r[k]["status"], "MISSING", k)
    def test_full_repo_is_present(self):
        r = audit(FULL)
        for k in ("deny rules", "checks protected from edits", "Stop hook", "check script", "acceptance tests",
                  "CI on pull requests", "CODEOWNERS", "REVIEW.md"):
            self.assertEqual(r[k]["status"], "PRESENT", (k, r[k]))
        self.assertNotIn("CI jobs not gated by `if`", r)
    def test_ci_that_only_runs_after_merge_is_flagged(self):
        f = dict(FULL); f[".github/workflows/ci.yml"] = "on:\n  push:\n    branches: [main]\njobs:\n  t:\n    runs-on: x\n"
        self.assertEqual(audit(f)["CI on pull requests"]["status"], "MISSING")
    def test_job_level_if_is_flagged(self):
        f = dict(FULL); f[".github/workflows/ci.yml"] = FULL[".github/workflows/ci.yml"].replace("    runs-on", "    if: github.actor != 'x'\n    runs-on")
        self.assertEqual(audit(f)["CI jobs not gated by `if`"]["status"], "MISSING")
    def test_partial_deny_rules_are_missing(self):
        f = dict(FULL); f[".claude/settings.json"] = json.dumps({"permissions": {"deny": ["Read(/.env)"]}})
        r = audit(f)
        self.assertEqual(r["deny rules"]["status"], "MISSING"); self.assertIn("merge", r["deny rules"]["evidence"])
    def test_github_side_is_unknown_when_not_queried(self):
        r = audit({"README.md": "x"})
        for k in ("branch protection / ruleset", "required status check", "code-owner review required"):
            self.assertEqual(r[k]["status"], "UNKNOWN", k)
    def test_reads_the_ref_not_the_working_tree(self):
        d = make_repo({"README.md": "x"})
        Path(d, "scripts").mkdir(); Path(d, "scripts", "check.sh").write_text("exit 0\n")   # uncommitted
        p = subprocess.run(["python3", str(SCRIPT), d, "--no-github", "--json"], capture_output=True, text=True, env=ENV)
        rows = {r["check"]: r for r in json.loads(p.stdout)["rows"]}
        self.assertEqual(rows["check script"]["status"], "MISSING")
    def test_bad_ref_exits_nonzero(self):
        d = make_repo({"README.md": "x"})
        p = subprocess.run(["python3", str(SCRIPT), d, "--ref", "nope", "--no-github"], capture_output=True, text=True, env=ENV)
        self.assertEqual(p.returncode, 2)

if __name__ == "__main__":
    unittest.main()
