---
name: principle-protect-the-checks
description: "Apply when you write or rely on a check that decides done: tests, a check script, a hook, a CI job, reviewer rules, an ownership file. The agent being judged must not be able to edit the judge unseen."
disable-model-invocation: true
---

# Protect the Checks

An agent that can edit its tests, its check script or its CI can make them pass without doing the work. Put each check out of its reach:

- Write acceptance tests before the change, review them, commit them, then deny edits to that folder.
- Deny edits to hooks, settings, the check script and the reviewer rules. `hooks/guard.py` asks before any of these is edited.
- Own every file that decides what passes (CODEOWNERS), and require code-owner review on the default branch, for admins too, because the agent pushes as you.
- Require the CI job by name and never put it behind an `if`: a skipped job counts as passed.
- If a check looks wrong, stop and report. Never edit it to pass. A diff that touches a protected path is the headline of the PR.

The Stop hook gives up after three tries so a check that cannot pass does not hold a session forever, which means failing code can still get through it. Rerun the checks before merging.
