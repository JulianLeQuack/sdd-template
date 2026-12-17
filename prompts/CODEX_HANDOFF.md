Implement the PR you were triggered for, on its existing branch. Read AGENTS.md. The requirements are in the linked issue and in specs/issue-<number>/spec.md. Do not change either. Do not open a second PR.

- Check for contradictions first. If one blocks you, comment one question on the PR and stop.
- Add failing tests for the acceptance criteria, implement, then run make setup and make check.
- On the first build replace the template guard in the Makefile with real format, lint/types and test commands.
- Push to the PR branch. Keep `Closes #<issue>` in the PR body and add evidence and residual risks.
- If Claude reported findings, fix the confirmed ones together in one push. Answer invalid ones with evidence.
- Keep the diff under 48,000 characters without lockfiles. No merge or deployment.
