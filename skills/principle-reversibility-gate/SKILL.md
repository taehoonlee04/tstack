---
name: principle-reversibility-gate
description: "Apply before any action that merges, publishes, deploys, deletes, force-pushes, or sends something outside the working tree. Ask: if this is wrong once, can it be taken back? If not, a gate made of code stands in front of it, not a sentence."
disable-model-invocation: true
---

# Reversibility Gate

If the agent gets this wrong once, can you take it back? Wrong code can be reverted, so let the model decide. These cannot be taken back, so they get a gate:

- merging to trunk, publishing a package, deploying, applying infrastructure
- force-pushing a shared branch, deleting data, discarding uncommitted work
- reading a secret into the transcript
- a message, ticket or record sent to an outside system (chat, mail, tracker): once it leaves the machine it cannot be recalled

"Always pause for irreversible actions" is advice the agent can skip or lose after compaction. A gate is a deny rule, a hook, branch protection, or a required review. tstack ships ask-gates for the first four classes in `hooks/guard.py`; branch protection on the forge is the gate that does not depend on the agent.

The grant comes from the human's environment (`TSTACK_MERGE_GRANT=1` when launching), never from a command the agent writes. A command that sets its own grant does not count.

Reversible work still proceeds without asking (see **never-block-on-the-human**). The gate is for the short list above, not for everything.
