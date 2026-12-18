#!/usr/bin/env python3
"""Read-only audit of a repo against the Claude Code best-practices checklist.

  python3 scripts/audit_repo.py [REPO_PATH] [--ref REF] [--remote OWNER/REPO] [--no-github] [--user] [--json]

Statuses:  PRESENT  evidence found    MISSING  looked and it is not there
           UNKNOWN  could not look (never read as absence)    INFO  context only
Reads files from a git ref (default origin/<default branch>, else HEAD), so uncommitted edits
and stale checkouts are visible as such. GitHub-side settings (branch protection, rulesets,
required checks, environments) need `gh` authenticated as an account that can see the repo;
otherwise they are UNKNOWN, not MISSING. Nothing is written, pushed or changed.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr

class Repo:
    def __init__(self, path, ref):
        self.path, self.ref = path, ref
        rc, out, _ = run(["git", "ls-tree", "-r", "--name-only", ref], path)
        self.files = set(out.splitlines()) if rc == 0 else set()
        self.ok = rc == 0
    def read(self, rel):
        rc, out, _ = run(["git", "show", f"{self.ref}:{rel}"], self.path)
        return out if rc == 0 else None
    def exists(self, *rels):
        return next((r for r in rels if r in self.files), None)

rows = []
def add(key, status, evidence, fix=""):
    rows.append({"check": key, "status": status, "evidence": evidence, "fix": fix})

def pick_ref(path, want):
    if want:
        return want
    rc, out, _ = run(["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"], path)
    if rc == 0 and out.strip():
        return out.strip()
    for cand in ("origin/main", "origin/master"):
        if run(["git", "rev-parse", "--verify", "-q", cand], path)[0] == 0:
            return cand
    return "HEAD"

def slug_from_remote(path):
    rc, out, _ = run(["git", "remote", "get-url", "origin"], path)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", out.strip()) if rc == 0 else None
    return m.group(1) if m else None

def audit_files(r):
    claude = r.exists("CLAUDE.md", "AGENTS.md")
    if claude:
        txt = r.read(claude) or ""
        shouty = len(re.findall(r"\b(?:IMPORTANT|NEVER|ALWAYS|MUST)\b", txt))
        add("instructions", "INFO", f"{claude}: {len(txt)} bytes, {shouty} all-caps IMPORTANT/NEVER/ALWAYS/MUST",
            "Prune to what Claude cannot see from code; move hard rules to deny rules, hooks or CI (/doctor prompt-audit, no-prose).")
    else:
        add("instructions", "INFO", "no CLAUDE.md or AGENTS.md at the repo root")
    sj = r.exists(".claude/settings.json")
    settings = {}
    if sj:
        try:
            settings = json.loads(r.read(sj) or "{}")
        except Exception:
            add("deny rules", "UNKNOWN", f"{sj} is not valid JSON")
            sj = None
    deny_list = settings.get("permissions", {}).get("deny", [])
    deny = " ".join(deny_list)
    if not sj:
        add("deny rules", "MISSING", "no .claude/settings.json on " + r.ref, "templates/settings.json")
        add("checks protected from edits", "MISSING", "no deny rules at all", "templates/settings.json")
    else:
        want = {"secrets": r"\.env", "merge": r"gh pr merge", "discard work": r"--hard|git clean|git checkout"}
        miss = [k for k, pat in want.items() if not re.search(pat, deny)]
        add("deny rules", "PRESENT" if not miss else "MISSING",
            f"{len(deny_list)} deny rules" + (f"; none cover: {', '.join(miss)}" if miss else ""),
            "templates/settings.json" if miss else "")
        guard = [p for p in (r"Edit\(.*hooks", r"Edit\(.*settings", r"check\.sh", r"acceptance") if re.search(p, deny)]
        add("checks protected from edits", "PRESENT" if len(guard) >= 3 else "MISSING",
            f"deny covers {len(guard)}/4 of hooks, settings, check.sh, acceptance tests", "templates/settings.json")
    hooks = settings.get("hooks", {})
    add("Stop hook", "PRESENT" if "Stop" in hooks else "MISSING",
        "Stop hook in .claude/settings.json" if "Stop" in hooks else "none in repo settings (the tstack plugin's own Stop hook is global and opt-in)",
        "" if "Stop" in hooks else "templates/settings.json + hooks/stop-check.sh")
    cs = r.exists("scripts/check.sh")
    add("check script", "PRESENT" if cs else "MISSING", cs or "scripts/check.sh not found", "" if cs else "templates/check.sh")
    acc = next((f for f in sorted(r.files) if f.startswith("tests/acceptance/")), None)
    add("acceptance tests", "PRESENT" if acc else "MISSING", acc or "no tests/acceptance/", "" if acc else "write them first, review, then deny edits")
    wfs = sorted(f for f in r.files if re.match(r"\.github/workflows/[^/]+\.ya?ml$", f))
    if not wfs:
        add("CI on pull requests", "MISSING", "no .github/workflows/*", "templates/ci.yml")
    else:
        pr, gated, names = [], [], []
        for w in wfs:
            t = r.read(w) or ""
            on_block = re.split(r"^jobs:", t, flags=re.M)[0]
            if re.search(r"\bpull_request(?:_target)?\b", on_block):
                pr.append(w)
            if re.search(r"^\s{4}if:", t, flags=re.M):
                gated.append(w)
            names.append(w.split("/")[-1])
        add("CI on pull requests", "PRESENT" if pr else "MISSING",
            f"{len(wfs)} workflow(s) ({', '.join(names)}); pull_request trigger in: {', '.join(x.split('/')[-1] for x in pr) or 'none'}",
            "" if pr else "add a pull_request trigger: today CI runs only after merge")
        if gated:
            add("CI jobs not gated by `if`", "MISSING", "job-level `if:` in " + ", ".join(x.split('/')[-1] for x in gated) + " (a skipped job counts as passed; heuristic)", "remove the condition from the required job")
    co = r.exists(".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
    if co:
        t = r.read(co) or ""
        cov = [k for k in (".github", ".claude", "check.sh", "tests") if k in t]
        add("CODEOWNERS", "PRESENT", f"{co}; mentions: {', '.join(cov) or 'none of the check-deciding paths'}",
            "" if len(cov) >= 3 else "cover every file that decides what passes")
    else:
        add("CODEOWNERS", "MISSING", "no CODEOWNERS", "templates/CODEOWNERS")
    rv = r.exists("REVIEW.md")
    if rv:
        t = (r.read(rv) or "").lower()
        add("REVIEW.md", "PRESENT", f"REVIEW.md; nit cap mentioned: {'yes' if 'nit' in t else 'no'}", "" if "nit" in t else "cap nits (reviewer loops otherwise)")
    else:
        add("REVIEW.md", "MISSING", "no REVIEW.md", "templates/REVIEW.md")

GH_ITEMS = ["branch protection / ruleset", "required status check", "code-owner review required",
            "protection applies to admins", "environment protection (prod)"]

def audit_github(slug, no_github):
    if no_github or not slug:
        for g in GH_ITEMS:
            add(g, "UNKNOWN", "GitHub not queried" + ("" if slug else " (no github.com origin)"))
        return
    rc, out, err = run(["gh", "api", f"repos/{slug}", "--jq", ".default_branch"])
    if rc != 0:
        why = err.strip().splitlines()[-1][:70] if err.strip() else "error"
        for g in GH_ITEMS:
            add(g, "UNKNOWN", f"gh cannot see {slug} ({why}). No access is not the same as no protection: authenticate gh as an account that can see the repo.")
        return
    branch = out.strip()
    rc, out, _ = run(["gh", "api", f"repos/{slug}/rulesets"])
    rulesets = json.loads(out) if rc == 0 and out.strip().startswith("[") else None
    rc2, out2, _ = run(["gh", "api", f"repos/{slug}/branches/{branch}/protection"])
    prot = json.loads(out2) if rc2 == 0 else None
    if prot is None and rulesets is None:
        add(GH_ITEMS[0], "UNKNOWN", "protection and rulesets not readable with this account")
        for g in GH_ITEMS[1:4]:
            add(g, "UNKNOWN", "needs read access to protection/rulesets")
    else:
        has = bool(prot) or bool(rulesets)
        bits = (["classic protection"] if prot else []) + ([f"{len(rulesets)} ruleset(s)"] if rulesets else [])
        add(GH_ITEMS[0], "PRESENT" if has else "MISSING", f"{branch}: " + (", ".join(bits) if has else "none"), "" if has else "protect the default branch")
        if prot:
            rsc = prot.get("required_status_checks") or {}
            add(GH_ITEMS[1], "PRESENT" if (rsc.get("contexts") or rsc.get("checks")) else "MISSING", "from classic protection")
            add(GH_ITEMS[2], "PRESENT" if (prot.get("required_pull_request_reviews") or {}).get("require_code_owner_reviews") else "MISSING", "from classic protection")
            add(GH_ITEMS[3], "PRESENT" if (prot.get("enforce_admins") or {}).get("enabled") else "MISSING", "from classic protection")
        else:
            for g in GH_ITEMS[1:4]:
                add(g, "UNKNOWN", "rulesets exist but rule detail is not evaluated by this script")
    rc, out, _ = run(["gh", "api", f"repos/{slug}/environments"])
    if rc == 0:
        envs = [e.get("name") for e in json.loads(out).get("environments", [])]
        add(GH_ITEMS[4], "PRESENT" if envs else "MISSING", f"environments: {', '.join(envs) or 'none'}; protection rules not evaluated")
    else:
        add(GH_ITEMS[4], "UNKNOWN", "environments not readable")

def audit_user():
    try:
        s = json.loads((Path.home() / ".claude" / "settings.json").read_text())
    except Exception:
        add("user: sandbox / autoMode", "UNKNOWN", "~/.claude/settings.json not readable")
        return
    add("user: sandbox / autoMode", "INFO", f"sandbox.enabled={(s.get('sandbox') or {}).get('enabled')}; autoMode configured={bool(s.get('autoMode'))} (keys only, values not read)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--ref"); ap.add_argument("--remote")
    ap.add_argument("--no-github", action="store_true")
    ap.add_argument("--user", action="store_true", help="also report user-level sandbox/autoMode keys")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    path = str(Path(a.path).resolve())
    ref = pick_ref(path, a.ref)
    r = Repo(path, ref)
    if not r.ok:
        print(f"cannot read ref {ref!r} in {path}", file=sys.stderr); sys.exit(2)
    slug = a.remote or slug_from_remote(path)
    _, local, _ = run(["git", "rev-parse", ref], path)
    head = local.strip()[:10]
    stale = ""
    if ref.startswith("origin/") and not a.no_github:
        rc, out, _ = run(["git", "ls-remote", "--heads", "origin", ref.split("/", 1)[1]], path)
        if rc == 0 and out.strip() and not out.startswith(local.strip()):
            stale = f" STALE: remote is {out[:10]}, local {ref} is {head}; run git fetch"
    audit_files(r)
    audit_github(slug, a.no_github)
    if a.user:
        audit_user()
    if a.json:
        print(json.dumps({"repo": path, "ref": ref, "sha": head, "slug": slug, "stale": stale.strip(), "rows": rows}, indent=1)); return
    print(f"# tstack audit: {path}\n\nref `{ref}` @ {head}{stale}; GitHub: {slug or 'n/a'}\n")
    print("| check | status | evidence | fix |\n|---|---|---|---|")
    for x in rows:
        print(f"| {x['check']} | {x['status']} | {x['evidence']} | {x['fix']} |")
    c = {s: sum(1 for x in rows if x['status'] == s) for s in ("PRESENT", "MISSING", "UNKNOWN")}
    print(f"\n{c['PRESENT']} present, {c['MISSING']} missing, {c['UNKNOWN']} unknown. UNKNOWN means not checked, never \"fine\".")

if __name__ == "__main__":
    main()
