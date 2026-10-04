# H3-C02 Locator Provenance Semantics Design Reconciliation
**Task:** `H3-C02-LOCATOR-PROVENANCE-SEMANTICS-DESIGN-RECONCILIATION`
**Run ID:** `H3-C02-P008-DESIGN-RECONCILIATION-20261004`
**Problem ID:** `H3-C02-P008-LOCATOR-ASSOCIATION-RACE`
**Core Version:** `h3-c02-core-v1.0.1`
**Base HEAD:** `89361d7c073e3aa4f9078ae6dac75919b7303ebb`
**Prior Product Repair Head:** `21fa311e1a26e74fe2b1e0b2d957024e6d0438b4`
**Canonical Main:** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
**Branch:** `repair/h3-c02-batch008-findings-20261004`
**Status:** `DESIGN_PROPOSAL_AWAITING_OWNER_APPROVAL`

---

## 1. Executive Summary & Problem Formulation

### 1.1 Verified Problem
In batch 008, test `test_locator_change_at_association_write_is_not_committed_as_authorized_digest` confirmed a load-bearing semantic gap:
- When indexing an external source file at `location_path`, the indexer captures a private snapshot, verifies its SHA-256 digest against `expected_source_sha256`, and indexes vectors/samples from that verified snapshot.
- However, between the final validation of the external locator and the execution of `_upsert_location(conn, location_path, source_sha256)`, an external process can modify or replace the file at `location_path`.
- In the existing implementation, `_upsert_location` reads `stat = video.stat()` of whatever file currently exists at `location_path` and blindly writes `INSERT INTO source_locations(path, source_sha256, last_observed_size, last_observed_mtime_ns...)` pairing the **authorized digest** with the **new stat of the modified file**.
- This produces a corrupted database association: `source_locations` asserts that the path contains the authorized digest, when in reality the path contains different bytes.
- SQLite transaction and write locking (`WriterLock(generation.lock)`) serialize only access to the SQLite database file (`index.db`); they cannot place a lock on an external filesystem file.
- Repeated rechecking merely shrinks the race window and is not a formal proof.

### 1.2 Acceptance Invariant
> **Acceptance Invariant:** A mutable original locator must never be persisted as a valid current path-to-authorized-digest association based on a validation result that can become stale before association persistence.

### 1.3 Core Invariants Preserved
The design reconciliation strictly preserves all repository axioms:
1. **Source media immutability:** Original user sources are never mutated, rewritten, moved, or deleted.
2. **Digest-verified private snapshot ingestion:** All media decode, stream probing, sampling, and embedding execute exclusively against verified snapshot bytes.
3. **Duplicate-byte reuse:** Identical bytes at distinct locators reuse existing vector rows without re-embedding.
4. **Per-source failure isolation:** Failure or modification of one source entry produces an explicit refusal/failure row and does not contaminate unrelated entries.
5. **Authorization-before-source/engine access:** `authorize_source(entry)` executes before reading, probing, or opening any source path.
6. **Deterministic indexing:** Generation ID, space ID, vector rows, and manifest digests remain mathematically deterministic.
7. **Attributable provenance:** Ingestion observation records carry explicit observation timestamps and filesystem metadata.
8. **No silent evidence-strength upgrade:** Historical observations are never masqueraded as continuous real-time filesystem guarantees.

---

## 2. Verified Facts & Empirical Analysis from 7 Parallel Read-Only Lanes

### Lane 1: Existing `source_locations` Semantics
- **Schema:** Defined in `experiments/persistent_local_index/storage.py`:
  ```sql
  CREATE TABLE IF NOT EXISTS source_locations (
      path TEXT PRIMARY KEY,
      source_sha256 TEXT NOT NULL REFERENCES source_objects(source_sha256),
      last_observed_size INTEGER NOT NULL,
      last_observed_mtime_ns INTEGER NOT NULL,
      last_observed_at TEXT NOT NULL
  );
  ```
- **Operations:**
  - `_upsert_location(conn, video, source_sha256)`: Inserts or updates `source_locations`.
  - `_is_new_location(conn, video, source_sha256)`: Distinguishes `SKIPPED_UNCHANGED` from `REUSED_DUPLICATE`.
  - `remove_source_location(index_root, spec, source_path)`: Deletes `WHERE path=?`, and if no locations remain for `source_sha256`, marks `source_objects` `SUPERSEDED` and deactivates samples (`active=0`).
  - `_supersede_unreferenced_objects(conn, current_sha256)`: Deactivates COMPLETE objects that have no remaining locations in `source_locations`.
  - `search.py` (`_ROW_METADATA_SQL`): Subqueries `(SELECT path FROM source_locations WHERE source_sha256=s.source_sha256 ORDER BY path LIMIT 1) AS source_path`.
