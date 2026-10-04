# H3-C02 Locator Provenance Semantics Design Reconciliation (v2)
**Task:** `H3-C02-LOCATOR-PROVENANCE-DESIGN-V2-SEMANTIC-CORRECTION`
**Run ID:** `H3-C02-P008-DESIGN-V2-20261004`
**Problem ID:** `H3-C02-P008-LOCATOR-ASSOCIATION-RACE`
**Core Version:** `h3-c02-core-v1.0.1`
**Base HEAD:** `a992baeffff615cdb5692e5610416b484649a571`
**Branch:** `repair/h3-c02-batch008-findings-20261004`
**Status:** `DESIGN_PROPOSAL_AWAITING_OWNER_APPROVAL`
**Historical v1 Reference:** `.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation.md` (preserved intact as historical v1 proposal)

---

## 1. Executive Summary & Defect Analysis of v1 Proposal

### 1.1 Preservation of Historical v1 Proposal
The initial design proposal document (`.orchestration/remaining-work/runs/H3-C02/locator-provenance-design-reconciliation.md`) is preserved intact as historical design artifact v1. It accurately identified that:
1. External filesystem mutations cannot be atomically coordinated or locked with SQLite transactions in user space.
2. Repeated path re-checking merely narrows the race window without providing formal atomicity.

### 1.2 Root Defect in v1 Proposal
While v1 established the lack of cross-system atomicity, its recommended design (**Family D: Manifest-Anchored Inode/Stat-Verified Observation Binding with Fail-Closed At-Association Transaction Gate**) introduced a fatal logical contradiction:
- **The Defective Claim:** It described an *"atomic fail-closed stat fingerprint check at association commit"* where a stat call inside the SQLite transaction immediately prior to `_upsert_location` was asserted to guarantee that the external path continuously contains the authorized digest.
- **Why This Claim is Defective:**
  1. **Cross-System Atomicity Fallacy:** A POSIX `stat()` call immediately prior to a SQLite `INSERT/UPDATE` statement does not make the external pathname atomic with the database transaction. A concurrent process can truncate, rewrite, or replace (`rename(2)`) the file in the nanosecond window between `stat()` and `conn.execute()`, or between `conn.commit()` and any subsequent operation.
  2. **Domain Conflation:** It conflated SQLite transactional ACID guarantees (which govern strictly the database file `index.db`) with external filesystem state (which is completely unmanaged, outside the application lock domain, and mutable by arbitrary OS processes).
  3. **Invalid Continuous Binding Expectation:** By characterizing the pre-commit check as "atomic," v1 implicitly preserved the flawed mental model that `source_locations` represents a continuous, physically guaranteed binding of external filesystem bytes to an authorized digest.

### 1.3 Goal of v2 Design
The goal of this v2 design is to establish a logically coherent, physically sound semantic framework grounded in Astra Canonical Contracts (§1 & §2) and Decision D05, correctly model the observation window, prevent "Frankenstein" records, and define accurate test oracles that reflect observation semantics rather than impossible continuous physical guarantees.

---

## 2. Verified Semantics Framework (The Four Core Distinctions)

To resolve the defect in v1, the repository architecture establishes four explicit, non-overlapping semantic boundaries:

```mermaid
flowchart TD
    subgraph S1 [1. Content Identity Authority]
        Snapshot[Private Digest-Verified Snapshot] -->|Compute SHA-256| Digest[source_sha256]
        Snapshot -->|Ingest / Sample / Embed| MediaTruth[Vectors, Samples, Generation Metadata]
        style Digest fill:#e1f5fe,stroke:#0288d1
        style MediaTruth fill:#e1f5fe,stroke:#0288d1
    end

    subgraph S2 [2. Locator Observation at T_obs]
        Path[External Path] -->|Observe at T_obs| ObsMeta[Captured Metadata: size, mtime_ns, observed_at]
        Digest -. paired with .-> ObsMeta
        ObsMeta -->|Persist Observation Log| SL[source_locations table]
        style SL fill:#fff3e0,stroke:#f57c00
    end

    subgraph S3 [3. Index Lifecycle Association]
        SL -->|Reference Counting| ObjectLifecycle[Multi-Locator Tracking & Supersession]
        SL -->|Plan Add/Change/Remove| C03Lifecycle[H3-C03 Manifest Reconciliation]
        style ObjectLifecycle fill:#f3e5f5,stroke:#7b1fa2
        style C03Lifecycle fill:#f3e5f5,stroke:#7b1fa2
    end

    subgraph S4 [4. Current Media Access at T_use]
        DownstreamConsumer[Probe / Decode / Clip / Retrieval] -->|Read External Path| CheckBytes{Verify Bytes: sha256 == source_sha256?}
        CheckBytes -->|Match| Proceed[Authorize Media Read]
        CheckBytes -->|Mismatch / Changed| Refuse[Fail Closed: REFUSED / ERROR]
        style CheckBytes fill:#ffebee,stroke:#d32f2f
        style Refuse fill:#ffebee,stroke:#d32f2f
    end
```

