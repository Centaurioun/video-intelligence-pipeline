# Future Codex Launch Packet — SigLIP2 Migration

**Information state:** `TEMPLATE` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Use Condition

Do not use this packet to start implementation until:

- V1 completion is verified and frozen;
- `19_POST_COMPLETION_REFRESH_PROTOCOL.md` has been completed;
- `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md` has no blocking items;
- current migration design has passed Superpowers brainstorming approval;
- a current implementation plan exists;
- any model acquisition or real-media execution has its own explicit authorization.

## Fill Before Launch

Replace these placeholders from current repository evidence:

- `<V1_COMPLETION_SHA>`
- `<V1_COMPLETION_TAG_OR_NONE>`
- `<CURRENT_MAIN_SHA>`
- `<APPROVED_MIGRATION_DESIGN_PATH>`
- `<CURRENT_IMPLEMENTATION_PLAN_PATH>`
- `<V2_BASE_FROZEN_REVISION_OR_BLOCKED>`
- `<V2_BASE_WEIGHTS_SHA256_OR_BLOCKED>`
- `<AUTHORIZED_MODEL_ROOT_OR_BLOCKED>`
- `<POST_COMPLETION_REFRESH_RECEIPT_PATH>`

Do not invent a missing value.

## Codex Prompt Template

```text
You are implementing the post-completion SigLIP2 migration for
Centaurioun/video-intelligence-pipeline.

AUTHORITATIVE START:
- V1 completion SHA: <V1_COMPLETION_SHA>
- V1 completion tag: <V1_COMPLETION_TAG_OR_NONE>
- current canonical main: <CURRENT_MAIN_SHA>

READ FIRST, IN ORDER:
1. AGENTS.md
2. docs/INDEX.md
3. current docs/project/00_PROJECT_CHARTER.md
4. current docs/project/01_CURRENT_STATE_AND_HANDOFF.md
5. current docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
6. docs/project/STATE_MAINTENANCE_PROTOCOL.md
7. docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md
8. docs/migrations/siglip2-post-completion/00_README_AND_ENTRYPOINT.md
9. docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md
10. docs/migrations/siglip2-post-completion/19_POST_COMPLETION_REFRESH_PROTOCOL.md
11. <POST_COMPLETION_REFRESH_RECEIPT_PATH>
12. docs/migrations/siglip2-post-completion/07_MIGRATION_SURFACE_SNAPSHOT.md
13. docs/migrations/siglip2-post-completion/08_HARDCODE_AND_ASSUMPTION_REGISTER.md
14. docs/migrations/siglip2-post-completion/09_PRESERVE_BOUNDARIES.md
15. docs/migrations/siglip2-post-completion/10_TARGET_MODEL_PROFILE_DESIGN.md
16. docs/migrations/siglip2-post-completion/11_V1_TO_V2_BASE_RUNBOOK.md
17. docs/migrations/siglip2-post-completion/14_TEST_AND_ACCEPTANCE_MATRIX.md
18. <APPROVED_MIGRATION_DESIGN_PATH>
19. <CURRENT_IMPLEMENTATION_PLAN_PATH>

Treat the repository at <V1_COMPLETION_SHA>, the refreshed current-main evidence, and the completed receipt at <POST_COMPLETION_REFRESH_RECEIPT_PATH> as authority over pre-completion snapshot paths. If that receipt is missing or BLOCKED, do not begin migration implementation.

TASK:
Implement ONLY the approved V1 Base -> V2 Base migration plan.

MANDATORY:
- use isolated branch/worktree;
- use test-driven-development for every behavior change;
- preserve V1 reproducibility;
- keep semantic spaces isolated;
- preserve source-native PTS/timebase and evidence rules;
- preserve authorization-before-real-runtime behavior;
- do not broaden into editing/render/QC refactors;
- do not implement So400m behavior beyond already-approved dimension/profile
  preparation needed by the V2 Base design;
- request code review before integration;
- run verification-before-completion before any DONE claim.

MODEL ACQUISITION:
V2 Base frozen revision: <V2_BASE_FROZEN_REVISION_OR_BLOCKED>
V2 Base weights SHA256: <V2_BASE_WEIGHTS_SHA256_OR_BLOCKED>
authorized local model root: <AUTHORIZED_MODEL_ROOT_OR_BLOCKED>

If any required model identity/authorization value is BLOCKED, do not
download, infer, or substitute it. Complete all dependency-safe code/test
work that remains authorized, then report BLOCKED precisely.

DO NOT:
- modify protected/archive media;
- run the 400-hour archive;
- claim benchmark superiority;
- mix V1 and V2 vectors;
- infer VFR frame positions from seconds × nominal FPS;
- force push, hard reset, git clean, or destructively rewrite history.

Return exact branch/worktree, base SHA, final SHA, files changed, tests run,
verification evidence, unresolved blockers, and whether the candidate is
ready for independent review.
```

## After V2 Base Completion

Do not reuse the same prompt unchanged for So400m.

Create a second launch from:

- the verified V2 Base candidate SHA;
- refreshed `12_V2_BASE_TO_SO400M_RUNBOOK.md`;
- exact frozen So400m model contract;
- current plan and authorization.

## Why This Packet Is a Template

Pre-completion paths and runtime facts may change.

The packet intentionally contains placeholders so a future agent cannot mistake today's snapshot for the final V1 migration base.
