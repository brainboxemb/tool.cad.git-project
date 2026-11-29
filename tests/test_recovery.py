from pathlib import Path
import unittest

from cad_git.config import WorkPolicy
from cad_git.git import RepoState
from cad_git.workflow import (
    WorkflowError,
    plan_recover_issue,
    plan_recover_sync,
)


POLICY = WorkPolicy(
    default_base="dev",
    permanent_branches=("main", "dev", "exp"),
    branch_template="issue/{issue}",
    remote="origin",
)


class RecoveryPlanTests(unittest.TestCase):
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

    def test_dirty_permanent_work_can_move_to_issue(self):
        plan = plan_recover_issue(
            POLICY,
            self.state(branch="main", dirty=True),
            issue=42,
            unmerged_paths=(),
        )
        self.assertEqual(plan.source_branch, "main")
        self.assertEqual(plan.base, "dev")
        self.assertEqual(plan.branch, "issue/42")

    def test_recover_issue_refuses_short_lived_branch(self):
        with self.assertRaisesRegex(WorkflowError, "permanent branch"):
            plan_recover_issue(
                POLICY,
                self.state(branch="issue/1", dirty=True),
                issue=42,
                unmerged_paths=(),
            )

    def test_recover_issue_refuses_conflict(self):
        with self.assertRaisesRegex(WorkflowError, "conflicts"):
            plan_recover_issue(
                POLICY,
                self.state(branch="dev", dirty=True),
                issue=42,
                unmerged_paths=("file.txt",),
            )

    def test_behind_only_branch_fast_forwards(self):
        plan = plan_recover_sync(
            POLICY,
            self.state(
                branch="issue/42",
                upstream="origin/issue/42",
                ahead=0,
                behind=2,
            ),
        )
        self.assertEqual(plan.action, "fast-forward")

    def test_diverged_branch_is_refused(self):
        with self.assertRaisesRegex(WorkflowError, "diverged"):
            plan_recover_sync(
                POLICY,
                self.state(
                    branch="issue/42",
                    upstream="origin/issue/42",
                    ahead=1,
                    behind=1,
                ),
            )

    def test_ahead_work_branch_points_to_save(self):
        with self.assertRaisesRegex(WorkflowError, "cad-git save"):
            plan_recover_sync(
                POLICY,
                self.state(
                    branch="issue/42",
                    upstream="origin/issue/42",
                    ahead=1,
                    behind=0,
                ),
            )


if __name__ == "__main__":
    unittest.main()
