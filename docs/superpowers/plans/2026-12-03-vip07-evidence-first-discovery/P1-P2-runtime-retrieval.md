# VIP-07 P1–P2 Runtime Admission and Shared Retrieval Implementation Plan

> For agentic workers: use PARALLEL_PORTFOLIO lanes after P0 admission. P1 owns runtime/profile code; P2 owns CLI/MCP adapters and trusted parity. No overlapping writers on shared contracts.

**Goal:** Admit EG2 as an explicit offline local runtime and expose compatible retrieval evidence through direct CLI and independent MCP.

**Architecture:** Reuse the persistent local index, explicit runtime/representation admission and shared discovery handlers. Add a distinct EG2 adapter informed by the spike; preserve synthetic and historical SigLIP/SigLIP2 profiles as separate semantic spaces. CLI and MCP call the same core and initialize independently at process startup.

**Tech Stack:** Existing Python VIP FVS package, persistent local index contracts, spike model/media/profile references, MCP stdio server, existing database/index and tests.

**Spec:** Approved design §§5–6 and §11.

## Global Constraints

- P1/P2 code begins only from the P0-admitted successor SHA.
- Synthetic mode stays explicit and isolated from real model/index state.
- No per-request model selection, downloads, network fallback, cloud/provider, or silent synthetic fallback.
- Preserve semantic-space, vector dimension, normalization, model and processor identity; incompatible vectors require a distinct generation.
- Keep source-native PTS/timebase separate from semantic/model timestamps.
- No real inference or model artifact access without a grant naming that activity.

## Review Focus

- Partial/corrupt local assets and unavailable device fail before request handling; test startup refusals without real weights.
- Video processing preserves frame order, PTS and processor retention; test fake frame sequences with reorder/drop behavior.
- Existing SigLIP/SigLIP2 indexes cannot pass EG2 admission; test family/revision/preprocessing mismatch.
- MCP startup works without desktop process; synthetic stdio server integration test.
- Cross-interface opaque IDs may differ; trusted verifier compares occurrence, revision, content, stream, time evidence, representation, evidence class and policy without leaking private mappings.

## Verified Reuse and Planned File Map

Accepted candidate 8fcae9665f34b6952899a730fd8c4567516f1f2a contains:

- Runtime integration: src/vip_fvs/cli.py; experiments/persistent_local_index/embedding.py; local_model.py; model_profile.py; model_space.py; generation_provenance.py.
- Contracts/core: src/vip_fvs/representation_admission.py; representation_lifecycle.py; discovery_service.py; multi_source_retrieval.py; retrieval_adapter.py; multi_query.py; query_modality.py; trusted_discovery_context.py.
- Access surfaces: src/vip_fvs/mcp_server.py; mcp_tools.py; cli_multi_source.py; cli.py.
- Tests: tests/vip_fvs/unit/test_representation_admission.py; test_discovery_service.py; test_retrieval_adapter.py; test_multi_query.py; test_query_modality.py; test_trusted_discovery_context.py; test_mcp_tools.py; tests/vip_fvs/integration/test_mcp_server.py; test_multi_source_retrieval.py; test_multi_source_cli.py.
- Spike reference only: src/vip_embed_spike/model.py, media.py, profiles.py and index.py at spike main 78a34995af8521955924200ae314b7d474107b02. Check license/reuse boundaries before copying; do not vendor it.

Exclusive ownership: P1 owns src/vip_fvs/cli.py, the proposed src/vip_fvs/eg2_runtime.py, representation_admission.py, representation_lifecycle.py, and new tests/vip_fvs/unit/test_runtime_profile.py and test_eg2_runtime.py. P1 alone wires the selected startup profile into the existing direct CLI process. P2 owns cli_multi_source.py, mcp_server.py, mcp_tools.py, discovery_service.py, retrieval_adapter.py, trusted_discovery_context.py, the parity verifier and their access-surface tests. P2 consumes the frozen P1 runtime/service interface and does not edit cli.py. Any shared representation schema has one named P1 writer and a fingerprint; P2 descendants become stale if it changes.

## P1 Tasks: Runtime and Representation Admission

### Task 1: Freeze profile and semantic-space contract

Specify startup config for synthetic, historical local and EG2: model family/revision/content, processor/preprocess digest, device policy, query/video encoding modality, ordered sampling, dimensions/normalization, semantic-space ID and authorized source/index context. Existing spaces remain readable only under their own contract.

**Tests:** extend test_representation_admission.py with incomplete/ambiguous profile, family mismatch, processor mismatch and unauthorized-index refusal.

### Task 2: Implement explicit fail-closed startup resolution

