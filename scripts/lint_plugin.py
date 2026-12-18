#!/usr/bin/env python3
"""tstack plugin lint. Deterministic checks the agent cannot talk its way past.

Run from the repo root:  uv run scripts/lint_plugin.py     (exit 0 = clean, 1 = findings)
Checks: manifest, skill frontmatter, relative links, leftover upstream branding,
README counts vs tree, hooks wiring, script syntax, unmapped Cursor-only terms.
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules"}
CORPUS = "scripts/test/corpus"
problems: list[str] = []

def bad(msg: str) -> None:
    problems.append(msg)

def md_files():
    for p in ROOT.rglob("*.md"):
        rel = p.relative_to(ROOT).as_posix()
        if any(part in SKIP_DIRS for part in p.parts) or CORPUS in rel:
            continue
        yield p, rel

# 1. manifest
manifest = ROOT / ".claude-plugin" / "plugin.json"
try:
    m = json.loads(manifest.read_text())
    if m.get("name") != "tstack":
        bad(f"{manifest.relative_to(ROOT)}: name is {m.get('name')!r}, want 'tstack'")
except Exception as e:
    bad(f"manifest unreadable: {e}")
    m = {}

# 1b. Codex manifest and marketplace must match the Claude manifest and point at real paths
cx = ROOT / ".codex-plugin" / "plugin.json"
try:
    c = json.loads(cx.read_text())
    for key in ("name", "version", "description"):
        if c.get(key) != m.get(key):
            bad(f".codex-plugin/plugin.json: {key} differs from .claude-plugin/plugin.json")
    if c.get("skills") != "./skills/":
        bad(".codex-plugin/plugin.json: skills must be ./skills/")
    if c.get("hooks") != {}:
        bad('.codex-plugin/plugin.json: hooks must be {} (hooks are installed by scripts/codex_hooks.py; auto-discovery would run hooks/hooks.json, which uses Claude variables)')
except Exception as e:
    bad(f".codex-plugin/plugin.json unreadable: {e}")
mk = ROOT / ".agents" / "plugins" / "marketplace.json"
try:
    mj = json.loads(mk.read_text())
    ent = [x for x in mj.get("plugins", []) if x.get("name") == "tstack"]
    if len(ent) != 1:
        bad(".agents/plugins/marketplace.json: want exactly one tstack entry")
    elif not (ROOT / ent[0]["source"]["path"] / ".codex-plugin" / "plugin.json").exists():
        bad(".agents/plugins/marketplace.json: source path does not contain .codex-plugin/plugin.json")
except Exception as e:
    bad(f".agents/plugins/marketplace.json unreadable: {e}")

# 2. skill frontmatter
skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
for d in skills:
    f = d / "SKILL.md"
    if not f.exists():
        bad(f"skills/{d.name}: missing SKILL.md"); continue
    t = f.read_text()
    fm = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if not fm:
        bad(f"skills/{d.name}/SKILL.md: no frontmatter"); continue
    body = fm.group(1)
    name = re.search(r"^name:\s*(.+)$", body, re.M)
    desc = re.search(r"^description:\s*(.+)$", body, re.M)
    if not name or name.group(1).strip().strip("\"'") != d.name:
        bad(f"skills/{d.name}/SKILL.md: name does not match directory")
    if not desc or len(desc.group(1).strip()) < 20:
        bad(f"skills/{d.name}/SKILL.md: description missing or too short")

# 3. relative links
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
for p, rel in md_files():
    for target in LINK.findall(p.read_text()):
        if re.match(r"^[a-z]+:", target) or target.startswith("/"):
            continue
        if not (p.parent / target).resolve().exists():
            bad(f"{rel}: broken link -> {target}")

# 4. leftover upstream branding (allowed only where attribution lives)
ALLOW = {"README.md", "UPSTREAM.md", "LICENSE", "docs/map.md", "docs/gaps.md",
         "skills/tstack-help/SKILL.md", "docs/guide/README.md", "docs/harness/claude-code.md"}  # these state provenance on purpose
BRAND = re.compile(r"(?<![A-Za-z])(?:poteto|pstack)", re.I)
for p, rel in md_files():
    if rel in ALLOW:
        continue
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if "cursor/plugins" in line:
            continue  # upstream links keep the upstream name on purpose
        if BRAND.search(line):
            bad(f"{rel}:{i}: leftover upstream name: {line.strip()[:80]}")
            break

# 5. README counts vs tree
readme = (ROOT / "README.md").read_text()
n_skills = len(skills)
n_play = len(list((ROOT / "skills/tstack-mode/playbooks").glob("*.md"))) if (ROOT / "skills/tstack-mode/playbooks").exists() else 0
n_princ = len([d for d in skills if d.name.startswith("principle-")])
for label, n in (("skills", n_skills), ("playbooks", n_play), ("principles", n_princ)):
    m2 = re.search(rf"<!--\s*count:{label}=(\d+)\s*-->", readme)
    if m2 and int(m2.group(1)) != n:
        bad(f"README count:{label}={m2.group(1)} but tree has {n}")
    if not m2:
        bad(f"README missing <!-- count:{label}=N --> marker")

# 6. hooks wiring + script syntax
hooks = ROOT / "hooks" / "hooks.json"
if hooks.exists():
    try:
        h = json.loads(hooks.read_text())
        for ev, groups in h.get("hooks", {}).items():
            for g in groups:
                for hk in g.get("hooks", []):
                    cmd = hk.get("command", "") + " " + " ".join(hk.get("args", []))
                    for tok in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/(\S+)", cmd):
                        if not (ROOT / tok).exists():
                            bad(f"hooks.json {ev}: script not found: {tok}")
    except Exception as e:
        bad(f"hooks/hooks.json invalid: {e}")
for sh in list((ROOT / "hooks").glob("*.sh")) + list((ROOT / "scripts").glob("*.sh")):
    r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
    if r.returncode:
        bad(f"{sh.relative_to(ROOT)}: bash -n failed: {r.stderr.strip()[:80]}")

# 7. Cursor-only terms must be covered by the adapter doc (or be named there)
adapter = (ROOT / "docs/harness/claude-code.md").read_text() if (ROOT / "docs/harness/claude-code.md").exists() else ""
for term in ("AskQuestion", "generalPurpose", ".mdc", "Bugbot"):
    if term in adapter:
        continue
    for p, rel in md_files():
        if rel.startswith("docs/harness") or rel in ALLOW:
            continue
        if term in p.read_text():
            bad(f"{rel}: uses Cursor-only term {term!r} not covered by docs/harness/claude-code.md"); break

# 8. principles index in tstack-mode must list every principle leaf
idx = (ROOT / "skills/tstack-mode/SKILL.md").read_text()
sect = idx.split("## Principles", 1)[1].split("## Autonomy", 1)[0] if "## Principles" in idx else ""
n_idx = len(re.findall(r"^- \*\*[^*]+\*\*", sect, flags=re.M))
if n_idx != n_princ:
    bad(f"skills/tstack-mode/SKILL.md: principles index lists {n_idx} entries, tree has {n_princ} principle skills")

# 9. a manual-only skill whose description promises automatic use
for d in skills:
    f = d / "SKILL.md"
    if not f.exists():
        continue
    t = f.read_text()
    fm = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if fm and re.search(r"^disable-model-invocation:\s*true", fm.group(1), re.M):
        dm = re.search(r"^description:\s*(.+)$", fm.group(1), re.M)
        if dm and re.search(r"\bOR when\b|\bautomatically\b", dm.group(1)):
            bad(f"skills/{d.name}: manual-only (disable-model-invocation) but description promises automatic use")

# 10. a principle leaf must state its rule in the body, not only in frontmatter
for d in skills:
    if d.name.startswith("principle-"):
        body = (d / "SKILL.md").read_text().split("---", 2)[-1]
        if len(body.split()) < 25:
            bad(f"skills/{d.name}: body is a stub ({len(body.split())} words)")

if problems:
    print(f"tstack lint: {len(problems)} finding(s)")
    for x in problems[:200]:
        print(" -", x)
    sys.exit(1)
print(f"tstack lint: clean ({n_skills} skills, {n_play} playbooks, {n_princ} principles)")
