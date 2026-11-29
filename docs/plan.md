# tool.cad.git-project plan

This file is the current source of truth for unfinished work in this repository.

## Current baseline

The repository is the focused owner for local Git/GitHub workflow used by the
SolidCraft/CAD repositories.

Its own development model is the light main-only model proven by
`template.cad.tool-project`:

- `main` is the only permanent source branch;
- normal maintainer work may happen directly on `main`;
- the local unit-test gate is run before commit/push;
- CI repeats the same tests on Windows and Ubuntu;
- there is no permanent `dev`, `exp`, `build.yml` or merge-policy.

The repository deliberately does not inherit the dependency/bootstrap/Moon
architecture of the older generic `tool.git-project`.

## Implemented command slice

The first command slice provides:

- Python CLI/package;
- `cad-git.toml` consumer policy;
- `status`;
- safe normal `start <issue>`;
- dirty/short-lived starting-state refusal;
- fast-forward-only permanent-base update;
- existing-branch refusal;
- unit tests and real temporary-Git integration tests.

The focus file is read-only in this slice. Forge/library `build.yml` may
contain stale branch-local selection; automatically changing only its branch
marker could incorrectly activate old selection.

## Next work

### 1 — explicit focus selection

Define and test a safe `focus` command for branch-local build selection.
Do not mutate arbitrary YAML by string replacement; the consumer contract must
be explicit enough to avoid activating stale selections.

### 2 — save/push

Add a reviewable `save` path that:

- shows changed files;
- rejects unexpected/generated content according to consumer policy;
- creates a normal commit;
- pushes the current short-lived branch;
- never force-pushes a permanent branch.

### 3 — PR and finish

Add:

- `pr` for opening/updating the consumer PR;
- `finish` for requesting the consumer's policy-owned integration path.

`finish` never chooses squash/merge/rebase itself.

### 4 — recovery

Add safe recovery for common user mistakes without destructive history
rewriting.

## Integration gate before Forge

The consumer integration for a Forge/library repository is tracked in
`template.cad.library` issue #124.

After the necessary command surface is accepted here:

1. integrate `cad-git.toml` and VS Code tasks in `template.cad.library`;
2. prove `main/dev/exp`, focused `build.yml` and policy boundaries there;
3. only then adopt the accepted template pattern in
   `lib.py.solidcraft.forge`.

Forge must not be the first consumer of new reusable library-repository
infrastructure.
