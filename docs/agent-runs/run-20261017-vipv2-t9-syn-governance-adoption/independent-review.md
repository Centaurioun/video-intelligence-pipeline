# Independent Technical Review: VIP V2 Task 9 Synthetic Integration Entry Design (T9-SYN)

**Review Date:** 2026-10-17  
**Reviewer:** Independent Technical Reviewer (Conversation ID: `55a1847c-0ca3-4d31-903f-d097963e8353`)  
**Target File:** `docs/agent-runs/run-20261017-task9-design-review/independent-review.md`  
**Review Disposition:** **`ACCEPT_WITH_LIMITS`**  

---

## 1. Exact Git Identity and Tree Verifications

The following Git commit and tree identities were verified directly against the repository object database via deterministic git commands (`git rev-parse`, `git ls-tree`):

| Entity | Target / Expected SHA | Verified Object SHA | Tree SHA | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Canonical `main`** | `5f65c845811af727af8c1ef92c5673669255866a` | `5f65c845811af727af8c1ef92c5673669255866a` | `4c476610072bc2c14f19fe37b8aa47e9d29447bf` | **VERIFIED** |
| **V2 Synthetic Base** | `1b55bea06dd580896cab3557ee3eaf47bec959b7` | `1b55bea06dd580896cab3557ee3eaf47bec959b7` | `553188b64a82dfcde4258fe9f63e324fc1c84ed7` | **VERIFIED** |
| **Task 1–5 Integrated Candidate** | `de6c7753430447821a1f550bdc4d3c50ab73e21c` | `de6c7753430447821a1f550bdc4d3c50ab73e21c` | `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7` | **VERIFIED** |

---

## 2. Task 5 Accepted Interface & Acceptance Record Verification

### 2.1 Blob Hash Verification at Base `1b55bea06`
Inspected via `git ls-tree 1b55bea06 <path>`:
- `experiments/persistent_local_index/embedding.py`: `blob 6f90a6a52e7e5822f311734dc2a406ec216dbe5a` (**MATCHED**)
- `src/vip_fvs/cli.py`: `blob 46b300d7fa576da0913e2ea512e6ab4c92530a84` (**MATCHED**)
- `tests/vip_fvs/integration/test_product_index_query.py`: `blob 8c26598e7c6b35bfca14f19178d47b651d5c4f92` (**MATCHED**)
- `tests/vip_fvs/unit/test_local_semantic.py`: `blob 85d345fd0929a20f252ae0fa306c9d0793f20c5e` (**MATCHED**)

### 2.2 Acceptance Record in `.orchestration/goals/.../root-state.json`
Verified in `1b55bea06:.orchestration/goals/2026-10-11-vip-v2-execution-portfolio-root/root-state.json`:
- `adopted_synthetic_exception.execution_records.t5`:
  - `owner_grant`: `"Authorize exact T5-SYN grant"`
  - `branch`: `"codex/vip-v2-task5-syn-runtime-cli-build-20261011"`
  - `base_sha`: `046aadd212de25c4b5af2842db8b901877fe68bc`
  - `head_sha`: `f6c528fe4b31d0c9949dc87d683aca1fb1d0cb9c`
  - `tree_sha`: `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7` (identical to `de6c77534` candidate tree)
  - `review`: `"ACCEPT"`
  - `tests`: `"40 passed"`
  - `reviewed_cli_guard`: `"profile-config fake index-local rejected before coordinator/engine imports, profile reads, path resolution, or invocation"`
  - `integrated_head_sha`: `de6c7753430447821a1f550bdc4d3c50ab73e21c`
  - `integrated_tree_sha`: `4b90cf31f7b7eab9fac74bc45006d8e64f6c12c7`
  - `integrated_verify`: `"ACCEPT; 40 T5-authorized tests passed; prior exact T2/T3/T4 independent accepts preserved"`

---

## 3. Evaluation and Classification of the 5 Proposed Tests

All 5 proposed tests have been evaluated against current product code in `src/vip_fvs/` and `experiments/persistent_local_index/`:

### Test 1: `test_three_synthetic_spaces_same_source_separate_generation`
- **Mechanism:** Indexes one synthetic source across three distinct synthetic spaces (differing in `model_identity`, `dimension`, or preprocessing digest).
- **Code Status:** `indexer.index_inputs` and `model_space.build_generation_spec` isolate each index into `index_root / "generations" / spec.generation_id`. This multi-space coexistence is already fully implemented by design.
- **Classification:** **B — Existing correct behavior missing only end-to-end regression coverage.**

### Test 2: `test_cross_space_query_refused_before_scoring`
- **Mechanism:** Directs a query configured for space A against an existing index directory populated under space B.
- **Code Status:** In `experiments/persistent_local_index/search.py`, `open_generation_for_query` calls `_raise_if_sibling_space_conflicts(index_root, live_spec)` prior to memory-mapping the vector array or embedding query texts, immediately raising `ValueError: SEMANTIC_SPACE_MISMATCH:...`.
- **Classification:** **B — Existing correct behavior missing only end-to-end regression coverage.**

