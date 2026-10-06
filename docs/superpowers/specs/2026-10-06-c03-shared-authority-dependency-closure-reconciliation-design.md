# H3-C03 Shared-Authority Dependency-Closure Reconciliation Design

**Date:** 2026-10-06  
**Status:** APPROVED AFTER WORKSPACE-PREFLIGHT AMENDMENT; IMPLEMENTATION-PLANNING AUTHORIZED  
**Task:** `H3-C03-SHARED-AUTHORITY-DEPENDENCY-CLOSURE-RECONCILIATION`

## 1. Purpose

Resolve the remaining shared-authority blocker that prevents H3-C03 from launching after owner decision `C-OWNER-C03-SUCCESSOR-AUTHORITY-01 = A`.

Owner decision A is binding:

> Successor-enumeration/snapshot authority work is outside the current H3-C03 completion criteria. H3-C03 must be reconciled against the frozen v1.0.2 semantic scope rather than widened to include that separate future work.

This design therefore does **not** add successor-enumeration/snapshot behavior to C03.

The remaining problem is different: there is no single currently authorized repository tree that simultaneously carries the accepted C02/B02 product dependency closure, the current shared contract authority, and a launch-valid C03 contract/core binding.

The reconciliation must create that exact shared-authority base without merging historical control-plane state from dependency branches.

This design does not implement C03 lifecycle behavior, launch C04/C05, use protected/archive media, call providers, change/download models, render/export production media, promote a Gate, or merge canonical main.

## 2. Current verified authority

### 2.1 Shared/controller roots

- current integration/controller authority root:
  `integration/h3-a07-verified-adoption-20261005@2cd6095587a957575f02c2b996e881ee26c6285a`
- current canonical main:
  `9f95b25f93cf6e5011b966209d882bc0fb2e60e6`
- current Area-C operational ref after owner decision A:
  `controller/area/C@232cbccac7e5f3cd84aa47f37bb05bfc6f1753ff`

### 2.2 Owner decision A

Durable operational evidence:

`.orchestration/area-control/C/ledger/c03-successor-authority-owner-decision-20261006.json`

The decision closes the successor-enumeration/snapshot owner blocker only. It does not mark C03 READY or resolve shared contract/composition authority.

### 2.3 Accepted dependency candidates

H3-B02:

- candidate: `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`
- tree: `bf65b439798ab9484b77135406fdbf36256f98aa`
- state: VERIFIED
- produced `persistent_index_indexer = 8400a3fb52945a539995b041f72f1c1370f64d40`

H3-C01:

- candidate: `c52b1b8089b2f903cab08ceb673913bab736d5d0`
- tree: `fe0e97ca12ad5855b595affd177afb2c8aa9b40e`
- state: VERIFIED
- exact `src/vip_fvs/source_adapter.py` blob in candidate:
  `2d8798d97834b27c87965b98cde2fa52408f370f`

H3-B04:

- candidate: `73959e08ce962d9d21d294b29a703afc69e54009`
- tree: `aeed9823c3adc66f8ce6c5d2b2f4bfc0fe4b04df`
- state: VERIFIED
- produced:
  - `vip_fvs_retrieval_adapter = 348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
  - `vip_fvs_local_semantic = a00fd25861358a022f1fcfc97eae434f5bd62bc8`
  - `vip_fvs_semantic_index = e81fd15ee243b59b02bace14131c9d6b39b66701`

H3-C02:

- candidate: `44a7d4d931d5219efc781f8da54fab850ba8bcc1`
- tree: `5206b1f5c326596a02ec2295202db374f8d42ce5`
- state: VERIFIED
- exact-candidate verification: VERIFIED_PASS
- H3-B02 candidate is an ancestor of this H3-C02 candidate
- exact C02 candidate `experiments/persistent_local_index/indexer.py` blob:
  `875122c70f9b35bd6fae2a68d734f602bb7aeb84`

### 2.4 Governing C03 core

Current frozen core:

`.orchestration/remaining-work/prompts/H3-C03/v1.0.2/core.md`

- version: `h3-c03-core-v1.0.2`
- SHA-256: `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`

Its goal/deliverables remain authoritative and scope-stable.

Consumed contracts:

- `persistent_index_terminal = 3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- `persistent_index_indexer = 8400a3fb52945a539995b041f72f1c1370f64d40`
- `persistent_index_storage = c95c180dc44abc59590249880d3162cc8aab7b56`
- `locator_source_observation_semantics_v1 = 8dcbaaff709457652c9bc46ccf627f3854ae4f66`

