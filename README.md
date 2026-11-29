# tool.cad.git-project

Small safe local Git/GitHub workflow tooling for the SolidCraft/CAD repository
family.

Current commands:

```text
cad-git status
cad-git start <issue>
cad-git focus ...
cad-git save <message>
cad-git pr
cad-git finish
```

Git-only commands require Python 3.11+ and Git. `pr` and `finish` also
require the official authenticated GitHub CLI:

```text
gh auth login
```

A library consumer configures its own policy, including:

```toml
[github]
integration_comment = "/merge"
```

`pr` only works from a clean, fully pushed issue branch and creates/reuses the
matching PR to the configured base.

`finish` verifies that the PR exists, is not conflicting, and has only
`pass`/`skipping` checks. It then posts the configured integration comment.
It never calls `gh pr merge`, auto-merge or a merge API.

Each slice is proved on `template.cad.library/dev` before stable template and
Forge adoption.

See `docs/requirements.md`, `docs/architecture.md` and `docs/plan.md`.
