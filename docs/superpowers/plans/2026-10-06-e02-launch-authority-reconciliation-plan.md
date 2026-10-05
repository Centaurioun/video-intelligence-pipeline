# H3-E02 Launch Authority Reconciliation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a reviewed E02 launch-authority package that first materializes the exact current E01 product dependency onto the current integration root, then authorizes ordinary E02 implementation from that verified materialized base with an explicit v2 ReviewBundle schema surface.

**Architecture:** This plan does not implement E02 product behavior itself. It creates two serial execution authorities: `E02-MAT1` for exact seven-blob E01 dependency materialization and `H3-E02-R` for ordinary E02 product work after MAT1 review/verification. Historical v1 ReviewBundle schema stays immutable; the reconciled E02 writer receives a new explicit `schemas/vip_fvs/review_bundle.v2.json` write surface.

**Tech Stack:** Markdown, JSON, Git/GitHub, existing Remaining-Work prompt/overlay contracts, Python/pytest test surfaces referenced by the future worker packets, Area Controller Peer Worker Lifecycle v2.

**Spec:** `docs/superpowers/specs/2026-10-06-e02-launch-authority-reconciliation-design.md`

## Global Constraints

- Do not modify E02 product source/tests/schema during this reconciliation-package execution.
- Do not touch the dirty pre-v2 E02 worktree.
- Do not delete/reset/clean/reassign its branch or worktree.
- Do not merge current E01 wholesale into the old E02 base.
- Materialization root is exactly `2cd6095587a957575f02c2b996e881ee26c6285a`.
- At execution time, `integration/h3-a07-verified-adoption-20261005` must still resolve to that exact SHA; otherwise return `MATERIALIZATION_AUTHORITY_STALE` and reconcile again.
- Materialization source is exactly `fe8bb575866522939d93a535ff1dab132bd25c4f`.
- At execution time, current E01 dependency authority must still designate that exact SHA/tree; otherwise return `MATERIALIZATION_DEPENDENCY_STALE` and reconcile again.
- Materialization changes exactly seven pinned product/test blobs and no orchestration/authority files.
- The old E02 launch base `0f5b2c22965870578a4f57bd5fdcf84569c07a89` is historical/diagnostic only.
- Historical `schemas/vip_fvs/review_bundle.json` is immutable v1.
- New schema authority is exactly `schemas/vip_fvs/review_bundle.v2.json`.
- Ordinary E02 product work may not start until `E02-MAT1` has independent peer review = APPROVE and exact-candidate peer verification = VERIFIED_PASS.
- E02 implementation may not predict the successor `vip_fvs_review_bundle` fingerprint.
- E03 remains `DIRTY_BY_CONTRACT_DELTA` until the actual exact-verified E02 successor fingerprint exists and is separately reconciled.
- B-Minimal+ E02-vNext remains a separate authority stream.
- No provider/cloud call, model download/change, protected/archive-media execution, production export, Gate promotion, canonical-main integration, or shared Atlas/controller mutation.
- Main Controller remains Luna High; substantial workers/reviewers/verifiers are peer/top-level Luna Medium under Peer Worker Lifecycle v2.

## Review Focus

1. **Stale materialization authority:** if the integration authority ref no longer equals `2cd6095...`, current E01 authority no longer equals `fe8bb575...`, or any of the seven root-side blobs differs, materialization must refuse (`MATERIALIZATION_AUTHORITY_STALE`, `MATERIALIZATION_DEPENDENCY_STALE`, or `MATERIALIZATION_BASE_STALE`) rather than merge/guess.
2. **Authority-file leakage:** MAT1 must change exactly seven product/test paths; importing Atlas/overlay/controller/history files is a blocking error.
3. **V1 mutation:** no future E02 task may modify `schemas/vip_fvs/review_bundle.json` or republish historical v1 as v2.
4. **V2 authority under-specification:** request identity and current-E01 timebase invariants must be explicit in the E02 execution packet/schema contract rather than delegated to worker interpretation.
5. **Pre-v2 worktree reuse:** the dirty unresolved worktree must remain diagnostic-only and must never be treated as a launch base or proof of writer quiescence.