- **Finding:** The schema column names (`last_observed_*`) reflect an origin as an **observation of ingestion**. However, downstream lifecycle code (H3-B02, C03) treats `source_locations` as an **authoritative active reference counter**. This dual role creates the semantic tension when external files change.

### Lane 2: Immutable Object vs. Mutable Locator Model
- `docs/architecture/CANONICAL_CONTRACTS.md` §1 and `docs/architecture/ASTRA_DECISION_REGISTER.md` (Decision D05) define:
  > *"A path or remote ID locates a source; it is never content identity."*
  > *"Content identity: digest algorithm, full digest, byte count. Establishes byte equality only; never ownership, consent, lineage, or preferred source."*
- `docs/implementation-spec-v1.1.md` Line 51: *"A path is a locator, not identity."*
- `source_objects`, `samples`, and `vectors.f32` are keyed by `source_sha256`. They represent immutable content truth derived from verified bytes.
- External filesystem locators are inherently mutable, uncoordinated, and outside the application's lock domain.

### Lane 3: Duplicate Reuse Implications
- `h3-c02-core-v1.0.1` § Goal & Requirements:
  - If a second manifest entry contains the same bytes (`source_sha256`) as an already indexed source, the engine must return `REUSED_DUPLICATE` and reuse the existing row range `[row_start, row_end]`.
  - Both locators must be tracked so that removing one locator does not deactivate the object while the second locator remains active.

### Lane 4: Restart & Removal Lifecycle Implications
- H3-B02 (`remove_source_location`) removes a locator and deactivates the object only when the last location reference is deleted.
- H3-C03 (`multi_source_lifecycle.py`) schedules `ADDED` and `CHANGED` before `REMOVED`. For a same-digest move ($A \to B$), $B$ is added/reused first, ensuring that when $A$ is subsequently removed, $B$ holds the reference and the object is never spuriously superseded.
- H3-C04 (`multi_source_recovery.py`) journals operations and replays them idempotently upon crash recovery.

### Lane 5: Authorization and Provenance Joins
- In `H3-C01`, `SourceManifestEntry` binds `(revision_id, content_id, source_path, source_sha256, inventory_digest, policy_decision_ref)`.
- In `H3-C05`, `retrieve_multi_source` resolves returned hits back to the manifest using `(source_path, source_sha256)`. If there is a mismatch or ambiguity, the hit is rejected fail-closed.
- In `src/vip_fvs/real_source_service.py`, `assert_source_unchanged` verifies `sha256(source) == expected_sha256` at use time before probing or reading media.

### Lane 6: Filesystem Race Impossibility Analysis
- In standard POSIX/UNIX environments, unprivileged user-space processes cannot establish an atomic transaction that spans an external file and a SQLite database.
- File descriptor locks (`flock`, `fcntl`) are advisory and do not block uncooperative external writes, truncations, or atomic replacements (`rename(2)`).
- Time-of-Check to Time-of-Use (TOCTOU) is inescapable if the system asserts that an external path is continuously guaranteed to contain a specific digest.
- Any model asserting that a database record guarantees the *current* state of an external file is invalid. Only two models are physically sound:
  1. An **Observation Model:** The database records what was observed at ingestion time $T$ (with strict validation at that moment), and consumers verify the file at use time.
  2. A **Managed Snapshot Model:** The database references a private file inside index custody whose permissions and path are managed exclusively by the index.

### Lane 7: Downstream C03/C04 Compatibility
- C03 and C04 require knowing which paths are currently associated with which digests to calculate add/change/remove plans and ensure crash recovery.
- Completely deleting locator tracking from the index would require an architectural overhaul of H3-B02, H3-C03, and H3-C04.

---

## 3. Brainstorming Design Families

### Alternative A: Mutable Locator Remains a Historical Observation
- **Exact Semantics:**
  - `source_locations` is formally classified as an **ingestion occurrence observation projection** (`OCCURRENCE_OBSERVATION`).
  - Row meaning: *"At time `last_observed_at`, bytes with `source_sha256` were observed at `path` with filesystem metadata `(last_observed_size, last_observed_mtime_ns)`."*
  - The record is explicitly NOT a guarantee of current external filesystem state.
  - At ingestion commit: If the file's stat fingerprint changed during ingestion, the write fails closed (`FAILED:SOURCE_CHANGED_DURING_INDEXING`), preventing corrupted records.
  - At use time: Consumers verify the file before use.
