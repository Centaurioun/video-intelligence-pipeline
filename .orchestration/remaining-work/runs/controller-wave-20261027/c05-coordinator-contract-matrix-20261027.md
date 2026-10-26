# C05 Coordinator Contract Matrix — 2026-10-27

## Disposition

`CONTRACT_CLOSURE_PROPOSAL_ONLY`; H3-C05 remains `DIRTY_BY_CONTRACT_DELTA`, not READY. Frozen Core `h3-c05-core-v1.0.1` is preserved. This report records a bounded current-main comparison and recommends a narrow versioned consumed-contract successor; it does not adopt that successor or authorize implementation.

## Exact binding and evidence

- Native thread: `01a1783d-c9b4-7c42-b6c8-53eea8f8f908`, host `local`, project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee` (observed via thread inventory).
- Worktree: `/Users/yusuf/.codex/worktrees/a09d/video-intelligence-pipeline`; Git top-level matches; common dir `/Users/yusuf/Repos/video-intelligence-pipeline/.git`.
- Detached HEAD `eb3478d18d6aecced486f492b6962ab8a4e7e2c9`, tree `8bb47cdc53167f73345a78e0221ba75a0995fdae`; clean before this report. `origin` is `git@github.com:Centaurioun/video-intelligence-pipeline.git`.
- `git fetch --prune origin` succeeded. `HEAD == origin/main == eb3478d18d6aecced486f492b6962ab8a4e7e2c9`; both ancestry checks succeeded.
- C05 Frozen Core: `.orchestration/remaining-work/prompts/H3-C05/v1.0.1/core.md` SHA-256 `f1bf779439bb640a2411e73b11bbd35958371504922b4089e68495e196e38843`; declared value matches.
- Current coordinator blob: `1696b31afc58d83269389f025759b2ef7dba7670`; consumed Frozen Core/Atlas coordinator fingerprint: `a4ed02c92cb03aa4e56ab600e34f4f1cb4fc416e` (**DELTA**).
- Other relevant current blobs: `retrieval_adapter.py` `0f0268d83da4ff6c06c45ad54d85070071d6e155` (**DELTA** vs `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`); `semantic_index.py` `e81fd15ee243b59b02bace14131c9d6b39b66701` (MATCH); `CANONICAL_CONTRACTS.md` `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (MATCH); C05 implementation `multi_source_retrieval.py` `0e0487815de35efb4050bde6577c6db324148c2e`; CLI `cli.py` `c1d0581734ba3bb58248739cd8b8a5524079b507`; focused test `test_multi_source_retrieval.py` `cd741a5aa16fda3c6551f082ab95fee16c0c9865`.
- Prior Lane A proposal read from `/Users/yusuf/.codex/worktrees/0c48/video-intelligence-pipeline/.orchestration/remaining-work/runs/H3-C05/contract-closure-proposal-20261027.md`; proposal is not adoption evidence. Merged evidence was read from accepted merge `20f126d1d76e942d5abf6c99d0152d496103f354`, whose parent signed evidence commits are `f4313d85e5e6a017f85ceec487666c051f52c3f6` and `3c571820341bf879a80d1adb3f8b58f5e7e4b190`. The merged report records the two C05 consumed fingerprint deltas and the prior focused test results; this lane independently reran the relevant tests below on the exact current base.

## Semantic matrix

