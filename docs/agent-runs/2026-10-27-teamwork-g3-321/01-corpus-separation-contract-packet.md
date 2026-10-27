# G3.2.1 Cross-Gate Corpus Separation: Decision-Ready Owner Contract-Authorization Packet

**Document ID:** `docs/agent-runs/2026-10-27-teamwork-g3-321/01-corpus-separation-contract-packet.md`  
**Goal Reference:** G3.2.1 — Bounded Real V1 Editorial Pilot: Pilot Specification and Corpus Separation  
**Base Commit:** Canonical `main` (`e98660b32078ac163b7b74655651bc55ad8315d3`)  
**Status:** `CONTRACT_BLOCKED` (Decision-Ready Proposal Awaiting Owner Authorization)  
**Governing Authority:** `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/03-corpus-separation-decision.md`  

---

## 1. Executive Summary & Context

Goal G3.2.1 of the repository Work Breakdown Structure (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:283-289`) comprises two subitems:
1. **Subitem 1 (Pilot Specification):** Choose bounded local V1 source/scenarios and required reviewer decision artifacts (`docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md`, 310 lines) — **Status: `SPECIFIED_NOT_OBSERVED`**.
2. **Subitem 2 (Corpus Separation):** Separate Gate-3 pilot media and human judgments from Gate-0 held-out evaluation sources and label evidence — **Status: `CONTRACT_BLOCKED`**.

In `docs/agent-runs/2026-10-25-g3-dual-temporal-authority/03-corpus-separation-decision.md`, Lane B evaluated existing contracts and conclusively determined:
> **Outcome (b): No approved contract defines an executable cross-gate separation check. Bounded interface/design proposal below. No code change is authorized by an existing approved contract.**

Neither `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` (which governs only internal Gate-0 development vs. evaluation splits), `docs/architecture/CANONICAL_CONTRACTS.md` (which defines identity primitives), nor `src/gate3/AGENTS.md` authorizes an autonomous cross-gate separation implementation. Per `AGENTS.md` Rule 14, architectural changes outside the narrow Gate-0 v1.1.1 erratum require explicit Owner approval.

This packet provides the **decision-ready Owner authorization items (A-1 through A-6)**, complete Python interface definitions, 7 fail-closed refusal codes, bounded hook sites, and safety invariants needed to unblock G3.2.1 implementation upon Owner adoption.

---

## 2. Owner Decision Items (A-1 through A-6)

To authorize implementation of G3.2.1 corpus separation without introducing a new global database or altering frozen schemas, the Owner must adopt the following six discrete decisions:

| Item | Decision Scope | Recommendation | Technical Rationale |
|---|---|---|---|
| **A-1** | **Approve New Module and Test Paths**<br>Approve creation of `src/vip_fvs/corpus_separation.py` and `tests/vip_fvs/unit/test_corpus_separation.py`. | **APPROVE** | Scoped strictly to `src/vip_fvs/`. Zero schema modifications, zero changes to frozen Gate-0 cores, and sealed attestation artifact is written solely under the existing authorized `<output_root>/corpus-separation.json`. |
| **A-2** | **Designate Authoritative Gate-0 Digest-Set Source**<br>Choose between persisted `MultiSourceManifest` (`src/vip_fvs/source_adapter.py:240`) vs `InventoryPayload` (`src/gate0/inventory.py:75`). | **APPROVE `MultiSourceManifest`** | `MultiSourceManifest` already computes and seals `manifest_digest` (64-hex SHA-256), enforces canonical lexicographical sorting, and prevents duplicate locators/revisions without requiring runtime re-inventorying. |
| **A-3** | **Fix Corpus ID Literals and Label Version Exclusions**<br>Fix corpus ID literals `gate0-eval` and `gate0-dev`, and require `excluded_label_versions` matching held-out label-version digests. | **APPROVE** | Eliminates ambiguity in pilot declarations. Guarantees that any real pilot explicitly binds and excludes both Gate-0 evaluation and development corpora, as well as all active held-out label versions. |
| **A-4** | **Adopt Fail-Closed Posture on Missing Gate-0 Manifest**<br>Decide whether a REAL Gate-3 pilot run blocks (`CORPUS_SEPARATION_ATTESTATION_REQUIRED`) if no Gate-0 digest set exists. | **APPROVE (FAIL-CLOSED)** | A separation check that silently passes when baseline data is missing provides zero protection against contamination. Real pilot execution must refuse unless Gate-0 baseline evidence is supplied. Synthetic test paths remain permitted via `required_real=False`. |
| **A-5** | **Accept Residual Risk G-1 (Transcodes) as `NOT_OBSERVED`**<br>Accept that digest-set disjointness establishes byte inequality only, and require `transform_equivalence: "NOT_OBSERVED"` unless the Owner declares `transcode_equivalence_claims`. | **APPROVE** | Preserves integrity per `AGENTS.md` Rule 6 & 13. Perceptual hashing and transcode detection are unbuilt. Byte hashing cannot prove absence of re-encoded media; claiming separation would fabricate evidence. |
| **A-6** | **Maintain Existing Authorization Envelope Schemas**<br>Keep `_FIELDS` and `_PREPARE_FIELDS` unchanged in `src/vip_fvs/pilot_authorization.py`; carry corpus declaration in existing `purpose` field and sealed attestation file. | **APPROVE** | Avoids authorization envelope schema churn, prevents API breaks in `coordinator.py` and `cli.py`, and avoids requiring a new schema erratum. |

---

## 3. Proposed Python Interface Contracts

The implementation in `src/vip_fvs/corpus_separation.py` requires zero external dependencies, reusing standard library `dataclasses`, `json`, `pathlib`, `typing`, and existing internal primitives (`gate0.canonical_json`, `gate0.split.relation_components`, and `gate0.contracts.types`).

### 3.1 Constants and Exception Types

```python
SCHEMA_VERSION: str = "vip_fvs.corpus_separation.v1"
CORPUS_ROLE_GATE3_PILOT: str = "GATE3_PILOT"
REQUIRED_EXCLUDED_CORPUS_IDS: tuple[str, ...] = ("gate0-eval", "gate0-dev")
TRANSFORM_EQUIVALENCE_NOT_OBSERVED: str = "NOT_OBSERVED"
TRANSFORM_EQUIVALENCE_NOT_OBSERVED_REASON: str = (
    "digest-set disjointness establishes byte inequality only; "
    "no transcode/content-equivalence observation is performed"
)
JUDGMENT_SEPARATION_DECLARED_ONLY: str = "declared_exclusion_only"
JUDGMENT_SEPARATION_NOT_OBSERVED: str = "NOT_OBSERVED"

class CorpusSeparationError(ValueError):
    """Raised when corpus separation verification fails or is refused."""
    def __init__(self, message: str, *, code: str):
        super().__init__(f"[{code}] {message}")
        self.code = code
```

### 3.2 `Gate0CorpusDigestSet` Dataclass

```python
@dataclass(frozen=True)
class Gate0CorpusDigestSet:
    """Immutable, digest-bound representation of Gate-0 media assets and relations."""
    corpus_id: str
    manifest_digest: str
    source_sha256: frozenset[str]
    revision_ids: frozenset[str]
    relation_edges: tuple[tuple[str, str], ...]
    held_out_label_versions: frozenset[str]

    def __post_init__(self) -> None:
        if not self.corpus_id or not self.corpus_id.strip():
            raise CorpusSeparationError(
                "corpus_id must be non-empty",
                code="CORPUS_SEPARATION_DECLARATION_INVALID",
            )
        if not re.fullmatch(r"[0-9a-f]{64}", self.manifest_digest):
            raise CorpusSeparationError(
                "manifest_digest must be a 64-character lowercase hex string",
                code="CORPUS_SEPARATION_DECLARATION_INVALID",
            )
        if not self.source_sha256:
            raise CorpusSeparationError(
                "source_sha256 must be non-empty",
                code="CORPUS_SEPARATION_DECLARATION_INVALID",
            )
        for h in self.source_sha256:
            if not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h):
                raise CorpusSeparationError(
                    f"source_sha256 entry '{h}' must be a 64-character lowercase hex string",
                    code="CORPUS_SEPARATION_DECLARATION_INVALID",
                )
        if not self.revision_ids:
            raise CorpusSeparationError(
                "revision_ids must be non-empty",
                code="CORPUS_SEPARATION_DECLARATION_INVALID",
            )
        for r in self.revision_ids:
            if not isinstance(r, str) or not r.strip():
                raise CorpusSeparationError(
                    "revision_ids entries must be non-empty strings",
                    code="CORPUS_SEPARATION_DECLARATION_INVALID",
                )
        for edge in self.relation_edges:
            if not isinstance(edge, tuple) or len(edge) != 2 or not edge[0] or not edge[1]:
                raise CorpusSeparationError(
                    f"relation_edge '{edge}' must be a 2-tuple of non-empty strings",
                    code="CORPUS_SEPARATION_DECLARATION_INVALID",
                )
