# Gate-3 Selected-Candidate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and statically certify one Gate-3 selected candidate from Candidate A `b8af3378da7c9b84a07573f5c71ca03ae86f1087` by closing FR-01–FR-15 with maximum dependency-safe parallelism, then freeze an exact SHA for a separate fresh runtime-certification epoch.

**Architecture:** One fresh DeepSeek Harness root acts as Gate-3 controller/scheduler/integrator. It maintains a continuous rolling READY frontier, delegates bounded RED/implementation/review work to separate-context children, integrates only independently verified candidate SHAs, and keeps all durable state in Git. Runtime certification is a later fresh-root epoch and is not performed by the implementation root.

**Tech Stack:** Python, repository-local Gate-3 modules/tests/schemas, shell runner scripts, Git worktrees/branches, synthetic local media fixtures, local FFmpeg/ffprobe only where later runtime tasks explicitly require them.

**Spec:** `docs/superpowers/specs/2026-09-14-gate3-selected-candidate-orchestration-design.md`

## Global Constraints

- Selected implementation base is exactly `b8af3378da7c9b84a07573f5c71ca03ae86f1087`.
- Selected branch is exactly `experiment/gate3-selected-candidate-v1`.
- Final reconciliation authority is `79b8b5262d0aeee26944e651832eac31c7457765`.
- Gate-3 entry maturity remains `M1_CONTRACTED`.
- T1–T11 and canonical evidence classes are frozen.
- No protected/archive media, production editing/export, provider/cloud inference, model download/change, or Gate promotion.
- One active same-Gate writer controller.
- Writer children require exclusive writable paths or isolated temporary worktrees.
- Root alone integrates accepted candidate work.
- Every behavior-changing repair uses observed RED → GREEN → REFACTOR.
- Unexpected failures use systematic debugging before fixes.
- Reviews and completion claims use fresh exact-SHA evidence.
- No target-Mac runtime certification before all static repairs and frozen-SHA static certification pass.

---

## File structure and ownership map

Existing Candidate-A implementation surfaces used by this plan include:

- temporal/source: `src/gate3/container.py`, `pts.py`, `ordinal.py`, `temporal.py`, `refinement.py`, `evidence.py`, `verify.py`, `mapping.py`
- ingress/schema: `src/gate3/ingress.py`, `schema_subset.py`, `schemas/gate3/*.json`
- run/certification: `src/gate3/runmanifest.py`, `lease.py`, `receipt.py`, `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`, `scripts/make-gate3-receipt.py`
- editorial/QC: `src/gate3/editorial.py`, `plan.py`, `prerevision.py`, `relations.py`, `placement.py`, `qc.py`
- render/E2E: `src/gate3/render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`
- tests: `tests/gate3/**`
- schemas: `schemas/gate3/**`

The root recomputes the actual file-collision matrix from the selected base before spawning writers. This map authorizes no concurrent overlapping writers.

## Rolling-frontier scheduler contract

The ledger tracks each task as `PLANNED`, `READY_RED`, `RED_PROVEN`, `READY_WRITE`, `ACTIVE_WRITE`, `READY_REVIEW`, `READY_INTEGRATE`, `BLOCKED`, `DONE`.

A task becomes `READY_WRITE` only when:
1. authority/dependencies are satisfied;
2. required RED evidence exists;
3. writable ownership is conflict-free.

A completed writer does not block unrelated tasks from continuing through the frontier.

---

### Task 0: Root preflight, authority binding and portable bootstrap

**Files:**
- Create on selected branch: `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md`
- Copy from the current controller execution package: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`
- Copy: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`
- Copy: `docs/superpowers/specs/2026-09-14-gate3-selected-candidate-orchestration-design.md`
- Copy: `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`
- Copy: `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md`
- Copy: `src/gate3/AGENTS.md`
- Copy: `tests/gate3/AGENTS.md`
- Copy: `schemas/gate3/AGENTS.md`

**Interfaces:**
- Consumes: exact controller authority SHA supplied in the start prompt; Candidate-A base `b8af3378da7c9b84a07573f5c71ca03ae86f1087`.
- Produces: isolated selected integration worktree, initialized ledger, exact execution-package snapshot.

