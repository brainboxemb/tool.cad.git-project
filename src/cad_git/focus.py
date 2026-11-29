from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re

from .config import ConfigError


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


@dataclass(frozen=True)
class FocusSelection:
    modules: tuple[str, ...] = ()
    library: bool = False
    library_tests: tuple[str, ...] = ()
    models: tuple[str, ...] = ()
    api_probes: tuple[str, ...] = ()

    @classmethod
    def create(
        cls,
        *,
        modules=(),
        library=False,
        library_tests=(),
        models=(),
        api_probes=(),
    ) -> "FocusSelection":
        tests = _paths(library_tests, "library test")
        return cls(
            modules=_ids(modules, "module"),
            library=bool(library or tests),
            library_tests=tests,
            models=_ids(models, "model"),
            api_probes=_ids(api_probes, "API probe"),
        )

    @property
    def empty(self) -> bool:
        return not (
            self.modules
            or self.library
            or self.models
            or self.api_probes
        )


def validate_cad_library_selection(
    repo: Path,
    selection: FocusSelection,
) -> None:
    if selection.empty:
        raise ConfigError("focus selection cannot be empty")

    for item in selection.modules:
        _require(repo / "modules" / item / "ci.yml", f"unknown module: {item}")
    for item in selection.models:
        _require(repo / "models" / item / "ci.yml", f"unknown model: {item}")
    for item in selection.api_probes:
        _require(
            repo / "api-probes" / item / "probe.yml",
            f"unknown API probe: {item}",
        )
    for item in selection.library_tests:
        root = (repo / "cadlib" / "tests").resolve()
        target = (root / item).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ConfigError(
                "library test path escapes cadlib/tests"
            ) from exc
        _require(target, f"unknown library test: {item}")


def render_cad_library_v1(
    branch: str,
    selection: FocusSelection,
) -> str:
    lines = [
        "schema: 1",
        f"branch: {branch}",
        f"modules: {_yaml_list(selection.modules)}",
        f"library: {'true' if selection.library else 'false'}",
    ]
    if selection.library_tests:
        lines.append(
            f"library_tests: {_yaml_list(selection.library_tests)}"
        )
    lines.extend(
        [
            f"models: {_yaml_list(selection.models)}",
            f"api_probes: {_yaml_list(selection.api_probes)}",
            "tasks: [test]",
        ]
    )
    return "\n".join(lines) + "\n"


def _ids(values, label: str) -> tuple[str, ...]:
    result = []
    for value in values:
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ConfigError(f"invalid {label} id: {value!r}")
        if value not in result:
            result.append(value)
    return tuple(result)


def _paths(values, label: str) -> tuple[str, ...]:
    result = []
    for value in values:
        if not isinstance(value, str) or not value:
            raise ConfigError(f"invalid {label} path: {value!r}")
        normalized = value.replace("\\", "/").rstrip("/")
        path = Path(normalized)
        if (
            path.is_absolute()
            or not path.parts
            or ".." in path.parts
            or any(part in {"", "."} for part in path.parts)
        ):
            raise ConfigError(f"invalid {label} path: {value!r}")
        canonical = path.as_posix()
        if canonical not in result:
            result.append(canonical)
    return tuple(result)


def _require(path: Path, message: str) -> None:
    if not path.exists():
        raise ConfigError(message)


def _yaml_list(values: tuple[str, ...]) -> str:
    return "[" + ", ".join(json.dumps(value) for value in values) + "]"
