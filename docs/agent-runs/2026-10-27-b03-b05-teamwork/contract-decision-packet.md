# Owner Contract Decision Packet: H3-B03 → H3-B04 → H3-B05 Convergence

**Repository**: `https://github.com/Centaurioun/video-intelligence-pipeline`  
**Target Canonical Main**: `e98660b32078ac163b7b74655651bc55ad8315d3`  
**Existing H0 Evidence**: Draft PR #227 (`c47ee0713edf1da3e572bd1f9eb7af070b6c4594`)  
**Scope**: Bounded Owner Decision Packet for B03, B04, and B05 Governing-Contract Convergence  
**Status**: `EVIDENCE_PRESERVED_DECISION_PENDING_OWNER_ACTION`  
**Notice**: This packet conveys exact contract evidence and proposed versioned successor text for explicit Owner adoption. It does **not** autonomously adopt any contract, modify `atlas.json`, mutate `contract-registry.json`, or alter product source code.

---

## 1. Architectural Context & PR #227 Recognition

### 1.1 Existing PR #227 Current-Producer Registry Reconciliation
The current-producer registry entry for `persistent_index_search` was already updated in draft PR #227 (`codex/four-gate-portfolio-wave-20261026`):
- **Producer**: `experiments/persistent_local_index/search.py`
- **Current Canonical Main Blob**: `c0c4732797e8e5b619eba8b41882f5459bad703b` (introduced in commit `8bfa4b54edc7a82fe9d1c4e344d545b265611d70`)
- **Historical Frozen Consumed Fingerprint**: `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2`

PR #227 correctly recorded the producer blob reconciliation in `.orchestration/remaining-work/atlas/contract-registry.json`, but PR #227 remains an unmerged draft. Canonical `origin/main` still retains historical fingerprint `f44443703...`. This packet **recognizes** PR #227's reconciliation and does **not** propose duplicating it as new work.

### 1.2 Separation of Concerns
To ensure strict contract governance without ambiguity:
1. **Existing Current-Producer Registry Reconciliation**: Carried by PR #227; updates the global registry pointer `persistent_index_search` to `c0c4732797e8e5b619eba8b41882f5459bad703b`.
2. **Historical Candidate Consumed Fingerprints**: Immutable historical receipts (e.g. B03 candidate `b73416b7`, B04 candidate `73959e08`, B05 candidate `31c195f1`) consumed fingerprint `f44443703...`. These historical receipts remain immutable and must never be rewritten.
3. **B04 Additional Differences**: B04 introduces `src/vip_fvs/semantic_index.py` (`e81fd15ee243b59b02bace14131c9d6b39b66701`) and adapts `retrieval_adapter.py` and `local_semantic.py`. Main also contains D02 query modality additions in `retrieval_adapter.py` (`0f0268d83da4ff6c06c45ad54d85070071d6e155`).
4. **B05 Coordinator/CLI Differences**: B05 implements `src/vip_fvs/coordinator.py` (`7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c`) and CLI commands `index-local` and `query-local` in `src/vip_fvs/cli.py`. Main also incorporates D02 query modality CLI flags.
5. **Remaining Successor-Contract Decisions**: Owner decisions to baseline versioned successor contracts for downstream tasks.
6. **Current-Main Behavioral Verification**: All 99 milestone tests, 40 security/refusal tests, 294 algorithmic stress scenarios, and 1217 package tests pass 100% on current main.
7. **Future Atlas State Changes**: Independent authority and acceptance criteria required before moving node states in `atlas.json`.

---

## 2. H3-B03 Contract Analysis: Persistent Index Exact Search

### 2.1 Specification & Historical State
- **Task ID**: `H3-B03`
- **Title**: Preserve Attempt-4 exact Top-K/materialization behavior behind a stable search contract
- **Frozen Core Version**: `h3-b03-core-v1.0.0`
- **Immutable Reference**: `.orchestration/remaining-work/prompts/H3-B03/core.md` (SHA256: `0b2833f158697e1b182f0bf8b6350bb259671fb237a19e8853172b497ead34df`)
- **Historical Candidate Generation**:
  - SHA: `b73416b731b5332d780c56692ee5f42911d1fae8`
  - Tree: `7ba284887657461793c249de16a263838d295d0c`
  - Overlay: `h3-b03-overlay-v1.0.0`
