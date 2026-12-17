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


def entry(who, text, number):
    return {"user": {"login": who}, "body": text, "id": number, "created_at": 1, "updated_at": 1}


def approved(text="A1"):
    return json.dumps([entry("me", "/approve-spec", 101),
                        entry(claude.BOT, claude.RECEIPT + "101\n\n" + text, 102)])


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
        history = approved()
        big_lock = file_diff("package-lock.json", "+lock\n" * 9000)
        api.side_effect = [pr(), runs(), file_diff("app.js") + big_lock, issue(), history, pr()]
        sha, data = claude.review_input(5)
        self.assertEqual(sha, "abc")
        self.assertIn("head_sha=abc", api.call_args_list[1].args[0])
        self.assertEqual(data["lockfiles_changed_not_shown"], ["package-lock.json"])
        self.assertEqual(data["approved_requirements"]["spec"], "A1")
        self.assertIn("ARCHITECTURE", data["project_context"])

        for responses in [[pr(), runs(6)], [pr(), runs(5, "failure")],
                          [pr(), runs(), "+" * 48001],
                          [pr(body="Implements the budget"), runs(), "+code"],
                          [pr(body="Closes #3, fixes #4"), runs(), "+code"],
                          [pr(), runs(), "+code", issue(author="codex")],
                          [pr(), runs(), "+code", issue(pull_request={})],
                          [pr(), runs(), "+code", issue(), approved("x" * 12001)],
                          [pr(), runs(), "+code", issue(), approved(), pr("xyz")]]:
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
    @patch("claude.status")
    def test_failure_report(self, status, api):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            claude.report_failure({"issue": {"number": 2}}, folder)
            self.assertIn("command did not complete", api.call_args.args[-1])
            (folder / "error.txt").write_text("Wait for green CI on this PR head.")
            claude.report_failure({"issue": {"number": 2}}, folder)
            body = api.call_args.args[-1]
            self.assertIn("Wait for green CI", body)
            self.assertIn("https://github.com/me/demo/actions/runs/9", body)

    @patch.dict("os.environ", ENV)
    @patch("claude.api")
    def test_paginated_approval(self, api):
        earlier = [entry("other", "noise", i) for i in range(100)]
        latest = json.loads(approved())
        api.side_effect = [issue(), json.dumps(earlier), json.dumps(latest)]
        self.assertEqual(claude.approved_requirements("Closes #3")["snapshot"], 102)
        self.assertTrue(api.call_args.args[0].endswith("&page=2"))
        for history in [[], [entry("me", "Approved", 9)], [latest[1]],
                        [entry("other", "/approve-spec", 101), latest[1]],
                        [latest[0], dict(latest[1], updated_at=2)],
                        latest + [entry("me", "/approve-spec", 103)]]:
            api.side_effect = [issue(), json.dumps(history)]
            with self.assertRaises(SystemExit):
                claude.approved_requirements("Closes #3")

    @patch.dict("os.environ", ENV)
    @patch("claude.status")
    @patch("claude.api")
    def test_approval_no_model(self, api, status):
        event = {"issue": dict(json.loads(issue()), number=3),
                 "comment": entry("me", "/approve-spec", 7)}
        proposal = entry(claude.BOT, "### Claude · proposed spec\n\nA2", 6)
        for history, expected in [([], "Track expenses"), ([proposal], "A2")]:
            api.side_effect = [json.dumps(history), ""]
            claude.route(event, None)
            self.assertTrue(api.call_args.args[-1].endswith(expected))
            status.assert_called_with(3, "approved")
        event["comment"]["body"] = "/approve-spec\nA3"
        api.side_effect = [""]
        claude.route(event, None)
        self.assertTrue(api.call_args.args[-1].endswith("A3"))

    @patch("claude.api")
    def test_status_preserves_other_labels(self, api):
        api.side_effect = ['{"labels":[{"name":"bug"},{"name":"status:review"}]}', "[]", "", "", ""]
        claude.status(5, "ready")
        self.assertIn("name=status:ready", api.call_args_list[2].args)
        self.assertIn("labels[]=status:ready", api.call_args_list[3].args)
        self.assertEqual(api.call_args.args, ("issues/5/labels/status:review", "-X", "DELETE"))

    @patch.dict("os.environ", ENV)
    @patch("claude.api")
    def test_review_changed_approval(self, api):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "answer.txt").write_text("PASS")
            (folder / "head.txt").write_text("abc")
            (folder / "approval.json").write_text('{"snapshot": 100}')
            api.side_effect = [pr(), issue(), approved()]
            with self.assertRaisesRegex(SystemExit, "Approval changed"):
                claude.publish({"issue": {"number": 5, "pull_request": {}}}, folder)

    def test_bounded_context(self):
        with patch.object(Path, "read_text", return_value="start" + "x" * 3000 + "end"):
            context = claude.project_context()
        self.assertTrue(context["ARCHITECTURE"].startswith("start"))
        self.assertTrue(context["DECISIONS"].endswith("end"))
        for text in context.values():
            self.assertLess(len(text), 1520)
            self.assertIn("[truncated]", text)

    @patch.dict("os.environ", ENV)
    @patch("claude.status")
    @patch("claude.api")
    def test_review_labels(self, api, status):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "head.txt").write_text("abc")
            (folder / "approval.json").write_text(json.dumps({
                "issue": "3", "approval": 101, "snapshot": 102, "spec": "A1",
            }))
            for verdict, label in [("PASS", "ready"), ("PASS maybe", "blocked"),
                                   ("BLOCKED", "changes-requested"), ("NEEDS CONTEXT", "blocked")]:
                (folder / "answer.txt").write_text(verdict + "\nDetails")
                api.side_effect = [pr(), issue(), approved(), ""]
                claude.publish({"issue": {"number": 5, "pull_request": {}}}, folder)
                status.assert_called_with(5, label)
                self.assertIn("review of abc", api.call_args.args[-1])
