# H3-C03 Shared-Authority Dependency-Closure Reconciliation Implementation Plan

**Status:** DRAFT_FOR_OWNER_REVIEW — revised after the approved workspace-preflight amendment.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce an exact, independently reviewed/verified H3-C03 launch base that contains the accepted dependency product/test closure, advances only the required `persistent_index_indexer` contract authority through ledger v2, authenticates the composed base, and launches scope-identical C03 v1.0.3 without implementing C03 product behavior.

**Architecture:** Execute serial immutable layers: exact 18-path `C03-DCM1` projection → reviewed tooling support → execution-base A (indexer authority + ledger v2 + scope-identical v1.0.3 core) → activation-head B (reconciliation record + overlay + READY bindings) → launch-pack head C (batch-009 + controller state + packet/workspace preflight evidence). C03 implementation uses A as its product base while B/C carry control-plane activation, avoiding self-reference.

**Tech Stack:** Git/GitHub, Python 3, pytest, JSON/JSON Schema, existing Remaining-Work Atlas/contract/preflight tooling, `.venv-gate0`, Area Controller Peer Worker Lifecycle v2.

**Spec:** `docs/superpowers/specs/2026-10-06-c03-shared-authority-dependency-closure-reconciliation-design.md`

## Global Constraints

- Owner decision `C-OWNER-C03-SUCCESSOR-AUTHORITY-01 = A` remains binding.
- Do not add successor-enumeration/snapshot authority or behavior to C03.
- Exact materialization base is `2cd6095587a957575f02c2b996e881ee26c6285a`.
- Exact accepted dependency candidates are:
  - H3-B01 `4bbb267c654dbe3c251041da4b297d7ef1f48556`
  - H3-B02 `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`
  - H3-B03 `b73416b731b5332d780c56692ee5f42911d1fae8`
  - H3-B04 `73959e08ce962d9d21d294b29a703afc69e54009`
  - H3-C01 `c52b1b8089b2f903cab08ceb673913bab736d5d0`
  - H3-C02 `44a7d4d931d5219efc781f8da54fab850ba8bcc1`
- DCM1 v1 writes exactly the 18 paths frozen in the approved amended spec: 14 REPLACE, 4 ADD, 0 DELETE.
- If any current integration source blob, accepted owner, accepted candidate, or target blob differs at execution time, return `C03_MATERIALIZATION_AUTHORITY_STALE`; do not recompute the manifest opportunistically.
- No dependency `.orchestration/**` history may enter DCM1.
- `vip_fvs_source_adapter` and `persistent_index_search` target blobs may be materialized but MUST NOT be promoted to new registry authority by this plan.
- Only `persistent_index_indexer` advances:
  `8400a3fb52945a539995b041f72f1c1370f64d40 → 875122c70f9b35bd6fae2a68d734f602bb7aeb84`.
- Existing transition-ledger v1 history is immutable.
- Existing H3-E02 materialized-base behavior must remain passing and unchanged.
- C03 v1.0.3 is scope-identical to v1.0.2 except the approved authority binding changes.
- C03 product implementation is not part of this plan.
- C04/C05 remain locked.
- No provider/cloud calls, model download/change, protected/archive-media execution, production render/export, Gate promotion, destructive Git, force push, or canonical-main merge.
- Substantial writers/reviewers/verifiers are peer/top-level Luna Medium; Area-C Main remains Luna High.

## Review Focus

1. **Authority laundering:** a materialized implementation blob must not become a registry tip unless an explicit verified producer transition authorizes it.
2. **Closure contamination:** DCM1 must contain exactly the 18 frozen product/test paths and no dependency orchestration/control-plane history.
3. **Ledger history rewrite:** ledger v2 must preserve the exact v1 baseline/B01/B02 prefix and append only the exact C02 third edge.
4. **Materialized-base false positive:** unrelated H3-C03 overlays or modified reconciliation records must not authenticate as the approved composed base; historical H3-E02 must still pass.
5. **Scope creep:** v1.0.3 must not add successor-enumeration/snapshot requirements or change C03 Goal/deliverables/write-domain/focused tests beyond the exact approved contract binding.

