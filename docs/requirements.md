# Requirements

## R1 — user-facing workflow

People and local Codex agents use the same intent-level commands instead of
remembering low-level Git/GitHub sequences.

## R2 — consumer-owned policy

Branch names, permanent lanes, focus rules, save exclusions and integration
comment remain consumer-owned machine-readable policy.

## R3 — preserve work/history

Normal commands must not discard local changes, force-push, rebase shared
permanent branches or choose a merge method.

## R4 — GitHub handoff

`pr` and `finish` additionally require the authenticated official GitHub CLI
(`gh`).

`pr` requires a clean, fully pushed issue branch and creates/reuses only the
matching PR to the configured default base.

`finish` requires:

- the same clean, synchronized branch;
- an open matching PR;
- no reported merge conflict;
- at least one CI check;
- every check bucket to be `pass` or `skipping`.

It then posts only `github.integration_comment`. It must never invoke GitHub
merge, auto-merge, squash, rebase or merge-commit selection itself.

## R5 — platform/runtime

Git-only commands require Python 3.11+ and Git. GitHub commands additionally
require `gh`.

## R6 — current command surface

- `status`
- `start <issue>`
- `focus`
- `save <message>`
- `pr`
- `finish`
