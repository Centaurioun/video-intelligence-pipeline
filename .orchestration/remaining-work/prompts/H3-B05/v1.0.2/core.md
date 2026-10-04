# H3-B05 — Frozen Core h3-b05-core-v1.0.2

Complete product-facing single-source local index/query orchestration and CLI surfaces through the B04 semantic-index seam, specifying the required query-local policy/scope provenance contract and authority-source selection/binding rules, without introducing a daemon, remote service, multi-source behavior, or invented trust mechanism.

## Expected deliverables

- Coordinator-level single-source operations separating indexing from querying: `index_local_source(...)` and `query_local_index(...)`, both consuming the B04 `SemanticIndexEngine` seam and explicit checked runtime/semantic-space inputs.
- CLI subcommands `index-local` and `query-local` while preserving existing `run`/`prepare-real`/`resume-real`/`preview-real` commands and their authority semantics.
- Real-mode arguments remain explicit and fail closed; tests may inject/fake the engine/runtime so no real model/media execution is required. There is no implicit fake fallback.
- `query-local` operates read-only on an existing generation and does not require or open a source path; `index-local` performs indexing only and does not run editorial/refinement/render/QC stages.
- Query-local authority provenance contract specification: Real query-local MUST remain fail-closed returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` until an owner-authorized, independently verified authority source is selected, designed, and implemented.
- The query-local contract must enforce, at minimum, the following twelve authority provenance requirements:
  1. Immutable exact authority-source identity: The authority source must resolve to an exact immutable identity (source revision/blob and candidate binding); arbitrary caller-supplied replacement or unkeyed path/text reference is refused.
  2. Proven policy and scope digests: Both `policy_digest` and `scope_digest` must be derived/proven from that resolved authority source, rather than merely accepting 64-hex strings or recomputing an unkeyed envelope hash.
  3. Operation binding: The effective decision must bind specifically to `QUERY_LOCAL` (not prepare, index, retrieve, or a generic stage).
  4. Query digest binding: The effective decision must bind the exact query digest, preventing reuse of query authorization across differing queries.
  5. Exact index and generation identity: The decision must bind the target index identity and generation (or equivalent immutable source membership).
  6. Semantic-space and model identity: The decision must bind the exact semantic-space and model identity.
  7. Authorized run/output boundary: The decision must bind the authorized run/output boundary where applicable.
  8. Source revision membership: The decision must bind source revision membership where the index contract exposes it.
  9. Current validity, expiry, revocation, and local-only checks: The decision must be evaluated at use time for identity/status, `local_only` restriction, expiry timestamp, and revocation. Missing, ambiguous, stale, mismatched, expired, revoked, replayed, or substituted authority must be rejected.
  10. Pre-runtime authority verification: Authority and argument validation must execute before runtime/model construction and before the engine query executes.
  11. Runtime-derived semantic-space comparison: After runtime construction, the runtime-derived semantic-space identity must be compared to the authorized value before issuing the engine query.
  12. Replay and substitution refusal: The query boundary must systematically refuse replay and substitution across query digest, operation, generation/index root, model/space, candidate branch/commit, and policy/scope modifications.
- Preserve existing repairs: revoked authorization fails before runtime (`PILOT_AUTHORIZATION_REVOKED`); malformed engine result fails closed before success construction (`ENGINE_RESULT_MALFORMED` / non-Mapping / missing query key).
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
- .orchestration/remaining-work/runs/H3-B05/reconciliations/query-policy-scope-provenance-v1/owner-decision-proposal.md
- .orchestration/remaining-work/runs/H3-B05/reconciliations/query-policy-scope-provenance-v1/design-decision-record-v1.0.2.md
- .orchestration/remaining-work/runs/H3-B05/problems/H3-B05-QUERY-AUTHORITY-SOURCE-UNRESOLVED.json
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

- When an owner-approved authority source is established by a future authorized task, dispatch independent lanes: coordinator query-auth binding, CLI argument/envelope parsing, and adversarial regression tests across replay/substitution boundaries.
- Give coordinator.py, cli.py, and test_product_index_query.py exclusive writers. Cross-file signature reconciliation is root-owned after those lanes return.
- Use a read-only authority lane to verify that no caller-asserted envelope, unkeyed hash, or mismatched scope can bypass pre-runtime authorization rules.
- Do not extend to directory/multi-source manifests; H1-C owns that.

## Task-specific frozen contract

- Real query-local MUST continue returning `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE` until an owner-authorized authority source is established by a future authorized design and implementation task.
- Do NOT invent or assume a concrete trusted authority source in this milestone (no keys, secrets, signature protocols, authenticated issuers, trust registries, or unapproved owner-approval formats).
- Adversarial checks must verify that changing each accepted envelope field and recomputing `record_digest` cannot authorize a query; test replay refusal across query, operation, source/generation, index, model/space, candidate, and policy/scope.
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
- Adversarial regressions proving fail-closed rejection for revoked authorization, caller-recomputed unkeyed digests, and replay across query, operation, index generation, model/space, and candidate boundaries.
- PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_cli_acceptance.py tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/unit/test_semantic_index.py tests/vip_fvs/unit/test_pilot_authorization.py tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py tests/vip_fvs/adversarial/test_v5_semantic_identity.py tests/vip_fvs/adversarial/test_real_cli_isolation.py
- python -m compileall -q src/vip_fvs
- git diff --check
- python3 scripts/verify-remaining-work-atlas.py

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

- product implementation or source changes in this contract milestone
- runtime query enablement for real mode
- inventing a new trust registry, key, secret, signature protocol, or authenticated issuer
- inventing an unapproved owner-approval record format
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

Allowed terminal statuses include `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA` while authority-source selection remains unresolved. Bind any claim to exact candidate Git identity and test evidence.
