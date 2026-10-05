# E Main Resume Handoff — E02 Launch Authority Reconciliation

## Purpose

Start a **new Goal in the existing terminal E Main Controller instance** after the prior Area-E Goal correctly ended at `AREA_BLOCKED_INTERNAL`.

Do not steer the completed Goal.
Do not create a new E Main Controller instance.
Do not relinquish or recreate `controller/area/E`.

## Reconciliation package

Fresh-fetch:

`planning/e02-launch-authority-reconciliation-20261006`

Read:

- `docs/superpowers/specs/2026-10-06-e02-launch-authority-reconciliation-design.md`
- `docs/superpowers/plans/2026-10-06-e02-launch-authority-reconciliation-plan.md`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/authority-map.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/materialization-blob-map.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/historical-launch-disposition.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/review-bundle-v2-contract.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-write-domain-amendment.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/task-dag-amendment.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-mat1-execution-packet.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-r-execution-packet.json`
- `docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/reconciliation-receipt.json`

Also fresh-fetch the operational Area Controller runtime package:

`implementation/area-controller-v1-rollout-20261005@1c0070525142fb18cb14c95e10a0823e3c95a4af`

and obey:

- `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`
- `docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`

## Existing E state

The previous terminal state was correct under the old launch contract:

`AREA_BLOCKED_INTERNAL`

Preserve all existing E receipts and historical evidence.

Before writing E's coordination ref:

1. fresh-fetch `controller/area/E`;
2. prove the same E Main Controller generation still owns it or safely re-establish exact operational ownership under the runtime policy;
3. record the newly approved reconciliation package;
4. transition operational state back to `RUNNING` only for this new Goal.

Do not rewrite the prior terminal receipt or claim the old E02 launch succeeded.

No canonical Atlas/controller mutation is authorized.

## Phase 1 — E02-MAT1

Dispatch exactly one substantial worker for:

`E02-MAT1`

Worker:
- peer/top-level Codex thread;
- Luna;
- Medium reasoning;
- Peer Worker Lifecycle v2;
- no native-subagent writer fallback.

Use:

`docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-mat1-execution-packet.json`

Before dispatch, verify all three staleness guards:

1. `integration/h3-a07-verified-adoption-20261005` still equals `2cd6095587a957575f02c2b996e881ee26c6285a`;
2. current H3-E01 dependency authority still equals `fe8bb575866522939d93a535ff1dab132bd25c4f` / tree `63688e31fb063509ad23c64551dee519e2997b14`;
3. all seven root-side blobs still match `materialization-blob-map.json`.

If any guard fails, do not reinterpret the packet. Return the exact reconciliation status named by the packet.

### MAT1 operation

MAT1 starts from exact current integration root and replaces exactly seven paths with the pinned E01 blobs.

It does not:
- merge the E01 branch;
- cherry-pick E01 history;
- import E01 Atlas/overlay/controller files;
- touch the old E02 branch/worktree.

The worker must commit and non-force push its candidate and unique terminal receipt.

Do not block on chat lifecycle. Consume completion from Git candidate branch + receipt.

### MAT1 gates

If writer = `DONE`:

1. freeze the exact candidate SHA/tree provisionally;
2. dispatch a new independent peer Luna Medium reviewer;
3. dispatch a new independent peer Luna Medium exact verifier;
4. require:
   - review = `APPROVE`;
   - verification = `VERIFIED_PASS`.

Only then record the exact candidate SHA/tree as `E02-MAT1`.

Do not launch H3-E02-R before that freeze exists.

## Phase 2 — bind H3-E02-R

Read the template:

`docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/e02-r-execution-packet.json`

It is intentionally non-launchable with null MAT1 bindings.

Create an operationally bound packet instance on E's own coordination/evidence surface by filling:

- exact `E02-MAT1` candidate SHA;
- exact `E02-MAT1` candidate tree.

Do not predict or infer these values.

Revalidate:
- v1 schema remains read-only;
- v2 schema path is explicitly writable;
- exact H3-E02-R write domain remains unchanged;
- old E02 base/worktree remains diagnostic-only.

## Phase 3 — H3-E02-R

Dispatch exactly one substantial peer/top-level Luna Medium writer for:

`H3-E02-R`

from the exact bound E02-MAT1 base.

Use TDD.

Product/test write domain is exactly:

- `src/gate3/editorial.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/human_decision.py`
- `schemas/vip_fvs/review_bundle.v2.json`
- `tests/vip_fvs/unit/test_review_bundle.py`
- `tests/vip_fvs/unit/test_human_decision.py`
- `tests/vip_fvs/integration/test_editorial_resume.py`

Historical:

`schemas/vip_fvs/review_bundle.json`

is read-only and must remain byte-identical to the bound MAT1 base.

The future worker must implement the exact v2 contract in:

`docs/agent-runs/run-20261006-e02-launch-authority-reconciliation/review-bundle-v2-contract.json`

including:
- exact v2 envelope identity;
- closed request identity;
- request identity in dependency digest;
- exact current-E01 numerator-1/timebase revalidation;
- noncanonical rational refusal;
- historical v1 immutability;
- current-E01 revalidation before historical v1 receives new binding/editorial authority;
- existing human-decision/lineage/no-clobber rules.

The worker must commit/non-force push candidate + terminal receipt.

Again: do not wait for chat; observe Git.

## Phase 4 — E02-R gates

If H3-E02-R writer = `DONE`:

1. freeze exact candidate SHA/tree provisionally;
2. dispatch a new independent peer Luna Medium reviewer;
3. dispatch a new independent peer Luna Medium exact verifier;
4. require:
   - review = `APPROVE`;
   - verification = `VERIFIED_PASS`;
   - historical v1 compatibility = verified;
   - actual successor `vip_fvs_review_bundle` fingerprint = measured from that exact candidate.

Do not predict the successor fingerprint.

Only after all gates pass may E locally record the reconciled E02 candidate as verified and prepare any separately authorized adoption proposal.

## E03 boundary

Even after E02-R verifies:

- E03 remains `DIRTY_BY_CONTRACT_DELTA`;
- do not dispatch an E03 product writer automatically;
- record the actual E02 successor fingerprint;
- emit/prepare a separate E03 consumer-reconciliation need.

No E03 writer may launch until its consumer authority is reconciled.

## Dirty pre-v2 worktree

Leave the historical dirty pre-v2 E02 worktree untouched.

Do not:
- clean it;
- reset it;
- reassign its branch;
- use it as a base;
- infer quiescence from the absence of a resolved chat.

It is diagnostic history only.

## B-Minimal+ boundary

B-Minimal+ E02-vNext remains separate and unchanged.

Do not fold its registry/service transition into ordinary E02-R.

## Goal continuation

After MAT1/E02-R reaches the maximum currently authorized verified state:

1. recompute the Area-E dependency-safe frontier;
2. continue any other independent E work that became authorized;
3. preserve E03's separate reconciliation gate;
4. stop only in one existing Area terminal state.

Do not ask Yusuf for routine routing, worker prompts, receipt relay, technical debugging choices, or ordinary Superpowers approvals.

If a new authority/write-domain contradiction appears, fail closed and produce the minimum reconciliation/owner-decision packet rather than widening scope.