## 3. Root cause

The blocker is not one stale file. It is a shared-authority composition gap.

### 3.1 Current integration tree is not dependency-complete for accepted C02

Examples:

- `src/vip_fvs/multi_source_index.py`
  - current integration: absent
  - accepted C02: `53779f9b45fdf7034666a5d28c0fae996180e865`

- `src/vip_fvs/source_adapter.py`
  - current integration: `02971473c5fee65e3018ea2ef06f731dc2ba6be5`
  - accepted C02/C01 lineage: `2d8798d97834b27c87965b98cde2fa52408f370f`

- `src/vip_fvs/semantic_index.py`
  - current integration: absent
  - accepted C02/B04 lineage: `e81fd15ee243b59b02bace14131c9d6b39b66701`

- `src/vip_fvs/retrieval_adapter.py`
  - current integration: `473948ce43ecc41f1b5e68a0208f58b217457fd0`
  - accepted C02/B04 lineage: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`

- `src/vip_fvs/local_semantic.py`
  - current integration: `851b18616d0b2e338e8221728bcfa5b423462156`
  - accepted C02/B04 lineage: `a00fd25861358a022f1fcfc97eae434f5bd62bc8`

- `experiments/persistent_local_index/indexer.py`
  - current integration: `b61db24259cf53f76b687ea572c24bee0037295b`
  - current registry tip: `8400a3fb52945a539995b041f72f1c1370f64d40`
  - accepted C02 candidate: `875122c70f9b35bd6fae2a68d734f602bb7aeb84`

### 3.2 Full C02 branch merge is not acceptable

The C02 lineage carries substantial historical Remaining-Work control-plane state:

- Atlas/controller changes;
- prompt/overlay history;
- launch packs;
- historical reconciliation/verification artifacts;
- unrelated project-control updates.

Those are evidence/history, not dependency product closure.

A full merge would import authority state that was not authorized merely because C02 product code is accepted.

### 3.3 Final C02 commit diff is also insufficient

The final verified C02 repair commit changes only:

- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/tests/test_indexer.py`

But the accepted C02 execution tree depends on inherited C01/B01/B02/B03/B04 product outputs, including `multi_source_index.py`, source-adapter and semantic seams.

Therefore the materialization source cannot be “final commit diff only.”

### 3.4 Registered seams versus materialized implementation blobs

The contract registry is an authority registry, not a requirement that every checkout file equal the registry's current fingerprint.

The accepted dependency closure contains three classes of registry-backed paths:

#### Already registry-consistent with the materialized target

- `vip_fvs_retrieval_adapter` → `348bf997...`
- `vip_fvs_local_semantic` → `a00fd258...`
- `vip_fvs_semantic_index` → `e81fd15e...`
- `vip_fvs_real_source_service` → `f90ec143...`
- `persistent_index_storage` → `c95c180d...`

#### Materialized implementation delta; registry authority remains historical

`vip_fvs_source_adapter`:

- registry authority remains `02971473c5fee65e3018ea2ef06f731dc2ba6be5`;
- accepted H3-C01 implementation blob materialized into DCM1 is `2d8798d97834b27c87965b98cde2fa52408f370f`.

`persistent_index_search`:

- registry authority remains `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2`;
- accepted H3-B03 implementation blob materialized into DCM1 is `c6159ddd1ddecd79948c7a8d858b52bf2e505c87`.

