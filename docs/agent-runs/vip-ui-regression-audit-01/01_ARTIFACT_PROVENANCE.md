# VIP-UI-REGRESSION-AUDIT-01 — Artifact Provenance & Deployment Forensics

**Owner:** Agent A (`provenance`)  
**Mode:** Read-only forensic inspection (no apps, code, configs, runtime pointers, or operational data modified)  
**Path normalization:** All home directory paths are normalized to `~`.

## Executive Summary

1. **Previously accepted operational RC02 app (`~/Applications/VIP Discovery.app`) is intact and unmodified.** It matches the operational release symlink `~/VIP-Discovery/runtime/current -> releases/31695f19fe82-d34f7857bbe7` (mtime `2026-12-20 04:56:05`), carries bundle identifier `org.centaurioun.vip.local-discovery`, binds `Info.plist` (`Info.plist entries=11`), has `VIPDiscoveryWorkspace = ~/VIP-Discovery`, and is pinned to operational runtime manifest `673ff9d0746432b9cca190d9b8fd6027a5e04a8de2fe9828dc91171b9e686685`.
2. **A separate temporary Codex development app bundle is currently RUNNING (`PID 82497`).** It is `/private/tmp/vip-native-ui-nui02.app/Contents/MacOS/VIPDesktop`, launched at `22:34` with `--development-runtime` pointing at the Codex worktree `~/.codex/vip-native-ui-figma-parity`.
3. **The running temporary bundle is NOT properly bound to an operational bundle identity or Info.plist.** Its `codesign` reports `Identifier=VIPDesktop-555549440e860f15246230bf84c6601597fa84bb`, `Info.plist=not bound`, `Sealed Resources=none`, and its `Info.plist` lacks `VIPDiscoveryWorkspace`.
4. **The Codex worktree is 1 local commit ahead of remote AND dirty.** `codex/vip-native-ui-figma-parity` is at local `HEAD` `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` (ahead of `origin/codex/vip-native-ui-figma-parity` at `972813663edd56d3bffe57d7317131e39f964ec7`) with **11 modified tracked files** plus untracked build artifacts and `FIGMA_TRACEABILITY_MATRIX.md`.
5. **Epistemic boundary (confirmed running process vs viewed window):** Evidence confirms `PID 82497` (`/private/tmp/vip-native-ui-nui02.app`) is the **only currently running VIP GUI process**, is unbound (`Info.plist=not bound`), and predates the worktree's current `.build/release` (`23:14`) and `.build/debug` (`23:27`) outputs. Which window the Owner actually launched or visually inspected is **NOT_OBSERVED** by this read-only forensic pass, though `PID 82497` is the sole active candidate.

---

## 1. Source Commits, Trees, and Local vs Remote State

| Surface | Branch | Local HEAD | Tree | Remote Ref | Clean / Dirty |
|---|---|---|---|---|---|
| Operational RC02 baseline | `antigravity/vip-rc02-product-delivery` | `c02f53297f5e1d4714932e3d21eeccaeb795659b` | `8bae0104abe4c100c1a86424decd31a1170632ea` | `c02f53297f5e1d4714932e3d21eeccaeb795659b` | Clean (untracked `apps/macos/VIPDesktop/.build/` only) |
| Audit worktree | `antigravity/vip-ui-regression-audit-01` | `c02f53297f5e1d4714932e3d21eeccaeb795659b` | `8bae0104abe4c100c1a86424decd31a1170632ea` | N/A | Clean at inspection start |
| Codex UI worktree (`~/.codex/vip-native-ui-figma-parity`) | `codex/vip-native-ui-figma-parity` | `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` | `17b131ed49b75c5fd7c030a689061c4f48716638` | `972813663edd56d3bffe57d7317131e39f964ec7` | **Dirty** (11 modified tracked files; untracked `.build/`, `apps/macos/VIPDesktop/.build/`, `docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/FIGMA_TRACEABILITY_MATRIX.md`) |

