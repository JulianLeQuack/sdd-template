# Your first feature from a phone

Complete the [repository setup](README.md#start-a-project) once. All AI requests start in Claude or Codex. Only you approve scope and merge.

## 1. Plan in Claude

Add [project instructions](prompts/CLAUDE_PROJECT.md), [kickoff](prompts/PROJECT_KICKOFF.md) and [review](prompts/REVIEW.md) to your Claude Project. Example for a portfolio:

> Plan V0.1 of my mobile art portfolio. Explore the gallery and artwork detail view in an Artifact. Once I choose the layout, capture the decisions, acceptance criteria and an unavailable-image case in one GitHub issue. No implementation.

Ask Claude to put the final spec in the issue body. If your integration only creates PRs, use a planning PR with Markdown under `specs/<slug>/`. Review it yourself, merge the planning documents and copy the approved text into an issue with a permalink to that commit. Keep the issue open for the implementation. You can also paste the spec from Claude directly. Include [Artifact decisions](docs/prototypes/README.md) in plain text.

## 2. Approve on GitHub

Read the issue. Post **one new top-level comment** as the personal repo owner:

```text
/approve-spec
```

This saves the issue body as an **Approved spec** comment. If the final spec is in a reply, paste it immediately below the command in the same comment instead:

```text
/approve-spec
A1 Show the gallery in one column on narrow phones.
A2 Open an artwork with its title and medium.
A3 Keep the title visible when its image cannot load.
```

Check the snapshot and copy its comment link. Keep it under 12,000 characters. Subsequent edits to the issue do not update it. To change scope, post a fresh approval, update the PR link and repeat review. Preserve the prior commands and snapshots.

## 3. Implement in Codex

Select the project repository in Codex. Send the issue link and [handoff prompt](prompts/CODEX_HANDOFF.md), for example:

> Implement issue #1 against the latest Approved spec comment. Follow AGENTS.md. Configure real project checks, add tests and open a PR with Closes #1 and the exact snapshot comment URL. No merge or deployment.

Use the actual issue number. XS fixes and S features go straight to tests and implementation. For M/L, Codex binds the approved plan and tasks with `make feature-check FEATURE=specs/<slug>`. On first build replace the template guard with project checks. Wait for green CI.

## 4. Review in Claude

Send Claude the PR and snapshot links in its own app:

> Review this PR at its current commit using prompts/REVIEW.md. Compare the diff and tests with the approved snapshot. Post one review comment including the commit SHA. Do not edit the implementation.

If the integration cannot post comments, copy the result into the PR yourself. If access is missing, provide the approved text, relevant files and diff. Send confirmed findings together to the original Codex task. Recheck the new commit. Follow the [release checklist](prompts/RELEASE_REVIEW.md) before merging.

## Optional status tracking

Post these as new comments, one at a time. Commands record status only. They never start a model.

| Where | Command | Result |
| --- | --- | --- |
| Issue | `/planning` | Planning in Claude |
| Issue | `/develop` | Development after approval |
| PR | `/review` | Awaiting independent review |
| PR | `/changes-requested` | Return findings to Codex |
| Either | `/blocked` | Needs a decision |
| Implementation PR | `/ready abcdef1` | Confirm a successful review using the actual first 7–40 characters of the reviewed commit SHA |

The ready command checks the same-repo head, green CI, one linked issue and its latest snapshot link. It records **your confirmation** of Claude's review. GitHub cannot verify a private chat. A new push clears ready. Labels do not authorize a merge. Check for scope changes yourself.

Upgrading an existing project? Previous AI mentions no longer trigger Actions. A bare approval now always snapshots the issue body. Remove any obsolete AI credentials from repository settings if no other workflow uses them.
