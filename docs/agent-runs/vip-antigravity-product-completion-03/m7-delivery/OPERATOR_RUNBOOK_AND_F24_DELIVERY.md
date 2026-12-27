# VIP Discovery Operator Runbook & `F24` / `R03-B` Assembled Delivery Evidence (`M7`)

**Milestone:** `M7` (`m7-delivery`) — Convergence, Launcher Hardening, `F24` / `R03-B` Assembled Delivery & Operator Runbook  
**Worktree:** `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/antigravity_vip_completion_03`  
**Branch:** `antigravity/vip-teamwork-completion-03`  
**Base Commit / Tree:** `61c4593377614018dbfa9a78562aff350d402460` / `5c4895bb87fffe30064c5b930927747654671f54` (plus integrated uncommitted M1–M7 changes prior to commit)  
**Scope & Authority:** Synthetic/generated fixtures only; zero real media, zero model downloads, zero MPS execution, zero external cloud egress, zero canonical-main merge, and zero production release signing/activation.

---

## 1. Launcher Hardening (`R11-B` Cycle 4/5 — `scripts/vip_runtime/launch.py`)

`scripts/vip_runtime/launch.py` dispatches `desktop`, `mcp`, `info`, `personal-desktop`, and `personal-mcp` surfaces inside an immutable user-owned release under `<workspace>/runtime/releases/<release_id>`.

In M7, the ordinary Workspace surfaces (`desktop` and `mcp`) were hardened to match `personal-*` startup hygiene:
- Calls `os.chdir(release_path)` before `os.execve(...)` so caller CWD never influences relative state or import resolution.
- Passes `"-P", "-B"` before `"-m", module` (`vip_fvs.bridge` for `desktop`, `vip_fvs.mcp_server` for `mcp`), ensuring Python safe-path mode (`sys.flags.safe_path == 1`, never prepending `""` or CWD to `sys.path`) and no bytecode writes (`sys.flags.dont_write_bytecode == 1`, zero `__pycache__` created inside immutable release directories).
- Preserves `resolve_release(workspace, release_path)` + `runtime.child_environment` sanitization (`PYTHONPATH`, `PYTHONHOME`, `PYTHONUSERBASE`, `PYTHONSTARTUP`, `PYTHONEXECUTABLE`, `PYTHONINSPECT`, `VIRTUAL_ENV`, `CONDA_PREFIX` stripped from caller environment; `PYTHONPATH` pinned strictly to `<release>/application/src:<release>/application/experiments`, `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`).

---

## 2. Clean Install, Upgrade, Restart, and Rollback (`F24` / `R03-B`)

### 2.1 Immutable Release Layout
A managed VIP workspace (`<workspace>`, defaulting to `~/VIP-Workspace` when `VIP_WORKSPACE` is unset in `vip-runtime.sh`) contains:
- `runtime/releases/<release_id>/` — immutable release tree containing `application/`, `launchers/vip-runtime.sh`, `launchers/vip_runtime/{launch.py,runtime_release.py}`, and `release-manifest.json` (`vip-runtime-release.v1`).
- `runtime/current` — atomic relative symlink pointing to the active `runtime/releases/<release_id>`.
- `config/python-executable` — single-line absolute path to the validated local Python interpreter.
- `config/runtime.json` (and `config/runtime.json.bak` written atomically on activation/rollback) — pins `python_executable`, `dependencies`, `models`, optional `ffmpeg_path`/`ffprobe_path`, and `delivery_pins` (`manifest`, `python`, `ffmpeg`, `ffprobe` SHA-256 digests).
- User data (`indexes/`, `libraries/`, `config/mcp-client.json`, `collections.sqlite3`) — strictly separated from `runtime/releases/` and preserved untouched across upgrades and rollbacks.