| Predicate | Frozen Core v1.0.1 expectation | Current-base observation | Classification |
|---|---|---|---|
| Coordinator surface | Query existing generation through H1-B semantic-index/query seam; no single-source re-index during C05 query | The coordinator delta adds `query_local_index(index_root, query, runtime, semantic_space, engine, top_k)`, which invokes `engine.query`; `query-multi` calls `retrieve_multi_source`, which invokes the same `engine.query` seam directly. C05 avoids `retrieval_adapter.retrieve`, whose API indexes the supplied source before querying. | **Additive / compatible** for C05 query flow; consumed blob still differs and needs successor binding. |
| Query input and result | Query text(s); ranked candidates with deterministic score/rank plus source and generation/space provenance | CLI requires a persisted `--manifest`, query modality and `--index-root`; no `--source`. Engine results are grouped per query, candidates receive that query, rank and finite score, manifest revision/content/path/digest, generation/space, source sample PTS/timebase, timestamp and thumbnail state. CLI emits sorted compact JSON. | **Compatible and implemented**. |
| Query-multi distinctness | New `query-multi`; retain existing `query-local` semantics | Separate parser branch and command; it loads canonical manifest JSON and calls the multi-source adapter. `query-local` remains routed to coordinator `query_local_index`. | **Compatible and implemented**. |
| Source occurrence identity | Bind exactly one manifest entry by exact locator and source SHA; do not collapse same-byte occurrences | `_bind_hit` compares exact locator spelling and digest and requires exactly one match. Manifest validation prohibits duplicate locators/revisions; identical digests at different paths remain separate entries. | **Compatible and implemented**. |
| Source authorization | Retrieval is read-only; source/index authorization is not recreated by query | Manifest load verifies canonical structure/digest and carries each entry's `policy_decision_ref`; retrieval does not open source paths or invoke indexing. It does not re-evaluate a live authorization token at query time, and candidate records do not repeat `policy_decision_ref`. The frozen task specifies manifest binding/read-only querying, not live authorization revalidation. | **Compatible with explicit boundary**; live-token revalidation is **NOT_OBSERVED / not required by v1.0.1**. Preserve the policy reference in the manifest; do not claim fresh authorization. |
| Snapshot/manifest binding | Candidate identity resolves against the exact current persisted multi-source manifest | CLI loads and verifies the manifest; `MultiSourceRetrievalResult` carries its `manifest_digest`; each candidate resolves through that same in-memory manifest. The query result is not cryptographically tied to a manifest digest embedded in index-generation metadata; stale/unlisted index hits fail closed during binding. | **Compatible for the frozen predicate**; cross-binding the entire generation to a corpus snapshot is **NOT_OBSERVED / not specified**. |
| Score/provenance conservation | Preserve rank/score and query/source/generation/space provenance; no fabricated temporal authority | Rank is copied; finite int/float score is normalized to float; generation and space IDs come from one built generation spec; PTS and timebase remain locator fields; candidate is `MATCHED`, `binding_eligible=False`, with no interval/frame boundary/editorial field. | **Compatible and implemented**. Numeric normalization is the only observed score transformation. |
| Read-only behavior | No indexing, decode/probe, image embedding, refinement, edit or render during retrieval | Adapter calls only generation construction and `engine.query` with the checked runtime's text embedder; it does not read source paths or call `index_source`. CLI loads manifest bytes only. Focused tests assert no index/image-embed calls and repeat-query stability. | **Compatible and implemented**. |
| Failure behavior | Fail closed for outside-manifest, digest/path mismatch or ambiguous provenance | Exact binding failure and invalid rank/score/PTS/timebase raise `ValueError`; generation/result omissions also refuse. CLI catches `OSError`, `TypeError`, `ValueError`, `RuntimeError` and emits an error JSON with status 1. Lower engine exceptions outside those classes are **NOT_OBSERVED**. | **Compatible and implemented** for specified failures; otherwise **NOT_OBSERVED**. |
| Coordinator auth/snapshot changes | C05 query must not widen source access or mutate sources | Coordinator's new `index_local_source` adds checked runtime, lifecycle/source authorization, snapshot quotas/capture/verification before indexing; `query_local_index` accepts no source path and performs query-only access. These are additive APIs unrelated to C05's manifest-bound query path. The old coordinator body remains as the prior implementation; no C05 predicate is removed. | **Additive**. |
| Old C05 assumptions removed by coordinator delta | No frozen C05 behavior should be silently lost | No deleted coordinator behavior was identified that C05 consumes. The new coordinator helper has its own edge behavior (`top_k < 1` permits `True` for direct Python callers, while CLI parser uses positive-int validation); C05's adapter independently rejects bool/non-int `top_k`. | No C05 requirement **removed**; coordinator API edge case does not affect C05. |

