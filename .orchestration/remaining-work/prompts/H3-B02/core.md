# H3-B02 — Frozen Core h3-b02-core-v1.0.0

This is the launch-stable H1-B task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- the exact evidence/code refs below

Repository/Git evidence wins over chat memory. Historical experiment evidence describes accepted behavior; this H3 must not silently upgrade it to archive-scale, production, provider, benchmark-winner, or Gate-promotion evidence.

## Goal

Close the retained v1.x lifecycle gap for explicit removal of a source location so the last remaining location correctly deactivates its old digest and samples without indexing another source.

## Required deliverables

- Add one explicit local lifecycle API: remove_source_location(index_root: Path, spec: GenerationSpec, source_path: Path) -> LocationRemovalResult.
- LocationRemovalResult is a frozen value recording source_path, removed, source_sha256 (or None), and object_superseded.
- Under the existing WriterLock, remove the exact source_locations row transactionally; if another location still references the digest, keep the object/sample rows active; if it was the last location, mark the COMPLETE object SUPERSEDED/active=0 and its samples active=0.
- Removing an unknown location is an idempotent no-op and does not change unrelated objects, samples, committed vector counts, vector bytes, or manifest generation identity.
- Removal performs no source decode, image/text embedding, FFmpeg/ffprobe call, vector append/truncate, or thumbnail regeneration.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-B01

## Consumed contract fingerprints

- persistent_index_terminal: `3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- persistent_index_indexer: `b61db24259cf53f76b687ea572c24bee0037295b`
- persistent_index_storage: `c95c180dc44abc59590249880d3162cc8aab7b56`

If a consumed fingerprint changes, mark this packet `DIRTY_BY_CONTRACT_DELTA` and reconcile it; do not silently rewrite the Frozen Core.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md#blob=3a799fdc1c928a7b04a8f55c05ad098a80878bcd
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md#blob=279c585d62becee5d369077c063d634fe54524a5
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/tests/test_indexer.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py
- experiments/persistent_local_index/tests/test_search.py

## Exclusive write domain

- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/tests/test_indexer.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py
- .orchestration/remaining-work/runs/H3-B02/

Persist high-volume findings and worker reports under `.orchestration/remaining-work/runs/H3-B02/` instead of flooding the root context.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: launch all genuinely independent, dependency-safe H4 lanes in the same wave.
- `ROOT_IS_CONTROL_PLANE`: root schedules/integrates/verifies; delegate substantive work when ownership is clean.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: close terminal children and refill useful capacity immediately.
- `EXCLUSIVE_WRITER_OWNERSHIP`: never assign the same path to two active writers; read-only agents may inspect shared immutable state.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not create reviewer-after-every-inner-task loops merely because subagents are used.
- Behavior changes use TDD; unexpected failures use systematic-debugging; completion claims use verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: after BUILD_GREEN, persist exact candidate generation and enqueue one feature-level requesting-code-review job on VERIFY.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: review may block this candidate's convergence but must not stop unrelated Atlas BUILD.

## H4 decomposition guidance

- Dispatch concurrent read-only lanes for the SQL/location-reference state machine, idempotency/unrelated-state tests, and side-effect audit (no decode/embed/vector mutation).
- Use one product writer for the lifecycle API because indexer.py/storage.py share the transaction contract. Test writers may work concurrently only on disjoint test files.
- Run a separate search-visibility checker after the implementation: removing one alias must leave hits visible; removing the last alias must exclude the old object's rows.
- Do not add directory-diff reconciliation, inventory crawling, tombstone services, or multi-source orchestration; H1-C owns those.

## Task-specific frozen contract

- Use the same location-key convention already stored by _upsert_location; do not silently introduce a different resolve/symlink canonicalization policy in this H3.
- Deletion changes lifecycle/activity metadata only; committed vector rows remain append-only historical storage.
- When the last location disappears, source_objects state becomes SUPERSEDED and active=0 and all its samples become active=0 in the same controlled transaction.
- A non-last alias removal must never deactivate a still-referenced digest.
- Reactivation/reindex policy beyond current index_one_source behavior is not redesigned here unless a focused correctness test proves a required minimal fix.

## Focused TDD / verification hooks

- RED: test_remove_nonlast_duplicate_location_keeps_object_and_samples_active
- RED: test_remove_last_location_supersedes_object_and_deactivates_samples
- RED: test_remove_unknown_location_is_idempotent_and_preserves_counts
- RED: test_remove_location_does_not_decode_embed_or_mutate_vector_prefix
- RED: test_remove_location_under_writer_lock_preserves_manifest_and_generation_identity
- RED: test_removed_last_location_is_not_searchable_but_nonlast_alias_remains_searchable
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_search.py
- git diff --check

For behavior changes: meaningful RED first, confirm it is a behavioral/API RED rather than environment/collection failure, implement the smallest authorized fix, then focused GREEN. Keep independent reference/oracle tests independent from production logic.

## Failure policy

- Routine project-local prerequisite recovery follows resource-policy v5 unless this narrower task forbids the activity.
- Do not add a new runtime dependency merely to avoid using the existing local-file design; any dependency change must be justified and recorded as a contract delta.
- Unexpected failures: systematic-debugging before a fix.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- After bounded exhaustion, PARK only affected descendants and continue unrelated READY work.
- Authority/provenance/evidence-integrity failures fail closed.
- Do not ask the owner to adjudicate ordinary implementation/test choices already fixed by this core.

## Prohibited scope

- canonical-main integration or merge
- protected/archive-media traversal or execution
- new real-media indexing/semantic execution unless an exact current source authorization is separately supplied
- provider/cloud inference or transport
- model/checkpoint download or silent model-family/runtime substitution
- production render/export/publication/distribution
- Gate promotion or benchmark-winner claims
- ANN/vector database, Redis/Kafka, durable queue, distributed writer, model daemon, or local service introduced without measured need and a separately approved design
- wholesale relocation/rename of experiments/persistent_local_index merely to make it look product-owned
- semantic timestamp promotion to exact edit boundary
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-B02/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Bind any success claim to exact candidate Git identity and test evidence.
