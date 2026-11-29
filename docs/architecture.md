# Architecture

## Boundary

```text
human / Codex
     |
     v
   cad-git
     |
     +--> cad-git.toml
     |
     +--> Git
     |      status/start/focus/save/recover
     |
     +--> GitHub CLI (gh)
     |      pr/checks/comment /merge
     |
     +--> repository release module
            /release vX.Y.Z -> annotated stable tag
```

Consumer Git workflow policy remains separate from this repository's own light
main-only development/release model.

## Recovery: accidental permanent-branch edits

```text
dirty main/dev/exp
        |
conflict? ----------------------------> refuse
target issue branch already exists? --> refuse without touching work
        |
stash tracked + untracked work
        |
fetch default base
switch default base
fast-forward only
create issue/N
        |
apply stash --index
   | success
   +--> drop only recovery stash
   |
   | failure/conflict
   +--> retain stash backup and stop
```

## Recovery: clean synchronization

```text
fetch configured remote
        |
expected upstream?
        +-- no ------------------------> refuse
        |
ahead/behind?
        +-- 0 / N --------------------> fast-forward only
        +-- 0 / 0 --------------------> no-op
        +-- N / 0 --------------------> refuse / publish or review
        +-- N / N --------------------> refuse divergence
```

There is no merge/rebase/reset fallback.

## Stable distribution

```text
/release vX.Y.Z
      |
authorized issue comment workflow
      |
install + normal unit-test gate
      |
cad_git.release
  - exact command
  - pyproject version match
  - HEAD == origin/main
  - existing same annotated tag -> no-op
      |
annotated tag
      |
push only refs/tags/vX.Y.Z
```

Release does not create source commits.

## Module boundaries

- `cad_git.config`: consumer policy and issue mapping.
- `cad_git.git`: raw Git subprocess interaction and stash primitives.
- `cad_git.focus`: controlled build selection.
- `cad_git.github`: official `gh` adapter.
- `cad_git.workflow`: pure safety/planning rules.
- `cad_git.release`: repository-local stable tag validation/publication.
- `cad_git.cli`: user-facing consumer-workflow orchestration.
