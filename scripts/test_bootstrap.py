import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

CHECKS = ["check", "OSV-Scanner (PR, only new vulnerabilities)", "Dependency review", "CodeQL",
          "claude-approval"]
STUB = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
mode = os.environ["MODE"]
if args[0] == "auth":
    sys.exit(mode == "logout")
if args[:2] == ["repo", "view"]:
    print("owner/example")
    sys.exit()
assert args[:2] == ["api", "-X"]
method, path = args[2:4]
assert path.startswith("repos/owner/example")
data = json.load(sys.stdin) if "--input" in args else None
with open(os.environ["LOG"], "a") as log:
    print(json.dumps([method, path, data]), file=log)
state = Path(os.environ["LOG"] + ".rules")
if method == "POST" and mode == "invalid":
    sys.exit("gh: Validation Failed (HTTP 422)")
if "/rulesets" in path and mode == "private":
    sys.exit("gh: Upgrade your plan (HTTP 403)")
if method == "PUT" and path.endswith("vulnerability-alerts") and mode.isdigit():
    sys.exit("gh: unavailable (HTTP " + mode + ")")
if path.endswith("example"):
    status = "disabled" if mode == "disabled" else "enabled"
    print(json.dumps({"permissions": {"admin": mode != "member"},
                      "security_and_analysis": {k: {"status": status} for k in
                      ["secret_scanning", "secret_scanning_push_protection"]}}))
elif "/rulesets" in path:
    if method == "GET":
        print(state.read_text() if state.exists() else "[]")
    else:
        state.write_text(json.dumps([dict(data, id=12)]))
elif path.endswith("automated-security-fixes"):
    print('{"enabled":true,"paused":false}')
'''


class Bootstrap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "log"
        gh = self.log.with_name("gh")
        gh.write_text(STUB)
        gh.chmod(0o755)

    def invoke(self, *args, mode="", code=0):
        self.log.write_text("")
        env = dict(os.environ, MODE=mode, LOG=str(self.log),
                   PATH=str(self.log.parent) + os.pathsep + os.environ["PATH"])
        result = subprocess.run(["scripts/bootstrap_repo.sh", *args], env=env,
                                text=True, capture_output=True)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.calls = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.writes = [(m, p, d) for m, p, d in self.calls if m != "GET"]
        return output

    def test_enable_and_verify(self):
        output = self.invoke("--private-vulnerability-reporting")
        self.assertEqual([p.split("/")[-1] for m, p, d in self.writes if m == "PUT"],
                         ["vulnerability-alerts", "automated-security-fixes",
                          "private-vulnerability-reporting"])
        patch = next(d for m, p, d in self.writes if m == "PATCH")
        for key in ["secret_scanning", "secret_scanning_push_protection"]:
            self.assertEqual(patch["security_and_analysis"][key]["status"], "enabled")
            self.assertIn(key, output)
        self.assertEqual({p.split("/")[-1] for m, p, d in self.calls[-3:] if m == "GET"},
                         {"example", "vulnerability-alerts", "automated-security-fixes"})
        self.assertIn("disabled", self.invoke(mode="disabled", code=1))

    def test_rules_and_repeat(self):
        self.invoke()
        method, path, body = self.writes[-1]
        self.assertEqual((method, path), ("POST", "repos/owner/example/rulesets"))
        self.assertEqual(body["name"], "main-protection")
        self.assertEqual(body["conditions"]["ref_name"]["include"], ["~DEFAULT_BRANCH"])
        self.assertEqual((body["target"], body["enforcement"]), ("branch", "active"))
        rules = {r["type"]: r.get("parameters") for r in body["rules"]}
        self.assertEqual(set(rules), {"pull_request", "required_status_checks",
                                     "non_fast_forward", "deletion"})
        self.assertEqual(rules["pull_request"]["required_approving_review_count"], 0)
        checks = rules["required_status_checks"]["required_status_checks"]
        self.assertEqual([c["context"] for c in checks], CHECKS)
        self.assertIn("unchanged/updated", self.invoke("owner/example"))
        self.assertEqual(self.writes[-1], ("PUT", path + "/12", body))

    def test_preview_and_override(self):
        output = self.invoke("--dry-run", "--checks", "check", "--checks", CHECKS[1])
        self.assertFalse(self.writes)
        for word in ["PUT", "PATCH", "POST", CHECKS[1]]:
            self.assertIn(word, output)
        self.assertNotIn("CodeQL", output)

    def test_skips_and_errors(self):
        for status in ("403", "404", "422"):
            self.log.with_suffix(".rules").unlink(missing_ok=True)
            self.assertIn("skipped: unavailable", self.invoke(mode=status))
            self.assertEqual(self.writes[-1][0], "POST")
        for mode, reason in [("member", "admin"), ("logout", "gh auth")]:
            self.assertIn(reason, self.invoke(mode=mode, code=1))
            self.assertFalse(self.writes)
        self.assertIn("500", self.invoke(mode="500", code=1))
        self.assertEqual(len(self.writes), 1)

    def test_unavailable_rulesets_and_invalid_payload(self):
        self.assertIn("skipped: Upgrade", self.invoke(mode="private"))
        self.assertFalse(any("/rulesets" in p for m, p, d in self.writes))
        self.assertIn("Validation Failed", self.invoke(mode="invalid", code=1))
        self.assertEqual(self.calls[-1][0], "POST")

    def test_template(self):
        section = Path("README.md").read_text().split("### One-time setup")[1].split("###")[0]
        for word in ["scripts/bootstrap_repo.sh", "dependabot.yml", "security.yml", "CI"]:
            self.assertIn(word, section)
        self.assertIn("PLACEHOLDER", Path(".github/dependabot.yml").read_text())
        security = Path(".github/workflows/security.yml").read_text()
        self.assertIn("PLACEHOLDER", security)
        for ref in re.findall(r"uses: (\S+)", security):
            self.assertRegex(ref, r"@[0-9a-f]{40}$")
        workflows = "\n".join(p.read_text() for p in Path(".github/workflows").glob("*.yml"))
        # claude-approval is a commit status set by scripts/pipeline.py, not a job name.
        for name in [c for c in CHECKS if c != "claude-approval"]:
            self.assertEqual(workflows.splitlines().count("    name: " + name)
                             + workflows.splitlines().count("  " + name + ":"), 1)
