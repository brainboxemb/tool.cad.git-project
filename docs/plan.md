# tool.cad.git-project plan

This file contains only unfinished work.

## Stable distribution

After issue #6 is green on `main`:

1. publish annotated tag `v0.1.0` using the repository-owned release command;
2. verify the tag resolves to the current green `main`.

## Consumer checkpoint

After `v0.1.0` exists:

1. replace the temporary raw-SHA pin in `template.cad.library/dev` with
   `v0.1.0`;
2. qualify the developer workflow against that stable tag;
3. keep Forge adoption blocked until the template's stable `main` is green.

No new command surface is currently planned unless a consumer acceptance test
exposes a missing workflow operation.
