# V1 Completion and Migration Readiness Checklist

**Information state:** `TEMPLATE` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Usage

Complete this checklist after V1 completion and after running `19_POST_COMPLETION_REFRESH_PROTOCOL.md`.

Status values:

- `PASS`
- `FAIL`
- `BLOCKED`
- `NOT_APPLICABLE`

A required `FAIL` or `BLOCKED` prevents migration implementation.

## A. V1 Completion Identity — Required

- [ ] **A01** V1 completion is explicitly verified, not inferred from an agent summary.
- [ ] **A02** Exact V1 completion SHA recorded.
- [ ] **A03** Optional tag/release identity recorded or explicitly `NOT_APPLICABLE`.
- [ ] **A04** Candidate ancestry verified against canonical repository history.
- [ ] **A05** No unresolved dirty/uncommitted state is required for reproduction.
- [ ] **A06** Exact V1 model ID recorded.
- [ ] **A07** Exact V1 model revision recorded.
- [ ] **A08** V1 weights digest recorded.
- [ ] **A09** V1 processor/preprocessing identity recorded.
- [ ] **A10** V1 semantic-space ID recorded.

## B. V1 Verification — Required

- [ ] **B01** Final relevant V1 test suite command recorded.
- [ ] **B02** Final relevant V1 tests pass or every pre-existing failure is explicitly understood.
- [ ] **B03** V1 local runtime evidence required for later benchmark remains available.
- [ ] **B04** V1 candidate remains reproducible without V2 code/model state.
- [ ] **B05** No V1 evidence needed for benchmark was destructively removed.

## C. Preparation Refresh — Required

- [ ] **C01** Current `AGENTS.md` reviewed.
- [ ] **C02** Current project handoff/state docs reviewed.
- [ ] **C03** ADR-0002 confirmed not superseded.
- [ ] **C04** `03_V1_BASELINE_SNAPSHOT.md` refreshed.
- [ ] **C05** `07_MIGRATION_SURFACE_SNAPSHOT.md` refreshed.
- [ ] **C06** `08_HARDCODE_AND_ASSUMPTION_REGISTER.md` refreshed.
- [ ] **C07** `13_DEPENDENCY_RUNTIME_COMPATIBILITY.md` refreshed.
- [ ] **C08** `14_TEST_AND_ACCEPTANCE_MATRIX.md` mapped to final tests.
- [ ] **C09** `18_STALENESS_AND_REVERIFY_REGISTER.md` reconciled.
- [ ] **C10** external evidence/source receipts refreshed.
- [ ] **C11** a completed post-completion refresh receipt exists from `30_post-completion-refresh-receipt-template.yaml` and is bound to the exact V1 completion SHA.

## D. Current Migration Design — Required

- [ ] **D01** Final V1 architecture compared with `10_TARGET_MODEL_PROFILE_DESIGN.md`.
- [ ] **D02** Duplicate/unnecessary abstraction avoided.
- [ ] **D03** Current Superpowers brainstorming completed.
- [ ] **D04** Migration design explicitly approved.
- [ ] **D05** Current writing-plans implementation plan exists.
- [ ] **D06** Planned work does not widen unrelated temporal/edit/render/QC scope.
- [ ] **D07** Shared-contract writer ownership/isolation strategy is explicit.

## E. V2 Base Model Identity — Required Before Real V2 Execution

- [ ] **E01** Model acquisition explicitly authorized.
- [ ] **E02** Exact immutable V2 Base revision selected.
- [ ] **E03** Exact local weights digest calculated.
- [ ] **E04** Processor/tokenizer asset inventory recorded.
- [ ] **E05** Processor digest calculated.
- [ ] **E06** Image-preprocessing digest calculated.
- [ ] **E07** Exact output dimension verified from frozen checkpoint/runtime.
- [ ] **E08** Full text preprocessing contract recorded.
- [ ] **E09** Local model root is approved/canonical.
- [ ] **E10** No mutable upstream `main` identity is being used as runtime authority.

If acquisition is intentionally delayed while code-only work proceeds, mark E items `BLOCKED` and constrain the implementation plan accordingly.

## F. Runtime / Dependency Identity — Required Before Real V2 Execution

- [ ] **F01** Python version/executable recorded.
- [ ] **F02** Transformers exact version recorded.
- [ ] **F03** PyTorch exact version recorded.
- [ ] **F04** NumPy/Pillow/tokenizer dependencies recorded.
- [ ] **F05** MPS availability/fallback environment recorded where relevant.
- [ ] **F06** FFmpeg/ffprobe identity recorded where indexing uses them.
- [ ] **F07** exact dependency lock/receipt exists.
- [ ] **F08** offline/local-only loader probe passes under the frozen environment.

## G. Authorization — Required When Applicable

- [ ] **G01** model acquisition authorization is current.
- [ ] **G02** protected/archive-media execution authorization is current before real media use.
- [ ] **G03** network/provider/cloud behavior remains within explicit authorization.
- [ ] **G04** full-archive indexing is still deferred.
- [ ] **G05** no Gate promotion is being inferred.

## H. Go / No-Go

Migration may start only if:

- all required A–D items are `PASS`;
- E–G items required by the first planned execution step are `PASS`;
- any deferred E–G item is explicitly represented as a hard boundary in the plan.

### Decision

- [ ] `GO_FOR_AUTHORIZED_MIGRATION_SCOPE`
- [ ] `NO_GO_BLOCKED`

### Evidence fields

```text
v1_completion_sha:
current_main_sha:
post_completion_refresh_receipt:
migration_design:
implementation_plan:
model_acquisition_authorization:
real_media_authorization:
blocking_items:
reviewer:
decision_date:
```
