# tool.cad.git-project plan

This file contains only unfinished work.

## Stable distribution

Prepare a stable tool version for library/Forge consumers.

- decide the light repository release/tag path using the matching tool template;
- publish a stable version only from a green `main`;
- update consumer templates to use that stable version instead of an arbitrary
  moving-main SHA.

## Consumer checkpoint

After the stable version exists:

- qualify it in `template.cad.library`;
- keep Forge adoption blocked until the template's stable `main` is green.

No new command surface is currently planned unless a consumer acceptance test
exposes a missing workflow operation.
