# H3-E02 Launch Authority Reconciliation Design

**Date:** 2026-10-06  
**Status:** APPROVED; IMPLEMENTATION-PLANNING AUTHORIZED  
**Task:** `H3-E02-LAUNCH-AUTHORITY-RECONCILIATION`

## 1. Purpose

Reconcile H3-E02 launch authority after the first Area-E controller correctly stopped with `AREA_BLOCKED_INTERNAL`.

The stop exposed two independent launch-contract defects:

1. the checked-in E02 launch base `0f5b2c22965870578a4f57bd5fdcf84569c07a89` does not contain the current exact H3-E01 product dependency `fe8bb575866522939d93a535ff1dab132bd25c4f`, and those histories diverge;
2. the frozen E02 core requires a distinct successor/v2 ReviewBundle schema and envelope generation, while its existing write domain does not authorize any v2 schema path.

This design reconciles those defects before another ordinary E02 implementation writer is launched.

It does not implement E02 product behavior, mutate canonical Atlas/controller authority, merge to main, access protected/archive media, call providers, download/change models, render/export production media, or promote a Gate.

B-Minimal+ E02-vNext remains a separate authority stream.

## 2. Governing and diagnostic evidence

Current project/controller observations:

- current integration/controller authority root: `integration/h3-a07-verified-adoption-20261005@2cd6095587a957575f02c2b996e881ee26c6285a`;
- canonical main: `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`;
- E operational terminal ref: `controller/area/E@1afa7d4ba275d3833ab8d26ff92ab0ccf987c1e4`;
- current H3-E01 product candidate: `fe8bb575866522939d93a535ff1dab132bd25c4f`, tree `63688e31fb063509ad23c64551dee519e2997b14`;
- old E02 launch base: `0f5b2c22965870578a4f57bd5fdcf84569c07a89`, tree `6f90ab49e1ecea10b2f416e047891f594e17f447`;
- E01/E02 merge base: `4474af4ca6157ee215b66047fc4a3eed1337b476`;
- current E02 frozen core: `.orchestration/remaining-work/prompts/H3-E02/v1.0.1/core.json`, core digest `014187b9eb8b65acf05795b907b696b12ae1d4af2bee7ec4324fac4979d3f585`;
- current E02 overlay: `.orchestration/remaining-work/prompts/H3-E02/overlay-after-bootstrap-closure-002.json`;
- E02 rescue receipt: `.orchestration/area-control/E/receipts/E02-pre-v2-peer-rescue-20261006.json`;
- E02 materialization audit receipt: `.orchestration/area-control/E/receipts/E02-materialization-audit-peer-check-20261006.json`.

The old pre-v2 E02 worktree is diagnostic evidence only. It is dirty only by an untracked peer receipt, has no E02 product commit, no pushed candidate, and unresolved writer identity. This design never uses that worktree or branch as the new launch base.

## 3. Root cause A — stale dependency materialization

The current E02 overlay records:

- base `0f5b2c...`;
- H3-E01 dependency head `fe8bb575...`;
- `dependency_materialization = DEFERRED_TO_FUTURE_BUILD_WORKTREE`.

That deferred materialization is not an executable launch contract.

The exact E01 candidate is not an ancestor of the old E02 base. A full merge is inappropriate because E01 carries both product changes and historical/shared authority files, and simulated materialization already identified conflicts in shared Remaining-Work authority surfaces.

However, the seven E01 product/test paths changed from the common merge base are still byte-identical on the current integration root before applying E01. Therefore the current E01 product dependency can be deterministically materialized onto the current integration root without merging E01's historical Atlas/overlay/controller artifacts.

## 4. Selected dependency-materialization protocol

### 4.1 Exact materialization root

The materializer starts from exactly:

`2cd6095587a957575f02c2b996e881ee26c6285a`

This is a materialization task base, not a claim that the integration ref itself becomes E02 product authority.

### 4.2 Exact E01 source

The product dependency source is exactly:

`fe8bb575866522939d93a535ff1dab132bd25c4f`

No other E01 checkpoint/candidate may substitute.

### 4.3 Exact seven-path blob projection