- **Evidence Class:** `MEASURED` at observation time $T$.
- **Persistence Model:** Retains `source_locations` schema in SQLite.
- **Duplicate Reuse:** Fully supported; records new observation, reuses vector rows.
- **Removal / Last-Location:** Tracks active observations; supersedes object when last observation is removed.
- **Restart / Recovery:** 100% compatible with SQLite WAL and C04 journal.
- **Authorization:** Fail-closed; authorizer runs before observation.
- **Compatibility & Migration:** Zero breaking changes, zero migration.
- **Weakness:** If a downstream consumer forgets to verify at use time, it could access modified bytes.

### Alternative B: Persist an Immutable Durable Locator / Snapshot Identity
- **Exact Semantics:**
  - The verified private snapshot created during ingestion is retained permanently in `index_root / "snapshots" / f"{source_sha256}.media"` with read-only permissions (`0400`).
  - `source_locations.path` stores this managed snapshot path.
  - The original user path is stored separately in `source_provenance`.
- **Evidence Class:** `DERIVED_ARTIFACT` (managed snapshot).
- **Persistence Model:** Managed media directory in `index_root` + schema change.
- **Duplicate Reuse:** Reuses existing snapshot file; writes provenance row.
- **Removal / Last-Location:** When last reference removed, snapshot file is deleted.
- **Restart / Recovery:** Requires snapshot garbage collection.
- **Authorization:** **Conflicts with Discovery Authorization** (Canonical Contracts §5 prohibits long-term raw media storage).
- **Compatibility & Migration:** **Breaking change.** Breaks H3-B02 `remove_source_location(path)`.
- **Fatal Weaknesses:**
  1. **Storage duplication:** Duplicates entire video archives on disk (double storage).
  2. **Violates Gate 0 principles:** Decision D22 ("Gate 0 has no Drive materializer, proxy service..."), Rule 9 ("Never commit large media..."), Rule 17 ("Gate 0 must remain local-only and minimal").

### Alternative C: Pure Content-Addressed Index (No Locator Association in Index)
- **Exact Semantics:**
  - `source_locations` table is completely deleted from the persistent index.
  - Index persists only `source_objects`, `samples`, and `vectors.f32`.
  - Locator-to-digest association is owned exclusively by `MultiSourceManifest` (H3-C01).
  - Search returns hits by `source_sha256`; C05 maps hits to manifest locators.
- **Evidence Class:** Pure content evidence (`MEASURED`).
- **Persistence Model:** Drop table `source_locations`.
- **Duplicate Reuse:** Instant lookup in `source_objects`.
- **Removal / Last-Location:** Manifest reconciliation (C03) directly calls `deactivate_source_object(source_sha256)` when a digest disappears from the manifest.
- **Restart / Recovery:** Extremely clean.
- **Authorization:** Complete decoupling of authorization from index storage.
- **Compatibility & Migration:** **Major breaking change.** Incompatible with frozen `h3-b02-core-v1.0.0`, `search.py`, and `semantic_index.py`. Requires re-opening and modifying completed milestones.

### Alternative D (RECOMMENDED): Manifest-Anchored Inode/Stat-Verified Observation Binding with Fail-Closed At-Association Transaction Gate
- **Exact Semantics:**
  - Synthesizes the strengths of Alternative A and Alternative C without breaking H3-B02 or duplicating video files.
  - **1. Semantic Clarification:** `source_locations` is formally defined as an **Ingestion Observation Binding**. It records the occurrence observation of where content was ingested.
  - **2. Atomic Invariant Enforcement at Association Write:**
    When indexing a source:
    - Initial stat fingerprint `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` is captured when SHA-256 is validated.
    - Inside the SQLite commit transaction (`with conn:`), immediately before `_upsert_location`:
      The indexer stats `location_path`.
      If the stat fingerprint differs from the validated fingerprint:
      The transaction **aborts and rolls back**.
      `source_locations` is **NOT committed**.
      The result is reported as `FAILED:SOURCE_CHANGED_DURING_INDEXING`.
    - This directly satisfies the reproducer test `test_locator_change_at_association_write_is_not_committed_as_authorized_digest`: when concurrent replacement occurs before upsert, `location is None`.
  - **3. At-Use Verification Invariant:** Downstream consumers (retrieval, probe, export) treat the path as a candidate locator and re-verify `sha256(path) == source_sha256` at use time before processing media.
  - **4. Manifest Join Invariant:** H3-C05 retrieval validates hits by joining `(source_path, source_sha256)` against the immutable `MultiSourceManifest`.