- **Frozen Consumed Contract Fingerprints**:
  - `persistent_index_attempt4`: `279c585d62becee5d369077c063d634fe54524a5`
  - `persistent_index_search`: `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2`
  - `persistent_index_storage`: `c95c180dc44abc59590249880d3162cc8aab7b56`
- **Current Canonical Main Producer Blob**:
  - `experiments/persistent_local_index/search.py`: `c0c4732797e8e5b619eba8b41882f5459bad703b`

### 2.2 Observed Differences & Semantic Analysis
Delta between historical blob `f44443703` and current-main blob `c0c47327`:
1. **Committed Geometry Validation**: Replaced loose byte-modulo check with strict `require_committed_geometry(committed_rows, committed_bytes, live_spec.space.embedding_dim * 4)` in `open_generation_for_query`.
2. **Query Dimension Validation**: Added explicit check `if query_matrix.shape[1] != expected_dim: raise ValueError(f"QUERY_DIMENSION_MISMATCH:{query_matrix.shape[1]}!={expected_dim}")`.

### 2.3 Compatibility Classification
- **Classification**: **COMPATIBLE_INTEGRITY_STRENGTHENING** (Fully Backward-Compatible).
- **Rationale**: The change hardens fail-closed error boundaries against corrupt vector files or misdimensioned query vectors. It does not alter search hit scoring, tie-breaking, inactive row masking, boundary-tie cohort expansion, or rational PTS instant calculation (`Fraction(pts * num, den)`).
- **Behavioral Satisfaction**: Current code on `origin/main` completely satisfies all B03 requirements (`VERIFIED_NO_CHANGE`, 59/59 unit tests pass; 294 empirical stress combinations pass).

### 2.4 Minimal Proposed Successor Contract Text (When Merging PR #227)
```json
{
  "id": "persistent_index_search",
  "fingerprint": "c0c4732797e8e5b619eba8b41882f5459bad703b",
  "kind": "GIT_BLOB",
  "source": "experiments/persistent_local_index/search.py@e98660b32078ac163b7b74655651bc55ad8315d3"
}
```

### 2.5 Tests & Acceptance Predicates
- `experiments/persistent_local_index/tests/test_search.py` (28 tests)
- `experiments/persistent_local_index/tests/test_search_materialization.py` (31 tests)
- Total: 59 passed in 1.44s.

### 2.6 Authority & Conditions to Transition State
- **Write/Adoption Authority Required**: Owner approval to merge PR #227 or commit registry update on canonical `main`.
- **Conditions to Transition B03 from DIRTY_BY_CONTRACT_DELTA to VERIFIED in Atlas**:
  1. Registry update is merged to `main`.
  2. B03 candidate receipt verifies against `c0c4732797e8e5b619eba8b41882f5459bad703b`.
  3. Controller executes verification pass on canonical `main`.

---

## 3. H3-B04 Contract Analysis: Stable Product-Facing SemanticIndexEngine

### 3.1 Specification & Historical State
- **Task ID**: `H3-B04`
- **Title**: Decouple FVS retrieval/local-semantic adapters from experiment-shaped coupling through a stable product seam
- **Frozen Core Version**: `h3-b04-core-v1.0.0`
- **Immutable Reference**: `.orchestration/remaining-work/prompts/H3-B04/core.md` (SHA256: `7e6cd14d017776d6f8f871db12f7befb3144e280420312705656c529a73e7cec`)
- **Historical Candidate Generation**:
  - SHA: `73959e08ce962d9d21d294b29a703afc69e54009` (merged in commit `edd1d9055ce4088c87acf371bf2bec7af2af4b93`)
  - Tree: `aeed9823c3adc66f8ce6c5d2b2f4bfc0fe4b04df`
  - Overlay: `h3-b04-overlay-v1.0.0`
- **Frozen Consumed Contract Fingerprints**:
  - `vip_fvs_local_semantic`: `851b18616d0b2e338e8221728bcfa5b423462156`
  - `vip_fvs_retrieval_adapter`: `473948ce43ecc41f1b5e68a0208f58b217457fd0`
  - `persistent_index_attempt4`: `279c585d62becee5d369077c063d634fe54524a5`
  - `persistent_index_model_space`: `6d1ec3ff52076e4c3d85c18f1fa4cc81550d7384`
  - `persistent_index_search`: `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2`
