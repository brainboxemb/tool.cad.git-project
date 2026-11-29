# Development

## Normal repository work

This repository follows the light main-only model from
`template.cad.tool-project`.

Normal maintainer work starts from current `main`:

```text
git switch main
git pull --ff-only
```

Make one bounded change and run:

```text
python -m unittest discover -s tests -v
```

When green, commit and push to `main`.

The command/tooling implemented by this repository may manage much more complex
consumer branch models. That does not mean this repository needs those lanes
for its own development.

## Optional branch/PR

Use a temporary branch when a change needs separate review, experimentation or
CI evidence before it reaches `main`.

That is an exception path. Do not turn it into a permanent `dev` branch.

## Stable release

The project uses the light release contract from
`template.cad.tool-project`.

After the intended static version is committed and `main` CI is green,
comment on the release issue:

```text
/release v0.1.0
```

The repository-owned Release workflow reruns the cheap unit-test gate and
creates only the annotated tag when the command version matches
`pyproject.toml` and the checkout is current `main`.

Repeating the same command is safe when that tag already points to the same
commit.

## Consumer testing

Changes to workflow semantics should be covered at two levels where relevant:

1. pure/unit tests for decision and configuration behavior;
2. temporary real-Git repository tests for observable Git behavior.

Forge/library integration remains template-first in
`template.cad.library`.

## Fix-forward rule

If CI fails after a normal direct-main push, preserve history and repair the
defect in a follow-up commit on `main`.

Do not use destructive reset or force-push as routine cleanup.
