from pathlib import Path
import unittest

from cad_git.config import WorkPolicy
from cad_git.git import RepoState
from cad_git.workflow import WorkflowError, plan_start


POLICY = WorkPolicy(
    default_base="dev",
    permanent_branches=("main", "dev", "exp"),
    branch_template="issue/{issue}",
)


class StartPlanTests(unittest.TestCase):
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

    def test_dirty_worktree_is_refused(self):
        with self.assertRaisesRegex(WorkflowError, "local changes"):
            plan_start(POLICY, self.state(dirty=True), 812)

    def test_existing_short_lived_work_is_refused(self):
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


if __name__ == "__main__":
    unittest.main()
