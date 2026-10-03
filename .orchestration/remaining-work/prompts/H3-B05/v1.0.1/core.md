# H3-B05 — Frozen Core h3-b05-core-v1.0.1

This is the launch-stable H1-B task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- the exact evidence/code refs below

Repository/Git evidence wins over chat memory. Historical experiment evidence describes accepted behavior; this H3 must not silently upgrade it to archive-scale, production, provider, benchmark-winner, or Gate-promotion evidence.

## Goal

Complete product-facing single-source local index/query orchestration and CLI surfaces through the B04 semantic-index seam, without introducing a daemon, remote service, or multi-source behavior.

## Required deliverables

- Add coordinator-level single-source operations that separate indexing from querying: index_local_source(...) and query_local_index(...), both consuming the B04 SemanticIndexEngine seam and explicit checked runtime/semantic-space inputs.
- Add CLI subcommands index-local and query-local while preserving existing run/prepare-real/resume-real/preview-real commands and their authority semantics.
- Real-mode arguments remain explicit and fail closed; tests may inject/fake the engine/runtime so no real model/media execution is required. There is no implicit fake fallback.
- query-local operates read-only on an existing generation and does not require or open a source path; index-local performs indexing only and does not run editorial/refinement/render/QC stages.
- Return compact deterministic JSON summaries with generation/space identity and counts/hits/provenance sufficient for later H1-C composition.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-B04

## Consumed contract fingerprints

- vip_fvs_coordinator: `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e`
- vip_fvs_retrieval_adapter: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
- vip_fvs_semantic_index: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`
- vip_fvs_cli: `821bcd239baa60d5feae77bf55db2aa8489a07c3`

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
- src/vip_fvs/semantic_index.py
- src/vip_fvs/retrieval_adapter.py
- src/vip_fvs/coordinator.py
- src/vip_fvs/cli.py
- tests/vip_fvs/integration/test_cli_acceptance.py
- tests/vip_fvs/unit/test_coordinator.py
- tests/vip_fvs/integration/test_product_index_query.py

## Exclusive write domain

- src/vip_fvs/cli.py
- src/vip_fvs/coordinator.py
- tests/vip_fvs/integration/test_product_index_query.py
- .orchestration/remaining-work/runs/H3-B05/

Persist high-volume findings and worker reports under `.orchestration/remaining-work/runs/H3-B05/` instead of flooding the root context.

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

- Dispatch three independent lanes immediately after reading the B04 seam: coordinator API/tests, CLI parser/dispatch tests, and end-to-end orchestration contract tests using an injected fake engine/runtime.
- Give coordinator.py, cli.py, and test_product_index_query.py exclusive writers. Cross-file signature reconciliation is root-owned after those lanes return.
- Use a read-only authority lane to verify the new commands cannot bypass current explicit-real-runtime/model authorization rules and do not trigger editorial/render stages.
- Do not extend to directory/multi-source manifests; H1-C owns that.

## Task-specific frozen contract

- Use the stable B04 semantic-index seam; do not directly restore/import historical persistent_local_index.cli or create a second semantic engine path.
- No background process, daemon, local HTTP service, provider call, ANN/vector DB, or model-lifetime optimization.
- No multi-source behavior in this H3.
- Real runtime/model use remains explicit and already-local; no download and no fake fallback.
- Index/query summaries are product orchestration records, not evidence that semantic timestamps are exact edit boundaries or that Gate-1/2 outcomes are complete.

## Focused TDD / verification hooks

- RED/GREEN coordinator tests for index_local_source and query_local_index with injected SemanticIndexEngine; assert indexing and querying are independently callable.
- CLI parser/dispatch tests for index-local and query-local, including missing required real-mode inputs, explicit fake/test mode, deterministic JSON output, and no regression of existing commands.
- tests/vip_fvs/integration/test_product_index_query.py: index once through injected/synthetic seam, then issue repeated query calls without re-index/media work and verify stable generation/space/hit provenance.
- Assert query-local has no source-path requirement and does not call index/decode/image-embed path; assert index-local does not call refinement/editorial/render/QC.
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/integration/test_cli_acceptance.py tests/vip_fvs/integration/test_product_index_query.py
- python -m compileall -q src/vip_fvs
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-B05/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Bind any success claim to exact candidate Git identity and test evidence.
