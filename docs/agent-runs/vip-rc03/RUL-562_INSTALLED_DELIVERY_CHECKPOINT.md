# VIP-RUL-562 installed delivery checkpoint

**Disposition:** `RC03_INSTALLED_DESKTOP_OPERATIONAL_ACCEPTED — MCP_SESSION_RESTORATION_PENDING`
**Authority:** VIP-RUL-561 and VIP-RUL-562.
**Goal:** `ACTIVE_INCOMPLETE`. Do not declare campaign closure without the Architect's exact `VIP-RC03-GOAL-COMPLETE` token.

## Installed application and runtime

- Installed application: `~/Applications/VIP Discovery.app`.
- Bundle identifier: `org.centaurioun.vip.local-discovery`.
- Accepted source: `363b38f47ac9e451f3688810f03851a14c1a6976`, tree `c8bb8c07593946a794b5783d48e8c571d28f1e2a`.
- Application executable SHA-256: `8e8570a94ef0697a9386e0afe8d4498f78013183cd8b1a29dee421c5d76cbd23`.
- Active `runtime/current`: `releases/363b38f47ac9-c8bb8c075939`.
- Runtime manifest SHA-256 and `config/runtime.json` delivery pin: `24eea788bef30c1d49601ad9b8672e7a25a0a00fe0743c968e7b0cc7b850a75d`.
- Runtime Python: 3.13.18 arm64. Runtime delivery verification passed against the active release.
- The previous RC02 bundle was retained at `~/Applications/VIP Discovery RC02 pre-RC03.app`; the separate complete snapshot remains at `~/VIP-Discovery-Backups/pre-rc03-20261222`.

The matching runtime was staged under the existing workspace release store and activated with the repository's validated `activate_release()` mechanism before the application bundle was replaced. Both transitions were separately verified. No prior release directory was overwritten. A Python verification import briefly created three bytecode files under the immutable runtime; only those exact generated files were removed immediately, and the final runtime inventory and delivery pin then verified successfully with bytecode writing disabled.

## Installed-product acceptance evidence

One installed-product acceptance lifetime was used. No isolated qualification lifetime, reindex or additional media root was used. One English Desktop search was submitted against the existing `ballet-samples` generation; the authorized second query was not used.

- `ballet-samples`: library ID `lib_39ab62310473429eb116f50cdc1377b5`, 8 sources, 77 indexed windows, generation manifest SHA-256 `5d63c815ffdd7ba0117d6fb6dbe8364a7aae179945e984219ca0b2839d3619e8`.
- `ballet`: library ID `lib_777eab2f076e4b369ddc4843109363b9`, 87 sources, 411 indexed windows.
- The installed UI displayed both libraries with their existing coverage. No source was modified and no index was rebuilt.
- The authentic Desktop query returned six visible results with actual sample-library thumbnails. The selected occurrence was `occ_466f96240e6b5c55bd53ca9f99925863`; the UI displayed its generation identity and temporal label `PTS 737.280–860.160 · 1/15.360`.
- Original-source playback opened in VIP's own player; the observed controls reported elapsed `00:48` and duration `01:48`. Playback was stopped by returning to the result surface; no external player was launched.
- Existing collection `Ballet Highlights` remained visible.
- Settings showed System appearance, Discovery layout, Gallery display, Comfortable density and Inspector on; the runtime status showed the active RC03 release.
- The app was closed using VIP's own application-menu **Quit VIP Discovery** command. Afterwards the exact installed VIP bundle was not running, `personal/owner.sock` was absent, and the trusted model-owner lock was quiescent. No process was force-killed and no command targeted PIDs 13685 or 7729.

Private local receipt (mode `0600`), without query text or media: `~/VIP-Workspace/evidence/vip-rc03-installed-acceptance-20261222/receipt.json`, SHA-256 `6f6340476ac1520e3725169d4dca3610a4e17dcc737c251e77e30fc1ee9ea25d`.

The Architect accepts the installation and Desktop observations from this local evidence. It also accepts the prior bounded authentic Desktop/MCP parity evidence. Independent verification from the Architect conversation cannot itself inspect the Mac's installed binary.

## Rollback custody

Current RC02 application copy: `~/Applications/VIP Discovery RC02 pre-RC03.app`.

Complete pre-RC03 snapshot: `~/VIP-Discovery-Backups/pre-rc03-20261222`. After installation, the snapshot's private inventory receipt was revalidated against all copied content: 1,687 workspace entries, four application files, two preference plists and the Codex configuration file all matched their recorded hashes/modes/symlink targets. The retained RC02 application matched the snapshot app exactly. The snapshot remains separate and untouched; no rollback was needed.

## MCP restoration is pending

The supported `vip_discovery/library_list` tool returned `Transport closed` before installation, during the installed acceptance lifetime and after the app was closed. No MCP query was submitted, and no Codex or MCP configuration was changed. The Architect explicitly rules that this old session-bound transport is not evidence of an RC03 runtime defect and does not justify rolling back the working installed Desktop product.

The only authorized recovery is an Owner-mediated normal Codex restart or a new containing Codex session that preserves the existing MCP configuration. Do not force-close Codex/Brave, alter the MCP configuration, kill processes, or bypass transport controls. In the recovered session, run only these read-only checks:

1. `library_list`
2. `library_status` for `ballet-samples`
3. `library_status` for `ballet`

Confirm that the service resolves the installed RC03 runtime and both existing generations. No additional semantic query is required. After successful restoration, publish a restoration receipt and submit the final delivery evidence to the Architect; terminal Goal authorization remains pending.

## Accepted limitations

- Full 30-frame Figma visual parity was not established.
- Some Research selected-sample previews remain unavailable.
- The historical full Python test-suite discrepancy remains documented; the full suite is not claimed green.
- No archive-scale readiness, Gate promotion, or unobserved playback frame-accuracy claim is made.
- MCP availability is pending the supported Codex session boundary above.

The installed RC03 product remains active on disk; it is safe to launch normally after MCP reconnection. PR #396 remains OPEN/DRAFT. This checkpoint and the prior readiness report contain no private media, model weights, raw query text, credentials or indexes.
