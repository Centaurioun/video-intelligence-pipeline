# Persistent Indexer Ordered Transition Ledger v1 Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` only after a separate owner authorization to execute this plan. This document is not Atlas dispatch authority. Each task below uses checkbox steps and exact write ownership.

**Goal:** Authenticate the approved `persistent_index_indexer` V1 → V2 → V3 producer history with an append-only ledger while preserving both producers' historical V1 launch evidence and requiring current consumers to bind V3.

**Architecture:** Add one opt-in, schema-validated ledger artifact for ordered same-ID transitions. Extend `scripts/remaining_work_contracts.py` and its existing Atlas verifier/preflight callers so the current B04 single-transition behavior remains supported while historical edges are checked against immutable Git candidate and dependency evidence. A controller-owned serialized reconciliation advances the registry to V3 only after ledger validation, then prepares a new C03 core version.

**Tech Stack:** Python 3 standard library; existing canonical JSON utility in `src/gate0/canonical_json.py`; JSON Schema draft 2020-12; pytest; Git commit/tree/blob object inspection.

**Spec:** [2026-10-03-persistent-indexer-ordered-transition-ledger-v1.md](../specs/2026-10-03-persistent-indexer-ordered-transition-ledger-v1.md)

## Global Constraints

- Contract ID remains exactly `persistent_index_indexer`.
- Preserve B01 and B02 `consumed_contracts`, candidate generation snapshots, Frozen Cores, overlays, launch manifests, and historical receipts as recorded.
- Bind the baseline and each output to immutable full commit SHA, tree SHA, normalized source path, and exact Git blob SHA; mutable refs alone never count as proof.
- V2 → V3 must bind B02's exact B01 dependency evidence, Git ancestry, and explicit V2 predecessor fingerprint.
- The current registry pointer must equal the validated ledger tip; final authorized value is V3 `8400a3fb52945a539995b041f72f1c1370f64d40`.
- Existing contracts without an ordered multi-producer history continue under their present rules; ledger validation is opt-in by contract ID.
- All malformed, discontinuous, forged, ambiguous, branching, competing, or registry-tip-mismatched history fails closed.
- Keep all product/controller implementation, Atlas state changes, and C03 core changes out of planning branches; execution requires separate owner authorization.
- Do not authorize protected archive execution, provider/cloud calls, model downloads, Gate promotion, production activity, destructive Git, unrelated contract migrations, or canonical-main merge.
- Use the active Goal Python environment for tests. If pytest is absent, apply the `resource-policy-v5.yaml` recovery order; an environment failure is not TDD RED.
- Activate the Goal Python environment with pytest available before running the listed `pytest` and `python3` commands; do not commit environment paths or artifacts.

## Review Focus

- Historical launch facts are immutable: tests must prove B01 and B02 still record V1 after registry advancement (Tasks 10 and 12).
- Candidate identity and file content can be forged independently: tests must vary commit/tree/source path/blob and reject any mismatch (Tasks 5 and 14).
- Git ancestry can be correct while the declared dependency pin is wrong: tests must require B02's exact immutable overlay evidence and reject an altered B01 dependency head (Task 6).
- A syntactically valid ledger can branch or omit a middle edge: tests must refuse forks, duplicates, missing edges, and competing producers (Tasks 4 and 7).
- A valid V3 ledger can coexist with stale consumers or a stale registry pointer: tests must dirty old consumers, refuse a non-tip registry, and pass only a reconciled V3 consumer (Tasks 9, 12, and 13).

## File Map and Ownership

The plan keeps code boundaries small and makes shared state writes serial:

| Path | Responsibility | Exclusive owner during execution |
|---|---|---|
| `schemas/orchestration/remaining-work-contract-transition-ledger.schema.json` | Closed JSON Schema for baseline and ordered edges | Schema/test lane |
| `.orchestration/remaining-work/atlas/contract-transition-ledger.json` | Concrete V1 baseline and B01/B02 transition evidence | Main controller/integrator only |
| `scripts/remaining_work_contracts.py` | Canonical ledger bytes/digest, chain validation, immutable candidate/dependency proof, historical producer authorization | Contract-library lane; sole writer of this module |
| `scripts/verify-remaining-work-atlas.py` | Atlas-level ledger loading, chain enforcement, historical producer exception | Atlas-verifier lane |
| `scripts/preflight-remaining-work-launch.py` | Current-consumer-tip and historical-producer checks before launch | Preflight lane |
| `.orchestration/remaining-work/atlas/contract-registry.json` | Final current V3 pointer and exact producer source | Main controller/integrator only; no concurrent writer |
| `.orchestration/remaining-work/atlas/atlas.json` | B01/B02 produced-output facts, C03 stale disposition and versioned core ref/hash | Main controller/integrator only; no concurrent writer |
| `tests/scripts/test_remaining_work_contracts.py` | Ledger serialization, schema-loader, chain, and provenance unit cases | Test lane |
| `tests/scripts/test_verify_remaining_work_atlas.py` | Atlas integration and B04 compatibility regressions | Atlas-verifier lane |
| `tests/scripts/test_preflight_remaining_work_launch.py` | Launch-preflight integration regressions | Preflight lane |
| `tests/scripts/fixtures/contract_transition_ledger.py` | Small local-Git commit/tree/blob fixtures for adversarial tests | Fixture lane; exclusive fixture file |
| `.orchestration/remaining-work/prompts/H3-C03/v1.0.1/core.md` | Versioned C03 successor core consuming V3 | Main controller/integrator only, after registry reconciliation |
| `.orchestration/remaining-work/prompts/H3-C03/v1.0.1/core.json` | Successor core version/hash metadata and V3 consumed-contract declaration | Main controller/integrator only, after registry reconciliation |
| `.orchestration/remaining-work/prompts/index.json` | Add the new immutable C03 core version/hash | Main controller/integrator only, with C03 successor creation |
| `.orchestration/remaining-work/runs/contract-transition-ledger-v1/reconciliation.json` | Compact reconciliation receipt linking ledger, registry, tests, candidate SHAs, and tree | Main controller/integrator only |