Neither H3-C01 nor H3-B03 currently declares the corresponding new blob as a produced contract, and H3-C03 does not consume either contract ID.

Therefore this reconciliation MUST NOT manufacture retroactive produced-contract authority for those seams merely because their accepted implementation blobs are present in the composed base.

If a future task needs either new blob as an authoritative consumed contract, that requires a separate producer/consumer contract reconciliation.

#### Requires the ordered indexer transition ledger to advance

`persistent_index_indexer`:

- current ledger/registry tip: `8400a3fb...` from H3-B02;
- accepted H3-C02 candidate blob: `875122c7...`;
- H3-C03 directly consumes this contract and directly reads/writes `indexer.py`.

Therefore C03 cannot truthfully retain the old `8400a3fb...` consumed binding while executing against the `875122c7...` materialized implementation.

## 4. Selected architecture

The reconciliation has four serial layers:

```text
current integration authority root
    ↓
exact accepted dependency-closure audit
    ↓
C03-DCM1 exact product/test materialization candidate
    ↓
independent review + exact verification
    ↓
shared-contract authority transition
    ↓
authenticated C03 materialized execution base
    ↓
scope-identical H3-C03 v1.0.3 authority
    ↓
C03 launch preflight
```

No C03 product implementation occurs until all four layers are complete.

## 5. Layer 1 — accepted dependency-closure audit

### 5.1 Closure source is the accepted dependency graph, not one branch diff

The closure audit starts from the exact verified H3-C03 hard dependencies:

- H3-C02 `44a7d4d...`
- H3-B02 `f7f41564...`

It recursively includes the exact verified product dependencies required by those candidates.

At minimum this includes verified H3-C01 and H3-B04 outputs and any other hard predecessor required to make the accepted C02 candidate execution-complete.

### 5.2 Closure path derivation

The audit builds a deterministic path/blob manifest.

Candidate paths come only from the union of **product/test write domains** of the exact verified dependency closure.

The following are excluded unconditionally:

- `.orchestration/**`
- docs that only record orchestration/history;
- launch packs;
- controller/Atlas/registry files;
- unrelated project files outside dependency task product/test ownership.

For every candidate path, record:

- owning producer task;
- exact producer candidate SHA/tree;
- current integration blob or `ABSENT`;
- accepted dependency blob or `ABSENT`;
- action:
  - `UNCHANGED`
  - `ADD`
  - `REPLACE`
  - `DELETE_REQUIRED`
- whether the path backs a registered contract.

Only `ADD` and `REPLACE` paths enter C03-DCM1 v1.

If the accepted dependency closure requires deleting a path that exists in the integration base, stop with:

`C03_MATERIALIZATION_DELETE_REQUIRES_RECONCILIATION`

Do not perform deletion under this design.

### 5.3 Overlap resolution

If more than one accepted dependency task owns the same path:

1. require an exact verified dependency ancestry relationship;
2. the latest accepted descendant in that dependency lineage owns the final blob;
3. if two incomparable accepted producers claim different blobs for the same path, stop with:
   `DEPENDENCY_CLOSURE_COMPETING_OWNER`.

Known example:

- H3-B02 owns an earlier indexer result `8400a3fb...`;
- H3-C02 is a verified descendant and carries `875122c7...`;
- therefore the accepted closure target for `indexer.py` is `875122c7...`.

### 5.4 Frozen DCM1 v1 materialization write set

Planning discovery resolved the accepted owner for every changed dependency-closure path.

The exact C03-DCM1 v1 write set is:

| Path | Accepted owner | Target blob | Action |
|---|---|---|---|
| `experiments/persistent_local_index/indexer.py` | H3-C02 | `875122c70f9b35bd6fae2a68d734f602bb7aeb84` | REPLACE |
| `experiments/persistent_local_index/search.py` | H3-B03 | `c6159ddd1ddecd79948c7a8d858b52bf2e505c87` | REPLACE |
| `experiments/persistent_local_index/tests/test_indexer.py` | H3-C02 | `63112f37840b8593db64b7fef69d2e3d173b78dd` | REPLACE |
| `experiments/persistent_local_index/tests/test_model_space.py` | H3-B01 | `4a2700d1a9e323bea928a96bd9b884e8f3e72dd8` | REPLACE |
| `experiments/persistent_local_index/tests/test_search.py` | H3-B03 | `637b65d320681d2f1ed59f3f9d7e7d8da26d4d96` | REPLACE |
| `experiments/persistent_local_index/tests/test_search_materialization.py` | H3-B03 | `a1b49b42e54837bee6918f90445defac26eb49ec` | REPLACE |
| `experiments/persistent_local_index/tests/test_source_lifecycle.py` | H3-B02 | `c5fc4cca11514b1fef239f195542b692d4cc9ea8` | REPLACE |
| `experiments/persistent_local_index/tests/test_storage.py` | H3-B01 | `c15d54d605c9ad6bdcca29f8c34c230003378bba` | REPLACE |
| `src/vip_fvs/local_semantic.py` | H3-B04 | `a00fd25861358a022f1fcfc97eae434f5bd62bc8` | REPLACE |
| `src/vip_fvs/multi_source_index.py` | H3-C02 | `53779f9b45fdf7034666a5d28c0fae996180e865` | ADD |
| `src/vip_fvs/retrieval_adapter.py` | H3-B04 | `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` | REPLACE |
| `src/vip_fvs/semantic_index.py` | H3-B04 | `e81fd15ee243b59b02bace14131c9d6b39b66701` | ADD |
| `src/vip_fvs/source_adapter.py` | H3-C01 | `2d8798d97834b27c87965b98cde2fa52408f370f` | REPLACE |
| `tests/vip_fvs/integration/test_multi_source_indexing.py` | H3-C02 | `4b95a441665d06e71c343eef95d91c01e7900f65` | ADD |
| `tests/vip_fvs/unit/test_local_semantic.py` | H3-B04 | `8224b06fa1bac42d8e75f9db56703c368ddfc1ba` | REPLACE |
| `tests/vip_fvs/unit/test_retrieval_adapter.py` | H3-B04 | `229c8410e0c620c28e5706326b544b5558c59ced` | REPLACE |
| `tests/vip_fvs/unit/test_semantic_index.py` | H3-B04 | `b100b89964cde75a68a1b4eec8834e58acda39b7` | ADD |
| `tests/vip_fvs/unit/test_source_adapter.py` | H3-C01 | `e3f608c1d7c313c4dbc4924fb02760682d4d60b1` | REPLACE |

Summary:

- 18 changed paths;
- 14 REPLACE;
- 4 ADD;
- 0 DELETE.

The closure audit also records unchanged owned paths, but they are not writable by DCM1.

If any target blob, accepted owner, or current integration source blob differs at execution time, the frozen DCM1 v1 packet is stale and must be reconciled rather than recomputed opportunistically.

### 5.4 No semantic reconstruction

The closure audit does not recreate files, normalize code, resolve conflicts manually, or infer equivalent implementations.

It binds exact Git blobs only.

## 6. Layer 2 — C03-DCM1 materialization

### 6.1 Base

C03-DCM1 starts from exactly:

`2cd6095587a957575f02c2b996e881ee26c6285a`

At execution time, if the shared integration/controller authority ref no longer resolves to that exact base, stop with:

`C03_MATERIALIZATION_AUTHORITY_STALE`

Do not automatically rebase the frozen packet.

### 6.2 Operation

Materialization is exact path/blob projection according to the frozen closure manifest.

No branch merge is used.

No dependency control-plane file is copied.

No hand-edited conflict resolution is allowed.

### 6.3 Exact changed-set requirement

The candidate changed-path set must equal the frozen materialization write set exactly.

Unexpected additions/deletions/changes fail with:

