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

The current command slice is intentionally small:

- `cad-git status` — explain the current repository/work state;
- `cad-git start <issue>` — safely start normal issue work from the configured
  base branch.

Later slices can add focused build selection, save/push, PR creation,
policy-owned integration and recovery. Each extension must keep its safety
contract explicit and tested.

## Scope

This repository owns:

- local Git workflow inspection and safe branch preparation;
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

## Development install

Clone this repository and install it editable:

```powershell
python -m pip install -e .
```

The same package exposes both:

```text
cad-git ...
python -m cad_git ...
```

Run the normal local gate before committing/pushing:

```powershell
python -m unittest discover -s tests -v
```

VS Code exposes the same command as **Tool: Test**.

## Repository development model

Normal maintainer development is:

```text
update main
    |
make one bounded change
    |
run Tool: Test / unit tests
    |
commit to main
    |
push
    |
Windows + Ubuntu CI
```

A temporary branch/PR can still be used for a risky or review-heavy change, but
there is no permanent `dev` or `exp` branch in this repository.

If CI finds a defect after a direct-main push, repair it forward on `main`.
Do not rewrite shared history merely to erase the failed commit.

The light repository baseline was adopted from
`template.cad.tool-project` after its Windows/Ubuntu acceptance was green.

## Consumer configuration

A consumer repository places `cad-git.toml` in its repository root.

Proposed Forge/library configuration shape:

```toml
schema_version = 1

[work]
default_base = "dev"
permanent_branches = ["main", "dev", "exp"]
branch_template = "issue/{issue}"
remote = "origin"

[focus]
branch_file = "build.yml"
```

The tool reads policy from this file. It does not infer executable branch
governance from `AGENTS.md` and does not hard-code the Forge branch model.

The optional focus file is read-only in the current slice. When its `branch:`
marker does not match the current work branch, `cad-git` reports that focused
selection is inactive rather than editing the file and accidentally activating
an old selection.

## Forge/library adoption path

The implementation is **not** introduced directly into Forge.

The required path is:

```text
tool.cad.git-project
        |
        v
template.cad.library
        |
        v
lib.py.solidcraft.forge
```

The library-template integration is tracked by
`template.cad.library` issue #124. It must prove the consumer configuration,
VS Code workflow, `main/dev/exp` behavior and focused `build.yml` handling
before Forge adopts the pattern.

## `cad-git status`

`status` is read-only. It reports:

- repository root;
- current branch;
- clean/dirty worktree;
- configured default work base;
- whether the current branch is permanent;
- upstream and ahead/behind counts when available;
- whether the configured focus file currently targets this branch;
- the next safe user action.

## `cad-git start <issue>`

The current implementation supports normal issue work only.

It:

1. requires a clean working tree;
2. requires the current branch to be one of the consumer-configured permanent
   branches;
3. derives the issue branch from `branch_template`;
4. refuses an already existing local or remote work branch;
5. fetches the configured base;
6. switches to the base branch;
7. updates it only by fast-forward;
8. creates and switches to the issue branch.

It never rebases a permanent branch, force-pushes, resets work or chooses a
GitHub merge method.

See `AGENTS.md`, `docs/requirements.md`, `docs/architecture.md`,
`docs/development.md` and `docs/plan.md` before extending the command
surface.