Do not update B01/B02 historical cores or receipts to simulate a new consumption. Do not edit C03 v1.0.0. The controller marks C03 dirty when the registry advances, then prepares v1.0.1 after reconciliation; no task is made READY and nothing is dispatched by this plan.

## Interfaces Frozen for Implementation

Implement these reusable interfaces in `scripts/remaining_work_contracts.py`:

The exact public signatures are `canonical_transition_ledger_bytes(ledger: dict) -> bytes`, `transition_ledger_digest(ledger: dict) -> str`, `validate_transition_ledger(root: Path, ledger: dict, registry_by_id: dict[str, dict], atlas_by_id: dict[str, dict]) -> list[str]`, and `ledger_authorizes_historical_input(root: Path, node: dict, contract: dict, current_fingerprint: str | None, registry_by_id: dict[str, dict], ledger: dict) -> bool`.

`validate_transition_ledger` returns stable error codes (not prose-only booleans) so verifier and preflight can report the same failure cause. `ledger_authorizes_historical_input` may authorize only a node/contract pair whose exact candidate and transition edge validate in the complete ledger. Existing `authorized_self_transition` remains available for contracts that do not use an ordered ledger.

The ledger artifact uses `schema_version: "remaining-work-contract-transition-ledger.v1"`, one `contract_id`, `sequence`, a fixed `genesis_anchor`, a null `previous_snapshot` for sequence 1 (otherwise immutable previous ledger commit and digest), one immutable `baseline`, an `edges` array in ascending integer ordinal, and a `digest` over the digest-excluded canonical payload. Each edge explicitly stores predecessor/result fingerprints, producer task, candidate commit/tree, source path/blob, immutable dependency-evidence reference where noninitial, and verification reference. No object may use a branch name or mutable ref as its commit identity.

## Execution Plan

### Task 1: Add the closed ledger JSON Schema and schema tests

**Prerequisite:** Approved spec and frozen interface table above.
**Write domain:** New schema plus new schema-only test file; may run beside Task 2 because paths are disjoint.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_ledger_schema.py`.
**Completion evidence:** The complete v1 ledger fixture passes; each malformed schema fixture fails.
**Parallelizable:** Yes, with Task 2 only.
**Files:** Create `schemas/orchestration/remaining-work-contract-transition-ledger.schema.json`; create `tests/scripts/test_contract_transition_ledger_schema.py`.

- [ ] **Step 1: Write failing schema shape tests.** Assert valid sequence-1 baseline+edge records pass and additional properties, absent fixed genesis anchor, a sequence-1 previous snapshot, missing sequence-2 predecessor fields, invalid ordinal, mutable-ref-only candidate, and malformed Git IDs fail.

Required test names and assertions: `test_ledger_schema_accepts_baseline_and_ordered_edge` validates a complete sequence-1 baseline plus one edge; `test_ledger_schema_rejects_unknown_fields_and_mutable_refs` rejects an extra property and a branch-name-only candidate identity; `test_ledger_schema_requires_noninitial_predecessor_evidence` rejects an ordinal-2 edge without predecessor producer and immutable dependency evidence; `test_ledger_schema_requires_genesis_and_sequence_linkage` rejects an absent fixed genesis anchor, a sequence-1 prior snapshot, and a sequence-greater-than-one snapshot without prior commit/digest.

- [ ] **Step 2: Run the focused tests and confirm they fail because the schema file is absent.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_ledger_schema.py`

Expected: the new schema loader reports the schema file is missing.

- [ ] **Step 3: Create the draft 2020-12 schema.** Require exact version, contract ID, positive sequence, genesis anchor commit `0f5b2c22965870578a4f57bd5fdcf84569c07a89` and tree `6f90ab49e1ecea10b2f416e047891f594e17f447`, null prior snapshot only at sequence 1, prior commit/digest for later sequence, digest, a single baseline object with immutable commit/tree/path/blob, and an array of edge objects with unique IDs and positive ordinals. Require predecessor producer and immutable dependency evidence for every ordinal greater than one; forbid unknown fields.

- [ ] **Step 4: Run schema tests and then the existing schema checks.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_ledger_schema.py tests/scripts/test_verify_remaining_work_atlas.py::test_schema_contract_files_parse_and_include_required_enums`

Expected: valid fixture accepted and each malformed shape rejected.

- [ ] **Step 5: Commit the schema and its tests.**

Completion evidence: schema validates fixtures and contains no permissive `additionalProperties: true` at ledger, baseline, edge, producer, or dependency-evidence levels.

### Task 2: Add isolated local-Git fixture builders

**Prerequisite:** Frozen ledger interfaces.
**Write domain:** Create only `tests/scripts/fixtures/contract_transition_ledger.py`; may run beside Task 1.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_fixtures.py`.
**Completion evidence:** Fixture object IDs resolve to declared commit/tree/blob objects and B01 is an ancestor of B02 in the valid case.
**Parallelizable:** Yes, with Task 1 only.
**Files:** Create `tests/scripts/fixtures/contract_transition_ledger.py`; create `tests/scripts/test_contract_transition_fixtures.py`.

- [ ] **Step 1: Add a fixture that creates a temporary Git repository, commits a V1 source blob, commits a V2 producer candidate, and commits a V3 successor candidate.** Return the temporary root, immutable commit/tree/blob IDs, and an exact dependency pin artifact.

