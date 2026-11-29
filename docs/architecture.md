# Architecture

## Boundary

`tool.cad.git-project` is a local workflow adapter between a user or Codex
agent and Git.

```text
human / Codex
     |
     v
   cad-git
     |
     +--> cad-git.toml       consumer policy
     |
     +--> Git               local repository state/actions
     |
     +--> GitHub            later: PR/integration actions

consumer repository
  AGENTS.md / docs          human and agent guidance
  build.yml / ci.yml        consumer-owned build policy
  merge workflow            consumer-owned integration policy
```

The tool does not copy the consumer's merge policy or CAD implementation.

## Modules

### `cad_git.config`

Reads and validates `cad-git.toml` using Python's standard-library
`tomllib`.

The initial `[work]` contract contains:

- `default_base`;
- `permanent_branches`;
- `branch_template`;
- optional `remote` (defaults to `origin`).

Optional `[focus].branch_file` identifies a YAML-like file whose simple
`branch:` marker may be reported read-only.

### `cad_git.git`

Owns Git subprocess execution and repository inspection.

No other module should scatter raw Git subprocess calls through workflow code.

### `cad_git.workflow`

Owns pure workflow decisions such as whether a state is safe for starting new
work and which branch should be created.

This separation keeps safety rules cheap to unit-test.

### `cad_git.cli`

Owns argument parsing, human-readable output and execution of an already
validated workflow decision.

## Start sequence

For normal issue work:

```text
inspect state
   |
   +-- dirty? --------------------------> refuse
   |
   +-- current short-lived branch? ----> refuse
   |
   v
derive issue branch from config
   |
   +-- local/remote branch exists? ----> refuse
   |
   v
fetch configured base
switch to local base
fast-forward only to remote/base
create issue branch
report focus-file state
```

There is deliberately no rebase, reset or merge-method selection in this path.

## Future slices

Expected later capabilities are:

1. explicit focused build selection;
2. save/commit/push;
3. PR open/update;
4. policy-owned finish/integration request;
5. safe recovery;
6. permanent-branch synchronization and release helpers only if their consumer
   contracts can remain clear.

Each is a separate safety contract rather than a large all-purpose Git wrapper.
