# Multi-Video Semantic Retrieval — Synthetic Milestone Receipt

**Base:** `b0aff27287f6f10ed6759426695a45739efc109a`
**Branch:** `codex/multi-video-semantic-workflow-20261115`
**Scope:** generated synthetic videos only; fake SigLIP2 Base profile; no authentic weights, MPS inference, provider calls, archive media, or Gate promotion.

## Decision and cycles

1. **Existing-capability audit:** Persistent storage, manifest-bound indexing, multi-source retrieval, `query-multi`, source-aware ranking, and deterministic exact search already existed. A user-facing multi-source indexing command and an explicit `POINT` field were missing. API existence alone did not demonstrate the fresh-process flow.
2. **Architecture selection:** Reuse one persistent generation and the existing `MultiSourceManifest` path (A). Reject federated independent generations (B): no contract or measured need requires them. Reject a new collection/vector service (C). Reject “already works” (D) because the indexed multi-source API had no CLI entrypoint and result JSON did not explicitly type candidates as points.
3. **Identity and correctness:** The acceptance fixture binds three unique logical revisions, exact source paths, and SHA-256 digests through one canonical manifest. Results are checked against that same manifest; source PTS and rational timebase come from persisted samples. Distinct equal-content occurrence identity remains covered by existing manifest tests. No path alias or filename is used as canonical identity.
4. **Adversarial reliability:** Existing source/index tests cover digest changes, malformed/stale manifests, duplicate content at distinct paths, unbound results, semantic-space mismatch, inactive rows, tie ordering, and vector-tail reconciliation. The three-video CLI integration now writes per-source synthetic attestation and binding artifacts and exercises the complete index command; separate negative tests prove missing admission fails before runtime construction.
5. **Usability and efficiency:** Three FFmpeg-generated videos were indexed into one generation. A separate `vip-fvs query-multi` process ran with FFmpeg/FFprobe absent from `PATH`, returned deterministic source-attributed POINT results, and left source bytes plus generation files unchanged. No image decoding or image re-embedding occurred in that query process.
6. **Integration readiness:** The generated-video workflow now runs `index-multi` with manifest-bound synthetic admission artifacts, exits the index process, then queries in two fresh CLI processes. The source manifest still must be produced from existing `SourceBinding` APIs; no manifest-building CLI was added. Independent review, hosted CI, and CodeScene were not observed at receipt creation.

## Acceptance status

| Criterion | Status | Evidence / remaining gap |
|---|---|---|
| MV-01 deterministic source discovery | `PARTIAL` | Canonical manifest sorting and exact ordered indexing are covered. No new directory-discovery workflow is needed by the manifest contract; an operator manifest-building command is absent. |
| MV-02 provenance and manifest | `PASS` (synthetic) | Three distinct revision/path/digest bindings; exact manifest-bound retrieval; existing duplicate-occurrence and digest-refusal regressions. |
| MV-03 persistent multi-source index | `PASS` (synthetic) | One persistent generation; 3 committed sample rows; vector bytes match 3 × 768 × float32; 3 complete source rows; distinct revisions. |
| MV-04 fresh-process query | `PASS` (synthetic) | Two separate query CLI processes; FFmpeg/FFprobe absent from PATH; source and generation file hashes/mtimes unchanged. |
| MV-05 global ranking | `PASS` (fixture oracle) | Fresh queries return all three source revisions in deterministic global order. Existing exact-search tests cover controlled tie boundaries, top-K, inactive rows, and deterministic ordering; no real semantic quality is inferred. |
| MV-06 source time and preview | `PASS` (synthetic) | Each result has measured source PTS, positive rational timebase, existing generation-relative thumbnail, and `candidate_type=POINT`. |
| MV-07 compatibility/refusal | `PARTIAL` | Multi-source refusal regressions and SigLIP1/SigLIP2 profile suites pass. Six failures in the entire persistent-index suite are environment/hardware-bound (Torch missing; MPS unavailable); full compatibility suite therefore is not green. |
| MV-08 owner-operable commands | `PARTIAL` | `index-multi` and `query-multi` are actual CLI entrypoints and are exercised end to end. The supported index command requires a canonical manifest and synthetic admission files; producing a manifest from selected sources is not exposed as a CLI workflow. |
| MV-09 scope | `PASS` | All media generated in temporary test directories. No authentic model weights, protected source, network, provider, render, or Gate operation used. |

## Changes

- Added `vip-fvs index-multi`, consuming an existing canonical manifest and requiring explicit synthetic admission evidence. It refuses real mode because no multi-source real authorization contract was introduced.
- Added `candidate_type: "POINT"` to multi-source query results.
- Added a three-video FFmpeg integration test exercising `index-multi` with explicit synthetic admission artifacts, process exit, persistent indexing, and fresh-process queries under a synthetic SigLIP2 Base profile.
- Made the shared fake-runtime resolver tolerate optional real-model fields absent from the synthetic-only `index-multi` parser; this was exposed by the complete CLI integration path.

## Current local command shape

These are the exact CLI entrypoints exercised by the integration test. They require a canonical manifest, one synthetic attestation and binding per manifest entry, and the same closed fake SigLIP2 Base profile for indexing and query. The manifest and admission artifacts are currently supplied by the existing APIs/test harness; this milestone did not add a manifest-authoring CLI.

```sh
PYTHONPATH=src:experiments python -m vip_fvs.cli index-multi \
  --manifest /path/to/canonical-sources.json \
  --index-root /path/to/local-index \
  --fake-embedder \
  --model-profile-json /path/to/synthetic-siglip2-base-profile.json \
  --synthetic-attestation /path/to/source-1-attestation.json \
  --synthetic-binding /path/to/source-1-binding.json \
  --synthetic-attestation /path/to/source-2-attestation.json \
  --synthetic-binding /path/to/source-2-binding.json \
  --synthetic-attestation /path/to/source-3-attestation.json \
  --synthetic-binding /path/to/source-3-binding.json
# The command exits after indexing; start a new process for query.
PYTHONPATH=src:experiments python -m vip_fvs.cli query-multi \
  --manifest /path/to/canonical-sources.json \
  --index-root /path/to/local-index \
  --query "describe the visual moment" \
  --top-k 20 \
  --fake-embedder \
  --model-profile-json /path/to/synthetic-siglip2-base-profile.json
```

## Verification observed

- Focused multi-source / product CLI / manifest suites: **88 passed**.
- Full `tests/vip_fvs`: **1,547 passed, 1 xfailed**.
- Search, source-manifest, lifecycle, and retrieval regressions: **112 passed**.
- SigLIP2 model-profile/model-space/native and persistent-index CLI E2E suites: **101 passed**.
- Full `experiments/persistent_local_index/tests`: **314 passed, 10 skipped, 6 failed**. Five failures require absent Torch; one MPS-specific case failed because MPS is unavailable. These are not reported as product passes.
- Three-video FFmpeg integration: **passed**, `index-multi` processed all three generated videos with bound admission artifacts; query was executed twice in fresh processes with deterministic byte-identical JSON.

Workspace verifier in `--feature-worktree` mode: **PASS**, 1 expected skip / `NOT_OBSERVED` (external reference-pack source map is absent in this isolated worktree). Changed-file secret pattern scan and `git diff --check`: **PASS**.

No authentic SigLIP2 retrieval-quality evidence is claimed. This receipt does not establish owner approval, formal certification, hosted CI, or release readiness.
