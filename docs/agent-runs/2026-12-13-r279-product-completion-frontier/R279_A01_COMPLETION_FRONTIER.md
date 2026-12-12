# R279-A01 Product Completion Frontier

**Status:** assessment consolidated; awaiting Principal Architect adjudication
**Goal:** `VIP07-R279-PRODUCT-COMPLETION-FRONTIER`
**Assessment base:** `0660a4907cddd5fe092f14da0e6165e9d5903a35` (`f9ab3a02bfdfef02e74da072adf725229f6a3b4b`)
**Controller lane:** `codex/vip07-r279-product-completion-20261213`
**Scope:** documentation/ledger only; no product sources changed and no product tests run.

## Executive decision

The product core and bounded local execution exist. The shortest path to practical completion is to make that capability independently reusable and reachable from the two approved product surfaces. The evidence identifies three connected gaps: Personal Local currently couples a fresh build to each query; independent MCP does not expose the Personal Local retrieval session; and the desktop bridge/presentation does not yet provide the Personal Local result journey with useful preview/playback actions. These are wiring and workflow gaps around existing implementations, not grounds for a new model, database, provider, or architecture.

The smallest initial implementation wave is **R279-P1**, a reusable, read-only Personal Local query against an existing integrity-checked generation, with CLI/API acceptance proving index-once/query-many without re-encoding. This creates a stable seam for **R279-P2** (independent MCP adapter) and **R279-P3** (desktop workflow). P2 and P3 can be designed in parallel after their consumed contracts are fixed, but should not duplicate or redefine retrieval DTOs or trust/authority behavior. Real-content usefulness and native playback qualification remain separate evidence needs; this assessment did not access media or execute inference.

## Evidence and dispositions

| ID | Essential outcome and observed gap | Existing implementation/reuse | Dependencies and exclusive source scope proposal | Smallest acceptance check | Authority and disposition |
|---|---|---|---|---|---|
| R279-P1 | Build/index once, then issue a new Personal Local query without rebuilding or re-encoding. Current `personal-local-query` starts a fresh build-plus-query transaction; it does not query a prior durable index. | Persistent generation and direct `retrieve_multi_source()` query seam: `src/vip_fvs/multi_source_retrieval.py:252`; multi-source CLI separates index/query and verifies two queries share a generation: `src/vip_fvs/cli_multi_source.py:331`; unchanged-source handling is tested in `tests/vip_fvs/integration/test_multi_source_indexing.py:507`. Personal Local workflow is in `src/vip_fvs/personal_local_video.py:1577` and prepared-input verification at `:1634`. | Depends on the accepted snapshot/manifest identity and query path. Proposed ownership: `src/vip_fvs/personal_local_video.py`, its CLI/handler entry point, and focused Personal Local unit/integration tests only. | Create a synthetic generation once; invoke two separate query operations; assert identical generation identity, no second window encoding/build, and preserved source digest + integer PTS/rational timebase attribution. | Ordinary implementation is within the approved product; no real/protected inputs. **AUTHORITY_BLOCKED** during documentation-only A01; queue as the next code task with a binding exclusive lane directive. |
| R279-P2 | Independently usable MCP discovery over an existing Personal Local generation. Current independent MCP advertises Strict/admitted and supervised Local V2 search, with no Personal Local session/tool wiring. | Existing MCP tool/startup composition: `src/vip_fvs/mcp_server.py:50,250`; reuse the shared retrieval projection and read-only artifact open path. Keep BUILD/consent separate from agent read access. | Depends on the read-only pinned-generation query contract from P1. Proposed ownership: MCP session/tool adapter and its tests, excluding P1 files and shared DTO changes unless explicitly coordinated. | Start MCP with a synthetic accepted Personal Local generation; call the discovery tool and verify source-attributed hits, bounded evidence, safe denial on Strict/profile mismatch, and no build/consent side effect. | Ordinary implementation is within product scope; no protected media/provider use. **DEPENDENCY_BLOCKED** on P1 contract and next directive. |
| R279-P3 | Usable desktop discovery journey: Personal Local entry, explicit build preview/consent, results with source-native timing, and usable original preview/playback where identity mapping allows. Current bridge has no Personal Local workflow/session; Swift `VIDEO_WINDOW` detail presentation explicitly marks playback, preview, similarity, and collection actions unavailable. | Existing bridge in `src/vip_fvs/bridge.py:27`; existing library/preview/playback contexts; existing DTO and presentation structures. Relevant view finding: `apps/macos/VIPDesktop/Sources/SharedRetrievalViews.swift:105`. Research/prototype PRs #339–#343, #346, #347 are unmerged and not adopted implementation. | Depends on accepted Personal Local query/result contracts; playback requires existing source identity mapping and must not invent time coordinates. Proposed ownership: bridge adapter plus dedicated Swift presentation/workspace paths, with explicit path ownership and no backend contract edits in parallel. | Synthetic UI/bridge journey from workload preview through consented build and query to a source-attributed result; assert PTS/timebase display and guarded original playback identity mapping. | Product UI work is in scope; real source playback/usefulness requires separate applicable authority. **DEPENDENCY_BLOCKED** on stable P1 result contract and separate playback evidence. |
| R279-P4 | Establish real-content retrieval usefulness and native-player behavior after product access paths exist. Existing bounded accepted execution evidence does not establish generalized semantic quality; C records R277 actual-model execution on deterministic synthetic input and A15 limitations, while R276 explicitly leaves native player and real-media qualification unobserved. | Reuse accepted R276/R277/R278 receipts; do not repeat prior build/query or delegated qualification. | Requires the proper source-specific rights, input, and separately applicable execution release. No source-write scope in A01. | Owner-approved small real workload with predeclared useful-moment judgments, source-native timing checks, and original playback verification. | **AUTHORITY_BLOCKED** under A01 (real/protected source access and inference excluded); schedule only after P1–P3 reachability and a distinct release.

