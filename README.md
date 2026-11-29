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
cad-git recover [--issue <issue>]
```

The tool is designed so a user or local Codex agent does not need to remember
routine raw Git sequences.

## Recovery examples

If you accidentally edit while still on `main` or `dev`:

```powershell
cad-git recover --issue 812
```

The tool preserves tracked/untracked work, creates the issue branch from the
configured current development base, reapplies the work and removes the
recovery stash only after success.

For a clean branch that is merely behind its expected remote:

```powershell
cad-git recover
```

This fetches and fast-forwards only. Diverged history, conflicts, ahead-only
shared history and dirty short-lived work are deliberately refused.

No recovery command uses `reset --hard`, rebase or force-push.

GitHub `pr`/`finish` additionally require authenticated official `gh`.
`finish` only posts the consumer-configured integration comment such as
`/merge`; it never performs the merge itself.

## Stable distribution

This repository follows the light tool release contract. With version metadata
already committed on green `main`, comment on the release issue:

```text
/release v0.1.0
```

The Release workflow reruns the unit tests and creates an annotated stable tag
only when that command matches `pyproject.toml` and current remote `main`.

Consumer integration is still proved in `template.cad.library` before Forge
adoption.
