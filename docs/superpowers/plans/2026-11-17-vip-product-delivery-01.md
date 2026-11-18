# VIP Product Delivery 01 Implementation Plan

> **For agentic workers:** Execute through `superpowers:executing-plans` with the repository's `dispatching-parallel-agents` and `using-git-worktrees` workflows. Track each bounded packet in this plan. Steps use checkbox syntax.

**Goal:** Deliver a reviewed source-only product candidate that can index a generated SigLIP2-shaped session, persist it, close the indexing process, reopen from a fresh process, and query with PTS/timebase provenance, reusing the exact PR #293 implementation base.

**Architecture:** Start from PR #293's exact head, which stacks PR #291's synthetic/authentic identity separation and AC06's persisted-generation refusal contract. Inspect the existing `vip_fvs` product CLI and persistent index before changing code; add only the smallest adapter/test/doc needed for a demonstrated gap. Keep the real one-video/model operation in a separate unapproved decision packet.

**Tech Stack:** Existing Python package and pytest suite; `git` worktrees; GitHub CLI for read-only PR/head/check inspection and draft PR publication. No dependency or model/checkpoint changes are planned.

**Spec:** Owner-approved attachment `VIP_PRODUCT_DELIVERY_GOAL_DESIGN_2026-11-17.md` (provided in the active Goal; intentionally not copied with local paths).

## Global Constraints

- Source-only work on isolated non-main branches; no canonical-main merge.
- No protected/actual media access, real model load/download, real-index access/mutation, provider/cloud inference, export/render, or Gate promotion.
- Preserve source immutability, exact PTS/timebase attribution, refusal order, and synthetic/authentic semantic-space separation.
- Follow `docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/ASTRA_DECISION_REGISTER.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, and ADR-0003: evidence classes/states stay distinct, semantic/model intervals cannot authorize cuts, and ordinary development does not gain replacement administrative authorization gates.
- Never infer frames from nominal FPS, fabricate a cut boundary, or upgrade evidence to `MEASURED` without measurement.
- Candidate PR base must be the verified PR #293 branch/head; do not rewrite PR #291/#293 or historical alpha refs.
- Writers have exclusive paths; H0 owns worktree/ref administration and integration.
- Stop a lane when its acceptance criteria already pass; record `PASS / NO_CHANGE` rather than duplicating functionality.

## Review Focus

- Synthetic identity colliding with authentic SigLIP2 identity: retain the existing rejection contract and test it on the candidate head.
- Persisted generation reopened against stale or mismatched model/processor identity: fail closed before query; use generated fixture assets only.
- Query after process restart accidentally re-decodes/re-indexes source: assert query path depends on the persisted generation and does not call source decode/index.
- Invalid/missing integer PTS or nonpositive timebase in a POINT result: reject or preserve the typed failure; never substitute nominal-FPS time.
- Ranked POINT evidence misrepresented as an edit cut or `MEASURED`: assert evidence remains a point candidate and preserves the original observation class.

## File and Ownership Map

- Product code, only if P01/P02 prove a gap: `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, `src/vip_fvs/local_semantic.py` (single P03 writer).
- Product integration tests: `tests/vip_fvs/integration/test_siglip2_product_query.py` and `tests/vip_fvs/integration/test_product_index_query.py` (P03 writer only).
- Temporal contract tests: `tests/vip_fvs/integration/test_siglip2_pts_candidate_contract.py`; only if a demonstrated correctness defect requires it, `src/vip_fvs/refinement_adapter.py` and `tests/vip_fvs/unit/test_refinement_adapter.py` (P04 writer only).
- Operator documents: `docs/agent-runs/vip-product-delivery-01/OPERATOR_RECIPE.md` and `OWNER_REAL_RUN_DECISION.md` (P05 docs-only writer; P05 refreshes recipe after P03).
- This plan: `docs/superpowers/plans/2026-11-17-vip-product-delivery-01.md` (H0 only).
- Compact lane receipts: `.orchestration/goals/VIP-PRODUCT-DELIVERY-01/lanes/<lane-id>.json` (one named lane file per H0; workers return compact handoffs for H0 to persist).

## Dependency Graph

`P00 -> (P01 || P02 || P05-draft)`; `P01 + P02 -> P03`; `P00 + confirmed temporal interface -> P04`; `P03 -> P05-final-recipe`; `P03 + P04 + P05 -> P06`; `P06 -> P07`.

P01/P02/P05 are independent after P00 establishes exact immutable base and scope. P03/P04 have disjoint ownership and may execute concurrently after P01/P02 identify the interface. P05 may draft the decision packet while code proceeds, but its CLI recipe is finalized only after P03. P06 is single-writer integration and verification; exact-SHA review is read-only. P07 has no product writes.

---

### Task P00: Freeze authority, ancestry, evidence and test baseline (H0)

**Files:** No code writes. H0 records `P00.json` in the Goal lane directory and this plan's execution state.

