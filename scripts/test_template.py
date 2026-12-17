import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pipeline
from template_guard import allowed

ENV = {"GITHUB_REPOSITORY": "me/demo", "GITHUB_REPOSITORY_OWNER": "me",
       "GITHUB_SERVER_URL": "https://github.com", "GITHUB_RUN_ID": "1"}


def pr(body="Closes #3", author="me", sha="abc", repo="me/demo"):
    return {"number": 5, "body": body, "user": {"login": author},
            "head": {"sha": sha, "repo": {"full_name": repo}}}


class FakeGitHub:
    """Answers pipeline.api() by path and records statuses and comments."""

    def __init__(self, **overrides):
        self.pr = pr()
        self.ci = "success"
        self.files = ["src/app.js"]
        self.commits = ["me"]
        self.issue = {"title": "Budget", "body": "A1 Track expenses", "user": {"login": "me"}}
        self.comments = []
        self.diff = "diff --git a/src/app.js b/src/app.js\n+code\n"
        self.statuses, self.posted = [], []
        self.__dict__.update(overrides)

    def __call__(self, path, *args):
        if path.startswith("statuses/"):
            self.statuses.append((path.split("/")[1], args[1].removeprefix("state=")))
            return "{}"
        if path == "issues/5/comments":
            self.posted.append(args[1])
            return "{}"
        if "diff" in " ".join(args):
            return self.diff
        if path.startswith("actions/"):
            return json.dumps({"workflow_runs": [{"conclusion": self.ci}]})
        if path.startswith("pulls/5/files"):
            return json.dumps([{"filename": f} for f in self.files])
        if path.startswith("pulls/5/commits"):
            return json.dumps([{"author": {"login": a}} for a in self.commits])
        if path.startswith("issues/5/comments?"):
            return json.dumps(self.comments)
        if path == "issues/3":
            return json.dumps(self.issue)
        if path == "pulls/5":
            return json.dumps(self.pr)
        if path == "commits/abc/pulls":
            return json.dumps([dict(self.pr, state="open")])
        raise AssertionError(path)


@patch.dict("os.environ", ENV)
class ReviewGate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def prepare(self, github, event=None):
        with patch("pipeline.api", github):
            return pipeline.prepare(event or {"workflow_run": {"head_sha": "abc"}}, self.folder)

    def assert_stops(self, state, **overrides):
        github = FakeGitHub(**overrides)
        self.assertFalse(self.prepare(github))
        self.assertEqual(github.statuses, [("abc", state)])
        self.assertFalse((self.folder / "request.txt").exists())

    def test_ready_for_review(self):
        github = FakeGitHub()
        self.assertTrue(self.prepare(github))
        self.assertIn("A1 Track expenses", (self.folder / "request.txt").read_text())
        self.assertEqual(github.statuses, [("abc", "pending")])

    def test_waits_for_ci(self):
        self.assert_stops("pending", ci="failure")

    def test_waits_for_implementation(self):
        self.assert_stops("pending", files=["specs/issue-3/spec.md"])

    def test_needs_exactly_one_issue(self):
        self.assert_stops("failure", pr=pr(body="no link"))
        self.assert_stops("failure", pr=pr(body="Closes #3, fixes #4"))

    def test_issue_must_be_from_owner(self):
        self.assert_stops("failure", issue={"title": "x", "body": "y", "user": {"login": "stranger"}})

    def test_review_limit_and_manual_override(self):
        old = [{"user": {"login": pipeline.BOT}, "body": pipeline.REVIEW_TITLE + str(i)}
               for i in range(pipeline.MAX_REVIEWS)]
        self.assert_stops("failure", comments=old)
        self.assertTrue(self.prepare(FakeGitHub(comments=old), {"inputs": {"pr": "5"}}))

    def test_diff_limit_excludes_lockfiles(self):
        lock = "diff --git a/package-lock.json b/package-lock.json\n" + "+lock\n" * 20000
        github = FakeGitHub()
        github.diff += lock
        self.assertTrue(self.prepare(github))
        (self.folder / "request.txt").unlink()
        self.assert_stops("failure", diff="+" * (pipeline.MAX_DIFF + 1))

    def test_dependabot(self):
        bot = pr(author=pipeline.DEPENDABOT)
        self.assert_stops("success", pr=bot, commits=[pipeline.DEPENDABOT])
        github = FakeGitHub(pr=pr(body="", author=pipeline.DEPENDABOT),
                            commits=[pipeline.DEPENDABOT, "someone"])
        self.assertFalse(self.prepare(github))
        self.assertEqual(github.statuses, [("abc", "failure")])

    def test_forks_get_nothing(self):
        github = FakeGitHub(pr=pr(repo="evil/demo"))
        self.assertFalse(self.prepare(github))
        self.assertEqual(github.statuses, [])

    def publish(self, answer, head="abc"):
        (self.folder / "pr.json").write_text('{"number": 5, "sha": "abc"}')
        (self.folder / "answer.txt").write_text(answer)
        github = FakeGitHub(pr=pr(sha=head))
        with patch("pipeline.api", github):
            pipeline.publish(self.folder)
        return github

    def test_only_pass_approves(self):
        self.assertEqual(self.publish("PASS\nLooks right").statuses, [("abc", "success")])
        for answer in ["BLOCKED\nPASS is not justified", "NEEDS CONTEXT\nMissing tests"]:
            self.assertEqual(self.publish(answer).statuses, [("abc", "failure")])
        for answer in ["", "PASSABLE", "I would say PASS", "Looks good.\nPASS"]:
            with self.assertRaises(SystemExit):
                self.publish(answer)

    def test_stale_review_sets_nothing(self):
        github = self.publish("PASS", head="newer")
        self.assertEqual((github.statuses, github.posted), ([], []))


