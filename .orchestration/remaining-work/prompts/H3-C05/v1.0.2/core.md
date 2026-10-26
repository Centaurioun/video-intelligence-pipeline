# H3-C05 — Frozen Core h3-c05-core-v1.0.2

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.


## Owner-adopted v1.0.2 consumed-contract clarification (2026-10-26)

**ADOPTED for contract/version-reference preparation only. No source implementation or launch authority.** The Repository Owner explicitly adopted the exact successor interpretation in PR #220; the original v1.0.1 Core remains immutable and historically valid. This document is an additive normative successor, not permission to run the archive, acquire models or promote a Gate.

- The `query-multi` producer is `SemanticIndexEngine.build_generation_spec(space)` followed by read-only `SemanticIndexEngine.query(index_root, spec, texts, text_embedder, *, top_k)` through `retrieve_multi_source` and the persisted multi-source manifest. Existing `query-multi` and `query-local` remain separate CLI operations.
- **Do not use `retrieval_adapter.retrieve` in `query-multi`**: it obtains a source and calls `index_source` before querying. `coordinator.query_local_index` is an additive separate API, not a mandatory C05 dependency.
- Resolve every hit against exactly one persisted manifest occurrence using exact source locator spelling **and** source digest. Preserve revision/content identity, query order, rank, finite score, generation/semantic-space identity and manifest provenance; duplicate content at distinct locators does not collapse occurrence identity. Refuse ambiguity, missing manifests, unmatched locators or digest mismatches.
- Output evidence is `MATCHED` and nonbinding (`binding_eligible=False`). Native PTS/timebase are only sample locators, not measured cut boundaries, semantic intervals or editing decisions. No model timestamp promotion and never nominal-FPS conversion for VFR.
- This query-only operation does not open source media, re-index, decode, probe, image-embed, refine, edit or render. Live permission-token revalidation and cryptographic index-generation-to-corpus-snapshot coupling are **NOT_OBSERVED**, and are not new requirements silently introduced by this revision.
- Consumed producer Git-blob fingerprints: `vip_fvs_retrieval_adapter=0f0268d83da4ff6c06c45ad54d85070071d6e155`, `vip_fvs_coordinator=1696b31afc58d83269389f025759b2ef7dba7670`; `vip_fvs_semantic_index=e81fd15ee243b59b02bace14131c9d6b39b66701`, `canonical_contracts=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` are unchanged.
- Hard dependencies C04 and B05 retain their full independent build/verification and current-main reconciliation gates. This contract adoption alone **does not make C05 READY**, certify a historical candidate's ancestry, or grant C05 source writes. Fresh signed task grant, exact dependency/lease checks and separate implementation scope are required.

## Goal

Complete read-only natural-language retrieval across the multi-source index and project each hit into a provenance-rich MATCHED, non-binding candidate tied back to the exact multi-source manifest entry.

## Required deliverables

- Verify or, only under a separate bounded source grant, complete the existing src/vip_fvs/multi_source_retrieval.py MultiSourceRetrievalCandidate / MultiSourceRetrievalResult / retrieve_multi_source(...) contract. Do not create a competing retrieval implementation.
- Query an existing generation through the H1-B product semantic-index/query seam only; do not index, decode, probe, image-embed, refine, edit, render, or mutate source/index state during retrieval.
- Resolve every returned hit to exactly one H3-C01 manifest entry using both exact locator and source_sha256. Reject a hit outside the manifest, a digest/path mismatch, or ambiguous provenance rather than fabricating a revision.
- Candidate records retain query, deterministic rank/score, revision_id, content_id, source locator, source_sha256, generation_id, space_id, source sample pts/timebase, timestamp/thumbnail state, evidence_class=MATCHED, and binding_eligible=False.
- PTS/timebase carried by a hit is a provenance-rich retrieval locator only. C05 must not emit a source_pts interval, frame-accurate edit boundary, MEASURED semantic claim, or editorial decision; exact temporal refinement remains downstream.
- Preserve and test the existing distinct query-multi CLI command (do not redefine query-local); require a persisted multi-source manifest, deterministic JSON, no source argument and no indexing.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-C04
- HARD_BUILD_DEPENDENCY: H3-B05

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- vip_fvs_retrieval_adapter: `0f0268d83da4ff6c06c45ad54d85070071d6e155`
- vip_fvs_semantic_index: `e81fd15ee243b59b02bace14131c9d6b39b66701`
- vip_fvs_coordinator: `1696b31afc58d83269389f025759b2ef7dba7670`
- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

A changed consumed fingerprint invalidates this core until reconciled.

## Read scope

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
