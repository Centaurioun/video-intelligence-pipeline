# Gate-0 Revision-18 Implementation Plan v4 — Independent Review Intake

Date: 2026-09-23

## Frozen v4 review subject

Review exactly:

- subject commit: `3eda880caf261569c5bb2cad385ec0b9cda481a2`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v4.md`
- plan blob: `fc5599caeaabe32878e1b56de75207265bad3b59`
- author verification path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v4/author-final-verification.md`
- author verification blob: `ddd21ffad01bd9d728c7211835def923af0b8c68`

Later metadata-only freeze:

- commit: `1af49f9f13f1980c67e7fe89bcbdb97d12686636`
- freeze path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v4/candidate-freeze-record.md`
- freeze blob: `03790c519624eed39689cc33ef5370e11edc1b74`

The freeze commit is NOT the review subject.

## Failed predecessor plan

v3:
- subject: `753a98f59e9f1e7ca3f3772de1b6b6dee80e410b`
- plan blob: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`

Binding v3-review convergence:

- commit: `637d0c6b219ca3c1ab2fbde5b96d923357be4589`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v3-review-v1/moderator-convergence-and-v4-remediation-direction.md`
- blob: `138e1ac64839d76a1177baae6f05ac39523d27ba`

## Final approved design authority

- Revision-18 design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current evidence state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## Independent moderator preflight

Structural verification:

- v4 author branch resolves exactly to freeze commit `1af49f9f13f1980c67e7fe89bcbdb97d12686636`;
- v3 subject → v4 review subject is one commit ahead / zero behind with exact v3 merge base;
- only two tracked paths are added through the v4 subject:
  - v4 plan;
  - v4 author verification memo;
- subject → freeze is one metadata-only commit adding only the freeze record;
- v1/v2/v3 plans remain byte-identical at their known blobs;
- canonical main and Gate-0 controller remain at their previously verified heads.

Exact blobs verified:

- v4 plan: `fc5599caeaabe32878e1b56de75207265bad3b59`
- author memo: `ddd21ffad01bd9d728c7211835def923af0b8c68`
- freeze record: `03790c519624eed39689cc33ef5370e11edc1b74`
- v1: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- v2: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`
- v3: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`

Mechanical preflight over exact v4 plan:

- 16 implementation tasks;
- all declared dependencies point to earlier tasks;
- Tasks 1–15 each contain RED command/reason, GREEN command/result, git-add and commit;
- V4-01 through V4-13 closure-map entries are present;
- all 30 oracle records A01–A07/B01–B16/C01–C07 are concretely instantiated;
- stable census is represented by 21 plan-owned executable descriptors;
- Tier-1 named contracts = 21;
- plan-owned FV1 expansion claims exactly 798 expected new node ids;
- exact interface manifest contains verifier repository context, anchored S1, shell IR, census/oracle/adversarial descriptor surfaces;
- production P20 closed set remains verifier-owned;
- v4 adversarial mapping binds domain → builder → governing callable → observation probe before implementation registry exists;
- raw work-marker scan found no TODO/TBD/FIXME/XXX; angle-bracket-like occurrences are schema/prose metavariables or XML fixture bytes, not unresolved work markers.

These are preflight observations only and are NOT independent certification.

## Review strategy

This review is deliberately limited to V4-01…V4-13, V4-N01 and regression of already accepted closures. Do NOT reopen unrelated architecture or propose stylistic redesign.

Run three independent lanes concurrently.

### V4R-1 — helper/type/interface/shell contract closure

Primary targets:
- V4-N01;
- V4-01 helper/fixture manifest;
- V4-02 shared type/callable manifest;
- V4-03 shell data-flow IR;
- V4-07 FV8 complete plan-owned interface manifest;
- repository fit, task graph and TDD regression.

### V4R-2 — FV1/FV2/FV3 final-verification closure

Primary targets:
- V4-04 exact plan-owned new test inventory;
- V4-05 per-node historical regression equivalence;
- V4-06 transitive side-effect effect graph;
- Task-16 FV1–FV8 repeatability/non-runtime honesty.

### V4R-3 — provenance/census/oracle/adversarial security closure

Primary targets:
- V4-08 anchored S1 provenance;
- V4-09 exact handle-instance provenance;
- V4-10 verified repository context;
- V4-11 stable-census behavioral descriptors;
- V4-12 exact 30 oracle records;
- V4-13 316 external-observation mapping;
- regression of V3 closed M1R/Mach-O/P20/row21/capability-event surfaces.

All lanes review exactly `3eda880caf261569c5bb2cad385ec0b9cda481a2`
and require plan blob `fc5599caeaabe32878e1b56de75207265bad3b59`.

Each lane writes only its own memo.

No plan/spec/ruling/code/test/schema mutation.
No implementation or restricted runtime activity.