- [x] Confirm `git ls-remote origin refs/heads/main` equals `c40a9336b86b70330fcda317155daa8f6b94dc4a`; record local `main` and `origin/main` observations separately.
- [x] Confirm PR #291 head `ef3a4eb1b7f2763fcfa319332d1a44b4ed540412`, PR #293 head `eb77ea9074ee228eed9d411189594db152a25b18`, and PR #297 head `2737115975ff3690f067fba1603ea73d95aa3e1f`; record state, base branch/SHA, ancestry, and current checks without treating CodeScene as a product gate.
- [x] Confirm accepted alpha commit `addb7aa78ceb0a20582af286ef8824ca6022b20a` remains reachable from `alpha/siglip2-base-single-video-20261114` at `e9f793c97dd8cfb3a82587624441e5d4aba57ae1`; do not edit that ref.
- [x] Reconcile the candidate base to PR #293's exact head. Run only the bounded synthetic baseline: `PYTHONPATH=src:experiments ../../.venv/bin/python -m pytest tests/vip_fvs/integration/test_siglip2_product_query.py tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_local_semantic_synthetic.py` (run from this Goal worktree; uses the existing project environment).
- [x] Record actual pass/fail/skip counts and command/environment; never run a command that opens an actual source or model artifact.
- [x] Freeze P01/P02/P05 scopes, goal/lane IDs, requested `gpt-6-luna` / medium metadata, and exact worktree bases before dispatch.

**Done when:** all exact heads/ancestry and a clean immutable candidate base are recorded, with no unresolved P00 authority or sync blocker.

### Task P01: Persistent SigLIP2 runtime and AC06 reuse audit (read-only worker A)

**Files:** Read-only `experiments/persistent_local_index/{cli.py,siglip2_native.py,model_space.py,indexer.py,storage.py,search.py,generation_provenance.py}` plus directly relevant existing tests. No writes.

- [x] Trace the synthetic test-session embedder path and authentic-runtime guard without constructing a real model loader session.
- [x] Trace generation creation, vector/metadata persistence, atomic completion/manifest publication, reopen validation and read-only query; identify whether each function can be exercised using generated fixtures.
- [x] Inspect stale/mismatched space, incomplete generation, in-progress source, WAL/tail-reconciliation and source re-decode behaviors only through code/tests; do not open a real index.
- [x] Run the relevant existing generated-fixture tests only; record exact command and test counts.
- [x] Return a compact finding: existing behavior, exact demonstrated gap (if any), test entrypoint, precise safe adapter contract, exact base/head and no-change disposition when applicable.

**Done when:** H0 can cite exact source/tests for reuse and P03's required behavior is evidence-based.

### Task P02: Historical alpha and product-seam audit (read-only worker B)

**Files:** Read-only `src/vip_fvs/{cli.py,coordinator.py,local_semantic.py}` and relevant product tests; accepted alpha commit read-only. No writes.

- [x] Compare the accepted alpha code SHA with PR #291/#293 product changes and `origin/main` ancestry, preserving historical acceptance as historical evidence.
- [x] Trace actual user-facing product parser commands through runtime validation, index append, result output, and fresh invocation query.
- [x] Check whether the product CLI can already perform test-session index then a separate process query against the persisted generated index; identify exact missing adapter behavior if not.
- [x] Trace refusal order for invalid query, wrong semantic space, fake/authentic identity collision and unapproved real operation; run only generated fixture tests.
- [x] Return a compact exact-base review with feature overlap, missing behavior/test, and explicit PASS/NO_CHANGE where existing product path is sufficient.

**Done when:** P03 is either authorized by a demonstrated implementation gap or formally disposed as no-change.

### Task P03: Product-facing source-only index/persist/reopen/query seam (one exclusive writer)

**Files:** Only the P03 product code and product integration test paths in the ownership map. Do not edit the persistent index implementation unless a separate P0/P1 is proven and re-scoped by H0 under the existing grant.

**Interface:** Reuse the existing `vip_fvs` CLI/coordinator and `PersistentLocalSemanticIndexEngine`; generated model/session fixtures provide deterministic image/text embeddings. The observable contract is one CLI invocation that indexes and persists generated fixture input and a second fresh process that queries the existing generation, returning ranked hit identity plus integer PTS and positive timebase. P02 found no public CLI switch for injecting a test session, so a subprocess test may monkeypatch only the test runtime factory in each child; it must not claim a genuine runtime or expose an authentic model as synthetic.

- [x] Add the smallest generated-fixture acceptance test for the missing persistence/fresh-process evidence. It uses the existing product coordinator and persistent engine, indexes in one process, queries in a second interpreter, and asserts semantic-space/source identity and PTS/timebase provenance. It explicitly marks the injected SigLIP2 session synthetic and non-authentic.
- [x] Run the focused acceptance test. The existing implementation already supported the behavior, so the new acceptance test was GREEN without a production-code change; no false RED was claimed.
- [x] No adapter change was needed; the existing coordinator and persistent engine provided the path. No parallel index or framework was added.
- [x] Run the complete product query/index integration file (31 passed), including refusal and identity coverage.
- [x] Keep product behavior unchanged; record that the acceptance invokes the coordinator rather than claiming a public test-session CLI mode.

**Done when:** the fresh-process persisted query path is observed working on generated fixtures, with prior identity and authorization refusals intact.

