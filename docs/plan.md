# tool.cad.git-project plan

This file is the current source of truth for unfinished work in this repository.

## Current baseline

The repository is the focused owner for local Git/GitHub workflow used by the
SolidCraft/CAD repositories.

Its own development model is the light main-only model proven by
`template.cad.tool-project`.

## Implemented command slices

### Status/start

Provides safe work-branch creation from consumer policy.

The first library-template consumer integration is accepted on
`template.cad.library/dev` through #124.

### Focus

The explicit `cad-library-v1` adapter validates real
module/model/API-probe/library-test paths and writes the complete branch-local
`build.yml` contract.

The library-template integration is accepted through #125.

### Save/push

Issue #3 adds `save <message>` for reviewable commit/push:

- short-lived branches only;
- changed paths shown before commit;
- conflicts and configured forbidden paths refused;
- expected upstream enforced;
- normal commit/push only;
- failed push can be retried without manufacturing another commit.

## Next work

### 1 — prove save in the library template

Pin the new tool revision in `template.cad.library`, add the consumer save
policy and VS Code task, and prove start -> focus -> save against a real
temporary remote.

### 2 — PR and finish

Add:

- `pr` for opening/updating the consumer PR;
- `finish` for requesting the consumer's policy-owned integration path.

`finish` never chooses squash/merge/rebase itself.

### 3 — recovery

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