---

### Task 1: Freeze reconciliation authority and the exact DCM1 manifest

**Files:**
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/authority-map.json`
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/dcm1-materialization-manifest.json`
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/contract-impact-audit.json`
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/historical-authority-disposition.json`

**Interfaces:**
- Consumes: approved amended spec, owner decision A, exact current Git objects.
- Produces: immutable input manifests consumed by Tasks 2–5.

- [ ] **Step 1: Revalidate mutable authority before freezing**

Fresh-check:
- `integration/h3-a07-verified-adoption-20261005 == 2cd6095587a957575f02c2b996e881ee26c6285a`;
- exact accepted candidates/trees still match Atlas VERIFIED state;
- owner decision A remains durable on `controller/area/C`;
- `main` and shared controller authority have not been unexpectedly advanced.

Expected: all exact matches. Any mismatch stops planning execution with `C03_RECONCILIATION_AUTHORITY_STALE`.

- [ ] **Step 2: Write the exact DCM1 manifest**

Record exactly these changed paths and target blobs:

| Path | Owner | Target blob | Action |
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

Also record each path's current integration blob or `ABSENT`, producer candidate SHA/tree, and manifest SHA-256.

- [ ] **Step 3: Write the contract-impact audit**

Pin:
- registry-already-matching seams: retrieval adapter, local semantic, semantic index, real-source service, storage;
- `vip_fvs_source_adapter` = materialized implementation delta only; registry authority remains `02971473...`;
- `persistent_index_search` = materialized implementation delta only; registry authority remains `f4444370...`;
- `persistent_index_indexer` = exact required transition `8400a3... → 875122c7...`.

Assert that no other DCM1 changed path backs a registered contract.

- [ ] **Step 4: Validate the manifest**

Programmatically assert:
- 18 unique changed paths;
- 14 REPLACE + 4 ADD + 0 DELETE;
- every owner is one of B01/B02/B03/B04/C01/C02;
- every target blob exists at the exact owner candidate;
- every current source blob/absence still matches the integration base;
- no path begins with `.orchestration/`;
- source-adapter/search are not listed as contract transitions;
- indexer is the only required registry/ledger transition.

Expected: PASS.

- [ ] **Step 5: Commit Task 1 artifacts**

Commit message:
`docs: freeze C03 dependency-closure reconciliation inputs`

---

### Task 2: Build and freeze the exact C03-DCM1 materialization candidate

**Files:**
- Modify exactly the 18 paths in Task 1's frozen manifest.
- Create operational evidence only under:
  - `.orchestration/worker-receipts/C/C03-DCM1/<WORKER_GENERATION>.json`
  - `.orchestration/remaining-work/runs/H3-C03/dependency-closure-materialization/`

**Interfaces:**
- Consumes: Task 1 frozen manifest.
- Produces: exact reviewed/verified `C03-DCM1` SHA/tree used as the base for Task 3.

- [ ] **Step 1: Dispatch one isolated DCM1 peer writer**

Worker:
- peer/top-level Luna Medium;
- exact base `2cd6095587a957575f02c2b996e881ee26c6285a`;
- Peer Worker Lifecycle v2;
- branch template `integration/c03-dcm1-<YYYYMMDD>-<GENERATION>`;
- no native-subagent writer fallback.

The worker must verify all Task-1 source blobs before writing.

- [ ] **Step 2: Materialize exact blobs only**

For each Task-1 path:
- REPLACE: write the exact Git blob bytes from the declared owner candidate;
- ADD: create the exact Git blob bytes from the declared owner candidate.

No semantic edits, formatting, normalization, merge, cherry-pick, or conflict resolution are allowed.

- [ ] **Step 3: Verify exact changed set and blob map**