- [ ] Verify permanent Gate-3 controller worktree, branch, clean/preserved state, and exact prompt-supplied controller authority SHA.
- [ ] Verify local `.agents/skills/video-intel-orchestrator/SKILL.md`; if absent, record `NOT_OBSERVED` and continue under Harness authority.
- [ ] Verify Harness Goal, goal-round and subagent/delegation capabilities before relying on them.
- [ ] Create `experiment/gate3-selected-candidate-v1` exactly from `b8af3378da7c9b84a07573f5c71ca03ae86f1087` in a temporary selected integration worktree.
- [ ] Copy the portable execution-package files listed above into the selected branch without importing unrelated controller-branch code.
- [ ] Create run ledger with exact selected base, execution-package source SHA, tool/runtime preflight, child capability state, and initial maturity `M1_CONTRACTED`.
- [ ] Run baseline static tests: `python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v`; then run `bash scripts/run-gate3-suite.sh`. Record exit codes and failures; do not mislabel an inherited baseline failure as a new repair regression.
- [ ] Commit only the portable bootstrap/ledger artifact set. This commit must not claim any FR repair complete.

### Task 1: Parallel implementation-readiness discovery

**Files:**
- Write only lane memos under `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/`
- Root updates `ledger.md`

**Interfaces:**
- Consumes: portable selected bootstrap SHA.
- Produces: exact dependency DAG, file-collision matrix, RED-test packet and candidate-B port map.

- [ ] Spawn distinct read-only lanes for: temporal authority, mapping, ingress, schemas, verifier/attestation, run/receipt/resources, editorial/relations/QC, render/E2E, and file-ownership collision analysis.
- [ ] Each lane reads only the authority and source files needed for its question and persists a memo.
- [ ] Root independently verifies every memo SHA and changed-path set.
- [ ] Root writes one deduplicated dependency/write-ownership table to the ledger.
- [ ] Root records which RED test tasks can run simultaneously and which production writers must serialize.
- [ ] Do not modify production code in Task 1.

### Task 2: RED packet for FR-01/FR-02/FR-03 temporal authority

**Files:**
- Modify/create focused tests under `tests/gate3/` for refinement, temporal tail, ordinal, container timing and verifier source binding.
- Synthetic fixture metadata/recipes only as needed.

**Interfaces:**
- Consumes: FR-01/02/03 contract and Candidate-A behavior.
- Produces: observed failing tests proving caller-authored C2 authority, wrong source-frame/selected-stream/reorder handling, and tail-state loss.

- [ ] Prepare RED tests for forged caller PTS table/digest/stream against named bytes.
- [ ] Prepare RED tests proving duplicate PTS require distinct retained presentation ordinals.
- [ ] Prepare RED tests for `ctts`/reorder, unsupported edit-list origin and ambiguous timing tracks failing closed.
- [ ] Prepare RED tests for explicit tail uncertainty/derivation state.
- [ ] Run each test on the pre-fix selected SHA and record expected failure reason.
- [ ] Commit RED tests only after correct RED is observed.

### Task 3: Implement FR-01/FR-02/FR-03 temporal authority

**Files:**
- Modify: `src/gate3/refinement.py`
- Modify: `src/gate3/container.py`
- Modify: `src/gate3/pts.py`
- Modify: `src/gate3/ordinal.py`
- Modify: `src/gate3/temporal.py`
- Modify: `src/gate3/evidence.py`
- Modify: `src/gate3/verify.py`
- Update corresponding schemas only through schema-owner coordination.

**Interfaces:**
- Consumes: Task 2 RED tests.
- Produces: byte-bound C2 measurement identity, true presentation ordinal, explicit selected-stream/fail-closed timing semantics, preserved tail state.

- [ ] Run Task 2 RED tests and confirm they still fail for the intended reason before production edits.
- [ ] Implement minimal byte-bound measurement/refinement authority.
- [ ] Separate source-PTS from retained presentation `source_frame`.
- [ ] Bind selected video stream explicitly.
- [ ] Adapt Candidate-B fail-closed timing semantics without porting B's narrow parser as canonical authority.
- [ ] Preserve tail uncertainty/derivation state.
- [ ] Run focused tests to GREEN.
- [ ] Run relevant retained T1–T9 regressions.
- [ ] Refactor without changing frozen semantics.
- [ ] Commit candidate changes and lane memo.

### Task 4: RED packet and implementation for FR-04 T10 mapping

**Files:**
- Modify: `tests/gate3/test_mapping.py`
- Modify: `src/gate3/mapping.py`
- Later-facing render mapping tests may be added but must not implement FR-15 early.

