# T5: Synthetic Manifest Reconciliation Recovery

**Goal:** Restore the existing `resume_multi_source_reconciliation` integration with a durable, generation-bound journal over canonical source indexing and removal APIs.

**Inputs:** Current isolated snapshot at base `137fb38de6527ddfda81a7fef52f3676560322a2`; user Goal 02 section 11; Architect rulings ADR-001/002. No EG2 provenance claims or protected spike data.

**Dependencies and interfaces:** `MultiSourceManifest` / `SourceManifestEntry` from `source_adapter.py`; `resume_multi_source_reconciliation` from `real_source_service.py`; `index_multi_source_manifest`, `_bind_completed_manifest`, and `remove_source_location` remain authoritative for writes.

**Files:** Add `src/vip_fvs/multi_source_recovery.py`; modify `src/vip_fvs/real_source_service.py`; add unit coverage in `tests/vip_fvs/unit/test_multi_source_recovery_journal.py` and synthetic integration coverage in `tests/vip_fvs/integration/test_multi_source_recovery.py`; update this ledger and source-blob manifest.

**Behavior:** Verify canonical manifest digests; persist an atomic 0600 journal bound to previous/current manifests, generation and semantic space; index changed/new occurrences before removing detached old locators; persist failure class without exception details; re-run the expected plan after restart because journal states are not authority; reject changed bindings or tampered operation payloads.

**Required checks:** Synthetic unit tests for crash/retry, ordering, failure recording, opaque internal error detail, generation mismatch and tampered operations; focused existing source lifecycle tests; full targeted VIP checks where runtime prerequisites are present. No dependency installation, media access beyond generated fixtures, or model execution.

**Evidence:** Recovery/service unit tests: 10 passed, including unchanged-manifest reconciliation, metadata-only stream changes, crash/retry, failure, writer-result identity mismatch, and index→remove→bind ordering. A generated MP4 integration test used `PersistentLocalSemanticIndexEngine` to repair missing coverage, then verified a repeat run reused the single committed vector/sample without duplication. The broader suite passed 177 tests + 13 subtests, including storage/source-lifecycle regressions; `compileall` passed. The generated-video CLI integration was attempted but is blocked during fixture import by missing `jsonschema`; no dependency install was attempted.

**Known boundary:** This restores deterministic local interruption recovery but does not certify EG2 compatibility, transactional multi-generation activation/rollback, or real-media behavior. Canonical storage transactions and the existing index writer remain authoritative.

## 2026-12-01 source reconciliation amendment (ADR-007/008)

The earlier evidence above described a replacement implementation and is superseded for canonical recovery. The pinned baseline already contains the recovery module and its lifecycle planner; their absence was a partial-snapshot gap. The canonical module, planner and integration test were restored at exact pinned blob identities, and the replacement candidate/tests were preserved outside the active source tree at `the separately preserved candidate area`.

Only the justified `real_source_service` hardening remains in the active candidate: verify writer manifest/generation/space identity, one-result cardinality and the exact successful dispositions before removal/binding. The existing canonical journal now stores only error class/disposition, while still raising callback errors to its caller. Its existing restart, preflight and completion semantics were preserved.

The exact canonical recovery integration file ran with **10 passed, 2 deselected**. The two deselected tests require `jsonschema` via the corpus-separation fixture; no install was attempted. The isolated copy of `python-synthetic-smoke.yml` now selects the two new regressions. No hosted CI or independent review has verified this reconciled candidate.

## P1 follow-up: unchanged entries in an empty generation

The canonical planner/journal previously marked pending `UNCHANGED` entries complete without invoking the writer. This could bind an identical manifest to an empty or incomplete generation. Pending unchanged operations now invoke the canonical idempotent writer; completed operations remain skipped on restart. Unchanged current entries are also treated as replacements when deciding whether a detached same-content locator must wait. The existing persistent-index integration test now uses an identical previous/current manifest over an empty index and confirms recovery by SQLite-backed retrieval. Its explicit selector is present in the isolated workflow copy. Focused result: 10 passed, 2 preflight tests deselected for missing `jsonschema`; compileall passed. Independent review is pending.

## Independent review disposition

A read-only independent reviewer confirmed the P1 is closed with no actionable finding. It verified the identical-manifest test starts with an empty index, invokes the canonical writer and retrieves both expected revisions. Limitation: crash-after-side-effect replay is not separately exercised for an unchanged entry; generic added-entry replay coverage remains. Reviewer did not execute tests.