### 2.2 Clean Install & Upgrade Procedure
1. **Build Release from Exact Commit & Tree:**
   `scripts/vip_runtime/build_release.py` reads the exact git commit (`source_commit`) and tree (`source_tree`)—ignoring dirty scratch or excluded test/fixture/Gate-3 paths—and writes a sorted SHA-256 inventory in `release-manifest.json` into a sibling stage directory `<workspace>/runtime/releases/.stage-<id>`.
   - Enforces fail-closed checks: `src/vip_fvs/terminology_catalog.py` requires `src/vip_fvs/data/ballet_terminology_v1.json`; credential-like tokens in source fail the build (`ReleaseBuildError`).
2. **Ensure No Active Owner or MPS Lock:**
   `runtime_release.activate_release` fails closed with `ACTIVE_OWNER_OR_LOCK_BUSY` if `<workspace>/personal/owner.sock` is live or the MPS lock (`mps_lock_path` / trusted global MPS lock when `personal/` exists) is held.
3. **Validate & Atomically Activate:**
   `activate_release(workspace, stage, python_executable=..., mps_lock_path=...)`:
   - Validates `release-manifest.json` schema, regular-file permissions (no symlinks, no group/world writable mode, `nlink == 1`, exact SHA-256 per file, no unlisted files).
   - Validates Python interpreter + lockfile dependencies (`-I -c` isolated probe) and imports all required entrypoints from inside the staged `application/` root (`verify_release_startup`).
   - Atomically renames `.stage-<id>` -> `runtime/releases/<release_id>`, backs up `config/runtime.json` to `config/runtime.json.bak`, atomically swaps `runtime/current`, and updates `delivery_pins.manifest` (fsynced).
   - If validation or activation fails mid-step, existing `runtime/current` remains active (or `rollback_release` recovers idempotently).
4. **Restart:**
   Already-running child processes stay pinned to their resolved `release_path`; newly launched `vip-runtime.sh {desktop|mcp|info|personal-desktop|personal-mcp}` invocations pick up the new `runtime/current` target immediately.

### 2.3 Rollback Procedure
1. Stop any active owner process / release MPS lock (`ACTIVE_OWNER_OR_LOCK_BUSY` guard).
2. Invoke `runtime_release.rollback_release(workspace, "<prior_release_id>")`:
   - Revalidates `<workspace>/runtime/releases/<prior_release_id>` integrity, locked dependencies, and `verify_release_startup`.
   - Backs up current `config/runtime.json` to `config/runtime.json.bak`, atomically repoints `runtime/current` to `<prior_release_id>`, and updates `delivery_pins.manifest`.
   - Leaves the superseded release directory intact on disk and preserves all user databases/configs.

---

## 3. Workspace vs. Personal Delivery Modes & App Packaging

### 3.1 Runtime Surface Modes (`vip-runtime.sh`)
| Surface | Mode | Execution & Guards |
|---|---|---|
| `desktop` | **Workspace** | Resolves release (`resolve_release`), verifies Python/deps/FFmpeg/FFprobe, `os.chdir(release_path)`, `execve(python, ["-P", "-B", "-m", "vip_fvs.bridge", *args])`. |
| `mcp` | **Workspace** | Resolves release (`resolve_release`), verifies Python/deps/FFmpeg/FFprobe, `os.chdir(release_path)`, `execve(python, ["-P", "-B", "-m", "vip_fvs.mcp_server", *args])`. Unconfigured optional hybrid/personal routes remain absent from `tools/list`. |
| `info` | **Read-only probe** | Emits JSON metadata (`release_id`, `release_path`, `python_executable`, `dependencies`, `models`, `ffmpeg`, `ffprobe`) and exits `0`. |
| `personal-desktop` / `personal-mcp` | **Personal** | Disallows `--generated-qualification`, trailing arguments, and `VIP_CP05_FIXTURE`; verifies `delivery_pins` (`manifest`, `python`, `ffmpeg`, `ffprobe`); strips `PYTORCH_ENABLE_MPS_FALLBACK`; sets offline/no-telemetry env (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `DO_NOT_TRACK=1`, `TOKENIZERS_PARALLELISM=false`); executes under `/usr/bin/sandbox-exec` `OFFLINE_PROFILE` with `python -P -B -m vip_fvs.personal_delivery {desktop|mcp}`. |