- RC02 commit subject: `docs(rc02): record Stages C-E operational acceptance and installed delivery` (`2026-12-20 15:34:13 +0300`).
- Codex local HEAD subject: `Mount unified library workspace with RC02 catalog` (`2026-12-20 22:35:23 +0300`).
- Codex worktree stash list: **empty**.
- Modified tracked files in `~/.codex/vip-native-ui-figma-parity`:
  - `apps/macos/VIPDesktop/Sources/BridgeContracts.swift`
  - `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift`
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift`
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalDiscoveryStateTests.swift`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift`
  - `docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/LEDGER.md`
  - `src/vip_fvs/personal_library_management.py`
  - `tests/vip_fvs/unit/test_personal_library_management.py`

---

## 2. Installed vs Temporary App Bundles & Native Executable Hashes

No VIP apps exist in `/Applications` (only unrelated `Prime Video.app`, `Video Duplicate Finder.app`, `VideoProc Converter AI.app`).

| App Bundle / Build Output | mtime | Size (bytes) | Executable SHA-256 | `CFBundleIdentifier` | `codesign` Identifier & Binding | Status |
|---|---|---|---|---|---|---|
| `~/Applications/VIP Discovery.app` | Dec 20 04:56:05 | 4,321,040 | `a1ecc1ccf099037abe69f0786f739217c2f1a1ef8422cea8830bb0b2732ac2f0` | `org.centaurioun.vip.local-discovery` | `org.centaurioun.vip.local-discovery`, adhoc, `Info.plist entries=11`, `Sealed Resources version=2` | **Accepted RC02 operational app** |
| `/private/tmp/vip-native-ui-nui02.app` | Dec 20 22:34:37 | 9,855,824 | `65c8c42e3188bf007cd6be9455a7bd997c954f9120701699575f6d95e16f1527` | `org.centaurioun.vip.nativeui.nui02` | `VIPDesktop-555549440e860f15246230bf84c6601597fa84bb`, adhoc, `Info.plist=not bound`, `Sealed Resources=none` | **Currently RUNNING (`PID 82497`)** |
| `/private/tmp/vip-native-ui-generated-r475.app` | Dec 20 22:02:34 | — | `7ace011253f9513124c93ca4ca4f028c96f404c843e42e79b5139edaf7027e59` | `org.centaurioun.vip.nativeui.r475fixture` | `VIPDesktop-555549442463369beab83f81878265751974512a`, adhoc, `Info.plist=not bound` | Temporary fixture bundle |
| `/private/tmp/vip-native-ui-generated.app` | Dec 20 21:50:43 | — | `7ecbb1704ff2537e47910444c1ce508547e2a035f0b7aa7900333ec6da46cd52` | `org.centaurioun.vip.nativeui.generatedfixture` | `VIPDesktop-5555494428d152b133e73986ae963ca93f1d294e`, adhoc, `Info.plist=not bound` | Temporary fixture bundle |
| Codex worktree `.build/debug/VIPDesktop` | Dec 20 23:27 | 10,806,288 | `53c859adc93fe76da9700f088c418c0ee69b93c9a27d7c8b5551d77a7bdaf0fb` | — | Raw SwiftPM debug build | **Newer than running `nui02.app`** |
| Codex worktree `.build/release/VIPDesktop` | Dec 20 23:14 | 4,865,480 | `6b1317c5d578f4520e7ce24a8e99fc992cff659fa23afe42d6c009c0eb69fa59` | — | Raw SwiftPM release build | **Newer than running `nui02.app`** |
| RC02 worktree `.build/debug/VIPDesktop` | Dec 20 04:08 | 9,461,648 | `0cbb8789c222db83a0516935be64a03d845d6698dd9e3bf575ad6cb84c00103f` | — | Raw SwiftPM debug build | Pre-install build |
| RC02 worktree `.build/release/VIPDesktop` | Dec 20 04:21 | 4,346,120 | `9168770e2771d46ac52d12f176112147f2d2e720754238da4042b3e69c549524` | — | Raw SwiftPM release build | Pre-install release build (pre-bundle signing) |

Note: `/tmp/vip-native-ui-*.app` are the same macOS `/private/tmp` paths.

---

## 3. Operational Runtime State (`~/VIP-Discovery`)

- `~/VIP-Discovery/runtime/current` -> `releases/31695f19fe82-d34f7857bbe7` (symlink mtime `Dec 20 15:21`).
- Release directory `releases/31695f19fe82-d34f7857bbe7` contains: `application/`, `launchers/`, `release-manifest.json` (31,580 bytes, `Dec 20 04:56`).
- Older preserved releases exist alongside it: `a2fe43f053f5-9010e2fd5d8b` (`Dec 19 23:08`) and `d63a8e726186-7ed9a9a3f78b` (`Dec 19 23:14`).
- `~/VIP-Discovery/config/python-executable`: `~/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python`.
- `~/VIP-Discovery/config/runtime.json`:
  - `authority`: `PERSONAL_LOCAL`
  - `allowed_root`: `null`
  - `delivery_pins.manifest`: `673ff9d0746432b9cca190d9b8fd6027a5e04a8de2fe9828dc91171b9e686685` (previous `runtime.json.bak` had `c0e51f7a36298391d7102b7e5d0aa8c70bfdb04c18787690a4304094611ea41e`).
  - `models[0]`: `eg2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`.

---

## 4. Running Processes & Launch Arguments

Observed running VIP-related processes:
- **GUI app (`PID 82497`, started `10:34PM`):**
  `/private/tmp/vip-native-ui-nui02.app/Contents/MacOS/VIPDesktop --python-path ~/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python --project-root ~/.codex/vip-native-ui-figma-parity --development-runtime`
- **Operational backend / MCP:**
  - `PID 47144` (`9:01PM`): `~/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python -P -B -m vip_fvs.personal_delivery owner` (with multiprocessing helpers `47160`, `47161`, `47179`).
  - `PID 47015` (`9:01PM`) and `PID 59952` (`9:31PM`): `python -P -B -m vip_fvs.personal_delivery mcp`.
- **Background test/fixture processes:**
  - `PID 66486` (`9:49PM`): `python tests/vip_fvs/integration/personal_library_fixture.py gui-owner`
  - `PID 69993` (`9:57PM`): `python /tmp/vip_generated_assemble.py`
  - `PID 95390` (`11:10PM`) and `PID 96386` (`11:11PM`): active `pytest` runs under `~/Repos/video-intelligence-pipeline/.venv/bin/python`.

---

## 5. Assessment: Outdated / Development / Misconfigured Launch

**Confirmed:**
- The accepted operational app (`~/Applications/VIP Discovery.app`) is **untouched** and bound to `org.centaurioun.vip.local-discovery` + `~/VIP-Discovery`.
- The **currently running GUI process (`PID 82497`)** is a **temporary development bundle** (`/private/tmp/vip-native-ui-nui02.app`) launched with `--development-runtime` against the **dirty** Codex worktree (`~/.codex/vip-native-ui-figma-parity`).
- Its binary (`65c8c42e...`, `22:34:37`) is **older** than the Codex worktree's current `.build/release/VIPDesktop` (`6b1317c5...`, `23:14`) and `.build/debug/VIPDesktop` (`53c859ad...`, `23:27`), meaning it does not even reflect the latest uncommitted edits built in that worktree.
- Two additional fixture `.app` bundles (`vip-native-ui-generated.app` and `vip-native-ui-generated-r475.app`) exist in `/private/tmp/` with unbound `Info.plist` signatures.

## 6. Limitations

- This audit did not inspect the contents of `release-manifest.json`, `FIGMA_TRACEABILITY_MATRIX.md`, or `LEDGER.md` in detail; those belong to other audit lanes.
- Because `~/VIP-Discovery/personal` is operational data, it was not opened or enumerated beyond top-level directory listing.
