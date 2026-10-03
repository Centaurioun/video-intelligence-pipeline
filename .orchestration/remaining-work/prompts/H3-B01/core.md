# H3-B01 — Frozen Core h3-b01-core-v1.0.0

This is the launch-stable H1-B task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- the exact evidence/code refs below

Repository/Git evidence wins over chat memory. Historical experiment evidence describes accepted behavior; this H3 must not silently upgrade it to archive-scale, production, provider, benchmark-winner, or Gate-promotion evidence.

## Goal

Stabilize the existing persistent local semantic-index engine contracts in place—semantic-space identity, generation identity, persistence authority, writer lifecycle, and incremental index invariants—without relocating the engine or adding infrastructure.

## Required deliverables

- Freeze and test the existing SemanticSpace / GenerationSpec identity contract, including deterministic space_id/generation_id and fail-closed manifest compatibility.
- Freeze and test SQLite as authority for committed row count/vector bytes, manifest as mirror, append-only committed vector prefix, writer-lock semantics, and crash-tail recovery.
- Freeze and test source lifecycle invariants already supported: unchanged skip, duplicate-byte location reuse, changed-path publish-after-COMPLETE, stale IN_PROGRESS redo, per-source failure isolation, and source-byte immutability.
- Expose no new backend/service abstraction in this H3; the engine stays under experiments/persistent_local_index and B04 later creates the product-facing seam.
- Produce compact engine-contract evidence under the task run-state directory and a BUILD_GREEN candidate if all focused regressions pass.

## Dependencies

- None inside the Frozen Atlas; launch overlay still supplies exact base/reconciliation state.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- persistent_index_terminal: `3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- persistent_index_indexer: `b61db24259cf53f76b687ea572c24bee0037295b`
- persistent_index_storage: `c95c180dc44abc59590249880d3162cc8aab7b56`
- persistent_index_model_space: `6d1ec3ff52076e4c3d85c18f1fa4cc81550d7384`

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
- experiments/persistent_local_index/model_space.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/tests/test_model_space.py
- experiments/persistent_local_index/tests/test_storage.py
- experiments/persistent_local_index/tests/test_indexer.py
- experiments/persistent_local_index/tests/test_source_lifecycle.py

## Exclusive write domain

- experiments/persistent_local_index/model_space.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/tests/
- .orchestration/remaining-work/runs/H3-B01/

Persist high-volume findings and worker reports under `.orchestration/remaining-work/runs/H3-B01/` instead of flooding the root context.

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

- Start with concurrent read-only lanes for semantic/generation identity, storage/commit authority, index lifecycle, and existing regression inventory.
- After the shared invariant matrix is frozen, use independent writer lanes only where ownership is genuinely disjoint: model_space.py + its tests, storage.py + storage tests, indexer.py + indexer/lifecycle tests. If a change crosses those boundaries, serialize that specific change rather than all work.
- Use a separate read-only false-green lane to challenge manifest/SQLite/vector-prefix authority and unchanged/duplicate/change lifecycle claims.
- Do not turn this into a package migration. If stable product API isolation is needed, record it for H3-B04 rather than moving modules here.

## Task-specific frozen contract

- SemanticSpace is the identity authority; path/directory naming is not model identity.
- GenerationSpec identity includes semantic space plus frozen sampling policy.
- SQLite committed row/vector-byte state is authoritative; manifest is a mirror and may be repaired only under the existing writer rules.
- Vector file shorter than committed bytes fails closed; longer uncommitted tail may be truncated only on the controlled writer path.
- Single-writer fcntl.flock remains the current local mechanism; do not generalize to distributed locking.
- The known last-location-removal gap is NOT solved here; H3-B02 owns it.

## Focused TDD / verification hooks

- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_model_space.py
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_storage.py
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_source_lifecycle.py
- Focused contract tests must prove deterministic generation/space identity, fail-closed sibling-space mismatch, SQLite/manifest/vector-prefix agreement, WriterLock exclusivity, tail reconciliation, unchanged skip, duplicate reuse, changed-source activation, failure isolation, and no source mutation.
- Run the currently collectible persistent-index non-model regression subset after focused GREEN; report actual pass/skip counts rather than hard-coding historical totals.
- python -m compileall -q experiments/persistent_local_index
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-B01/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Bind any success claim to exact candidate Git identity and test evidence.
