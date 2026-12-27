# M5 Empirical W06 Containment & Live Isolated GUI Qualification Report (`VIP-ANTIGRAVITY-PRODUCT-COMPLETION-03`)

**Milestone:** `M5` (`m5-w06`) — Antigravity macOS W06 Sandbox Containment & Live Isolated GUI Qualification  
**Worktree:** `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/antigravity_vip_completion_03`  
**Branch:** `antigravity/vip-teamwork-completion-03` (branched from `61c4593377614018dbfa9a78562aff350d402460`)  
**Environment:** macOS `27.0.1` (`26A434`, `arm64`), `Xcode 27.3` (`27C47`), `Apple Swift 6.4.4`, `Aqua` WindowServer session, `AXIsProcessTrusted() == true`, `CGPreflightScreenCaptureAccess() == true`  
**Safety & Boundary Compliance:**
- Built Release `VIPDesktop.app` into `/private/tmp/vip_m5_scratch/app` via `--scratch-path /private/tmp/vip_m5_scratch/spm`; zero writes in `apps/macos/VIPDesktop/.build/`.
- Executed solely against synthetic/generated H.264 media (`ballet.mp4`), `--fake-embedder`, `--ephemeral-preferences`, `--workspace-root`, and `--synthetic-recovery-config`.
- Host `~/VIP-Workspace` was never read or mutated (explicitly denied inside Seatbelt).
- Host `UserDefaults.standard` plist (`/Users/yusuf/Library/Preferences/org.centaurioun.vip.local-discovery.plist`) verified byte-identical before and after all GUI sessions: SHA-256 `e35c4ffc69040d9fa1ca1e05628ff2f577c32381333482eff5d9410f732a5bdc` (`1344` bytes, mtime `1798330577`).
- All `/private/tmp/vip_m5_*` scratch directories and temporary screenshots were removed upon completion.

---

## 1. Qualification Disposition Matrix

