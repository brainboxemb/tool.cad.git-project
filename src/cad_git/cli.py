from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .config import ConfigError, load_policy
from .git import GitError, GitRepo
from .workflow import WorkflowError, plan_start


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cad-git",
        description="Safe local Git workflow for SolidCraft/CAD repositories",
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="repository path (default: current directory)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="show repository work state")
    start = sub.add_parser("start", help="start normal issue work")
    start.add_argument("issue", type=int, help="GitHub issue number")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        repo = GitRepo.discover(Path(args.repo))
        policy = load_policy(repo.root)
        if args.command == "status":
            return _status(repo, policy)
        if args.command == "start":
            return _start(repo, policy, args.issue)
        raise AssertionError(args.command)
    except (ConfigError, GitError, WorkflowError) as exc:
        print(f"cad-git: {exc}", file=sys.stderr)
        return 2


def _status(repo: GitRepo, policy) -> int:
    state = repo.state()
    print(f"Repository: {state.root}")
    print(f"Branch: {state.branch}")
    print(f"Worktree: {'dirty' if state.dirty else 'clean'}")
    print(f"Default work base: {policy.default_base}")
    print(
        "Permanent branch: "
        f"{'yes' if state.branch in policy.permanent_branches else 'no'}"
    )
    if state.upstream:
        print(
            f"Upstream: {state.upstream} "
            f"(ahead {state.ahead}, behind {state.behind})"
        )
    else:
        print("Upstream: none")

    focus = repo.focus_branch(policy.focus_branch_file)
    if policy.focus_branch_file:
        if focus is None:
            print(
                f"Focus: {policy.focus_branch_file} "
                "has no readable branch marker"
            )
        elif focus == state.branch:
            print(
                f"Focus: {policy.focus_branch_file} targets this branch"
            )
        else:
            print(
                f"Focus: {policy.focus_branch_file} targets {focus}; "
                "focused selection is inactive here"
            )

    if state.dirty:
        print("Next: preserve the local changes before switching work")
    elif state.branch in policy.permanent_branches:
        print("Next: cad-git start <issue>")
    else:
        print(
            "Next: continue this issue work; save/pr commands follow "
            "in the next tool slice"
        )
    return 0


def _start(repo: GitRepo, policy, issue: int) -> int:
    state = repo.state()
    plan = plan_start(policy, state, issue)

    if repo.branch_exists_local(plan.branch):
        raise WorkflowError(
            f"local branch {plan.branch!r} already exists"
        )
    if repo.branch_exists_remote(plan.remote, plan.branch):
        raise WorkflowError(
            f"remote branch {plan.remote}/{plan.branch} already exists"
        )

    repo.update_base_and_create_branch(
        plan.remote,
        plan.base,
        plan.branch,
    )

    print(f"Issue: #{plan.issue}")
    print(f"Base: {plan.base}")
    print(f"Work branch: {plan.branch}")
    print("Created branch and switched to it.")

    focus = repo.focus_branch(policy.focus_branch_file)
    if policy.focus_branch_file and focus != plan.branch:
        target = focus if focus is not None else "no branch"
        print(
            f"Focus note: {policy.focus_branch_file} currently targets "
            f"{target}; leave it inactive until the correct focused "
            "selection is set for this issue."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
