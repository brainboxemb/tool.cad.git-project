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
from .github import GitHubCli, GitHubError, PullRequest
from .workflow import (
    WorkflowError,
    plan_focus,
    plan_github_handoff,
    plan_recover_issue,
    plan_recover_sync,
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
    focus.add_argument("--module", action="append", default=[])
    focus.add_argument("--library", action="store_true")
    focus.add_argument("--library-test", action="append", default=[])
    focus.add_argument("--model", action="append", default=[])
    focus.add_argument("--api-probe", action="append", default=[])

    save = sub.add_parser(
        "save",
        help="commit and normally push current short-lived work",
    )
    save.add_argument("message", help="commit message")

    sub.add_parser("pr", help="open or show the issue pull request")
    sub.add_parser(
        "finish",
        help="request policy-owned integration for a green pull request",
    )

    recover = sub.add_parser(
        "recover",
        help="safely recover common wrong-branch or behind-only states",
    )
    recover.add_argument(
        "--issue",
        type=int,
        help="move accidental permanent-branch changes to this issue branch",
    )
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
        if args.command == "pr":
            return _pr(repo, policy)
        if args.command == "finish":
            return _finish(repo, policy)
        if args.command == "recover":
            return _recover(repo, policy, args.issue)
        raise AssertionError(args.command)
    except (ConfigError, GitError, GitHubError, WorkflowError) as exc:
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
            print(f"Focus: {policy.focus_branch_file} targets this branch")
        else:
            print(
                f"Focus: {policy.focus_branch_file} targets {focus}; "
                "focused selection is inactive here"
            )

    if state.branch in policy.permanent_branches:
        if state.dirty:
            print(
                "Next: cad-git recover --issue <issue> to preserve accidental "
                "work on a normal issue branch"
            )
        else:
            print("Next: cad-git start <issue>")
    else:
        if state.dirty:
            print("Next: continue work or cad-git save <message>")
        elif state.ahead and state.ahead > 0:
            print("Next: cad-git save <message> to retry publication")
        elif state.upstream:
            print("Next: cad-git pr")
        else:
            print("Next: continue work, then cad-git save <message>")
    return 0


def _start(repo: GitRepo, policy, issue: int) -> int:
    state = repo.state()
    plan = plan_start(policy, state, issue)

    if repo.branch_exists_local(plan.branch):
        raise WorkflowError(f"local branch {plan.branch!r} already exists")
    if repo.branch_exists_remote(plan.remote, plan.branch):
        raise WorkflowError(
            f"remote branch {plan.remote}/{plan.branch} already exists"
        )

    repo.update_base_and_create_branch(plan.remote, plan.base, plan.branch)

    print(f"Issue: #{plan.issue}")
    print(f"Base: {plan.base}")
    print(f"Work branch: {plan.branch}")
    print("Created branch and switched to it.")

    focus = repo.focus_branch(policy.focus_branch_file)
    if policy.focus_branch_file and focus != plan.branch:
        target = focus if focus is not None else "no branch"
        print(
            f"Focus note: {policy.focus_branch_file} currently targets "
            f"{target}; use cad-git focus to create this issue's selection."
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

    validate_cad_library_selection(repo.root, selection)
    content = render_cad_library_v1(plan.branch, selection)
    repo.write_text(plan.path, content)

    print(f"Focus file: {plan.path}")
    print(f"Branch: {plan.branch}")
    print("Focus selection written.")
    return 0


def _save(repo: GitRepo, policy, message: str) -> int:
    state = repo.state()
    changed = repo.changed_paths()
    plan = plan_save(
        policy,
        state,
        message=message,
        changed_paths=changed,
        unmerged_paths=repo.unmerged_paths(),
        commits_ahead_of_base=repo.commits_ahead_of_base(
            policy.remote,
            policy.default_base,
        ),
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


def _pr(repo: GitRepo, policy) -> int:
    plan = plan_github_handoff(policy, repo.state())
    github = GitHubCli(repo.root)
    prs = github.list_prs(plan.branch)
    open_pr = _single_open_pr(prs)

    if open_pr is not None:
        _validate_pr(open_pr, plan.branch, plan.base)
        print(f"Pull request: {open_pr.url}")
        return 0
    if prs:
        raise WorkflowError(
            "this branch already has a closed or merged pull request; "
            "do not reuse the work branch"
        )

    issue = github.issue(plan.issue)
    if issue.state != "OPEN":
        raise WorkflowError(f"issue #{plan.issue} is not open")

    url = github.create_pr(
        base=plan.base,
        head=plan.branch,
        title=issue.title,
        body=f"Closes #{plan.issue}",
    )
    print(f"Pull request: {url}")
    return 0


def _finish(repo: GitRepo, policy) -> int:
    plan = plan_github_handoff(policy, repo.state())
    command = policy.github_integration_comment
    if not command:
        raise WorkflowError(
            "consumer does not configure github.integration_comment"
        )

    github = GitHubCli(repo.root)
    open_pr = _single_open_pr(github.list_prs(plan.branch))
    if open_pr is None:
        raise WorkflowError("no open pull request exists for this branch")
    _validate_pr(open_pr, plan.branch, plan.base)

    detail = github.pr(open_pr.number)
    if detail.mergeable == "CONFLICTING":
        raise WorkflowError("pull request has merge conflicts")

    checks = github.checks(open_pr.number)
    if not checks:
        raise WorkflowError("pull request has no CI checks yet")
    bad = tuple(
        check
        for check in checks
        if check.bucket not in {"pass", "skipping"}
    )
    if bad:
        summary = ", ".join(
            f"{check.name}={check.bucket}" for check in bad
        )
        raise WorkflowError("pull request checks are not green: " + summary)

    if any(comment.strip() == command for comment in detail.comments):
        print(f"Integration already requested on PR #{open_pr.number}.")
        return 0

    github.comment(open_pr.number, command)
    print(
        f"Requested policy-owned integration on PR #{open_pr.number}: "
        f"{command}"
    )
    return 0


def _recover(repo: GitRepo, policy, issue: int | None) -> int:
    if issue is not None:
        return _recover_issue(repo, policy, issue)
    return _recover_sync(repo, policy)


def _recover_issue(repo: GitRepo, policy, issue: int) -> int:
    state = repo.state()
    plan = plan_recover_issue(
        policy,
        state,
        issue=issue,
        unmerged_paths=repo.unmerged_paths(),
    )

    if repo.branch_exists_local(plan.branch):
        raise WorkflowError(
            f"local branch {plan.branch!r} already exists; original work "
            "was not changed"
        )
    if repo.branch_exists_remote(plan.remote, plan.branch):
        raise WorkflowError(
            f"remote branch {plan.remote}/{plan.branch} already exists; "
            "original work was not changed"
        )

    stash_sha = repo.stash_work(
        f"cad-git recovery for issue {plan.issue} from {plan.source_branch}"
    )
    print(f"Preserved work in recovery stash {stash_sha[:12]}.")

    try:
        repo.update_base_and_create_branch(
            plan.remote,
            plan.base,
            plan.branch,
        )
    except GitError as exc:
        raise WorkflowError(
            f"could not create recovery branch; work remains preserved in "
            f"stash {stash_sha[:12]}: {exc}"
        ) from exc

    try:
        repo.apply_stash(stash_sha)
    except GitError as exc:
        raise WorkflowError(
            f"could not apply recovered work cleanly on {plan.branch}; "
            f"stash {stash_sha[:12]} was retained as backup. Review the "
            f"current worktree manually: {exc}"
        ) from exc

    dropped = repo.drop_stash_if_top(stash_sha)
    print(f"Recovered work onto {plan.branch} from updated {plan.base}.")
    if dropped:
        print("Recovery stash removed after successful apply.")
    else:
        print(
            f"Recovery stash {stash_sha[:12]} was retained as an extra backup."
        )
    print("Next: review the changes, set focus if needed, then save.")
    return 0


def _recover_sync(repo: GitRepo, policy) -> int:
    initial = repo.state()
    if initial.dirty:
        plan_recover_sync(policy, initial)

    repo.fetch(policy.remote)
    state = repo.state()
    plan = plan_recover_sync(policy, state)

    if plan.action == "none":
        print(f"{plan.branch} is already synchronized with {plan.upstream}.")
        return 0

    repo.fast_forward(plan.upstream)
    print(f"Fast-forwarded {plan.branch} to {plan.upstream}.")
    return 0


def _single_open_pr(prs: tuple[PullRequest, ...]) -> PullRequest | None:
    open_prs = tuple(pr for pr in prs if pr.state == "OPEN")
    if len(open_prs) > 1:
        raise WorkflowError("multiple open pull requests use this branch")
    return open_prs[0] if open_prs else None


def _validate_pr(pr: PullRequest, branch: str, base: str) -> None:
    if pr.head != branch or pr.base != base:
        raise WorkflowError(
            f"pull request #{pr.number} targets {pr.head} -> {pr.base}; "
            f"expected {branch} -> {base}"
        )


if __name__ == "__main__":
    raise SystemExit(main())
