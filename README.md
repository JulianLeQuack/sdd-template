# sdd-template

You define requirements with Claude and merge the PR at the end. Everything in between runs by itself:

issue → PR is opened → Codex implements → CI → Claude reviews → `claude-approval` unlocks the merge

## Start a project

1. Choose **Use this template** and create a repository under your personal account.
2. **Settings → Actions → General**: enable *Allow GitHub Actions to create and approve pull requests*.
3. Run `claude setup-token` (signed in with Claude Pro) and save the result under **Settings → Secrets and variables → Actions** as `CLAUDE_CODE_OAUTH_TOKEN`. This is a subscription token, not a paid API key.
4. Connect the repository to Codex, then ask ChatGPT to create this event-triggered task:

   > When a pull request with the label `codex` is opened in OWNER/REPO, or a comment containing "Codex: fix" is posted on one: use Codex to implement the requirements on the PR's branch, following AGENTS.md and prompts/CODEX_HANDOFF.md, and push to that branch. Never merge.

   If your account can't run or push from such a task, comment `@codex implement this PR` on the new PR instead.
5. **Settings → Rules → Rulesets**: for the default branch, require a pull request and the status checks `check` and `claude-approval`.

**[Build your first feature](START_HERE.md)**

## Security checks before merge

Goal: secrets, dependencies and known CVEs are scanned, and `main` only accepts pull requests whose checks passed. The set below is stack-independent and free for **public** repositories under a personal account. The template includes CI, Security and Dependabot configuration.

| Check | What it does | Where | Public repo | Private repo (GitHub Free) |
| --- | --- | --- | --- | --- |
| CI gate (`make check`) | Lint, tests, build | `ci.yml`, job `check` | free | Actions minutes are limited |
| OSV-Scanner | Known CVEs in all lockfiles; on PRs only new ones, weekly full scan | `security.yml` | free | works, but no SARIF upload |
| Gitleaks | Secrets in the full git history (after merge and weekly) | `security.yml` | free for personal accounts | same, free for personal accounts |
| Dependency review | Blocks PRs that add vulnerable dependencies (`fail-on-severity: moderate`) | `security.yml` | free | needs GitHub Code Security |
| CodeQL | Code scanning for the project language | `security.yml` | free | needs GitHub Code Security |
| Dependabot alerts and security updates | Alerts and fix PRs for vulnerable dependencies | Settings | free | free |
| Dependabot version updates | Monthly PRs for dependencies and pinned actions | `dependabot.yml` | free | free |
| Secret scanning and push protection | GitHub blocks pushes that contain known secret formats | Settings | free | needs GitHub Secret Protection |
| Branch protection / ruleset | Requires PR and passing checks before merge | Settings | free | needs GitHub Pro or higher |

### One-time setup per new repository

As a repository admin with Python 3.9+ and an authenticated GitHub CLI, run from the checkout:

```sh
scripts/bootstrap_repo.sh
```

The script enables Dependabot alerts and security updates, secret scanning and push protection.
It creates or updates the active `main-protection` ruleset on the default branch. The script manages
the entire rules list under that name. It requires a PR with zero approvals, blocks force pushes
and deletion, and requires the five checks below. Use `--dry-run` to preview, pass `owner/repo`
to select a target, or add `--private-vulnerability-reporting` to enable private reporting.
Unavailable features are reported as skipped. Check the summary before relying on protection.

**Manual steps.** New repositories already include both files. For older repositories missing them,
copy `.github/dependabot.yml` and `.github/workflows/security.yml` from this template.
Adapt the ecosystem and CodeQL language placeholders. Keep CodeQL default setup off.
Run CI and Security once on a pull request so the check names exist. Confirm the dependency graph
is enabled and the checks match `check`, `OSV-Scanner (PR, only new vulnerabilities)`,
`Dependency review`, `CodeQL` and `claude-approval`. To replace the defaults, repeat `--checks 'job name'` once per
required job, including only available checks on private repositories.

### Availability sources

- Rulesets and protected branches: public repositories on GitHub Free, private repositories need Pro, Team or Enterprise ([About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets), [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)).
- Secret scanning, push protection, dependency review and code scanning: public repositories by default, private repositories need the paid GitHub Secret Protection or Code Security products ([GitHub security features](https://docs.github.com/en/code-security/getting-started/github-security-features), [Dependency review](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review)).
- Dependabot alerts and security updates: all repositories ([Dependabot security updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates)).
- OSV-Scanner and Gitleaks are third-party actions, not GitHub features. Check their licence pages if you move to an organization: [osv-scanner-action](https://github.com/google/osv-scanner-action), [gitleaks-action](https://github.com/gitleaks/gitleaks-action).