### Integration order

```text
accepted persistent generation + manifest identity
                     |
                     v
       P1 Personal Local reopen/query contract
              /                    \
             v                      v
     P2 independent MCP       P3 desktop bridge/UI
              \                    /
               v                  v
       synthetic surface parity and acceptance
                     |
                     v
      separately released P4 real-content utility/playback
```

P2 and P3 consume P1; they must not fork result identity, timing, or trust semantics. The MCP path remains read-only and independently runnable. BUILD consent remains an explicit desktop workflow. Original-media playback is distinct from editing/export.

## Six-cycle decision synthesis

1. **Evidence and intent.** PRODUCT.md prioritizes local-first useful-moment discovery, reusable indexing, natural-language retrieval, source-attributed native temporal results, independent MCP, shared core, desktop library/search, and original-media inspection/playback. The accepted R278 evidence closes its execution goal and supports bounded local BUILD/query and synthetic delegated execution. It does not prove that MCP/desktop can reach Personal Local, that Personal Local reuses an index across invocations, or that synthetic hits are useful on real content.
2. **Alternatives.** Reuse current persistent multi-source indexing/query and retrieval projections. Do not rebuild an indexing stack, add another database/model/provider, redo UI research, or merge prototype PRs: none is required by the demonstrated gaps. Do not reopen R278 or repeat its accepted execution campaign.
3. **Assumptions, invariants, authority.** Sources remain immutable; keep native PTS/timebase, source digest, and evidence classes intact. Strict and Personal Local authority remain distinct. Read-only MCP cannot trigger BUILD or acquire consent. A01 excludes real/protected media, inference, providers, production, Gate promotion, canonical-main integration, and Gate 3.
4. **Dependencies, ownership, interfaces, tests.** P1 owns the Personal Local reopen/query seam and its tests; P2 owns MCP adapter paths; P3 owns bridge and desktop presentation paths; each receives exclusive paths on its own lane. P2/P3 depend on P1's accepted DTO/identity behavior. Acceptance begins with synthetic artifact contracts; no surfaces should independently redefine attribution or time.
5. **Adversarial failure and recovery.** Reject stale, mismatched, or Strict-profile artifacts at the open/query boundary. Prevent accidental rebuilds on query. Refuse ambiguous source occurrence attribution unless existing explicit expansion policy is used. Preserve safe playback identity checks; no semantic timestamp becomes frame-accurate. Test subprocess/runtime selection with the verified Python recipe below.
6. **Integration and stop conditions.** Implement P1 first; once its contract is stable, dispatch P2 and P3 on disjoint files. Stop or hold only a task if contract identity, authority, or ownership is unclear. Keep P4 parked until the separately required source-specific authority and usefulness protocol exist. A01 ends at Architect adjudication, not by declaring the product complete.

## Acceptance evidence matrix

| Evidence | Establishes | Does not establish |
|---|---|---|
| R276 synthetic implementation/qualification receipt | Personal Local synthetic build, persist, reopen, query, publication and regression coverage; recorded union 740 passed, 1 skipped, 3 subtests passed, 2 baseline-reproduced expired-fixture failures (C review). | All-green repository state, general real-content quality, MCP/desktop parity, native-player operation. |
| R277 attempt 002 receipt | One pinned actual-model build+query on deterministic synthetic inputs; two source-attributed hits with integer PTS and rational timebase (B/C review). | Semantic quality, real media, native-player operation, general qualification. |
| R278 A15 accepted receipt and accepted project state | A bounded accepted attempt/resource record; the project handoff states the actual real-source Personal Local BUILD+query workflow succeeded. This confirms that the core can execute the bounded local workflow. | Model-consumed tensor identity, prepared-input post-run remeasurement, playback eligibility, broad retrieval usefulness, and reachability through MCP or desktop. |
| Product/source inspection in A/B | Persistent retrieval exists; Personal Local does not independently reuse a generation; MCP and desktop cannot reach that Personal Local workflow today. | A deployed/final product journey or cross-surface real retrieval result. |
| Canonical and PR state observed in C | Canonical main `8b726fdb`; accepted engineering base `0660a490`; PR #344 and #345 remain open/unmerged; UI research/prototype PRs remain unmerged. | That those branches/PRs are canonical or adopted. |

