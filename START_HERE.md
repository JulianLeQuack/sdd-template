# Build a feature

Complete the [repository setup](README.md#start-a-project) once.

## 1. Define it with Claude

In your Claude Project (with [these instructions](prompts/CLAUDE_PROJECT.md)):

> I want to track my expenses on my phone. Help me cut a small V0.1.

Discuss, explore an Artifact if it helps. When the spec is right, say:

> Create the issue.

**Creating the issue is the approval.** If Claude has no GitHub write access, paste the spec into a new issue yourself. For an issue that should not be built (a note, a question), add the label `no-build` while creating it.

## 2. Wait

- Actions opens a PR for the issue within a minute.
- Codex implements on that PR and pushes.
- CI runs. Once it is green, Claude reviews the diff against your issue.
- If Claude finds problems, it comments them for Codex, and the next green push is reviewed again. After 5 reviews it stops and waits for you.

## 3. Merge

The merge button unlocks when CI is green and `claude-approval` says **Approved by Claude**. Every new push needs a new approval.

## If something hangs

| You see | Do |
| --- | --- |
| No PR after a few minutes | Check **Actions → Start feature** |
| `Waiting for Codex to implement` and nothing happens | Comment `@codex implement this PR` |
| CI waits for approval to run | Click **Approve and run** on the PR |
| `claude-approval` is red with findings | Comment `@codex fix the findings above` if Codex didn't pick them up |
| `claude-approval` is errored, or 5 reviews used | **Actions → Claude review → Run workflow**, enter the PR number |
