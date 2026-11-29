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


@dataclass(frozen=True)
class SavePlan:
    branch: str
    remote: str
    message: str
    changed_paths: tuple[str, ...]
    create_commit: bool
    set_upstream: bool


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


def plan_save(
    policy: WorkPolicy,
    state: RepoState,
    *,
    message: str,
    changed_paths: tuple[str, ...],
    unmerged_paths: tuple[str, ...],
    commits_ahead_of_base: int,
) -> SavePlan:
    if state.branch in policy.permanent_branches:
        raise WorkflowError(
            "save is only allowed on a short-lived work branch"
        )
    message = message.strip()
    if not message:
        raise WorkflowError("save requires a non-empty commit message")
    if unmerged_paths:
        raise WorkflowError(
            "unresolved merge conflicts: " + ", ".join(unmerged_paths)
        )

    forbidden = tuple(
        path
        for path in changed_paths
        if any(
            _matches_prefix(path, prefix)
            for prefix in policy.save_forbidden_prefixes
        )
    )
    if forbidden:
        raise WorkflowError(
            "refusing forbidden path(s): " + ", ".join(forbidden)
        )

    expected_upstream = f"{policy.remote}/{state.branch}"
    if state.upstream is not None and state.upstream != expected_upstream:
        raise WorkflowError(
            f"unexpected upstream {state.upstream!r}; expected "
            f"{expected_upstream!r}"
        )

    create_commit = bool(changed_paths)
    if not create_commit and commits_ahead_of_base <= 0:
        raise WorkflowError("no local changes or unpublished commits to save")

    return SavePlan(
        branch=state.branch,
        remote=policy.remote,
        message=message,
        changed_paths=changed_paths,
        create_commit=create_commit,
        set_upstream=state.upstream is None,
    )


def _matches_prefix(path: str, prefix: str) -> bool:
    normalized = path.replace("\\", "/")
    target = prefix.rstrip("/")
    return normalized == target or normalized.startswith(target + "/")