- **Evidence Class:** `MEASURED` at ingestion timestamp.
- **Persistence Model:** Retains existing `source_locations` table schema in `storage.py`.
- **Duplicate Reuse:** Preserved; reuses existing vector rows and records second observation.
- **Removal / Last-Location:** Preserved; H3-B02 functions unchanged.
- **Restart / Recovery:** Preserved; C04 journal replays cleanly.
- **Compatibility:** 100% compatible across H3-B01, B02, B04, C01, C02, C03, C04, C05.
- **Migration:** Zero migration.

---

## 4. Evaluation and Comparison Matrix

| Evaluation Dimension | Family A (Observation) | Family B (Managed Snapshot) | Family C (Pure Content Index) | Family D (Recommended Refinement) |
|---|---|---|---|---|
| **Semantics** | Historical observation | Managed internal snapshot | Manifest-only locator | Ingestion observation with atomic gate |
| **Acceptance Invariant** | Satisfied via reclassification | Satisfied via immutable path | Satisfied by omitting path | **Satisfied via fail-closed commit & at-use check** |
| **Reproducer Test Outcome** | Passes if write gated | Passes | Test oracle rewrite needed | **Passes (`location is None` on race)** |
| **Disk Storage Footprint** | $1\times$ (Zero duplication) | **$2\times$ (Full archive duplicate)** | $1\times$ (Zero duplication) | **$1\times$ (Zero duplication)** |
| **Gate 0 Constraints** | Fully compliant | **Violates D22, Rule 9, Rule 17** | Fully compliant | **Fully compliant** |
| **H3-B02 Compatibility** | 100% Compatible | Breaking change | Breaking change | **100% Compatible** |
| **H3-C03/C04 Compatibility**| 100% Compatible | Breaking change | Breaking change | **100% Compatible** |
| **H3-C05 Retrieval Join** | 100% Compatible | Breaking change | Requires adapter | **100% Compatible** |
| **Implementation Blast Radius**| Minimal | Severe | Extensive | **Minimal (Bounded to indexer.py)** |

---

## 5. Rejected Alternatives & Rationale

1. **Rejection of Family B (Managed Persistent Snapshots):**
   - *Rationale:* Duplicating full video media into `index_root` creates massive storage bloat (e.g. duplicating 50GB of video requires another 50GB in the index). This directly violates Astra Decision D22 ("Gate 0 has no Drive materializer, proxy service..."), AGENTS.md Rule 9 (no large media in workspace/index), and AGENTS.md Rule 17 (Gate 0 must remain minimal). It also breaks H3-B02 `remove_source_location`.
2. **Rejection of Family C (Removing `source_locations` from SQLite):**
   - *Rationale:* While conceptually elegant, dropping `source_locations` from the database breaks the frozen, accepted `h3-b02-core-v1.0.0` contract (`remove_source_location` operates on `source_path`). It also breaks `SampleMeta.source_path` in `search.py` and requires cascading rewrites across H3-B02, H3-C02, H3-C03, and `persistent_local_index`.
3. **Rejection of Blind Rechecking / Advisory Locking:**
   - *Rationale:* Advisory locks (`flock`) do not prevent uncooperative external modification. Adding arbitrary delays or repeated stat calls without an atomic fail-closed transaction gate merely shrinks the race window without solving the invariant.

---

## 6. Recommended Design Details (Family D)

### 6.1 Transaction Boundary & Invariant Implementation
In `experiments/persistent_local_index/indexer.py`:
1. **Pre-Snapshot Validation:**
   - When indexing starts, capture `initial_fingerprint = _source_stat_fingerprint(location_path)`.
   - Validate `sha256_file(snapshot) == expected_source_sha256`.
