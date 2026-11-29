# tool.cad.git-project

Small local Git/GitHub workflow tooling for the SolidCraft/CAD repository
family.

The tool exists so a user or local Codex agent can work with repository policy
without having to remember low-level Git sequences. Repository-specific policy
stays with the consumer; this repository owns the safe executable workflow.

This repository itself follows the light main-only CAD tool model proven in
`template.cad.tool-project`.

Current commands:

- `cad-git status`;
- `cad-git start <issue>`;
- `cad-git focus ...`;
- `cad-git save <message>`.

## Consumer configuration

A Forge/library-style consumer can use:

```toml
schema_version = 1

[work]
default_base = "dev"
permanent_branches = ["main", "dev", "exp"]
branch_template = "issue/{issue}"
remote = "origin"

[focus]
branch_file = "build.yml"
kind = "cad-library-v1"

[save]
forbidden_prefixes = ["build/", ".cache/"]
```

## Normal local flow

```powershell
cad-git status
cad-git start 812
cad-git focus --module ci
# edit/test
cad-git save "work: issue 812"
```

`save` lists the paths it will record, refuses permanent branches,
conflicts, forbidden visible paths and unexpected upstreams, then uses a normal
commit and normal push. It never force-pushes or rewrites history.

If the commit succeeded but the push failed, running `save` again may retry
publication of the already-local commit.

## Template-first adoption

Each command slice is proved on `template.cad.library/dev` before the complete
workflow is promoted to stable template `main` and only then adopted by Forge.

See `AGENTS.md`, `docs/requirements.md`, `docs/architecture.md`,
`docs/development.md` and `docs/plan.md`.
