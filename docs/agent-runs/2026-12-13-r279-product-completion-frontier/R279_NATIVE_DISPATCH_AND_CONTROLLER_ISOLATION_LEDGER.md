# R279 Native Dispatch and Controller Isolation Ledger

**Current disposition:** `NATIVE_M1_M2_DISPATCH=BLOCKED`; `CONTROLLER_ISOLATED_EXECUTION_FALLBACK=AUTHORIZED`.

## Authority and base

- Architect accepted the multi-source implementation plan and authorized model-free synthetic M1/M2 implementation, with M3/M4 dependency-conditional release, in the required Architect conversation on 2026-12-13.
- C0 contract freeze: `d3a0e02c83a66914d086a8cc26079c8efc704af2`, tree `4a951186bd495c0c1ae17503a5d15227a0abeafd`.
- Canonical local/origin main observation: `8b726fdb38835b808deddf6a654b22575abb3889`.
- The C0 amendment in `docs/superpowers/plans/2026-12-13-vip-r279-multi-source-library-search-implementation-plan.md` freezes M1–M4 ownership, the M2-issued `AuthorizedLibraryQuery` lease and exact construction gate handoff, typed completion and unknown-crash outcomes, and mandatory finite preparation/read bounds before parsing or materialization.
- Later binding clarification: each authorized query atomically reserves exactly one query-budget unit and one constructor-budget unit under one query identity before executor entry. The exact gate claims that existing constructor reservation before physical entry and cannot reserve/debit a second time. Both units remain charged on failure or unknown outcome; no refund or lease retry.

## Native dispatch evidence

- Requested two fresh native execution roots for M1 and M2 with GPT-6 Luna / Medium, exact project, existing milestone branches and first-turn read-only base verification.
- Two full M1/M2 `create_thread` calls and one minimal read-only project/worktree `create_thread` call returned `create_thread received invalid arguments`.
- No native worker thread or worker worktree was created. Current thread inventory showed no M1/M2 worker or pending creation result.
- Exact root cause: `NOT_ESTABLISHED`. Platform defect: `NOT_ESTABLISHED`. Do not retry speculative payload variants. Reassess only with material new schema, capability, or diagnostic evidence.
- Observed native M1/M2 concurrency: zero.

## Explicit execution exception and lease

The Principal Architect explicitly authorized the Lead Controller to act as direct implementation writer for this R279 M1–M4 frontier in dedicated, verified isolated worktrees while compliant native dispatch remains unavailable. This is not native H3 dispatch and must not be described as native or parallel worker execution. Shared-checkout implementation and in-process relabeling as native workers are prohibited.

M1 executes first. Its exact exclusive paths are:

1. `src/vip_fvs/personal_local_library_snapshot.py`
2. `src/vip_fvs/personal_local_library_artifacts.py`
3. `src/vip_fvs/ordinary_v2_output_evidence.py`
4. `tests/vip_fvs/unit/test_personal_local_library_snapshot.py`
5. `tests/vip_fvs/unit/test_personal_local_library_artifacts.py`
6. `tests/vip_fvs/integration/test_personal_local_library_snapshot.py`

M2 is separately leased to the isolated M2 worktree after M1 BUILD_GREEN and immediate review dispatch, subject to Controller capacity. Its exact two paths are `src/vip_fvs/personal_local_library_session.py` and `tests/vip_fvs/unit/test_personal_local_library_session.py`. M1 and M2 never share source paths. M3 begins only after verified M1/M2 integration and contract reconciliation; M4 after verified M3 integration. M5 remains held until core acceptance.

## Pre-write state

- Branches `codex/vip-r279-m1-library-snapshot-20261213` and `codex/vip-r279-m2-library-session-20261213` were created at the exact C0 base and were not checked out in any listed worktree at inventory time.
- No implementation worktree has yet been created; no product source edits or tests have begun.
- Before each first source write, verify the dedicated worktree path, shared Git directory, branch, exact HEAD/tree, clean state, exclusive lease, registered runtime, preserved worktree-specific `PYTHONPATH`, and imported project module origins.
- Requested executor/model settings are GPT-6 Luna / Medium; effective metadata is `NOT_OBSERVED` in this Controller-owned mode.

## M1 worktree readiness

- Dedicated M1 worktree: `/Users/yusuf/.codex/worktrees/vip-r279-m1-library-snapshot-20261213/video-intelligence-pipeline`.
- Common Git directory: `/Users/yusuf/Repos/video-intelligence-pipeline/.git`.
- Branch: `codex/vip-r279-m1-library-snapshot-20261213`.
- Initial HEAD: `d3a0e02c83a66914d086a8cc26079c8efc704af2`; initial tree: `4a951186bd495c0c1ae17503a5d15227a0abeafd`; initial state clean.
- The registered `eg2_runtime_v2` interpreter was validated with the project bootstrap: `READY_MODEL_FREE`, CPython 3.13.18 / macOS arm64 runtime, pinned lock `f2cc0cf...`. It lacks `pytest`, so it is not selected as the test runtime.
- Selected existing test interpreter is the project regression-instruction path `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python`, validated as CPython 3.13.18 / arm64 with `pytest`, NumPy and Pillow importable. `PYTHONPATH=src:experiments:tests/vip_fvs/unit` was applied for the probe. `vip_fvs` and `vip_fvs.ordinary_v2_output_evidence` both resolved from this M1 worktree. No tests were run during this readiness check.

## Boundaries

Model-free synthetic development only. No real/protected source, actual model load/inference, dependency/model download, provider activity, production, Gate promotion, canonical-main integration, destructive cleanup, or automatic historical authorization migration. Preserve each isolated worktree and candidate until its exact evidence and disposition are durable.
