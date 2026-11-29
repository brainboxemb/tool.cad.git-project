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

    def test_dirty_worktree_is_refused_for_start(self):
        with self.assertRaisesRegex(WorkflowError, "local changes"):
            plan_start(POLICY, self.state(dirty=True), 812)

    def test_existing_short_lived_work_is_refused_for_start(self):
        with self.assertRaisesRegex(WorkflowError, "not a permanent branch"):
            plan_start(POLICY, self.state(branch="issue/700"), 812)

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

    def test_save_is_allowed_on_short_lived_branch(self):
        plan = plan_save(
            POLICY,
            self.state(branch="issue/812"),
            message="work: issue 812",
            changed_paths=("build.yml", "src/model.py"),
            unmerged_paths=(),
            commits_ahead_of_base=0,
        )
        self.assertTrue(plan.create_commit)
        self.assertTrue(plan.set_upstream)

    def test_save_refuses_permanent_branch(self):
        with self.assertRaisesRegex(WorkflowError, "short-lived"):
            plan_save(
                POLICY,
                self.state(branch="dev"),
                message="bad",
                changed_paths=("src/model.py",),
                unmerged_paths=(),
                commits_ahead_of_base=0,
            )

    def test_save_refuses_forbidden_path(self):
        with self.assertRaisesRegex(WorkflowError, "forbidden"):
            plan_save(
                POLICY,
                self.state(branch="issue/812"),
                message="bad",
                changed_paths=("build/output.stl",),
                unmerged_paths=(),
                commits_ahead_of_base=0,
            )

    def test_save_refuses_conflicts(self):
        with self.assertRaisesRegex(WorkflowError, "conflicts"):
            plan_save(
                POLICY,
                self.state(branch="issue/812"),
                message="bad",
                changed_paths=("src/model.py",),
                unmerged_paths=("src/model.py",),
                commits_ahead_of_base=0,
            )

    def test_save_refuses_unexpected_upstream(self):
        with self.assertRaisesRegex(WorkflowError, "unexpected upstream"):
            plan_save(
                POLICY,
                self.state(
                    branch="issue/812",
                    upstream="fork/issue/812",
                ),
                message="bad",
                changed_paths=("src/model.py",),
                unmerged_paths=(),
                commits_ahead_of_base=0,
            )

    def test_save_can_retry_push_without_new_changes(self):
        plan = plan_save(
            POLICY,
            self.state(branch="issue/812"),
            message="retry",
            changed_paths=(),
            unmerged_paths=(),
            commits_ahead_of_base=1,
        )
        self.assertFalse(plan.create_commit)
        self.assertTrue(plan.set_upstream)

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
