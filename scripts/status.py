"""Record owner approvals and labels using GitHub alone."""
import json
import os
import re
import subprocess
from pathlib import Path

MAX_REQUIREMENTS = 12000
BOT = "github-actions[bot]"
LINKED_ISSUE = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)\b", re.IGNORECASE)


def api(path, *args):
    return subprocess.check_output(
        ["gh", "api", "repos/" + os.environ["GITHUB_REPOSITORY"] + "/" + path, *args],
        text=True,
    )


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


APPROVE = "/approve-spec"
RECEIPT = "### Approved spec · owner command "
STATES = {"planning", "approved", "development", "review", "changes-requested", "ready", "blocked"}


def items(path):
    page = 1
    while True:
        batch = json.loads(api(f"{path}?per_page=100&page={page}"))
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def approval_command(c):
    return (c["user"]["login"] == os.environ["GITHUB_REPOSITORY_OWNER"]
            and c["body"].strip().splitlines()[:1] == [APPROVE]
            and c["created_at"] == c["updated_at"])


def snapshot(event):
    """Use the text at command time, even if the issue is edited later."""
    issue, command = event["issue"], event["comment"]
    require("pull_request" not in issue and approval_command(command),
            "Use /approve-spec on an issue, optionally followed by the spec on a new line.")
    lines = command["body"].strip().splitlines()
    text = "\n".join(lines[1:]).strip() or (issue["body"] or "").strip()
    require(0 < len(text) <= MAX_REQUIREMENTS, "Use a nonempty spec of up to 12000 characters.")
    comment(issue["number"], RECEIPT[4:] + str(command["id"]), text)


def approved_requirements(description):
    numbers = set(LINKED_ISSUE.findall(description or ""))
    require(len(numbers) == 1, "Link exactly one issue in the PR description, e.g. 'Closes #12'.")
    number = numbers.pop()
    issue = json.loads(api(f"issues/{number}"))
    require("pull_request" not in issue, f"#{number} must be an issue.")
    history = list(items(f"issues/{number}/comments"))
    commands = [c for c in history if c["user"]["login"] == os.environ["GITHUB_REPOSITORY_OWNER"]
                and c["body"].strip().splitlines()[:1] == [APPROVE]]
    require(commands, f"Post /approve-spec in #{number} before requesting review.")
    require(approval_command(commands[-1]), "Edited approval. Post a new /approve-spec.")
    command_id = commands[-1]["id"]
    prefix = f"{RECEIPT}{command_id}\n\n"
    receipts = [c for c in history if c["user"]["login"] == BOT and c["body"].startswith(prefix)
                and c["id"] > command_id and c["updated_at"] == c["created_at"]]
    require(len(receipts) == 1, "Missing or ambiguous snapshot. Approve again.")
    receipt = receipts[0]
    spec = receipt["body"][len(prefix):].strip().replace("@\u200b", "@")
    require(0 < len(spec) <= MAX_REQUIREMENTS, "Invalid approved spec length.")
    return {"issue": number, "approval": command_id, "snapshot": receipt["id"], "spec": spec}


def status(number, state):
    """Keep other labels intact. Label changes are independent of model integrations."""
    require(state in STATES, "Unknown status")
    label = "status:" + state
    try:
        labels = json.loads(api(f"issues/{number}"))["labels"]
        if not any(item["name"] == label for item in items("labels")):
            api("labels", "-f", "name=" + label, "-f", "color=1d76db")
        api(f"issues/{number}/labels", "-F", "labels[]=" + label)
        for item in labels:
            old = item["name"]
            if old != label and old in {"status:" + s for s in STATES}:
                api(f"issues/{number}/labels/{old}", "-X", "DELETE")
    except subprocess.CalledProcessError:
        print("::warning::Could not update status labels. Check Issues write access.")


def comment(number, title, text):
    # A snapshot or error must never serve as a command to another integration.
    body = f"### {title}\n\n" + text.replace("@\u200b", "@").replace("@", "@\u200b")
    api(f"issues/{number}/comments", "-f", "body=" + body)


def ready(number, reviewed):
    """The owner confirms the external review. Verify the SHA and CI independently."""
    pr = json.loads(api(f"pulls/{number}"))
    sha = pr["head"]["sha"]
    require(pr["head"]["repo"] and pr["head"]["repo"]["full_name"] == os.environ["GITHUB_REPOSITORY"],
            "Use a same-repository PR.")
    require(sha.startswith(reviewed), "The reviewed commit is stale. Review the current head.")
    baseline = approved_requirements(pr["body"])
    link = f"/issues/{baseline['issue']}#issuecomment-{baseline['snapshot']}"
    require(re.search(re.escape(link) + r"(?!\d)", pr["body"]),
            "Link the latest Approved spec comment in the PR body.")
    runs = json.loads(api(f"actions/workflows/ci.yml/runs?event=pull_request&head_sha={sha}"))
    latest = next((r for r in runs["workflow_runs"] if r["display_title"] == f"CI for {number}"), None)
    require(latest and latest["conclusion"] == "success", "Wait for green CI on this PR head.")
    current = json.loads(api(f"pulls/{number}"))
    require(current["head"]["sha"] == sha and current["body"] == pr["body"],
            "PR changed. Check the latest revision.")
    comment(number, "Owner confirmed review", f"Commit {sha}, issue #{baseline['issue']}, "
            f"snapshot {baseline['snapshot']}.")
    status(number, "ready")


def route(event):
    issue, command = event["issue"], event["comment"]
    require(command["user"]["login"] == os.environ["GITHUB_REPOSITORY_OWNER"], "Owner only.")
    number = issue["number"]
    text = command["body"].strip()
    if text == "/blocked":
        status(number, "blocked")
    elif "pull_request" in issue:
        if text in {"/review", "/changes-requested"}:
            status(number, text[1:])
        else:
            match = re.fullmatch(r"/ready ([0-9a-f]{7,40})", text)
            require(match, "On PRs use /review, /changes-requested or /ready <commit SHA>.")
            ready(number, match.group(1))
    elif text == "/planning":
        status(number, "planning")
    elif text == "/develop":
        approved_requirements(f"Closes #{number}")
        status(number, "development")
    else:
        snapshot(event)
        status(number, "approved")


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    try:
        route(event)
    except (SystemExit, subprocess.CalledProcessError) as error:
        reason = str(error) if isinstance(error, SystemExit) else "GitHub API request failed."
        comment(event["issue"]["number"], "Command stopped", reason)
        raise
