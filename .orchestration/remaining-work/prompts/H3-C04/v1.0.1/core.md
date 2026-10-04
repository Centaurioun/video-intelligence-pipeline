# H3-C04 — Frozen Core h3-c04-core-v1.0.1

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.

## Goal

Make multi-source reconciliation restartable and crash-recoverable with a deterministic local file-backed journal, relying on existing persistent-index idempotency/tail recovery rather than a daemon or queue.

## Required deliverables

- Create src/vip_fvs/multi_source_recovery.py with a closed-schema MultiSourceRunJournal and operation records derived from the exact previous/current manifest digests, generation_id, space_id, and the H3-C03 deterministic operation plan.
- Derive stable operation IDs from canonical action+locator+old/new digest/revision inputs. Persist the journal canonically with atomic temp-write -> fsync -> os.replace semantics; never treat a partially written JSON file as current state.
- Implement start/resume orchestration that validates the exact manifest pair and generation/space identity before reuse. A changed manifest/space/generation refuses rather than attaching to the old journal.
- Completed operation IDs are never intentionally rerun. If a crash occurs after an operation side effect but before its COMPLETE journal write, replay that still-pending operation and rely on the H1-B/C03 idempotent add/change/remove semantics to converge safely.
- Before each writer resume, retain the existing SQLite-authoritative vector-tail reconciliation rules; do not duplicate or weaken them in the journal layer.
- Persist failures/deferred operations as explicit journal state; no external queue, daemon, database, scheduler, or background worker is created.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C03

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- persistent_index_terminal: `3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- persistent_index_storage: `c95c180dc44abc59590249880d3162cc8aab7b56`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`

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
- src/vip_fvs/multi_source_index.py
- src/vip_fvs/multi_source_lifecycle.py
- src/vip_fvs/real_source_service.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/indexer.py
- tests/vip_fvs/integration/test_multi_source_recovery.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py

## Exclusive write domain

- src/vip_fvs/real_source_service.py
- src/vip_fvs/multi_source_recovery.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/indexer.py
- tests/vip_fvs/integration/test_multi_source_recovery.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py
- .orchestration/remaining-work/runs/H3-C04/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-C04/`; root context receives compact summaries.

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

- Dispatch concurrent lanes for journal schema/canonical persistence, operation-ID determinism, crash-point/replay tests, and persistent-index tail-recovery integration.
- Use one writer for multi_source_recovery.py. storage.py/indexer.py are read-only unless a focused test exposes a real predecessor defect; any repair must retain exclusive ownership and produce a new dependency candidate generation.
- Shard crash tests at before-action, after-side-effect-before-journal, after-journal, and corrupted/stale-journal boundaries.
- Do not implement resource-policy scheduling in product code; resource-policy v5 governs orchestration outside this journal.

## Task-specific frozen contract

- The journal is a rebuild/resume control artifact, not scientific evidence and not a durable distributed queue.
- Exact candidate generation is manifest-pair + generation/space bound; stale journals do not float to new inputs.
- Crash ambiguity after side effect/before journal completion is resolved by idempotent replay, not by guessing whether the prior action happened.
- SQLite remains authoritative for committed vector bytes/rows; the multi-source journal never rewrites that authority.
- No long-running service/process is required for restartability.

## Focused TDD / verification hooks

- RED: test_run_journal_operation_ids_and_bytes_are_deterministic
- RED: test_resume_refuses_manifest_generation_or_space_mismatch
- RED: test_crash_before_action_replays_once
- RED: test_crash_after_side_effect_before_complete_record_converges_idempotently
- RED: test_completed_operation_is_not_rerun_on_resume
- RED: test_corrupt_or_partial_journal_fails_closed
- RED: test_vector_tail_recovery_remains_sqlite_authoritative_before_resume
- RED: test_failed_and_deferred_operations_remain_explicit_and_resumable
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_recovery.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_storage.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-C04/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim must bind exact Git/candidate identity and observed test evidence.