`C03_MATERIALIZATION_PATH_SET_MISMATCH`

Every resulting blob must equal the frozen target blob.

### 6.4 Candidate identity

The resulting commit SHA/tree are unknown until materialization and must never be predicted.

The candidate becomes `C03-DCM1` only after:

- writer terminal status DONE;
- exact path/blob audit;
- dependency-focused regression tests;
- independent peer review = APPROVE;
- exact-candidate peer verification = VERIFIED_PASS.

## 7. Layer 3 — shared contract transition

The shared-authority transition is performed only after exact C03-DCM1 is frozen.

### 7.1 Contract-impact audit

Cross-reference every materialized product path against the current contract registry.

For each registered seam, classify:

- `REGISTRY_ALREADY_MATCHES_TARGET`
- `MATERIALIZED_WITH_HISTORICAL_CONTRACT_AUTHORITY`
- `VERIFIED_PRODUCER_TRANSITION_REQUIRED`
- `UNAUTHORIZED_CONTRACT_DELTA`

A materialized implementation blob does not automatically become the current contract authority.

For this reconciliation:

- `vip_fvs_source_adapter` → `MATERIALIZED_WITH_HISTORICAL_CONTRACT_AUTHORITY`;
- `persistent_index_search` → `MATERIALIZED_WITH_HISTORICAL_CONTRACT_AUTHORITY`;
- `persistent_index_indexer` → `VERIFIED_PRODUCER_TRANSITION_REQUIRED`.

If H3-C03 consumed contracts expand to include source-adapter or search, or if implementation tooling requires their target blobs to become registry tips, stop with `PLAN_RECONCILIATION_REQUIRED`.

### 7.2 persistent_index_indexer transition

Known transition:

`8400a3fb52945a539995b041f72f1c1370f64d40`
→
`875122c70f9b35bd6fae2a68d734f602bb7aeb84`

Producer authority is exact verified H3-C02:

- candidate `44a7d4d931d5219efc781f8da54fab850ba8bcc1`
- tree `5206b1f5c326596a02ec2295202db374f8d42ce5`
- exact source blob `875122c7...`

This transition cannot be implemented by editing the registry alone because `persistent_index_indexer` is governed by the ordered transition ledger.

## 8. Contract-transition ledger v2

### 8.1 Preserve v1 history

The existing v1 ledger history is immutable evidence:

`V1 → B01/V2 → B02/V3`

No historical edge, digest, producer identity, candidate identity, or verification reference may be rewritten.

### 8.2 New v2 ledger schema

Create a versioned successor schema rather than silently widening the old v1 schema:

`schemas/orchestration/remaining-work-contract-transition-ledger.v2.schema.json`

The existing v1 schema remains immutable and available for historical validation.

The current ledger artifact may advance to a v2 snapshot only with:

- `schema_version = remaining-work-contract-transition-ledger.v2`;
- immutable historical first-two-edge prefix;
- exact `previous_snapshot` binding to the prior ledger snapshot commit/digest;
- a third ordered edge for H3-C02.

### 8.3 Third edge

The authorized new edge is exactly:

- contract: `persistent_index_indexer`
- ordinal: 3
- predecessor: `8400a3fb...`
- result: `875122c7...`
- producer: `H3-C02`
- candidate: `44a7d4d...`
- candidate tree: `5206b1f...`
- source path: `experiments/persistent_local_index/indexer.py`
- source blob: `875122c7...`
- verification reference: exact immutable H3-C02 verification evidence
- predecessor producer: H3-B02 exact candidate/result
- dependency evidence: immutable H3-C02 launch/verification authority proving its exact B02 dependency lineage.

No competing successor from `8400a3fb...` is allowed.

### 8.4 Validator behavior

Update `scripts/remaining_work_contracts.py` so:

- historical v1 snapshots remain valid;
- v2 current snapshots require the exact frozen B01/B02 prefix;
- v2 permits the exact authorized H3-C02 third edge;
- registry tip must equal the final ledger result;
- registry source must bind the exact H3-C02 candidate/source path;
- Atlas H3-C02 candidate SHA/tree must match the edge;
- append-only snapshot history remains mandatory;
- duplicate producer/candidate/edge identities remain rejected;
- competing successor forks remain rejected.

This design does **not** authorize an arbitrary unlimited transition DAG.

The v2 validator supports the frozen historical prefix plus the explicitly authorized linear C02 successor. A future fourth edge requires a future authority amendment unless separately generalized and approved.

### 8.5 H3-C02 produced-contract authority

The shared authority layer may record:

`H3-C02 produced_contracts += persistent_index_indexer:875122c7...`

This records an already verified product result; it does not alter C02 candidate bytes or retroactively rewrite C02 verification.

The exact ledger edge remains the controlling authority for this special contract.

## 9. C03 materialized-base authentication

Current `scripts/remaining_work_materialized_base.py` is a one-off E02 historical exception.

Do not overload its existing E02 constants silently.

### 9.1 Minimal generalization

Introduce a second explicit materialized-base profile for H3-C03 while preserving the E02 profile unchanged.

The module remains fail-closed and dispatches validation by exact task/profile identity.

C03 profile evidence must bind:

- exact controller/integration base used for the closure materialization;
- exact accepted dependency heads;
- exact closure-manifest digest;
- exact C03-DCM1 candidate SHA/tree;
- exact shared-authority transition candidate SHA/tree;
- exact materialized product/test blob map;
- exact authority-file changes permitted for registry/ledger/core/overlay activation;
- generated-at shared authority head;
- no imported dependency orchestration history.

### 9.2 No hidden merge semantics

Unlike the historical E02 materialization, C03 DCM1 is exact blob projection.

The C03 materialized-base validator must validate that projection directly rather than pretending it was a Git merge.

### 9.3 Workspace-preflight semantics for authenticated projection bases

Current workspace preflight normally requires every `dependency_heads` commit to be an ancestor of the worktree HEAD.

That rule is correct for ordinary launches and for historical merge-based materializations, but it is not a valid proof for C03-DCM1 because this design deliberately uses exact blob projection rather than Git merge ancestry.

Therefore `scripts/preflight-remaining-work-launch.py` may be amended narrowly:

- packet preflight MUST first authenticate the C03 materialized-base profile successfully;
- workspace HEAD MUST still descend from the exact overlay `base_sha`;
- when packet checks report `materialized_base = AUTHENTICATED`, workspace preflight must treat the exact dependency-head materialization as proven by the authenticated profile/reconciliation record rather than requiring raw Git ancestry to each dependency commit;
- the workspace result must expose that distinction explicitly, e.g. `dependency_materialization_mode = AUTHENTICATED_PROJECTION`;
- ordinary/non-materialized tasks retain the existing raw dependency-ancestor requirement unchanged;
- historical H3-E02 behavior must remain passing.

A materialized overlay that fails packet authentication must never receive this exception.

### 9.4 Stale-base refusal

If any of the following drift before launch:

- shared authority base;
- accepted dependency head;
- closure manifest;
- contract registry tip;
- contract ledger snapshot;
- successor core;
- overlay binding;

the C03 preflight must fail closed.

## 10. Shared-authority/tooling write surface

The shared-authority transition is not an open-ended control-plane rewrite.

Its planned write surface is limited to the exact paths needed for the approved transition:

- `.orchestration/remaining-work/atlas/contract-registry.json`
- `.orchestration/remaining-work/atlas/contract-transition-ledger.json`
- `.orchestration/remaining-work/atlas/atlas.json`
- `.orchestration/remaining-work/prompts/index.json`
- new H3-C03 v1.0.3 core files;
- new H3-C03 launch overlay and reconciliation evidence;
- standard launch-pack/controller-state artifacts only when generated by the existing launch-pack tooling after all prior gates pass;
- `schemas/orchestration/remaining-work-contract-transition-ledger.v2.schema.json`
- `scripts/remaining_work_contracts.py`
- `scripts/remaining_work_materialized_base.py`
- `scripts/preflight-remaining-work-launch.py`
- focused tests for contract-ledger, materialized-base and launch-preflight behavior.

