# VIP V2 Task 9 — Synthetic Integration Entry Design & Launch Proposal (Reconciled v3.0 Final)

**Goal ID:** `2026-10-17-vip-v2-task9-synthetic-entry-design`  
**Revision:** `v3.0` (Owner Feedback & Independent Technical Review Reconciled)  
**Controller Status:** `READY_FOR_OWNER_GOVERNANCE_APPROVAL`  
**Independent Reviewer:** `55a1847c-0ca3-4d31-903f-d097963e8353` (Independent Technical Reviewer)  
**Independent Review Disposition:** **`ACCEPT_WITH_LIMITS`** ([`independent-review.md`](file:///Users/yusuf/Repos/video-intelligence-pipeline/docs/agent-runs/run-20261017-task9-design-review/independent-review.md))  
**Execution Boundary:** Read-only architectural reconciliation, evidence audit, and owner-facing proposed design. No product or test implementation code has been executed.

---

## 1. Corrected Immutable Git Identities & Tree Verification

All commit and tree objects have been verified directly against the repository object database via deterministic git commands (`git rev-parse`, `git ls-tree`):

| Entity | Target / Expected Commit SHA | Verified Object SHA | Exact Tree SHA (`^{tree}`) | Verification Status |
| :--- | :--- | :--- | :--- | :--- |
| **Canonical `main`** | `5f65c845811af727af8c1ef92c5673669255866a` | `5f65c845811af727af8c1ef92c5673669255866a` | `4c476610072bc2c14f19fe37b8aa47e9d29447bf` | **VERIFIED** |
| **Historical Merge Base** | `533a5ce5e32fdab926562b2dceed7b929297982c` | `533a5ce5e32fdab926562b2dceed7b929297982c` | `826e0a704cbfd79d5dd6f0e34cf7d613617b7878` | **VERIFIED** |
| **V2 Synthetic Base** | `1b55bea06dd580896cab3557ee3eaf47bec959b7` | `1b55bea06dd580896cab3557ee3eaf47bec959b7` | `553188b64a82dfcde4258fe9f63e324fc1c84ed7` | **VERIFIED** |
| **Task 1–5 Integrated Candidate** | `de6c7753430447821a1f550bdc4d3c50ab73e21c` | `de6c7753430447821a1f550bdc4d3c50ab73e21c` | `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7` | **VERIFIED** |

```mermaid
graph TD
    MB["Common Merge Base<br/>533a5ce5e32fdab926562b2dceed7b929297982c<br/>tree: 826e0a704cbfd79d5dd6f0e34cf7d613617b7878"]
    
    subgraph CanonicalMain ["Canonical Main Lineage (Governance / Operations Runbooks)"]
        PR76["PR #76: T45 Governance<br/>58484ffee"]
        PR77["PR #77: V2 Control Plane<br/>49da45ed2"]
        PR79["PR #79: Evidenced Native Dispatch<br/>1ae60a9b7"]
        PR83["Current Main (PR #83 Runbook)<br/>5f65c845811af727af8c1ef92c5673669255866a<br/>tree: 4c476610072bc2c14f19fe37b8aa47e9d29447bf"]
        MB --> PR76 --> PR77 --> PR79 --> PR83
    end

    subgraph V2Frontier ["V2 Milestone Execution Lineage (Milestone Durability)"]
        T1["Task 1 Accepted (ModelProfile)<br/>8d8cc6a4"]
        T2_T4["Tasks 2–4 Synthetic (Storage/Search/Adapter)<br/>fba0cdb7 -> 03b7c8d8"]
        T5["Task 5 Synthetic (FVS Runtime & CLI)<br/>de6c7753430447821a1f550bdc4d3c50ab73e21c<br/>tree: 4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7"]
        V2Base["V2 Synthetic Integration Base<br/>1b55bea06dd580896cab3557ee3eaf47bec959b7<br/>tree: 553188b64a82dfcde4258fe9f63e324fc1c84ed7"]
        MB --> T1 --> T2_T4 --> T5 --> V2Base
    end

    subgraph ProposedTask9 ["Task 9 Proposed Branch (Gated on Owner Approval)"]
        T9["T9-SYN Test Build<br/>tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py"]
        V2Base -.->|Branch Root| T9
    end
```

### Exact Reason Isolated V2 Base (`1b55bea06`) Remains Appropriate
1. **Zero Product Code Delta on Main:** `git diff --stat 533a5ce5..5f65c8458 -- src/ experiments/` is strictly empty (`0 files changed`). Main advanced solely via documentation, schemas, and Codex operations runbooks (PRs #76, #77, #79, #83).
2. **Milestone Durability Authority (`AGENTS.md` Rule 28):** Milestone execution branches, not canonical main, are the ordinary remote durability surface during execution Goals; canonical-main integration requires separate explicit owner authority.
3. **Consuming Contract Presence:** `1b55bea06` contains the integrated, tested implementations of Tasks 1–5 (`experiments/persistent_local_index/` and `src/vip_fvs/`). Branching Task 9 from `main` would lack accepted Task 2–5 code and tests, creating artificial re-implementation debt. Neither history is merged or rebased into the other.

---

## 2. Closing the Entry-Evidence Gap

### 2.1 Task 5 Accepted Interface & Acceptance Record Verification
The Task 5 interface blobs in base `1b55bea06` match the exact integrated candidate `de6c7753`:
- `experiments/persistent_local_index/embedding.py`: `blob 6f90a6a52e7e5822f311734dc2a406ec216dbe5a`
- `src/vip_fvs/cli.py`: `blob 46b300d7fa576da0913e2ea512e6ab4c92530a84`
- `tests/vip_fvs/integration/test_product_index_query.py`: `blob 8c26598e7c6b35bfca14f19178d47b651d5c4f92`
- `tests/vip_fvs/unit/test_local_semantic.py`: `blob 85d345fd0929a20f252ae0fa306c9d0793f20c5e`

**Acceptance Record in `1b55bea06:.orchestration/goals/.../root-state.json`:**
- `adopted_synthetic_exception.execution_records.t5`:
  - `owner_grant`: `"Authorize exact T5-SYN grant"`
  - `head_sha`: `f6c528fe4b31d0c9949dc87d683aca1fb1d0cb9c`
  - `tree_sha`: `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7`
  - `review`: `"ACCEPT"`
  - `tests`: `"40 passed"`
  - `integrated_head_sha`: `de6c7753430447821a1f550bdc4d3c50ab73e21c`
  - `integrated_tree_sha`: `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7`
  - `integrated_verify`: `"ACCEPT; 40 T5-authorized tests passed; prior exact T2/T3/T4 independent accepts preserved"`

### 2.2 DAG v0.4 Entry-Predicate Matrix

| Predicate / Contract Node | DAG Requirement | Current Observed Status | Resolution / Action Required |
|---|---|---|---|
| **DAG Node `M3-COVERAGE-DELTA`** | `kind: DESIGN`, `dependencies: []`, `required_authorizations: []` | **COMPLETED & INDEPENDENTLY REVIEWED** | Independent Reviewer `55a1847c` reviewed and confirmed gap matrix with disposition `ACCEPT_WITH_LIMITS`. |
| **Accepted Task 5 Synthetic Seam** | `entry_verified_evidence`: `ACCEPTED_TASK5_SYNTHETIC_SEAM` (phase `BEFORE_START`) | **SATISFIED AT BASE** | Candidate `de6c7753` (tree `4b90cf31`) passed 40 T5-authorized tests at `1b55bea06`. |
| **Proven Test Gap vs. Existing Coverage** | `entry_verified_evidence`: `INDEPENDENTLY_PROVEN_TEST_GAP_OR_ACCEPTED_EXISTING_COVERAGE` | **PROVEN & VERIFIED** | 5 concrete integration gaps verified below; classified as Category B regression coverage. |
| **`M3-SYNTHETIC-CONTRACT` Entry Predicate** | `entry_predicate`: `status: NOT_ADJUDICATED` | **PRESERVED AS `NOT_ADJUDICATED`** | Will transition to `ADJUDICATED_SATISFIED` upon Owner adoption of Part 1. |
| **`M3-SYNTHETIC-CONTRACT` Authorization** | `required_authorizations`: `TASK9_SYNTHETIC_SOURCE_AND_TEST_GRANT` (`NOT_GRANTED`) | **PRESERVED AS `NOT_GRANTED`** | Will transition to granted upon Owner approval of Part 2. |
| **Governing Plan Status** | M2/M3 plan is `DRAFT_PENDING_OWNER_PLAN_REVIEW` | **REQUIRES PLANNING ADOPTION** | Owner must formally adopt the M3 synthetic preparatory planning base. |
| **Task 0 & Gate B** | Baseline Gate Authority | **`NO_GO_BLOCKED` (PRESERVED)** | Preserved strictly unchanged; synthetic work creates no Gate B claims. |

---

## 3. Corrected Five-Test Implementation Contract

All 5 tests consume **three pure synthetic `SemanticSpace` instances** (768 V1, 768 Base, 1152 Synthetic), completely bypassing `validate_model_profile` to prevent false SO400M validation.

### Rigorous Classification:
- **Category A (Missing behavior requiring TDD RED/GREEN):** None. No product defects are currently known or manufactured.
- **Category B (Existing correct behavior missing only end-to-end regression coverage):** All 5 tests represent Category B. The underlying logic exists across `storage.py`, `indexer.py`, `search.py`, `cli.py`, and `refinement_adapter.py`, but end-to-end multi-space regression coverage is missing.

| Test Name | Existing Executable API & Types | Genuinely Missing Integration Assertion | Feasibility & Fixtures | Classification |
|---|---|---|---|---|
| **1. `test_three_synthetic_spaces_same_source_separate_generation`** | [`PersistentLocalSemanticIndexEngine.index_source`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/semantic_index.py) | Same video indexed under 3 spaces yields 3 isolated index roots, distinct `generation_id`s, and exact binary sizes (`frames * dim * 4`). | **Feasible:** `indexer.index_one_source` processes video, extracts frames, samples PTS, and appends to SQLite and binary vectors. Uses synthetic MP4 via `synth_video` in `tmp_path`. | **Category B** (Regression Coverage) |
| **2. `test_cross_space_query_refused_before_scoring`** | [`coordinator.query_local_index`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/coordinator.py) | Space 1 queried with Space 2 spec raises processor mismatch; Space 1 queried with Space 3 spec raises dimension mismatch. Spy embedder called 0 times. | **Feasible:** `search.py` `_raise_if_sibling_space_conflicts` checks metadata and rejects before embedder call. Uses in-memory strings against `tmp_path` roots. | **Category B** (Regression Coverage) |
| **3. `test_retrieval_hit_preserves_source_integer_pts_timebase`** | [`query_local_index`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/coordinator.py) & [`retrieval_adapter.retrieve`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/retrieval_adapter.py) | Candidate locators from all 3 spaces retain exact source-frame integer ticks (`source_sample_pts`) and rational timebase (`1/90000`) without float seconds conversion. | **Feasible:** Storage SQLite table and search hit metadata preserve discrete integers. Uses synthetic VFR video fixture. | **Category B** (Regression Coverage) |
| **4. `test_semantic_hit_not_binding_edit_interval`** | [`refinement_adapter.refine_retrieval_candidate`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/refinement_adapter.py) & [`editorial_plan.editorial_decision`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/editorial_plan.py) | Retrieved hits from all 3 spaces have `evidence_class == 'MATCHED'`, `binding_eligible is False`, and fail closed if passed to edit pipeline without `MEASURED` refinement. | **Feasible:** Enforced in `real_source_service.py` (`"binding_eligible": False`) and refinement adapter. Uses in-memory candidate structures. | **Category B** (Regression Coverage) |
| **5. `test_unauthorized_real_source_unread_and_no_model_open`** | [`coordinator.index_local_source`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/coordinator.py) & [`cli.main`](file:///Users/yusuf/Repos/video-intelligence-pipeline/src/vip_fvs/cli.py) | Real mode (`fake=False`) with invalid/missing `pilot_authorization` stops before `open()`, FFmpeg call, or safetensors loading. | **Feasible:** Enforced in `cli.py` (`require_index_local_authorization` runs prior to `_real_runtime`). Uses dummy restricted path and invalid token. | **Category B** (Regression Coverage) |

### Strict Defect Blocker Protocol
If executing these tests on `1b55bea06` reveals an unexpected failure in `src/vip_fvs/` or `experiments/persistent_local_index/`:
- **Strict Invariant:** The implementer **must NOT edit product code** under the test-only grant.
- **Protocol:** The test must remain strictly failing, record a `Problem` record (e.g. `VIPV2-T9-DEFECT-001`), and escalate for a separate, explicit product repair grant. Tests must never be weakened or commented out to force GREEN.

---

## 4. Concurrency & Teamwork Parallelism Audit

### Transparent Parallelism State:
1. **Design Turn 1:** Performed as distinct logical review passes by a single Teamwork Controller session without background subagents.
2. **Design Turn 2 (This Turn):** Successfully dispatched **Independent Technical Reviewer subagent (`55a1847c`)**, which independently examined git objects, verified interface blobs, reviewed the 5-test classification, and delivered the formal review memo.
3. **Subsequent Implementation Phase Concurrency Evaluation:**
   - *Option 1 (Two parallel subagents across two test files):* Partitioning into File A (`test_three_synthetic_spaces...`, `test_cross_space_query...`) and File B (`test_retrieval_hit...`, `test_semantic_hit...`, `test_unauthorized_real_source...`) is technically possible without write collisions. However, it introduces duplicate fixture boilerplate, two independent worktrees, and sequential integration overhead for a trivial ~150-line delta.
   - *Option 2 (Single test implementer lane + Independent verifier):* Highly cohesive, zero fixture duplication, deterministic execution, and adheres strictly to AGENTS.md Rule 38 (*"Concurrency is adaptive, not a quota... never manufacture duplicate tasks or overlapping writers merely to occupy slots"*).
   - **Recommendation:** **Retain ONE test implementer plus a separate independent reviewer.** This is a verified two-role pipeline rather than an artificial concurrent multi-writer speedup.

---

## 5. Two-Stage Governing Authorization Proposal

To maintain flawless governance ordering, the Owner action is structured into two separate, sequential steps:

### Stage 1: Governing Contract Amendment & Planning Adoption
```yaml
decision_id: OWNER-DECISION-VIPV2-M3-SYNTHETIC-PREPARATORY-ADOPTION-20261017
status: PROPOSED_FOR_OWNER_ADOPTION
date: 2026-10-17

governing_actions:
  - action_id: ADOPT_PLANNING_BASE
    target_plan: docs/superpowers/plans/2026-10-12-vip-v2-m2-m3-so400m-and-fvs-pts-execution-plan.md
    scope: Task 2 (M3-COVERAGE-DELTA) and Task 5 (M3-SYNTHETIC-CONTRACT) only
    status: OWNER_APPROVED_AS_EXECUTION_PACKET_PLANNING_BASE
  - action_id: AMEND_SYNTHETIC_EXCEPTION
    target_contract: docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md
    section: "Proposed pre-Gate-B synthetic exception"
    amendment: Add T9-SYN to the synthetic exception table, authorizing model-free synthetic FVS integration testing after accepted Task 5 interface.
  - action_id: ADJUDICATE_DAG_PREDICATE
    target_dag: docs/superpowers/specs/2026-10-12-vip-v2-m0-m5-unified-execution-atlas-dag-v0.4.json
    node_id: M3-SYNTHETIC-CONTRACT
    predicate: entry_predicate
    status: ADJUDICATED_SATISFIED
    evidence: docs/agent-runs/run-20261017-task9-design-review/independent-review.md
  - action_id: REAFFIRM_GATE_LIMITS
    task_0: NO_GO_BLOCKED (strictly unchanged)
    gate_b: NO_GO_BLOCKED (strictly unchanged)
    authentic_models_and_inference: UNAUTHORIZED
```

### Stage 2: Scoped Test-Only Execution Grant (Effective Only After Stage 1)
```yaml
grant_id: VIPV2-TASK9-SYNTHETIC-PREPARATORY-20261017-01
status: PROPOSED_PENDING_STAGE_1_ADOPTION
target_branch: codex/vip-v2-task9-syn-space-contract-build-20261017
base_sha: 1b55bea06dd580896cab3557ee3eaf47bec959b7
base_tree_sha: 553188b64a82dfcde4258fe9f63e324fc1c84ed7
exclusive_write_paths:
  - tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py
permitted_commands:
  - PYTHONPATH=src:experiments pytest -q tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py
prohibitions:
  - Zero model downloads, zero HuggingFace/cloud network requests.
  - Zero PyTorch inference, zero MPS device allocation.
  - Zero protected or archive media ingestion.
  - Zero edits to src/ or experiments/ persistent index product code.
  - Zero canonical main modification or merge.
resource_class: LIGHTWEIGHT_CPU_TEST
roles:
  - Implementer: 1 Codex / Antigravity worker (test author)
  - Reviewer: 1 Independent Verifier (isolated worktree receipt)
```

---

## 6. Final Design Gate

- **Immutable SHAs & Trees Verified:** `5f65c8458` (tree `4c476610`), `1b55bea06` (tree `553188b6`), `de6c77534` (tree `4b90cf31`).
- **Independent Reviewer:** `55a1847c-0ca3-4d31-903f-d097963e8353` — Disposition: **`ACCEPT_WITH_LIMITS`** ([`independent-review.md`](file:///Users/yusuf/Repos/video-intelligence-pipeline/docs/agent-runs/run-20261017-task9-design-review/independent-review.md)).
- **Test Classification:** All 5 tests verified as Category B (regression coverage); test-only scope confirmed feasible.
- **Parallelism Status:** Single implementer + independent reviewer justified; artificial multi-writer split rejected.
- **Final Controller State:** **`READY_FOR_OWNER_GOVERNANCE_APPROVAL`**
