# tool.cad.git-project plan

This file contains only unfinished work.

## Consumer checkpoint

1. replace the temporary raw-SHA pin in `template.cad.library/dev` with
   stable tag `v0.1.0`;
2. qualify the complete developer workflow against that stable tag;
3. integrate the qualified template `dev -> main` through its repository-owned
   merge policy;
4. keep Forge adoption blocked until stable template `main` is green;
5. then adopt the same stable template pattern in
   `brainboxemb/lib.py.solidcraft.forge`.

No new command surface is currently planned unless a consumer acceptance test
exposes a missing workflow operation.
