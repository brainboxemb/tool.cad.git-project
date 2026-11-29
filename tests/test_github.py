from pathlib import Path
import json
import subprocess
import unittest
from unittest.mock import patch

from cad_git.github import GitHubCli, GitHubError


class GitHubCliTests(unittest.TestCase):
    def setUp(self):
        self.github = GitHubCli(Path("."))

    @patch("cad_git.github.subprocess.run")
    def test_list_prs_uses_head_and_json(self, run):
        run.return_value = subprocess.CompletedProcess(
            [],
            0,
            json.dumps(
                [
                    {
                        "number": 12,
                        "url": "https://example/pr/12",
                        "state": "OPEN",
                        "baseRefName": "dev",
                        "headRefName": "issue/12",
                        "mergeable": "MERGEABLE",
                    }
                ]
            ),
            "",
        )

        prs = self.github.list_prs("issue/12")

        self.assertEqual(prs[0].number, 12)
        command = run.call_args.args[0]
        self.assertEqual(command[:3], ["gh", "pr", "list"])
        self.assertIn("--head", command)
        self.assertIn("issue/12", command)

    @patch("cad_git.github.subprocess.run")
    def test_checks_parse_pending_exit_code(self, run):
        run.return_value = subprocess.CompletedProcess(
            [],
            8,
            json.dumps(
                [
                    {
                        "name": "ci",
                        "bucket": "pending",
                        "state": "IN_PROGRESS",
                        "workflow": "CI",
                    }
                ]
            ),
            "",
        )

        checks = self.github.checks(12)

        self.assertEqual(checks[0].bucket, "pending")

    @patch("cad_git.github.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_gh_has_clear_error(self, run):
        with self.assertRaisesRegex(GitHubError, "gh auth login"):
            self.github.list_prs("issue/12")


if __name__ == "__main__":
    unittest.main()
