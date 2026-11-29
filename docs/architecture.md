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
     +--> known focus adapter
     |      cad-library-v1 -> complete build.yml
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

The `[work]` contract contains:

- `default_base`;
- `permanent_branches`;
- `branch_template`;
- optional `remote` (defaults to `origin`).

The optional `[focus]` contract contains:

- `branch_file`;
- `kind`.

The first supported kind is `cad-library-v1`.

### `cad_git.git`

Owns Git subprocess execution and repository inspection.

No other module should scatter raw Git subprocess calls through workflow code.

### `cad_git.focus`

Owns the controlled CAD-library focus selection:

- validates ids and selected owner/test paths;
- renders a deterministic complete `build.yml`;
- has no arbitrary YAML patch operation.

### `cad_git.workflow`

Owns pure workflow decisions such as whether a state is safe for starting new
work or replacing a branch-local focus file.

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

## Focus sequence

```text
inspect current branch
   |
   +-- permanent branch? --------------> refuse
   |
   +-- focus adapter missing? ---------> refuse
   |
   +-- focus file locally modified? ---> refuse
   |
validate selected owners/test paths
   |
   v
render complete known schema
   |
   v
replace branch-local focus file
```

There is deliberately no rebase, reset, arbitrary YAML patching or merge-method
selection in these paths.

## Future slices

Expected later capabilities are:

1. save/commit/push;
2. PR open/update;
3. policy-owned finish/integration request;
4. safe recovery;
5. permanent-branch synchronization and release helpers only if their consumer
   contracts can remain clear.

Each is a separate safety contract rather than a large all-purpose Git wrapper.
