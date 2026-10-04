# H3-C03 Incremental Lifecycle Prebuild Oracle Audit

## TASK

H3-C03-INCREMENTAL-LIFECYCLE-PREBUILD-ORACLE-AUDIT

## STATUS

C03_PREBUILD_ORACLES_READY. This is read-only/test-design work; no product files or tests were changed/run. Oracle design follows the task-supplied core and inspected interfaces. C03 BUILD must first reconcile exact core and hard-dependency generations because this checkout holds older prompt/registry evidence and H3-C02 is not accepted as verified here.

## CORE

Task-supplied current core: h3-c03-core-v1.0.2, SHA256 b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c.

The inspected base 9095573c3090700859a8c7f445b545f2daa9a358 contains H3-C03 core v1.0.0 at .orchestration/remaining-work/prompts/H3-C03/core.md, SHA256 4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02. No v1.0.2 bytes matching the supplied SHA were found in local refs. Behavior-specific oracles below use the supplied requirements; verify v1.0.2 exact bytes and scope at launch.

## DEPENDENCY_REQUIREMENTS

- HARD_BUILD H3-C02 and H3-B02 must resolve to exact accepted candidate commit/tree identities. H3-C02 must have a terminal accepted BUILD_GREEN disposition; owner approval of T_obs semantics is not implementation acceptance.
- Required contract inputs: persistent_index_indexer = 8400a3fb52945a539995b041f72f1c1370f64d40; persistent_index_storage = c95c180dc44abc59590249880d3162cc8aab7b56; locator_source_observation_semantics_v1 = 8dcbaaff709457652c9bc46ccf627f3854ae4f66.
- Checked-in C03 v1.0.0 core and atlas registry declare indexer b61db24259cf53f76b687ea572c24bee0037295b and storage c95c180dc44abc59590249880d3162cc8aab7b56. The supplied indexer and locator-semantics contracts are not represented in those files. Reconcile this delta before BUILD; do not infer from a matching storage fingerprint.
- Verify exact C02 association/removal behavior and B02 exact-key removal API against those candidates, not current branch assumptions.

## CURRENT_INTERFACE_MAP

| Surface | Observed contract | Evidence |
|---|---|---|
| Snapshot entries | SourceManifestEntry is frozen and carries revision, content, Path locator, digest, stream and provenance identity. MultiSourceManifest is a non-empty tuple, unique by revision and exact str(Path), sorted by UTF-8 revision then locator. find_entry compares exact locator and digest; it does not resolve/canonicalize. | src/vip_fvs/source_adapter.py:61-124 |
| Manifest builder/loader | Builder rejects empty, duplicate revision, and duplicate locator; canonical digest binds ordered entries. Loader validates closed schema/order/digest without opening listed sources. | src/vip_fvs/source_adapter.py:162-239,263-309 |
| Multi-source indexer | Authorizes before path inspection/read, isolates per-entry refusal/failure, hashes current bytes against manifest digest, calls engine.index_source with _ManifestBoundSource, checks returned digest/path. It has no removal call or cross-entry transaction. | src/vip_fvs/multi_source_index.py:96-206 |
| Persistent indexer | Digest is object identity; path is a location row. COMPLETE same-path digest => SKIPPED_UNCHANGED; COMPLETE digest at a new path => REUSED_DUPLICATE. New-object path associates only at commit. Current checked code calls Path.stat inside _upsert_location in both new and duplicate paths; that conflicts with approved captured-T_obs semantics and must not be assumed for the future accepted candidate. | experiments/persistent_local_index/indexer.py:208-246,277-303,322-340 |
| Removal | remove_source_location uses exact str(Path), WriterLock, and a SQLite transaction; no path stat/read. Unknown path returns removed=false. If last reference to a COMPLETE digest, source object becomes SUPERSEDED/active=0 and samples inactive; non-last keeps object/samples active. | experiments/persistent_local_index/indexer.py:342-393 |
| Search | Active sample metadata masks inactive rows. Source path materialized from location metadata is not proof of current locator bytes. | experiments/persistent_local_index/search.py:338-363,395-420 |
| Restart | Existing generation is reopened by generation/space manifest; SQLite WAL and committed vector counts bound readable rows. Tests cover stale IN_PROGRESS and interrupted append recovery, not replay of complete multi-source reconciliation across process restart. | experiments/persistent_local_index/storage.py:154-274; experiments/persistent_local_index/tests/test_source_lifecycle.py:343-430 |
| Existing tests | Cover duplicate reuse, same-path changed bytes, active non-last references, last-reference supersession, unknown-key repeat removal, search visibility, writer lock, vector-prefix/generation preservation. These are low-level engine tests, not C03 plan/execution tests. No C03 lifecycle integration test file exists at this base. | experiments/persistent_local_index/tests/test_source_lifecycle.py:181-230,234-340,601-779; tests/vip_fvs/integration/ |

