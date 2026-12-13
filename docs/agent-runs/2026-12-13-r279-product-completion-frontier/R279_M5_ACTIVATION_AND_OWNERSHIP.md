# R279 M5 Activation and Ownership

**Shared core:** `M1–M4=FINAL_ACCEPTED_SYNTHETIC`

**M5:** `P2=IMPLEMENTATION_AUTHORIZED`; `P3=AUTHORIZED_AFTER_PATH_OWNERSHIP_VERIFICATION`

The Principal Architect accepted the assembled M1–M4 shared core and released the two M5 adapter lanes in the authoritative conversation on 2026-12-13. This is an additive execution record; it does not change the accepted core or canonical `main`.

## Frozen execution baseline

- M5 base: `058a2e6522034bb2c93d54f7e6d3aaa114c7ed19`, tree `39ed0fef33c3f709c6f434cdf4de67e7102e1846`.
- Execution branch: `codex/vip07-r279-product-completion-20261213`.
- M4 assembly receipt: `R279_M4_CONTROLLED_ASSEMBLY_RECEIPT.md` at the base above.
- M1–M4 accepted blobs and shared contracts remain frozen.

## M5-P2 — MCP adapter

**State:** `IMPLEMENTATION_AUTHORIZED`.

Exclusive five-file ceiling from the Architect's directive and accepted plan:

- `src/vip_fvs/mcp_server.py`
- `src/vip_fvs/mcp_tools.py`
- `tests/vip_fvs/unit/test_personal_local_mcp.py`
- `tests/vip_fvs/unit/test_mcp_tools.py`
- `tests/vip_fvs/integration/test_personal_local_mcp.py`

The adapter must reopen/consume the existing aggregate authorization and session; preserve shared ranking, snapshot identity, durable debits, exact source/time attribution and non-binding `MATCHED` evidence; and must not mint authority, rank locally, or create a parallel retrieval path. It must prove tool schema, reopen-only behavior, result projection and safe failure mapping with focused synthetic tests.

Existing published candidate evidence is preserved but is not treated as accepted: `codex/vip07-r279-p2-mcp-20261213` at `360d72a34f7e673d1e85b4c90b9122419912ec23`, based on `7ea6a12063b5cd098e47fffab0d9a1eb3b7e3bfe`, is stale relative to the M4 baseline. It may be inspected as source material for a fresh M5 candidate; do not rebase, reset, or rewrite its history.

## M5-P3 — desktop adapter

**State:** `PATH_OWNERSHIP_VERIFIED; IMPLEMENTATION_AUTHORIZED`.

The six authorized paths are:

- `src/vip_fvs/bridge.py`
- `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift`
- `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift`
- `tests/vip_fvs/unit/test_bridge_personal_local_search.py`
- `tests/vip_fvs/integration/test_personal_local_bridge.py`
- `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift`

Read-only ownership reconciliation against the current VIP-UI-03 record found no overlap: its N2 lease covers `WorkspacePresentation.swift`, `AdaptiveWorkspaceViews.swift`, `VIPDesktopApp.swift`, `LibraryWorkspaceViews.swift` and `WorkspacePresentationTests.swift`; N4 retains the separate `VIPDesktopApp.swift` route/shell protection. M5-P3 does not own or modify `VIPDesktopApp.swift`, any N2 path, shared core path or collection/playback authority contract. If a newer UI-03 lease or explicit scope conflict appears before a write, hold only P3 and reconcile it.

P3 must consume the same shared aggregate results, preserve exact identities and source-native rational time/half-open PTS intervals, keep `MATCHED` non-binding, and gate original playback through existing source mappings. No adapter-local retrieval/ranking, new authority, parallel playback owner, route insertion, app deployment, GUI execution or real-media playback.

The existing P3 candidate is preserved but not accepted: `codex/vip07-r279-p3-desktop-20261213` at `6e5e4c6a1aae5c42e94959a4387b2ada6b8de309`, based on the old portfolio assembly `d0205e846241f0d5be770d4f083930b472a7b8f5`, is stale relative to M4. Its `.build` directory in the old worktree is untracked generated state and remains untouched. Candidate source may be carried into a fresh M5 branch only after verifying exact path scope and base.

## Execution and release boundaries

Each M5 lane has an exclusive writer and fresh isolated base. Keep existing old-base candidate branches immutable. Use a compliant fresh native execution root when the supported dispatch path permits it; the Architect has conditionally authorized isolated Controller-writer fallback if native dispatch is unavailable, and this must be recorded accurately. Do not claim parallel native execution without observed overlap.

Feature review is required for each immutable M5 candidate. M5 integration remains held until both candidates have independent review and Architect adjudication. Targeted Swift compilation/tests may use the already registered Xcode toolchain and isolated scratch only. No package resolution/download, deployment, GUI operation, model execution, real-media operation, Gate promotion, canonical-main mutation or product-completion claim is authorized.

Authoritative Architect conversation: <https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b1e4920-edf8-83eb-bc4c-3f56bb7d3b17>
