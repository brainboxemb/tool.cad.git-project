# tool.cad.git-project

Small local Git/GitHub workflow tooling for the SolidCraft/CAD repository
family.

The tool exists so a user or local Codex agent can work with repository policy
without having to remember low-level Git sequences. Repository-specific policy
stays with the consumer; this repository owns the safe executable workflow.

The initial vertical slice is intentionally small:

- `cad-git status` — explain the current repository/work state;
- `cad-git start <issue>` — safely start normal issue work from the configured
  base branch.

Later slices can add focused build selection, save/push, PR creation,
policy-owned integration and recovery. They must preserve the same safety
boundary.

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

Clone this repository and install it editable into the Python environment used
for local CAD/Forge work:

```powershell
python -m pip install -e .
```

The same package exposes both:

```text
cad-git ...
python -m cad_git ...
```

## Consumer configuration

A consumer repository places `cad-git.toml` in its repository root.

Proposed Forge configuration:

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

The tool reads policy from this file. It does not infer branch governance from
`AGENTS.md` and does not hard-code the Forge branch model.

The optional focus file is read-only in the initial slice. When its `branch:`
marker does not match the current work branch, `cad-git` reports that focused
selection is inactive rather than editing the file and accidentally activating
an old selection.

## Forge in VS Code

Open the complete `lib.py.solidcraft.forge` repository root in VS Code.

Keep the Explorer, Source Control view, Codex panel and integrated terminal
available. A normal session starts with:

```powershell
cad-git status
cad-git start 812
```

After `start`, Codex can implement the accepted work block and set the
branch-local `build.yml` selection for that issue.

A useful Codex instruction is:

> Work on Forge issue #812. Read AGENTS.md, the current main version of
> docs/plan.md, docs/architecture.md, docs/requirements.md and
> docs/development.md first. Run cad-git status before changing anything and use
> cad-git start 812 to prepare normal issue work. Do not choose a merge method
> yourself.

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

The first implementation supports normal issue work only.

It:

1. requires a clean working tree;
2. requires the current branch to be one of the configured permanent branches;
3. derives the issue branch from `branch_template`;
4. refuses an already existing local or remote work branch;
5. fetches the configured base;
6. switches to the base branch;
7. updates it only by fast-forward;
8. creates and switches to the issue branch.

It never rebases a permanent branch, force-pushes, resets work or chooses a
GitHub merge method.

## Development

Run tests with:

```powershell
python -m unittest discover -s tests -v
```

The CI contract runs the same tests on Windows and Ubuntu.

See `AGENTS.md`, `docs/requirements.md`, `docs/architecture.md` and
`docs/plan.md` before extending the command surface.
