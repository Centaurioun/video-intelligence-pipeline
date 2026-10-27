# G3.2.1 Cross-Gate Corpus Separation: Synthetic Test Specification

**Document ID:** `docs/agent-runs/2026-10-27-teamwork-g3-321/02-synthetic-test-specification.md`  
**Goal Reference:** G3.2.1 — Cross-Gate Corpus Separation  
**Base Commit:** Canonical `main` (`e98660b32078ac163b7b74655651bc55ad8315d3`)  
**Proposed Test Path:** `tests/vip_fvs/unit/test_corpus_separation.py`  
**Status:** `READY_FOR_TDD` (Pending Owner Contract Approval of Decision Items A-1..A-6)  

---

## 1. Specification Overview

This document specifies the complete 28-test synthetic test suite for `tests/vip_fvs/unit/test_corpus_separation.py`. The suite is designed to be executed under strict offline, synthetic conditions without accessing real media files, protected archives, external networks, or GPU/model runtimes.

The suite covers **7 distinct verification categories** and establishes comprehensive fail-closed and boundary guarantees before any future write grant is executed.

---

## 2. Test Execution Environment & Harness Rules

1. **Test Runner:** `pytest` (version 8.3.3+)
2. **Execution Command:** `PYTHONPATH=src:experiments pytest tests/vip_fvs/unit/test_corpus_separation.py`
3. **Execution Time Target:** < 0.5s total runtime across all 28 tests.
4. **Mocking & Spies:** `unittest.mock.spy` or custom wrappers to observe `Path.read_bytes`, `SourceSnapshotStore.capture`, `subprocess.run`, and model factory methods.
5. **Fixtures:** Synthetic `MultiSourceManifest` instances created via `save_multi_source_manifest` or in-memory constructors with synthetic 64-hex SHA-256 strings (`"0" * 64`, `"1" * 64`, etc.).

---

## 3. Comprehensive 28-Test Synthetic Matrix