Assertions:
- `git diff --name-status <BASE>...HEAD` contains exactly the 18 frozen paths;
- no DELETE;
- every HEAD blob equals Task-1 target blob;
- no `.orchestration/**` path changed in the product candidate;
- no untracked product source/test files;
- `git diff --check` passes.

- [ ] **Step 4: Run accepted dependency regression suites**

Run:

`PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_model_space.py experiments/persistent_local_index/tests/test_storage.py experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_search.py experiments/persistent_local_index/tests/test_search_materialization.py`

Run:

`PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_source_adapter.py tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_semantic_index.py tests/vip_fvs/integration/test_multi_source_indexing.py`

Run:

`PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m compileall -q src/vip_fvs experiments/persistent_local_index`

Expected: all PASS. Missing interpreter/environment returns BLOCKED, never DONE.

- [ ] **Step 5: Commit and non-force push DCM1 candidate**

Terminal receipt records:
- exact base SHA;
- exact candidate SHA/tree;
- exact 18 paths;
- exact manifest digest;
- test results;
- push status.

- [ ] **Step 6: Gate DCM1 independently**

Dispatch:
- new independent peer Luna Medium reviewer;
- new independent peer Luna Medium exact-candidate verifier.

Require:
- review = APPROVE;
- verification = VERIFIED_PASS;
- exact path/blob map = MATCH.

Only then freeze that SHA/tree as `C03-DCM1`.

---

### Task 3: Implement ledger-v2 and C03 materialized-base tooling with TDD

**Files:**
- Create: `schemas/orchestration/remaining-work-contract-transition-ledger.v2.schema.json`
- Modify: `scripts/remaining_work_contracts.py`
- Modify: `scripts/remaining_work_materialized_base.py`
- Modify: `scripts/preflight-remaining-work-launch.py`
- Test: `tests/scripts/test_remaining_work_contracts.py`
- Test: `tests/scripts/test_contract_transition_ledger_schema.py`
- Test: `tests/scripts/test_materialized_base_validation.py`
- Test: `tests/scripts/test_preflight_remaining_work_launch.py`
- Create fixture(s) under: `tests/scripts/fixtures/`

**Interfaces:**
- Consumes: exact frozen C03-DCM1 SHA/tree from Task 2; existing ledger v1 snapshot at `2cd6095...`.
- Produces: reviewed/verified tooling candidate capable of validating ledger v2 and the exact C03 materialized-base profile while preserving v1/E02 compatibility.

- [ ] **Step 1: Write RED ledger-v2 schema/validator tests**

Add tests proving:
- existing v1 snapshot still validates;
- v2 requires `schema_version = remaining-work-contract-transition-ledger.v2`;
- v2 `sequence = 2`;
- `previous_snapshot.commit_sha = 2cd6095587a957575f02c2b996e881ee26c6285a`;
- `previous_snapshot.digest = 2e79189cf7f27b494d1912b90eec595fdadb90d84af0605dcd8ba3f78a07311f`;
- first two edges are byte-for-byte the historical B01/B02 prefix;
- third edge must be:
  - `edge_id = persistent_index_indexer:3`
  - predecessor `8400a3fb52945a539995b041f72f1c1370f64d40`
  - result `875122c70f9b35bd6fae2a68d734f602bb7aeb84`
  - producer `H3-C02`
  - candidate `44a7d4d931d5219efc781f8da54fab850ba8bcc1`
  - tree `5206b1f5c326596a02ec2295202db374f8d42ce5`
  - source path `experiments/persistent_local_index/indexer.py`
  - source blob `875122c70f9b35bd6fae2a68d734f602bb7aeb84`;
- third-edge dependency evidence binds:
  - commit `2cd6095587a957575f02c2b996e881ee26c6285a`
  - `.orchestration/remaining-work/prompts/H3-C02/overlay-verify-batch008.json`
  - blob `8fbeb4301b9245968108975cc27a7fbb27d863e2`
  - predecessor task H3-B02
  - predecessor candidate `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`;