- **Produced Contract Fingerprints**:
  - `vip_fvs_retrieval_adapter`: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
  - `vip_fvs_local_semantic`: `a00fd25861358a022f1fcfc97eae434f5bd62bc8`
  - `vip_fvs_semantic_index`: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- **Current Canonical Main Producer Blobs**:
  - `src/vip_fvs/semantic_index.py`: `e81fd15ee243b59b02bace14131c9d6b39b66701` (Exact match with produced contract)
  - `src/vip_fvs/local_semantic.py`: `a00fd25861358a022f1fcfc97eae434f5bd62bc8` (Exact match with produced contract)
  - `src/vip_fvs/retrieval_adapter.py`: `0f0268d83da4ff6c06c45ad54d85070071d6e155` (Advanced from `348bf997` by commit `28e8da2eca3f94e913c88f8df3b4e3d868ec855a` for D02 query modality)
  - `experiments/persistent_local_index/search.py`: `c0c4732797e8e5b619eba8b41882f5459bad703b`

### 3.2 Observed Differences & Semantic Analysis
1. **Upstream Consumed Delta**: Consumed `persistent_index_search` is now `c0c4732797e8e5b619eba8b41882f5459bad703b` on main.
2. **Retrieval Adapter Delta**: Commit `28e8da2eca3f` integrated accepted D02 query modality into `retrieval_adapter.py` without modifying the B04 `@runtime_checkable class SemanticIndexEngine` protocol or introducing direct imports of `persistent_local_index` internals.
3. **AST Isolation**: Confirmed 0 direct imports of persistent engine internals from `retrieval_adapter.py` and `local_semantic.py`.

### 3.3 Compatibility Classification
- **Classification**: **COMPATIBLE_EXTENDED** (Fully Compatible).
- **Rationale**: The B04 protocol and delegation seam remain intact. Callers interact strictly through `vip_fvs.semantic_index`.
- **Behavioral Satisfaction**: Current code on `origin/main` completely satisfies all B04 requirements (`VERIFIED_NO_CHANGE`, 13/13 unit tests pass).

### 3.4 Minimal Proposed Successor Contract Text
When rebaselining B04 consumed contracts:
```json
{
  "id": "vip_fvs_retrieval_adapter",
  "fingerprint": "0f0268d83da4ff6c06c45ad54d85070071d6e155",
  "kind": "GIT_BLOB",
  "source": "src/vip_fvs/retrieval_adapter.py@e98660b32078ac163b7b74655651bc55ad8315d3"
}
```

### 3.5 Tests & Acceptance Predicates
- `tests/vip_fvs/unit/test_semantic_index.py` (5 tests, including AST import isolation)
- `tests/vip_fvs/unit/test_retrieval_adapter.py` (3 tests)
- `tests/vip_fvs/unit/test_local_semantic.py` (5 tests)
- Total: 13 passed in 0.12s.

### 3.6 Authority & Conditions to Transition State
- **Conditions to Transition B04 in Atlas**:
  1. H3-B03 contract delta is adopted.
  2. B04 consumed contract list in `atlas.json` rebaselined to include `persistent_index_search` `c0c47327...`.
  3. AST import isolation test verified green on canonical `main`.

---

## 4. H3-B05 Contract Analysis: Product Local Index & Query Orchestration

### 4.1 Specification & Historical State
- **Task ID**: `H3-B05`
- **Title**: Complete product-facing local index/query orchestration without assuming daemon or remote service infrastructure
- **Frozen Core Version**: `h3-b05-core-v1.0.1`
- **Immutable Reference**: `.orchestration/remaining-work/prompts/H3-B05/core.md`
- **Historical Candidate Generation**:
  - SHA: `31c195f1437815b351a5a555927c9edf7a2fc4f1`
  - Tree: `386c3cdd5ad14fa79632ddcb123d64dace3604f4`
  - Overlay: `h3-b05-build-overlay-after-b04-v1.0.0-batch-006-authority-reconciled`
