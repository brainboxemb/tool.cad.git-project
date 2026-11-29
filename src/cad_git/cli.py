from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .config import ConfigError, load_policy
from .focus import (
    FocusSelection,
    render_cad_library_v1,
    validate_cad_library_selection,
)
from .git import GitError, GitRepo
from .workflow import (
    WorkflowError,
    plan_focus,
    plan_save,
    plan_start,
)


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

    focus = sub.add_parser(
        "focus",
        help="write safe branch-local CAD build selection",
    )
    focus.add_argument(
        "--module",
        action="append",
        default=[],
        help="select module id (repeatable)",
    )
    focus.add_argument(
        "--library",
        action="store_true",
        help="select the library owner",
    )
    focus.add_argument(
        "--library-test",
        action="append",
        default=[],
        help="select path below cadlib/tests (repeatable)",
    )
    focus.add_argument(
        "--model",
        action="append",
        default=[],
        help="select model owner id (repeatable)",
    )
    focus.add_argument(
        "--api-probe",
        action="append",
        default=[],
        help="select API probe id (repeatable)",
    )

    save = sub.add_parser(
        "save",
        help="commit and normally push current short-lived work",
    )
    save.add_argument("message", help="commit message")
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
        if args.command == "focus":
            return _focus(repo, policy, args)
        if args.command == "save":
            return _save(repo, policy, args.message)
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

    if state.branch in policy.permanent_branches:
        if state.dirty:
            print(
                "Next: preserve the local changes before starting "
                "or switching work"
            )
        else:
            print("Next: cad-git start <issue>")
    else:
        if state.dirty:
            print("Next: continue work or cad-git save <message>")
        elif state.ahead and state.ahead > 0:
            print("Next: cad-git save <message> to retry publication")
        else:
            print(
                "Next: set focus if needed, then continue this issue work"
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
            f"{target}; use cad-git focus to create this issue's "
            "selection."
        )
    return 0


def _focus(repo: GitRepo, policy, args) -> int:
    state = repo.state()
    path = policy.focus_branch_file or ""
    plan = plan_focus(
        policy,
        state,
        focus_file_dirty=bool(path and repo.path_dirty(path)),
    )
    selection = FocusSelection.create(
        modules=args.module,
        library=args.library,
        library_tests=args.library_test,
        models=args.model,
        api_probes=args.api_probe,
    )

    if plan.kind == "cad-library-v1":
        validate_cad_library_selection(repo.root, selection)
        content = render_cad_library_v1(plan.branch, selection)
    else:
        raise WorkflowError(f"unsupported focus kind: {plan.kind}")

    repo.write_text(plan.path, content)

    print(f"Focus file: {plan.path}")
    print(f"Branch: {plan.branch}")
    if selection.modules:
        print("Modules: " + ", ".join(selection.modules))
    print(f"Library: {'yes' if selection.library else 'no'}")
    if selection.library_tests:
        print("Library tests: " + ", ".join(selection.library_tests))
    if selection.models:
        print("Models: " + ", ".join(selection.models))
    if selection.api_probes:
        print("API probes: " + ", ".join(selection.api_probes))
    print("Focus selection written.")
    return 0


def _save(repo: GitRepo, policy, message: str) -> int:
    state = repo.state()
    changed = repo.changed_paths()
    unmerged = repo.unmerged_paths()
    ahead_of_base = repo.commits_ahead_of_base(
        policy.remote,
        policy.default_base,
    )
    plan = plan_save(
        policy,
        state,
        message=message,
        changed_paths=changed,
        unmerged_paths=unmerged,
        commits_ahead_of_base=ahead_of_base,
    )

    if plan.changed_paths:
        print("Saving paths:")
        for path in plan.changed_paths:
            print(f"  {path}")
    else:
        print("No new worktree changes; retrying normal push.")

    repo.commit_and_push(
        remote=plan.remote,
        branch=plan.branch,
        message=plan.message,
        create_commit=plan.create_commit,
        set_upstream=plan.set_upstream,
    )

    if plan.create_commit:
        print("Created commit.")
    print(f"Pushed {plan.branch} to {plan.remote}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