**Interfaces:**
- Consumes: accepted FR-01/02 source coordinate representation.
- Produces: computed exact/quantized/unverified mapping authority.

- [ ] Write a RED test showing caller-forged zero residual cannot manufacture `exact`.
- [ ] Write RED coverage for exact rational identity/affine mapping and bounded nonzero residual.
- [ ] Observe RED on pre-fix mapping behavior.
- [ ] Implement transform-derived sampled round-trip classification.
- [ ] Run mapping tests to GREEN and retain unverified fail-closed behavior.
- [ ] Commit and request fresh review.

### Task 5: Parallel RED packet for FR-05 and FR-10

**Files:**
- `tests/gate3/test_ingress.py`
- schema/contract tests under `tests/gate3/`
- no production/schema edits in RED preparation.

**Interfaces:**
- Consumes: repaired P1 record shapes.
- Produces: M-8/idempotency RED set and normative Appendix-A conformance RED set.

- [ ] In one lane, port Candidate-B M-8 mutation tests as TEST_ONLY and add Cold list/dict enum-shaped malformed cases.
- [ ] In another lane, prepare positive/negative conformance cases for repaired normative schemas.
- [ ] Observe RED failures on the current selected SHA.
- [ ] Integrate only correctly failing tests.

### Task 6: Implement FR-05 ingress hardening

**Files:**
- Modify: `src/gate3/ingress.py`
- Modify: `schemas/gate3/ingress_candidate.json` only if coordinated with Task 7.

**Interfaces:**
- Consumes: Task 5 ingress RED tests.
- Produces: deterministic constrained-field handling and Stage-attempt observation-group identity.

- [ ] Confirm RED.
- [ ] Preserve A's canonical reject/downgrade/original-claim architecture.
- [ ] Add scalar/hashability/type guards before constrained vocabulary membership.
- [ ] Bind observation grouping to canonical Stage idempotency identity.
- [ ] Run focused ingress tests to GREEN.
- [ ] Verify no row-volume/order/producer-authority semantics were introduced.
- [ ] Commit and review.

### Task 7: Implement FR-10 normative schemas/conformance

**Files:**
- Modify: `schemas/gate3/*.json`
- Modify: `src/gate3/schema_subset.py`
- Modify: schema and contract compatibility tests.

**Interfaces:**
- Consumes: repaired record shapes from FR-03/04/05 and frozen design/Appendix A.
- Produces: normative schema set required by later verifier/run/plan/QC repairs.

- [ ] Confirm Task 5 schema RED cases.
- [ ] Restore exact required/optional fields, closed vocabularies and conditionals.
- [ ] Preserve canonical shared-contract blob unchanged.
- [ ] Add negative conformance matrix for missing/extra/invalid-token/conditional violations.
- [ ] Run schema/contract tests to GREEN.
- [ ] Commit and review.

### Task 8: Parallel RED packets for FR-06, FR-08 and FR-09

**Files:**
- verifier/attestation tests;
- run-manifest tests;
- lease/resource/suite-budget tests.

**Interfaces:**
- Consumes: accepted P1/P2 record shapes.
- Produces: three disjoint authority-derived RED sets.

- [ ] Spawn three RED lanes simultaneously: verifier, run-manifest, resource/lease.
- [ ] Verifier RED covers same-path/contradictory identity, wrong subject/digest/stream, missing runtime and contract mismatch.
- [ ] Run-manifest RED covers repeated attempt identity, incomplete digest inventory, non-atomic/incomplete persistence/readback.
- [ ] Resource RED covers inconsistent resource JSON, whole-suite timing, live-vs-stale lock behavior.
- [ ] Observe and persist intended failures.
- [ ] Root integrates RED commits only after verifying path ownership and failure reasons.

### Task 9: Parallel writer frontier for FR-06, FR-08, FR-09

**Files:**
- FR-06 lane: `src/gate3/verify.py`, `src/gate3/evidence.py`, attestation schema, `scripts/verify-gate3.py`
- FR-08 lane: `src/gate3/runmanifest.py`, `scripts/run-gate3-suite.sh`, run-manifest schema
- FR-09 lane: `src/gate3/lease.py`, resource portions of runner/receipt
- shared runner/receipt hunks that collide are root-integrator-owned, not concurrently child-owned.

**Interfaces:**
- Consumes: Task 8 RED sets.
- Produces: complete verifier provenance; exact run identity/durability; resource/recovery evidence.

