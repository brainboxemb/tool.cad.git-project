# Agent guidance

## Purpose

`tool.cad.git-project` owns the small local Git/GitHub workflow used by the
SolidCraft/CAD repository family.

Keep it focused. It makes repository work safer and easier for a human or local
Codex agent; it does not become a second CI system or a generic dependency
manager.

## Start work

Before changing behavior:

1. read `README.md`;
2. read `docs/requirements.md`;
3. read `docs/architecture.md`;
4. read `docs/development.md`;
5. read `docs/plan.md`;
6. inspect the consumer repository whose workflow is being changed.

## Repository development model

This repository uses the light CAD tool model proven in
`template.cad.tool-project`.

The only permanent source branch is `main`.

Normal maintainer work may be done directly on `main` when:

- the change is bounded and understood;
- the working tree is clean before starting;
- the local test gate is green before commit/push;
- remote failures are repaired forward.

Use a short-lived branch/PR only when the change itself benefits from separate
review or isolation. Do not introduce permanent `dev`, `exp`, `build.yml`,
promotion or merge-policy machinery unless an accepted requirement first shows
the light model is insufficient.

## Tests

The normal local gate is:

```text
python -m unittest discover -s tests -v
```

Keep it cheap enough to run for every normal change.

CI repeats the same tests on Windows and Ubuntu.

## Language

Repository-maintained engineering text, code comments, issue/PR text and commit
messages are written in English. User/chat interaction follows the user's
language.

Use literal Git terminology where it improves precision, but prefer plain
action names such as `status`, `start`, `save`, `pr`, `finish` and
`recover`.

## Ownership

This repository may own:

- local repository-state inspection;
- safe Git branch preparation;
- generic Git/GitHub actions shared by the covered CAD repositories;
- the small `cad-git.toml` consumer contract;
- cross-platform local behavior and tests.

It must not own:

- Forge compiler/API behavior;
- product CAD behavior;
- CAD build/verification execution;
- consumer merge-method decisions;
- release publication semantics;
- generic dependency/bootstrap/Moon behavior from `tool.git-project`.

Consumer repositories own their branch names, permanent lanes, focused build
configuration and merge/release policy. The tool reads explicit
machine-readable configuration; it must not parse executable policy out of
prose in `AGENTS.md`.

## Template-first adoption

Repository infrastructure is proven in the appropriate template before a real
consumer adopts it.

For this tool repository, light repository infrastructure comes from
`template.cad.tool-project`.

For Forge/library consumer integration, prove the `cad-git` configuration and
VS Code workflow in `template.cad.library` before changing Forge itself.

## Safety

Safety is a product requirement.

- Never discard uncommitted user work.
- Never use `reset --hard` as a normal recovery path.
- Never force-push a permanent branch.
- Never rebase a shared permanent branch.
- Permanent-base updates use fast-forward only.
- Refuse ambiguous states instead of guessing.
- Do not choose squash/merge/rebase for integration; request the consumer's
  policy-owned integration path.
- Keep read-only commands truly read-only.

A failed safe operation should leave the repository in a state that a user can
understand and recover from.

## Implementation

- Python 3.11+ standard library is the runtime baseline.
- Avoid runtime package dependencies unless a demonstrated need outweighs the
  setup cost.
- Keep Git subprocess calls behind `cad_git.git.GitRepo`.
- Keep policy parsing in `cad_git.config`.
- Keep workflow decisions testable without running Git where practical.
- Add real temporary-repository tests for behavior that depends on Git itself.
- Preserve Windows and POSIX support.

## Change discipline

Extend the command surface in small vertical slices. Do not add `save`,
`pr`, `finish`, `recover`, release or focus-editing semantics until their
safety contract is explicit and tested.
