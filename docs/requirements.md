# Requirements

## R1 — user-facing workflow

The tool must expose a small command surface that describes user intent rather
than requiring the user to remember low-level Git command sequences.

People and local Codex agents should use the same commands.

## R2 — consumer-owned policy

Branch names, permanent lanes and other repository-specific policy are supplied
by the consumer through a small machine-readable contract.

The tool must not infer executable policy from prose documentation.

## R3 — preserve work

Normal commands must not discard local changes, rewrite shared history or hide
ambiguous state.

Dirty or conflicting states are refused when an operation could overwrite or
misplace that work.

## R4 — permanent branches

A permanent branch may be updated from its configured remote counterpart only
through a fast-forward local update.

The tool must not rebase or force-update a permanent branch.

## R5 — integration ownership

The tool may eventually request a consumer repository's policy-owned integration
command, such as `/merge`.

It must not independently choose squash, merge commit or rebase.

## R6 — focused build configuration

A consumer may configure a branch-local focus file and an explicit focus
adapter kind.

The initial `cad-library-v1` adapter validates selected repository owners and
writes the complete known schema. It is not a generic YAML editor.

## R7 — save/push

`save` is allowed only on short-lived branches.

It must:

- show changed paths before committing;
- refuse unresolved conflicts;
- refuse consumer-configured forbidden path prefixes;
- use normal commit and normal push semantics;
- set an upstream only when absent;
- refuse an unexpected existing upstream;
- permit retrying a failed normal push when the commit already exists locally;
- never force-push or rewrite history.

## R8 — platform/runtime

Windows and POSIX development are first-class.

Python 3.11+ and Git are the only initial runtime prerequisites. The runtime has
no third-party Python package dependency.

## R9 — accepted command slices

The command surface contains:

- `status`;
- `start <issue>`;
- `focus` for `cad-library-v1`;
- `save <message>`;
- consumer TOML configuration;
- unit tests and real temporary-Git integration tests.
