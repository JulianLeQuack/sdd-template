# sdd-template

Plan and review in Claude. Build and fix in Codex. GitHub stores the approved spec, code, tests and review. You decide when to hand off and merge.

## Start a project

1. Choose **Use this template** and create a repository under your personal account. Enable Issues and Actions.
2. Grant Claude and Codex access to the new repository through their own GitHub connections. Leave automatic AI reviews off to control usage.
3. After the first CI run, require pull requests and add the GitHub Actions job `check` to the required status checks for `main` where your plan allows.

No local setup, Codespace, API key or AI subscription secret is needed. Actions uses GitHub's built-in token for CI and project status. No workflow sends code to an AI service.

**[Start your first feature from a phone](START_HERE.md)**
