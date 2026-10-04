# H3-C02 P008 Product Repair Receipt

TASK: H3-C02-LOCATOR-OBSERVATION-P008-PRODUCT-REPAIR
STATUS: BUILD_GREEN
BASE_SHA: `33cfc22825970c1839e118a6f5769b593587245c`
AUTHORITY_CORE: `h3-c02-core-v1.0.2`
AUTHORITY_CORE_SHA256: `13f0a14c07dc2cfc631ac65f55af22bc365f5ab3fcdefa5c5ac02b5c7c3ca247`
AUTHORITY_CORE_SOURCE_COMMIT: `113f3597d772d9eeecb2ddbea22cc794e23d4e6b`
SCOPED_CONTRACT: `locator_source_observation_semantics_v1`
SCOPED_CONTRACT_FINGERPRINT: `8dcbaaff709457652c9bc46ccf627f3854ae4f66`
PREDECESSOR_CANDIDATE: `33cfc22825970c1839e118a6f5769b593587245c`
PRODUCT_CANDIDATE_SHA: `9fda5902049a29da2f88425cad46e89a3196f373`
PRODUCT_CANDIDATE_TREE: `3efa07f17516145df335a250c810860b4a27233c`

## Required Receipt Fields

RED_ORACLE_A: Behavioral failure on predecessor: after the manifest digest precheck and the indexer's content hash, a generated duplicate locator was mutated at `_is_new_location`; the predecessor returned `REUSED_DUPLICATE` and associated it without a final change check. The predecessor had no private snapshot. This was a test assertion failure, not collection or environment failure.

RED_ORACLE_B: Behavioral failure on predecessor at the association boundary: after the test replaced the locator, the persisted digest remained the authorized snapshot digest while `last_observed_size` was replacement size (39 vs captured 28 bytes) and `last_observed_at` was `T_AFTER` rather than `T_OBS`. This was a test assertion failure, not collection or environment failure.

GREEN_ORACLE_A: Passed. Mutation after snapshot is detected before association; the changed locator has no `source_locations` row or newly committed samples/vectors, and the independent valid manifest entry completes.

GREEN_ORACLE_B: Passed. Replacement injected after the final change-detection guard does not alter the historical occurrence row: it retains the snapshot digest and captured size, mtime, and timestamp. Probe/sample inputs remained the private snapshot with the original synthetic bytes.

ORACLE_C: Passed. Manifest order remains stable; the first locator is `INDEXED`, the second same-byte locator is `REUSED_DUPLICATE`, and both are `SKIPPED_UNCHANGED` on repeat. One committed vector/sample row is reused, while two distinct locator rows retain their own captured size and mtime. No digest-based path collapse or path canonicalization was added.

ORACLE_D: Passed. Reopening persistent state after mutating a locator does not rewrite its historical observation. Removing one duplicate leaves the object `COMPLETE`/active with active samples; removing the last supersedes the object and deactivates samples; repeated removal returns `removed=false`.

OBSERVATION_VALUE: Internal frozen `_LocatorObservation` carries `source_path`, `source_sha256`, `last_observed_size`, `last_observed_mtime_ns`, and `last_observed_at`.

UPSERT_RULE: `_upsert_location(conn, observation)` persists only captured values and does not stat or hash the locator.

FINAL_GUARD_SEMANTICS: The final stat-fingerprint plus digest comparison is bounded change detection only. It does not make filesystem state and SQLite atomic; replacement after the guard leaves the earlier T_obs observation intact.

SNAPSHOT_MEDIA_BINDING: The indexer copies source bytes to a private staging snapshot, hashes that snapshot, then passes the snapshot to `probe_stream` and `sample_one_pass`. Source metadata is read from the snapshot, and embeddings consume frame files produced from snapshot sampling. The original external path is used as locator identity and for bounded change detection only.