| # | Category | Test Function Name | Input Condition / Fixture | Expected Behavior / Refusal Code | Invariant Assertions |
|---|---|---|---|---|---|
| 1 | **1. Content Digest** | `test_refuse_identical_sha256_gate0_eval` | Candidate source SHA-256 matches an entry in Gate-0 evaluation manifest | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DIGEST_COLLISION")` | Spy confirms 0 source bytes read; offending digest quoted verbatim in error message. |
| 2 | **1. Content Digest** | `test_refuse_identical_sha256_gate0_dev` | Candidate source SHA-256 matches an entry in Gate-0 development manifest | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DIGEST_COLLISION")` | Confirms development subset is strictly protected alongside evaluation subset. |
| 3 | **1. Content Digest** | `test_refuse_identical_sha256_in_multisource_batch` | Batch of 3 pilot candidate sources where 2nd source collides with Gate-0 | Raises `CORPUS_SEPARATION_DIGEST_COLLISION` on batch check | Atomic rejection: zero snapshots captured, zero state partially updated. |
| 4 | **1. Content Digest** | `test_refuse_identical_sha256_different_locator_or_filename` | Candidate has different filename/directory path, but identical SHA-256 | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DIGEST_COLLISION")` | Separation is strictly content-hash bound; locators/filenames provide zero bypass. |
| 5 | **2. Group Collision** | `test_refuse_same_session_cross_corpus_relation` | Different hash, but relation edge connects candidate revision to Gate-0 revision | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_GROUP_COLLISION")` | Component intersection detected via `gate0.split.relation_components`. |
| 6 | **2. Group Collision** | `test_refuse_partial_copy_cross_corpus_relation` | Different hash, relation edge indicates partial copy / clip derivation | Raises `CORPUS_SEPARATION_GROUP_COLLISION` | Derivation edge connects nodes; component matches Gate-0. |
| 7 | **2. Group Collision** | `test_refuse_transitive_multi_hop_relation` | Candidate connects to intermediate node which connects to Gate-0 node | Raises `CORPUS_SEPARATION_GROUP_COLLISION` | Multi-hop transitive closure ($A \to B \to C$) correctly groups across corpora. |
| 8 | **2. Group Collision** | `test_refuse_multi_hop_with_unregistered_intermediate_nodes` | Relation chain $A \to B \to C \to D$ where intermediate nodes $B, C$ are NOT in Gate-0 inventory | Raises `CORPUS_SEPARATION_GROUP_COLLISION` | Dynamic node universe expansion prevents raw `ValueError: relation references unknown revision`. |
| 9 | **2. Group Collision** | `test_refuse_cyclic_relation_graph_collision` | Cyclic relation graph ($A \to B \to C \to A$) with edge connecting $C \to \text{Gate-0}$ | Raises `CORPUS_SEPARATION_GROUP_COLLISION` | Union-find with path compression handles cycle without recursion/hangs; detects collision. |
| 10 | **2. Group Collision** | `test_refuse_declared_transcode_equivalence_claim` | Candidate declared in `transcode_equivalence_claims` for Gate-0 item | Raises `CORPUS_SEPARATION_GROUP_COLLISION` | Transcode claim transformed into edge `(candidate_revision_id, gate0_revision_id)`. |
| 11 | **2. Group Collision** | `test_transcode_claim_filtered_by_candidate_sha256` | Transcode claim present in declaration, but specifies a *different* candidate SHA-256 | Candidate accepted; sealed attestation emitted | Filters claims where `claim["candidate_sha256"] == candidate_source_sha256`; no false collisions. |
| 12 | **3. Disjoint Acceptance** | `test_accept_disjoint_source_emits_sealed_attestation` | Candidate hash and relations completely disjoint from Gate-0; valid declaration | Returns sealed attestation dictionary with 18 closed keys | Attestation carries `schema_version: "vip_fvs.corpus_separation.v1"`, valid 64-hex seal. |
| 13 | **3. Disjoint Acceptance** | `test_accept_disjoint_multisource_batch` | Multiple candidate sources all disjoint from Gate-0 manifest | All accepted; returns individual / composite attestation records | Zero collisions reported; distinct attestation records produced. |
| 14 | **3. Disjoint Acceptance** | `test_accept_candidate_revision_id_none_without_relations` | Candidate with `candidate_revision_id is None`, no relation edges, no transcode claims | Returns sealed attestation | Supports standard pilot authorization; skips union-find without `TypeError` on `None`. |
| 15 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_missing_gate0_manifest_on_real_path` | `required_real=True` and `gate0=None` | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_ATTESTATION_REQUIRED")` | Prevents bypassing checks when no Gate-0 baseline registry exists. |
| 16 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_invalid_gate0_manifest_digest` | Gate-0 manifest has invalid or tampered `manifest_digest` | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")` | Malformed or unverified manifests cannot be used as separation ground truth. |
| 17 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_empty_gate0_corpus_digest_set` | `Gate0CorpusDigestSet` with empty `source_sha256` or empty `revision_ids` | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")` | Prevents empty baseline set from vacuously bypassing collision detection. |
| 18 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_candidate_revision_id_none_with_relation_claims` | `candidate_revision_id is None` but relation edges or transcode claims provided | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")` | Fails closed: candidate revision ID is strictly required when relations are claimed. |
| 19 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_tampered_attestation_record` | Mutated `checked_at` or `candidate_source_sha256` in saved attestation | Re-verification raises `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH` | Canonical self-digest verification detects bit corruption or tampering. |
| 20 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_invalid_declaration_fields` | Parametrized over: invalid `corpus_role`, blank `corpus_id`, missing exclusions | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")` | Strict schema validation on caller's pilot declaration dictionary. |
| 21 | **4. Fail-Closed Missing/Invalid** | `test_fail_closed_unbound_held_out_label_version` | Gate-0 has label version not listed in `declaration["excluded_label_versions"]` | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_LABEL_VERSION_UNBOUND")` | Guarantees all active held-out label versions are explicitly acknowledged and excluded. |
| 22 | **5. Determinism & Provenance** | `test_attestation_digest_canonical_determinism` | Same inputs serialized with arbitrary dictionary key orders | Byte-identical JSON output and identical SHA-256 digest | Enforces UTF-8 canonical JSON (`canonical_bytes`) serialization. |
| 23 | **5. Determinism & Provenance** | `test_pilot_report_binds_separation_digest` | Pilot report built with completed corpus separation | `source_identity["corpus_separation_attestation_digest"]` recorded | Verified backwards-compatible with `src/vip_fvs/pilot_report.py`. |
| 24 | **6. Judgment Isolation** | `test_gate3_decisions_rejected_by_gate0_gold_builder` | Feeding Gate-3 `human_decision` into `gate0.labels.build_gold_events` | Raises `ValueError` (schema and required field mismatch) | Gate-3 editorial judgments cannot contaminate Gate-0 gold events. |
| 25 | **6. Filesystem Isolation** | `test_gate3_pilot_refuses_gate0_output_paths` | Gate-3 pilot output path configured inside `data/gate0/` or `labels/gate0/` | Raises `CorpusSeparationError(code="CORPUS_SEPARATION_OUTPUT_PATH_INVALID")` | Strict filesystem isolation enforced between Gate-0 and Gate-3. |
| 26 | **7. Execution Safety** | `test_safety_zero_source_read_on_refusal` | Collision scenario with spy on `Path.read_bytes`, `open`, `SourceSnapshotStore.capture` | Zero read calls, zero capture calls | Separation check executes strictly BEFORE snapshot capture. |
| 27 | **7. Execution Safety** | `test_safety_zero_model_and_zero_ffmpeg_on_refusal` | Spy on `build_local_semantic_runtime` and `subprocess.run` | Zero model allocations, zero subprocess/FFmpeg executions | Pure arithmetic check over pre-existing metadata. |
| 28 | **7. Execution Safety** | `test_safety_zero_source_read_model_ffmpeg_on_acceptance` | Successful acceptance scenario with spies on source file read, model runtime, and subprocess | Zero source reads, zero model allocations, zero subprocess calls | Separation verification is purely metadata-driven even on successful completion. |

