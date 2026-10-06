# H3-C02 — Frozen Core h3-c02-core-v1.0.2

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.

## Goal

Implement deterministic multi-source indexing from an explicit H3-C01 manifest, delegating semantic/index behavior to the stabilized H1-B product seam while preserving duplicate-byte reuse and per-source failure isolation.

## Required deliverables

- Create src/vip_fvs/multi_source_index.py with frozen per-source and run result values and an index_multi_source_manifest(...) orchestration entry point.
- Consume only the explicit MultiSourceManifest; do not crawl a directory or discover extra files inside this H3. Process entries in manifest canonical order.
- Require an explicit source-use authorization/check seam with no permissive default before any source is read/indexed. Product code must not manufacture permission from the manifest's discovery policy reference.
- Immediately before each index operation, verify the current local source is a regular file and its SHA-256 equals the manifest entry. A mismatch/refusal for one entry must not corrupt or invalidate already-COMPLETE unrelated entries.
- Delegate generation/semantic-space/index mechanics to the H3-B04 stable SemanticIndexEngine seam. Preserve underlying INDEXED/SKIPPED_UNCHANGED/REUSED_DUPLICATE behavior; same bytes at a second locator must reuse the existing row range without re-embedding when the engine reports that disposition.
- Return deterministic manifest_digest/generation_id/space_id plus one result per manifest entry; no query/refinement/editorial/render work occurs here.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C01
- HARD_BUILD_DEPENDENCY: H3-B01
- HARD_BUILD_DEPENDENCY: H3-B02
- HARD_BUILD_DEPENDENCY: H3-B04

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- persistent_index_terminal: `3a799fdc1c928a7b04a8f55c05ad098a80878bcd`
- vip_fvs_retrieval_adapter: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
- vip_fvs_semantic_index: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- vip_fvs_real_source_service: `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f`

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
- src/vip_fvs/semantic_index.py (H3-B04 dependency output; exact launch-time contract comes from dependency head)
- src/vip_fvs/retrieval_adapter.py
- src/vip_fvs/real_source_service.py
- experiments/persistent_local_index/indexer.py
- experiments/persistent_local_index/storage.py
- tests/vip_fvs/integration/test_multi_source_indexing.py
- experiments/persistent_local_index/tests/test_indexer.py

## Exclusive write domain

- src/vip_fvs/real_source_service.py
- src/vip_fvs/multi_source_index.py
- experiments/persistent_local_index/indexer.py
- tests/vip_fvs/integration/test_multi_source_indexing.py
- experiments/persistent_local_index/tests/test_indexer.py
- .orchestration/remaining-work/runs/H3-C02/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-C02/`; root context receives compact summaries.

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

- At launch, reconcile the actual H3-B01/B02/B04 dependency heads against the semantic assumptions in this core. If the stable engine seam cannot provide single-source index disposition/generation/space identity without bypassing authority, mark DIRTY_BY_CONTRACT_DELTA.
- Dispatch concurrent lanes for orchestration/result types, authorization+source-digest preflight, duplicate/reuse integration behavior, and per-source failure isolation.
- Use exclusive writers for multi_source_index.py, real_source_service.py if needed for a thin caller hook, and the two test files. Do not let C02 become a second persistent-index implementation.
- Use injected/synthetic engine seams for the product orchestration tests; actual real/protected media and real model execution are not part of this build packet.

## Task-specific frozen contract

- The manifest is an explicit snapshot, not an authorization. A required authorization/check seam has no allow-by-default implementation.
- No implicit directory traversal or glob expansion; H3-C01 manifest membership is the complete source set for this operation.
- Before index use, current bytes must still match the manifest digest. Do not silently refresh the manifest.
- Duplicate-byte reuse is delegated to the stabilized engine; do not create a second digest-to-row registry.
- Per-source failure isolation means failures are explicit result rows; it does not permit continuing through an authority/integrity defect that affects the shared engine/generation as a whole.
- Semantic/index generation identity remains rebuildable projection identity, never source identity.

## Focused TDD / verification hooks

- RED: test_multi_source_index_processes_exact_manifest_order_only
- RED: test_multi_source_index_requires_explicit_authorizer_before_source_or_engine_access
- RED: test_source_digest_change_refuses_that_entry_without_touching_unrelated_complete_entries
- RED: test_duplicate_bytes_at_second_locator_preserve_reused_duplicate_disposition_and_row_range
- RED: test_one_source_failure_is_recorded_and_later_independent_entries_continue
- RED: test_multi_source_index_returns_one_result_per_manifest_entry_with_generation_and_space_identity
- RED: test_multi_source_index_never_queries_refines_renders_or_mutates_source_bytes
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py experiments/persistent_local_index/tests/test_indexer.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-C02/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim must bind exact Git/candidate identity and observed test evidence.
