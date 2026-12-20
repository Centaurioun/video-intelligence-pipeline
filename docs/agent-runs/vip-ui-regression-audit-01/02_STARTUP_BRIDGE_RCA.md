# 02 — Application Startup & Bridge Root-Cause Analysis (VIP-UI-REGRESSION-AUDIT-01)

**Agent:** AGENT B (`startup-bridge`)  
**Scope:** Read-only root-cause analysis of normal macOS app startup, runtime selection, bridge transport, and `processExited` failure.  
**Compared refs:**
- RC02 baseline (current worktree): `c02f53297f5e1d4714932e3d21eeccaeb795659b`
- Codex UI candidate (`~/.codex/vip-native-ui-figma-parity`, `codex/vip-native-ui-figma-parity`): `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`

---

## 1. Executive Summary & Earliest Confirmed Failure

The owner-observed symptoms—
1. Index & System reporting `The bridge transport became uncertain after request I/O began: processExited.`
2. Settings displaying `~/VIP-Workspace/runtime/current` instead of `~/VIP-Discovery/runtime/current`
3. Empty library list and catalog

—share a **two-link confirmed root cause**:

1. **Earliest UI/routing regression (in Codex candidate `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`):** `VIPDesktopApp.body` removed the `if discoveryWorkspace != nil` branch that in RC02 routed personal-library launches (`~/VIP-Discovery`) to `PersonalLibraryManagementView(model: model)`. It now unconditionally renders `DiscoveryView(model: model)`.
2. **Underlying hardcoded legacy runtime/transport path (present in both RC02 and Codex candidate):** The non-`DEBUG` `DiscoveryView` bridge launcher in `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (lines 310–325) hardcodes `~/VIP-Workspace/runtime/current/launchers/vip-runtime.sh` with `VIP_WORKSPACE=~/VIP-Workspace` and surface `"desktop"` (`vip_fvs.bridge`), instead of `~/VIP-Discovery` and `"personal-desktop"` (`vip_fvs.personal_delivery desktop`). On this host, `~/VIP-Workspace/runtime/current` **does not exist**, whereas `~/VIP-Discovery/runtime/current` exists and points to `releases/31695f19fe82-d34f7857bbe7`.

Because `/bin/sh` exits immediately when asked to execute the missing launcher script, the first bridge request I/O hits EOF on stdout, throws `BridgeError.processExited`, and is wrapped into `BridgeError.transportUncertain("processExited")`.

---

## 2. Host Runtime Pointer Observation

```text
~/VIP-Workspace/runtime/current  -> No such file or directory
~/VIP-Discovery/runtime/current  -> releases/31695f19fe82-d34f7857bbe7
```

---

## 3. Causal Chain (Step-by-Step Evidence)

### Step A — App Entry & Root View Dispatch (`VIPDesktopApp.swift`)
- `VIPDesktopApp.init()` (lines 5371–5378) creates `DiscoveryModel(launcherArguments: CommandLine.arguments, workspacePreferenceDefaults: .standard)` and binds `appDelegate.onTerminate` to `model?.stopBridge()`.
- **RC02 (`c02f53297f5e1d4714932e3d21eeccaeb795659b`, lines 5380–5392):**
  ```swift
  if discoveryWorkspace != nil {
      ScrollView {
          PersonalLibraryManagementView(model: model).padding(24)
      }.frame(minWidth: 800, minHeight: 620)
  } else {
      DiscoveryView(model: model)
          .frame(minWidth: WorkspacePresentation.minimumWindowWidth,
                 minHeight: WorkspacePresentation.minimumWindowHeight)
  }
  ```
- **Codex candidate (`8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`):** Removes `if discoveryWorkspace != nil` and unconditionally renders `DiscoveryView(model: model)`.

### Step B — Hardcoded Legacy Workspace & Surface in Non-DEBUG Launch (`VIPDesktopApp.swift`)
Lines 310–325 (non-`DEBUG` branch):
```swift
arguments.removeFirst(2)
let workspace = FileManager.default.homeDirectoryForCurrentUser
    .appendingPathComponent("VIP-Workspace", isDirectory: true)
