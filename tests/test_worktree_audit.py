"""worktree-audit.sh must never mark a worktree 'safe' when it cannot tell whether a chat is using it."""
import os, subprocess, tempfile, time, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "tstack-mode" / "scripts" / "worktree-audit.sh"

def sh(*a, cwd=None, env=None):
    return subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout

class Audit(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.repo = os.path.realpath(tempfile.mkdtemp())
        e = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.e = e
        sh("git", "init", "-q", "-b", "main", cwd=self.repo, env=e)
        Path(self.repo, "a").write_text("1"); sh("git", "add", "-A", cwd=self.repo, env=e); sh("git", "commit", "-qm", "i", cwd=self.repo, env=e)
        # a merged-looking, clean worktree: branch at the same commit as main
        self.wt = os.path.realpath(self.repo + "-wt")
        sh("git", "worktree", "add", "-q", "-b", "feat", self.wt, cwd=self.repo, env=e)
    def run_audit(self):
        env = dict(self.e, HOME=self.home)
        return subprocess.run(["bash", str(SCRIPT), "-b", "main", self.repo], capture_output=True, text=True, env=env).stdout
    def bucket(self, out):
        line = next(l for l in out.splitlines() if l.endswith(self.wt))
        return line.split("\t")[-2]
    def test_no_transcripts_means_nothing_is_safe(self):
        out = self.run_audit()
        self.assertIn("WARNING: no chat transcripts found", out)
        self.assertEqual(self.bucket(out), "review")
    def test_claude_code_transcript_marks_recent_use(self):
        slug = self.repo.replace("/", "-").replace(".", "-")
        d = Path(self.home, ".claude", "projects", slug); d.mkdir(parents=True)
        (d / "s.jsonl").write_text('{"cwd": "%s/"}\n' % self.wt)
        out = self.run_audit()
        self.assertNotIn("WARNING", out)
        self.assertEqual(self.bucket(out), "verify-recent-chat")
    def test_transcripts_present_but_unrelated_allows_safe(self):
        slug = self.repo.replace("/", "-").replace(".", "-")
        d = Path(self.home, ".claude", "projects", slug); d.mkdir(parents=True)
        (d / "s.jsonl").write_text('{"cwd": "/somewhere/else/"}\n')
        out = self.run_audit()
        self.assertEqual(self.bucket(out), "safe")

if __name__ == "__main__":
    unittest.main()
