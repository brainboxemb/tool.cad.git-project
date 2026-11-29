from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class WorkPolicy:
    default_base: str
    permanent_branches: tuple[str, ...]
    branch_template: str
    remote: str = "origin"
    focus_branch_file: str | None = None
    focus_kind: str | None = None
    save_forbidden_prefixes: tuple[str, ...] = ()

    def branch_for_issue(self, issue: int) -> str:
        if issue <= 0:
            raise ConfigError("issue number must be a positive integer")
        branch = self.branch_template.format(issue=issue)
        if not branch or branch.startswith("/") or branch.endswith("/") or ".." in branch:
            raise ConfigError(
                f"branch_template produced an invalid branch name: {branch!r}"
            )
        return branch


def load_policy(repo_root: Path) -> WorkPolicy:
    path = repo_root / "cad-git.toml"
    if not path.is_file():
        raise ConfigError(f"missing {path.name} in repository root")

    with path.open("rb") as handle:
        data = tomllib.load(handle)

    if data.get("schema_version") != 1:
        raise ConfigError("cad-git.toml must contain schema_version = 1")

    work = data.get("work")
    if not isinstance(work, dict):
        raise ConfigError("cad-git.toml must contain a [work] table")

    default_base = _required_string(work, "default_base")
    branch_template = _required_string(work, "branch_template")
    remote = work.get("remote", "origin")
    if not isinstance(remote, str) or not remote.strip():
        raise ConfigError("work.remote must be a non-empty string")

    permanent = work.get("permanent_branches")
    if (
        not isinstance(permanent, list)
        or not permanent
        or not all(isinstance(item, str) and item for item in permanent)
    ):
        raise ConfigError(
            "work.permanent_branches must be a non-empty string list"
        )
    if default_base not in permanent:
        raise ConfigError(
            "work.default_base must also be listed in work.permanent_branches"
        )

    focus = data.get("focus", {})
    if not isinstance(focus, dict):
        raise ConfigError("[focus] must be a table when present")
    focus_branch_file = focus.get("branch_file")
    focus_kind = focus.get("kind")
    if focus_branch_file is not None:
        focus_branch_file = _relative_path(
            focus_branch_file,
            "focus.branch_file",
        )
    if focus_kind is not None and (
        not isinstance(focus_kind, str) or not focus_kind.strip()
    ):
        raise ConfigError("focus.kind must be a non-empty string")
    if focus_kind is not None and focus_branch_file is None:
        raise ConfigError("focus.kind requires focus.branch_file")

    save = data.get("save", {})
    if not isinstance(save, dict):
        raise ConfigError("[save] must be a table when present")
    forbidden = save.get("forbidden_prefixes", [])
    if not isinstance(forbidden, list) or not all(
        isinstance(item, str) and item.strip() for item in forbidden
    ):
        raise ConfigError("save.forbidden_prefixes must be a string list")
    forbidden_prefixes = tuple(
        dict.fromkeys(
            _relative_prefix(item, "save.forbidden_prefixes")
            for item in forbidden
        )
    )

    return WorkPolicy(
        default_base=default_base,
        permanent_branches=tuple(permanent),
        branch_template=branch_template,
        remote=remote,
        focus_branch_file=focus_branch_file,
        focus_kind=focus_kind,
        save_forbidden_prefixes=forbidden_prefixes,
    )


def _required_string(table: dict[str, object], key: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"work.{key} must be a non-empty string")
    return value


def _relative_path(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{field} must be a non-empty relative path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ConfigError(f"{field} must remain inside the repository")
    return path.as_posix()


def _relative_prefix(value: str, field: str) -> str:
    normalized = value.replace("\\", "/").strip()
    if normalized.startswith("./"):
        normalized = normalized[2:]
    if not normalized:
        raise ConfigError(f"{field} must contain non-empty relative paths")
    path = Path(normalized.rstrip("/"))
    if path.is_absolute() or ".." in path.parts:
        raise ConfigError(f"{field} must remain inside the repository")
    result = path.as_posix()
    return result + "/" if normalized.endswith("/") else result