def make_linear_contract_history(root: Path) -> dict[str, object]:
    Create and return keys `root`, `baseline_commit`, `baseline_tree`, `v1_blob`, `b01_commit`, `b01_tree`, `v2_blob`, `b02_commit`, `b02_tree`, `v3_blob`, `overlay_commit`, and `overlay_blob`. The fixture also provides the valid ledger, registry map, and Atlas-node map under keys `ledger`, `registry_by_id`, and `atlas_by_id`.

- [ ] **Step 2: Add fixture options for wrong source path, wrong declared tree, wrong dependency head, unrelated successor root, and two successor commits from one predecessor.** Each option creates real Git objects so tests exercise Git verification rather than mocked hashes.

- [ ] **Step 3: Run import/fixture smoke through a single focused test.**

The fixture smoke test `test_linear_fixture_returns_resolvable_git_objects` runs `git cat-file -e <commit>^{commit}` for the baseline, B01, and B02 IDs and asserts `git rev-parse <candidate>:<source_path>` equals the returned V2/V3 blob IDs.

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_contract_transition_fixtures.py::test_linear_fixture_returns_resolvable_git_objects`

Expected: fixture module imports cleanly and the valid fixture commits form the declared ancestry.

- [ ] **Step 4: Commit the fixture builder.**

Completion evidence: fixture-returned commit, tree, and blob IDs are independently resolvable by Git commands in the temporary repository.

### Task 3: Pin canonical ledger serialization and digest behavior

**Prerequisite:** Tasks 1–2.
**Write domain:** `scripts/remaining_work_contracts.py` and `tests/scripts/test_remaining_work_contracts.py`; do not modify verifier/preflight callers.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k canonical`.
**Completion evidence:** Golden canonical bytes and digest are fixed, array order is preserved, and non-finite values are rejected.
**Parallelizable:** No; sequential after the schema and fixture interface are fixed.
**Files:** Modify `scripts/remaining_work_contracts.py`; create `tests/scripts/test_remaining_work_contracts.py`.

- [ ] **Step 1: Write serializer tests for stable mapping order, UTF-8, array ordinal preservation, non-finite rejection, and digest exclusion.**

Required tests: `test_canonical_ledger_bytes_ignore_mapping_insertion_order` asserts `canonical_transition_ledger_bytes({"b": 1, "a": "ü"}) == b'{"a":"\xc3\xbc","b":1}'`; `test_canonical_ledger_bytes_preserve_edge_ordinal_order` asserts reversing two edges changes canonical bytes; `test_ledger_digest_excludes_only_digest_field` asserts adding the returned digest does not change its recomputed digest; `test_ledger_digest_rejects_nonfinite_json_values` asserts `float("nan")` raises `ValueError`. Pin the serializer golden digest `4e7ff4080b1a00acdaf71eb0cdf2d504aa8068bbb375c002eac2df3f064047a7` for the exact bytes shown above.

- [ ] **Step 2: Run the focused serializer tests and confirm the interface is missing.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'canonical or digest'`

Expected: import/attribute failures for the two new functions.

- [ ] **Step 3: Implement canonical bytes by reusing `gate0.canonical_json.canonical_bytes`; hash the canonical digest-excluded payload with SHA-256.** Preserve the ordered `edges` array exactly as supplied; reject unordered or duplicate ordinals in validation rather than sorting semantic history.

- [ ] **Step 4: Run serializer tests and pin one complete ledger fixture's expected digest as a literal golden value.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'canonical or digest'`

Expected: bytes are key-order-independent; reordering edge generations changes the digest; NaN/Infinity is rejected.

- [ ] **Step 5: Commit serializer and tests.**

Completion evidence: golden canonical bytes and ledger digest are fixed in tests and no floating-point value is admitted by the schema or serializer.

### Task 4: Validate baseline identity and linear edge continuity

**Prerequisite:** Task 3.
**Write domain:** Contract library and its unit tests only.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'baseline or continuity or ordinal or intermediate'`.
**Completion evidence:** A valid V1 → V2 → V3 chain returns no errors and missing, discontinuous, or reordered histories fail with stable codes.
**Parallelizable:** No; sequential after Task 3.
**Files:** Modify `scripts/remaining_work_contracts.py`; modify `tests/scripts/test_remaining_work_contracts.py`.

- [ ] **Step 1: Write failing tests for one exact baseline, V1 → V2 → V3 continuity, absent intermediate edge, wrong first predecessor, repeated ordinal, and non-monotonic order.**

Required tests: `test_valid_v1_v2_v3_history_has_one_ordered_tip` asserts `validate_transition_ledger(root, ledger, registry_by_id, atlas_by_id) == []` and tip equals V3; `test_missing_v1_to_v2_edge_refuses_v3_edge` asserts error `ledger_edge_missing`; `test_edge_predecessor_must_equal_previous_result` asserts `ledger_predecessor_mismatch`; `test_ordinals_are_unique_and_increasing` asserts `ledger_ordinal_invalid` for duplicate or descending ordinals; `test_later_ledger_snapshot_must_append_prior_committed_edges` asserts a sequence-2 snapshot that changes, drops, or reorders an edge from its named sequence-1 commit returns `ledger_history_rewrite`.

- [ ] **Step 2: Run the chain tests and confirm they fail before validator implementation.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'baseline or continuity or ordinal or intermediate or snapshot'`

Expected: the chain-validation interface is absent.

- [ ] **Step 3: Implement structural validation for the single baseline, unique ordered edges, exact predecessor/result equality, and one terminal tip.** Return stable errors such as `ledger_baseline_invalid`, `ledger_edge_missing`, `ledger_predecessor_mismatch`, and `ledger_ordinal_invalid`.