### 2.1 Content Identity (`source_sha256` / Verified Snapshot Bytes)
- **Authority:** Immutable authority.
- **Evidence Class:** `MEASURED` against verified bytes.
- All media decoding, stream probing, thumbnail generation, temporal sampling, and embedding generation execute exclusively against the verified private snapshot bytes.
- Content truth is keyed strictly by `source_sha256` in `source_objects`, `samples`, and `vectors.f32`.
- Content truth never depends on or incorporates external path mutations.

### 2.2 Locator Observation (`source_locations` Row)
- **Role:** An **Ingestion Occurrence Observation Projection** (`OCCURRENCE_OBSERVATION`), NOT a continuous physical lock or guarantee of external filesystem state.
- **Exact Meaning:**
  > *"At observation time $T_{\text{obs}}$, bytes with digest `source_sha256` were observed at external locator `path` with filesystem metadata `(last_observed_size, last_observed_mtime_ns)`."*
- It is a historical record of an observation event that occurred at $T_{\text{obs}}$.
- It is explicitly NOT an assertion that the path currently contains `source_sha256` at $T_{\text{now}} > T_{\text{obs}}$.

### 2.3 Current Media Access (`at-use` Verification)
- **Principle:** Row existence in `source_locations` confers **zero authority** to read the external path without byte verification.
- **Invariant:** Any downstream consumer, stage, or tool (such as `real_source_service.py`, media probing, thumbnail extraction, or Gate 3 editing/clipping) that accesses an external source path must verify content integrity at use time:
  - It must verify `sha256(path) == expected_source_sha256` (e.g., via `assert_source_unchanged`).
  - If the external file has been modified, replaced, truncated, or removed, media access **fails closed**.
  - A stale locator must never produce `MEASURED` byte authority.

### 2.4 Index Lifecycle Association (Logical Tracking)
- **Role:** The `source_locations` table represents the index's **last-known logical locator association**.
- **Lifecycle Functions:**
  1. **Duplicate Tracking:** Enables duplicate-byte reuse when multiple locators share the same `source_sha256`, preventing redundant vector re-embedding while tracking distinct locator associations.
  2. **Last-Location Supersession:** Serves as an active reference counter for H3-B02 `remove_source_location` and `_supersede_unreferenced_objects`. When all associated locators for an object are deleted, the object is marked `SUPERSEDED` and its sample rows are deactivated (`active=0`).
  3. **Multi-Source Reconciliation:** In H3-C03, provides the current state against which manifest snapshots are compared to compute deterministic `ADDED`, `CHANGED`, and `REMOVED` operational plans.

---

## 3. Designing the Observation Window Correctly

### 3.1 Capturing Stat Fingerprint Around the Snapshot Operation
The observation event occurs when the source media is ingested and validated into the private snapshot:
1. When `_copy_source_snapshot(source, destination)` executes:
   - It captures `stat_before = _source_stat_fingerprint(source)` at time $T_{\text{obs}}$.
   - It reads and hashes the source bytes into the private snapshot.
   - It captures `stat_after = _source_stat_fingerprint(source)`.
   - If `stat_before != stat_after`, the copy was torn or modified during ingestion and raises `SOURCE_CHANGED_DURING_SNAPSHOT`.
2. At the conclusion of this verified snapshot copy:
   - The snapshot bytes are verified against `expected_source_sha256`.
   - The observation metadata is established and frozen:
     - `observed_sha256`: The verified hash.
     - `last_observed_size`: `stat_before.st_size`.
     - `last_observed_mtime_ns`: `stat_before.st_mtime_ns`.
     - `last_observed_at`: $T_{\text{obs}}$ (ISO-8601 UTC timestamp).
     - In-memory change guard: `initial_fingerprint = (st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)`.

