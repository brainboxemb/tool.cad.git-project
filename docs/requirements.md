# Requirements

## R1 — user-facing workflow

People and local Codex agents use the same intent-level commands instead of
remembering low-level Git/GitHub sequences.

## R2 — consumer-owned policy

Branch names, permanent lanes, focus rules, save exclusions and integration
comment remain consumer-owned machine-readable policy.

## R3 — preserve work/history

Normal commands must not discard local changes, force-push, reset shared work,
rebase shared permanent branches or choose a merge method.

## R4 — recovery

`recover --issue N` is the safe path for accidental dirty work on a permanent
branch. It preserves tracked and untracked changes in a recovery stash, creates
the normal issue branch from the updated configured default base, applies the
work there, and removes the stash only after a successful apply.

If branch creation or stash apply fails, the recovery stash remains as backup.

`recover` without an issue only handles clean synchronization:

- fetch configured remote;
- behind-only expected upstream -> fast-forward;
- synchronized -> no-op;
- ahead-only -> refuse and direct work branches to save;
- diverged -> refuse;
- dirty -> refuse with explicit guidance.

Recovery never performs automatic conflict resolution, reset, rebase or force.

## R5 — GitHub handoff

`pr` and `finish` additionally require the authenticated official GitHub CLI
(`gh`). `finish` posts only the configured integration comment after green
checks and never performs a merge itself.

## R6 — platform/runtime

Git-only commands require Python 3.11+ and Git. GitHub commands additionally
require `gh`.

## R7 — current command surface

- `status`
- `start <issue>`
- `focus`
- `save <message>`
- `pr`
- `finish`
- `recover [--issue N]`

## R8 — stable distribution

This repository follows the light main-only release contract proven in
`template.cad.tool-project`.

A stable release command `/release vX.Y.Z`:

- runs the normal cheap test gate;
- must match the static project version;
- must target current remote `main`;
- creates and pushes one annotated Git tag;
- is idempotent for the same tag/commit;
- refuses a conflicting existing tag.

It does not introduce a release branch, integrated promotion workflow or
GitHub Release artifact.
