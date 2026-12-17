# VIP-FIN-26 E12 Receipt

## Identity

- Task: VIP-FIN-26 / E12 / MCP parity, under the pinned E12 packet row in `docs/superpowers/plans/2026-12-17-vip-discovery-packets.md` at `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`.
- Worktree: `/Users/yusuf/.codex/worktrees/7a9e/video-intelligence-pipeline`.
- Starting composed head: `61bbbbd586e3153735942648a1d4cfd5224fd231`, tree `3274280dd6835b64c5268d7d311d28737b9e51fc`.
- B22 parent: `c85f37ad4ad85fd26051df07e3261bbad12668f7`, tree `66ebce0265340ba4c364f9685ac5431448f92377`.
- E11 source candidate: `f4ab9da0f95205dee2c9447a3ed674722d272779`; composed via signed cherry-pick commit `61bbbbd586e3153735942648a1d4cfd5224fd231`. The source candidate is therefore not an ancestor; the E11 receipt and test changes are present in the composed tree.
- Starting worktree was clean. Under VIP-RUL-203, the bounded MCP serializer projection is now changed; no shared retrieval path or live source resolver was added.

## Changes and observed behavior

Extended `tests/vip_fvs/integration/test_personal_local_library_search.py` to compare the direct CLI result and Personal Local MCP adapter result using the same generated two-member snapshot, verified compatibility profile, exact original query (`blue door`) and top-k. The comparison covers ordered hit fields, occurrence and source revision identity, generation and revision, half-open source-native PTS intervals with rational timebases, score/rank, evidence class, and eligibility. It also checks snapshot/profile compatibility identity, rejects use of a closed session handle, and confirms the MCP payload contains no temporary test-root path.

The existing B22 generated fixture retains the tied occurrence order and distinct source revisions. Its `unseen song` control still returns nearest candidates with score `0.0`; this API does not define abstention, so the test does not treat zero-score hits as confirmed matches. Existing altered-revision coverage continues to verify refusal before runtime construction.

Under VIP-RUL-203, Personal Local hits now expose public `source_availability: UNKNOWN` and `source_availability_evidence: NOT_OBSERVED`; no original-source resolver was added. The existing shared search handler maps its already-authorized evidence values `AVAILABLE` and `UNAVAILABLE` directly and maps `NOT_OBSERVED` to public `UNKNOWN`, preserving the raw evidence marker separately. Generated tests compare direct discovery results with the existing MCP search projection for all three evidence states and confirm rank/count do not change. The Personal Local MCP protocol test confirms its absent-evidence state and keeps its existing locator exclusion, identity, ranking, and query behavior assertions.

AI rewrite / B21 assisted-query behavior is a separate trace and was not exercised or conflated with this original-query parity test. No real media, external client, provider/model call, model weights, protected locator, or production operation was used.

## Verification