| Area / Requirement | Empirical Status | Summary of Observed Evidence |
|---|---|---|
| **`F11` (Isolated Seatbelt + Ephemeral Prefs + Workspace Containment)** | **`VERIFIED`** | Direct executable `/private/tmp/vip_m5_scratch/app/VIPDesktop.app/Contents/MacOS/VIPDesktop` ran inside strict `(deny default)` `sandbox-exec` with SwiftUI + AppKit + AVKit + Python Bridge (`sandbox_check == 1` on both app PID and spawned Bridge child PIDs). Sibling & host `~/VIP-Workspace` / `~/Library/Preferences` canaries returned `Errno 1` (`Operation not permitted`); host `UserDefaults.standard` plist remained byte-identical. |
| **`F12` (App Sandbox Entitlements + Security-Scoped Bookmarks)** | **`BLOCKED_BY_W06`** (Not Implemented) | `VIPDesktop.app` is ad-hoc signed (`codesign --force --sign - --deep`) with **no** `com.apple.security.app-sandbox` `.entitlements` and no Security-Scoped Bookmarks (`startAccessingSecurityScopedResource`). **Non-bypassing remediation:** Add `.entitlements` with `com.apple.security.app-sandbox` + user-selected bookmark persistence for durable distribution outside `sandbox-exec`. |
| **`D22` (Live Isolated GUI Search: Dense, Hybrid, Video, Library Catalog)** | **`VERIFIED`** | Live PID-bound AX + `screencapture -l` verified `Dense` (`3 results · dense`), `Hybrid` (`3 results · hybrid`, `Terminology (CANONICAL): arabesque`), `Video` (`VIDEO_WINDOW` search), and `Library` catalog (`1 shown · 1 filtered · 1 declared`, `ballet.mp4`, `Presence PRESENT · identity VERIFIED · index INDEXED`). **Uncovered & fixed real Swift bug:** `BridgeContracts.swift` rejected `search_hybrid`'s `"operation": "query-point-hybrid"` until `expectedResultOperations` was added (TDD verified). |
| **`D23` (Cached Visual Previews & Original Source AVKit Playback/Seek)** | **`VERIFIED`** | Both `Load cached contact sheet` (`CONTACT_SHEET`, `AXImage` rendered) and `Load cached filmstrip` (`FILMSTRIP`) succeeded in live sandboxed GUI. `Play original source` succeeded via `AVPlayer`/`AVAssetTrack.segments`/`seekWhenReady` inside Seatbelt: `"Source seek completed · PTS 0 · timebase 1/1000."` |
| **`D24` (Collections Save/Cold Restart, Index Manager, Offline Refusal/Reattach)** | **`VERIFIED`** (Workspace `POINT` + Index Manager + Offline/Reattach) | Created `"M5 Verified Collection"`, saved `POINT` (`PTS 1000 · 1/1000 · stream 0`), verified seek, verified offline refusal (`SOURCE_SEEK_UNAVAILABLE`) when `ballet.mp4` moved offline, verified reattach seek recovery after restore, verified cold restart persistence & seek in fresh sandboxed GUI launch, and verified `Index & System` (`BOUND`, `AUTHORIZED_SYNTHETIC_RECOVERY`, reconcile preview). *Scope note:* `VideoBuildSpec.synthetic_fixture()` produces `binding_eligible=false` `VIDEO_WINDOW` hits, so GUI `Save` stays correctly disabled there (`collection_add_window` `WINDOW` save/seek remains verified in `MediaWorkspaceIntegrationTests` & `W06IsolationAndWorkspaceTests`). |
| **`R10-A` A1 (Bridge Interruption + Supported GUI Reconnect)** | **`VERIFIED`** | Terminated active Bridge child (`85851`) via `SIGTERM` (`ps` confirmed `[]`); next GUI `Search` automatically respawned distinct sandboxed Bridge child (`85880`, `sandbox_check == 1`) and returned `3 results · hybrid · local synthetic runtime`. |
| **`R10-A` A2 (Tampered / Incompatible Runtime Fail-Closed UI)** | **`VERIFIED`** | Tested both (i) broken `config/python-executable` in Workspace mode (`"The bridge transport became uncertain after request I/O began: processExited."`) and (ii) assembled `VIPDiscoveryWorkspace` with tampered `release-manifest.json` (`launch.py` rejected with `"Release manifest identity or file inventory is invalid"`, GUI surfaced `"The local bridge state is uncertain..."`). |
| **`R10-A` A3 (`vip-runtime.sh mcp` Stdio Retrieval With GUI Closed)** | **`VERIFIED`** | `vip-runtime.sh info` returned `c1e3562dba77-e419ef1b361a`; `vip-runtime.sh mcp` exposed 4 bounded read-only tools (`search`, `search_intelligence`, `similarity`, `candidate_detail`), returned source-attributed `MATCHED` hits (`PTS 0`, `1/1000`), resolved `candidate_detail`, and refused stale `candidate_ref` across restart (`DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`). |
| **Personal Local / Operational Library Boundary** | **`BLOCKED_BY_AUTHORITY_PREREQUISITE`** | `Personal Local` tab displayed `"Personal Local session is not connected."`; zero operational/personal libraries or real media accessed. |

---

## 2. Release Build & Isolated Workspace Assembly

1. **Release App Build (Zero Repo `.build/` Writes):**
   ```sh
   /bin/sh apps/macos/VIPDesktop/build_app.sh \
     --scratch-path /private/tmp/vip_m5_scratch/spm \
     --out /private/tmp/vip_m5_scratch/app
   ```
   - `Build complete! (19.54 sec)` (initial) and `(13.82 sec)` (after `BridgeContracts.swift` fix).
   - `codesign --verify --deep --strict /private/tmp/vip_m5_scratch/app/VIPDesktop.app` exited `0`.
   - `test ! -e apps/macos/VIPDesktop/.build` confirmed zero writes into the repository `.build/` directory.