- [ ] **Step 4: Run focused chain tests and the schema tests.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py`

Expected: linear chain accepted; every discontinuous or reordered case returns its asserted refusal code.

- [ ] **Step 5: Commit structural validator and tests.**

Completion evidence: V1 → V2 → V3 validates as exactly two edges and a V3 tip.

### Task 5: Prove immutable candidate commit, tree, source path, and blob

**Prerequisite:** Task 4.
**Write domain:** Contract library and its unit tests only.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'candidate or blob or source_path or mutable_ref'`.
**Completion evidence:** Candidate commit/tree/source blob equality is checked through Git; mutable refs and unsafe paths are refused.
**Parallelizable:** No; sequential after Task 4.
**Files:** Modify `scripts/remaining_work_contracts.py`; modify `tests/scripts/test_remaining_work_contracts.py`.

- [ ] **Step 1: Write failing tests for the fixed genesis anchor and its pinned Atlas, registry, Frozen Core, and B01/B02 overlay blobs; also cover that B01 overlay base `dbc9fd46c7a9711bbfbdf054f1ecffc990ed2ba7` resolves the indexer to V1 and is an ancestor of B01. Cover exact candidate source blob, mismatched candidate tree, wrong producer candidate SHA, wrong source path/blob, traversal path, and mutable-ref-only producer identity.**

Required tests: `test_genesis_anchor_commit_and_path_blobs_are_fixed` asserts exact anchor commit/tree/path blob matches and rejects a substituted anchor; `test_b01_overlay_base_proves_v1_and_candidate_ancestry` asserts B01's immutable overlay base resolves to V1 and is an ancestor of B01 candidate; `test_edge_result_equals_blob_at_exact_candidate_commit` asserts a valid Git fixture returns no validation error; `test_edge_rejects_candidate_tree_or_source_blob_mismatch` independently corrupts declared tree and blob and asserts `ledger_candidate_tree_mismatch` and `ledger_source_blob_mismatch`; `test_edge_rejects_mutable_ref_and_unsafe_source_path` asserts branch-name-only commit identity, absolute path, and `../` path each return a stable refusal code.

- [ ] **Step 2: Run the candidate-provenance tests and observe missing validator behavior.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'candidate or blob or source_path or mutable_ref or genesis or overlay'`

- [ ] **Step 3: Implement Git object checks with argument-vector `git -C <root> rev-parse --verify <commit>^{commit}`, `rev-parse <commit>^{tree}`, and `rev-parse <commit>:<normalized-path>`.** Require the bootstrap genesis anchor to equal commit `0f5b2c22965870578a4f57bd5fdcf84569c07a89` and tree `6f90ab49e1ecea10b2f416e047891f594e17f447`. Verify these anchor-path blob IDs: `.orchestration/remaining-work/atlas/atlas.json` `61c6dac477427cc44ab9b782bc06c517daa67b69`; `.orchestration/remaining-work/atlas/contract-registry.json` `ec94c2ac5e2a13fe09acad0ee8a2759ab59ac8a8`; B01 core JSON/Markdown `89d09cf417ef54084a831c23dc2ccdc5466aad10` / `012ad8b34240198131ea1174952d30f9b212d1ba`; B02 core JSON/Markdown `4ac7e07bf9585dbb6a137502a237c867567c2762` / `8dbb3b192db40310e86ef67b96dca2facefb5c78`; B02 overlay `50c754c3be5b09a5b71fdcf9d2748563f3922240`. Require candidate, tree, and source blob values to match each immutable producer record. Reject absolute paths, `..`, empty paths, branch names, tags, and unresolved objects.

- [ ] **Step 4: Run provenance tests plus the existing B04 exact candidate-blob test.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py -k 'candidate or blob or concrete_b04_transition'`

Expected: exact objects pass; every mismatch fails closed; H3-B04 remains candidate-bound.

- [ ] **Step 5: Commit immutable provenance validation and tests.**

Completion evidence: no accepted edge depends on a mutable Git ref, worktree contents, or caller-provided fingerprint without an object lookup.

### Task 6: Validate predecessor producer and exact dependency evidence

**Prerequisite:** Task 5.
**Write domain:** Contract library and its unit tests only.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k dependency`.
**Completion evidence:** B02's exact immutable overlay pin, B01 ancestry, predecessor candidate identity, and V2 predecessor fingerprint all validate together.
**Parallelizable:** No; sequential after Task 5.
**Files:** Modify `scripts/remaining_work_contracts.py`; modify `tests/scripts/test_remaining_work_contracts.py`.

- [ ] **Step 1: Write failing tests for exact B01 ancestry, exact B02 `dependency_heads.H3-B01`, B02 overlay base `d52009c312f1f57a7701d22758cc6e6c8f4aeb3a` resolving the indexer to V1 and being an ancestor of B02 candidate, dependency overlay blob pin, explicit predecessor V2 fingerprint, and wrong dependency generation.**

Required tests: `test_noninitial_edge_binds_exact_predecessor_producer_and_overlay` asserts the complete valid B01/B02 fixture returns no error; `test_ancestor_without_exact_dependency_pin_is_rejected` removes the B02 overlay pin and asserts `ledger_dependency_evidence_missing`; `test_b02_overlay_base_proves_v1_and_candidate_ancestry` checks the exact V1 blob at the overlay base and base ancestry to the candidate; `test_wrong_dependency_commit_or_overlay_blob_is_rejected` replaces the B01 dependency head and then the overlay blob ID, asserting `ledger_dependency_head_mismatch` and `ledger_dependency_blob_mismatch` respectively.

- [ ] **Step 2: Run the dependency tests and confirm the dependency-proof result is not yet enforced.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k dependency`

- [ ] **Step 3: Implement noninitial edge validation.** Verify predecessor edge's task/commit/tree/result fingerprint, exact Git ancestry, the immutable overlay evidence commit/blob/path, and the exact dependency-head field extracted from that overlay. Require edge predecessor fingerprint V2 even though B02 historical consumed evidence is V1.

