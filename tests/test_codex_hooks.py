"""scripts/codex_hooks.py edits only its own entries in Codex's hooks.json."""
import json, subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "codex_hooks.py"
OTHER = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"}]}],
                   "SessionStart": [{"hooks": [{"type": "command", "command": "echo start"}]}]}}

def run(home, *args):
    return subprocess.run(["python3", str(SCRIPT), *args, "--codex-home", str(home)], capture_output=True, text=True)

def load(home): return json.loads(Path(home, "hooks.json").read_text())
def cmds(d): return [h["command"] for gs in d["hooks"].values() for g in gs for h in g["hooks"]]

class CodexHooks(unittest.TestCase):
    def setUp(self): self.home = tempfile.mkdtemp()
    def test_install_into_empty_home(self):
        r = run(self.home, "install"); self.assertEqual(r.returncode, 0, r.stderr)
        c = cmds(load(self.home))
        self.assertEqual(len(c), 1); self.assertIn("guard.py --harness codex # tstack", c[0])
        self.assertIn("/hooks", r.stdout)
    def test_install_preserves_other_hooks_and_backs_up(self):
        Path(self.home, "hooks.json").write_text(json.dumps(OTHER))
        r = run(self.home, "install", "--stop-check"); self.assertEqual(r.returncode, 0, r.stderr)
        d = load(self.home); c = cmds(d)
        self.assertIn("echo mine", c); self.assertIn("echo start", c)
        self.assertEqual(sum("# tstack" in x for x in c), 2)   # guard + stop
        self.assertTrue(list(Path(self.home).glob("hooks.json.bak-*")))
    def test_install_twice_is_idempotent(self):
        run(self.home, "install"); first = Path(self.home, "hooks.json").read_text()
        r = run(self.home, "install"); self.assertIn("no change", r.stdout)
        self.assertEqual(Path(self.home, "hooks.json").read_text(), first)
    def test_uninstall_removes_only_ours(self):
        Path(self.home, "hooks.json").write_text(json.dumps(OTHER)); run(self.home, "install", "--stop-check")
        r = run(self.home, "uninstall"); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(load(self.home), OTHER)
    def test_dry_run_writes_nothing(self):
        r = run(self.home, "install", "--dry-run")
        self.assertIn("dry run", r.stdout); self.assertFalse(Path(self.home, "hooks.json").exists())
    def test_invalid_json_is_refused_and_untouched(self):
        p = Path(self.home, "hooks.json"); p.write_text("{not json")
        r = run(self.home, "install"); self.assertNotEqual(r.returncode, 0)
        self.assertEqual(p.read_text(), "{not json")
    def test_status(self):
        self.assertIn("not installed", run(self.home, "status").stdout)
        run(self.home, "install"); self.assertIn("PreToolUse", run(self.home, "status").stdout)
    def test_paths_with_spaces_are_quoted(self):
        # the command must stay one shell command even if the checkout path has spaces
        run(self.home, "install"); c = cmds(load(self.home))[0]
        import shlex; self.assertEqual(shlex.split(c)[0], "python3")

if __name__ == "__main__":
    unittest.main()