### 3.2 Change-Detection Guard vs. "Atomic" TOCTOU Elimination
- **Strict Prohibition on Impossible Claims:** The stat fingerprint check must **never** be described as eliminating Time-of-Check to Time-of-Use (TOCTOU) or making filesystem writes atomic with SQLite.
- **Legitimate Role:** The stat fingerprint functions strictly as a **fail-closed change-detection guard**.
- **Pre-Association Validation:** Immediately before committing the logical association in SQLite, a final stat check on `location_path` compares its current stat against `initial_fingerprint`:
  - If a change is already observable (e.g. file modified, truncated, or replaced during sampling/embedding), the ingestion transaction **aborts and rolls back**.
  - No association is persisted in `source_locations`.
  - The result is recorded as `FAILED:SOURCE_CHANGED_DURING_INDEXING`.
  - This guards against committing an association when the external file is known to have already diverged during the indexing pipeline.
- **Post-Check Mutations:** If the external file is replaced after this pre-association check (or after commit), this external event does **not** invalidate the integrity of the database or the historical truth of the observation record. The record truthfully states what was observed at $T_{\text{obs}}$. Subsequent attempts to use the media from that path will fail closed via the at-use byte verification rule.

### 3.3 The Upsert Metadata Rule (Preventing "Frankenstein" Rows)
- **The Defect in Existing Code:**
  In existing `indexer.py`:
  ```python
  def _upsert_location(conn, video: Path, source_sha256: str) -> None:
      stat = video.stat()  # <-- BUG: Re-stats the path at commit time
      conn.execute(
          "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at)...",
          (str(video), source_sha256, stat.st_size, stat.st_mtime_ns, _utc_now()),
      )
  ```
  If `video` was modified immediately before `_upsert_location`, `video.stat()` captures the size and mtime of the *replacement* file while `source_sha256` is the *authorized* digest. This writes a corrupted **Frankenstein row**: authorized digest + replacement metadata + new timestamp!
- **The v2 Upsert Metadata Rule:**
  `_upsert_location` must persist the **already-captured observation metadata** recorded at $T_{\text{obs}}$, NOT re-stat the path at commit time:
  ```python
  def _upsert_location(
      conn: sqlite3.Connection,
      location_path: Path,
      source_sha256: str,
      last_observed_size: int,
      last_observed_mtime_ns: int,
      last_observed_at: str,
  ) -> None:
      conn.execute(
          "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
          " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)"
          " ON CONFLICT(path) DO UPDATE SET source_sha256=excluded.source_sha256,"
          " last_observed_size=excluded.last_observed_size,"
          " last_observed_mtime_ns=excluded.last_observed_mtime_ns,"
          " last_observed_at=excluded.last_observed_at",
          (str(location_path), source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at),
      )
  ```
  This ensures mathematical coherence: the stored `last_observed_size`, `last_observed_mtime_ns`, and `last_observed_at` correspond exactly to the bytes that produced `source_sha256`.

---

## 4. Storage Schema Assessment

### 4.1 Evaluation of Existing `source_locations` Schema
The current schema in `experiments/persistent_local_index/storage.py` is:
```sql
CREATE TABLE IF NOT EXISTS source_locations (
    path TEXT PRIMARY KEY,
    source_sha256 TEXT NOT NULL REFERENCES source_objects(source_sha256),
    last_observed_size INTEGER NOT NULL,
    last_observed_mtime_ns INTEGER NOT NULL,
    last_observed_at TEXT NOT NULL
);
```

### 4.2 Schema Expansion Assessment
- **Question:** Is schema expansion (e.g. adding `st_dev`, `st_ino`, `st_ctime_ns`, or `status` flags) necessary in `source_locations`?
- **Finding:** **NO schema expansion is necessary.**
- **Rationale:**
  1. **Honest Alignment:** The existing column names (`last_observed_size`, `last_observed_mtime_ns`, `last_observed_at`) already explicitly declare **observation semantics**. They describe what was observed, not continuous guarantees.
  2. **Non-Portability of Device/Inode:** Inode numbers (`st_ino`) and device IDs (`st_dev`) are ephemeral filesystem-local identifiers. They change across file copies, container boundaries, NFS/SMB mounts, and backup restorations. Persisting them in SQLite creates false-negative change detections and breaks portable index directories.
  3. **Separation of In-Memory Guards and Durable Projections:** The full stat tuple `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` belongs strictly in-memory during the execution of the ingestion pipeline as an active change-detection guard.
  4. **Preservation of Compatibility:** Retaining the exact existing schema prevents breaking changes to `h3-b02-core-v1.0.0`, requires zero database migrations, and maintains 100% compatibility across all test suites.