- [ ] **Step 4: Run dependency tests against both generated fixtures and the verified repository evidence.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k dependency`

Expected: the exact B01-pinned B02 transition passes; ancestry-only, altered pin, and V1-as-edge-predecessor variants fail.

- [ ] **Step 5: Commit dependency-lineage validation and tests.**

Completion evidence: the B02 edge identifies V2 as lineage predecessor without asserting that B02 historically consumed V2.

### Task 7: Refuse duplicate, branching, and competing histories

**Prerequisite:** Tasks 4–6.
**Write domain:** Contract library and its unit tests only.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'duplicate or competing or branch'`.
**Completion evidence:** Duplicate, branching, and competing histories refuse without selecting a preferred successor.
**Parallelizable:** No; sequential after Task 6.
**Files:** Modify `scripts/remaining_work_contracts.py`; modify `tests/scripts/test_remaining_work_contracts.py`.

- [ ] **Step 1: Write failing tests for duplicate edge IDs, duplicate ordinals, repeated producer identity, two outputs from one predecessor, two candidate commits for the same successor, and two ledger rows claiming the same contract ID.**

Required tests: `test_duplicate_edge_or_producer_identity_is_rejected` asserts `ledger_edge_duplicate` and `ledger_producer_duplicate`; `test_competing_successors_from_one_predecessor_fail_closed` supplies two real candidate commits from V1 and asserts `ledger_competing_successor`; `test_same_id_has_one_authenticated_linear_history` adds two ledger records for `persistent_index_indexer` and asserts `ledger_contract_duplicate`.

- [ ] **Step 2: Run competition tests and confirm the initial linear-only validator misses at least one fork fixture.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'duplicate or competing or branch'`

- [ ] **Step 3: Add uniqueness checks across edge IDs, ordinals, producer task/candidate identities, predecessor-to-successor relations, and contract ID; reject every fork rather than selecting by array or timestamp order.**

- [ ] **Step 4: Run all ledger unit and schema tests.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py`

Expected: only one linear ordered history passes.

- [ ] **Step 5: Commit ambiguity refusal tests and implementation.**

Completion evidence: array position never resolves competing valid-looking histories.

### Task 8: Integrate the ledger into Atlas verification and retain B04 behavior

**Prerequisite:** Tasks 3–7.
**Write domain:** Atlas verifier and `tests/scripts/test_verify_remaining_work_atlas.py`; do not touch shared state.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py`.
**Completion evidence:** Full Atlas verifier suite passes; B04 single-transition behavior remains intact; no historical source record is mutated.
**Parallelizable:** Yes, with Task 9 after Task 7 because caller and test files are disjoint.
**Files:** Modify `scripts/verify-remaining-work-atlas.py`; modify `tests/scripts/test_verify_remaining_work_atlas.py`.

- [ ] **Step 1: Add failing verifier integration tests for missing ledger, invalid digest, historical B01/B02 producer acceptance via exact ledger edges, and registry-tip mismatch.**

Required tests: `test_atlas_verifier_requires_and_checks_registered_transition_ledger` asserts missing or invalid declared ledger exits with verifier code 2; `test_historical_b01_and_b02_inputs_validate_without_rewriting_consumption` asserts both candidate nodes pass and both consumed fingerprints remain V1; `test_registry_fingerprint_must_equal_authenticated_ledger_tip` asserts V2 or a forged registry value is refused while ledger tip is V3.

- [ ] **Step 2: Run the focused tests and confirm the verifier currently lacks ledger loading.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py -k 'ledger or historical_b01 or historical_b02'`

- [ ] **Step 3: Load and schema-check only ledgers declared for opt-in contract IDs.** Call shared validation once; use `ledger_authorizes_historical_input` for exact producer transitions; retain `authorized_self_transition` for non-ledger contracts. Validate produced outputs against the corresponding historical edge instead of forcing every past edge to match the current registry source.

- [ ] **Step 4: Run the full Atlas verifier test file, including current H3-B04 tests.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py`

Expected: ledger history is checked, old B01/B02 consumption remains intact, and the concrete B04 single-transition tests remain green.

- [ ] **Step 5: Commit verifier integration and tests.**

Completion evidence: Atlas verification reports stable ledger error codes and does not mutate receipts, cores, consumed snapshots, or task state.

### Task 9: Integrate ordered history into launch preflight

**Prerequisite:** Tasks 3–7; shared library interfaces must be frozen.
**Write domain:** Launch preflight and `tests/scripts/test_preflight_remaining_work_launch.py`; no Atlas shared-state edits.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_preflight_remaining_work_launch.py`.
**Completion evidence:** Full preflight suite passes; historical exact producers validate; ordinary V1/V2 current consumers fail against V3.
**Parallelizable:** Yes, with Task 8 after Task 7 because caller and test files are disjoint.
**Files:** Modify `scripts/preflight-remaining-work-launch.py`; modify `tests/scripts/test_preflight_remaining_work_launch.py`.

- [ ] **Step 1: Write failing preflight tests for a V1 historical producer accepted through a valid ledger, a normal V1/V2 current consumer refused against V3, and a current V3 consumer accepted after explicit reconciliation.**

Required tests: `test_packet_preflight_accepts_historical_producer_from_ordered_ledger` asserts PASS for exact B01/B02 candidate nodes; `test_packet_preflight_rejects_v1_consumer_against_v3_tip` asserts FAIL, `DIRTY_BY_CONTRACT_DELTA`, and `contract_fingerprint_mismatch:persistent_index_indexer`; `test_packet_preflight_accepts_reconciled_v3_consumer` asserts PASS only when the consumer core and contract snapshot both bind V3.