let launcher = workspace.appendingPathComponent("runtime/current/launchers/vip-runtime.sh").path
var environment = [
    "VIP_WORKSPACE": workspace.path,
    "PYTHONNOUSERSITE": "1",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
]
for key in ["PATH", "TMPDIR", "LANG", "LC_ALL"] {
    if let value = parentEnvironment[key] { environment[key] = value }
}
return BridgeLaunchConfiguration(executable: "/bin/sh", arguments: [launcher, "desktop"] + arguments,
                                 environment: environment)
```
Settings UI (`VIPDesktopApp.swift`, line 5473) also hardcodes the display label:
```swift
LabeledContent("Runtime release", value: "~/VIP-Workspace/runtime/current")
```
(It does not dynamically inspect `~/VIP-Discovery/runtime/current` or the active runtime path.)

### Step C — Python Launcher Defaults & Surface Mismatch
- `scripts/vip_runtime/launchers/vip-runtime.sh` line 19 defaults `vip_workspace=${VIP_WORKSPACE:-"$HOME/VIP-Workspace"}`.
- `scripts/vip_runtime/launch.py` line 49 defaults `workspace = Path(os.environ.get("VIP_WORKSPACE", str(Path.home() / "VIP-Workspace"))).expanduser()`.
- `scripts/vip_runtime/launch.py` lines 74–90 dispatch by surface:
  - `"desktop"` -> `python -m vip_fvs.bridge <args>` (legacy/workspace transport)
  - `"personal-desktop"` -> `/usr/bin/sandbox-exec -p OFFLINE_PROFILE python -P -B -m vip_fvs.personal_delivery desktop` (personal library delivery path)
- Thus, even if the launcher script existed under `~/VIP-Workspace`, passing `"desktop"` selects `vip_fvs.bridge` rather than `vip_fvs.personal_delivery`.

### Step D — `processExited` & `transportUncertain` Error Path (`VIPDesktopApp.swift`)
1. `exchangeOnController(...)` (lines 1650–1669) writes the encoded JSON request via `controller.writeRequest(bytes, generation: generation)` and calls `readResponse(generation: generation)`.
2. `readResponse(generation:)` (lines 1788–1795) reads stdout chunks from the `/bin/sh` child process. Because the launcher script does not exist, `/bin/sh` exits immediately and `controller.readChunk(generation:)` returns empty `Data` (EOF).
3. Line 1792 throws `BridgeError.processExited`.
4. Lines 1662–1664 catch `.notRunning, .processExited` after request I/O began and wrap it:
   ```swift
   case .notRunning, .processExited:
       throw BridgeError.transportUncertain(String(describing: error))
   ```
5. Line 1825 formats the exact error string observed by the owner:
   `"The bridge transport became uncertain after request I/O began: processExited."`
6. Because the bridge exits before returning any response, `library_list` and catalog requests fail with the same transport failure, leaving the UI empty.

---

## 4. Confirmed Causes vs. Hypotheses / Limitations

### Confirmed
- `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` removed the `if discoveryWorkspace != nil` branch in `VIPDesktopApp.body`, routing all launches into `DiscoveryView`.
- Non-`DEBUG` `BridgeLaunchConfiguration` in `VIPDesktopApp.swift:310-325` hardcodes `~/VIP-Workspace/runtime/current/launchers/vip-runtime.sh`, `VIP_WORKSPACE=~/VIP-Workspace`, and the `"desktop"` surface (`vip_fvs.bridge`).
- Settings UI in `VIPDesktopApp.swift:5473` hardcodes `"~/VIP-Workspace/runtime/current"`.
- `~/VIP-Workspace/runtime/current` does not exist on this host; `~/VIP-Discovery/runtime/current` exists (`releases/31695f19fe82-d34f7857bbe7`).
- `BridgeError.processExited` -> `BridgeError.transportUncertain("processExited")` produces the exact owner-observed message verbatim.

### Hypotheses / Limitations (Not Executed in This Read-Only Audit)
- Live runtime execution of `/bin/sh ~/VIP-Workspace/runtime/current/launchers/vip-runtime.sh` was not performed (read-only audit).
- Whether `~/VIP-Discovery/runtime/current` passes `verify_delivery(...)` checksum pins and launches `personal-desktop` cleanly was not tested here.
- `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift` and `PersonalDiscoveryHitView.swift` diffs in the Codex candidate were not audited in full here (they belong to UI/management parity, downstream of the startup/bridge failure).