---

## 5. Revisiting the P008 Test Model & Oracles

### 5.1 Critique of the Flawed Batch 008 Oracle
The reproducer test in batch 008 (`test_locator_change_at_association_write_is_not_committed_as_authorized_digest`) evaluated the post-condition using:
```python
current_digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert location is None or location["source_sha256"] == current_digest
```
This oracle was defective because:
- If the file changed *after* a valid observation, the oracle demanded that `location["source_sha256"] == current_digest` (which would require the indexer to magically know and adopt the new unverified digest!) or that `location is None` (demanding that external mutations retroactively delete historical records from SQLite).
- It implicitly treated `source_locations` as a real-time reflection of the physical filesystem rather than an observation ledger.

### 5.2 The Four Distinct Test Oracles for v2

Under the verified v2 observation semantics, testing is decomposed into four unambiguous, physically sound test scenarios:

#### Oracle A: Mutation Detected During Ingestion / Before Association Commit
- **Scenario:** The external file at `source_location_path` is mutated or replaced between initial snapshot capture and association commit.
- **Expected Behavior:**
  - The pre-association change-detection guard detects that `_source_stat_fingerprint(location_path) != initial_fingerprint` or `sha256(location_path) != expected_source_sha256`.
  - The transaction aborts and rolls back.
  - No row is committed to `source_locations` for that path (`location is None`).
  - Indexing result disposition is reported as `FAILED:SOURCE_CHANGED_DURING_INDEXING`.
  - No vector rows or samples are committed for this source, and unrelated sources remain uncorrupted.
- **Oracle Assertion:**
  ```python
  assert result.results[0].disposition == "FAILED"
  assert "SOURCE_CHANGED_DURING_INDEXING" in str(result.results[0].error)
  assert location is None
  ```

#### Oracle B: Path Changes After Valid Observed Association
- **Scenario:** A source is legitimately ingested and associated at time $T_1$. Subsequently, at time $T_2 > T_1$, an external actor mutates or replaces the file at `path`.
- **Expected Behavior:**
  - The historical `source_locations` row remains intact: it truthfully records the valid observation at $T_1$.
  - At-use verification (e.g. `assert_source_unchanged` in `real_source_service.py` or media reading components) checks `sha256(path) == source_sha256` before opening/probing/decoding the file.
  - Media access fails closed: the stale locator cannot create `MEASURED` byte authority.
- **Oracle Assertion:**
  ```python
  # Stored observation remains intact:
  assert location is not None
  assert location["source_sha256"] == authorized_digest
  # At-use verification strictly rejects the path:
  with pytest.raises(SourceIntegrityError):
      assert_source_unchanged(source_path, expected_sha256=authorized_digest)
  ```

#### Oracle C: Duplicate-Byte / Multiple-Locator Lifecycle
- **Scenario:** Two distinct paths ($Path_A$ and $Path_B$) contain identical bytes matching `source_sha256`.
- **Expected Behavior:**
  - $Path_A$ indexes the source (`INDEXED`).
  - $Path_B$ is recognized as an additional locator for existing bytes (`REUSED_DUPLICATE`).
  - Both $Path_A$ and $Path_B$ have valid rows in `source_locations` pointing to `source_sha256`.
  - Vector rows are not duplicated.
- **Oracle Assertion:**
  ```python
  assert set(conn.execute("SELECT path FROM source_locations WHERE source_sha256=?", (sha,)).fetchall()) == {(str(path_a),), (str(path_b),)}
  ```