## Evidence and tests

The complete seven-property C05 test set exists in `tests/vip_fvs/integration/test_multi_source_retrieval.py`. On this exact base, ran:

```text
PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_retrieval.py tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_local_semantic.py
```

Exit 0; **48 passed in 0.20s**. This covers the seven C05 properties, B05 product-index/query regressions, and retrieval/local-semantic unit cases. `git diff --check` also exited 0 before report creation. These are model-free synthetic tests; authentic runtime behavior is `NOT_OBSERVED`. Passing behavior tests do not reconcile or adopt either changed consumed fingerprint.

## Minimal successor proposal (not adopted)

Keep `h3-c05-core-v1.0.1` immutable. Prepare a narrow **v1.0.2 consumed-contract successor** that preserves all task semantics, write/prohibited scope, tests and evidence limits while binding the observed retrieval-adapter and coordinator blobs:

- `vip_fvs_retrieval_adapter = 0f0268d83da4ff6c06c45ad54d85070071d6e155`
- `vip_fvs_coordinator = 1696b31afc58d83269389f025759b2ef7dba7670`
- retain `vip_fvs_semantic_index = e81fd15ee243b59b02bace14131c9d6b39b66701`
- retain `canonical_contracts = c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- record the inspected CLI and `multi_source_retrieval.py` blobs in the launch reconciliation overlay/evidence, not as new product requirements.

The successor's coordinator note should say C05 uses the engine's read-only `query` method directly via the manifest-binding adapter; the coordinator's source-authorized snapshot indexing API is not called. It should state the authorization boundary: query validates and binds hits to the persisted manifest but does not revalidate a live authorization token. No broader generation-to-corpus cryptographic snapshot coupling is evidenced or proposed here. A governing disposition must adopt the exact successor and mechanically synchronize its core digest across metadata/Atlas/index before C05 can be READY.

## C05 READY conditions

1. A governing decision adopts a versioned successor without rewriting v1.0.1, after reviewing the exact retrieval-adapter and coordinator semantic deltas above.
2. Bind exact successor digest consistently in the applicable core Markdown/JSON, Atlas and prompt index; verify all hashes/schema and mark only the affected contract delta reconciled.
3. Preserve the exact-base test command/result above and keep execution local/model-free. No protected media, provider/cloud, model download or Gate promotion is in this lane's scope.
4. Reconfirm the C04 hard dependency only at the bounded current-main behavior scope in the merged four-lane report; do not claim candidate ancestry/adoption or authentic runtime evidence.

## Terminal handoff

- `TASK`: VIP-20261027 / Lane B — C05 coordinator contract matrix.
- `STATUS`: `CONTRACT_CLOSURE_PROPOSAL_ONLY`; C05 `DIRTY_BY_CONTRACT_DELTA`, not READY.
- `BASE_SHA`: `eb3478d18d6aecced486f492b6962ab8a4e7e2c9`.
- `BASE_TREE`: `8bb47cdc53167f73345a78e0221ba75a0995fdae`.
- `HEAD_SHA`: same as base; no commit created.
- `CHANGED_PATHS`: this report only: `.orchestration/remaining-work/runs/controller-wave-20261027/c05-coordinator-contract-matrix-20261027.md`.
- `FOCUSED_TESTS`: command above; 48 passed; `git diff --check` passed before report creation.
- `CANDIDATE_GENERATION`: none; no product candidate created.
- `CONTRACT_DELTAS`: coordinator `a4ed02…` -> `1696b31…`; retrieval adapter `348bf9…` -> `0f0268…`; semantics reconciled at bounded C05 query scope, successor not adopted.
- `PROBLEMS`: no missing implementation proven; remaining blocker is governing adoption of exact versioned successor contract. Authentic runtime remains `NOT_OBSERVED`.
- `DURABLE_HANDOFF`: this unique lane report; SHA-256 to be recorded after write.
- `UNLOCKS`: none. C05 does not become READY from this proposal.
- `PUSH_STATUS`: not attempted; no commit created.
