# H3-C03 — Frozen Core h3-c03-core-v1.0.2

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.

## Goal

Implement deterministic incremental add/change/remove reconciliation between multi-source manifest snapshots, including last-location deactivation and safe same-digest moves.

## Required deliverables

- Create src/vip_fvs/multi_source_lifecycle.py with a deterministic plan_multi_source_reconciliation(previous, current) operation plan keyed by exact current locator strings while preserving each entry's revision/content/digest identity.
- Classify each locator as UNCHANGED, ADDED, CHANGED, or REMOVED. Same locator+same digest is unchanged; same locator+different digest is changed; identical digest on a new locator is still an added location and may be duplicate-reused by the engine.
- Apply ADDED/CHANGED operations before REMOVED operations. For a same-digest A→B move, B must become a live location before A is removed so the object never becomes spuriously unreferenced/superseded.
- Use H3-C02 indexing for ADDED/CHANGED and the H3-B02 exact location-removal lifecycle for REMOVED paths. A changed path is indexed in place and is not separately removed first.
- Before each removal, honor dependency safety: if that removal relies on a replacement/alias addition with the same prior digest, defer the removal unless the replacement operation succeeded/reused. Unrelated removals may continue.
- Return an immutable reconciliation result containing the deterministic plan, per-operation dispositions, deferred removals, previous/current manifest digests, generation/space identity, and no hidden state mutation.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C02
- HARD_BUILD_DEPENDENCY: H3-B02

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- persistent_index_terminal: `3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- persistent_index_indexer: `8400a3fb52945a539995b041f72f1c1370f64d40`
- persistent_index_storage: `c95c180dc44abc59590249880d3162cc8aab7b56`

- locator_source_observation_semantics_v1: `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

Locator observations are occurrence observations at T_obs, not content identity, current-path authority, a lease, or proof of atomic binding to a database commit. source_sha256 and verified snapshot bytes remain content authority; later external-media use must verify the exact expected digest. Any MEASURED byte-authority operation must consume those same verified bytes through a private snapshot or a stable file handle whose consumed bytes remain bound to the verified digest; a stable descriptor alone does not prevent in-place mutation, and a separate path hash followed by reopening a mutable path does not prove which bytes were consumed. Missing, unreadable, or mismatching bytes fail closed. Locator metadata alone does not establish a MEASURED media-content claim.

A changed consumed fingerprint invalidates this core until reconciled.

## Read scope

- docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md#blob=8dcbaaff709457652c9bc46ccf627f3854ae4f66

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md#blob=3a799fdc1c928a7b04a8f55c05ad098a80878bcd
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md#blob=279c585d62becee5d369077c063d634fe54524a5
- src/vip_fvs/source_adapter.py
- src/vip_fvs/multi_source_index.py
- src/vip_fvs/real_source_service.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/storage.py
- tests/vip_fvs/integration/test_multi_source_lifecycle.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py

## Exclusive write domain

- src/vip_fvs/real_source_service.py
- src/vip_fvs/multi_source_lifecycle.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/storage.py
- tests/vip_fvs/integration/test_multi_source_lifecycle.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py
- .orchestration/remaining-work/runs/H3-C03/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-C03/`; root context receives compact summaries.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: launch all genuinely independent dependency-safe H4 lanes in the same wave.
- `ROOT_IS_CONTROL_PLANE`: root schedules, integrates, verifies, and adjudicates; delegable substantive work belongs in children.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: refill useful capacity as soon as children terminate.
- `EXCLUSIVE_WRITER_OWNERSHIP`: no two active writers own the same path; read-only workers may inspect shared immutable state.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not impose reviewer-after-every-inner-task sequencing.
- Use TDD for behavior changes, systematic-debugging for unexpected failures, and verification-before-completion for success claims.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN enqueues one feature-level requesting-code-review job bound to the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: review/repair may block this candidate's convergence but not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch concurrent lanes for pure manifest-diff planning, add/change-before-remove execution ordering, duplicate/move dependency safety, and last-location visibility tests.
- Use one writer for multi_source_lifecycle.py. Give indexer.py/storage.py to at most one repair writer only if the already-approved B02 API exposes a genuine defect; do not fork lifecycle semantics in C03.
- A dedicated adversarial lane should inject a failed replacement during same-digest move and prove the old location is not removed, while an unrelated safe removal can still proceed.
- Keep all tests generated/synthetic and local; no archive scanning or actual model execution.

## Task-specific frozen contract

- Operational diff uses exact locator equality only; do not introduce a new resolve/symlink canonicalization policy in this H3.
- Revision ID and digest are never inferred from path changes. Current manifest entries supply the new identity/provenance.
- Add/change-before-remove is load-bearing for duplicate-byte move reuse.
- A removal that could make a digest unavailable is dependency-gated on any required replacement success; unrelated lifecycle operations remain isolated.
- Committed vector rows remain append-only historical storage; removal changes active/location metadata, not vector byte history.
- No background watcher, filesystem monitor, or automatic archive discovery is introduced.

## Focused TDD / verification hooks

- RED: test_manifest_delta_classifies_unchanged_added_changed_removed_deterministically
- RED: test_same_digest_move_adds_new_location_before_removing_old_location
- RED: test_failed_same_digest_replacement_defers_old_location_removal
- RED: test_unrelated_removal_can_complete_when_another_addition_fails
- RED: test_changed_path_indexes_new_digest_without_pre_removing_old_location
- RED: test_last_location_removal_supersedes_object_and_hides_samples_after_successful_reconciliation
- RED: test_nonlast_duplicate_removal_keeps_digest_active_and_searchable
- RED: test_reconciliation_is_idempotent_when_reapplied_to_same_previous_current_pair
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_lifecycle.py experiments/persistent_local_index/tests/test_source_lifecycle.py
- git diff --check

For each behavior change: establish a meaningful RED caused by missing/broken behavior, not environment/collection failure; implement the smallest authorized change; run focused GREEN; then run the stated regressions. Never weaken an oracle merely to pass.

## Failure policy

- Routine local prerequisite recovery follows current resource-policy v5; do not add infrastructure merely to make tests convenient.
- Unexpected failure uses systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- After bounded exhaustion, PARK only affected descendants; continue unrelated READY work.
- Authority/provenance/source-integrity failures fail closed.
- Do not ask the owner to decide ordinary implementation choices already frozen here.

## Prohibited scope

- canonical-main integration or merge
- protected/archive-media scanning, indexing, retrieval, decode, probe, or editing unless separately and currently authorized for exact sources/scope
- provider/cloud inference or transport
- model/checkpoint/weights download or silent model/runtime substitution
- production render/export/publication/distribution
- Gate promotion, benchmark-winner claims, or archive-scale readiness claims
- semantic/model timestamps treated as exact edit boundaries
- seconds-times-nominal-FPS inference for VFR/source-frame work
- ANN/vector database, Redis/Kafka, daemon, local HTTP service, durable external queue, or distributed writer without separate measured justification/design
- source mutation, rewrite, canonicalization, deletion, or cleanup
- destructive Git: hard reset, git clean, force push, reflog/prune/destructive worktree cleanup

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-C03/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim must bind exact Git/candidate identity and observed test evidence.
