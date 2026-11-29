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
     |      status/start/focus/save
     |
     +--> GitHub CLI (gh)
            pr
            checks
            comment /merge
```

GitHub integration is isolated in `cad_git.github`. The rest of the workflow
does not shell out to `gh` directly.

## GitHub PR sequence

```text
clean short-lived branch
expected upstream, ahead=0, behind=0
        |
derive issue from branch_template
        |
existing open PR? ---- yes ---> validate + show
        |
        no
        v
refuse historical branch reuse
read open issue title
create PR to default_base
body: Closes #N
```

## Finish sequence

```text
clean synchronized issue branch
        |
open matching PR
        |
conflict? -------------> refuse
        |
read all PR checks
        |
fail/pending/cancel/no checks? -> refuse
        |
existing integration comment? -> no-op
        |
post configured integration comment
        |
STOP
```

There is intentionally no merge operation after the comment. The consumer's
repository-owned merge policy remains authoritative.

## Module boundaries

- `cad_git.config`: consumer policy and issue-branch mapping.
- `cad_git.git`: raw Git subprocess interaction.
- `cad_git.focus`: controlled build selection.
- `cad_git.github`: official `gh` command adapter.
- `cad_git.workflow`: pure safety/planning rules.
- `cad_git.cli`: user-facing orchestration.
