from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
import tomllib


class ReleaseError(RuntimeError):
    pass


_RELEASE_COMMAND = re.compile(
    r"/release v(?P<version>[0-9]+\.[0-9]+\.[0-9]+)"
)


@dataclass(frozen=True)
class ReleasePlan:
    version: str
    tag: str


@dataclass(frozen=True)
class ReleaseResult:
    plan: ReleasePlan
    created: bool
    commit: str


def parse_release_command(command: str) -> ReleasePlan:
    match = _RELEASE_COMMAND.fullmatch(command.strip())
    if match is None:
        raise ReleaseError(
            "release command must be exactly: /release vX.Y.Z"
        )
    version = match.group("version")
    return ReleasePlan(version=version, tag=f"v{version}")


def project_version(repo_root: Path) -> str:
    path = repo_root / "pyproject.toml"
    if not path.is_file():
        raise ReleaseError("missing pyproject.toml")

    with path.open("rb") as stream:
        data = tomllib.load(stream)

    project = data.get("project")
    if not isinstance(project, dict):
        raise ReleaseError("pyproject.toml has no [project] table")

    version = project.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ReleaseError("pyproject.toml has no static project version")
    return version.strip()


def release(
    repo_root: Path,
    command: str,
    *,
    remote: str = "origin",
) -> ReleaseResult:
    plan = parse_release_command(command)
    version = project_version(repo_root)
    if version != plan.version:
        raise ReleaseError(
            f"release {plan.tag} does not match project version {version}"
        )

    _git(repo_root, "fetch", remote, "main", "--tags")

    head = _git(repo_root, "rev-parse", "HEAD").stdout.strip()
    remote_main = _git(
        repo_root,
        "rev-parse",
        f"refs/remotes/{remote}/main",
    ).stdout.strip()
    if head != remote_main:
        raise ReleaseError(
            "release checkout is not the current remote main head"
        )

    existing = _remote_tag_target(repo_root, remote, plan.tag)
    if existing is not None:
        if existing != head:
            raise ReleaseError(
                f"existing tag {plan.tag} points to a different commit"
            )
        return ReleaseResult(plan=plan, created=False, commit=head)

    _git(
        repo_root,
        "-c",
        "user.name=github-actions[bot]",
        "-c",
        "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "tag",
        "-a",
        plan.tag,
        "-m",
        f"Release {plan.tag}",
    )
    _git(
        repo_root,
        "push",
        remote,
        f"refs/tags/{plan.tag}",
    )
    return ReleaseResult(plan=plan, created=True, commit=head)


def _remote_tag_target(
    repo_root: Path,
    remote: str,
    tag: str,
) -> str | None:
    result = _git(
        repo_root,
        "ls-remote",
        "--tags",
        remote,
        f"refs/tags/{tag}",
        f"refs/tags/{tag}^{{}}",
        check=False,
    )
    if result.returncode != 0:
        raise ReleaseError(
            result.stderr.strip()
            or result.stdout.strip()
            or "could not inspect remote tags"
        )

    entries = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        sha, ref = line.split(maxsplit=1)
        entries[ref] = sha

    tag_ref = f"refs/tags/{tag}"
    dereferenced = f"{tag_ref}^{{}}"
    if tag_ref not in entries:
        return None
    if dereferenced not in entries:
        raise ReleaseError(
            f"existing tag {tag} is not an annotated release tag"
        )
    return entries[dereferenced]


def _git(
    repo_root: Path,
    *args: str,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        text=True,
        capture_output=True,
    )
    if check and result.returncode != 0:
        raise ReleaseError(
            result.stderr.strip()
            or result.stdout.strip()
            or "git command failed"
        )
    return result


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(
            "release: expected one '/release vX.Y.Z' command",
            file=sys.stderr,
        )
        return 2

    try:
        result = release(Path.cwd(), args[0])
    except ReleaseError as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 2

    if result.created:
        print(
            f"Created annotated tag {result.plan.tag} "
            f"at {result.commit}."
        )
    else:
        print(
            f"Annotated tag {result.plan.tag} already points to "
            f"{result.commit}; nothing to do."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