@patch.dict("os.environ", ENV)
class Start(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        previous = os.getcwd()
        os.chdir(tmp.name)
        self.addCleanup(os.chdir, previous)
        self.event = {"repository": {"default_branch": "main"},
                      "issue": {"number": 7, "title": "Budget", "body": "A1 Track",
                                "user": {"login": "me"}}}

    @patch("pipeline.git")
    @patch("pipeline.api", side_effect=["[]", '{"number": 8}', "{}"])
    def test_opens_labelled_pr(self, api, git):
        pipeline.start(self.event)
        self.assertIn("A1 Track", Path("specs/issue-7/spec.md").read_text())
        self.assertIn("head=feature/issue-7", api.call_args_list[1].args)
        self.assertEqual(api.call_args.args, ("issues/8/labels", "-f", "labels[]=codex"))

    @patch("pipeline.git")
    @patch("pipeline.api", return_value='[{"number": 8}]')
    def test_is_idempotent(self, api, git):
        pipeline.start(self.event)
        git.assert_not_called()

    @patch("pipeline.git")
    @patch("pipeline.api", side_effect=["[]", "{}"])
    def test_empty_issue(self, api, git):
        self.event["issue"]["body"] = None
        pipeline.start(self.event)
        git.assert_not_called()

    def test_stranger(self):
        self.event["issue"]["user"]["login"] = "stranger"
        with self.assertRaises(SystemExit):
            pipeline.start(self.event)


class Repository(unittest.TestCase):
    def test_stack_guard(self):
        for name in ["src/app.js", "app.py", "docs/run.sh", "tests/test.py", "docs/api.yaml",
                     "scripts/app.py", "package.json", "specs/x/index.html"]:
            self.assertFalse(allowed(name), name)
        for name in ["specs/001/spec.md", "specs/001/contracts/api.yaml", "scripts/pipeline.py",
                     ".github/workflows/start.yml", ".github/workflows/claude-review.yml"]:
            self.assertTrue(allowed(name), name)

    def test_token_is_only_available_to_the_review_workflow(self):
        for workflow in Path(".github/workflows").glob("*.yml"):
            secrets = set(re.findall(r"secrets\.(\w+)", workflow.read_text()))
            expected = {"CLAUDE_CODE_OAUTH_TOKEN"} if workflow.name == "claude-review.yml" else set()
            self.assertEqual(secrets, expected, workflow.name)


if __name__ == "__main__":
    unittest.main()
