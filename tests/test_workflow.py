from pathlib import Path
import unittest

from cad_git.config import WorkPolicy
from cad_git.git import RepoState
from cad_git.workflow import (
    WorkflowError,
    plan_focus,
    plan_github_handoff,
    plan_save,
    plan_start,
)


POLICY = WorkPolicy(
    default_base="dev",
    permanent_branches=("main", "dev", "exp"),
    branch_template="issue/{issue}",
    focus_branch_file="build.yml",
    focus_kind="cad-library-v1",
    save_forbidden_prefixes=("build/", ".cache/"),
    github_integration_comment="/merge",
)


class WorkflowTests(unittest.TestCase):
    def state(
        self,
        *,
        branch="dev",
        dirty=False,
        upstream=None,
        ahead=None,
        behind=None,
    ):
        return RepoState(
            Path("."),
            branch,
            dirty,
            upstream,
            ahead,
            behind,
        )

    def test_normal_issue_starts_from_configured_base(self):
        plan = plan_start(POLICY, self.state(branch="main"), 812)
        self.assertEqual(plan.base, "dev")
        self.assertEqual(plan.branch, "issue/812")

    def test_focus_is_allowed_on_short_lived_branch(self):
        plan = plan_focus(
            POLICY,
            self.state(branch="issue/812"),
            focus_file_dirty=False,
        )
        self.assertEqual(plan.path, "build.yml")

    def test_save_is_allowed_on_short_lived_branch(self):
        plan = plan_save(
            POLICY,
            self.state(branch="issue/812"),
            message="work: issue 812",
            changed_paths=("build.yml",),
            unmerged_paths=(),
            commits_ahead_of_base=0,
        )
        self.assertTrue(plan.create_commit)

    def test_github_handoff_requires_clean_pushed_branch(self):
        plan = plan_github_handoff(
            POLICY,
            self.state(
                branch="issue/812",
                upstream="origin/issue/812",
                ahead=0,
                behind=0,
            ),
        )
        self.assertEqual(plan.issue, 812)
        self.assertEqual(plan.base, "dev")

    def test_github_handoff_refuses_dirty_work(self):
        with self.assertRaisesRegex(WorkflowError, "save the work"):
            plan_github_handoff(
                POLICY,
                self.state(
                    branch="issue/812",
                    dirty=True,
                    upstream="origin/issue/812",
                    ahead=0,
                    behind=0,
                ),
            )

    def test_github_handoff_refuses_unpushed_work(self):
        with self.assertRaisesRegex(WorkflowError, "not synchronized"):
            plan_github_handoff(
                POLICY,
                self.state(
                    branch="issue/812",
                    upstream="origin/issue/812",
                    ahead=1,
                    behind=0,
                ),
            )

    def test_github_handoff_refuses_wrong_upstream(self):
        with self.assertRaisesRegex(WorkflowError, "must be pushed"):
            plan_github_handoff(
                POLICY,
                self.state(
                    branch="issue/812",
                    upstream="fork/issue/812",
                    ahead=0,
                    behind=0,
                ),
            )

    def test_github_handoff_refuses_non_issue_branch(self):
        with self.assertRaisesRegex(WorkflowError, "issue template"):
            plan_github_handoff(
                POLICY,
                self.state(
                    branch="feature/manual",
                    upstream="origin/feature/manual",
                    ahead=0,
                    behind=0,
                ),
            )


if __name__ == "__main__":
    unittest.main()
