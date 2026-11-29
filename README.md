# tool.cad.git-project

Small local Git/GitHub workflow tooling for the SolidCraft/CAD repository
family.

The tool exists so a user or local Codex agent can work with repository policy
without having to remember low-level Git sequences. Repository-specific policy
stays with the consumer; this repository owns the safe executable workflow.

This repository itself follows the **light CAD tool repository model** proven in
`template.cad.tool-project`: `main` is the only permanent source branch,
normal maintainer work may happen directly on `main`, and the local unit-test
gate is expected before commit/push.

Current commands:

- `cad-git status` — explain the current repository/work state;
- `cad-git start <issue>` — safely start normal issue work from the configured
  base branch;
- `cad-git focus ...` — safely replace a branch-local CAD-library
  `build.yml` selection through the explicit `cad-library-v1` adapter.

Later slices add save/push, PR creation, policy-owned integration and recovery.
Each extension keeps its safety contract explicit and tested.

## Scope

This repository owns:

- local Git workflow inspection and safe branch preparation;
- controlled branch-local CAD build focus;
- a small consumer configuration contract;
- cross-platform behavior for Windows and POSIX development;
- user-facing commands usable by both people and Codex.

It does not own:

- Forge compiler/API behavior;
- CAD builds or verification;
- merge-method policy;
- release publication;
- dependency/bootstrap or Moon orchestration from the older
  `tool.git-project`.

## Requirements

- Python 3.11 or newer;
- Git available on `PATH`.

There are no runtime Python package dependencies.

## Development

Install editable:

```powershell
python -m pip install -e .
```

Run the normal local gate before committing/pushing:

```powershell
python -m unittest discover -s tests -v
```

VS Code exposes the same command as **Tool: Test**.

## Consumer configuration

A Forge/library-style consumer uses:

```toml
schema_version = 1

[work]
default_base = "dev"
permanent_branches = ["main", "dev", "exp"]
branch_template = "issue/{issue}"
remote = "origin"

[focus]
branch_file = "build.yml"
kind = "cad-library-v1"
```

The tool reads executable policy from this machine-readable file rather than
trying to parse prose in `AGENTS.md`.

## Start and focus

A normal library work start can be:

```powershell
cad-git status
cad-git start 812
cad-git focus --module ci
```

Other focus axes can be combined:

```powershell
cad-git focus ^
  --module verification ^
  --library-test ir/test_nodes.py ^
  --model simple-box ^
  --api-probe sketch-cut
```

Supplying a library test automatically selects the library owner.

The `cad-library-v1` adapter validates selected paths against the repository
and rewrites the complete known `build.yml` schema. It does not patch arbitrary
YAML. It refuses to run on `main`, `dev` or `exp`, and it refuses to
overwrite a focus file that already has local edits.

## Forge/library adoption path

The implementation is introduced through:

```text
tool.cad.git-project
        |
        v
template.cad.library
        |
        v
lib.py.solidcraft.forge
```

The initial pinned bootstrap/status/start integration is accepted on
`template.cad.library/dev` through #124. Each later command slice is proved
there before the complete template workflow is promoted to stable `main` and
then adopted by Forge.

See `AGENTS.md`, `docs/requirements.md`, `docs/architecture.md`,
`docs/development.md` and `docs/plan.md`.
