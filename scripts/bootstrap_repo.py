"""Configure one repository using the authenticated GitHub CLI."""
import argparse
import json
import re
import subprocess
import sys

CHECKS = ["check", "OSV-Scanner (PR, only new vulnerabilities)", "Dependency review", "CodeQL",
          "claude-approval"]
SCANNING = ["secret_scanning", "secret_scanning_push_protection"]
NAME = "main-protection"


def ruleset(checks):
    return {
        "name": NAME, "target": "branch", "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "rules": [
            {"type": "pull_request", "parameters": {
                "required_approving_review_count": 0,
                "dismiss_stale_reviews_on_push": False,
                "require_code_owner_review": False,
                "require_last_push_approval": False,
                "required_review_thread_resolution": False,
            }},
            {"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": True,
                "required_status_checks": [{"context": name} for name in checks],
            }},
            {"type": "non_fast_forward"}, {"type": "deletion"},
        ],
    }


def gh(*args, data=None):
    return subprocess.run(["gh", *args], input=data, text=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--private-vulnerability-reporting", action="store_true")
    parser.add_argument("--checks", action="append", help="Repeat once per required check")
    args = parser.parse_args()
    checks = [name.strip() for name in args.checks or CHECKS]
    if not all(checks) or len(set(checks)) != len(checks):
        raise ValueError("Check names must be nonempty and unique")
    if gh("auth", "status").returncode:
        raise RuntimeError("GitHub authentication failed. Run gh auth login")
    repo = args.repo
    if repo is None:
        view = gh("repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner")
        if view.returncode:
            raise RuntimeError("gh repo view failed. Specify owner/repo")
        repo = view.stdout.strip()
    if not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo) or repo.split("/")[1] in (".", ".."):
        raise ValueError("Expected owner/repo")
    base = "repos/" + repo

    def api(method, suffix="", payload=None, *, optional=False):
        path = base + suffix
        data = json.dumps(payload) if payload is not None else None
        if args.dry_run and method != "GET":
            print(method, path, data or "")
            return {}
        result = gh("api", "-X", method, path, *(["--input", "-"] if data else []), data=data)
        if result.returncode:
            error = result.stderr.strip().removeprefix("gh: ")
            unavailable = re.search(r"\(HTTP (403|404|422)\)", error)
            if optional and unavailable and not re.search(
                r"rate limit|resource not accessible|permission denied|bad credentials|validation failed|invalid request|invalid input", error, re.I
            ):
                print(f"{method} {path} skipped: {error}")
                return None
            raise RuntimeError(f"{method} {path} failed: {error}")
        return json.loads(result.stdout) if result.stdout.strip() else {}

    if api("GET").get("permissions", {}).get("admin") is not True:
        raise RuntimeError(f"Repository admin access required for {repo}")

    page = 1
    while True:
        entries = api("GET", f"/rulesets?includes_parents=false&per_page=100&page={page}",
                      optional=True)
        if entries is None:
            break
        existing = next((r for r in entries if r["name"] == NAME), None)
        if existing or len(entries) < 100:
            break
        page += 1

    alerts = "/vulnerability-alerts"
    fixes = "/automated-security-fixes"
    features = [alerts, fixes]
    if args.private_vulnerability_reporting:
        features.append("/private-vulnerability-reporting")
    enabled = [path for path in features if api("PUT", path, optional=True) is not None]
    scanning = api("PATCH", payload={"security_and_analysis": {
        key: {"status": "enabled"} for key in SCANNING
    }}, optional=True)
    if entries is not None:
        if existing:
            saved = api("PUT", f"/rulesets/{int(existing['id'])}", ruleset(checks), optional=True)
            action = "unchanged/updated"
        else:
            saved = api("POST", "/rulesets", ruleset(checks), optional=True)
            action = "created"
        if saved is not None and not args.dry_run:
            print(NAME, action)
    if args.dry_run:
        return

    print(f"Verification for {repo}")
    for path in (alerts, fixes):
        if path not in enabled:
            continue
        state = api("GET", path, optional=True)
        if state is None:
            continue
        # The alerts endpoint returns 204 on success.
        if path == fixes and (state.get("enabled") is not True or state.get("paused")):
            raise RuntimeError(f"{path} disabled or paused")
        print(path[1:], "enabled")
    if scanning is not None:
        security = api("GET").get("security_and_analysis") or {}
        for key in SCANNING:
            status = security.get(key, {}).get("status", "unknown")
            print(key, status)
            if status != "enabled":
                raise RuntimeError(f"Could not verify {key}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Bootstrap failed (requires gh and repository admin access): {error}")