- [ ] Assign exclusive writer sets after collision scan.
- [ ] Run FR-06/08/09 writers concurrently where disjoint.
- [ ] FR-06: implement complete frozen attestation, independence binding, runtime/tool identity and contract self-check.
- [ ] FR-08: directly adopt only approved B atomic persistence/durable-path utility concepts, wire to A host, complete digest inventory/attempt identity.
- [ ] FR-09: recompute resource consistency, measure whole suite, add bounded stale-owner recovery with concurrency=1.
- [ ] Each lane runs its own focused GREEN/regressions and commits.
- [ ] Spawn fresh reviewers while unrelated writers continue.
- [ ] Root integrates only reviewed candidates in dependency-safe order.

### Task 10: RED packet and implementation for FR-07 receipt claimability

**Files:**
- Modify: `src/gate3/receipt.py`
- Modify: `scripts/make-gate3-receipt.py`
- Modify: receipt/adversarial tests.

**Interfaces:**
- Consumes: integrated FR-06/08/09 plus schema authority.
- Produces: exact candidate/run/suite/evidence-bound receipt semantics.

- [ ] Prepare/port supplementary B2 adversarial tests without replacing A's normative historical exact wrong-byte regression.
- [ ] Add RED cases for wrong selected SHA, fake pass scalar, missing/mismatched manifest and contradictory evidence.
- [ ] Observe RED.
- [ ] Implement manifest-derived claimability and exact evidence references.
- [ ] Adapt B digest/subject/observation/stream equality checks only behind canonical attestation/run binding.
- [ ] Verify all known honest/attack paths.
- [ ] Commit and review.

### Task 11: Parallel RED packets for FR-11, FR-12 and FR-14

**Files:**
- plan/editorial/prerevision tests;
- relation tests;
- QC/evidence tests.

**Interfaces:**
- Consumes: repaired source, mapping, verifier and schema authority.
- Produces: three independent RED surfaces.

- [ ] FR-11 RED: deep immutability, decision/refinement/source mismatch, invalid supersedes, no production authorization.
- [ ] FR-12 RED: incompatible coordinate domains/revisions/streams cannot compare without validated mapping.
- [ ] FR-14 RED: one verified plus one unverified consumed support cannot technical-PASS.
- [ ] Run three lanes concurrently and observe RED.
- [ ] Integrate RED tests after root verification.

### Task 12: Parallel writers for FR-11, FR-12 and FR-14

**Files:**
- FR-11: `src/gate3/plan.py`, `editorial.py`, `prerevision.py`
- FR-12: `src/gate3/relations.py`
- FR-14: `src/gate3/qc.py`, `evidence.py`
- schema changes use root/schema-owner integration to avoid overlapping writers.

**Interfaces:**
- Consumes: Task 11 RED tests.
- Produces: immutable linked plan chain, typed Match comparability, complete technical-QC coverage.

- [ ] Run three writers concurrently where collision-free.
- [ ] Implement minimal GREEN behavior for each FR.
- [ ] Run focused and adjacent regressions.
- [ ] Spawn fresh authority/code-quality reviewers for each major surface.
- [ ] Integrate accepted SHAs only.

### Task 13: RED and implementation for FR-13 no-overlap invariant

**Files:**
- Modify: `src/gate3/placement.py`
- Modify: `src/gate3/plan.py`
- Modify: placement/plan tests.

**Interfaces:**
- Consumes: accepted FR-11 plan interface.
- Produces: unavoidable same-track no-overlap validation.

- [ ] Write test that bypasses explicit helper invocation yet attempts overlapping same-track placements.
- [ ] Observe RED.
- [ ] Enforce invariant in construction/validation path.
- [ ] Run placement/plan regressions.
- [ ] Commit and review.

### Task 14: FR-15 adversarial RED preparation

**Files:**
- `tests/gate3/test_render_roundtrip.py`
- `tests/gate3/test_m3_end_to_end.py`
- supporting synthetic test fixtures/metadata.

**Interfaces:**
- Consumes: accepted FR-01/02/04/06/07/11/13/14.
- Produces: failing full-chain tests before render/E2E production repair.

- [ ] In parallel review/test lanes, specify attacks for rendered mapping, reverse mapping, source/stream mismatch, incomplete QC/attestation, receipt mismatch and production leakage.
- [ ] Integrate tests.
- [ ] Run against pre-FR-15 selected SHA and prove intended RED failures.

### Task 15: Implement FR-15 full synthetic chain

