# tool.cad.git-project plan

This file is the current source of truth for unfinished work in this repository.

## Current baseline

The repository uses the light main-only development model proven by
`template.cad.tool-project`.

## Implemented command slices

- `status` / `start`: safe issue work start.
- `focus`: controlled CAD-library build selection.
- `save`: reviewable normal commit/push.
- `pr` / `finish`: GitHub handoff; finish posts only policy-owned
  integration comment.
- `recover`: issue work preservation from a wrong permanent branch and
  behind-only fast-forward recovery.

## Recovery safety

Issue #5 deliberately does not implement a general Git repair engine.

It handles only:

1. accidental tracked/untracked edits on a permanent branch, moved through a
   retained-until-success recovery stash to a fresh issue branch based on the
   current configured default base;
2. clean expected-upstream branches that are only behind and can be
   fast-forwarded.

Conflicts, divergence, history rewriting and dirty short-lived work are refused.

## Next work

### 1 — prove recovery in the library template

Pin this accepted tool slice, expose a VS Code recovery task and prove wrong-lane
work preservation plus behind-only fast-forward.

### 2 — stable template checkpoint

After recovery is green on `template.cad.library/dev`, perform one
`dev -> main` template integration through the existing `/merge` policy.

### 3 — Forge adoption

Only after stable template `main` is green, adopt the workflow in
`lib.py.solidcraft.forge`.

Before production Forge adoption, prefer a released/tagged
`tool.cad.git-project` reference over an arbitrary moving-main commit.