### Test 3: `test_retrieval_hit_preserves_source_integer_pts_timebase`
- **Mechanism:** Asserts that returned `SearchHit` instances preserve discrete integer `pts`, `timebase_num`, and `timebase_den` attributes directly from SQLite rows without floating-point conversion or nominal FPS distortion.
- **Code Status:** `SearchHit` in `search.py` and `semantic_index.py` defines `pts: int`, `timebase_num: int`, `timebase_den: int`. Database schema stores integer columns, and `pts_instant` uses `Fraction(pts * num, den)`.
- **Classification:** **B — Existing correct behavior missing only end-to-end regression coverage.**

### Test 4: `test_semantic_hit_not_binding_edit_interval`
- **Mechanism:** Asserts that a semantic retrieval hit remains candidate evidence (`binding_eligible = False`, `evidence_class = "MATCHED"`) and cannot directly authorize an edit boundary or timeline placement without explicit technical refinement and editorial decision.
- **Code Status:** Enforced in `src/vip_fvs/real_source_service.py` (line 187: `"binding_eligible": False`, `"evidence_class": "MATCHED"`) and `src/vip_fvs/review_bundle.py`.
- **Classification:** **B — Existing correct behavior missing only end-to-end regression coverage.**

### Test 5: `test_unauthorized_real_source_unread_and_no_model_open`
- **Mechanism:** Verifies fail-closed behavior when an unauthorized, expired, or revoked real-source authorization is presented, ensuring failure occurs before model session initialization or source media opening.
- **Code Status:** Enforced in `src/vip_fvs/cli.py` (lines 330–344) where `require_index_local_authorization` runs prior to `_real_runtime(args)`.
- **Classification:** **B — Existing correct behavior missing only end-to-end regression coverage.**

### Scope Feasibility Assessment:
**Test-Only Feasibility: VERIFIED.** All 5 behaviors are already present and enforced in `src/` and `experiments/`. Therefore, these tests can be written **purely in a test-only scope** without modifying product code in `src/` or `experiments/`. No TDD RED/GREEN product modification is needed or permitted.

---

## 4. Concurrency & Partitioning Evaluation

- **Footprint:** The 5 tests collectively comprise approximately 120–180 lines of test code and share common synthetic fixtures (deterministic fake embedders, synthetic media generation stubs, test `SemanticSpace` instances).
- **Partitioning vs. Single Implementer Analysis:**
  - *Option 1 (Two parallel subagents across two test files):* Partitioning into File A (`test_three_synthetic_spaces...`, `test_cross_space_query...`) and File B (`test_retrieval_hit...`, `test_semantic_hit...`, `test_unauthorized_real_source...`) is technically possible without write collisions. However, it requires duplicated fixture boilerplate, two independent agent runs, two worktrees, and sequential integration overhead for a trivial ~150-line delta.
  - *Option 2 (Single test implementer lane):* Highly cohesive, zero fixture duplication, deterministic execution, and avoids violating AGENTS.md Rule 38 (*"Concurrency is adaptive, not a quota... never manufacture duplicate tasks or overlapping writers merely to occupy slots"*).
- **Concurrency Recommendation:** **A single test implementer lane is strongly recommended.** If the orchestrator mandates parallel dispatch for throughput demonstration, it must be strictly partitioned into two disjoint test file paths with no shared mutable helper modules.

---

## 5. Governance & Authority Protocol Verification

1. **Gate Status:**
   - **Task 0:** Remains **`NO_GO_BLOCKED`**.
   - **Gate B:** Remains **`NO_GO_BLOCKED`**.
   - **Task 6+ authentic model/runtime work:** Remains **`UNAUTHORIZED`**.
2. **Prerequisites for Adopting T9-SYN:**
   - Adopting T9-SYN requires:
     1. **Owner adoption of the M3 synthetic planning scope and amendment to the V2 synthetic exception contract** (the previous exception adopted in commit `533a5ce5` only authorized Tasks 2–5).
     2. **A separate, exact T9-SYN test-only execution grant** issued by the owner prior to creating worktrees or dispatching implementation lanes.

---

## 6. Independent Review Disposition & Exact Limits

### **Disposition: `ACCEPT_WITH_LIMITS`**

### Exact Limits:
1. **Scope Boundary:** Test-only execution grant. Absolutely no changes to product code in `src/` or `experiments/`.
2. **Environment & Runtime Limits:** Synthetic, model-free execution only. No model weights acquisition or reading, no MPS/hardware probe, no real media decoding, no network egress.
3. **Gate Invariant:** Task 0 and Gate B remain strictly `NO_GO_BLOCKED`. Completion of T9-SYN does not constitute or imply Gate B passage or Task 6 readiness.
4. **Execution Gate:** No worker execution may begin until owner formally approves the M3 amendment and signs the T9-SYN execution grant.

