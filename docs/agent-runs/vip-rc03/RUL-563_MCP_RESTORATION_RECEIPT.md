# VIP-RUL-563 MCP restoration receipt

**Disposition:** `MCP_CONNECTION_RESTORED — FINAL_ARCHITECT_DISPOSITION_PENDING`
**Goal:** remains active until the Principal Architect issues `VIP-RC03-GOAL-COMPLETE`.
**Checkpoint base:** signed delivery checkpoint `625220278c79fc562ea23eb2a4304219acb11294`, tree `49ab475336d1cbd2ede12b14694116c0cdd3b83e`.

## Supported MCP checks

After the Owner reopened Codex normally, all three authorized read-only MCP checks succeeded:

| Call | Result |
|---|---|
| `library_list` | `OK`; returned `ballet` and `ballet-samples` with their existing library IDs. |
| `library_status` for `ballet-samples` (`lib_39ab62310473429eb116f50cdc1377b5`) | `AVAILABLE`, `COMPLETE`, generation `5d63c815ffdd7ba0117d6fb6dbe8364a7aae179945e984219ca0b2839d3619e8`, 8 included / 0 excluded sources, 77/77 windows, `can_index=false`. |
| `library_status` for `ballet` (`lib_777eab2f076e4b369ddc4843109363b9`) | `AVAILABLE`, `COMPLETE`, generation `fcf38a53287163d616a0de557720f6df2ff1f433aa5aa951d4c4a6b01ef527ad`, 87 included / 0 excluded sources, 411/411 windows, `can_index=false`. |

The existing Codex `vip_discovery` server configuration was inspected without printing credentials or changing configuration. It uses the `personal-mcp` surface and points into `~/VIP-Discovery`. The same worktree's installed workspace resolves to runtime `363b38f47ac9-c8bb8c075939`, from source commit `363b38f47ac9e451f3688810f03851a14c1a6976` and source tree `c8bb8c07593946a794b5783d48e8c571d28f1e2a`. Runtime manifest SHA-256 is `24eea788bef30c1d49601ad9b8672e7a25a0a00fe0743c968e7b0cc7b850a75d`; the workspace delivery pin matches. The installed bundle remains `org.centaurioun.vip.local-discovery`, executable SHA-256 `8e8570a94ef0697a9386e0afe8d4498f78013183cd8b1a29dee421c5d76cbd23`; strict code-signature verification passed.

No semantic query, reindex, media-root change, application rebuild, or installation action was performed for this restoration check. The pre-existing installed acceptance receipt remains local-only at `~/VIP-Workspace/evidence/vip-rc03-installed-acceptance-20261222/receipt.json`.

## Private receipt

The structured receipt containing these read-only results is stored outside Git at:

`~/VIP-Workspace/evidence/vip-rc03-installed-acceptance-20261222/mcp-restoration-receipt.json`

SHA-256: `b5e7d3678ba704965e3168d79b0cf830cd8ae673682fd2a8c23a32eea3dda6b2`; mode `0600`. It contains no semantic query text, media, credentials or index payload.

## Final disposition requested

The existing campaign branch and Draft PR #396 contain this signed receipt checkpoint. The Principal Architect has been asked to review this evidence and issue the final terminal authorization. No remaining technical action is authorized or needed before that disposition; no final Goal-completion claim is made here.