### Task P04: Temporal POINT attribution and fail-closed fixtures (test-focused, disjoint writer)

**Files:** Create `tests/vip_fvs/integration/test_siglip2_pts_candidate_contract.py`; edit `src/vip_fvs/refinement_adapter.py` and its unit test only for a demonstrated non-overlapping correctness defect.

- [x] Use a generated nonuniform-PTS container and a clearly test-supplied `SearchHit` to verify exact PTS/timebase passthrough and refinement semantics. P03 separately verifies an engine-produced ranked hit from a generated decodable source.
- [x] Cover a generated nonuniform-PTS sequence; assert the candidate remains in semantic time, has no source-PTS interval, and does not claim a frame or cut.
- [x] Assert the semantic candidate stays `MATCHED`, nonbinding, and ineligible; only the separate explicit source-native refinement is `MEASURED`.
- [x] No production defect was found. P04 added the smallest adapter-level fixture test and no source code changed.

**Done when:** P03 proves an engine-produced ranked result retains source PTS/timebase after persistent reopen, and P04 separately proves the VFR adapter/evidence boundary using a test-supplied point. Limitation: actual engine-produced VFR ranking remains NOT_OBSERVED because the timing-only `build_mp4` fixture cannot be decoded by the product sampler; no real media was used.

### Task P05: Operator recipe and future-run Owner decision packet (docs-only writer)

**Files:** Create only `docs/agent-runs/vip-product-delivery-01/OPERATOR_RECIPE.md` and `OWNER_REAL_RUN_DECISION.md`.

- [x] Read `vip-fvs --help`/actual parser definitions and the product CLI code; write only commands verified to exist and only describe fixture-safe source-only rehearsal.
- [x] State expected index and query outputs, persistence boundary, point/PTS provenance, and refusal behavior; label generated-fixture rehearsal as synthetic and distinct from authentic alpha acceptance.
- [x] List exact concrete values/evidence the Owner must supply for a later `ONE_VIDEO_LOCAL_REAL_RUN`: `model_id`, Mac-local `model_root`, pinned revision/weights/processor digests, runtime/device, one selected `source_path` plus rights/revision/digest/stream, new bounded `index_root` and `output_root`, exact offline operations/limits, AC06 reviewer attestation digest/Owner acceptance, egress default-deny and stop/recovery conditions.
- [x] Do not inspect media/model contents or include actual host paths, source names, digests, thumbnails, credentials, or runnable real-operation commands.
- [x] After P03 disposition, refresh the recipe to match the exact coordinator test and result shape; keep the future-run packet separate from source-only instructions.

**Done when:** both operator documents are accurate to the candidate and expose only the remaining concrete Owner inputs.

### Task P06: H0 integration, bounded verification, exact-head review and draft publication

**Files:** H0 integrates approved commits and owns sanitized `P06.json`; reviewer is read-only and gets a unique lane memo path only.

- [ ] Verify every worker base/head, changed paths, interfaces, tests, blocker and state path; reject stale bases or unauthorized path changes.
- [ ] Integrate only accepted commits into the H0 branch, preserving PR #291/#293 history and the accepted alpha ref.
- [ ] Run focused tests first, then the applicable `tests/vip_fvs` product/temporal regression suite, byte-compilation/static checks supported by the repo, `trail check`, and a scoped secret/privacy scan; record exact exit codes and counts.
- [ ] Inspect the complete diff and independently review its exact immutable SHA for correctness, refusal ordering, provenance, scope, privacy and temporal claims. Resolve any consequential finding with one bounded diagnosis/repair and re-review the new exact SHA.
- [ ] Fetch origin immediately before publication; verify PR #293's base branch still resolves to `eb77ea9074ee228eed9d411189594db152a25b18`. Push only the Goal execution branch with non-force fast-forward semantics.
- [ ] Create one dedicated **draft** product PR targeting PR #293's branch, not `main`; verify remote head SHA, base, draft state, changed paths and hosted checks. Do not merge.

**Done when:** exact tested/reviewed code is remotely durable as a draft PR stacked on the verified PR #293 head, and all gaps are stated accurately.

### Task P07: Closeout and smallest next Owner decision (H0, no product writes)

- [ ] Produce a filled future one-video/model decision packet using only fields and evidence requested in P05; leave unknown values explicitly `NOT_PROVIDED`/`NOT_OBSERVED`.
- [ ] Report actual parallel overlap intervals and sanitized worker IDs from tool/lane timestamps; state resource-lease overlap/conflicts and no-change lanes.
- [ ] Record final code SHA, remote PR URL/state/base, test/review/check outcomes, changed paths, main observation, and preserved historical alpha evidence.
- [ ] Mark success only `PRODUCT_SOURCE_ONLY_CANDIDATE_READY_WITH_LIMITATIONS`; keep authentic alpha/Gate/real output usefulness unclaimed.
- [ ] Stop this Goal after the source-only candidate and remote publication are verified. Do not create a follow-on infrastructure or CodeScene task.

**Done when:** all Section 8 reporting fields in the approved design are evidence-backed and the next decision names only concrete missing local values/attestations and the bounded operation grant.