The implementation plan must freeze the exact file list before execution.

Any additional shared-authority/tooling path requires `PLAN_RECONCILIATION_REQUIRED`; do not opportunistically widen the write surface.

The dependency product/test blobs themselves are changed only by the separately reviewed C03-DCM1 exact projection.

## 11. Scope-identical C03 core successor

After contract transition and materialized-base authentication succeed, create a versioned frozen successor:

`h3-c03-core-v1.0.3`

It must be semantically identical to v1.0.2 except for authority bindings required by the reconciled dependency state.

### 10.1 Allowed core change

Known required consumed-contract change:

- `persistent_index_indexer`
  - old: `8400a3fb...`
  - new: `875122c7...`

Other consumed C03 contract fingerprints remain unchanged unless the exact contract-impact audit proves a required transition and owner-approved design is amended.

### 10.2 Explicitly forbidden scope growth

v1.0.3 must not add:

- successor enumeration;
- filesystem snapshot authority;
- background watching;
- discovery;
- new lifecycle semantics;
- new edit/retrieval behavior;
- B-Minimal+ transition semantics.

The Goal, required deliverables, focused lifecycle tests, evidence discipline, and prohibited scope remain the v1.0.2 semantics approved by owner decision A.

## 12. C03 launch overlay

Create a new launch overlay bound to:

- exact authenticated materialized execution base;
- exact H3-C02 accepted dependency head;
- exact H3-B02 accepted dependency head;
- exact v1.0.3 core;
- current resource lease;
- no open owner decision for successor-enumeration/snapshot;
- no unresolved contract delta after shared transition;
- exact materialization reconciliation evidence.

Preflight must PASS before any C03 implementation writer is dispatched.

## 13. Verification matrix

### 13.1 Dependency-closure materialization tests

At minimum verify:

- closure path ownership is deterministic;
- overlapping path owner resolution follows accepted descendant ancestry;
- incomparable competing owners fail closed;
- no `.orchestration/**` dependency history enters DCM1;
- changed path set equals frozen closure write set;
- every projected blob equals the exact accepted producer blob;
- accepted C01/B04/B02/C02 focused product tests relevant to projected surfaces pass from DCM1;
- source/protected media remain synthetic/local only.

### 13.2 Source-adapter transition tests

Verify:

- candidate producer blob equals `2d8798...`;
- registry source is immutable candidate provenance;
- C01 historical consumed fingerprint remains preserved;
- active-consumer impact audit is explicit;
- ordinary stale consumers are not silently authorized.

### 13.3 Indexer ledger v2 tests

RED→GREEN must cover:

- v1 ledger remains valid;
- v2 schema accepts exact three-edge linear history;
- third edge must be H3-C02 exact candidate/tree/blob;
- wrong producer/candidate/tree/blob fails;
- missing predecessor evidence fails;
- competing successor from V3 fails;
- registry tip/source must equal edge 3;
- append-only previous snapshot binding required;
- historical B01/B02 authorization remains valid;
- ordinary stale consumers remain unauthorized.

### 13.4 Materialized-base preflight tests

Verify:

- legacy E02 materialized-base profile remains unchanged and passing;
- C03 profile accepts only the exact frozen composition;
- changed closure manifest fails;
- changed dependency head fails;
- changed authority base fails;
- changed registry/ledger/core/overlay binding fails;
- imported dependency control-plane state fails.

### 13.5 C03 authority tests

Verify:

- v1.0.3 core semantic scope equals v1.0.2 except authorized binding fields;
- successor-enumeration/snapshot terms are not introduced as deliverables;
- C03 Atlas/core/index/overlay bindings are exact;
- packet preflight PASS occurs only on exact authenticated materialized base.

