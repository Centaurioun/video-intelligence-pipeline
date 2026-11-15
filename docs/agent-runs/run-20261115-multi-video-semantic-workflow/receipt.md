# Multi-Video Semantic Retrieval — Synthetic Milestone Receipt

**Base:** `b0aff27287f6f10ed6759426695a45739efc109a`
**Branch:** `codex/multi-video-semantic-workflow-20261115`
**Scope:** generated synthetic videos only; fake SigLIP2 Base profile; no authentic weights, MPS inference, provider calls, archive media, or Gate promotion.

## Decision and cycles

1. **Existing behavior — Assumption:** implemented APIs may already form the workflow. **Evidence:** persistent storage, manifest-bound indexing, multi-source retrieval, `query-multi`, source-aware ranking and exact search existed; the three-video process-boundary integration proved reuse. **Challenge:** existence alone did not prove operator-complete manifest preparation or fresh-process behavior. **Correction:** retain the proven synthetic CLI path and classify manifest authoring separately. **Verification:** focused and full `tests/vip_fvs` suites pass. **Remaining risk:** source selection still needs valid provenance artifacts.
2. **Code quality — Assumption:** complexity arose from unrelated preflight responsibilities and test co-location. **Evidence:** CodeScene initially identified preflight, the three-video test, then the crowded CLI module and product-command methods as helpers were split. **Challenge:** moving oversized code wholesale would only relocate complexity. **Correction:** split artifact loading, exact manifest binding, output-root choice, preview authorization, command preflight/result emission, and the manifest-bound multi-source adapter into focused responsibilities; separate CLI integration and parser/dispatch tests while sharing fixture helpers. One intermediate integration test caught an incorrect generation-ID property assertion; the next synthetic artifact-pair refactor caught a tuple transpose error. Both were corrected against the test evidence. **Verification:** final candidate `a00df95e37d343036ff15b574fc9eba5fad4cb83` passes all three CodeScene gates; `cli.py` improved 3.12→3.52. **Remaining risk:** none identified by final CodeScene analysis.
3. **Provenance — Assumption:** existing inventory facilities might enable safe operator manifest preparation. **Evidence:** `inventory_source()` requires `PolicyDecision` and provenance; `build_multi_source_manifest()` takes validated `SourceBinding`s. **Challenge:** path/hash-derived records or synthetic test trust fixtures would fabricate authority. **Correction:** choose B3; add no manifest builder. **Verification:** exact manifest binding and source admission remain covered by existing tests. **Remaining risk:** MV-01/MV-08 stay PARTIAL until an authority/design decision exists.
4. **Adversarial reliability — Assumption:** the six reported persistent-index failures might be PR regressions. **Evidence:** same exact six tests fail identically on clean `main` and candidate. **Challenge:** five fail before device use at missing `torch`; one reaches `MPS_REQUESTED_BUT_UNAVAILABLE`. **Correction:** classify all as `BLOCKED_ENVIRONMENT`; change neither tests nor dependencies. **Verification:** final suite reproduced 314 pass, 10 skip, 6 blocked failures. **Remaining risk:** authentic embedding/MPS behavior remains unverified here.
5. **Operability — Assumption:** the existing CLI is enough to demonstrate local reuse. **Evidence:** `index-multi`, process exit, and two fresh `query-multi` runs with FFmpeg/FFprobe absent produce identical source-attributed POINT output; source and generation files remain unchanged. **Challenge:** commands still depend on externally prepared canonical manifest/admission artifacts. **Correction:** document exact command shape and limitation without claiming complete preparation workflow. **Verification:** end-to-end integration and 51 focused tests pass. **Remaining risk:** operators cannot derive authorized manifests from selected paths through an exposed workflow.
6. **Final readiness — Assumption:** a narrow refactor can make the existing milestone reviewable without changing behavior. **Evidence:** focused suites, full `tests/vip_fvs`, workspace verification, static review and hosted checks pass as recorded. **Challenge:** the persistent suite remains environment-blocked on six tests. **Correction:** retain that limit explicitly and leave manifest preparation at B3. **Verification:** final candidate evidence below. **Remaining risk:** no authentic SigLIP2 quality claim or Gate/pilot readiness is established.