```

### 3.3 Factory Function: `build_gate0_corpus_digest_set`

```python
def build_gate0_corpus_digest_set(
    *,
    corpus_id: str,
    manifest: MultiSourceManifest,
    relation_edges: Iterable[tuple[str, str]] = (),
    held_out_label_versions: Iterable[str] = (),
) -> Gate0CorpusDigestSet:
    """Materializes a Gate0CorpusDigestSet from a validated MultiSourceManifest.
    
    Verifies that the manifest's entries and digests are non-empty and well-formed.
    Extracts all source_sha256 hashes and revision_ids without modifying manifest state.
    """
```

### 3.4 Core Verifier: `require_corpus_separation`

```python
def require_corpus_separation(
    *,
    candidate_source_sha256: str,
    candidate_revision_id: str | None,
    candidate_relation_edges: Iterable[tuple[str, str]] = (),
    candidate_relation_ids: Iterable[str] = (),
    gate0: Gate0CorpusDigestSet | None,
    declaration: Mapping[str, Any],
    required_real: bool = True,
    output_root: Path | None = None,
    checked_at: str = "2026-10-27T12:00:00Z",
) -> dict[str, Any]:
    """Verifies disjointness of a Gate-3 pilot candidate against Gate-0 held-out corpora.
    
    Executes fail-closed validation ordering across 7 discrete checks:
      1. Baseline existence check (fail closed if required_real and gate0 is None)
      2. Output path containment check (fail closed if output_root inside Gate-0 data/labels)
      3. Declaration schema and exclusion fields check (and anonymous relation guard)
      4. Held-out label version coverage check
      5. Exact byte SHA-256 intersection check
      6. Transitive relational component intersection check (via gate0.split.relation_components)
      7. Re-verification attestation seal integrity check
    
    Returns the sealed attestation dictionary and optionally persists to <output_root>/corpus-separation.json.
    Raises CorpusSeparationError on any violation.
    """
