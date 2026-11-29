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


@dataclass(frozen=True)
class FocusPlan:
    branch: str
    path: str
    kind: str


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


def plan_focus(
    policy: WorkPolicy,
    state: RepoState,
    *,
    focus_file_dirty: bool,
) -> FocusPlan:
    if state.branch in policy.permanent_branches:
        raise WorkflowError(
            "focused build selection is only allowed on a short-lived "
            "work branch"
        )
    if not policy.focus_branch_file:
        raise WorkflowError("consumer does not configure a focus file")
    if not policy.focus_kind:
        raise WorkflowError("consumer does not configure a focus kind")
    if focus_file_dirty:
        raise WorkflowError(
            f"{policy.focus_branch_file} already has local changes; "
            "review or preserve them before replacing focus"
        )
    if policy.focus_kind != "cad-library-v1":
        raise WorkflowError(
            f"unsupported focus kind: {policy.focus_kind}"
        )
    return FocusPlan(
        branch=state.branch,
        path=policy.focus_branch_file,
        kind=policy.focus_kind,
    )
