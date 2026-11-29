from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess


class GitError(RuntimeError):
    pass


@dataclass(frozen=True)
class RepoState:
    root: Path
    branch: str
    dirty: bool
    upstream: str | None
    ahead: int | None
    behind: int | None


class GitRepo:
    def __init__(self, root: Path):
        self.root = root

    @classmethod
    def discover(cls, start: Path) -> "GitRepo":
        result = _run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            check=True,
        )
        return cls(Path(result.stdout.strip()).resolve())

    def state(self) -> RepoState:
        branch = self._git("branch", "--show-current").stdout.strip()
        if not branch:
            raise GitError(
                "detached HEAD is not supported; switch to a branch first"
            )

        dirty = bool(self._git("status", "--porcelain").stdout.strip())
        upstream_result = self._git(
            "rev-parse",
            "--abbrev-ref",
            "--symbolic-full-name",
            "@{u}",
            check=False,
        )

        if upstream_result.returncode == 0:
            upstream = upstream_result.stdout.strip()
            counts = self._git(
                "rev-list",
                "--left-right",
                "--count",
                "HEAD...@{u}",
            ).stdout.split()
            ahead, behind = (int(counts[0]), int(counts[1]))
        else:
            upstream = None
            ahead = behind = None

        return RepoState(
            root=self.root,
            branch=branch,
            dirty=dirty,
            upstream=upstream,
            ahead=ahead,
            behind=behind,
        )

    def branch_exists_local(self, branch: str) -> bool:
        return (
            self._git(
                "show-ref",
                "--verify",
                "--quiet",
                f"refs/heads/{branch}",
                check=False,
            ).returncode
            == 0
        )

    def branch_exists_remote(self, remote: str, branch: str) -> bool:
        return (
            self._git(
                "ls-remote",
                "--exit-code",
                "--heads",
                remote,
                branch,
                check=False,
            ).returncode
            == 0
        )

    def update_base_and_create_branch(
        self,
        remote: str,
        base: str,
        branch: str,
    ) -> None:
        self._git("fetch", remote, base)
        self._git("switch", base)
        self._git("merge", "--ff-only", f"{remote}/{base}")
        self._git("switch", "-c", branch)

    def fetch(self, remote: str) -> None:
        self._git("fetch", remote)

    def fast_forward(self, upstream: str) -> None:
        self._git("merge", "--ff-only", upstream)

    def stash_work(self, message: str) -> str:
        self._git(
            "stash",
            "push",
            "--include-untracked",
            "--message",
            message,
        )
        return self._git("rev-parse", "stash@{0}").stdout.strip()

    def apply_stash(self, stash_sha: str) -> None:
        self._git("stash", "apply", "--index", stash_sha)

    def drop_stash_if_top(self, stash_sha: str) -> bool:
        current = self._git(
            "rev-parse",
            "stash@{0}",
            check=False,
        )
        if current.returncode != 0:
            return False
        if current.stdout.strip() != stash_sha:
            return False
        self._git("stash", "drop", "stash@{0}")
        return True

    def stash_list(self) -> tuple[str, ...]:
        result = self._git(
            "stash",
            "list",
            "--format=%H",
        )
        return tuple(line for line in result.stdout.splitlines() if line)

    def focus_branch(self, relative_path: str | None) -> str | None:
        if not relative_path:
            return None
        path = self.root / relative_path
        if not path.is_file():
            return None
        pattern = re.compile(
            r"^\s*branch\s*:\s*([^#\s]+)",
            re.MULTILINE,
        )
        match = pattern.search(path.read_text(encoding="utf-8"))
        return match.group(1) if match else None

    def path_dirty(self, relative_path: str) -> bool:
        return bool(
            self._git(
                "status",
                "--porcelain",
                "--",
                relative_path,
            ).stdout.strip()
        )

    def changed_paths(self) -> tuple[str, ...]:
        tracked = self._nul_paths(
            self._git("diff", "--name-only", "-z", "HEAD").stdout
        )
        untracked = self._nul_paths(
            self._git(
                "ls-files",
                "--others",
                "--exclude-standard",
                "-z",
            ).stdout
        )
        return tuple(sorted(dict.fromkeys((*tracked, *untracked))))

    def unmerged_paths(self) -> tuple[str, ...]:
        return self._nul_paths(
            self._git(
                "diff",
                "--name-only",
                "--diff-filter=U",
                "-z",
            ).stdout
        )

    def commits_ahead_of_base(self, remote: str, base: str) -> int:
        result = self._git(
            "rev-list",
            "--count",
            f"{remote}/{base}..HEAD",
            check=False,
        )
        if result.returncode != 0:
            return 0
        return int(result.stdout.strip() or "0")

    def commit_and_push(
        self,
        *,
        remote: str,
        branch: str,
        message: str,
        create_commit: bool,
        set_upstream: bool,
    ) -> None:
        if create_commit:
            self._git("add", "--all")
            self._git("commit", "-m", message)

        if set_upstream:
            self._git("push", "-u", remote, branch)
        else:
            self._git("push")

    def write_text(self, relative_path: str, content: str) -> None:
        path = (self.root / relative_path).resolve()
        try:
            path.relative_to(self.root.resolve())
        except ValueError as exc:
            raise GitError("configured path escapes repository root") from exc
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _nul_paths(self, value: str) -> tuple[str, ...]:
        return tuple(item for item in value.split("\0") if item)

    def _git(
        self,
        *args: str,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        return _run(
            ["git", "-C", str(self.root), *args],
            check=check,
        )


def _run(
    args: list[str],
    *,
    check: bool,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, text=True, capture_output=True)
    if check and result.returncode != 0:
        detail = (
            result.stderr.strip()
            or result.stdout.strip()
            or "git command failed"
        )
        raise GitError(detail)
    return result