In cli.py and P1 runtime module, resolve one profile before serving. Reuse offline loader/validation only where family assumptions match. Do not turn SigLIP/SigLIP2 into EG2 by renaming configuration.

**TDD:** add synthetic config tests for one explicit profile and absent/ambiguous refusal; run focused test for RED; implement resolver; rerun GREEN. Real weight loading is separately gated and excluded from synthetic TDD.

### Task 3: Add distinct EG2 encoder adapter

Bind spike-proven API roles through VIP contracts: encode text query with query path; encode video through ordered selected frames/video path. Carry PTS and sampling profile into provenance. Validate frame retention and processor receipt before generation materialization. Do not import spike wholesale.

**Tests:** fake encoders verify query/video separation, stable frame order, dropped/reordered frames refused, processor/config fingerprint included in representation identity.

### Task 4: Enforce compatibility and generation identity

Use admission/lifecycle contracts to refuse incompatible indexes. Changed encoder/processor/sampling identity creates a new generation and explicit migration record; never reinterpret vectors or share mutable state across profiles.

**Tests:** exact profile passes; dimension/normalization/family/preprocessing mismatch fails; old generation/source records remain unchanged on refusal.

### Task 5: Provenance and startup refusal surface

Materialize only with run/attempt, source/revision, runtime and processor digest, representation/generation, configuration, evidence state and policy. Fail with actionable refusal for unavailable assets/device/authority before request acceptance. Preserve offline-only behavior.

**Tests:** provenance completeness and failure-before-write using isolated temporary directories. Do not open real model or index.

## P2 Tasks: Shared Local/MCP Retrieval

### Task 6: Bind local query-service adapter to admitted shared core

P1 owns cli.py startup and the direct CLI runtime factory. P2 does not edit that file. In P2-owned cli_multi_source.py, bind the existing direct query/search operation to discovery/retrieval contracts and preserve original query plus separately named alias/multi-query transformations; do not mutate candidate vectors. Return typed point/interval/unavailable temporal evidence with evidence class and generation identity.

**Tests:** test_discovery_service.py, test_retrieval_adapter.py, test_multi_query.py and integration test_multi_source_cli.py with deterministic fixtures. Any needed startup change is handed to P1 as an interface request, not implemented in parallel.

### Task 7: Bind independent MCP startup to same profile/core

Retain current fake-mode safety and startup checks. MCP resolves profile once and calls shared retrieval service, independent of desktop launch. No model path or representation override per request.

**Tests:** test_mcp_tools.py and integration test_mcp_server.py, synthetic-only, including explicit synthetic success and incompatible/unavailable startup refusal.

### Task 8: Verify underlying cross-interface evidence parity

Add trusted verifier in P2-owned module. Compare stable occurrence/revision/content, stream, temporal evidence where available, representation/generation, evidence class and policy. Do not require session-local opaque IDs equal; do not expose private mapping through MCP.

**Tests:** equal underlying evidence with different opaque IDs passes; same opaque ID with different source/revision/time fails; unavailable temporal evidence is not coerced.

### Task 9: Independent review and convergence

Freeze P1 contract and candidate SHA before P2 consumes it. Run asynchronous feature review for P1/P2 on VERIFY; reconcile accepted findings through bounded REPAIR. Re-run affected checks after code changes and bind receipts to exact SHA.

## Planned Verification Commands

Run from repository root after the relevant grant and exact successor checkout. P1 focused synthetic contract gate: PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_representation_admission.py tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_runtime_profile.py tests/vip_fvs/unit/test_eg2_runtime.py. P2 focused headless gate: PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_discovery_service.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_multi_query.py tests/vip_fvs/unit/test_query_modality.py tests/vip_fvs/unit/test_trusted_discovery_context.py tests/vip_fvs/unit/test_mcp_tools.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_multi_source_retrieval.py tests/vip_fvs/integration/test_multi_source_cli.py. These are planned commands, not current results; add only tests required by the granted contract, and bind outputs to exact candidate SHA.

## Acceptance

- Startup chooses exactly one profile and refuses incomplete, ambiguous, unauthorized or incompatible state before requests.
- EG2 query/video paths and processor/frame provenance are distinct and testable without real model access.
- Existing representations are admitted only within their existing semantic spaces.
- CLI and MCP use the same retrieval contracts and resolve equivalent underlying evidence/ranking for identical inputs; opaque refs may differ.
- MCP runs without desktop launch.
- No test, inference or artifact-access claim is made until authorized and run on exact candidate.

**Not executed:** This is a plan. No model load, inference, product edit or test run occurred.