- wrong producer/candidate/tree/blob/predecessor/evidence fails;
- competing successor from `8400a3...` fails;
- duplicate producer/candidate fails;
- registry tip/source must equal edge 3.

Expected initial result: FAIL because v2/edge3 are unsupported.

- [ ] **Step 2: Implement version-aware ledger validation**

In `scripts/remaining_work_contracts.py`:
- preserve `transition_ledger_digest(ledger: dict) -> str`;
- keep historical v1 strict behavior;
- make approved-sequence validation version-aware;
- define the explicit approved v2 third-edge constants/evidence;
- generalize dependency-evidence validation only enough to accept the exact approved edge-3 evidence;
- do not introduce an arbitrary unlimited transition DAG.

- [ ] **Step 3: Run ledger tests GREEN**

Run:

`PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py`

Expected: PASS, including historical v1 tests.

- [ ] **Step 4: Write RED C03 materialized-base tests**

Extend `tests/scripts/test_materialized_base_validation.py` with a second explicit profile.

Tests must prove:
- historical E02 profile still authenticates unchanged;
- H3-C03 profile recognizes only the exact C03 overlay/reconciliation shape;
- exact Task-1 manifest digest and exact Task-2 DCM1 SHA/tree are required;
- dependency heads must be exact C02/B02 candidates;
- execution base must descend from exact DCM1;
- all 18 projected blobs must equal the frozen target map;
- dependency `.orchestration/**` import causes refusal;
- changed authority base, DCM1 SHA/tree, manifest digest, registry tip, ledger snapshot binding, core version or overlay binding fails;
- the profile must not hard-code a future unknown activation-head SHA: it validates `generated_at_head` structurally by proving that commit descends from the exact execution base and contains the exact reconciliation-record/overlay blobs referenced by the active C03 authority;
- `current_controller_sha` is compared to the reconciliation record's exact canonical-main-at-activation field so a later canonical-main move fails closed;
- unrelated C03 overlay does not become a materialized-base candidate;
- a required DELETE is rejected.

Expected initial result: FAIL because only the E02 one-off profile exists.

- [ ] **Step 5: Refactor materialized-base validation into explicit profiles**

In `scripts/remaining_work_materialized_base.py`:
- preserve existing E02 constants and behavior;
- keep public signatures:
  - `is_materialized_base_candidate(task_id: str, overlay: dict, *, overlay_ref: str | None = None) -> bool`
  - `validate_materialized_base(root: Path, task_id: str, node: dict, overlay: dict, *, current_controller_sha: str, generated_at_head: str | None = None, overlay_ref: str | None = None) -> str | None`;
- dispatch internally to an unchanged E02 profile or the new C03 profile;
- C03 profile validates exact blob projection/reconciliation evidence rather than merge-parent semantics;
- future execution-base/activation SHAs are taken only from the exact authenticated reconciliation/overlay/manifest chain; do not hard-code a SHA that is unknown when the tooling candidate is built;
- `generated_at_head` must be an actual commit descending from the authenticated execution base and must contain the exact active reconciliation/overlay blobs;
- `current_controller_sha` must equal the reconciliation record's pinned canonical-main-at-activation SHA;
- no generic fallback profile.

- [ ] **Step 6: Write RED workspace-preflight projection tests**

In `tests/scripts/test_preflight_remaining_work_launch.py`, add cases proving:

- packet preflight must authenticate the exact C03 materialized-base profile before any workspace projection exception exists;
- a clean C03 workspace whose HEAD descends from exact overlay `base_sha` passes even though C02/B02 dependency commits are not Git ancestors, **only** when packet checks report the profile authenticated;
- successful workspace output records `dependency_materialization_mode = AUTHENTICATED_PROJECTION`;
- the same non-ancestral workspace fails when the overlay/reconciliation record is altered so packet authentication fails;
- ordinary/non-materialized BUILD tasks still require raw dependency ancestry;
- historical H3-E02 materialized-base/preflight tests remain unchanged and passing.

