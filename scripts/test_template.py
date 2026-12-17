import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import claude
from template_guard import allowed

ENV = {"GITHUB_REPOSITORY": "me/demo", "GITHUB_REPOSITORY_OWNER": "me"}


def pr(sha="abc", body="Closes #3"):
    return json.dumps({"head": {"repo": {"full_name": "me/demo"}, "sha": sha}, "body": body})


def runs(number=5, result="success"):
    return json.dumps({"workflow_runs": [{"display_title": f"CI for {number}", "conclusion": result}]})


def issue(author="me", **extra):
    return json.dumps({"title": "Budget", "body": "Track expenses", "user": {"login": author}, **extra})


def comments(*items):
    return json.dumps([{"user": {"login": who}, "body": text} for who, text in items])


def file_diff(name, body="+x\n"):
    return f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n{body}"


class TemplateTests(unittest.TestCase):
    def test_stack_guard(self):
        for name in ["src/app.js", "app.py", "docs/run.sh", "tests/test.py", "docs/api.yaml",
                     "scripts/app.py", "package.json", "specs/x/index.html"]:
            self.assertFalse(allowed(name), name)
        for name in ["specs/001/spec.md", "specs/001/contracts/api.yaml",
                     "specs/001/contracts/schema.json", "docs/DESIGN.md", "prompts/REVIEW.md"]:
            self.assertTrue(allowed(name), name)

    def test_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            event = {"issue": {"title": "Budget", "body": "Track expenses"},
                     "comment": {"body": "@claude spec S"}}
            claude.prepare(event, Path(tmp))
            prompt = (Path(tmp) / "request.txt").read_text()
            self.assertIn("Track expenses", prompt)
            self.assertIn('"scope": "S"', prompt)
            event["comment"]["body"] = "@claude implement"
            with self.assertRaises(SystemExit):
                claude.prepare(event, Path(tmp))

    def test_lockfiles_are_left_out(self):
        diff = file_diff("src/app.js") + file_diff("web/package-lock.json", "+lock\n" * 9000)
        kept, lockfiles = claude.split_lockfiles(diff)
        self.assertEqual(kept, file_diff("src/app.js"))
        self.assertEqual(lockfiles, ["web/package-lock.json"])

    @patch.dict("os.environ", ENV)
    @patch("claude.api")
    def test_review(self, api):
        history = comments(("me", "@claude spec S"), ("github-actions[bot]", "### Claude · proposed spec\n\nA1"),
                           ("codex[bot]", "A1 is optional"), ("me", "Approved"))
        big_lock = file_diff("package-lock.json", "+lock\n" * 9000)
        api.side_effect = [pr(), runs(), file_diff("app.js") + big_lock, issue(), history, pr()]
        sha, data = claude.review_input(5)
        self.assertEqual(sha, "abc")
        self.assertIn("head_sha=abc", api.call_args_list[1].args[0])
        self.assertEqual(data["lockfiles_changed_not_shown"], ["package-lock.json"])
        self.assertEqual([h["by"] for h in data["approved_requirements"]["history"]], ["claude", "owner"])

        for responses in [[pr(), runs(6)], [pr(), runs(5, "failure")],
                          [pr(), runs(), "+" * 48001],
                          [pr(body="Implements the budget"), runs(), "+code"],
                          [pr(body="Closes #3, fixes #4"), runs(), "+code"],
                          [pr(), runs(), "+code", issue(author="codex")],
                          [pr(), runs(), "+code", issue(pull_request={})],
                          [pr(), runs(), "+code", issue(), comments(("me", "x" * 12001))],
                          [pr(), runs(), "+code", issue(), "[]", pr("xyz")]]:
            api.side_effect = responses
            with self.assertRaises(SystemExit):
                claude.review_input(5)

    @patch("claude.api")
    def test_comment(self, api):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "answer.txt").write_text("@codex build")
            claude.publish({"issue": {"number": 2}}, folder)
            self.assertNotIn("@codex", api.call_args.args[-1])
            (folder / "head.txt").write_text("abc")
            api.return_value = '{"head":{"sha":"xyz"}}'
            with self.assertRaises(SystemExit):
                claude.publish({"issue": {"number": 2, "pull_request": {}}}, folder)

    @patch.dict("os.environ", GITHUB_SERVER_URL="https://github.com", GITHUB_RUN_ID="9", **ENV)
    @patch("claude.api")
    def test_failure_report(self, api):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            claude.report_failure({"issue": {"number": 2}}, folder)
            self.assertIn("stopped before Claude answered", api.call_args.args[-1])
            (folder / "error.txt").write_text("Wait for green CI on this PR head.")
            claude.report_failure({"issue": {"number": 2}}, folder)
            body = api.call_args.args[-1]
            self.assertIn("Wait for green CI", body)
            self.assertIn("https://github.com/me/demo/actions/runs/9", body)
