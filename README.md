# sdd-template

Start a new project with Claude Pro (planning, review) and Codex in ChatGPT Plus (implementation). No API keys.

## Set up from a browser

1. Click **Use this template** and create a repository under your personal GitHub account. Make sure Issues and Actions are enabled.
2. Connect the repository to [Codex Cloud](https://chatgpt.com/codex). Leave automatic Codex reviews off.
3. Create your Claude token: open a private GitHub Codespace, run `npx --yes @anthropic-ai/claude-code@2.1.351 setup-token` and sign in with Pro. Save the token under **Settings → Secrets and variables → Actions → New repository secret** as `CLAUDE_CODE_OAUTH_TOKEN`, then delete the Codespace.
4. After the first CI run, protect `main` under **Settings → Rules → Rulesets**: require a pull request and the `check` status check.
5. Keep extra usage and credits disabled in Claude and ChatGPT, so you never pay beyond your subscriptions.

Done. Continue with **[your first feature](START_HERE.md#v01-in-five-steps)**.
