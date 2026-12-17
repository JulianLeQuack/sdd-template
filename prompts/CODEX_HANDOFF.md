Implement only the approved slice. Read AGENTS.md. Check for contradictions and stop on blocking decisions. Read the latest Approved spec comment on the linked issue through your GitHub connection. Confirm the supplied link matches it. Ask for the text and link if you cannot access them.

- XS confirmed bug — reproduce and add a failing regression test.
- S — preserve the exact approved spec in specs/<slug>/spec.md and implement directly. Skip the full Spec Kit implementation skill.
- M/L — work on one slice. Save the approved spec, plan and tasks as spec.md, plan.md and tasks.md under specs/<slug>/. In each fresh session run make feature-check FEATURE=specs/<slug> before using the implementation skill. Replace <slug> with the actual folder. Do not commit .specify/feature.json.

Add failing tests, implement, run make setup and make check. Open a PR or provide the branch. Begin the PR body with Closes #<issue> for exactly one issue. Include the exact GitHub snapshot comment URL, criteria, evidence and residual risks. Leave review to Claude. No merge or deployment.

Issue number and snapshot URL:
Size and feature folder:
Approved text if needed, including any Artifact decisions, plan and tasks:
