from __future__ import annotations

from dataclasses import dataclass

from .config import WorkPolicy
from .git import RepoState


class WorkflowError(RuntimeError):
    pass


@dataclass(frozen=True)
class StartPlan:
    issue: int
    base: str
    branch: str
    remote: str


def plan_start(
    policy: WorkPolicy,
    state: RepoState,
    issue: int,
) -> StartPlan:
    if state.dirty:
        raise WorkflowError(
            "working tree has local changes; preserve or commit them "
            "before starting another issue"
        )
    if state.branch not in policy.permanent_branches:
        raise WorkflowError(
            f"current branch {state.branch!r} is not a permanent branch; "
            "finish or preserve that work first"
        )

    branch = policy.branch_for_issue(issue)
    if branch in policy.permanent_branches:
        raise WorkflowError(
            "configured issue branch collides with a permanent branch"
        )

    return StartPlan(
        issue=issue,
        base=policy.default_base,
        branch=branch,
        remote=policy.remote,
    )
