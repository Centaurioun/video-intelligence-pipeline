# VIP-FIN-26 A11-C3 recovery binding integrity receipt

- Assignment: VIP-RUL-191 A11-C3, preserve manifest identity while recovery indexes intermediate one-entry views.
- Parent: `b8e137ad3590b657cffd510566a2bca8ffc84d82` (signed A11-C2 candidate).
- Branch: `codex/vipfin26-a11-c1-20261217`.
- Worktree: `/Users/yusuf/.codex/worktrees/vipfin26-a11-c1-20261217/video-intelligence-pipeline`.
- Scoped production paths: `src/vip_fvs/multi_source_index.py`, `src/vip_fvs/multi_source_lifecycle.py`, and `src/vip_fvs/real_source_service.py`.
- Test path: `tests/vip_fvs/integration/test_multi_source_lifecycle.py`.

## Finding and correction

The frozen C2 tree produced three failures when callers used legitimate one-entry manifests inside recovery: a fresh recovery run failed after its first indexed member because no full binding had yet been published; same-digest relocation could not index its replacement against the prior full-manifest binding; and multi-entry reconciliation recorded failed entries. Removal ordering correctly retained the old location when replacement indexing failed.

C3 requires an explicit recovery context for deferred binding. The context carries the exact index root, previous and current full manifests, and generation/space identities. Resume constructs it only after `start_or_resume` validates the matching journal; lifecycle reconciliation checks the currently published previous binding before constructing it. Each intermediate member must belong to the previous or current full manifest, and the stored binding must still equal the prior generation binding. An unbound first generation is allowed only under the validated context; ordinary indexing retains its existing binding checks. The complete successor binding remains published only after all recovery/reconciliation operations succeed. No schema migration or general transaction framework was added.

## TDD and verification

- Baseline recovery/lifecycle selection on C2: 32 passed, 3 failed. The three failures were individually reproduced: `test_vector_tail_recovery_remains_sqlite_authoritative_before_resume`, `test_same_digest_move_reuses_location_before_exact_old_location_removal`, and `test_multi_entry_reconciliation_binds_full_manifest_for_query`.
- Added invalid-context guard regression before implementation; it failed because deferred indexing without recovery context did not raise.
- Persistent producer suite: `PYTHONPATH=src:experiments /tmp/vipfin26-a11-py313/bin/python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py` — 33 passed.
- Multi-source indexing suite: `... -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py` — 19 passed.
- Current recovery/lifecycle suites: `... -m pytest -q tests/vip_fvs/integration/test_multi_source_recovery.py tests/vip_fvs/integration/test_multi_source_lifecycle.py` — 36 passed.
- Frozen F21-C1 recovery and lifecycle test files were collected separately and contained 37 tests (the current C2 selection contained 35 before the new C3 guard). Both exact frozen F21-C1 test files were then run with imports resolved from the combined C3 tree — 37 passed, including `test_interrupted_changed_revision_recovery_publishes_and_retrieves_successor`. The frozen F21-C1 worktree was not modified.
- Focused C3 regressions: all three prior failures and the invalid-context test — 4 passed.
- `git diff --check` — clean before receipt addition.

## Disposition and limits

C3 has passed the reported synthetic recovery/lifecycle verification against this working tree. Independent exact-candidate source review is pending. A11 remains NEEDS_CHANGES until independent review and original AC-01 through AC-07 evidence accounting are complete. The preserved C2 candidate remains separately signed with its original combined-suite failure record. No real/protected media, provider/model execution, publication, push, main integration, or operational qualification occurred.