Expected initial result: FAIL because `workspace_preflight()` currently enforces raw dependency ancestry unconditionally.

- [ ] **Step 7: Implement the narrow workspace-preflight exception**

In `scripts/preflight-remaining-work-launch.py`:

- do not weaken `packet_preflight()`;
- keep the requirement that workspace HEAD descends from exact `overlay.base_sha`;
- obtain the already-authenticated materialized-base result from packet preflight;
- for authenticated materialized projection only, replace per-dependency raw ancestor checks with the exact profile-authenticated dependency evidence and return `dependency_materialization_mode = AUTHENTICATED_PROJECTION`;
- for every ordinary/non-materialized task, preserve the current raw dependency-ancestor loop and failure code.

Do not add a generic “ignore dependency ancestry” switch.

- [ ] **Step 8: Run materialized-base/workspace-preflight tests GREEN**

Run:

`PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/scripts/test_materialized_base_validation.py tests/scripts/test_preflight_remaining_work_launch.py`

Expected: PASS, including all historical E02 and ordinary dependency-ancestry tests.

- [ ] **Step 9: Run combined tooling regression**

Run:

`PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py tests/scripts/test_materialized_base_validation.py tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_verify_remaining_work_atlas.py`

Run:
`git diff --check`

Expected: PASS.

- [ ] **Step 10: Commit/push tooling candidate and gate independently**

Commit message:
`feat: support authenticated C03 dependency-closure authority`

Then dispatch independent peer review + exact verification. Require APPROVE + VERIFIED_PASS before Task 4.

---

### Task 4: Build and verify execution-base A, then activation-head B

**Files for execution-base A:**
- Modify: `.orchestration/remaining-work/atlas/contract-registry.json`
- Modify: `.orchestration/remaining-work/atlas/contract-transition-ledger.json`
- Modify: `.orchestration/remaining-work/atlas/atlas.json` only for the shared registry mirror and H3-C02 produced-contract authority; H3-C03's active Atlas/core/overlay binding remains untouched on A
- Create: `.orchestration/remaining-work/prompts/H3-C03/v1.0.3/core.md`
- Create: `.orchestration/remaining-work/prompts/H3-C03/v1.0.3/core.json`

**Files for activation-head B:**
- Modify: `.orchestration/remaining-work/atlas/atlas.json`
- Modify: `.orchestration/remaining-work/prompts/index.json`
- Create: `.orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json`
- Create: `.orchestration/remaining-work/runs/H3-C03/dependency-closure-reconciliation-20261006.json`

**Interfaces:**
- Consumes: exact reviewed/verified DCM1 from Task 2 and exact reviewed/verified tooling candidate from Task 3.
- Produces:
  - exact reviewed/verified **execution-base A** used as the C03 worker `base_sha`;
  - exact reviewed/verified **activation-head B** that binds overlay/Atlas authority to execution-base A.

- [ ] **Step 1: Start from the exact verified tooling candidate**

The tooling candidate must descend from exact C03-DCM1.

Verify ancestry and exact Task-1 blob manifest before any shared-authority mutation.

- [ ] **Step 2: Advance only `persistent_index_indexer` registry authority**

Update:
- Atlas `contract_registry.persistent_index_indexer = 875122c70f9b35bd6fae2a68d734f602bb7aeb84`;
- provenance registry entry:
  - fingerprint `875122c70f9b35bd6fae2a68d734f602bb7aeb84`;
  - kind `GIT_BLOB`;
  - source `experiments/persistent_local_index/indexer.py@44a7d4d931d5219efc781f8da54fab850ba8bcc1`.

Assert unchanged:
- `vip_fvs_source_adapter` registry fingerprint/source;
- `persistent_index_search` registry fingerprint/source.

- [ ] **Step 3: Record H3-C02 as the exact indexer producer**

Preserve H3-C02 historical consumed contracts and candidate-generation `contract_fingerprints`.