- [ ] **Step 2: Run the focused tests and confirm current preflight treats every registry mismatch identically.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_preflight_remaining_work_launch.py -k 'ledger or v3_tip or historical_producer or reconciled_v3'`

- [ ] **Step 3: Reuse the contract-library validation result in packet preflight.** Historical exception applies only to producer nodes backed by the exact candidate ledger edge. All other launchable nodes must consume the current registry tip, or carry a separately verified reconciled core/overlay.

- [ ] **Step 4: Run the full launch-preflight test file and the existing B04 producer self-transition tests.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_preflight_remaining_work_launch.py tests/scripts/test_verify_remaining_work_atlas.py -k 'preflight or self_transition or ledger'`

Expected: existing single-edge B04 behavior passes and stale ordinary consumers fail as `DIRTY_BY_CONTRACT_DELTA`.

- [ ] **Step 5: Commit preflight integration and tests.**

Completion evidence: current consumer contract checks and historical producer lineage checks use the same validator and stable reason codes.

### Task 10: Prove legacy compatibility and immutable historical records

**Prerequisite:** Tasks 8–9.
**Write domain:** Existing Atlas/preflight test files only.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py`.
**Completion evidence:** Ledger-free B04 behavior is unchanged and historical launch/core/receipt byte hashes remain unchanged.
**Parallelizable:** No; run after both verifier callers stabilize.
**Files:** Modify `tests/scripts/test_verify_remaining_work_atlas.py`; modify `tests/scripts/test_preflight_remaining_work_launch.py`.

- [ ] **Step 1: Add a legacy fixture whose contract ID has no ledger and whose one B04-style producer uses existing `produced_contracts`.** Assert current verifier and preflight behavior is unchanged.
- [ ] **Step 2: Add exact byte-hash assertions for B01 core JSON/Markdown, B02 core JSON/Markdown, B02 overlay, B01/B02 receipts, and C03 v1.0.0 files before/after verifier execution.**
- [ ] **Step 3: Add assertions that B01 and B02 `consumed_contracts` and `candidate_generation.contract_fingerprints` remain V1 after the registry snapshot moves to V3 in fixtures.**
- [ ] **Step 4: Run both full affected test files.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py`

Expected: legacy no-ledger behavior passes; B01/B02/C03 historical content hashes remain unchanged.

- [ ] **Step 5: Commit compatibility and immutability regressions.**

Completion evidence: the ledger activates only for its declared contract ID and introduces no broad migration requirement.

### Task 11: Materialize the B01/B02 ledger evidence without rewriting history

**Prerequisite:** Tasks 1–10; ledger library and both callers pass focused tests.
**Write domain:** Main controller only; one serialized writer for the ledger artifact and reconciliation receipt.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k concrete_b01_b02_history`.
**Completion evidence:** The concrete two-edge ledger validates exact baseline, candidate objects, dependency evidence, and digest without touching historical evidence.
**Parallelizable:** No; controller-owned evidence materialization is serial.
**Files:** Create `.orchestration/remaining-work/atlas/contract-transition-ledger.json`; create `.orchestration/remaining-work/runs/contract-transition-ledger-v1/reconciliation.json`; modify `tests/scripts/test_remaining_work_contracts.py` for the concrete history assertion.

- [ ] **Step 1: Write a failing concrete-ledger test that loads the approved ledger path and checks the sequence-1 fixed genesis anchor and V1 → V2 → V3 chain against a projected V3 registry map.**
- [ ] **Step 2: Run the test and confirm it fails because the concrete ledger artifact is missing.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k concrete_b01_b02_history`

Expected: the concrete ledger path is missing.

- [ ] **Step 3: Record one immutable baseline at task-base commit `0f5b2c22965870578a4f57bd5fdcf84569c07a89`, tree `6f90ab49e1ecea10b2f416e047891f594e17f447`, source `experiments/persistent_local_index/indexer.py`, V1 blob, and the exact eight anchor-path blobs listed in Task 5.** Set sequence 1 and `previous_snapshot: null`.
- [ ] **Step 4: Add edge 1 (ordinal 1), V1 → V2, producer H3-B01, candidate `4bbb267c654dbe3c251041da4b297d7ef1f48556`, tree `ad288a556200e2f0aac31cca9c2b1987db079aad`, and exact V2 path/blob.**
- [ ] **Step 5: Add edge 2 (ordinal 2), V2 → V3, producer H3-B02, candidate `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`, tree `bf65b439798ab9484b77135406fdbf36256f98aa`, exact V3 path/blob, predecessor producer B01, and immutable B02 overlay/dependency proof.**
- [ ] **Step 6: Compute the digest from the canonical digest-excluded payload and run the ledger validator against Git plus the projected V3 registry map.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py -k 'concrete_b01_b02_history'`

Expected: the concrete ledger validates all object IDs, ancestry, dependency pin, and exactly two edges.

- [ ] **Step 7: Run the concrete-ledger test and commit the evidence artifact and compact reconciliation receipt.**

Completion evidence: receipt records exact base SHA, ledger SHA-256, both candidate SHAs/trees, verified test command, and unchanged historical evidence hashes.

### Task 12: Advance registry and Atlas transition evidence in one controller-owned snapshot

**Prerequisite:** Task 11 ledger validates fully against a projected V3 registry before any shared-state edit.
**Write domain:** Main controller only; never overlap another writer on either Atlas or registry paths.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py`.
**Completion evidence:** One combined Git snapshot validates with V3 as the exact ledger/registry tip; B01/B02 consumption snapshots remain V1.
**Parallelizable:** No; registry and Atlas are controller-serialized shared state.
**Files:** Modify `.orchestration/remaining-work/atlas/contract-registry.json`; modify `.orchestration/remaining-work/atlas/atlas.json`; modify the Task 11 reconciliation receipt.

