# tool.cad.git-project plan

This file is the current source of truth for unfinished work in this repository.

## Current baseline

The repository is a new focused owner for local Git/GitHub workflow used by the
SolidCraft/CAD repositories.

It deliberately does not inherit the dependency/bootstrap/Moon architecture of
the older generic `tool.git-project`.

## Active work

### #1 — bootstrap and Forge status/start slice

Establish:

- repository scope and safety rules;
- Python CLI/package;
- `cad-git.toml` consumer policy;
- `status`;
- safe normal `start <issue>`;
- Windows and Ubuntu tests;
- concrete Forge onboarding guidance.

The first slice leaves consumer focus files read-only. Forge `build.yml` may
contain stale branch-local selection on a permanent lane; automatically changing
only its branch marker could incorrectly activate old selection.

## Next slices

After #1 is accepted and proven against a real Forge work branch:

1. add an explicit safe `focus` command for branch-local build selection;
2. add `save` for reviewable commit/push;
3. add `pr` for GitHub PR creation/update;
4. add `finish` that requests the consumer's policy-owned integration path;
5. add `recover` for common user mistakes without destructive history
   rewriting;
6. adopt the CAD catalog as a second consumer.

Do not implement all of these at once. Each slice must first define and test
its safety behavior.

## Checkpoint

Issue #1 is ready for review when the CLI tests pass on Windows and Ubuntu and
the Forge consumer configuration can be added without hard-coded Forge logic in
this repository.