### 3.2 Active Discovery App Packager vs. Preserved Gate-0 Script
- **Active Discovery Packager (`apps/macos/VIPDesktop/build_app.sh`):**
  - Builds Release `VIPDesktop.app`, optionally injects `:VIPDiscoveryWorkspace` (`--workspace <path>`, Personal delivery mode) or `:VIPWorkspaceRoot` (`--workspace-root <path>`, Workspace mode; mutually exclusive with `--workspace`), isolates SwiftPM build artifacts via `--scratch-path <path>` (zero writes into `apps/macos/VIPDesktop/.build/`), writes to `--out <dir>`, and signs/verifies with `codesign --force --sign "$SIGN_ID" --deep` + `codesign --verify --deep --strict`.
- **Preserved Gate-0 Artifact (`scripts/stage-b-build-app.sh`):**
  - `scripts/stage-b-build-app.sh` is an accepted Gate-0 exact blob pinned by Gate-0 tests (`tests/gate0/unit/evidence_dag_oracle_manifest.py`, `tests/gate0/unit/test_evidence_seal.py`, and syntax-checked by `tests/vip_fvs/integration/test_vip_runtime_packaging_rehearsal.py`). **Do NOT modify or delete `scripts/stage-b-build-app.sh`**; treat it strictly as preserved historical Gate-0 evidence.

---

## 4. W06 Isolation Flags & Host Containment (`VIPDesktop.app`)