The materializer replaces exactly these seven paths with the exact blobs from `fe8bb575...`:

| Path | Integration-root blob | Required E01 blob |
|---|---|---|
| `src/gate3/functional_prototype.py` | `ae2d27df265c0d90aeac4298334cf123e898b97f` | `87c066aa9614616446bff05a4707ae66c191979f` |
| `src/gate3/refinement.py` | `3f7ce5305702c38e8fa257cd4bb5ddb73ca497a4` | `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044` |
| `src/gate3/refinement_request.py` | `eb0854b0f4c3e8eeb2c7472869ea253d5e61163e` | `b2512a0b04427815f0b96a3ecb5cc2ac5192dd43` |
| `src/vip_fvs/refinement_adapter.py` | `7f6bccdfbb1e8903a579f8560661e5a9c2455ac3` | `e9b83ef1550ad4e57e1ce07479c58be675178fb6` |
| `tests/vip_fvs/adversarial/test_temporal_authority.py` | `dc31507393bc276dea695c9b3ef7de9765061d58` | `6352733334ed671b992c1812968928800db8e8cf` |
| `tests/vip_fvs/unit/test_real_source_temporal_authority.py` | `ba6e35c0c6ff90ea86947d36867c5fd94bdcc7f1` | `2410e3779af50f69c02d2471150fd4a4225c53c6` |
| `tests/vip_fvs/unit/test_refinement_adapter.py` | `6d00afecd7e27e146cf68c734aed2988b54044f5` | `543c46adab0c5d4fbf8bdfb36068cfcec39e0f38` |

Before writing, the materializer must verify the root-side blobs still equal the integration-root column. If any differs, materialization fails with `MATERIALIZATION_BASE_STALE`; do not perform a three-way merge or guess.

### 4.4 Explicit exclusions

The materializer must not copy/merge from E01:

- Atlas;
- contract registry/transition ledgers;
- controller state;
- E01/E02/E03 overlays;
- Remaining-Work Problems/verification receipts;
- launch packs;
- any unrelated docs/scripts/product paths.

Historical E01 authority artifacts remain read-only evidence.

### 4.5 Materialized dependency candidate

The materializer creates a new candidate commit containing only the seven exact replacements.

Its SHA/tree are unknown until created and MUST NOT be predicted.

The candidate becomes `E02-MAT1` only after:

1. exact changed-path/blob verification;
2. focused E01 temporal/refinement regression tests;
3. current integration regression checks covering the seven paths;
4. independent peer review;
5. exact-candidate peer verification.

The accepted materialized candidate SHA/tree then becomes the sole product base for ordinary E02 implementation.

No canonical main or shared Atlas/controller adoption is implied.

## 5. Root cause B — v2 ReviewBundle schema authority mismatch

The frozen E02 core explicitly requires:

- a distinct successor/v2 ReviewBundle schema and envelope generation;
- historical sealed v1 parsing/digest verification unchanged;
- no republishing/resaving historical v1 as current evidence;
- current E01-bound source/refinement timebase rules;
- a successor `vip_fvs_review_bundle` contract fingerprint after implementation.

The current checked-in schema:

`schemas/vip_fvs/review_bundle.json`

has:

- `$id = .../review_bundle.v1.json`;
- `record_schema_version = vip_fvs.review_bundle.v1`.

It is historical v1 and remains immutable under this reconciliation.

## 6. Selected v2 schema strategy

### 6.1 New schema path

Create only:

`schemas/vip_fvs/review_bundle.v2.json`

Do not rename, overwrite, normalize, or rewrite:

`schemas/vip_fvs/review_bundle.json`

### 6.2 V2 envelope identity

The successor schema uses:

- `record_type = vip_fvs.review_bundle`;
- `record_schema_version = vip_fvs.review_bundle.v2`;
- a distinct v2 `$id`;
- the same five-field sealed envelope shape unless implementation tests prove the approved E02 core requires an additional top-level field, in which case stop with `PLAN_RECONCILIATION_REQUIRED` rather than widening silently.

### 6.3 V2 payload relationship to v1

V2 preserves the v1 load-bearing payload categories:

- source;
- authorization;
- query;
- generation;
- candidate;
- refinement;
- presentation;
- dependency digest;
- null editorial decision.

V2 adds the E01 request/refinement identity needed for current binding authority rather than weakening the dependency projection.

The current design places the exact E01 `request_identity` inside the v2 `refinement` object because it is part of the measured refinement's binding provenance.

The required request-identity shape is:

- `request_id`;
- `candidate_assertion_ref`;
- `producer_attempt_id`;
- `idempotency_key`;
- `request_digest`;
- `request`.

The nested `request` remains closed and carries exactly:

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

V2 dependency-digest projection includes the request identity/digest and the existing source/refinement identities. A request-identity change must change the dependency digest.

### 6.4 Current-E01 timebase rules for v2

For newly created v2 binding authority:

- `source.timebase.num == 1`;
- `refinement.timebase.num == 1`;
- `source.timebase == refinement.timebase` exactly;
- the v2 producer/validator must revalidate that the denominator equals the current E01 byte-measured media timescale using the named bytes or the resolved measurement artifact;
- equivalent noncanonical rationals such as `2/50` are rejected, never normalized into `1/25`.

Generic historical v1 parsing must not globally acquire the v2 numerator rule.

## 7. Historical v1 compatibility

Historical v1 remains readable and immutable.

A v1 bundle:

- is parsed only by v1 rules;
- keeps its original bytes/digest;
- is never rewritten as v2 merely to participate in a new workflow;
- may remain display/history evidence even if it fails current E01 revalidation.

A canonical historical v1 bundle may enter a new E02 decision/plan path only after exact current E01 revalidation succeeds against its pinned source/refinement lineage.

That revalidation produces new decision/lineage evidence; it does not mutate or republish the old v1 bundle.

## 8. Reconciled ordinary-E02 write domain

After `E02-MAT1` is accepted, ordinary E02 implementation may write exactly:

- `src/gate3/editorial.py`;
- `src/vip_fvs/review_bundle.py`;
- `src/vip_fvs/human_decision.py`;
- `schemas/vip_fvs/review_bundle.v2.json`;
- `tests/vip_fvs/unit/test_review_bundle.py`;
- `tests/vip_fvs/unit/test_human_decision.py`;
- `tests/vip_fvs/integration/test_editorial_resume.py`.

Operational evidence under `.orchestration/remaining-work/runs/H3-E02/` and the Area Controller worker-receipt namespace is a separate non-product evidence allowance.

The existing v1 schema file is read-only.

No E01 dependency path is writable by the E02 implementation task; those paths are inherited from the frozen E02-MAT1 base.

## 9. Reconciled E02 launch sequence

The new ordinary-E02 sequence is:

```text
current integration root 2cd6095...
    ↓
E01 exact seven-blob materialization peer
    ↓
materialized candidate
    ↓
independent review + exact verification
    ↓
freeze E02-MAT1 SHA/tree
    ↓
E02 implementation peer from exact E02-MAT1
    ↓
candidate E02
    ↓
independent review + exact verification
    ↓
accepted/verified E02 successor fingerprint
    ↓
separate E03 consumer reconciliation
```

The old launch base `0f5b2c...` and old branch `execution/h3-e02-after-final-e01-timebase-20261004` are superseded as launch authority. They remain diagnostic/history evidence and are not deleted.

## 10. Required materialization verification

Before E02 can launch, E02-MAT1 must prove:

1. exact base root is `2cd6095...`;
2. exactly seven paths changed;
3. every changed blob equals the pinned E01 blob;
4. no orchestration/authority file from E01 is imported;
5. current H3-E01 focused temporal/refinement tests pass from the materialized tree;
6. no regression is introduced in current integration consumers of those seven paths;
7. materialized candidate is independently reviewed;
8. exact candidate is independently verified;
9. candidate is committed and non-force pushed with exact SHA/tree receipt.

Any mismatch returns `E02_DEPENDENCY_MATERIALIZATION_RECONCILIATION_REQUIRED`.

## 11. Required E02 contract tests after materialization

The future E02 product plan must include RED→GREEN coverage for at least:

- v1 sealed bundle round-trip/digest remains unchanged;
- v1 bytes are never rewritten/resaved as v2;
- v2 record uses exact `vip_fvs.review_bundle.v2`;
- v2 schema is closed and rejects unknown request-identity fields;
- omitted/malformed request identity refuses current binding authority;
- request identity participates in v2 dependency digest;
- v2 source/refinement timebase numerator must be exactly 1;
- source/refinement timebases must match exactly;
- noncanonical equivalent rationals are rejected, not normalized;
- current-E01 media-timescale revalidation is required before v1 historical bundle gains new binding/editorial authority;
- ACCEPT/REJECT/MODIFY remain exact and human-only;
- MODIFY/REJECT remain planless;
- decision lineage fork/cycle/dangling/cross-lineage supersedes fail closed;
- sealed bundle/decision publication remains append-only/no-clobber;
- E02 successor fingerprint is computed from the actual verified product candidate, never predicted.

## 12. E03 downstream boundary

E03 remains `DIRTY_BY_CONTRACT_DELTA`.

This reconciliation does not predict the future `vip_fvs_review_bundle` fingerprint.

E03 can be reconciled only after:

1. E02 implementation candidate exists;
2. E02 review = APPROVE;
3. E02 exact verification = VERIFIED_PASS;
4. actual successor contract fingerprint is measured from that exact candidate;
5. historical v1 compatibility remains explicit.

No E03 writer launches before that separate reconciliation.

## 13. Pre-v2 worktree disposition

The dirty pre-v2 E02 worktree remains untouched.

No destructive cleanup, checkout, branch deletion, reset, or forced reuse is authorized.

Because it produced no product candidate and writer quiescence was not proven, it cannot be used as the new execution base.

A future human cleanup may occur only under separately safe Git/worktree evidence.

## 14. Alternatives considered

### A. Full merge current E01 into the old E02 base

Rejected.

It imports stale/shared orchestration authority and already demonstrates conflicts in Remaining-Work authority files.

### B. Start E02 directly from current E01 candidate

Rejected.

The E01 candidate is not the current integration/controller root and omits later accepted integration state. Making it the E02 root would move product dependency forward while moving other project state backward.

### C. Current integration root + exact E01 seven-blob materialization

Selected.

It preserves current integration state, imports only the exact required product dependency, is mechanically verifiable by blob identity, avoids historical authority merges, and produces an immutable candidate base suitable for independent review/verification.

## 15. Six-Cycle Iterative Refinement

### Cycle 1 — Separate launch transport from product implementation

The reconciliation creates deterministic dependency/base authority first; E02 product behavior remains a later peer task.

### Cycle 2 — Preserve current accepted integration context

Use the current integration root rather than reviving the old E02 base or making the E01 candidate the whole repository base.

### Cycle 3 — Materialize only the dependency actually required

Seven exact E01 product/test blobs are imported; historical E01 control-plane files are excluded.

### Cycle 4 — Make schema authority honest

The v2 schema gets an explicit new path and write permission. Historical v1 remains immutable.

### Cycle 5 — Preserve temporal/evidence discipline

Current E01 request identity and exact source-native timebase rules become explicit v2 binding requirements; no rational normalization or semantic timestamp authority is introduced.

### Cycle 6 — Keep downstream promotion hard-gated

E03 remains dirty until the actual exact-verified E02 successor fingerprint exists.

## 16. Success criteria

This reconciliation is ready for implementation planning only if:

1. owner approves this written spec;
2. materialization root/source/blob map is exact and internally consistent;
3. full merge and stale-base alternatives remain explicitly rejected;
4. v1 schema remains immutable;
5. v2 schema path is explicit;
6. E02 write domain explicitly includes the v2 schema path and no unrelated surface;
7. E02-MAT1 must be independently reviewed/verified before E02 writer dispatch;
8. old pre-v2 worktree remains diagnostic-only and untouched;
9. B-Minimal+ E02-vNext remains separate;
10. E03 remains locked behind actual verified E02 successor identity;
11. no protected/archive/provider/model/export/Gate/main/shared-controller action is authorized by this spec.