- **Frozen Consumed Contract Fingerprints**:
  - `vip_fvs_coordinator`: `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e`
  - `vip_fvs_retrieval_adapter`: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
  - `resource_policy_v5`: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`
  - `vip_fvs_cli`: `821bcd239baa60d5feae77bf55db2aa8489a07c3`
  - `vip_fvs_semantic_index`: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- **Produced Contract Fingerprints**:
  - `vip_fvs_coordinator`: `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c`
- **Current Canonical Main Producer Blobs**:
  - `src/vip_fvs/coordinator.py`: `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c` (Exact match with produced contract)
  - `src/vip_fvs/cli.py`: updated on main with D02 query modality options
  - `src/vip_fvs/retrieval_adapter.py`: `0f0268d83da4ff6c06c45ad54d85070071d6e155`

### 4.2 Observed Differences & Semantic Analysis
1. **Coordinator Invariants**: `src/vip_fvs/coordinator.py` on main strictly implements `index_local_source` (via B04 engine without editorial/render/QC side-effects) and `query_local_index` (read-only query on index root without media path or frame decoding).
2. **Security & Refusal**: Enforces strict boolean revocation (`type(revoked) is not bool` raises error), TOCTOU file descriptor pinning (`/dev/fd/{descriptor}`), streaming source quotas, and preverified snapshot bindings.
3. **CLI Determinism**: CLI commands `index-local` and `query-local` emit deterministic canonical JSON.

### 4.3 Compatibility Classification
- **Classification**: **COMPATIBLE_VERIFIED** (Fully Compatible).
- **Behavioral Satisfaction**: Current code on `origin/main` completely satisfies all B05 requirements (`VERIFIED_NO_CHANGE`, 35/35 tests pass).

### 4.4 Tests & Acceptance Predicates
- `tests/vip_fvs/unit/test_coordinator.py` (4 tests)
- `tests/vip_fvs/integration/test_product_index_query.py` (28 tests)
- `tests/vip_fvs/integration/test_cli_acceptance.py` (3 tests)
- Total: 35 passed in 0.72s.

### 4.5 Authority & Conditions to Transition State
- **Conditions to Transition B05 in Atlas**:
  1. Upstream H3-B04 contract transition complete.
  2. Rebaseline B05 consumed contracts for `vip_fvs_retrieval_adapter` to `0f0268d83da4ff6c06c45ad54d85070071d6e155`.
  3. Integration and CLI acceptance tests verified green on canonical `main`.

---

## 5. Downstream Unlocking: Requirements for H3-C02 and H3-C05

### 5.1 H3-C02 Unlocking Conditions
- **Node Title**: Implement multi-source indexing orchestration with duplicate-byte reuse and per-source isolation
- **Dependencies**: `H3-C01`, `H3-B01`, `H3-B02`, `H3-B04` (Hard build dependencies)
- **Current State in Atlas**: Blocked by unadopted contract delta in upstream B03/B04 chain.
- **Unlocking Requirements**:
  1. Owner approval and adoption of H3-B03 contract update on `main` (or merge of PR #227).
  2. H3-B04 consumed contract rebaselining.
  3. Re-verification of C02 consumed contract `vip_fvs_retrieval_adapter` against current main blob.
  4. Authorized controller with Atlas write authority updates C02 to `READY`.

### 5.2 H3-C05 Unlocking Conditions
- **Node Title**: Complete product-facing natural-language retrieval across the multi-source index with provenance-rich non-binding candidates
- **Dependencies**: `H3-C04`, `H3-B05` (Hard build dependencies)
- **Current State in Atlas**: `PLANNED` (Candidate generation null)
- **Unlocking Requirements**:
  1. Upstream H3-B05 verified and stable on `main`.
  2. Upstream dependency H3-C04 completed and verified.
  3. C05 consumed contracts (`vip_fvs_retrieval_adapter`, `vip_fvs_coordinator`) validated against current main.
  4. Authorized controller updates C05 to `READY`.

---

## 6. Recommended Owner Adoption Sequence

```
[Step 1: Merge or Adopt PR #227 Registry Reconciliation]
   │
   ▼
[Step 2: Formalize H3-B03 Contract on Canonical Main (persistent_index_search -> c0c47327...)]
   │
   ▼
[Step 3: Rebaseline H3-B04 Consumed Contracts in Atlas]
   │
   ▼
[Step 4: Rebaseline H3-B05 Consumed Contracts in Atlas]
   │
   ▼
[Step 5: Unlock Downstream Nodes H3-C02 and H3-C05 in Atlas]
```

This sequence preserves immutable historical provenance, prevents circular contract dependencies, and cleanly unblocks the remaining portfolio frontier without code churn.
