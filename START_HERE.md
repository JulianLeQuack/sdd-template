# Your first release from a phone

## Once per project

1. Choose **Use this template** and create a repository under your personal GitHub account. Enable Issues and Actions. Use a private repo for private work.
2. Connect the repo to [Codex Cloud](https://chatgpt.com/codex) and leave automatic reviews off.
3. For Claude comments follow [browser setup](README.md#set-up-from-a-browser). The Actions secret must be set separately in each project. Keep credentials out of issues. Without this secret, approval still works and you can use the prompts manually in Claude Projects.
4. After the first CI run, open **Settings → Rules → Rulesets**. Target the default branch and require a PR. Enable **Require status checks to pass** and use **Add checks** to select the GitHub Actions job named `check`. Verify it appears in the list. Enable the up-to-date option if desired. Save and activate the rule where your plan allows.

## V0.1 in five steps

Use new top-level comments as the personal repository owner. Wait for each command to finish.

1. **Wish** — open your own issue. Try “Track my expenses on a phone. Keep entries across reloads. Reject negative amounts.” Include important [Artifact decisions](docs/prototypes/README.md).
2. **Plan** — comment `@claude spec S`. For larger slices use M or L. If you have a final Claude Project spec, paste it into the issue instead and skip this call.
3. **Approve** — read the complete proposal. Comment `/approve-spec` on its own to snapshot the last Claude proposal before that command, or the issue body if there is no proposal. If Claude asked a question, clarify first. To replace a proposal or approve specific text, post one comment like this:

   ```text
   /approve-spec
   A1 Save a positive expense locally.
   A2 Reloading preserves the amount.
   A3 Reject negative amounts without changing the saved list.
   ```

   Verify the **Approved spec** reply. Copy its link and text. New proposals and edits to the issue do not replace the snapshot. Post a fresh approval to change it. Keep prior commands and snapshots intact. Plain “Approved” comments from older projects need a new command.
4. **Build** — optionally comment `/develop` on the issue to record the handoff. Open Codex Cloud and paste the [handoff prompt](prompts/CODEX_HANDOFF.md) with the snapshot. This step starts the development task. For XS and S skip the full implementation skill. For M/L use the documented feature check. On the first build configure real tests in the Makefile.
5. **Review** — open the PR with `Closes #12` on its own line, using your issue number. Wait for green CI. Comment `@claude review` on the PR. Send confirmed findings together to Codex, then review the revised commit. Verify the SHA and approved snapshot before [merging manually](prompts/RELEASE_REVIEW.md).

## Status on GitHub

The workflow creates labels on demand. The issue shows `status:planning`, `status:approved` or `status:development`. The PR shows `status:review`, then `status:ready` for PASS, `status:changes-requested` for BLOCKED or `status:blocked` for missing context. Command failures also set blocked. A new push clears ready on same-repo PRs. Request a fresh review after changing the approved spec. Labels are informational, never merge authorization.

Only planning and review call Claude. Approval and handoff labels use GitHub Actions minutes. If a command fails, check the linked run before retrying.