Add/update only H3-C02 `produced_contracts` so:

`persistent_index_indexer = 875122c70f9b35bd6fae2a68d734f602bb7aeb84`.

Do not rewrite its historical verification receipt.

- [ ] **Step 4: Append ledger-v2 edge 3**

Preserve the existing v1 snapshot as immutable historical evidence:
- sequence 1;
- digest `2e79189cf7f27b494d1912b90eec595fdadb90d84af0605dcd8ba3f78a07311f`;
- exact B01/B02 edge prefix.

Write the current ledger snapshot as:
- schema `remaining-work-contract-transition-ledger.v2`;
- sequence 2;
- `previous_snapshot.commit_sha = 2cd6095587a957575f02c2b996e881ee26c6285a`;
- `previous_snapshot.digest = 2e79189cf7f27b494d1912b90eec595fdadb90d84af0605dcd8ba3f78a07311f`;
- exact unchanged historical prefix;
- exact H3-C02 third edge from Task 3;
- recomputed canonical digest.

- [ ] **Step 5: Create scope-identical H3-C03 v1.0.3**

Copy v1.0.2 semantics and change only:
- `version = h3-c03-core-v1.0.3`;
- core `sha256` to the new `core.md` digest;
- consumed `persistent_index_indexer` fingerprint:
  `8400a3fb52945a539995b041f72f1c1370f64d40 → 875122c70f9b35bd6fae2a68d734f602bb7aeb84`.

Assert semantic equality to v1.0.2 for:
- goal;
- dependencies;
- expected_deliverables;
- read_scope;
- write_domain;
- all other consumed contracts;
- prohibited_scope;
- focused_tests;
- verification hooks;
- H4 guidance;
- parallelism contract;
- failure policy;
- receipt contract;
- executor mode/resource class.

Assert no successor-enumeration/snapshot deliverable was introduced.

- [ ] **Step 6: Keep H3-C03 inactive on execution-base A**

On execution-base A:
- create the new v1.0.3 core files, but do **not** bind H3-C03 Atlas or prompt-index authority to them yet;
- leave H3-C03 in its prior non-launchable dirty state with its prior active core/overlay binding;
- do not install the final overlay;
- do not set READY;
- do not generate a launch pack;
- C04/C05 remain locked.

A therefore contains the exact execution bytes, tooling, ledger/registry authority and the unbound successor core, while the active C03 control-plane binding remains internally consistent until B.

This commit is **execution-base A**. Its SHA/tree are unknown until committed.

- [ ] **Step 7: Verify and gate execution-base A**

Run:

`PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py tests/scripts/test_materialized_base_validation.py tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_verify_remaining_work_atlas.py`

Run the canonical Atlas verifier and `git diff --check`.

Then:
- commit/non-force push A;
- independent peer review = APPROVE;
- exact verification = VERIFIED_PASS.

Only then freeze exact A SHA/tree as the C03 **execution base**.

- [ ] **Step 8: Write the reconciliation record on top of exact A**

Create the reconciliation record with no self-reference to its containing commit.

It must bind:
- original integration root `2cd6095587a957575f02c2b996e881ee26c6285a`;
- exact canonical main SHA observed when activation authority is prepared;
- exact Task-1 manifest digest;
- exact C03-DCM1 SHA/tree;
- exact tooling candidate SHA/tree;
- exact execution-base A SHA/tree;
- all 18 target blobs;
- exact accepted dependency heads;
- no imported dependency control-plane state;
- indexer ledger/registry transition;
- source-adapter/search historical-registry disposition.

Compute and record the reconciliation-file SHA-256 used by the overlay.

- [ ] **Step 9: Create the final overlay and activate H3-C03 on activation-head B**

Create:

`.orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json`

