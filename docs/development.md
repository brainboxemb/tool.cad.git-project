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

## Consumer testing

Changes to workflow semantics should be covered at two levels where relevant:

1. pure/unit tests for decision and configuration behavior;
2. temporary real-Git repository tests for observable Git behavior.

A consumer-specific integration pattern is not complete merely because these
package tests pass. For Forge/library use, the configuration and VS Code
integration must also be proven in `template.cad.library` before Forge adopts
it.

## Fix-forward rule

If CI fails after a normal direct-main push, preserve history and repair the
defect in a follow-up commit on `main`.

Do not use destructive reset or force-push as routine cleanup.