## DELTA_CLASSIFICATION_ORACLES

Test name: test_manifest_delta_classifies_unchanged_added_changed_removed_deterministically. Use previous entries U:dU, C:dOld, R:dR, A:dMove; current entries U:dU, C:dNew, N:dMove, X:dX. Keys are exact locator strings. Expected: U=UNCHANGED; N and X=ADDED; C=CHANGED with both old/current identity available; A and R=REMOVED. N remains a distinct occurrence despite sharing A's digest. Preserve each entry's revision/content/inventory/digest fields. Same locator+same digest with a changed revision/provenance remains operationally UNCHANGED but must preserve current and previous identity evidence. Reverse input construction order and assert the exact same deterministic immutable plan and operation order. Planning must not mutate database/vector state.

Manifest boundary: the checked-in type cannot represent empty entries. A transition removing every source is not constructible; treat full-empty reconciliation as out-of-scope or resolve it as a contract delta, not by fabricating a manifest.

## MOVE_ORACLES

Test name: test_same_digest_move_adds_new_location_before_removing_old_location. Previous A:d, current B:d. Plan B=ADDED and A=REMOVED; record calls and assert C02 index/reuse(B) returns successfully and B:d is durable before remove_source_location(A) begins. End state contains B not A, one content object/vector segment, and no transient deactivation. Exercise new indexing and duplicate-reuse cases. Exact locators stay distinct; no path canonicalization.

## FAILED_REPLACEMENT_ORACLES

Tests: test_failed_same_digest_replacement_defers_old_location_removal and test_unrelated_removal_can_complete_when_another_addition_fails. Set A:d -> B:d (same digest) and independently remove C:e. Inject failure/refusal for B. Assert A removal is deferred with dependency/reason, A:d stays active/searchable, and no false B:d association exists; still remove C and record its result. Result must show both failure/defer and completed unrelated operation. One C02 entry failure must not abort independent work.

## REMOVAL_ORACLES

- Last location: remove sole p:d; assert exact row absent, object SUPERSEDED/active=0, every sample for d inactive, query no longer returns d, while historical rows/vector bytes/committed prefix remain.
- Non-last duplicate: index p:d and q:d, remove p; assert q:d remains, object COMPLETE/active=1, samples active and query searchable; then remove q and assert last-location result.
- Repeat unknown/already-removed locator: removed=false and no SQLite/vector/generation change.
- Removal uses stored exact locator association without reopening or statting the source, consistent with B02 and T_obs semantics.

## CHANGED_PATH_ORACLES

Test name: test_changed_path_indexes_new_digest_without_pre_removing_old_location. Previous p:dOld, current p:dNew => CHANGED. Index in place; never call remove_source_location(p) first. If indexing fails before successful association, p:dOld and its samples stay active. On success p:dNew becomes a valid completed association; dOld remains active if another locator still references it, otherwise its rows become inactive/unsearchable. Explicitly test dNew already has a COMPLETE duplicate object. Current checked indexer duplicate fast path upserts the new path but does not visibly call _supersede_unreferenced_objects, so old-digest deactivation is a C02 acceptance check, not an observed guarantee.

## RECONCILIATION_RESULT_ORACLE

Test name: test_reconciliation_result_is_immutable_complete_and_explicit. For a mixed pair containing successful, failed, deferred, and removed operations, assert the immutable result exposes: the deterministic plan; a disposition for every planned operation; deferred removals with dependency/reason; exact previous_manifest_digest and current_manifest_digest; generation_id and space_id under the defined result contract. Attempt assignment to the result and nested operation/deferred records and assert mutation is rejected; verify collection members cannot be changed in place. Call planning twice on the same snapshots and compare the deterministic plan and operation order. Per-operation dispositions reflect actual execution outcomes and may differ on replay (for example, removed=true then removed=false). Snapshot persistent state before planning and after it; planning alone must not write. During apply, assert only the explicit successful index/removal effects occur, with failed/deferred operations leaving the old associations and unrelated operations independently accounted for. If no eligible source opens a generation, define and test whether generation/space values are null or provided from the caller; do not invent hidden generation creation just to populate them.

## IDEMPOTENCY_ORACLES

Test name: test_reconciliation_is_idempotent_when_reapplied_to_same_previous_current_pair. Apply one exact pair; close process handles; reopen the same generation and apply the same pair again. Compare locations, object/sample rows, search results, generation_id/space_id, committed row count/bytes and vector-file digest. The replay must add no rows/vectors/locations or lifecycle transitions; removed old locators remain absent and repeated removal is removed=false. Both result manifests retain identical previous/current digests. Count SKIPPED_UNCHANGED or REUSED_DUPLICATE as replacement success only after confirming the exact desired locator:digest row.

## LOCATOR_OBSERVATION_SEMANTICS