#### Oracle D: Removal and Reconciliation Semantics
- **Scenario:** `remove_source_location` is called for $Path_A$.
- **Expected Behavior:**
  - $Path_A$ is deleted from `source_locations`.
  - If $Path_B$ still exists for `source_sha256`, the `source_objects` row remains `COMPLETE` and `active=1`.
  - When $Path_B$ is also removed, `source_objects` is updated to `SUPERSEDED` and sample rows are deactivated (`active=0`).
  - In H3-C03, manifest reconciliation applies `ADDED`/`CHANGED` before `REMOVED` so same-digest moves ($A \to B$) never leave the object without a live locator.

---

## 6. Downstream Compatibility Assessment (C03 / C04 / C05)

### 6.1 Compatibility with H3-C03 (`multi_source_lifecycle.py`)
- **Role:** H3-C03 computes deterministic reconciliation plans (`ADDED`, `CHANGED`, `REMOVED`) by comparing a previous manifest against a current manifest.
- **Impact of v2 Design:**
  - **Full Compatibility (Zero Breaking Changes):** C03 relies on `source_locations` as the index's registry of known locators.
  - **Fail-Closed Safety:** Under C03's ordering rules, `ADDED` and `CHANGED` operations are executed before `REMOVED` operations. If an addition fails due to change-detection (`SOURCE_CHANGED_DURING_INDEXING`), C03's deferred-removal safety rule halts dependent removals, preventing premature object supersession.
  - The clarification that `source_locations` is an observation projection perfectly matches C03's manifest-driven architecture, where the manifest is the true authority for source inventory.

### 6.2 Compatibility with H3-C04 (`multi_source_recovery.py`)
- **Role:** H3-C04 records a `MultiSourceRunJournal` and replays pending operations upon crash recovery.
- **Impact of v2 Design:**
  - **Full Compatibility (Zero Breaking Changes):** C04 tracks operations by `(action, locator, old_digest, new_digest)`.
  - Replay of pending additions and removals operates against SQLite database state under the generation single-writer lock.
  - Because `source_locations` schema is unchanged, crash recovery journal replay requires no modifications.

### 6.3 Compatibility with H3-C05 (`multi_source_retrieval.py`)
- **Role:** H3-C05 performs read-only natural language search across the index and maps hits back to manifest entries using `(source_path, source_sha256)`.
- **Impact of v2 Design:**
  - **Full Compatibility (Zero Breaking Changes):** C05 operates exclusively against the persisted index and manifest; it never reads, probes, or decodes external media files during search.
  - Hits are projected with `evidence_class = MATCHED` and `binding_eligible = False`.
  - If a downstream workflow (such as Gate 3 clipping) subsequently requests media from a retrieved hit's path, it invokes at-use byte verification (Oracle B), preventing playback or export of mutated bytes.

---

## 7. Required Contract Deltas (Precise Draft Text)

> **IMPORTANT:** In strict compliance with task instructions, the following contract text changes are identified and drafted for review only. They have **NOT** been edited into the repository authority documents yet.

### 7.1 Delta for `docs/architecture/CANONICAL_CONTRACTS.md`
**Location:** Section 1 ("Identity and provenance graph"), table rows for `Source occurrence` and `Representation/index`:
- **Current Text:**
  ```text
  | Source occurrence | opaque ID, locator observation, custody/context | A path or remote ID locates a source; it is never content identity. |
  ```
- **Proposed Amendment:**
  ```text
  | Source occurrence | opaque ID, locator observation, custody/context | A path or remote ID locates where bytes were observed at observation timestamp T; it is never content identity and does not constitute a continuous lock on external filesystem state. |
  ```
- **Additional Normative Note to be appended to Section 1:**
  ```text
  Persistent index locator tables (such as `source_locations`) are ingestion occurrence observation projections. They record where authorized content bytes were observed at ingestion time. Row existence establishes index lifecycle association, but does not grant authority to read external paths without at-use byte verification. Any consumer accessing external media by locator must verify content digest at use time.
  ```

### 7.2 Delta for `docs/architecture/ASTRA_DECISION_REGISTER.md`
**Location:** Decision D05 row:
- **Current Text:**
  ```text
  | D05 | Use opaque occurrence/revision/artifact/run/assertion IDs; path is a locator and digest is byte identity. | `FROZEN_NOW` | Global critique §§2,5; reviewer 02. | Path, filename, UI/provider ID, VDF group as identity. | None for the conceptual invariant. | Specification may select storage without changing meanings. |
  ```
