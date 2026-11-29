# tool.cad.git-project plan

This file is the current source of truth for unfinished work in this repository.

## Current baseline

The repository uses the light main-only development model proven by
`template.cad.tool-project`.

## Implemented command slices

### Status/start

Safe issue work-branch creation from consumer policy.

### Focus

Controlled `cad-library-v1` branch-local build selection.

### Save/push

Reviewable normal commit/push on a short-lived branch. Accepted in the library
template through #126.

### PR/finish

Issue #4 adds the GitHub handoff through the official `gh` CLI.

`pr` creates/reuses the issue PR after verifying all work is pushed.

`finish` validates the matching PR and green checks, then posts only the
consumer-configured integration comment. For the library template that is
`/merge`. The tool never chooses or performs the merge.

## Next work

### 1 — prove PR/finish in the library template

Pin this accepted tool slice, configure `/merge`, expose VS Code tasks and
prove the GitHub adapter contract without creating test PRs in CI.

### 2 — recovery

Add safe recovery for common local Git mistakes without destructive history
rewriting.

## Integration gate before Forge

Keep proving command slices on `template.cad.library/dev`. After recovery is
accepted, promote the complete template developer workflow once to stable
`main`, then adopt it in Forge.