---

### Task 1: Freeze the exact E02 launch-reconciliation authority map

**Files:**
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/authority-map.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/materialization-blob-map.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/historical-launch-disposition.json`

**Interfaces:**
- Consumes: approved reconciliation spec, current E coordination receipts, exact integration/E01 Git objects.
- Produces: immutable refs/blob map consumed by Tasks 2–4.

- [ ] **Step 1: Write `authority-map.json`**

Pin:
- reconciliation spec path + approved commit;
- integration/controller root `2cd6095587a957575f02c2b996e881ee26c6285a`;
- canonical main `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`;
- current E01 candidate `fe8bb575866522939d93a535ff1dab132bd25c4f`, tree `63688e31fb063509ad23c64551dee519e2997b14`;
- old E02 base `0f5b2c22965870578a4f57bd5fdcf84569c07a89` as historical-only;
- E terminal coordination head `1afa7d4ba275d3833ab8d26ff92ab0ccf987c1e4`;
- runtime policy package `implementation/area-controller-v1-rollout-20261005@1c0070525142fb18cb14c95e10a0823e3c95a4af`.

- [ ] **Step 2: Write exact seven-path materialization blob map**

Require exactly:

| Path | Required root blob | Required E01 blob |
|---|---|---|
| `src/gate3/functional_prototype.py` | `ae2d27df265c0d90aeac4298334cf123e898b97f` | `87c066aa9614616446bff05a4707ae66c191979f` |
| `src/gate3/refinement.py` | `3f7ce5305702c38e8fa257cd4bb5ddb73ca497a4` | `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044` |
| `src/gate3/refinement_request.py` | `eb0854b0f4c3e8eeb2c7472869ea253d5e61163e` | `b2512a0b04427815f0b96a3ecb5cc2ac5192dd43` |
| `src/vip_fvs/refinement_adapter.py` | `7f6bccdfbb1e8903a579f8560661e5a9c2455ac3` | `e9b83ef1550ad4e57e1ce07479c58be675178fb6` |
| `tests/vip_fvs/adversarial/test_temporal_authority.py` | `dc31507393bc276dea695c9b3ef7de9765061d58` | `6352733334ed671b992c1812968928800db8e8cf` |
| `tests/vip_fvs/unit/test_real_source_temporal_authority.py` | `ba6e35c0c6ff90ea86947d36867c5fd94bdcc7f1` | `2410e3779af50f69c02d2471150fd4a4225c53c6` |
| `tests/vip_fvs/unit/test_refinement_adapter.py` | `6d00afecd7e27e146cf68c734aed2988b54044f5` | `543c46adab0c5d4fbf8bdfb36068cfcec39e0f38` |

- [ ] **Step 3: Write historical launch dispositions**

Record as diagnostic/not launch authority:
- old E02 base `0f5b2c...`;
- old branch `execution/h3-e02-after-final-e01-timebase-20261004`;
- unresolved pre-v2 peer/client thread;
- dirty pre-v2 worktree;
- unobserved materialization-audit peer;
- old helper pinned to E01 `5a092cd...`.

- [ ] **Step 4: Validate authority map**

Programmatically assert:
- exactly seven materialization paths;
- every pinned root/source blob is present;
- materialization root/source SHAs are exact;
- no historical E02 object is authorized as new launch base;
- runtime policy ref/head matches Peer Lifecycle v2 package.

Expected: PASS.

- [ ] **Step 5: Commit Task 1 artifacts**

Commit message:
`docs: freeze E02 launch reconciliation authority map`

---

### Task 2: Freeze the ReviewBundle v2 schema/write-domain amendment

**Files:**
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/review-bundle-v2-contract.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-write-domain-amendment.json`