with:
- task `H3-C03`;
- version `h3-c03-overlay-after-dependency-closure-reconciliation-v1.0.0`;
- `base_sha = <EXACT_EXECUTION_BASE_A_SHA>`;
- branch = the future isolated C03 implementation branch name/pattern required by the launch packet;
- dependency heads:
  - H3-C02 = `44a7d4d931d5219efc781f8da54fab850ba8bcc1`;
  - H3-B02 = `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`;
- exact reconciliation path + SHA-256;
- no open successor-enumeration owner problem;
- `contract_deltas = []`;
- exact resource leases.

Update H3-C03 Atlas and prompt-index authority atomically on B:
- state = READY;
- exact v1.0.3 core ref/digest;
- exact overlay ref;
- exact consumed indexer fingerprint;
- exact C02/B02 dependencies;
- no C04/C05 unlock.

Commit this as **activation-head B**.

B may reference A because A is already immutable; B must not self-reference its own SHA.

- [ ] **Step 10: Verify and gate activation-head B**

Run the combined tooling/Atlas tests again plus direct semantic comparison v1.0.2 ↔ v1.0.3.

Require:
- changed paths from A to B limited to the approved reconciliation/overlay/Atlas/index activation surface;
- independent peer review = APPROVE;
- exact verification = VERIFIED_PASS.

Freeze exact B SHA/tree as the **activation authority head**.

---

### Task 5: Generate launch-pack head C and prove packet + workspace preflight

**Files:**
- Create with existing renderer:
  - `.orchestration/remaining-work/launch-packs/batch-009/manifest.json`
  - generated H3-C03 prompt under `.orchestration/remaining-work/launch-packs/batch-009/prompts/`
