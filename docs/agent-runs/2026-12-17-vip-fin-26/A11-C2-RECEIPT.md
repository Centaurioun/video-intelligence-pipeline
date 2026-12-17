# VIP-FIN-26 A11-C2 duplicate-reuse stream compatibility receipt

- Assignment: VIP-RUL-190 A11-C2, duplicate reuse must verify both requested snapshot stream and persisted artifact stream.
- Parent: `3f084b31facf41b6358d913ab0eaed897ae7970d` (tree `e97edbf01a174be82b5ccf7ee90ab180623aa2a5`).
- Branch: `codex/vipfin26-a11-c1-20261217`.
- Worktree: `/Users/yusuf/.codex/worktrees/vipfin26-a11-c1-20261217/video-intelligence-pipeline`.
- Exclusive implementation paths: `experiments/persistent_local_index/indexer.py`, `experiments/persistent_local_index/tests/test_indexer.py`, and this receipt.
- Governing A11 criteria: frozen planning revision `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`, `docs/superpowers/plans/2026-12-17-vip-discovery-packets.md` (AC-01 through AC-07; see Architect directive VIP-RUL-190).

## Change

Duplicate reuse previously returned a digest-matched COMPLETE object before checking the requested stream. The producer now validates the authoritative snapshot's requested stream before reuse and checks the persisted object's stream provenance before accepting reuse. A known different persisted stream is refused as `SOURCE_INDEX_STREAM_MISMATCH`; absent or invalid persisted stream provenance fails closed as `SOURCE_INDEX_STREAM_UNKNOWN`. Compatible digest-and-stream duplicates keep the existing reuse behavior. Unsupported stream-aware sampling fails closed. No storage schema or multi-stream subsystem was added.

## TDD and verification

- Chronological pre-fix regression: `experiments/persistent_local_index/tests/test_indexer.py -k duplicate_reuse_requires_persisted_stream_compatibility` failed as expected because the observed disposition was `SKIPPED_UNCHANGED` rather than explicit refusal.
- Post-fix persistent producer suite: `experiments/persistent_local_index/tests/test_indexer.py` — 33 passed.
- Multi-source indexing suite: `tests/vip_fvs/integration/test_multi_source_indexing.py` — 19 passed.
- Combined recovery/lifecycle selection: `tests/vip_fvs/integration/test_multi_source_recovery.py tests/vip_fvs/integration/test_multi_source_lifecycle.py` — 32 passed, 3 failed. The failures are preserved for the separate recovery-binding finding: `test_vector_tail_recovery_remains_sqlite_authoritative_before_resume`, `test_same_digest_move_reuses_location_before_exact_old_location_removal`, and one multi-entry reconciliation case report binding mismatch/missing errors when intermediate one-entry recovery manifests encounter the existing full-manifest binding. Architect adjudicated this separately in VIP-RUL-191 and authorized A11-C3; these failures are not represented as C2 passes.
- `git diff --check` — clean before receipt addition.

## Candidate disposition and limits

This C2 candidate records its focused correction and the combined-suite failure. It is not fully verified or integration-ready, and A11 remains NEEDS_CHANGES. The seven original A11 criteria are recovered but acceptance accounting remains pending the final combined candidate. F21 standalone remains COMPONENT_VERIFIED; combined verification is pending, including the exact frozen F21-C1 changed-revision regression. No real/protected media, provider/model execution, publication, push, main integration, or operational qualification occurred.