**Files:**
- Modify: `src/gate3/render_adapter.py`
- Modify: `src/gate3/mapping.py`
- Modify: `src/gate3/placement.py`
- Modify: `src/gate3/qc.py`
- Modify: `src/gate3/receipt.py`
- Modify corresponding schemas/tests.

**Interfaces:**
- Consumes: Task 14 RED and all preceding integrated repair interfaces.
- Produces: attributable rendered-output mapping/reverse resolution and complete synthetic Task-36 chain.

- [ ] Confirm full-chain RED before production edit.
- [ ] Keep rendering strictly synthetic/non-production.
- [ ] Emit attributable output mapping and reverse resolution under T10.
- [ ] Execute chain through technical QC, independent attestation and exact receipt consumption.
- [ ] Run focused Task-35/36 tests to GREEN.
- [ ] Run full Gate-3 synthetic/static suite.
- [ ] Commit and request two-surface fresh review.

### Task 16: Deterministic integration verification

**Files:**
- Root ledger and durable evidence only unless a deterministic defect requires a bounded repair task.

**Interfaces:**
- Consumes: integrated FR-01–FR-15 candidate.
- Produces: pre-certification exact candidate SHA or a bounded defect list.

- [ ] Run `python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v` and require exit 0.
- [ ] Run `bash scripts/run-gate3-suite.sh` and require exit 0 before any PASS claim.
- [ ] Run `python3 scripts/verify-gate3.py` and require exit 0.
- [ ] Run relevant workspace/static verifier and secret check permitted by repository policy.
- [ ] Check schema counts/paths, undefined refs, placeholder text, stale references and digest inventory.
- [ ] Verify no unauthorized shared-contract/main/protected-media/provider changes.
- [ ] If an unexpected failure appears, invoke systematic debugging and create a bounded repair task; do not patch ad hoc.
- [ ] When all checks pass, record exact pre-certification SHA.

### Task 17: Parallel frozen-SHA static certification

**Files:**
- Certifier memos under run lanes.
- Root ledger.

**Interfaces:**
- Consumes: exact frozen pre-certification SHA.
- Produces: union of justified blockers or static-certification acceptance.

- [ ] Dispatch at least three independent read-only certifiers from exactly the same SHA:
  1. authority/spec compliance;
  2. adversarial false-GREEN/evidence chain;
  3. integration/completeness/regression.
- [ ] Certifiers do not read each other's reports before handoff.
- [ ] Root verifies memos and unions justified findings without voting.
- [ ] If load-bearing blockers exist, perform one bounded remediation generation and re-freeze/re-certify.
- [ ] Default maximum is two remediation/certification generations unless owner changes it.

### Task 18: Freeze selected implementation for runtime handoff

**Files:**
- Create selected freeze/provenance artifact under `docs/gates/gate3/`
- Update run ledger.
- Produce exact manifest/receipt artifacts required by contract.

**Interfaces:**
- Consumes: accepted static certification.
- Produces: exact frozen selected SHA eligible for a fresh runtime-certification root.

- [ ] Re-run fresh full verification required for every completion/freeze claim.
- [ ] Record exact selected SHA, parent/base provenance, FR-01–FR-15 closure matrix, B contribution disposition, suite commands/results, certifier commits and non-claims.
- [ ] Confirm maturity remains `M1_CONTRACTED` unless a separate authorized maturity ruling exists.
- [ ] Do not run RT-01–RT-04 in Root Epoch 1.
- [ ] Stop implementation root after durable runtime handoff is complete.

## Runtime epoch outline — executed by a fresh root, not this plan's implementation root

A later fresh validator reads the frozen selected SHA and runs:

1. `RT-01` source timing/local-tool agreement;
2. `RT-02` adversarial authority attacks, parallel with RT-01 only where it cannot contaminate evidence;
3. `RT-03` full synthetic chain;
4. `RT-04` isolated durability/resource/restart campaign.

A load-bearing runtime failure is evidence, not an invitation to patch. Validator stops and awaits a fresh repair authorization.

## Self-review checklist

Before execution starts, the root must verify this plan against the execution contract:

- every FR-01–FR-15 has a RED path, writer path, review path and acceptance condition;
- no Candidate-B REJECT contribution is ported as authority;
- every concurrent writer pair has non-overlapping writable ownership;
- each downstream task's dependencies are integrated before it becomes READY_WRITE;
- no target-Mac runtime work occurs in the implementation epoch;
- all success/freeze claims require fresh evidence.
