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
     +--> Git               inspect/start/save/push
     |
     +--> known focus adapter
     |      cad-library-v1 -> complete build.yml
     |
     +--> GitHub            later: PR/integration actions
```

The tool does not copy the consumer's merge policy or CAD implementation.

## Save sequence

```text
inspect current branch and changes
   |
   +-- permanent branch? --------------> refuse
   +-- unresolved conflict? -----------> refuse
   +-- forbidden visible path? --------> refuse
   +-- unexpected upstream? -----------> refuse
   |
show changed paths
   |
stage complete current worktree
   |
normal commit (when changes exist)
   |
normal push
   +-- no upstream -> push -u configured remote/branch
   +-- expected upstream -> git push
```

If commit succeeded but push failed, a later `save` with no worktree changes
may retry the normal push when the branch still contains unpublished commits
relative to the configured default base.

There is no force-push, reset, rebase or history rewrite in this path.

## Module boundaries

- `cad_git.config`: machine-readable consumer policy.
- `cad_git.git`: all raw Git subprocess interaction.
- `cad_git.focus`: controlled focus validation/rendering.
- `cad_git.workflow`: pure safety/planning decisions.
- `cad_git.cli`: argument parsing and human-readable execution.

## Future slices

Expected later capabilities are:

1. PR open/update;
2. policy-owned finish/integration request;
3. safe recovery;
4. permanent-branch synchronization and release helpers only if their consumer
   contracts can remain clear.