**Interfaces:**
- Consumes: approved spec + Task 1 authority map.
- Produces: exact future E02 schema/envelope/write-domain contract consumed by Task 3.

- [ ] **Step 1: Encode v1 immutability**

Require:
- historical path `schemas/vip_fvs/review_bundle.json`;
- historical schema version `vip_fvs.review_bundle.v1`;
- historical path is read-only for H3-E02-R;
- no v1 republish/resave as v2.

- [ ] **Step 2: Encode v2 identity and envelope**

Require:
- new path `schemas/vip_fvs/review_bundle.v2.json`;
- record type `vip_fvs.review_bundle`;
- schema version `vip_fvs.review_bundle.v2`;
- closed five-field top-level envelope;
- unknown top-level fields refused.

- [ ] **Step 3: Encode v2 request-identity contract**

Inside `payload.refinement.request_identity`, require exactly:
- `request_id`;
- `candidate_assertion_ref`;
- `producer_attempt_id`;
- `idempotency_key`;
- `request_digest`;
- closed nested `request`.

Nested request requires exactly:
- `request_id`;
- `candidate_assertion_ref`;
- `source_revision_id`;
- `source_locator`;
- `expected_source_sha256`;
- `selected_stream_index`;
- `requested_start_pts`;
- `requested_end_pts`;
- `producer_attempt_id`;
- `idempotency_key`;
- `expected_timebase`.

Require request identity/digest to participate in the v2 dependency projection.

- [ ] **Step 4: Encode v2 current-E01 temporal rules**

Require:
- source timebase numerator exactly 1;
- refinement timebase numerator exactly 1;
- source/refinement timebases exactly equal;
- denominator equals current E01 byte-measured media timescale after named-byte/resolved-artifact revalidation;
- equivalent noncanonical rationals are rejected, not normalized;
- generic historical v1 parser does not inherit the v2 numerator rule.

- [ ] **Step 5: Freeze reconciled E02 product/test write domain**

Exactly:
- `src/gate3/editorial.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/human_decision.py`
- `schemas/vip_fvs/review_bundle.v2.json`
- `tests/vip_fvs/unit/test_review_bundle.py`
- `tests/vip_fvs/unit/test_human_decision.py`
- `tests/vip_fvs/integration/test_editorial_resume.py`

Separate operational evidence allowances:
- `.orchestration/remaining-work/runs/H3-E02/**`;
- `.orchestration/worker-receipts/E/**`.

The seven MAT1 dependency paths are inherited from base and are read-only during E02 product implementation.

- [ ] **Step 6: Validate contract amendment**

Assert:
- v1 path is not in E02 write domain;
- v2 path is in E02 write domain;
- exactly seven product/test E02 write paths;
- request identity shape is closed;
- timebase rules are explicit;
- no E03 write surface is present.

Expected: PASS.

- [ ] **Step 7: Commit Task 2 artifacts**

Commit message:
`docs: freeze E02 ReviewBundle v2 launch contract`

---

### Task 3: Create serial MAT1 and E02-R execution authorities

