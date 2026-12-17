import json
import unittest
from pathlib import Path
from unittest.mock import patch

import status
from template_guard import allowed

ENV = {"GITHUB_REPOSITORY": "me/demo", "GITHUB_REPOSITORY_OWNER": "me"}


def pr(sha="abcdef1234", body="Closes #3\nhttps://github.com/me/demo/issues/3#issuecomment-102"):
    return json.dumps({"head": {"repo": {"full_name": "me/demo"}, "sha": sha}, "body": body})


def runs(number=5, result="success"):
    return json.dumps({"workflow_runs": [{"display_title": f"CI for {number}", "conclusion": result}]})


def issue(author="me", **extra):
    return json.dumps({"title": "Budget", "body": "Track expenses", "user": {"login": author}, **extra})


def entry(who, text, number):
    return {"user": {"login": who}, "body": text, "id": number, "created_at": 1, "updated_at": 1}


def approved(text="A1"):
    return json.dumps([entry("me", "/approve-spec", 101),
                        entry(status.BOT, status.RECEIPT + "101\n\n" + text, 102)])


class TemplateTests(unittest.TestCase):
    def test_stack_guard(self):
        for name in ["src/app.js", "app.py", "docs/run.sh", "tests/test.py", "docs/api.yaml",
                     "scripts/app.py", "package.json", "specs/x/index.html"]:
            self.assertFalse(allowed(name), name)
        for name in ["specs/001/spec.md", "specs/001/contracts/api.yaml",
                     "specs/001/contracts/schema.json", "docs/DESIGN.md", "prompts/REVIEW.md"]:
            self.assertTrue(allowed(name), name)

    @patch.dict("os.environ", ENV)
    @patch("status.api")
    def test_paginated_approval(self, api):
        earlier = [entry("other", "noise", i) for i in range(100)]
        latest = json.loads(approved())
        api.side_effect = [issue(), json.dumps(earlier), json.dumps(latest)]
        self.assertEqual(status.approved_requirements("Closes #3")["snapshot"], 102)
        self.assertTrue(api.call_args.args[0].endswith("&page=2"))
        for history in [[], [entry("me", "Approved", 9)], [latest[1]],
                        [entry("other", "/approve-spec", 101), latest[1]],
                        [latest[0], dict(latest[1], updated_at=2)],
                        latest + [entry("me", "/approve-spec", 103)]]:
            api.side_effect = [issue(), json.dumps(history)]
            with self.assertRaises(SystemExit):
                status.approved_requirements("Closes #3")

    @patch("status.api")
    def test_status_preserves_other_labels(self, api):
        api.side_effect = ['{"labels":[{"name":"bug"},{"name":"status:review"}]}', "[]", "", "", ""]
        status.status(5, "ready")
        self.assertIn("name=status:ready", api.call_args_list[2].args)
        self.assertIn("labels[]=status:ready", api.call_args_list[3].args)
        self.assertEqual(api.call_args.args, ("issues/5/labels/status:review", "-X", "DELETE"))

    def test_no_model_in_actions(self):
        for workflow in Path(".github/workflows").glob("*.yml"):
            text = workflow.read_text().lower()
            for forbidden in ("secrets.", "anthropic", "openai/", "@claude", "codex exec"):
                self.assertNotIn(forbidden, text)

    @patch.dict("os.environ", ENV)
    @patch("status.status")
    @patch("status.api")
    def test_snapshot(self, api, label):
        event = {"issue": dict(json.loads(issue(author="planner")), number=3),
                 "comment": entry("me", "/approve-spec", 101)}
        status.route(event)
        self.assertIn("owner command 101\n\nTrack expenses", api.call_args.args[-1])
        label.assert_called_with(3, "approved")
        event["comment"]["body"] = "/approve-spec\nA2"
        status.route(event)
        self.assertTrue(api.call_args.args[-1].endswith("A2"))
        event["comment"]["user"]["login"] = "planner"
        with self.assertRaises(SystemExit):
            status.route(event)

    @patch.dict("os.environ", ENV)
    @patch("status.status")
    @patch("status.api")
    def test_handoff(self, api, label):
        event = {"issue": {"number": 3}, "comment": entry("me", "/develop", 103)}
        api.side_effect = [issue(), "[]"]
        with self.assertRaises(SystemExit):
            status.route(event)
        label.assert_not_called()
        api.side_effect = [issue(), approved()]
        status.route(event)
        label.assert_called_once_with(3, "development")

    @patch.dict("os.environ", ENV)
    @patch("status.status")
    @patch("status.api")
    def test_manual_review(self, api, label):
        event = {"issue": {"number": 5, "pull_request": {}},
                 "comment": entry("me", "/ready abcdef1", 103)}
        for responses in [[pr("bad")], [pr(), issue(), "[]"],
                          [pr(body="Closes #3"), issue(), approved()],
                          [pr(), issue(), approved(), runs(6)],
                          [pr(), issue(), approved(), runs(result="failure")],
                          [pr(), issue(), approved(), runs(), pr("changed")]]:
            api.side_effect = responses
            with self.assertRaises(SystemExit):
                status.route(event)
        label.assert_not_called()
        api.side_effect = [pr(), issue(), approved(), runs(), pr(), ""]
        status.route(event)
        self.assertIn("head_sha=abcdef1234", api.call_args_list[-3].args[0])
        label.assert_called_once_with(5, "ready")
        self.assertIn("abcdef1234", api.call_args.args[-1])

    @patch.dict("os.environ", ENV)
    @patch("status.status")
    def test_manual_labels(self, label):
        for command in ["/review", "/changes-requested", "/blocked"]:
            status.route({"issue": {"number": 5, "pull_request": {}},
                          "comment": entry("me", command, 103)})
            label.assert_called_with(5, command[1:])
