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
