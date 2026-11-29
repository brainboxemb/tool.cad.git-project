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

## Implemented command slices

### Status/start

Provides:

- Python CLI/package;
- `cad-git.toml` consumer policy;
- `status`;
- safe normal `start <issue>`;
- dirty/short-lived starting-state refusal;
- fast-forward-only permanent-base update;
- existing-branch refusal.

The first library-template consumer integration is accepted on
`template.cad.library/dev` through #124.

### Focus

Issue #2 adds the explicit `cad-library-v1` focus adapter.

The adapter validates real module/model/API-probe/library-test paths, refuses
permanent branches and locally modified focus files, and writes the full known
`build.yml` schema instead of patching stale YAML.

## Next work

### 1 — prove focus in the library template

Update `template.cad.library` consumer configuration and VS Code tasks to use
the accepted focus command, with template-owned integration tests.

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

The complete local workflow is proven on `template.cad.library/dev` first.

After the necessary command surface is accepted:

1. promote the accepted template integration from `dev` to stable `main`;
2. only then adopt that stable template pattern in
   `lib.py.solidcraft.forge`.

Forge must not be the first consumer of new reusable library-repository
infrastructure.