SEPARATE_AT_USE_REPAIR_REQUIRED: YES, for later separately callable consumers outside this repair's write authority. `prepare_real_source` in `src/vip_fvs/real_source_service.py` calls `probe_real_source` and later `refine_retrieval_candidate`. `src/vip_fvs/real_source_probe.py::probe_real_source` hashes the path and gives that mutable path to ffprobe; required test: replace the synthetic locator after digest capture and before the runner, then prove the runner receives a digest-bound private snapshot or the call refuses without `MEASURED` authority. `src/vip_fvs/refinement_adapter.py::refine_retrieval_candidate` hashes the path then passes that mutable path to `gate3.container.parse_iso_bmff_timing`; required test: replace at the parser seam after precheck and require stable snapshot input or refusal with no `MEASURED` refinement. `src/vip_fvs/local_preview.py::LocalPreviewAdapter.render_preview` passes the mutable path to ffprobe/ffmpeg; required test: replace immediately before each tool-use boundary and require bound snapshot input or refusal. `src/vip_fvs/real_preview_verifier.py::verify_preview` independently probes the supplied source path; required test: replace between digest check and probe and require bound snapshot input or refusal. No external consumer was modified.

FOCUSED_TESTS: `PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py` — 13 passed. The four new A-D focused cases also passed individually (4 passed).

LIFECYCLE_REGRESSIONS: Read-only lifecycle tests passed in the combined command `PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_indexer.py` — 45 tests passed across both files.

INDEXER_REGRESSIONS: Read-only indexer tests passed in the combined command above; 45 tests passed across lifecycle and indexer files.

CODE_REVIEW: `BUILD_REVIEW_CLEAR`; independent memo at `.orchestration/remaining-work/runs/H3-C02/p008-product-code-review.md`, review lane commit `e8ef24001d6c85fdbf6510edb22a6493f222fd5e`. Reviewer static inspection was bound to the exact product candidate. Its separate pytest attempt was unavailable in its worktree; the primary worktree ran the full requested suites successfully.

CONTRACT_DELTAS: None. Implements the activated observation contract without public API, SQLite schema, storage, or consumer changes.

PROBLEMS: `P008-SEPARATE-AT-USE-REPAIR` — separately callable external-media consumers listed above need their own authorized repair and boundary tests. This does not invalidate the C02 indexer's private-snapshot path.

CHANGED_PATHS: Product candidate: `experiments/persistent_local_index/indexer.py`; `tests/vip_fvs/integration/test_multi_source_indexing.py`. Evidence: `.orchestration/remaining-work/runs/H3-C02/p008-product-code-review.md`; `.orchestration/remaining-work/runs/H3-C02/p008-product-repair-receipt.md`; `.orchestration/remaining-work/runs/H3-C02/p008-separate-at-use-repair.json`.

PUSH_STATUS: Assigned branch push completed non-force. Fetch confirmed local/remote equality at `40ddb94faf79737642de46e24d0716e3a285b7ea`; the final receipt update was subsequently pushed non-force and verified for equality.

NEXT_ACTION: `separate exact-candidate verification`

## Additional Verification

- `PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m compileall -q experiments/persistent_local_index src/vip_fvs tests/vip_fvs/integration/test_multi_source_indexing.py` — passed.
- `git diff --check` and `git diff --cached --check` — passed.
- Staged high-confidence secret-pattern scan matching `scripts/verify-workspace.sh` — no matches.
- `scripts/verify-workspace.sh` — run before push; failed with four workspace-level findings: non-main branch (expected for this authorized repair branch), reference-pack source/map integrity, missing local prototype `.env.local` in this isolated worktree, and pre-existing `src/vip_fvs/multi_source_index.py`/`semantic_index.py` paths classified unauthorized by its canonical-main source ledger. The verifier's own high-confidence tracked-file secret scan passed. No files were changed to work around these unrelated findings.
- Schema and write-scope check — no `storage.py` diff; product candidate changed only the two authorized code/test paths.
- Independent review branch work was integrated as evidence-only commit `50453e56` after verifying its sole changed path was the authorized review memo. Reviewer is terminal/inactive.
- Canonical `main` and `origin/main` were equal at `0f5b2c22965870578a4f57bd5fdcf84569c07a89` at task start. No canonical-main mutation was made.
