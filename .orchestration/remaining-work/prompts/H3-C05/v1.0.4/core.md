# H3-C05 — Frozen Core h3-c05-core-v1.0.4

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.

## Goal

Complete read-only natural-language retrieval across the multi-source index and project each hit into a provenance-rich MATCHED, non-binding candidate tied back to the exact multi-source manifest entry.

## Required deliverables

- Create src/vip_fvs/multi_source_retrieval.py with frozen MultiSourceRetrievalCandidate and MultiSourceRetrievalResult values plus retrieve_multi_source(...).
- Query an existing generation through the H1-B product semantic-index/query seam only; do not index, decode, probe, image-embed, refine, edit, render, or mutate source/index state during retrieval.
- Resolve every returned hit to exactly one H3-C01 manifest entry using both exact locator and source_sha256. Reject a hit outside the manifest, a digest/path mismatch, or ambiguous provenance rather than fabricating a revision.
- Candidate records retain query, deterministic rank/score, revision_id, content_id, source locator, source_sha256, generation_id, space_id, source sample pts/timebase, timestamp/thumbnail state, evidence_class=MATCHED, and binding_eligible=False.
- PTS/timebase carried by a hit is a provenance-rich retrieval locator only. C05 must not emit a source_pts interval, frame-accurate edit boundary, MEASURED semantic claim, or editorial decision; exact temporal refinement remains downstream.
- Extend the H3-B05 CLI with a distinct query-multi command (do not redefine query-local) that loads a persisted multi-source manifest and emits deterministic JSON candidate summaries. It must require no source path and perform no re-index.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C04
- HARD_BUILD_DEPENDENCY: H3-B05

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- vip_fvs_retrieval_adapter: `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`
- vip_fvs_semantic_index: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- vip_fvs_coordinator: `18ce7f476a6d3e2ce8565645f57724b291a19ac5`
- vip_fvs_cli: `6e5bcb6295416c1e8975a7f275807e16480f39d8`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

- locator_source_observation_semantics_v1: `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

Locator observations are occurrence observations at T_obs, not content identity, current-path authority, a lease, or proof of atomic binding to a database commit. source_sha256 and verified snapshot bytes remain content authority; later external-media use must verify the exact expected digest. Any MEASURED byte-authority operation must consume those same verified bytes through a private snapshot or a stable file handle whose consumed bytes remain bound to the verified digest; a stable descriptor alone does not prevent in-place mutation, and a separate path hash followed by reopening a mutable path does not prove which bytes were consumed. Missing, unreadable, or mismatching bytes fail closed. Locator metadata alone does not establish a MEASURED media-content claim.

This core is versioned against the exact H3-B05 canonical adoption at main merge commit `1bdf57b423ae84034184b8c4d2c441616c78301f`; the B05 coordinator and CLI outputs are explicit consumed contracts.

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
- src/vip_fvs/semantic_index.py (H3-B04 dependency output)
- src/vip_fvs/coordinator.py (H3-B05 dependency output)
- src/vip_fvs/cli.py (H3-B05 dependency output)
- src/vip_fvs/retrieval_adapter.py
- src/vip_fvs/real_source_service.py
- tests/vip_fvs/integration/test_multi_source_retrieval.py

## Exclusive write domain

- src/vip_fvs/multi_source_retrieval.py
- src/vip_fvs/real_source_service.py
- src/vip_fvs/cli.py
- tests/vip_fvs/integration/test_multi_source_retrieval.py
- .orchestration/remaining-work/runs/H3-C05/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-C05/`; root context receives compact summaries.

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

- At launch reconcile actual H3-B05/C04 dependency heads. If query-local/product seam semantics differ materially from this core, mark DIRTY_BY_CONTRACT_DELTA rather than creating a parallel query engine.
- Dispatch concurrent lanes for candidate/provenance projection, strict manifest hit binding, query-purity instrumentation, and query-multi CLI parsing/output.
- Use exclusive writers for multi_source_retrieval.py, cli.py, real_source_service.py if a thin service hook is necessary, and the integration test. Avoid touching coordinator.py unless the B05 seam requires the minimal named extension.
- Run a separate temporal-evidence critic proving no candidate field/label can be interpreted as an exact edit interval or MEASURED semantic boundary.

## Task-specific frozen contract

- Locator observations do not upgrade retrieval evidence: candidates remain `MATCHED` and `binding_eligible=false`; no `MEASURED` source authority is claimed.

- Retrieval candidate evidence class is MATCHED. binding_eligible is false.
- A sample's source-native PTS/timebase may be retained as a locator/provenance field, but C05 does not convert it into an exact interval or cut.
- Every candidate must resolve through the current manifest to a logical revision/content identity; digest alone is insufficient when identical bytes have multiple custody/locator contexts.
- query-multi is strictly read-only over the existing index and manifest.
- No provider/cloud/model-download/ANN/service path is added; model/runtime use follows the already-approved H1-B local seam.
- Archive-wide quality, throughput, ranking usefulness, and editing suitability remain NOT_OBSERVED until separately measured.

## Focused TDD / verification hooks

- RED: test_multi_source_query_returns_ranked_candidates_bound_to_exact_manifest_revision_and_digest
- RED: test_hit_outside_manifest_or_path_digest_mismatch_refuses
- RED: test_duplicate_digest_at_two_paths_resolves_by_exact_locator_without_collapsing_occurrence_identity
- RED: test_candidates_are_matched_nonbinding_and_preserve_pts_timebase_as_locator_only
- RED: test_query_multi_is_read_only_and_never_indexes_decodes_probes_image_embeds_refines_or_renders
- RED: test_query_multi_cli_requires_manifest_not_source_path_and_emits_deterministic_json
- RED: test_repeated_queries_preserve_generation_space_identity_and_do_not_mutate_index
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_retrieval.py
- Run the B05 product index/query integration regression and current retrieval/local-semantic unit regressions against the combined candidate.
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-C05/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim must bind exact Git/candidate identity and observed test evidence.
