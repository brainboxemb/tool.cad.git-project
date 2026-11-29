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

Dirty or conflicting states are refused until an explicit safe recovery path is
available.

## R4 — permanent branches

A permanent branch may be updated from its configured remote counterpart only
through a fast-forward local update.

The tool must not rebase or force-update a permanent branch.

## R5 — integration ownership

The tool may eventually request a consumer repository's policy-owned integration
command, such as `/merge`.

It must not independently choose squash, merge commit or rebase.

## R6 — focused build configuration

A consumer may identify a branch-local focus file such as Forge `build.yml`.

Until focus editing has its own validated command, the tool treats that file as
read-only and reports whether its branch marker matches the current branch.

## R7 — platform/runtime

Windows and POSIX development are first-class.

Python 3.11+ and Git are the only initial runtime prerequisites. The initial
runtime has no third-party Python package dependency.

## R8 — first vertical slice

The first accepted slice contains:

- `status`;
- `start <issue>`;
- consumer TOML configuration;
- refusal of dirty/short-lived starting states;
- fast-forward-only base update;
- existing-branch refusal;
- unit and real-Git tests.
