from pathlib import Path
import unittest
from unittest.mock import patch

from cad_git.cli import _finish, _pr
from cad_git.config import WorkPolicy
from cad_git.git import RepoState
from cad_git.github import (
    GitHubIssue,
    PullRequest,
    PullRequestCheck,
)
from cad_git.workflow import WorkflowError


POLICY = WorkPolicy(
    default_base="dev",
    permanent_branches=("main", "dev", "exp"),
    branch_template="issue/{issue}",
    remote="origin",
    github_integration_comment="/merge",
)


class StubRepo:
    root = Path(".")

    def __init__(self):
        self._state = RepoState(
            root=self.root,
            branch="issue/42",
            dirty=False,
            upstream="origin/issue/42",
            ahead=0,
            behind=0,
        )

    def state(self):
        return self._state


class FakeGitHub:
    def __init__(self):
        self.prs = ()
        self.created = []
        self.comments = []
        self.detail = None
        self.check_list = ()

    def list_prs(self, branch):
        return self.prs

    def issue(self, number):
        return GitHubIssue(number, "Issue title", "OPEN")

    def create_pr(self, **kwargs):
        self.created.append(kwargs)
        return "https://example/pr/42"

    def pr(self, number):
        return self.detail

    def checks(self, number):
        return self.check_list

    def comment(self, number, body):
        self.comments.append((number, body))


class PrFinishTests(unittest.TestCase):
    def test_pr_creates_from_issue_title(self):
        fake = FakeGitHub()
        with patch("cad_git.cli.GitHubCli", return_value=fake):
            self.assertEqual(_pr(StubRepo(), POLICY), 0)

        self.assertEqual(
            fake.created,
            [
                {
                    "base": "dev",
                    "head": "issue/42",
                    "title": "Issue title",
                    "body": "Closes #42",
                }
            ],
        )

    def test_pr_reuses_open_matching_pr(self):
        fake = FakeGitHub()
        fake.prs = (
            PullRequest(
                42,
                "https://example/pr/42",
                "OPEN",
                "dev",
                "issue/42",
                "MERGEABLE",
            ),
        )
        with patch("cad_git.cli.GitHubCli", return_value=fake):
            self.assertEqual(_pr(StubRepo(), POLICY), 0)
        self.assertEqual(fake.created, [])

    def test_finish_posts_only_integration_comment_for_green_pr(self):
        fake = FakeGitHub()
        pr = PullRequest(
            42,
            "https://example/pr/42",
            "OPEN",
            "dev",
            "issue/42",
            "MERGEABLE",
        )
        fake.prs = (pr,)
        fake.detail = pr
        fake.check_list = (
            PullRequestCheck("ci", "pass", "SUCCESS"),
            PullRequestCheck("build", "skipping", "SKIPPED"),
        )

        with patch("cad_git.cli.GitHubCli", return_value=fake):
            self.assertEqual(_finish(StubRepo(), POLICY), 0)

        self.assertEqual(fake.comments, [(42, "/merge")])

    def test_finish_refuses_pending_checks(self):
        fake = FakeGitHub()
        pr = PullRequest(
            42,
            "https://example/pr/42",
            "OPEN",
            "dev",
            "issue/42",
            "MERGEABLE",
        )
        fake.prs = (pr,)
        fake.detail = pr
        fake.check_list = (
            PullRequestCheck("ci", "pending", "IN_PROGRESS"),
        )

        with patch("cad_git.cli.GitHubCli", return_value=fake):
            with self.assertRaisesRegex(WorkflowError, "not green"):
                _finish(StubRepo(), POLICY)

        self.assertEqual(fake.comments, [])

    def test_finish_does_not_duplicate_merge_comment(self):
        fake = FakeGitHub()
        pr = PullRequest(
            42,
            "https://example/pr/42",
            "OPEN",
            "dev",
            "issue/42",
            "MERGEABLE",
            comments=("/merge",),
        )
        fake.prs = (pr,)
        fake.detail = pr
        fake.check_list = (PullRequestCheck("ci", "pass", "SUCCESS"),)

        with patch("cad_git.cli.GitHubCli", return_value=fake):
            self.assertEqual(_finish(StubRepo(), POLICY), 0)

        self.assertEqual(fake.comments, [])


if __name__ == "__main__":
    unittest.main()
