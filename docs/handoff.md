# Handoff

Use this repository as the executable owner for safe local Git/GitHub workflow
used by the SolidCraft/CAD repository family.

Copyable handoff message:

```text
You are continuing work on brainboxemb/tool.cad.git-project.

This repository follows the light main-only repository model from
template.cad.tool-project. Normal maintainer work may happen directly on main
after the local test gate is green.

Start by reading AGENTS.md, README.md, docs/requirements.md,
docs/architecture.md, docs/development.md and docs/plan.md.

Keep the command surface small and safety-driven. Preserve local work, update
permanent consumer branches only by fast-forward, and never choose a consumer's
merge method.

Repository infrastructure is template-first. Light tool infrastructure is
proved in template.cad.tool-project. Forge/library consumer integration must be
proved in template.cad.library before Forge adoption.
```