---

## 4. Detailed Test Case Specifications

### Category 1: Identical SHA-256 Tests

#### Test 1: `test_refuse_identical_sha256_gate0_eval`
- **Objective:** Ensure byte-identical reuse of a Gate-0 evaluation video is refused immediately without inspecting source media bytes.
- **Fixture:**
  - Create synthetic `Gate0CorpusDigestSet` with `source_sha256=frozenset(["a" * 64, "b" * 64])`.
  - Set candidate `candidate_source_sha256 = "a" * 64`.
- **Assertion:**
  - `pytest.raises(CorpusSeparationError)` with `exc.value.code == "CORPUS_SEPARATION_DIGEST_COLLISION"`.
  - Assert `"a" * 64` appears in error message.
  - Assert no file read or snapshot capture occurs.

#### Test 2: `test_refuse_identical_sha256_gate0_dev`
- **Objective:** Verify development split media is equally protected from pilot reuse.
- **Fixture:**
  - `Gate0CorpusDigestSet` containing dev hash `"c" * 64`.
  - Candidate with hash `"c" * 64`.
- **Assertion:**
  - `CorpusSeparationError` with code `CORPUS_SEPARATION_DIGEST_COLLISION`.

#### Test 3: `test_refuse_identical_sha256_in_multisource_batch`
- **Objective:** Verify that in a multi-source pilot ingestion, if one candidate collides, the entire batch fails atomically.
- **Fixture:**
  - Candidate batch: `[("clean_1", "1" * 64), ("colliding_2", "a" * 64), ("clean_3", "3" * 64)]`.
- **Assertion:**
  - Batch check raises `CORPUS_SEPARATION_DIGEST_COLLISION`.
  - Zero snapshots are captured for `"clean_1"`.

#### Test 4: `test_refuse_identical_sha256_different_locator_or_filename`
- **Objective:** Ensure renaming or moving a file does not bypass separation check if content SHA-256 collides with Gate-0.
- **Fixture:**
  - `Gate0CorpusDigestSet` with `source_sha256=frozenset(["d" * 64])`.
  - Candidate with different filename, arbitrary directory locator, but identical hash `"d" * 64`.