- Modify: `.orchestration/remaining-work/controller-state.json`
- Create: `.orchestration/remaining-work/runs/H3-C03/shared-authority-launch-preflight-20261006.json`
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/final-reconciliation-receipt.json`
- Create: `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/c-main-resume-handoff.md`

**Interfaces:**
- Consumes:
  - exact execution-base A;
  - exact activation-head B.
- Produces:
  - exact **launch-pack head C**;
  - `READY_FOR_C03_EXECUTION` handoff for the existing C Main Controller.
- Does not execute C03 product implementation.

- [ ] **Step 1: Render batch-009 from exact activation-head B**

Check out/work from exact activation-head B and run the existing renderer:

`PYTHONPATH=src:. .venv-gate0/bin/python scripts/render-remaining-work-launch-pack.py --batch-id batch-009 --generated-at-head <EXACT_ACTIVATION_HEAD_B_SHA> --output-dir .orchestration/remaining-work/launch-packs/batch-009 <EXCLUDE_FLAGS_FOR_ALL_NON_C03_READY_TASKS>`

Requirements:
- manifest contains H3-C03 exactly once;
- H3-C03 overlay ref is the reconciled overlay;
- generated-at-head is exact B;
- do not manually author the generated prompt body;
- default this plan excludes every other READY task from batch-009 unless a separately approved portfolio decision explicitly includes it.

- [ ] **Step 2: Update controller state without dispatching**

Set:
- `current_launch_pack_ref = .orchestration/remaining-work/launch-packs/batch-009/manifest.json`;
- current pack state = GENERATED_NOT_DISPATCHED;
- generated/not-dispatched stage fields consistently;
- `launch_base_sha = <EXACT_EXECUTION_BASE_A_SHA>`;
- `last_reconciliation_ref` to the exact C03 dependency-closure reconciliation evidence.

Do not mark any prompt dispatched.

Commit launch pack + controller state as **launch-pack head C**.

- [ ] **Step 3: Run exact packet preflight on head C**

Run:

`PYTHONPATH=src:. .venv-gate0/bin/python scripts/preflight-remaining-work-launch.py packet --task-id H3-C03 --overlay .orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json`

Required result:
- status = PASS;
- lane = BUILD;
- dependencies = MATCH;
- contracts = MATCH including indexer `875122c7...`;
- transition ledger = VALID;
- materialized base = AUTHENTICATED;
- exact v1.0.3 core hash = MATCH;
- no open problem/contract delta;
- launch manifest `generated_at_head = B` satisfies the C03 materialized profile;
- returned base_sha = exact execution-base A.

- [ ] **Step 4: Prove workspace preflight on a clean isolated worktree from A**

Create a clean disposable verification worktree/branch with HEAD exactly A or a no-product-change descendant of A compatible with the overlay branch contract.

Run from the controller checkout at head C:

`PYTHONPATH=src:. .venv-gate0/bin/python scripts/preflight-remaining-work-launch.py workspace --task-id H3-C03 --overlay .orchestration/remaining-work/prompts/H3-C03/overlay-after-dependency-closure-reconciliation-001.json --worktree <CLEAN_C03_WORKTREE>`

Required result:
- status = PASS;
- lane = BUILD;
- workspace HEAD descends from exact A;
- `dependency_materialization_mode = AUTHENTICATED_PROJECTION`;
- no requirement that C02/B02 commits be raw Git ancestors of the workspace HEAD.

Negative control:
- alter/use a fixture with invalid reconciliation/profile evidence;
- packet authentication must fail, and workspace preflight must not apply the projection exception.

- [ ] **Step 5: Run final verification-before-completion**

Fresh-verify:
- all reconciliation JSON parses;
- ledger v1 historical schema/tests remain valid;
- ledger v2 current snapshot validates;
- H3-E02 historical materialized-base/preflight tests pass unchanged;
- exact DCM1 ancestry/blob manifest is reachable;
- source-adapter/search registry authority did not change;
- C03 v1.0.3 semantic scope comparison passes;
- packet preflight PASS on head C;
- workspace preflight PASS via authenticated projection;
- C04/C05 remain locked;
- no C03 product implementation path changed after DCM1;
- integration authority ref still equals the frozen `2cd6095587a957575f02c2b996e881ee26c6285a` at package verification time;
- canonical main still equals the activation record's pinned canonical-main SHA;
- main remains unmerged/unpromoted.

- [ ] **Step 6: Write final receipt and C Main resume handoff**

Receipt status:

`READY_FOR_C03_EXECUTION`

Record exact:
- DCM1 SHA/tree;
- tooling candidate SHA/tree;
- execution-base A SHA/tree;
- activation-head B SHA/tree;
- launch-pack head C SHA/tree;
- batch-009 manifest digest/path;
- packet + workspace preflight results.

The handoff instructs the existing terminal/claimed C Main Controller to start a **new Goal**, adopt launch authority head C, and dispatch C03 implementation from exact execution-base A using unchanged v1.0.3 product scope.

Do not auto-launch C04.

- [ ] **Step 7: Independent final launch-package verification**

A new peer Luna Medium exact verifier checks head C, receipt, pack, controller state, packet preflight evidence and workspace-preflight evidence.

Require `VERIFIED_PASS`.

- [ ] **Step 8: Non-force push final launch package**

Commit message:

`orchestration: finalize reconciled H3-C03 launch authority`

## Six-Cycle Plan Refinement

### Cycle 1 — Owner scope
A remains binding; no successor-enumeration/snapshot work enters C03.

### Cycle 2 — Exact dependency closure
Only the frozen 18 accepted product/test blobs materialize; no branch merge or control-plane inheritance.

### Cycle 3 — Contract honesty
Source-adapter/search implementation blobs remain historical registry authority; only C03's directly consumed indexer advances.

### Cycle 4 — Ledger history
v1 remains valid; v2 appends one exact C02 successor with immutable previous-snapshot binding.

### Cycle 5 — Authentication
C03 materialized-base validation is a separate exact profile; authenticated projection is propagated narrowly into workspace preflight while historical E02 and ordinary ancestry behavior remain unchanged.

### Cycle 6 — Launch isolation
Execution-base A, activation-head B and launch-pack head C are distinct immutable identities; only exact packet+workspace-preflight-passing C03 v1.0.3 authority is handed to C Main, while C04/C05 remain locked.