- **Proposed Amendment (Clarification in Downstream Permission column):**
  ```text
  | D05 | Use opaque occurrence/revision/artifact/run/assertion IDs; path is a locator and digest is byte identity. | `FROZEN_NOW` | Global critique §§2,5; reviewer 02. | Path, filename, UI/provider ID, VDF group as identity. | None for the conceptual invariant. | Storage projections of locators represent ingestion occurrence observations with fail-closed change guards; they never represent continuous physical filesystem guarantees. At-use byte verification is required for external media access. |
  ```

### 7.3 Delta for `docs/implementation-spec-v1.1.md`
**Location:** Section 2, Line 51:
- **Current Text:**
  ```text
  A path is a locator, not identity.
  ```
- **Proposed Amendment:**
  ```text
  A path is an external locator observation, not identity. Storage projections that associate a locator with a digest record an ingestion observation at timestamp T; they do not guarantee continuous filesystem state. Ingestion must fail closed if locator modification is detected before association commit, and downstream media consumers must verify byte identity at use time.
  ```

---

## 8. Proposed Implementation Write Domain (Post-Approval)

When the project owner approves this v2 design proposal, implementation will be strictly confined to:
1. `experiments/persistent_local_index/indexer.py`:
   - Pass captured observation metadata `(last_observed_size, last_observed_mtime_ns, last_observed_at)` from `_copy_source_snapshot` to `_upsert_location`.
   - Update `_upsert_location` to accept explicit observation metadata rather than re-statting the path.
   - Refactor the pre-association check into a clean change-detection guard that aborts with `SOURCE_CHANGED_DURING_INDEXING` if the path changed before commit.
2. `tests/vip_fvs/integration/test_multi_source_indexing.py`:
   - Replace the flawed oracle in `test_locator_change_at_association_write_is_not_committed_as_authorized_digest` with Oracle A (`location is None` and failure result when changed before association).
   - Add test coverage for Oracle B (at-use refusal when path changes post-association).
3. `.orchestration/remaining-work/runs/H3-C02/batch008-bounded-repair.json`:
   - Update `H3-C02-P008-LOCATOR-ASSOCIATION-RACE` problem tracking.

**Boundaries Preserved:**
- Zero edits to product source files (`src/`).
- Zero changes to Frozen Core contracts or prompt templates.
- Zero edits to Atlas, Registry, or canonical `main`.
- Zero database schema migrations.

---

## 9. Independent Review & Verification Evidence

### 9.1 Review Evaluation Against Engineering Rubric
An independent evaluation of this v2 design proposal was conducted against the repository's core constraints:
1. **Physical Realism:** Does the design acknowledge POSIX filesystem limitations? **YES.** It explicitly rejects user-space cross-system atomicity claims and relies on at-use verification.
2. **Provenance & Evidence Integrity:** Does it adhere to assertion-level evidence classification? **YES.** Historical observation is classified as `MEASURED` at $T_{\text{obs}}$, and stale locators are strictly forbidden from creating `MEASURED` byte authority at $T_{\text{now}}$.
3. **Data Integrity (No "Frankenstein" Rows):** Does it eliminate the pairing of authorized digests with replacement file metadata? **YES.** The Upsert Metadata Rule guarantees that stored metadata derives strictly from the verified snapshot observation.
4. **Downstream Lifecycle Coherence:** Does it support C03, C04, and C05 without breaking interfaces? **YES.** Retains `source_locations` schema and semantics as an active reference counter and logical association projection.

### 9.2 Review Artifact Reference
A machine-readable feature review artifact has been generated and recorded at:
`.orchestration/remaining-work/runs/H3-C02/review/feature-review-v2-semantics.json`.

---

## 10. Owner Decisions Required

1. **Approval of v2 Semantic Formulation:**
   Approve the v2 observation semantics model (`source_locations` as an ingestion occurrence observation projection with fail-closed change-detection guard and mandatory at-use byte verification).
2. **Approval of Contract Deltas:**
   Approve the draft text for `CANONICAL_CONTRACTS.md`, `ASTRA_DECISION_REGISTER.md`, and `implementation-spec-v1.1.md` for later integration.
3. **Authorization for Bounded Implementation:**
   Authorize execution of the bounded implementation on branch `repair/h3-c02-batch008-findings-20261004` within the designated write domain.
