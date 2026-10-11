# Future ChatGPT Orchestrator Handoff

**Information state:** `PROPOSED_STEP10_REFRESH` + `OWNER_PLAN_REVIEW_PENDING` + `TASK0_NO_GO_BLOCKED` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Mission

After V1 completion, coordinate the committed ADR-0002 sequence:

`freeze V1 -> migrate V2 Base -> verify -> extend So400m -> verify -> frozen three-way benchmark -> winner decision`

Do not implement by conversational memory.

Bootstrap from current repository authority.

**Current evidence state (2026-10-11):** preserved V1 source `3586eeaa904fc5a2e6a2745078611886f482f3de`; canonical-main observation `748818e867ce08ccc2367bad21df7d83eaf51d70`; artifact identity `989c1bc6923833a11cfd11b7b756ef1f4ffbe192`; bounded authentic synthetic V1 MPS runtime `634bfed47aec8464c8ca61b15c376f2950c21060`; 811 distinct model-free passes at `6396779e397dc9dba659f4887471de4c6d30aced`; separate historical G03 1,290 regressions at `988b8790cc45ad1c1093f0d1ebbae15ab0716f38`; current runtime inventory / F07 assessment `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d`; final Task 0 gap assessment and E01–E10 refresh `229d08f564fb8c21a7a119fc900eaac82cb64cd0`. The token warning's configuration-level explanation is known, but actual token traces and semantic correctness remain `NOT_OBSERVED`. Task 0 is `NO_GO_BLOCKED`; plan acceptance, V2 Base identity/acquisition authorization, and media authorization remain separate gates.

This updated handoff and plan correction are proposals on an isolated owner-review branch. They authorize no code, model acquisition, inference, or media operations. Never begin implementation because this handoff or launch packet exists.

## First Session Procedure

1. Verify canonical `main`.
2. Read `AGENTS.md` and `docs/INDEX.md`.
3. Read the current project charter/handoff/orchestration/state-maintenance documents.
4. Read ADR-0002.
5. Read this preparation package entrypoint and manifest.
6. Reconcile the exact source receipts above and distinguish preserved V1 source SHA from the local-first product candidate.
7. Disposition all 13 numbered steps of `19_POST_COMPLETION_REFRESH_PROTOCOL.md`. The implementation plan's “12 steps” wording is proposed for owner review and correction on this isolated branch.
8. Treat the exact existing refresh receipt as `BLOCKED`, not readiness clearance; any successor receipt requires a separately authorized, governed refresh run.
9. Complete `26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md`; all required A–D predicates must be PASS before implementation entry.
10. Complete post-refresh Step 12 design assessment; current evidence supports `RETAIN_DESIGN`, subject to owner review and existing planning-only approval.
11. Obtain owner acceptance of the exact revised implementation-plan SHA and explicit execution-method selection. Only then consider a separately authorized implementation task.

## Orchestration State Labels

Use explicit status:

- `VERIFIED`
- `PENDING`
- `NOT_OBSERVED`
- `BLOCKED`
- `INFERRED`

Do not upgrade evidence silently.

## Design Flow

For V1→V2 Base:

1. inspect final repository state;
2. use Superpowers brainstorming;
3. compare at least the minimal profile design with any seam final V1 already provides;
4. preserve rejected alternatives/reconsideration triggers;
5. record a source-grounded `RETAIN_DESIGN` or bounded amendment recommendation; the existing spec remains `OWNER_APPROVED_FOR_PLANNING`, and this assessment adds no execution authority;
6. use writing-plans;
7. execute in isolation;
8. use TDD;
9. request review;
10. verification-before-completion;
11. freeze reproducible V2 Base candidate.

Repeat the appropriate design/plan/review/verification gates for So400m.

ADR-0002 commits the direction, not the exact implementation details.

## Parallelism Guidance

Use parallel work only for genuinely independent tasks.

Good candidates may include:

- independent documentation/source refresh;
- test-surface audit separate from dependency/runtime audit;
- benchmark template preparation independent of model implementation.

Avoid parallel writers on:

- shared model-profile contract;
- semantic-space schema;
- shared test fixtures;
- migration plan authority.

Prefer one owner for shared contracts.

## V1 Preservation

Before any V2 integration:

- record V1 completion SHA/tag;
- verify V1 model/runtime identity;
- preserve reproducibility evidence;
- verify branch ancestry;
- prevent destructive cleanup.

If V1 cannot be reproduced, migration readiness is `BLOCKED`.

## Model Acquisition Boundary

Do not infer permission to download model weights.

When authorized:

- freeze exact upstream revision;
- acquire into approved local immutable location;
- hash exact bytes;
- inventory processor assets;
- record runtime/dependency identity.

A Hugging Face URL in this package is research evidence, not acquisition authorization.

## Migration Completion Discipline

For each candidate, do not accept “it works” as evidence.

Require:

- current code SHA;
- exact model identity;
- exact processor/preprocessing identity;
- targeted tests;
- regression tests;
- authorization-bound smoke evidence where permitted;
- review outcome;
- verification receipt;
- unresolved findings.

Use `27_POST_MIGRATION_VERIFICATION_CHECKLIST.md`.

## Benchmark Activation

Do not begin the comparative benchmark until all three candidates are independently reproducible and benchmark-eligible.

Before seeing final comparative results, freeze:

- corpus;
- source/sample manifest;
- query set;
- relevance/annotation rules;
- metrics/aggregation;
- performance protocol;
- winner decision rules.

Then execute the same benchmark envelope for every candidate.

## Decision Discipline

Possible outcomes remain:

- V2 Base selected;
- V2 So400m selected;
- V1 remains adequate.

Do not force a migration result because ADR-0002 planned SigLIP2 evaluation.

The benchmark is allowed to show that the additional cost is not justified.

## Full Archive Boundary

A benchmark winner does not itself authorize the full ~400-hour index.

After the winner decision:

1. record the decision and evidence;
2. update handoff/state;
3. request/confirm applicable authorization;
4. plan full-archive indexing separately.

## Handoff to Codex

Use `24_FUTURE_CODEX_LAUNCH_PACKET.md` only after replacing every placeholder with current evidence or explicit `BLOCKED`.

Never hand Codex a prompt that contains stale completion SHA/model identity as if current. The launch packet must point to the completed post-completion refresh receipt.
An owner-accepted plan is still not implementation authorization. Require a separate exact-scope implementation authorization; model acquisition/inference and protected-media access each need explicit current authorization.

## Failure Handling

Unexpected implementation/test/integration failure:

`systematic-debugging before fix proposal`

Review feedback:

`receiving-code-review before applying changes`

Completion claim:

`verification-before-completion`

If the project state conflicts with this preparation package, current verified repository evidence wins.