- [ ] **Step 1: Add a failing integration fixture where the registry remains V1 while the valid ledger tip is V3; assert verifier refusal.** Keep the checked-in registry untouched until the test proves the guard.
- [ ] **Step 2: Run the new test against the existing V1 registry and valid V3 ledger.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py::test_registry_fingerprint_must_equal_authenticated_ledger_tip`

Expected: FAIL with registry-tip mismatch while the ledger tip is V3.

- [ ] **Step 3: Record each producer's output ID and fingerprint in its existing Atlas `produced_contracts` field; the validator associates each record with the producer's exact candidate SHA and ledger edge. Preserve both nodes' V1 consumed lists and candidate snapshots.** Do not write B01/B02 output facts using a floating ref.
- [ ] **Step 4: Change the single current registry entry to kind `GIT_BLOB`, V3 fingerprint, and source `experiments/persistent_local_index/indexer.py@f7f415648e4e7521502efe8da7fd0f352d8fc7bc`.** Keep the same contract ID. Mark the stale C03 consumer `DIRTY_BY_CONTRACT_DELTA` in the same controller-owned Atlas snapshot; do not alter either historical producer state.
- [ ] **Step 5: Run Atlas verifier and ledger integration tests against the combined snapshot.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py`

Expected: current registry equals V3 ledger tip; both historical producers validate; old downstream consumers are reported dirty; no unrelated contract entry changes.

- [ ] **Step 6: Commit the combined controller-owned registry, Atlas, ledger, and receipt snapshot.**

Completion evidence: one commit contains a verifier-accepted V1 → V2 → V3 ledger and exact V3 pointer; no historical launch/core/receipt bytes changed.

### Task 13: Prepare a versioned C03 core consuming V3 after reconciliation

**Prerequisite:** Task 12's combined snapshot passes the Atlas verifier and exact ledger tests.
**Write domain:** Main controller only; preserve C03's current dirty state and do not dispatch.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py -k 'c03 or prompt_metadata'`.
**Completion evidence:** New C03 v1.0.1 binds V3, v1.0.0 remains byte-identical, prompt hashes/index agree, and C03 remains dirty pending a separate readiness reconciliation.
**Parallelizable:** No; requires registry reconciliation and writes shared prompt/Atlas references.
**Files:** Create `.orchestration/remaining-work/prompts/H3-C03/v1.0.1/core.md`; create `.orchestration/remaining-work/prompts/H3-C03/v1.0.1/core.json`; modify `.orchestration/remaining-work/prompts/index.json`; modify only H3-C03 prompt-core reference/hash fields in `.orchestration/remaining-work/atlas/atlas.json`.

- [ ] **Step 1: Copy the existing C03 v1.0.0 core into a new v1.0.1 path; preserve its goal, dependencies, scope, and all other consumed-contract entries.**
- [ ] **Step 2: In the new version only, change `persistent_index_indexer` consumed fingerprint to V3 `8400a3fb52945a539995b041f72f1c1370f64d40`; leave v1.0.0 JSON and Markdown untouched.**
- [ ] **Step 3: Recompute the exact SHA-256 for the new Markdown, update the new JSON metadata and prompt index, and update only Atlas `prompt_core_ref`/`prompt_core_sha256` for H3-C03.** Preserve its `DIRTY_BY_CONTRACT_DELTA` state and all other task fields.
- [ ] **Step 4: Add a failing test that expects Atlas C03 metadata to reference v1.0.1 and that the new core consumes V3 while preserving other inputs and v1.0.0 bytes.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py -k 'c03 or prompt_metadata'`

Expected: FAIL because the v1.0.1 core and Atlas reference do not exist yet.

- [ ] **Step 5: Create the v1.0.1 copy, update its V3 consumed fingerprint and hash/index pointers, and point only the C03 prompt-core fields at the successor.** Preserve C03's dirty state; do not make it READY or dispatch it.
- [ ] **Step 6: Run the C03 tests and compare literal hashes of the v1.0.0 Markdown/JSON before and after.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py -k 'c03 or prompt_metadata'`

- [ ] **Step 7: Commit the versioned C03 core preparation separately from registry/ledger reconciliation.**

Completion evidence: C03 points to a new immutable V3-bound core, v1.0.0 remains byte-identical, and H3-C03 remains dirty without dispatch.

### Task 14: Complete adversarial transition-ledger coverage

**Prerequisite:** Tasks 3–13.
**Write domain:** Unit/integration test files; no production/shared-state writes.
**Test command:** `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py`.
**Completion evidence:** Every required negative and historical/current positive case has an asserted result at the owning validation layer.
**Parallelizable:** No; run after production interfaces and concrete state fixtures stabilize.
**Files:** Modify `tests/scripts/test_remaining_work_contracts.py`; modify `tests/scripts/test_verify_remaining_work_atlas.py`; modify `tests/scripts/test_preflight_remaining_work_launch.py`.

- [ ] **Step 1: Add tests for missing intermediate edge, wrong predecessor fingerprint, wrong producer task/commit, candidate/source blob mismatch, wrong dependency generation, non-ancestor successor, mutable-ref-only producer, duplicate competing successor, invalid digest, forged V2, forged V3, and registry-not-at-chain-tip.**
- [ ] **Step 2: Add tests proving historical B01 launch remains valid at V1, historical B02 launch remains V1, old V1/V2 downstream consumer becomes dirty, and a reconciled V3 consumer passes.**
- [ ] **Step 3: Add coordinated rewrite attack: edit ledger result and registry pointer to the same forged fingerprint while leaving immutable producer commit/blob evidence unchanged; assert verifier and preflight both refuse.**
- [ ] **Step 4: Run the adversarial trio.**

Run: `PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py`

Expected: all negative cases fail closed with stable reason codes and every documented valid history remains green.

- [ ] **Step 5: Commit adversarial tests.**

Completion evidence: all required attack cases have a named test and assert refusal at both Atlas verification and launch preflight where applicable.

