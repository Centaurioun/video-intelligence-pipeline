# G3.2.1 Status Summary: Cross-Gate Pilot Separation & Architecture Synthesis

**Document ID:** `docs/agent-runs/2026-10-27-teamwork-g3-321/04-g3-2-1-status-summary.md`  
**Goal Reference:** G3.2.1 — Cross-Gate Corpus Separation (Iteration 2 Remediation)  
**Base Commit:** Canonical `main` (`e98660b32078ac163b7b74655651bc55ad8315d3`)  
**Status Classification:** **`CONTRACT_BLOCKED`**  
**Delivery Branch:** `teamwork/g3-321-corpus-separation-20261027`  
**Draft PR:** Targeting `main` (PR #231)  

---

## 1. Status Determination: `CONTRACT_BLOCKED`

Goal G3.2.1 in the repository Four-Gate Product Completion WBS (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:283-289`) comprises two subitems:
1. **Subitem 1 (Pilot Specification):** `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md` (310 lines) — Status: `SPECIFIED_NOT_OBSERVED`.
2. **Subitem 2 (Corpus Separation):** "Separate Gate-3 pilot media/judgments from Gate-0 held-out label evidence" — Status: `CONTRACT_BLOCKED`.

### Why `CONTRACT_BLOCKED`?
- **No Approved Contract Exists:** As determined by Lane B in `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/03-corpus-separation-decision.md`, existing contracts (`GATE_0_EXPERIMENT_CONTRACT.md`, `CANONICAL_CONTRACTS.md`, `ASTRA_DECISION_REGISTER.md`) define only intra-Gate-0 split leakage or identity primitives. None defines an executable cross-gate separation check or a Gate-3 pilot interface.
- **Decision Outcome (b):** The decision memo formally resolved Outcome (b): *"no approved contract defines an executable cross-gate separation check. Bounded interface/design proposal below. No code change is authorized by an existing approved contract."*
- **No Implementation Write Grant:** Neither `src/gate3/` nor `src/vip_fvs/` currently has an active write grant or Owner decision adopting items A-1 through A-6.
- **Integrity Compliance:** Under Requirement R2, mutating source code or tests without an approved contract would violate repository governance and fail forensic review. Therefore, this goal is delivered as a decision-ready contract packet rather than an unauthorized source code change.

---

## 2. Iteration 2 Remediation & Hardened Architecture

In Iteration 1, Challenger 1 issued a `REQUEST_CHANGES` review identifying 7 boundary vulnerabilities. In Iteration 2, the contract packet and synthetic specification were systematically hardened to remediate all findings:

1. **Reconciled Parameter Typing:** Updated `require_corpus_separation` signature to `candidate_relation_edges: Iterable[tuple[str, str]] = ()` with backwards compatibility for string `candidate_relation_ids` via bipartite hyperedge mapping.
2. **Safe Transcode Claim Edge Transformation:** Transcode claim dictionaries in `declaration["transcode_equivalence_claims"]` are filtered by `candidate_source_sha256` and mapped to 2-tuple edges `(candidate_revision_id, claim["gate0_revision_id"])` without raw dictionary key unpacking.
3. **Complete Dynamic Node Universe:** Expanded the node universe in union-find to include all edge endpoints (`all_nodes = set(gate0.revision_ids) | ({candidate_revision_id} if candidate_revision_id else set()) | {n for edge in all_edges for n in edge}`), eliminating raw `ValueError: relation references unknown revision` on multi-hop intermediate nodes.
4. **Bifurcated `candidate_revision_id is None` Handling:** If `candidate_revision_id is None` and relation edges or transcode claims are supplied, the verifier fails closed with `CORPUS_SEPARATION_DECLARATION_INVALID`. If no relation edges or claims are supplied, union-find is safely bypassed without adding `None` to the node universe (preventing `TypeError: '<' not supported between instances of 'str' and 'NoneType'`).
5. **Hardened `Gate0CorpusDigestSet` Invariants:** Non-empty checks are enforced on `source_sha256` and `revision_ids` in `Gate0CorpusDigestSet.__post_init__`, raising `CORPUS_SEPARATION_DECLARATION_INVALID` to prevent empty baseline sets from bypassing collision checks.
6. **Harmonized 7 Refusal Codes Hierarchy:** Added `CORPUS_SEPARATION_OUTPUT_PATH_INVALID` (Refusal Code 2) to enforce strict filesystem isolation between Gate-3 pilot outputs and Gate-0 data/labels directories.
7. **Expanded 28-Test Synthetic Matrix:** Expanded synthetic test coverage from 20 to 28 discrete tests, covering cyclic graphs, unregistered intermediate multi-hops, locator independence, safe anonymous revision handling, empty baseline rejection, and zero-overhead execution safety on successful acceptance.

---

## 3. Existing Capabilities Reused

Rather than inventing a new global database, a complex microservice, or altering frozen Gate-0 schemas, the proposed architecture reuses five battle-tested primitives already on canonical `main`:

1. **Decoupled Identity Representation (`src/vip_fvs/source_adapter.py`):**
   - Strictly decouples immutable byte digests (`source_sha256`) from logical editorial handles (`revision_id`) and opaque locators (`content_id`).
2. **Deterministic Manifest Packaging (`src/vip_fvs/source_adapter.py`):**
   - Reuses `MultiSourceManifest`, which provides canonically sorted entries, pre-calculated `manifest_digest` (64-hex SHA-256), and anti-aliasing destination safeguards.
3. **Transitive Relational Grouping (`src/gate0/split.py`):**
   - Reuses `gate0.split.relation_components` via read-only import. Its union-find engine transitively clusters exact-byte, transformed, partial-copy, same-session, and declared transcode relations across revisions.
4. **Fail-Closed Execution Discipline (`src/vip_fvs/pilot_authorization.py`):**
   - Follows the non-content metadata first, content byte hashing last execution order, guaranteeing zero media bytes read and zero models loaded on failure.
5. **Private Digest-Bound Custody (`src/vip_fvs/source_snapshot.py`):**
   - Interlocks with `SourceSnapshotStore.capture`, ensuring snapshots are captured strictly after separation checks pass.

---

## 4. Exact Remaining Gap

The remaining gap between canonical `main` and fully operational cross-gate separation is purely an **authorization and implementation sequence**:

1. **Owner Adoption of Decision Items A-1..A-6:**
   - Formal approval of `src/vip_fvs/corpus_separation.py` and `tests/vip_fvs/unit/test_corpus_separation.py`.
   - Designation of `MultiSourceManifest` as the authoritative Gate-0 digest set.
   - Adoption of fail-closed posture for real pilot runs.
   - Formal acceptance of residual risk G-1 (transcodes) as `NOT_OBSERVED`.
2. **Implementation of Pure Module & Unit Tests:**
   - Implement `src/vip_fvs/corpus_separation.py` and the 28-test synthetic test matrix specified in `02-synthetic-test-specification.md`.
3. **Integration of Bounded Seams:**
   - Hook into `coordinator.py:93-108` and `cli.py:718-744` before snapshot capture, and record attestation digests in `pilot_report.py:93`.

---

## 5. Dependency-Safe Next Steps

| Step | Action | Owning Role | Safety Constraint |
|---|---|---|---|
| **Next 1** | **Owner Adoption Decision** | Repository Owner | Commit an adopted decision record adopting items A-1..A-6. |
| **Next 2** | **Issue Implementation Write Grant** | Root Orchestrator | Grant exclusive write authority for `src/vip_fvs/corpus_separation.py` and `tests/vip_fvs/unit/test_corpus_separation.py`. |
| **Next 3** | **Execute TDD Implementation** | Gate-3 Implementer | Write synthetic tests 1–25 (verify RED), implement module (verify GREEN), hook coordinator/cli (verify GREEN), and verify safety tests 26–28. Zero Gate-0 file edits. |
| **Next 4** | **Unblock G3.2.1 WBS Item** | Orchestrator | Update WBS line 289 from `[ ]` to `[x]` with reference to test receipt and attestation artifact. |
| **Next 5** | **Advance Toward G3.2 Pilot Execution** | Gate-3 Lead | With corpus separation unblocked, proceed to authorized pilot preparation once authentic editor media is authorized. |

---

## 6. Artifact Directory Manifest

All artifacts for this delivery are colocated under `docs/agent-runs/2026-10-27-teamwork-g3-321/`:

- `01-corpus-separation-contract-packet.md`: Complete Owner decision packet (A-1..A-6), hardened interfaces, 7 refusal codes, complete dynamic node universe, transcode claim transformations, and artifact schemas.
- `02-synthetic-test-specification.md`: Full 28-test synthetic matrix across 7 categories ready for immediate TDD execution upon unblocking.
- `03-reference-baseline-receipt.md`: Verbatim execution receipt for the 5 reference test suites (92 passed in 0.24s) on canonical main.
- `04-g3-2-1-status-summary.md`: This executive synthesis, Iteration 2 remediation summary, and dependency-safe transition plan.

