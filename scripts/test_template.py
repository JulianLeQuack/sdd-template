import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import claude
from template_guard import allowed


class TemplateTests(unittest.TestCase):
    def test_stack_guard(self):
        for name in ["src/app.js", "app.py", "docs/run.sh", "tests/test.py",
                     "scripts/app.py", "package.json", "specs/x/index.html"]:
            self.assertFalse(allowed(name), name)
        for name in ["specs/001/spec.md", "docs/DESIGN.md", "prompts/REVIEW.md"]:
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

    @patch.dict("os.environ", GITHUB_REPOSITORY="me/demo")
    @patch("claude.api")
    def test_review(self, api):
        def pr(sha):
            return json.dumps({"head": {"repo": {"full_name": "me/demo"}, "sha": sha}, "body": "PR"})
        def runs(number=5, result="success"):
            return json.dumps({"workflow_runs": [{"display_title": f"CI for {number}", "conclusion": result}]})
        api.side_effect = [pr("abc"), runs(), "+code", pr("abc")]
        self.assertEqual(claude.review_input(5)[0], "abc")
        self.assertIn("head_sha=abc", api.call_args_list[1].args[0])
        for responses in [[pr("abc"), runs(6)], [pr("abc"), runs(5, "failure")],
                          [pr("abc"), runs(), "+code", pr("xyz")],
                          [pr("abc"), runs(), "+" * 48001]]:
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