- **Assertion:**
  - Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DIGEST_COLLISION")`.
  - Content digest collision occurs regardless of path, filename, or URI identity.

---

### Category 2: Relational Group Collision Tests

#### Test 5: `test_refuse_same_session_cross_corpus_relation`
- **Objective:** Refuse a pilot source whose byte digest is distinct, but belongs to the same recording session as a Gate-0 asset.
- **Fixture:**
  - Gate-0 revision `"rev_g0_01"` (hash `"1" * 64`).
  - Pilot candidate revision `"rev_pilot_01"` (hash `"2" * 64`).
  - `candidate_relation_edges = (("rev_g0_01", "rev_pilot_01"),)`.
- **Assertion:**
  - Raises `CorpusSeparationError(code="CORPUS_SEPARATION_GROUP_COLLISION")`.

#### Test 6: `test_refuse_partial_copy_cross_corpus_relation`
- **Objective:** Refuse a candidate that is a clip or partial copy of a Gate-0 video.
- **Fixture:**
  - `candidate_relation_edges = (("rev_g0_eval_10", "rev_pilot_clip"),)` representing partial-copy derivation.
- **Assertion:**
  - Raises `CORPUS_SEPARATION_GROUP_COLLISION`.

#### Test 7: `test_refuse_transitive_multi_hop_relation`
- **Objective:** Verify union-find transitive clustering detects multi-hop relations.
- **Fixture:**
  - `candidate_relation_edges = (("rev_pilot_x", "rev_intermediate"), ("rev_intermediate", "rev_g0_eval"))`.
- **Assertion:**
  - `relation_components` groups `{"rev_pilot_x", "rev_intermediate", "rev_g0_eval"}`.
  - Raises `CORPUS_SEPARATION_GROUP_COLLISION`.

#### Test 8: `test_refuse_multi_hop_with_unregistered_intermediate_nodes`
- **Objective:** Verify multi-hop relation chains with unregistered intermediate nodes do NOT crash with raw `ValueError: relation references unknown revision`.
- **Fixture:**
  - Gate-0 revision: `g0_target`. Candidate revision: `pilot_start`.
  - Chain: `pilot_start -> hop_1 -> hop_2 -> hop_3 -> g0_target`, where `hop_1, hop_2, hop_3` are NOT in `gate0.revision_ids`.
- **Assertion:**
  - Complete dynamic node universe `{n for edge in all_edges for n in edge}` absorbs all hops.
  - Resolves cleanly and raises `CORPUS_SEPARATION_GROUP_COLLISION`.

#### Test 9: `test_refuse_cyclic_relation_graph_collision`
- **Objective:** Verify cyclic relation graphs ($A \to B \to C \to A$) connecting to Gate-0 safely resolve without recursion, infinite loops, or errors.
- **Fixture:**
  - Cyclic edges between `rev_pilot`, `rev_b`, `rev_c`, with outbound edge connecting `rev_c -> rev_g0_anchor`.
- **Assertion:**
  - Union-find with path compression terminates cleanly and raises `CORPUS_SEPARATION_GROUP_COLLISION`.

#### Test 10: `test_refuse_declared_transcode_equivalence_claim`
- **Objective:** Verify that Owner-declared transcode equivalence claims cause immediate group collision.
- **Fixture:**
  - Candidate `candidate_source_sha256 = "3" * 64`, `candidate_revision_id = "rev_pilot_01"`.
  - `declaration["transcode_equivalence_claims"] = [{"candidate_sha256": "3" * 64, "gate0_revision_id": "rev_g0_01"}]`.
- **Assertion:**
  - Transcode claim transforms into edge `("rev_pilot_01", "rev_g0_01")`.
  - Raises `CORPUS_SEPARATION_GROUP_COLLISION`.

#### Test 11: `test_transcode_claim_filtered_by_candidate_sha256`
- **Objective:** Ensure transcode equivalence claims targeting other candidate SHA-256 digests do not generate spurious collisions on the current candidate.
- **Fixture:**
  - Candidate SHA-256 is `"4" * 64`. Declaration has claim for `"3" * 64` mapped to Gate-0 revision.