```

---

## 4. Complete Fail-Closed Refusal Codes (7 Refusal Codes)

Verification strictly adheres to the established non-content-first, content-last discipline:

```
Step 1: Check Baseline Evidence (Real vs Synthetic)
  └─> [CORPUS_SEPARATION_ATTESTATION_REQUIRED]
Step 2: Check Output Root Containment (Filesystem Isolation)
  └─> [CORPUS_SEPARATION_OUTPUT_PATH_INVALID]
Step 3: Check Declaration Metadata, Excluded Corpora & Anonymous Relations
  └─> [CORPUS_SEPARATION_DECLARATION_INVALID]
Step 4: Check Held-Out Label Version Coverage
  └─> [CORPUS_SEPARATION_LABEL_VERSION_UNBOUND]
Step 5: Check Exact Content Byte Digest Equality
  └─> [CORPUS_SEPARATION_DIGEST_COLLISION]
Step 6: Check Relational Graph Components (Same-Session, Partial-Copy, Transcode)
  └─> [CORPUS_SEPARATION_GROUP_COLLISION]
Step 7: (Re-verification) Check Attestation Seal Integrity
  └─> [CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH]
```

### Refusal Code Specifications:

1. **`CORPUS_SEPARATION_ATTESTATION_REQUIRED`**
   - **Condition:** `required_real is True` and `gate0 is None`.
   - **Rationale:** A real pilot run cannot proceed without authoritative Gate-0 baseline evidence.
   - **Error Message:** `"Real Gate-3 pilot execution requires an authoritative Gate-0 corpus digest set."`

2. **`CORPUS_SEPARATION_OUTPUT_PATH_INVALID`**
   - **Condition:** `output_root` resolves to or inside Gate-0 data or label directories (`data/gate0/`, `labels/gate0/`).
   - **Rationale:** Strict filesystem isolation guarantees that Gate-3 pilot outputs can never overwrite, contaminate, or intermingle with Gate-0 ground truth data or label directories.
   - **Error Message:** `"output_root '{output_root}' violates Gate-0 isolation boundary: cannot write into Gate-0 data or label directories."`

3. **`CORPUS_SEPARATION_DECLARATION_INVALID`**
   - **Condition:** 
     - `declaration["corpus_role"] != "GATE3_PILOT"`
     - `declaration["corpus_id"]` is empty or whitespace
     - `{"gate0-eval", "gate0-dev"}` is not a subset of `declaration["excluded_corpus_ids"]`
     - `candidate_revision_id is None` and caller/declaration provides non-empty `candidate_relation_edges`, `candidate_relation_ids`, or `transcode_equivalence_claims`
     - `Gate0CorpusDigestSet` initialized with empty `source_sha256`, empty `revision_ids`, or malformed strings/digests
   - **Rationale:** Pilot runs must explicitly declare their role and formally exclude Gate-0 evaluation and development corpora. Furthermore, anonymous candidates (`candidate_revision_id is None`) cannot anchor relation edges or equivalence claims; attempting to do so must fail closed. When `candidate_revision_id is None` and no relation edges/claims are provided, union-find is safely bypassed without adding `None` to the node universe (preventing `TypeError`).
   - **Error Message:** `"Pilot declaration invalid: corpus_role must be GATE3_PILOT and excluded_corpus_ids must include gate0-eval and gate0-dev."` or `"candidate_revision_id is required when relation edges or claims are supplied."`

4. **`CORPUS_SEPARATION_LABEL_VERSION_UNBOUND`**
   - **Condition:** Any version hash in `gate0.held_out_label_versions` is missing from `declaration["excluded_label_versions"]`.
   - **Rationale:** Prevents unverified judgment separation. All active held-out label versions must be explicitly bound.
   - **Error Message:** `"Held-out label version '{version}' is not covered by declaration excluded_label_versions."`

5. **`CORPUS_SEPARATION_DIGEST_COLLISION`**
   - **Condition:** `candidate_source_sha256 in gate0.source_sha256`.
   - **Rationale:** Absolute prohibition on byte reuse between Gate-3 pilot and Gate-0 evaluation/dev sources.
   - **Error Message:** `"Candidate source SHA-256 '{candidate_source_sha256}' collides with Gate-0 corpus."`

6. **`CORPUS_SEPARATION_GROUP_COLLISION`**
   - **Condition:** The transitive component of `candidate_revision_id` intersects any Gate-0 revision in `gate0.revision_ids`.
   - **Graph Construction & Mechanics:**
     - **Transcode Claims Transformation:** For each claim in `declaration.get("transcode_equivalence_claims", [])`, verify required keys and filter to claims where `claim.get("candidate_sha256") == candidate_source_sha256`. Transform matching claims into edge tuples: `(candidate_revision_id, str(claim["gate0_revision_id"]))`.
     - **Bipartite Mapping:** If `candidate_relation_ids` are supplied with string IDs, expand into bipartite edges: `(candidate_revision_id, str(rel_id))`.
     - **Unified Edge Set:** Combine all edges: `all_edges = tuple(candidate_relation_edges) + tuple(bipartite_edges) + tuple(gate0.relation_edges) + tuple(transcode_edges)`.
     - **Complete Dynamic Node Universe:** Construct the full node universe including all Gate-0 revisions, candidate revision (if non-None), and all intermediate edge endpoints:
       ```python
       all_nodes = (
           set(gate0.revision_ids)
           | ({candidate_revision_id} if candidate_revision_id else set())
           | {n for edge in all_edges for n in edge}
       )
       ```
     - **Component Evaluation:** Run `relation_components(all_nodes, all_edges)` (reusing `src/gate0/split.py`). Because all edge endpoints are in `all_nodes`, intermediate nodes never trigger `ValueError("relation references unknown revision")`, and `None` is never in `all_nodes` avoiding `TypeError`.
     - **Collision Detection:** Locate `candidate_revision_id`'s component. If `set(candidate_component) & set(gate0.revision_ids)` is non-empty, raise `CORPUS_SEPARATION_GROUP_COLLISION`.
   - **Rationale:** Prevents same-session, partial-copy, transformed, multi-hop transitive, or declared-transcode leakage.
   - **Error Message:** `"Candidate revision '{candidate_revision_id}' belongs to relational component connected to Gate-0 revision(s): {colliding_revisions}."`

7. **`CORPUS_SEPARATION_ATTESTATION_DIGEST_MISMATCH`**
   - **Condition:** On re-verifying a persisted `corpus-separation.json`, re-hashing the canonical JSON of the body (excluding `no_reuse_attestation_digest`) does not match the stored `no_reuse_attestation_digest`.
   - **Rationale:** Detects tampering, bit rot, or corruption in saved attestation artifacts.
   - **Error Message:** `"Corpus separation attestation digest mismatch: recorded '{stored}', calculated '{computed}'."`

---

## 5. Evidence Artifact Shape: `<output_root>/corpus-separation.json`

The attestation is saved as a single canonical JSON file (`sort_keys=True, separators=(',', ':')`) with a closed key schema:

```json
{
  "schema_version": "vip_fvs.corpus_separation.v1",
  "corpus_id": "gate3-pilot-owner-v1",
  "corpus_role": "GATE3_PILOT",
  "excluded_corpus_ids": [
    "gate0-dev",
    "gate0-eval"
  ],
  "excluded_label_versions": [
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
  ],
  "gate0_corpus_id": "gate0-eval+gate0-dev",
  "gate0_manifest_digest": "4a5b6c7d8e9f00112233445566778899aabbccddeeff00112233445566778899",
  "gate0_source_sha256_count": 42,
  "gate0_revision_count": 42,
  "candidate_source_sha256": "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
  "candidate_revision_id": "rev_pilot_001",
  "digest_intersection": [],
  "group_intersection": [],
  "transform_equivalence": "NOT_OBSERVED",
  "transform_equivalence_not_observed_reason": "digest-set disjointness establishes byte inequality only; no transcode/content-equivalence observation is performed",
  "judgment_separation_basis": "declared_exclusion_only",
  "checked_at": "2026-10-27T12:00:00Z",
  "no_reuse_attestation_digest": "789abc0123456789abcdef0123456789abcdef0123456789abcdef0123456789"
}
```

The self-digest `no_reuse_attestation_digest` seals all other fields, matching the pattern in `src/vip_fvs/source_snapshot.py` and `src/gate0/canonical_json.py`.

---

## 6. Owned Files and Bounded Hook Sites

### 6.1 Owned Files (Exclusive Write Grants Required)
- `src/vip_fvs/corpus_separation.py` (New implementation module)
- `tests/vip_fvs/unit/test_corpus_separation.py` (New synthetic test suite)

### 6.2 Bounded Hook Sites (Read-Only Seams)
1. **`src/vip_fvs/coordinator.py:93-108`**
   - Inside `require_index_local_authorization`, immediately after `require_pilot_authorization(...)`.
   - Runs **before** `SourceSnapshotStore.capture` (`coordinator.py:151-156` / `623-626`). If separation fails, snapshot capture never occurs.
2. **`src/vip_fvs/cli.py:718-744`**
   - In CLI prepare command, immediately after `require_prepare_authorization(...)` and before `snapshot_store.capture(...)`.
3. **`src/vip_fvs/pilot_report.py:93-110`**
   - In `build_pilot_report`, records `corpus_separation_attestation_digest` under `source_identity` and reflects `"NOT_OBSERVED"` status for transform equivalence.

---

## 7. Safety Invariants & Execution Boundaries

1. **Fail-Closed by Default:** Any missing baseline, malformed declaration, unbound label version, byte collision, or group collision raises `CorpusSeparationError` and halts execution.
2. **Zero Mutation of Gate-0 Frozen Artifacts:** Zero edits to `src/gate0/**`, `tests/gate0/**`, manifests, split records, or gold event catalogs. Gate-0 primitives (`relation_components`) are imported read-only.
3. **Zero Protected Media Access:** The check is purely set-arithmetic over hex SHA-256 digests and logical revision strings. Zero media bytes are decoded, zero models loaded, zero FFmpeg commands spawned, and zero network calls made.
4. **Deterministic Canonical Provenance:** All JSON serialization uses sorted keys and no whitespace (`canonical_bytes`). Provenance explicitly records `transform_equivalence: "NOT_OBSERVED"` and `judgment_separation_basis: "declared_exclusion_only"`, preventing false claims of semantic verification.
5. **No Media Deletion or Alteration:** Per `AGENTS.md` Rule 8, collision refusal halts the pilot workflow; it never deletes, renames, demotes, or skips media files.
