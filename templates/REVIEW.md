# Review instructions

Failure in this repo means [the worst thing a bug can cause here, e.g. "someone sees another user's data"]. That is always Important.

- A claim about behavior needs a file and a line as evidence.
- If a bug is part of a pattern, say so, so every case gets fixed.
- When [this part] changes, check [what broke there last time].
- Skip lockfiles, generated code, and anything CI already checks.
- Style and naming are a Nit. Report five of those at most.

Keep the last line. The agent fixes nits too, and each fix triggers another review (one vendor PR went through 50+ rounds overnight).