- **Assertion:**
  - Filter `claim["candidate_sha256"] == candidate_source_sha256` ignores the unrelated claim.
  - Candidate is accepted and sealed attestation is emitted with `group_intersection = []`.

---

### Category 3: Disjoint Acceptance Tests

#### Test 12: `test_accept_disjoint_source_emits_sealed_attestation`
- **Objective:** Confirm that a genuinely disjoint source passes and emits a compliant, sealed attestation dictionary.
- **Fixture:**
  - Gate-0 hashes: `{"a" * 64}`, revisions: `{"rev_g0"}`.
  - Candidate hash: `"f" * 64`, revision: `"rev_pilot"`, no connecting edges.
  - Valid declaration with role `GATE3_PILOT` and excluded corpora `["gate0-eval", "gate0-dev"]`.
- **Assertion:**
  - Returns dict with exactly 18 closed keys.
  - `schema_version == "vip_fvs.corpus_separation.v1"`.
  - `no_reuse_attestation_digest` matches `[0-9a-f]{64}`.
  - `transform_equivalence == "NOT_OBSERVED"`.
  - `judgment_separation_basis == "declared_exclusion_only"`.

#### Test 13: `test_accept_disjoint_multisource_batch`
- **Objective:** Batch acceptance of multiple clean candidates produces individual verified attestation digests.
- **Assertion:**
  - All candidates return sealed attestations; composite digest is deterministic.

#### Test 14: `test_accept_candidate_revision_id_none_without_relations`
- **Objective:** Support standard developer-local pilot authorizations where `candidate_revision_id is None` and no relation edges/claims exist.
- **Fixture:**
  - `candidate_revision_id = None`, `candidate_relation_edges = ()`, no transcode claims.
- **Assertion:**
  - Safely skips relational union-find without inserting `None` into `all_nodes` (avoiding `TypeError: '<' not supported between instances of 'str' and 'NoneType'`).
  - Emits sealed attestation with `candidate_revision_id: null` and `group_intersection: []`.

---

### Category 4: Fail-Closed on Missing/Invalid Evidence Tests

#### Test 15: `test_fail_closed_missing_gate0_manifest_on_real_path`
- **Objective:** Prevent bypass when no Gate-0 baseline exists in a real pilot run.
- **Fixture:** `gate0=None`, `required_real=True`.
- **Assertion:** Raises `CORPUS_SEPARATION_ATTESTATION_REQUIRED`.

#### Test 16: `test_fail_closed_invalid_gate0_manifest_digest`
- **Objective:** Reject corrupt Gate-0 manifests where `manifest_digest` does not match entry hashes.
- **Fixture:** Mutated `manifest_digest = "0" * 64`.
- **Assertion:** Raises `CORPUS_SEPARATION_DECLARATION_INVALID` during `build_gate0_corpus_digest_set`.

#### Test 17: `test_fail_closed_empty_gate0_corpus_digest_set`
- **Objective:** Verify `Gate0CorpusDigestSet` fails closed if `source_sha256` or `revision_ids` is empty.
- **Fixture:** Initializing `Gate0CorpusDigestSet` with `source_sha256 = frozenset()` or `revision_ids = frozenset()`.
- **Assertion:** Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")`.

#### Test 18: `test_fail_closed_candidate_revision_id_none_with_relation_claims`
- **Objective:** Fail closed when `candidate_revision_id is None` but relation edges or claims are provided.
- **Fixture:** `candidate_revision_id = None`, `candidate_relation_edges = (("rel_a", "rel_b"),)`.
- **Assertion:** Raises `CorpusSeparationError(code="CORPUS_SEPARATION_DECLARATION_INVALID")`.

#### Test 19: `test_fail_closed_tampered_attestation_record`
- **Objective:** Re-verification detects tampering in saved `corpus-separation.json`.
- **Fixture:** Load valid attestation, mutate `"candidate_source_sha256": "9" * 64`, verify digest seal.
- **Assertion:** Raises `CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH`.

#### Test 20: `test_fail_closed_invalid_declaration_fields`
- **Objective:** Parametrized test rejecting declarations with:
  - `corpus_role = "GATE0_DEV"` (wrong role)
  - `corpus_id = ""` (blank)
  - `excluded_corpus_ids = ["gate0-eval"]` (missing `gate0-dev`)