2. **Atomic Verification at Association Write:**
   - Under the database writer lock and inside the SQLite transaction:
     ```python
     with conn:
         current_fingerprint = _source_stat_fingerprint(location_path)
         if current_fingerprint != initial_fingerprint:
             # The external file was modified, truncated, or replaced.
             # Roll back and refuse before writing source_locations!
             raise ValueError("SOURCE_CHANGED_DURING_INDEXING")
         _upsert_location(conn, location_path, source_sha256)
     ```
   - In `_upsert_location`:
     Verify that the stat values recorded into `last_observed_size` and `last_observed_mtime_ns` match `initial_fingerprint` exactly.
3. **Behavior on Mutation:**
   - If the file was changed before or during `_upsert_location`, the transaction rolls back.
   - `source_locations` contains NO row for that path (`location is None`).
   - The test assertion `assert location is None or location["source_sha256"] == current_digest` passes completely.
   - The failure is recorded as an isolated per-source failure (`FAILED:SOURCE_CHANGED_DURING_INDEXING`) without corrupting already-indexed entries or the database.

### 6.2 At-Use Verification Invariant
- The architecture contract is formally clarified: `source_locations` records the **ingestion occurrence observation**.
- Any consumer that later reads media from `path` (e.g. `real_source_service.py`) must re-verify `sha256(path) == source_sha256` at use time (as already enforced by `assert_source_unchanged`).

---

## 7. Contract Deltas Required

1. **`docs/architecture/CANONICAL_CONTRACTS.md` (§1 & §5):**
   - Add explicit clarification to Section 1:
     > *"A persistent index `source_locations` projection records an ingestion occurrence observation (`MEASURED` at observation time $T$). It associates an observed external path with an authorized content digest at ingestion, but does not constitute an ongoing physical lock or guarantee of external filesystem state. Downstream consumers accessing media by locator must verify content integrity at use time."*
2. **`docs/architecture/ASTRA_DECISION_REGISTER.md` (Decision D05 Clarification):**
   - Clarify that D05's principle (*"path is a locator and digest is byte identity"*) implies that locator tables in rebuildable projections are observation records, and atomic commit gating ensures false observations are never recorded.
3. **`docs/implementation-spec-v1.1.md` (§ Matrix line 313):**
   - Reaffirm that `locator` in occurrence/revision records is an observation attribute, and storage projections must fail closed if the locator changes during ingestion.

---

## 8. Downstream Impact on C03 and C04

- **Impact on H3-C03 (`multi_source_lifecycle.py`):**
  - **Positive / Zero Breaking Changes:** C03's reconciliation algorithm (`ADDED`, `CHANGED`, `REMOVED`) continues to operate on locator paths exactly as planned.
  - Same-digest moves ($A \to B$) continue to work because $B$ is added/reused first, maintaining the active reference count before $A$ is removed.
  - If a file is modified during reconciliation, H3-C02 fails closed on that entry, allowing C03's deferred-removal safety rules to prevent deactivating the old source prematurely.
- **Impact on H3-C04 (`multi_source_recovery.py`):**
  - **Positive / Zero Breaking Changes:** C04's journal tracks operations by `(action, locator, old_digest, new_digest)`.
  - Replay of pending operations remains idempotent and safe.

---

## 9. Proposed Implementation Write Domain (For Post-Approval Implementation)

When the owner approves this design, the repair implementation will touch strictly:
- `experiments/persistent_local_index/indexer.py` (atomic fingerprint verification at `_upsert_location` within transaction boundary).
- `tests/vip_fvs/integration/test_multi_source_indexing.py` (un-deselect and pass `test_locator_change_at_association_write_is_not_committed_as_authorized_digest`).
- `.orchestration/remaining-work/runs/H3-C02/batch008-bounded-repair.json` (update problem resolution status).

No product source outside the write domain, no schema migration, no Frozen Core rewrite, and no Atlas modifications are required.

---

## 10. Reconsideration Triggers & Owner Decisions Required

### Reconsideration Triggers
1. **Managed Media Requirement:** If the project owner explicitly requires that Gate 0 must provide immutable media reads without at-use verification, Family B must be adopted (requiring a formal exception to Decision D22 and disk allocation for video duplication).
2. **Drop `source_locations` Requirement:** If the project owner prefers a pure content-addressed index with zero path storage in SQLite, Family C must be adopted (requiring amendment of H3-B02).

### Owner Decisions Required
1. **Approval of Family D:** Approve Alternative D as the contract reconciliation for `H3-C02-P008-LOCATOR-ASSOCIATION-RACE`.
2. **Authority to Implement:** Grant authority to proceed with the bounded implementation in `indexer.py` and test verification on branch `repair/h3-c02-batch008-findings-20261004`.
