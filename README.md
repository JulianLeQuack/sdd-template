# sdd-template

[Start here: first release from a phone](START_HERE.md)

Plan and review with Claude Pro. Implement, test and fix with Codex in ChatGPT Plus. GitHub holds the approved requirements, code and review history. A human decides what ships.

## Set up from a browser

1. On the source repository enable **Settings → General → Template repository** once. Choose **Use this template** to create a personal repository. Enable Issues and Actions.
2. Connect the project to [Codex Cloud](https://chatgpt.com/codex) with GitHub access. Leave automatic Codex reviews off. No OpenAI key or ChatGPT session file goes into Actions.
3. For GitHub comments, use a fresh, private GitHub Codespace you control. Run `npx --yes @anthropic-ai/claude-code@2.1.351 setup-token` and sign in with Pro. Save the token only in **Settings → Secrets and variables → Actions → New repository secret** as `CLAUDE_CODE_OAUTH_TOKEN`. Delete the Codespace. Repeat per project. Keep write access restricted to trusted people. Anyone who can change workflows could expose credentials. No Claude GitHub App required for this workflow.
4. After the first CI run require the **check** status and PRs on main where your plan allows. Keep extra usage disabled for both AI plans if you want to stop at their limits. Actions and Codespaces have separate quotas.
5. For planning with Artifacts, copy [Claude Project instructions](prompts/CLAUDE_PROJECT.md) and add the [kickoff](prompts/PROJECT_KICKOFF.md) and [review](prompts/REVIEW.md) files to project knowledge. You can also use these prompts manually without an Actions secret.

## From a phone

1. **Wish** — open a GitHub issue with a short request. For example, “Let me enter expenses on my phone and see the monthly total, even after a reload.”
2. **Plan** — post a separate issue comment `@claude spec S`. Or paste your Claude Project spec directly and skip this call. Include [Artifact decisions](docs/prototypes/README.md). Approve with `/approve-spec` and verify the resulting snapshot. See [approval options](START_HERE.md). If clarification is needed, update the issue body before requesting a new spec. The bot reads only title, body and current command.
3. **Build** — in Codex Cloud select the repo and submit the [handoff](prompts/CODEX_HANDOFF.md) with the approved snapshot link and text. Use `/develop` in the issue to mark the handoff. Open the PR from the task. Include the approved criteria in the PR body. The handoff is manual. No bot can trigger the next model.
4. **Review** — wait for green CI. In the PR conversation post exactly `@claude review`. The PR body must say `Closes #<issue>`. Claude receives the latest approved snapshot, PR description, diff without lockfiles, project rules and up to 1,500 characters each from the beginning of ARCHITECTURE.md and end of DECISIONS.md on the default branch. It posts findings for the checked commit. A comment is advisory and does not count as a GitHub approval.
5. **Fix** — send confirmed findings together to the original Codex task. After changes, check CI and request review of the new head. Stop after one correction round for a human decision if blockers remain. Follow the [release checklist](prompts/RELEASE_REVIEW.md).

## Scope and usage

| Size | Planning | Implementation |
| --- | --- | --- |
| XS | Obvious bug with expected behavior in issue | Regression test and fix |
| S | Short spec | One small PR |
| M | Spec, plan and tasks | One testable feature |
| L | Roadmap and first M slice | Separate PR per slice |

Aim for a single planning request, one Codex task and a single final review. Plan usage depends on context and tool calls. No quota polling or role switching. Reuse an existing spec and keep diffs small. For larger projects use [vision](docs/VISION.md), [roadmap](docs/ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [design](docs/DESIGN.md) and [decisions](docs/DECISIONS.md) as needed.

## Boundaries

- Only the personal repo owner can trigger Claude via a new top-level comment. No edits, reruns, inline comments, forks for review or automatic calls on push. Use the same language as the issue. No direct writes to source code by Claude.
- The [workflow](.github/workflows/claude.yml) runs Claude Code in print mode with tools disabled. The token is scoped to the model step. The PR branch is never executed by the review job. Issue data or the diff is sent to Anthropic. Keep secrets out of both. If a run fails, it comments the reason and a link to the log. Split diffs over 48,000 characters (lockfiles not counted). For additional context use manual review in Claude Project.
- CI runs `make setup` and `make check`. Before the first app commit it tests the template and permits only template and planning files. First implementation must replace the [Makefile](Makefile) guard with real stack checks and retain template tests. CI cannot prove test quality or enforce human approval on its own.
- The bundled Spec Kit skills are available for individual steps. The upstream full-cycle workflow does not coordinate these two accounts. Previews, deployment and release publication remain project-specific.