- **Assertion:** Raises `CORPUS_SEPARATION_DECLARATION_INVALID`.

#### Test 21: `test_fail_closed_unbound_held_out_label_version`
- **Objective:** Refuse execution if Gate-0 includes a held-out label version not covered by pilot declaration.
- **Fixture:** `gate0.held_out_label_versions = {"lbl_v1_digest", "lbl_v2_digest"}`, declaration only lists `["lbl_v1_digest"]`.
- **Assertion:** Raises `CORPUS_SEPARATION_LABEL_VERSION_UNBOUND`.

---

### Category 5: Determinism & Provenance Tests

#### Test 22: `test_attestation_digest_canonical_determinism`
- **Objective:** Verify identical inputs produce identical byte serialization and digest regardless of dictionary insertion order.
- **Fixture:** Generate attestation dict with randomized key ordering.
- **Assertion:** `canonical_bytes(attestation)` is identical across 100 iterations.

#### Test 23: `test_pilot_report_binds_separation_digest`
- **Objective:** Verify `src/vip_fvs/pilot_report.py` records `corpus_separation_attestation_digest` without schema breakage.
- **Assertion:** `report["source_identity"]["corpus_separation_attestation_digest"]` equals sealed attestation digest.

---

### Category 6: Judgment & Filesystem Isolation Tests

#### Test 24: `test_gate3_decisions_rejected_by_gate0_gold_builder`
- **Objective:** Verify that Gate-3 reviewer decisions (`ACCEPT`/`REJECT`/`MODIFY`) cannot be parsed by Gate-0 gold event builders (`gate0.labels`).
- **Fixture:** Pass a Gate-3 decision payload into `gate0.labels.build_gold_events`.
- **Assertion:** Raises `ValueError` / schema rejection.

#### Test 25: `test_gate3_pilot_refuses_gate0_output_paths`
- **Objective:** Refuse pilot configuration pointing `output_root` to `data/gate0/` or `labels/gate0/`.
- **Fixture:** Set `output_root = Path("data/gate0/pilot_run")`.
- **Assertion:** Raises `CorpusSeparationError(code="CORPUS_SEPARATION_OUTPUT_PATH_INVALID")`.

---

### Category 7: Execution Safety & Mock-Free Isolation Tests

#### Test 26: `test_safety_zero_source_read_on_refusal`
- **Objective:** Verify zero byte reads on source media when refusal occurs.
- **Fixture:** Mock/spy on `open` and `Path.read_bytes`. Trigger collision.
- **Assertion:** Spy call count == 0.

#### Test 27: `test_safety_zero_model_and_zero_ffmpeg_on_refusal`
- **Objective:** Guarantee no model weights, Torch/ONNX models, or FFmpeg processes are spawned upon refusal.
- **Fixture:** Mock/spy on `subprocess.run` and model loader.
- **Assertion:** Call counts == 0.

#### Test 28: `test_safety_zero_source_read_model_ffmpeg_on_acceptance`
- **Objective:** Verify that successful ACCEPTANCE also executes 0 source reads, 0 model loads, and 0 FFmpeg calls.
- **Fixture:** Spies on `Path.read_bytes`, `build_local_semantic_runtime`, and `subprocess.run` during successful acceptance check.
- **Assertion:** Source read count == 0, model call count == 0, FFmpeg call count == 0; sealed attestation written cleanly to `output_root`.

---

## 5. Implementation Roadmap (Post-Authorization)

When Owner adoption of items A-1..A-6 is committed:
1. Implement `tests/vip_fvs/unit/test_corpus_separation.py` with tests 1–25 (pure functions and filesystem isolation) — **Verify RED**.
2. Implement `src/vip_fvs/corpus_separation.py` — **Verify GREEN**.
3. Implement bounded hook sites in `coordinator.py`, `cli.py`, `pilot_report.py` and tests 26–28 (execution safety spies) — **Verify GREEN**.
4. Run full VIP-FVS and Gate-0 unit test suites to guarantee zero regression.
