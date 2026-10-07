# H3-B04 — Frozen Core h3-b04-core-v1.0.1


Version 1.0.1 updates only the consumed `persistent_index_search` fingerprint from `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2` to `c6159ddd1ddecd79948c7a8d858b52bf2e505c87` after exact H3-B03 candidate `b73416b731b5332d780c56692ee5f42911d1fae8` was accepted. The frozen v1.0.0 core and its launch evidence remain preserved. See `.orchestration/remaining-work/runs/H3-B04/contract-delta-reconciliation-20261007.json`.

This is the launch-stable H1-B task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- the exact evidence/code refs below

Repository/Git evidence wins over chat memory. Historical experiment evidence describes accepted behavior; this H3 must not silently upgrade it to archive-scale, production, provider, benchmark-winner, or Gate-promotion evidence.

## Goal

Introduce one stable product-facing semantic-index seam for FVS callers, isolating persistent_local_index implementation details behind an adapter while preserving current retrieval behavior and provenance.

## Required deliverables

- Create src/vip_fvs/semantic_index.py as the only product-layer module allowed to know the persistent_local_index engine implementation details needed by FVS retrieval.
- Define a small SemanticIndexEngine protocol and a default PersistentLocalSemanticIndexEngine adapter covering build_generation_spec, single-source index, and read-only query operations; re-export/alias only the minimum identity/result types required by current callers.
- Update retrieval_adapter.py and local_semantic.py to consume the stable seam rather than directly importing persistent_local_index indexer/search/model-space implementation modules.
- Preserve existing retrieve(...) and LocalSemanticRuntime/LocalSemanticResult behavior and exact generation_id, space_id, SearchHit provenance/PTS/timebase/rank/score fields.
- No model loading, provider fallback, daemon/service, package relocation, or multi-source behavior is introduced.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-B01
- HARD_BUILD_DEPENDENCY: H3-B03

## Consumed contract fingerprints

- vip_fvs_local_semantic: `851b18616d0b2e338e8221728bcfa5b423462156`
- vip_fvs_retrieval_adapter: `473948ce43ecc41f1b5e68a0208f58b217457fd0`
- persistent_index_attempt4: `279c585d62becee5d369077c063d634fe54524a5`
- persistent_index_model_space: `6d1ec3ff52076e4c3d85c18f1fa4cc81550d7384`
- persistent_index_search: `c6159ddd1ddecd79948c7a8d858b52bf2e505c87`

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
- src/vip_fvs/local_semantic.py
- src/vip_fvs/retrieval_adapter.py
- experiments/persistent_local_index/model_space.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/search.py
- tests/vip_fvs/unit/test_local_semantic.py
- tests/vip_fvs/unit/test_retrieval_adapter.py
- tests/vip_fvs/helpers.py

## Exclusive write domain

- src/vip_fvs/semantic_index.py
- src/vip_fvs/local_semantic.py
- src/vip_fvs/retrieval_adapter.py
- tests/vip_fvs/unit/test_local_semantic.py
- tests/vip_fvs/unit/test_retrieval_adapter.py
- .orchestration/remaining-work/runs/H3-B04/
- tests/vip_fvs/unit/test_semantic_index.py

Persist high-volume findings and worker reports under `.orchestration/remaining-work/runs/H3-B04/` instead of flooding the root context.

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

- Dispatch concurrent read-only lanes for seam/API design, public-behavior compatibility, and import/coupling audit.
- Use exclusive writers: one worker owns semantic_index.py + test_semantic_index.py; one owns retrieval_adapter.py + its tests; one owns local_semantic.py + its tests. Do not let these writers edit each other's files.
- After parallel edits, root integrates and runs one combined compatibility suite. If the seam requires a shared signature adjustment, serialize only that reconciliation step.
- Add a static/import guard proving product callers local_semantic.py and retrieval_adapter.py no longer import persistent_local_index implementation modules directly; semantic_index.py is the intentional adapter boundary.

## Task-specific frozen contract

- This is an adapter-boundary refactor, not an engine relocation.
- SemanticIndexEngine must be injectable for tests/coordination and must not own model acquisition or device selection.
- PersistentLocalSemanticIndexEngine delegates to the already-stabilized B01/B03 engine contracts; it does not fork ranking/index semantics.
- No implicit fake fallback: explicit real runtime remains authoritative and missing real components fail closed.
- Semantic candidate timestamps remain non-binding; source-native exact refinement remains downstream.

## Focused TDD / verification hooks

- RED/GREEN: tests/vip_fvs/unit/test_semantic_index.py for protocol/default-adapter delegation and no hidden model/network behavior.
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_semantic_index.py
- Compatibility tests must compare pre/post generation_id, space_id, hit ordering, score, source digest/path, measured PTS/timebase, thumbnail state, invocation_ref, and fake/real provenance flags for equivalent synthetic inputs.
- Static import assertion: persistent_local_index engine imports appear only in src/vip_fvs/semantic_index.py for this retrieval seam, not in local_semantic.py/retrieval_adapter.py.
- python -m compileall -q src/vip_fvs experiments/persistent_local_index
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-B04/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Bind any success claim to exact candidate Git identity and test evidence.