Historical unresolved secret-scan evidence remains preserved in its existing records. This frontier does not expose sensitive content or launch a new security campaign. PR #344 remains historical incident evidence; #345 remains unmerged proposal.

## Concurrent N2 ownership reconciliation

Chain B's read-only product-access inspection found no shared native workspace contract change. The Principal Architect independently reviewed the published N2 plan and issued `N2_NON_OVERLAP_CONFIRMED / PROCEED`: N2 may execute N2-A and N2-B with sole write ownership of `WorkspacePresentation.swift`, `AdaptiveWorkspaceViews.swift`, `VIPDesktopApp.swift`, `LibraryWorkspaceViews.swift`, and `WorkspacePresentationTests.swift`. R279 Chain B remains read-only. Existing bridge, MCP, retrieval, startup, authorization, and shared operational contracts are preserved; any new shared-contract change requires coordinated adjudication before modification. Neither workstream should wait without a concrete dependency or ownership conflict. The disposition was sent to the requesting native thread.

## Runtime and execution record

- Registered model runtime `eg2_runtime_v2` resolves to the existing macOS arm64 CPython 3.13.18 interpreter under `~/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-.../bin/python`. Existing torch 2.15.0, torchvision 0.29.2, transformers 5.27.0, Pillow 13.0.0, and NumPy 2.5.5 imported from that profile. It was not modified.
- Existing R215 test interpreter `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python` and package set were verified. The accepted offline `uv` recipe resolved pytest 8.3.3, NumPy 2.3.5, Pillow 12.0.0 from R215 site-packages while keeping torch stack on EG2 v2. Command readiness check only: `uv run --offline --no-project --python "$VIP_TEST_PYTHON" --with-requirements requirements/gate0.lock python -m pytest --version`. It reported pytest 8.3.3. No package was installed and no test suite ran.
- R276 local `.venv` was inspected: CPython 3.14.9 with pytest 9.2.0; not selected for pinned 3.13 tests.
- Reusable R276 test recipe (run only when a later task requires tests): `PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/experiments/persistent_local_index/tests:$PWD/tests/vip_fvs/unit:/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/lib/python3.13/site-packages" uv run --offline --no-project --python "$VIP_TEST_PYTHON" --with-requirements requirements/gate0.lock python -m pytest <focused-paths>`; set `VIP_TEST_PYTHON` to the verified R215 interpreter first and verify import origins from the target worktree.
- Three fresh native Codex roots were created before waiting, all requested `gpt-6-luna` / medium, on the same exact base. Thread IDs: A `01a26c8d-0c69-77f1-aea5-d6f50ea2f964`, B `01a26c8d-0ec3-7b90-a5ab-577a8b093b61`, C `01a26c8d-0ebd-72a3-b232-273924ba3dd5`. Each initial startup was detached and correctly stopped on branch mismatch. The serialized Worktree Admin bound its already verified unique branch, then each assessment was continued read-only; all returned substantive findings. Final worktree state: exact base/tree, clean, no tests, no product writes. Tool metadata reports Luna/medium; workers themselves could not inspect effective model settings. No in-process subagents were used because each root covered a distinct area.
- A shell preflight failure was traced to zsh's special `path` variable clearing `PATH`; a separate creation command's exit 1 was only a non-matching `show-ref` wildcard. The A/B/C refs were independently verified present at the base, so no recreation occurred. Architect was informed and closed this as an invocation/verification error, not a product defect.
- Comprehensive R275/R276 handoff was fetched by exact immutable commit `c0c6d6b076d775c783192d5f9603f69821323a56`; correction to the initial handshake was sent. It is absent from canonical main and accepted R278 HEAD but present at the named commit.

## Current publication lane

Controller worktree: `/Users/yusuf/.codex/worktrees/vip07-r279-product-completion-20261213/video-intelligence-pipeline`
Branch: `codex/vip07-r279-product-completion-20261213`
Base/HEAD before this ledger: `0660a4907cddd5fe092f14da0e6165e9d5903a35`
Canonical main last observed: `8b726fdb38835b808deddf6a654b22575abb3889`
Writable paths: this dedicated R279-A01 documentation directory only.
