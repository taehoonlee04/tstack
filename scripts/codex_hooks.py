#!/usr/bin/env python3
"""Install, remove or inspect tstack's hooks in Codex's user-level hooks.json.

  python3 scripts/codex_hooks.py status
  python3 scripts/codex_hooks.py install [--stop-check] [--dry-run]
  python3 scripts/codex_hooks.py uninstall [--dry-run]       [--codex-home DIR]

Why this exists: Codex loads the plugin's skills, but in Codex 0.172 the hooks in a plugin's
hooks/hooks.json did not fire in my tests, while hooks in $CODEX_HOME/hooks.json did. So tstack's
Codex hooks are installed here, explicitly, and every entry carries a `# tstack` marker so it can be
found and removed without touching anything else in the file.

Codex also keeps a per-hook trust hash: after installing, review and trust the hooks in Codex
(`/hooks`). This script never writes trust state, because that would defeat the gate.
Existing hooks are preserved. The old file is copied to hooks.json.bak-<time> before any change.
"""
import argparse, json, os, shlex, shutil, sys, time
from pathlib import Path

MARK = "# tstack"
ROOT = Path(__file__).resolve().parent.parent

def codex_file(home):
    base = Path(home) if home else Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return base / "hooks.json"

def load(p):
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text() or "{}")
    except Exception as e:
        sys.exit(f"refusing to touch {p}: not valid JSON ({e}). Fix or move it first.")
    if not isinstance(d, dict) or not isinstance(d.get("hooks", {}), dict):
        sys.exit(f"refusing to touch {p}: unexpected shape (want an object with a 'hooks' object).")
    return d

def ours(group):
    return any(MARK in (h.get("command") or "") for h in group.get("hooks", []))

def strip(d):
    for ev in list(d.get("hooks", {})):
        groups = [g for g in d["hooks"][ev] if not ours(g)]
        if groups:
            d["hooks"][ev] = groups
        else:
            del d["hooks"][ev]
    return d

def entries(stop):
    q = shlex.quote
    out = {"PreToolUse": [{"matcher": ".*", "hooks": [{"type": "command",
            "command": f"python3 {q(str(ROOT / 'hooks' / 'guard.py'))} --harness codex {MARK}"}]}]}
    if stop:
        out["Stop"] = [{"hooks": [{"type": "command", "command": f"bash {q(str(ROOT / 'hooks' / 'stop-check.sh'))} {MARK}"}]}]
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("status", "install", "uninstall"))
    ap.add_argument("--stop-check", action="store_true", help="also install the Stop hook (runs scripts/check.sh when TSTACK_STOP_CHECK=1)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--codex-home")
    a = ap.parse_args()
    p = codex_file(a.codex_home)
    d = load(p)
    if a.cmd == "status":
        found = [(ev, h["command"]) for ev, gs in d.get("hooks", {}).items() for g in gs if ours(g) for h in g["hooks"] if MARK in h.get("command", "")]
        print(f"{p}: {'exists' if p.exists() else 'does not exist'}")
        if not found:
            print("tstack hooks: not installed"); return
        for ev, cmd in found:
            print(f"tstack hook: {ev}: {cmd}")
        print("Trust state is kept by Codex, not by this script: review the hooks in Codex (/hooks).")
        return
    before = json.dumps(d, sort_keys=True)
    d.setdefault("hooks", {})
    strip(d)
    if a.cmd == "install":
        for ev, groups in entries(a.stop_check).items():
            d["hooks"].setdefault(ev, []).extend(groups)
    after = json.dumps(d, sort_keys=True)
    if before == after:
        print(f"no change needed in {p}"); return
    text = json.dumps(d, indent=2) + "\n"
    if a.dry_run:
        print(f"[dry run] would write {p}:\n{text}"); return
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        bak = p.with_name(p.name + time.strftime(".bak-%Y%m%d%H%M%S"))
        shutil.copy2(p, bak); print(f"backed up to {bak}")
    p.write_text(text)
    print(f"{a.cmd}ed tstack hooks in {p}")
    if a.cmd == "install":
        print("Next: review and trust the new hooks in Codex (/hooks). Under Codex every gate is a hard block "
              "(Codex ignores \"ask\"), so set the grant variables before launching Codex if you want an action allowed.")

if __name__ == "__main__":
    main()