## PR #276 remediation

- **CodeScene CS276-01:** `_load_cli_synthetic_preflight` combined artifact loading, multi-source binding, output-root selection and preview authorization. Those responsibilities now live in `cli_admission.py`; a thin CLI wrapper preserves the existing call/patch point. The shared product command also separates preflight and result emission; the index-multi adapter lives in `cli_multi_source.py`. Final CodeScene analysis passed all 3 configured gates; `cli.py` improved from 3.12 to 3.52.
- **CodeScene CS276-02:** the three-video FFmpeg subprocess scenario is in `test_multi_source_cli.py`; shared manifest/profile fixtures live in one fixture module. Assertions, admission artifacts, subprocess separation and source/index immutability checks were retained.
- **CodeScene CS276-03:** the three `index-multi` parser/dispatch/refusal tests are in `test_multi_source_cli_commands.py`; product index/query tests retain only product composition coverage.
- **Manifest decision:** `BLOCKED_NEW_AUTHORITY_OR_DESIGN_REQUIRED` (B3). `build_multi_source_manifest()` consumes validated `SourceBinding` values, and `inventory_source()` requires an authorized `PolicyDecision` plus inventory/provenance. There is no existing operator API that issues the necessary authenticated decision and custody evidence from chosen sources. A path/hash-only command or test trust fixture would manufacture authority. Minimal design question: which approved authority issues auditable per-source discovery, inventory and custody bindings for operator-selected local inputs, and how may manifest preparation consume those artifacts without creating Gate-0 evidence? Until answered, MV-01 and MV-08 remain PARTIAL.
- **Persistent-index suite failure reconciliation:** candidate `26a8d92489e3a49a1f0c8e271734266cd6f0fb07` and clean `main` `b0aff27287f6f10ed6759426695a45739efc109a` both produced the same six failures running `PYTHONPATH=src:experiments .venv/bin/pytest -q experiments/persistent_local_index/tests --tb=short` (314 passed, 10 skipped, 6 failed). Five fail at missing `torch`: `test_text_embedding_requests_max_length_padding`, `test_text_embedding_returns_normalized_float32_matrix`, `test_image_embedding_returns_normalized_matrix`, `test_image_embedding_batches_do_not_change_row_order`, and `test_load_session_moves_model_to_requested_device`. The last cannot reach device validation because import fails first. `test_open_authentic_session_rejects_unsupported_v2_profile` reaches `MPS_REQUESTED_BUT_UNAVAILABLE`. All six are `BLOCKED_ENVIRONMENT`, pre-existing on main; no dependencies or weights were fetched, and tests were not weakened.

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
- Current remediation targeted suite: **51 passed** across multi-source CLI, multi-source indexing and product index/query tests. This is an intermediate result; final broad-suite counts will replace it after the final candidate is verified.
- Final CLI acceptance, multi-source CLI/indexing and product index/query target: **63 passed**.
- Final `tests/vip_fvs`: **1,547 passed, 1 xfailed**.
- Final `experiments/persistent_local_index/tests`: **314 passed, 10 skipped, 6 failed**, with the six failures classified above and reproduced against clean main.
- Final feature-worktree workspace verifier: **PASS**, one expected skip / `NOT_OBSERVED` for absent external reference-pack source map; high-confidence tracked-file secret scan: **PASS**; independent static review: **no findings** (reviewer did not rerun tests because pytest was unavailable in their review worktree).
- After the receipt update, hosted GitHub checks on the then-current branch head: **8 applicable jobs passed**, canonical-history skipped; CodeScene all **3 quality gates passed**. The receipt update changed no code; the code reviewed and tested is the same candidate described above.

Workspace verifier in `--feature-worktree` mode: **PASS**, 1 expected skip / `NOT_OBSERVED` (external reference-pack source map is absent in this isolated worktree). Changed-file secret pattern scan and `git diff --check`: **PASS**.

No authentic SigLIP2 retrieval-quality evidence is claimed. This receipt does not establish owner approval, formal certification, hosted CI, or release readiness.