Focused commands use the existing compatible Python 3.13.18 environment at `/Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python` (pytest 8.3.3; NumPy 2.5.5; Pillow 13.0.0; anyio 4.16.0; MCP 2.3.0). The environment was not modified. Worktree-local source/test import paths, bytecode suppression, and disabled pytest cache isolated execution.

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts:$PWD/tests/vip_fvs/unit:$PWD/tests/vip_fvs/integration" /Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_personal_local_mcp.py
```

Result: **6 passed in 0.66s**. `git diff --check` passed. A preliminary run with the smaller existing A12 environment could not collect the MCP integration because `anyio` was absent; the missing-package result was environmental, no package was installed, and the complete already-existing environment resolved it.

Evidence is generated-fixture local integration only. It establishes neither real-media source availability nor hosted MCP client behavior. Missing direct source-resolution evidence remains `NOT_OBSERVED`/public `UNKNOWN`; no live resolver, source probe, or new production-path owner was added. No push or canonical-main integration occurred.

## Changed paths

- `src/vip_fvs/mcp_tools.py`
- `tests/vip_fvs/integration/test_mcp_shared_parity.py`
- `tests/vip_fvs/integration/test_personal_local_mcp.py`
- `docs/agent-runs/2026-12-17-vip-fin-26/E12/RECEIPT.md`

## VIP-RUL-206 scoped E12-C1 disposition

- **Exact signed candidate:** `1d788a041f32784114a09fb7a88ae2e7a223b009` (tree `13301a94809f1d452cf8e7c2b0a191fa75dc344e`).
- **Independent review:** PASS; no scoped projection or disclosure issue found.
- **Independent exact-candidate reproduction:** **6 passed** across `test_mcp_shared_parity.py` and `test_personal_local_mcp.py` using the shared Python 3.13 environment, worktree-local imports, bytecode suppression and disabled pytest cache.
- **Disposition:** E12-C1 serializer/parity component is `COMPONENT_VERIFIED` for the bounded generated scope.

The reviewer confirmed `AVAILABLE` and `UNAVAILABLE` are preserved, `NOT_OBSERVED` becomes public `UNKNOWN` while retaining evidence state, direct/MCP status-count-rank parity remains stable, and Personal Local MCP retains locator exclusion. This scoped disposition does not close VE12: actual missing-original behavior remains `NOT_OBSERVED`, and no live resolver, real-media behavior, hosted MCP client behavior or production operation is established. No new resolver implementation is authorized or required for this scoped acceptance.

## VIP-RUL-219 / VIP-RUL-220 E12-C2 capability extension

- **Authorized base:** `6d56b4323f703cd7ac4beafae9864e7b2f694412`, tree `0f8926448bc79d59ae5a09bb1470d2a3252bf782`.
- **Frozen ownership:** this receipt plus `src/vip_fvs/source_adapter.py`, `src/vip_fvs/discovery_service.py`, and `tests/vip_fvs/integration/test_mcp_shared_parity.py` only.
- **Implementation:** With a matching, current source-playback authorization and a unique preserved, verified manifest binding, shared discovery performs a no-follow stat/open/fstat observation on the trusted manifest path. It reports `UNAVAILABLE` only for observed absence, `AVAILABLE` when the bound regular single-link file is successfully opened and its identity remains stable through the observation, and `NOT_OBSERVED` for unauthorized, ambiguous, inaccessible, or indeterminate cases. `O_NONBLOCK` prevents a path-swap race from blocking on a non-regular object. No bytes are read or hashed.
- Existing explicitly supplied availability evidence retains precedence. Unauthorized requests do not probe. Identity/currentness remains distinct: changed generated bytes can still display availability while existing playback resolution rejects the stale digest. Direct and MCP responses share the same discovery projection; retrieval identity, rank and native timing remain unchanged. Cached preview remains independent. No schema, persistence, watcher, scanner, reindexing, locator disclosure, or playback grant was added.
- **TDD and verification:** Before implementation, the new authorized-missing-original case failed as expected (`NOT_OBSERVED` versus required `UNAVAILABLE`). After implementation, exact worktree imports resolved to this checkout's `src/vip_fvs/discovery_service.py` and `src/vip_fvs/source_adapter.py`. The focused parity and discovery suite passed **30 tests** using the existing read-only shared Python 3.13.18 environment (pytest 8.3.3), explicit interpreter, worktree-local `PYTHONPATH`, bytecode suppression, importlib mode and disabled pytest cache. No package was installed and the shared environment was not modified. `git diff --check` passed.
- Command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts:$PWD/tests/vip_fvs/unit:$PWD/tests/vip_fvs/integration" /Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/unit/test_discovery_service.py
```

- Evidence is generated-fixture local integration only. It does not establish production filesystem availability, current revision identity from availability alone, hosted MCP client behavior, real-media operation, or production playback authority. No real media, provider/model, or protected runtime was used. Candidate commit and independent exact-candidate review are pending; therefore E12-C2, E12 and VE12 are not yet accepted or satisfied.

## VIP-RUL-222 delegated E12-C2 acceptance

- **Exact candidate:** `3213050daeef45defc88079d99455b74bfd07e8e` (tree `84630ca3fec86dcc074a78bf32ad065af6ebce99`), sole parent `6d56b4323f703cd7ac4beafae9864e7b2f694412`; exact authorized four-path ownership verified.
- **Independent exact-candidate review:** PASS, thread `01a28566-15e5-7c60-8f09-f0d7c61024dc`. Reviewer confirmed matching playback authorization before probing, unique preserved manifest binding, generated missing-source observation, no-follow regular single-link stat/open/fstat and metadata stability, nonblocking open, unchanged retrieval/rank/native timing, direct/MCP projection parity, separate availability and currentness, cached preview independence, no public path/playback disclosure, and safe fixture preservation.
- **Independent reproduction:** focused parity/discovery tests **30 passed in 0.42s** using the explicit shared read-only Python 3.13.18 interpreter, worktree-local imports, bytecode disabled and pytest cache disabled. Reviewer verified imports resolve inside its exact-candidate checkout and `git diff --check HEAD^ HEAD` passes.
- **Disposition under delegated authority:** E12-C2 `COMPONENT_VERIFIED`; E12 `COMPONENT_VERIFIED`; VE12 `SATISFIED`.
- **Evidence boundary:** generated fixtures only. No real media, model/provider, protected runtime, hosted MCP client, production operation or playback authority was exercised or established.
- **Publication:** this signed receipt update records the delegated disposition. It does not authorize canonical-main integration.
