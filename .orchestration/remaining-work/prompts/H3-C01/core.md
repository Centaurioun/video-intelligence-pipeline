# H3-C01 — Frozen Core h3-c01-core-v1.0.0

This is the launch-stable H1-C task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. This H1 is local-first productization; it does not itself authorize protected/archive execution.

## Goal

Generalize the existing one-source FVS provenance boundary into a deterministic, persistable multi-source manifest while preserving locator/revision/content/custody separation and source immutability.

## Required deliverables

- In src/vip_fvs/source_adapter.py add frozen SourceManifestEntry and MultiSourceManifest value types. SourceManifestEntry carries logical revision_id, content_id, source_path locator, source_sha256 byte-equality evidence, selected_stream_index/selection_source, inventory_digest, policy_decision_ref, custody_state, and optional inventory artifact id/payload digest; it does not embed source bytes or probe payloads.
- Add build_multi_source_manifest(bindings) that accepts exact SourceBinding values, requires a non-empty snapshot, rejects duplicate revision IDs and duplicate current locator paths, allows identical content digests at different paths, canonically orders entries by UTF-8 revision_id then locator, and computes a SHA-256 manifest_digest over a closed canonical JSON body with schema version vip_fvs.multi_source_manifest.v1.
- Add save_multi_source_manifest(...) and load_multi_source_manifest(...) using canonical UTF-8 JSON, exact schema/field validation, and digest revalidation. Loading the manifest must not open, probe, hash, decode, or mutate source files.
- Keep inventory_source(...) single-source behavior compatible. Do not route real media through _synthetic_probe and do not synthesize SourceBinding from RealSourceProbeBinding alone; a real path needs a proper upstream inventory/provenance binding.
- Expose enough deterministic manifest lookup helpers for later H3-C02/C05 to resolve one exact entry by locator+digest without treating a path or digest as revision identity.

## Dependencies

- None inside the Frozen Atlas; launch overlay still supplies exact base/reconciliation state.

HARD/SOFT dependency heads are launch-time inputs. Where a predecessor will create or change an interface after this Frozen Core was authored, reconcile its exact dependency head before coding. If the resulting interface violates the frozen semantic assumptions here, mark `DIRTY_BY_CONTRACT_DELTA`; do not silently fork or bypass it.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- vip_fvs_real_source_service: `f90ec1430a83e125f42e88d8a76e7c9d4910fb0f`
- real_source_fvs_reconciliation: `18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`
- vip_fvs_source_adapter: `02971473c5fee65e3018ea2ef06f731dc2ba6be5`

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
- src/vip_fvs/real_source_service.py
- src/vip_fvs/real_source_probe.py
- src/gate0/inventory.py
- src/gate0/contracts/types.py
- tests/vip_fvs/unit/test_source_adapter.py
- tests/vip_fvs/unit/test_real_source_service.py

## Exclusive write domain

- src/vip_fvs/source_adapter.py
- src/vip_fvs/real_source_service.py
- tests/vip_fvs/unit/test_source_adapter.py
- tests/vip_fvs/unit/test_real_source_service.py
- .orchestration/remaining-work/runs/H3-C01/

Persist high-volume worker evidence under `.orchestration/remaining-work/runs/H3-C01/`; root context receives compact summaries.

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

- Dispatch concurrent read-only lanes for canonical identity/provenance invariants, manifest serialization/digest closure, duplicate-path/digest edge cases, and real-vs-synthetic probe boundary review.
- Use one writer for source_adapter.py and one disjoint test writer for test_source_adapter.py. real_source_service.py/test_real_source_service.py are touched only if a minimal compatibility hook is actually required; do not invent one merely to use the allowed path.
- Have one false-green lane prove build/save/load never re-open source bytes and that same digest at two locators remains two occurrences rather than collapsing identity.
- Any proposed real-probe-to-SourceBinding conversion that cannot preserve Gate-0 occurrence/revision/policy semantics is out of scope and must be recorded as a Problem rather than improvised.

## Task-specific frozen contract

- A path/locator is not content identity. A digest proves byte equality only. A logical revision ID remains distinct from both.
- Same bytes at two current paths are two manifest entries/occurrence contexts and may later reuse one indexed object.
- One current manifest may not contain two revisions for the same exact locator; historical revisions belong to prior manifests.
- Manifest persistence is a product orchestration artifact, not a replacement for Gate-0 source_manifest.json or its policy/ArtifactEnvelope semantics.
- Source bytes are immutable; manifest build/save/load never mutates them and load never silently refreshes stale digests.
- RealSourceProbeBinding remains measured technical evidence and is not silently promoted into Gate-0 inventory identity.

## Focused TDD / verification hooks

- RED: test_multi_source_manifest_is_canonically_ordered_and_digest_stable
- RED: test_multi_source_manifest_allows_same_digest_at_distinct_locators_without_collapsing_revision_identity
- RED: test_multi_source_manifest_rejects_duplicate_revision_and_duplicate_current_locator
- RED: test_manifest_round_trip_preserves_closed_fields_and_rejects_tampered_digest_or_extra_fields
- RED: test_manifest_load_does_not_open_or_probe_source_paths
- RED: test_manifest_entry_keeps_locator_revision_content_and_digest_semantics_separate
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_source_adapter.py tests/vip_fvs/unit/test_real_source_service.py
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/gate0/unit/test_identity.py tests/gate0/integration/test_inventory_policy.py
- python -m compileall -q src/vip_fvs/source_adapter.py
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

Persist detailed state under `.orchestration/remaining-work/runs/H3-C01/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim must bind exact Git/candidate identity and observed test evidence.