When running `VIPDesktop` in isolated synthetic/W06 environments (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`, `PersonalLibraryManagement.swift`):
- `--ephemeral-preferences` (or `VIP_EPHEMERAL_PREFERENCES=1`): keeps preferences strictly in-memory (`UserDefaults` store `nil`), preventing writes to host `~/Library/Preferences/org.centaurioun.vip.local-discovery.plist`. (`--isolated-preferences-suite <name>` / `VIP_ISOLATED_PREFERENCES_SUITE` also supported, failing safe to `nil` on empty/forbidden suites.)
- `--workspace-root <abs-path>` (or `VIP_WORKSPACE`, or `Info.plist` `:VIPWorkspaceRoot`): launches `<workspace>/runtime/current/launchers/vip-runtime.sh desktop` in Workspace mode and suppresses eager `personal-desktop` `library_list` loads on `onAppear`. Implicit `#if DEBUG` fallback to `~/VIP-Workspace` is disabled unless explicitly opted in via `--allow-host-workspace-fallback` / `VIP_ALLOW_HOST_WORKSPACE_FALLBACK=1`.
- `--synthetic-recovery-config <abs-path>`: passes a validated absolute path (rejecting relative/`..` traversal/duplicates) to `vip-runtime.sh desktop`, gated by `indexReconciliationAuthorizedAtStartup`.
- **W06 Sandbox Boundary (`F11` vs. `F12`):** Empirical W06 Seatbelt containment (`F11`) was verified in M5 under `(deny default)` `sandbox-exec`. Distributed `VIPDesktop.app` sandboxing (`F12`) remains `BLOCKED_BY_W06` until `com.apple.security.app-sandbox` `.entitlements` and Security-Scoped Bookmarks (`startAccessingSecurityScopedResource`) are added under separate authorization.

---

## 5. Lockfile Operational Note (`.venv` vs. `vip-eg2-mps-py313-darwin-arm64-v2.lock`)

- `scripts/vip_runtime/runtime_release.py:_locked_dependencies` enforces `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` (exact pins), `requirements/vip04-mcp.in` (exact pins), and `requirements/vip04-mcp.lock` (exact pins on `mcp` / `mcp-types`, presence on remaining entries). **Do NOT weaken `runtime_release.py` lockfile validation**—this behavior is contract-tested by `tests/scripts/test_vip_runtime_*.py`.
- **Operational Guidance:** The local development `.venv` (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv`) installs `vip04-mcp.lock` plus `torch==2.15.0`, `numpy==2.5.5`, `pillow==13.0.0`, which differs from the full transitive `vip-eg2-mps-py313-darwin-arm64-v2.lock` pin set.
  - For real-model / `EG2` qualified workspaces, provision an interpreter matching `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` + `requirements/vip04-mcp.in`.
  - For isolated synthetic `--fake-embedder` rehearsals (as in M5), either use a lock-matched interpreter or pin the disposable rehearsal copy's `vip-eg2-mps-py313-darwin-arm64-v2.lock` without modifying `runtime_release.py` or the repository's canonical lockfiles.

---

## 6. `F24` / `R03-B` Assembled Rehearsal Evidence (`antigravity/vip-teamwork-completion-03`)

All checks below were executed cleanly on `antigravity/vip-teamwork-completion-03` after the M7 `launch.py` hardening and regression test additions:

| Check | Exact Command / Scope | Observed Result |
|---|---|---|
| **M7 Runtime, Packaging, MCP & Launcher Suite** | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B -m pytest -v tests/vip_fvs/integration/test_vip_runtime_packaging_rehearsal.py tests/scripts/test_vip_runtime_activation.py tests/scripts/test_vip_runtime_build_release.py tests/scripts/test_vip_runtime_resolver.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_personal_local_mcp.py tests/vip_fvs/unit/test_personal_production.py` | **`71 passed in 16.05s`** (exit `0`; includes `4/4` in `test_vip_runtime_packaging_rehearsal.py` covering clean install, upgrade `v1->v2`, restart, rollback `v2->v1`, user SQLite/MCP config preservation, `build_release` closure, `build_app.sh`/`Info.plist` contracts, and `-P -B` + `os.chdir(release_path)` + `PYTHONPATH`/`CWD` isolation) |
| **MCP CLI `--help`** | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B -m vip_fvs.mcp_server --help` | **Exit `0`** (bounded CLI surface verified) |
| **`C12 / C21–C24` Synthetic Dry-Run Prep** | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B scripts/vip_prep/c12_dry_run_prep.py` | **Exit `0`** (`28` queries, `|G|=5`, `230` blind bundles, zero `scripts/vip_prep/__pycache__`) |
| **`F22` Generated Measurement Prep** | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B scripts/vip_prep/f22_bounded_generated_prep.py` | **Exit `0`** (cold open/retrieval split + interrupt/resume counters verified, zero `scripts/vip_prep/__pycache__`) |
| **Synthetic CI Manifest Audit** | `PYTHONDONTWRITEBYTECODE=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -B scripts/audit_active_synthetic_ci_manifest.py audit --repo-root . --manifest docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json` | **`PASS: 311/311`** active test modules classified (exit `0`) |
| **Workspace Verifier** | `bash scripts/verify-workspace.sh --feature-worktree` | **`PASS`** (`1` expected `SKIPPED / NOT_OBSERVED` for external `reference-pack` sources in isolated worktree; exit `0`) |
| **Diff Hygiene** | `git diff --check` | **Exit `0`** (clean) |
| **Prior M4/M5 SwiftPM & Live GUI Baseline** | `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip_m5_scratch/spm_final` + M5 Seatbelt W06 GUI trace (`m4-macos/M4_COMPLETION_EVIDENCE.md`, `m5-w06/M5_W06_QUALIFICATION_REPORT.md`) | **`419 executed, 11 skipped, 0 failures, 0 warnings`** + live PID-bound AX/CGWindowID/AVKit/MCP W06 containment verified |

### Remaining Held Boundaries Outside `F24` Synthetic Rehearsal
- Real/private media admission (`A22`), bounded real `EG2` MPS forward pass (`B12`), admitted live-generation query replay (`B23`), offline private corpus admission & human paired utility study (`C11`, `C22–C24`), real workload scaling (`F22`), macOS App Sandbox entitlements & Security-Scoped Bookmarks (`F12`), production release signing/activation, canonical-main merge, and parked Gate 3 editing/render/export/QC remain **HELD** until separate Owner authorization. CodeScene remains **`OUT_OF_SCOPE — OWNER_EXCLUDED`**.
