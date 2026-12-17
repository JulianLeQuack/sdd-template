# Agent instructions

Spec-driven project using GitHub Spec Kit. Claude builds, Codex (GPT) reviews, a human approves and merges.
Project rules: `.specify/memory/constitution.md`. Features live in `specs/<feature>/`.

## Workflow
1. **Spec phase**: create `spec.md`, `plan.md`, `tasks.md` with the Spec Kit skills. Write no production code. Stop for human approval.
2. **Build phase** (only when asked to implement): work through `tasks.md`, tests first. Run `make check` and fix failures before finishing.
3. **Fix phase**: address valid review findings in one pass. Reject invalid ones with a one-line reason.

If the Makefile still has stub recipes, configuring it for the chosen stack is the first implementation task.

## Keep usage low
- Read only the files the task needs. Search before opening large files. Do not scan the whole repo.
- Keep specs, plans and comments short. No restating of other documents.
- Use targeted tests while iterating, and run the full `make check` once at the end.
- Stay in scope. Note unrelated problems instead of fixing them.
- If blocked or the same failure repeats twice, stop and report. Do not keep retrying.

## Never
- Weaken, skip or delete tests, lint rules or `make` targets to get a green build.
- Change the constitution or an approved spec without being asked.

## Code Review Rules
Read the constitution and the matching `specs/<feature>/` folder. Treat as P1:
- Behavior that contradicts or is missing from the approved spec.
- New behavior without a test that would fail if the behavior broke.
- Weakened or removed tests, lint rules, type checks or `make` targets.
- Security problems: injection, missing authorization, committed secrets.
- In spec-only PRs: ambiguous or untestable acceptance criteria, unhandled failure cases, plan contradicting spec.

Leave formatting and style to CI. Report all findings in a single review.