### Task 15: Run batch, repository, review, and completion verification

**Prerequisite:** Tasks 1–14 integrated on an owner-authorized implementation branch.
**Write domain:** Read-only verification; review memo belongs to the independent reviewer; controller owns final receipt.
**Test command:** All commands in Step 1 plus historical/current Batch verification in Step 2.
**Completion evidence:** Exact implementation candidate SHA/tree and passing focused, integration, batch, syntax, workspace, secret, diff, review, and completion-gate evidence are bound in the receipt.
**Parallelizable:** No for final acceptance; read-only checks may run together only after the candidate SHA is frozen.
**Files:** No product changes expected; update only `.orchestration/remaining-work/runs/contract-transition-ledger-v1/reconciliation.json` with verification results.

- [ ] **Step 1: Run focused RED/GREEN evidence, both affected test suites, and syntax compilation.**

```bash
PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_contract_transition_ledger_schema.py
PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_verify_remaining_work_atlas.py
PYTHONPATH=src:scripts:. pytest -q tests/scripts/test_preflight_remaining_work_launch.py
PYTHONPATH=src:scripts:. python3 -m compileall -q scripts tests/scripts
```

- [ ] **Step 2: Verify the immutable historical Batch-001 and Batch-002 launch packs, then verify current Batch-006 and preflight each of its five entries.** Record exact commands, candidate SHAs, tree SHAs, report paths, and results in the reconciliation receipt. Do not dispatch any batch.

```bash
python3 scripts/verify-remaining-work-atlas.py --launch-pack .orchestration/remaining-work/launch-packs/batch-001/manifest.json --historical-launch-pack --require-prompt-metadata
python3 scripts/verify-remaining-work-atlas.py --launch-pack .orchestration/remaining-work/launch-packs/batch-002/manifest.json --historical-launch-pack --require-prompt-metadata
python3 scripts/verify-remaining-work-atlas.py --launch-pack .orchestration/remaining-work/launch-packs/batch-006/manifest.json --require-prompt-metadata
python3 scripts/preflight-remaining-work-launch.py packet --task-id H3-B04 --overlay .orchestration/remaining-work/prompts/H3-B04/overlay-authority-reconciliation-002.json
python3 scripts/preflight-remaining-work-launch.py packet --task-id H3-A03 --overlay .orchestration/remaining-work/prompts/H3-A03/overlay-authority-reconciliation-001.json
python3 scripts/preflight-remaining-work-launch.py packet --task-id H3-C02 --overlay .orchestration/remaining-work/prompts/H3-C02/overlay-successor-002.json
python3 scripts/preflight-remaining-work-launch.py packet --task-id H3-B05 --overlay .orchestration/remaining-work/prompts/H3-B05/overlay-successor-002.json
python3 scripts/preflight-remaining-work-launch.py packet --task-id H3-E02 --overlay .orchestration/remaining-work/prompts/H3-E02/overlay-successor-003.json
```
- [ ] **Step 3: Run `scripts/verify-workspace.sh` and its tracked-file secret audit on the exact implementation candidate.** Resolve any finding without staging unrelated state.
- [ ] **Step 4: Run `git diff --check`; request one independent read-only code review of the exact candidate SHA/tree for lineage, authority, shared-write ordering, test coverage, and historical immutability.** Resolve findings within the authorized paths and rerun the affected checks.
- [ ] **Step 5: Run `superpowers:verification-before-completion` against the final candidate and write exact candidate SHA/tree plus every passing command/result to the reconciliation receipt.**

Completion evidence: exact implementation candidate SHA/tree, focused and affected test outputs, historical/current batch verification records, compileall result, workspace/secret audit result, diff check, and independent review disposition. A passing narrative without those bound artifacts is not completion.

## Dependency Graph and Rolling Frontier

| Group | Tasks | Dependency / parallelism | Shared writer rule |
|---|---|---|---|
| P0 — Interface fixture frontier | 1 schema/tests; 2 Git fixtures | Start together after plan approval; disjoint files | Neither edits contract library or shared state |
| P1 — Pure validator | 3 canonical bytes → 4 chain → 5 blob proof → 6 dependency proof → 7 competition refusal | Serial within group because each validator layer consumes the prior interface | One contract-library writer; tests/fixture work may proceed on disjoint paths only |
| P2 — Consumers | 8 Atlas verifier; 9 launch preflight | Start after validator interface stabilizes; parallelizable because caller/test files are disjoint | No shared-state files; only respective script/test ownership |
| P3 — Invariants | 10 legacy/history regression | After P2; may start test authoring once interfaces are frozen | Tests only until controller integration |
| P4 — Serialized evidence | 11 ledger materialization → 12 one-snapshot registry/Atlas advancement → 13 C03 successor | Strictly serial; no parallel writes to registry, Atlas, ledger, or C03 prompt index | Main controller is sole writer for all shared orchestration state |
| P5 — Adversarial + final gates | 14 negative suite; 15 verification/review | 14 after integrations; 15 after all candidate changes | Read-only lanes may inspect concurrently; only controller updates receipt |

Use rolling-frontier execution after separate approval: Tasks 1/2 run together; once Task 2 fixtures and Task 3 interfaces are ready, dispatch only disjoint work; start verifier and preflight after validator signatures are frozen; do not hold independent test-only work for an artificial batch boundary. Tasks 11–13 remain controller-serialized.

## Prohibited Authority

This implementation plan grants no authority for protected archive execution, provider or cloud calls, model downloads, Gate promotion, production, destructive Git, unrelated contract migration, Atlas task dispatch, C03 behavior implementation, or canonical-main integration. Registry and Atlas updates are confined to the serialized V1/V2/V3 reconciliation described above. A separate owner decision is required before execution begins; this planning branch is not implementation approval.