## 14. Adoption sequence

The authorized sequence is strictly serial:

```text
read-only closure audit
→ freeze exact closure manifest
→ C03-DCM1 materialization
→ independent review
→ exact verification
→ shared contract transition candidate
→ independent review
→ exact verification
→ authenticate materialized base
→ create/bind C03 v1.0.3 + overlay
→ run exact launch preflight
→ only then authorize C03 implementation
```

No later stage may be started speculatively before the prior exact gate passes.

## 15. C04/C05 boundary

This reconciliation does not authorize C04 or C05.

C04 remains locked until C03:

- launches under exact reconciled authority;
- produces a candidate;
- passes independent review;
- passes exact-candidate verification;
- is accepted according to the project controller authority.

C05 remains downstream of C04.

## 16. Historical evidence preservation

Do not rewrite or delete:

- C03 v1.0.0/v1.0.1/v1.0.2;
- old C03 verification receipts;
- B01/B02 transition-ledger history;
- C01/C02 verification receipts;
- prior owner-action packets;
- owner decision A record.

New authority is forward-only and additive.

## 17. Alternatives rejected

### A. Change only C03's indexer fingerprint

Rejected.

The current integration tree is missing substantial accepted C02 product closure and cannot execute the accepted C02 interface merely by changing a fingerprint.

### B. Merge the complete C02 branch into current integration

Rejected.

It imports unrelated historical control-plane state and blurs product dependency materialization with project-authority history.

### C. Cherry-pick only the final C02 repair commit

Rejected.

The final repair commit contains only the last indexer/test fix and omits inherited C01/B02/B04/C02 product closure.

### D. Exact dependency-closure materialization plus shared contract transition

Selected.

It preserves the current shared authority root, imports only accepted product/test dependency outputs, keeps historical authority records separate, advances registered seams with exact producer provenance, and creates a preflight-authenticated C03 base without widening C03 semantics.

## 18. Six-Cycle Iterative Refinement

### Cycle 1 — Preserve owner scope

Successor-enumeration/snapshot remains outside C03.

### Cycle 2 — Separate product closure from authority history

Materialize exact product/test blobs only; no dependency control-plane merge.

### Cycle 3 — Attribute overlaps to the real accepted producer lineage

Later verified descendants win only when ancestry proves precedence; incomparable owners fail closed.

### Cycle 4 — Make registered contract changes explicit

Known source-adapter and indexer transitions are treated as shared authority, not hidden side effects of composition.

### Cycle 5 — Extend the special indexer ledger forward, never rewrite history

Ledger v2 preserves the exact B01/B02 prefix and adds the exact verified C02 successor.

### Cycle 6 — Authenticate the final base before C03 launch

C03 does not start until the exact materialized product closure, contract authority, successor core, and overlay all pass preflight together.

## 19. Success criteria for this design

This design is ready for implementation planning only when the owner approves this written spec and all of the following are explicit:

1. owner decision A remains binding;
2. exact current integration root is preserved as materialization base;
3. dependency closure is derived from accepted task product/test ownership, not whole branch history;
4. overlap resolution is ancestry-based and fail-closed;
5. no dependency orchestration history is materialized;
6. C03-DCM1 is independently reviewed and exact-verified;
7. materialized `vip_fvs_source_adapter` and `persistent_index_search` blobs do not silently acquire new registry authority;
8. `persistent_index_indexer` alone advances through the versioned append-only ledger successor required by C03;
9. legacy ledger v1 and E02 materialized-base behavior remain valid;
10. workspace preflight accepts C03 exact projection only after packet-level materialized-base authentication and preserves ordinary ancestry checks;
11. C03 v1.0.3 is scope-identical except required authority bindings;
12. exact launch preflight must pass before C03 implementation;
13. C04/C05 remain locked;
14. no protected/archive/provider/model/export/Gate/main action is authorized by this spec.