The approved semantics are: source_sha256 and verified snapshot bytes are content authority; source_locations is a last-observed occurrence projection; association stores captured T_obs metadata without write-time re-stat; pre-association checks are non-atomic guards; later byte reads re-verify expected digest; a stale locator is not MEASURED byte authority; schema stays as-is unless a concrete requirement proves otherwise. Evidence: .orchestration/remaining-work/runs/H3-C02/locator-observation-v2-owner-approval.json:10-24; docs/superpowers/plans/2026-10-04-h3-c02-locator-observation-semantics-implementation-plan.md:15-31.

This changes the prior assumption that a successful locator check, or _upsert_location's fresh stat at commit, proves a continuing path-to-digest association. C03 must order operations for lifecycle safety only; it must not claim that the mutable path still has those bytes. Remove the recorded exact association without requiring media I/O. Any later source-byte consumer verifies the expected digest or uses the immutable verified snapshot/stable handle.

## C02_CANDIDATE_REQUIREMENTS

Do not assume the current repair result. At the exact C02 candidate HEAD, C03 BUILD must verify:

1. Manifest digest is bound end-to-end; indexed bytes come from the verified private snapshot/stable input.
2. Both new-object and duplicate-reuse association paths persist the same captured T_obs values and never re-stat a mutable locator at association-write time.
3. Checks are documented/tested as non-atomic change guards. A stale path cannot substantiate current bytes; later media reads verify expected digest or use the verified snapshot.
4. Failure before association commit retains the prior path:digest association and old active rows; independent entries remain isolated.
5. Successful same-path replacement handles both newly indexed and already-COMPLETE new digests; old digest is deactivated only when its last location is gone.
6. Exact-key removal preserves lock/transaction, last/non-last state, search visibility, repeated-missing-key idempotency, vector prefix, and generation identity across restart.
7. Exact candidate has accepted BUILD_GREEN receipt, tests on that candidate, matching current consumed contracts, and no unresolved load-bearing locator race. Approved T_obs meaning or prior candidate tests alone do not establish acceptance.

At audit base, batch008 records NEEDS_CONTRACT_RECONCILIATION; its prior reviewed candidate was HOLD with open H3-C02-P008-LOCATOR-ASSOCIATION-RACE. The T_obs approval is a separate decision and settles semantics, not implementation.

## POTENTIAL_CONTRACT_DELTAS

- Supplied core v1.0.2/SHA b31… differs from checked-in v1.0.0/SHA 4acf…; exact supplied bytes were not found locally.
- Supplied indexer 8400… and locator semantics 8dc… are absent from checked-in C03 v1.0.0 prompt/registry inputs.
- Complete removal to an empty snapshot cannot be represented by current MultiSourceManifest.
- Same-locator/same-digest revision/provenance change is operationally UNCHANGED per C03 wording; preserve changed identity evidence.
- Changed-path reuse of an already COMPLETE digest may leave the prior digest active under current duplicate branch; require C02 candidate proof or record a dependency Problem. Do not silently change C02/B02 from C03.

## FUTURE_EXCLUSIVE_WRITERS

For later authorized C03 BUILD, one writer owns src/vip_fvs/multi_source_lifecycle.py and tests/vip_fvs/integration/test_multi_source_lifecycle.py. Other agents may be read-only on this candidate. C02/B02 owners alone may edit experiments/persistent_local_index/indexer.py, experiments/persistent_local_index/storage.py, or experiments/persistent_local_index/tests/test_source_lifecycle.py. C03 run receipt belongs under .orchestration/remaining-work/runs/H3-C03/ when BUILD is authorized.

## CODE_REVIEW

READY. Independent review is bound to c602cdca02c3f49e24ea0da9552ae6a81c646cfe. Scope is test-design completeness and evidence discipline only; it is not product-code certification or BUILD authorization. Receipt: docs/agent-runs/run-20261004-h3-c03-prebuild-lifecycle-audit/independent-review.md.

## PROBLEMS

- H3-C02-P008-LOCATOR-ASSOCIATION-RACE is open in the audited C02 receipt.
- Task-supplied core/contract identities differ from checked-in prompt/registry evidence.
- Changed-path replacement to a previously COMPLETE digest needs explicit old-digest deactivation proof.
- Empty-current-manifest behavior is unspecified/unrepresentable.

## PUSH_STATUS

PUSHED_NON_FORCE to origin/codex/h3-c03-prebuild-lifecycle-audit-20261004 after independent review and task-specific checks. The workspace verifier/secret scan reported no tracked-file secret matches; the workspace verifier itself failed on the four checkout/baseline categories recorded in the final receipt. Final fetch equality is confirmed after the last push; canonical main was not mutated.

## NEXT_ACTION

Review the exact oracle artifacts, then reconcile exact core and accepted C02/B02 candidate contracts before authorizing C03 BUILD.
