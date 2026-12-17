# sdd-template

Spec-driven development with [Spec Kit](https://github.com/github/spec-kit), Claude as builder and GPT (Codex) as reviewer.

Runs on **GitHub Free + Claude Pro + ChatGPT Plus**. No OpenAI or Anthropic API keys.

## Who does what

| Job | Done by | Paid from |
| --- | --- | --- |
| Spec, plan, tasks, code, fixes | Claude, on `@claude` | Claude Pro usage limits |
| Spec review, code review | Codex, on `@codex review` | ChatGPT Plus usage limits |
| Format, lint, types, tests | GitHub Actions | Free on public repos; monthly free minutes on private |

## Setup for each new project

1. **Use this template** → create the repo.
2. Install the [Claude GitHub App](https://github.com/apps/claude) on it.
3. Run `claude setup-token` locally (signed in with Pro). Save the result as the repository secret `CLAUDE_CODE_OAUTH_TOKEN` under *Settings → Secrets and variables → Actions*.
4. Connect the repo in [Codex](https://chatgpt.com/codex) and enable code review. **Leave automatic reviews off.**
5. After the first CI run, protect `main`: require a PR and the `check` status check.
6. Do **not** add `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`. Keep extra usage / credits disabled in both accounts so hitting a limit stops the work instead of costing money.

## Daily workflow

1. Open an issue and comment:
   > @claude Spec phase: write spec.md, plan.md and tasks.md for this issue. No code.
2. Open the PR from the link Claude posts. Read the spec. For anything risky, comment `@codex review`.
3. When the spec is right, comment on the PR:
   > @claude Spec approved. Implement tasks.md.
4. When CI is green, comment `@codex review`.
5. If there are findings:
   > @claude Fix the valid findings from the Codex review.
6. Read the diff and merge.

The first feature should also replace the stub commands in the `Makefile`. **Until then CI passes without checking anything.**

## Keeping usage low

- Skip the spec for small fixes: `@claude fix this, add a regression test`.
- One `@codex review` per finished PR, not per push.
- Batch your feedback into one `@claude` comment. Every comment is a new run that re-reads context.
- Claude defaults to Sonnet. For a hard feature, set the repository variable `CLAUDE_MODEL` to `opus`, then remove it again.
- Claude and interactive Claude Code share your Pro limits, so big runs here reduce what you have locally.
- Split large features into several issues.

## Customize

- `.specify/memory/constitution.md`: project principles
- `AGENTS.md`: instructions for both models, including Codex review rules
- `Makefile`: your stack's format, lint, type and test commands
- `.github/workflows/claude.yml`: model default, turn cap, allowed tools