2. **Isolated Synthetic Workspace Assembly (`/private/tmp/vip_m5_scratch/ws`):**
   - Staged a disposable commit from the current worktree in `/private/tmp/vip_m5_scratch/src_repo` and built/activated an immutable `vip-runtime-release.v1` (`c1e3562dba77-e419ef1b361a`) using `scripts/vip_runtime/build_release.py` and `runtime_release.activate_release(...)` (with `config/python-executable` set to `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` and `config/runtime.json` pinning Python, `ffmpeg 9.0.2`, `ffprobe 9.0.2`, and the manifest digest).
   - **Cross-milestone M7 finding (observed, not mutated):** `runtime_release.py:_locked_dependencies` enforces `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` (`annotated-doc==0.0.7`, `filelock==4.4.1`, etc.) even for Workspace `--fake-embedder` releases, whereas `/Users/yusuf/Repos/video-intelligence-pipeline/.venv` installs `vip04-mcp.lock` + `torch==2.15.0`, `numpy==2.5.5`, `pillow==13.0.0`. For this synthetic rehearsal, `/private/tmp/vip_m5_scratch/src_repo/requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` was pinned to `.venv`'s installed packages (`numpy==2.5.5`, `pillow==13.0.0`, `torch==2.15.0`) while leaving `vip04-mcp.in`/`.lock` and the real repo untouched.
   - Generated 3-second H.264 clip `media/ballet.mp4` (`160x120`, `1/1000` timescale), `MultiSourceManifest` v1.1 (`candidate-c`, `occ-ballet-1`), fake-embedder point index (`PTS 0, 1000, 2000`), FTS5 hybrid sidecar (`hybrid_trust.json`), `preview-cache/catalog.json` (`CONTACT_SHEET` & `FILMSTRIP` with valid `[A-Za-z0-9_-]` `preview_ref` handles), `source-playback-policy.json` (`ALLOW`), `video_config.json`, and `synthetic_recovery_config.json`.

---

## 3. Seatbelt W06 Profile & Canary Verification

