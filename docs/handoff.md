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

Current accepted command surface:
- cad-git status
- cad-git start <issue>
- cad-git focus ...
- cad-git save <message>
- cad-git pr
- cad-git finish
- cad-git recover [--issue <issue>]

Safety is the product contract:
- preserve local tracked and untracked work;
- permanent consumer branches update only by fast-forward;
- no reset --hard, rebase or force-push as a normal path;
- save commits/pushes only short-lived work branches;
- finish never chooses or performs a merge and only posts the consumer-owned
  integration comment after green checks;
- recover only handles explicitly safe wrong-branch and behind-only cases and
  refuses conflicts/divergence.

Git-only commands require Python 3.11+ and Git. pr/finish additionally use the
official authenticated GitHub CLI (gh).

Repository infrastructure is template-first. Light tool infrastructure is
proved in template.cad.tool-project. Every Forge/library consumer integration
is proved in template.cad.library before Forge adoption.

Current checkpoint:
1. the full command surface is green on tool main;
2. template.cad.library has accepted status/start/focus/save/pr/finish on dev;
3. recovery must be accepted there next;
4. then promote the complete template developer workflow from dev to stable
   main through the existing /merge policy;
5. tag/release this tool and pin that stable version in the template;
6. only then adopt the stable template pattern in lib.py.solidcraft.forge.

Do not bypass the template step and do not point Forge directly at an arbitrary
moving main commit.
```