**Files:**
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/task-dag-amendment.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-mat1-execution-packet.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-r-execution-packet.json`

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces: exact peer-worker packets and gating sequence consumed by Task 4/E Main.

- [ ] **Step 1: Define `E02-MAT1` node**

Node properties:
- exact base/root = `2cd6095587a957575f02c2b996e881ee26c6285a`;
- exact source = `fe8bb575866522939d93a535ff1dab132bd25c4f`;
- exactly seven allowed product/test paths;
- operation = exact blob replacement only;
- fail closed with `MATERIALIZATION_BASE_STALE` if any root-side blob differs before write;
- no merge/cherry-pick of E01 history;
- peer Luna Medium writer;
- unique candidate branch + worker receipt;
- commit + non-force push required.

- [ ] **Step 2: Define MAT1 pre-dispatch authority guards**

Before any MAT1 writer starts, require:
- `integration/h3-a07-verified-adoption-20261005 == 2cd6095587a957575f02c2b996e881ee26c6285a`;
- current H3-E01 dependency authority still designates `fe8bb575866522939d93a535ff1dab132bd25c4f` / tree `63688e31fb063509ad23c64551dee519e2997b14`;
- all seven root-side blobs equal the pinned root blobs.

Fail closed on any mismatch; do not reinterpret the packet.

- [ ] **Step 3: Define MAT1 focused verification**

Use the proven E01-focused regression command, adapted to repository-relative interpreter lookup:

`PYTHONPATH=src:experiments:. .venv/bin/python -m pytest -q tests/vip_fvs/adversarial/test_temporal_authority.py tests/vip_fvs/unit/test_real_source_temporal_authority.py tests/vip_fvs/unit/test_refinement_adapter.py tests/gate3/test_fvs_synthetic.py tests/vip_fvs/adversarial/test_v4_refinement_evidence.py tests/vip_fvs/adversarial/test_provenance_authority.py tests/vip_fvs/adversarial/test_receipt_qc_fail_closed.py`

Historical evidence for this suite: E01 repair verification recorded `122 passed`.

Also require:
- exact changed-path count = 7;
- exact candidate blob map = E01 pinned blobs;
- no `.orchestration/remaining-work/**` changes;
- `git diff --check`.

If environment-specific tests are unavailable, terminal status cannot be `DONE`; return exact `BLOCKED` evidence rather than weakening verification.

- [ ] **Step 4: Define MAT1 gates and freeze**

MAT1 candidate becomes `E02-MAT1` only after:
- writer = DONE;
- independent peer reviewer = APPROVE;
- independent peer exact verifier = VERIFIED_PASS.

Until then H3-E02-R remains locked.

- [ ] **Step 5: Define `H3-E02-R` node**

Hard dependency = exact accepted `E02-MAT1` SHA/tree, unknown until runtime.

The execution packet must require the Main Controller to substitute the measured MAT1 SHA/tree into the frozen packet instance before dispatch; unresolved placeholders cannot launch.

Worker:
- peer/top-level Luna Medium;
- TDD required;
- no native-subagent writer fallback;
- Peer Worker Lifecycle v2.

- [ ] **Step 6: Define future E02 tests**

Packet requires RED→GREEN tests for:
- unchanged v1 read/digest behavior;
- v1 never rewritten/resaved as v2;
- exact v2 envelope/version;
- closed v2 request identity;
- request identity changes dependency digest;
- malformed/omitted request identity refuses binding;
- canonical numerator-1 timebase rules;
- noncanonical rational refusal;
- exact current-E01 revalidation for historical v1 before new authority;
- ACCEPT/REJECT/MODIFY and human-only principal rules;
- decision lineage fork/cycle/dangling/cross-lineage refusal;
- append-only/no-clobber publication;
- actual successor fingerprint measured from exact candidate.

Focused test command must include:

`PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py`

and `git diff --check`.

- [ ] **Step 7: Define E02 candidate gates**

E02-R candidate is not accepted until:
- independent peer review = APPROVE;
- exact-candidate peer verification = VERIFIED_PASS;
- actual `vip_fvs_review_bundle` successor fingerprint is measured and recorded;
- historical v1 compatibility is verified.

- [ ] **Step 8: Keep E03 locked**

Task DAG states:
- E03 = `DIRTY_BY_CONTRACT_DELTA`;
- dependency = verified/accepted E02-R + actual successor fingerprint;
- separate E03 consumer reconciliation required before any E03 writer.

- [ ] **Step 9: Validate both packets**

Assert:
- MAT1 and E02-R are serial, not parallel writers;
- MAT1 has exactly seven write paths;
- E02-R has exactly seven product/test write paths including v2 schema;
- old v1 schema is never writable;
- old E02 base/worktree/branch cannot satisfy either task base;
- model/provider/protected/Gate/main/Atlas actions remain forbidden.

Expected: PASS.

- [ ] **Step 10: Commit Task 3 artifacts**

Commit message:
`docs: define E02 MAT1 and reconciled execution packets`

---

### Task 4: Produce reconciliation receipt and terminal E-Main resume handoff

**Files:**
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/reconciliation-receipt.json`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e-main-resume-handoff.md`
- Create: `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/final-self-review.md`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: final reviewed package and one new Goal for the existing terminal E Main Controller instance.

- [ ] **Step 1: Write reconciliation receipt**

Record:
- approved spec + plan identities;
- exact integration root/E01 dependency;
- exact seven-blob map artifact identity;
- v2 contract/write-domain artifact identities;
- MAT1/E02-R execution-packet identities;
- old E02 base/worktree = diagnostic-only;
- product code changed by reconciliation package = false;
- canonical Atlas/controller changed = false;
- E03 = LOCKED/DIRTY pending actual E02 successor.

- [ ] **Step 2: Write E Main resume handoff**

The handoff must instruct the existing E Main Controller instance to:

1. verify it still owns `controller/area/E`;
2. preserve historical terminal receipts;
3. record this new reconciliation authority on its own operational ref;
4. transition operational Area E back to `RUNNING` only for the new Goal;
5. dispatch exactly one `E02-MAT1` peer Luna Medium writer;
6. consume MAT1 only from Git branch/receipt under Peer Lifecycle v2;
7. require independent peer review + exact verification;
8. bind the resulting exact MAT1 SHA/tree into the E02-R packet;
9. dispatch exactly one E02-R peer Luna Medium writer;
10. require independent peer review + exact verification;
11. record the actual successor fingerprint;
12. leave E03 locked and emit a separate E03 reconciliation need;
13. recompute the Area E frontier afterward.

- [ ] **Step 3: Whole-package consistency validation**

Verify:
- every JSON parses;
- every required file exists;
- exact root/E01/blob identities agree across all artifacts;
- v1/v2 path rules agree across spec, contract, packets, handoff;
- branch diff contains only reconciliation docs/artifacts;
- no product/test/schema/shared-authority file changed.

Expected: PASS.

- [ ] **Step 4: Final review**

Use `requesting-code-review` if the execution environment exposes a fresh reviewer primitive.

If unavailable:
- explicitly record `SELF_REVIEW_NO_SUBAGENT_TOOL`;
- do not claim independent fresh review;
- review all five Review Focus classes manually;
- Critical/Important findings block handoff until fixed.

- [ ] **Step 5: Verification-before-completion**

Fresh-verify:
- exact branch head/tree;
- receipt status;
- JSON parse count;
- diff scope;
- `controller/area/E`, `main`, and shared integration/controller refs unchanged.

Only then claim `READY_FOR_E02_MAT1_EXECUTION`.

- [ ] **Step 6: Commit final reconciliation package**

Commit message:
`docs: finalize H3-E02 launch authority reconciliation package`

## Six-Cycle Plan Refinement

### Cycle 1 — Dependency truth
E02 cannot launch from a base that merely names E01 as deferred; the exact product dependency must exist in the candidate tree.

### Cycle 2 — Current-root preservation
MAT1 starts from the current integration root, not the stale E02 base and not the whole E01 branch.

### Cycle 3 — Minimal materialization
Exactly seven E01 blobs are projected; no shared authority history is merged.

### Cycle 4 — Schema authority
Historical v1 stays immutable; a distinct v2 path is explicitly authorized.

### Cycle 5 — Serial verification
MAT1 must freeze before E02-R; E02-R must freeze before E03 consumer reconciliation.

### Cycle 6 — Operational isolation
The unresolved pre-v2 worktree stays untouched; all new substantial work uses Peer Worker Lifecycle v2 and durable Git receipts.