### 3.1 Seatbelt Profile (`w06_strict.sb`)
Strict `(deny default)` profile using canonical `/private/tmp/vip_m5_scratch` paths:
- Grants `(allow file-read* (literal "/") (literal "/private") (literal "/private/tmp") (literal "/private/tmp/vip_m5_scratch"))` — **empirical discovery:** `source_adapter._walk_dir_parts_nofollow` opens each ancestor directory (`O_RDONLY | O_DIRECTORY | O_NOFOLLOW`), so exact `(literal ...)` read access on those three ancestor directories is required without granting `(subpath "/private/tmp")` to siblings.
- Grants read-only access to macOS system trees (`/bin`, `/usr`, `/sbin`, `/System`, `/Library`, `/dev`, `/private/var`, `/private/etc`, `/opt/homebrew`), `/private/tmp/vip_m5_scratch/app`, and the pinned Python venv/uv runtime (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv`, `/Users/yusuf/.local/share/uv/python`).
- Grants R/W strictly to `/private/tmp/vip_m5_scratch/{ws,tmp,home}` and device nodes (`/dev/null`, `/dev/zero`, `/dev/dtracehelper`, `/dev/tty*`), with `HOME=/private/tmp/vip_m5_scratch/home`, `CFFIXED_USER_HOME=/private/tmp/vip_m5_scratch/home`, and `TMPDIR=/private/tmp/vip_m5_scratch/tmp`.
- Explicitly denies read & write on `/private/tmp/vip_m5_sibling`, `/Users/yusuf/VIP-Workspace`, `/Users/yusuf/Library/Preferences`, `/Users/yusuf/.gemini`, and `/Users/yusuf/.codex`.
- Allows GUI Mach/IPC/IOKit/read-only prefs (`user-preference-read`, `ipc-posix-shm*`, `mach-lookup`, `iokit-open*`, `mach-register`, `process-exec*`, `process-fork`, `sysctl-read`).

### 3.2 Negative & Positive Canaries
- `SANDBOX_CHECK_SELF: 1` (sandboxed Python inside `w06_strict.sb`)
- `CANARY_WS_RW: PASS` (R/W inside `/private/tmp/vip_m5_scratch/ws`)
- `CANARY_SIBLING_READ: DENIED (1)` (`/private/tmp/vip_m5_sibling/secret.txt`)
- `CANARY_SIBLING_DIR_OPEN: DENIED (1)` (`/private/tmp/vip_m5_sibling`)
- `CANARY_SIBLING_WRITE: DENIED (1)` (`/private/tmp/vip_m5_sibling/breach.txt`)
- `CANARY_HOST_WS_READ: DENIED (1)` (`/Users/yusuf/VIP-Workspace`)
- `CANARY_HOST_PREFS_READ: DENIED (1)` (`/Users/yusuf/Library/Preferences/org.centaurioun.vip.local-discovery.plist`)
- Live running `VIPDesktop` PIDs (`83014`, `85351`, `85450`) and child `vip_fvs.bridge` PIDs (`80841`, `85880`) all observed `sandbox_check(pid, None, 0) == 1`.

---

## 4. Live GUI, `AXUIElement`, `CGWindowID`, and `R10-A` Empirical Trace

- **PID-Bound Attachment & Visual Capture:**
  - `AXUIElementCreateApplication(pid)` returned `AX_WINDOWS_ERR: 0` (`AX_WINDOWS_COUNT: 1`, `VIP Discovery`).
  - `CGWindowListCopyWindowInfo([.optionAll], kCGNullWindowID)` matched `kCGWindowOwnerPID == pid` (`layer=0`, `onscreen=1`, `900x648` window IDs `46117`, `46159`, `46208`), and `/usr/sbin/screencapture -x -l <CGWindowID>` captured verified PNGs (`562,397` B launch, `685,381` B dense play, `701,934` B hybrid search, `554,646` B saved point, `497,070` B index manager).
- **Live Defect Found & Remediated (`BridgeContracts.swift`):**
  - Initial live Hybrid search in GUI surfaced `"The Personal Local bridge returned an invalid result."` because `vip_fvs.bridge` returns `"operation": "query-point-hybrid"`, whereas `BridgeResponseContract.validate` checked `payloadOperation == operation.rawValue` (`"search_hybrid"`).
  - Wrote TDD test `testBridgeResponseContractAcceptsCanonicalPythonResultOperationNames` (confirmed RED -> fixed `BridgeOperation.expectedResultOperations` -> confirmed GREEN across all 419 Swift tests with 0 warnings) and rebuilt Release `VIPDesktop.app`.
  - Subsequent live Hybrid GUI run returned `Terminology (CANONICAL): arabesque`, `3 results · hybrid · local synthetic runtime`, loaded `FILMSTRIP`, and completed AVKit seek (`Source seek completed · PTS 0 · timebase 1/1000.`).
- **Live End-to-End Verification Log Highlights:**
  - `D22/D23` Dense: `3 results · dense · local synthetic runtime` -> `Cached contact sheet · requested offsets: 0.0, 1.0, 2.0, 3.0, 4.0, 5.0 s · not native PTS.` (`AXImage` rendered) -> `Source seek completed · PTS 0 · timebase 1/1000.`
  - `D22` Library Catalog: `1 shown · 1 filtered · 1 declared`, `ballet.mp4, Presence PRESENT · identity VERIFIED · index INDEXED · preview metadata UNKNOWN, Occurrence occ-ballet-1 · revision candidate-c · stream 0`.
  - `D24` Collections / Offline / Cold Restart: Saved `PTS 1000 · timebase 1/1000 · stream 0` into `"M5 Verified Collection"`; moving `ballet.mp4` offline caused `Authorize and seek to saved POINT` to fail closed (`Saved source timing could not be resolved: Source is unavailable or could not be verified (SOURCE_SEEK_UNAVAILABLE).`); restoring `ballet.mp4` recovered `Source seek completed`; cold-restarting `VIPDesktop` reloaded `"M5 Verified Collection"` from `collections.sqlite3` and sought `PTS 1000`.
  - `D24` Index Manager: `Index BOUND · 1 sources · activation STATUS_ONLY · mutations AUTHORIZED_SYNTHETIC_RECOVERY`; `Run authorized synthetic reconcile / resume` completed (`Read-only reconciliation preview: 1 operations.`).
  - `R10-A` A1: Killed Bridge PID `85851` (`SIGTERM`, confirmed `[]` active bridges); next GUI `Search` auto-respawned Bridge PID `85880` (`sandbox_check == 1`) and displayed `3 results · hybrid · local synthetic runtime`.
  - `R10-A` A2: (a) Broken `config/python-executable` surfaced `"The bridge transport became uncertain after request I/O began: processExited."`; (b) tampered `release-manifest.json` in `VIPDiscoveryWorkspace` app (`vip-runtime.sh personal-desktop` failed in `launch.py` with `"Release manifest identity or file inventory is invalid"`) surfaced `"The local bridge state is uncertain. Close and reopen the application before retrying."`.
  - `R10-A` A3: Closed GUI, verified `vip-runtime.sh info` (`c1e3562dba77-e419ef1b361a`) and `vip-runtime.sh mcp` (`['search', 'search_intelligence', 'similarity', 'candidate_detail']`), `search("arabesque")` (`3` `MATCHED` candidates), `candidate_detail` `OK`, and restart refusal `DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`.
