# sdd-template

Plan and review in Claude. Build and fix in Codex. GitHub stores the approved spec, code, tests and review. You decide when to hand off and merge.

## Start a project

1. Choose **Use this template** and create a repository under your personal account. Enable Issues and Actions.
2. Grant Claude and Codex access to the new repository through their own GitHub connections. Leave automatic AI reviews off to control usage.
3. After the first CI run, require pull requests and add the GitHub Actions job `check` to the required status checks for `main` where your plan allows.

No local setup, Codespace, API key or AI subscription secret is needed. Actions uses GitHub's built-in token for CI and project status. No workflow sends code to an AI service.

**[Start your first feature from a phone](START_HERE.md)**

## Security checks before merge

Goal: secrets, dependencies and known CVEs are scanned, and `main` only accepts pull requests whose checks passed. The set below is stack-independent and free for **public** repositories under a personal account. It is taken from [jewelintory](https://github.com/JulianLeQuack/jewelintory) (`.github/dependabot.yml`, `.github/workflows/security.yml`, `.github/workflows/ci.yml`). Copy those files and replace the marked ecosystem and CodeQL language blocks.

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

1. Copy `.github/dependabot.yml` and `.github/workflows/security.yml` from jewelintory. Add one `dependabot.yml` entry per package manager and set the CodeQL `languages` (remove the job if the language is unsupported).
2. Settings, Advanced Security (Settings, Security in the new UI): enable **Dependency graph**, **Dependabot alerts**, **Dependabot security updates**, **Secret scanning** and **Push protection**. Optionally enable **Private vulnerability reporting**.
3. Let CI and Security run once on a pull request, so their job names become selectable.
4. Settings, Rules, Rulesets, **New branch ruleset** targeting the default branch:
   - Require a pull request before merging.
   - Require status checks to pass: `check` (CI), `OSV-Scanner (PR, only new vulnerabilities)`, `Dependency review` and `CodeQL`.
   - Block force pushes and deletion.
   - Job names must be unique across all workflows, or the merge can be blocked ambiguously.
5. The Gitleaks job runs after merge and weekly, not in PRs, so it is not a required check. Watch the Actions tab or enable push protection to catch secrets earlier.

### Availability sources

- Rulesets and protected branches: public repositories on GitHub Free, private repositories need Pro, Team or Enterprise ([About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets), [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)).
- Secret scanning, push protection, dependency review and code scanning: public repositories by default, private repositories need the paid GitHub Secret Protection or Code Security products ([GitHub security features](https://docs.github.com/en/code-security/getting-started/github-security-features), [Dependency review](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review)).
- Dependabot alerts and security updates: all repositories ([Dependabot security updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates)).
- OSV-Scanner and Gitleaks are third-party actions, not GitHub features. Check their licence pages if you move to an organization: [osv-scanner-action](https://github.com/google/osv-scanner-action), [gitleaks-action](https://github.com/gitleaks/gitleaks-action).
