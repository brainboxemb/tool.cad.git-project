from pathlib import Path
import unittest

from cad_git.config import WorkPolicy
from cad_git.git import RepoState
from cad_git.workflow import (
    WorkflowError,
    plan_focus,
    plan_start,
)


POLICY = WorkPolicy(
    default_base="dev",
    permanent_branches=("main", "dev", "exp"),
    branch_template="issue/{issue}",
    focus_branch_file="build.yml",
    focus_kind="cad-library-v1",
)


class WorkflowTests(unittest.TestCase):
    def state(self, *, branch="dev", dirty=False):
        return RepoState(
            Path("."),
            branch,
            dirty,
            None,
            None,
            None,
        )

    def test_normal_issue_starts_from_configured_base(self):
        plan = plan_start(
            POLICY,
            self.state(branch="main"),
            812,
        )

        self.assertEqual(plan.base, "dev")
        self.assertEqual(plan.branch, "issue/812")

    def test_dirty_worktree_is_refused_for_start(self):
        with self.assertRaisesRegex(WorkflowError, "local changes"):
            plan_start(POLICY, self.state(dirty=True), 812)

    def test_existing_short_lived_work_is_refused_for_start(self):
        with self.assertRaisesRegex(
            WorkflowError,
            "not a permanent branch",
        ):
            plan_start(
                POLICY,
                self.state(branch="issue/700"),
                812,
            )

    def test_non_positive_issue_is_refused(self):
        with self.assertRaisesRegex(Exception, "positive integer"):
            plan_start(POLICY, self.state(), 0)

    def test_focus_is_allowed_on_short_lived_branch(self):
        plan = plan_focus(
            POLICY,
            self.state(branch="issue/812"),
            focus_file_dirty=False,
        )

        self.assertEqual(plan.path, "build.yml")
        self.assertEqual(plan.kind, "cad-library-v1")

    def test_focus_is_refused_on_permanent_branch(self):
        with self.assertRaisesRegex(WorkflowError, "short-lived"):
            plan_focus(
                POLICY,
                self.state(branch="dev"),
                focus_file_dirty=False,
            )

    def test_focus_refuses_locally_modified_focus_file(self):
        with self.assertRaisesRegex(WorkflowError, "already has local changes"):
            plan_focus(
                POLICY,
                self.state(branch="issue/812"),
                focus_file_dirty=True,
            )


if __name__ == "__main__":
    unittest.main()
