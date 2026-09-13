# Native macOS Gate-0 Stage-B App Sandbox Feasibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Determine, with synthetic/non-protected evidence only, whether a minimal signed macOS App-Sandboxed parent can run the already-certified Stage-A CPython/PyTorch/Transformers/SigLIP/FFmpeg stack under an inherited deny-by-default execution boundary without weakening the Gate-0 scientific or security contract.

**Architecture:** Build one Foundation-only SwiftPM executable, stage it into a deterministic minimal `.app` bundle, sign the app with App Sandbox entitlements, and have it launch the frozen Stage-A Python worker via `Foundation.Process`. The Python child reuses the certified Stage-A smoke path, performs filesystem/network denial probes, and launches the existing FFmpeg/ffprobe stack. macOS-specific receipt/attestation evidence is versioned separately from preserved Linux/bwrap artifacts.

**Tech Stack:** Swift 6 / SwiftPM / Foundation `Process`, macOS App Sandbox and Code Signing Services, CPython 3.14.7 arm64, PyTorch 2.14.0, Transformers 5.17.0, frozen SigLIP, FFmpeg/ffprobe 9.0.1, Python `pytest`, JSON Schema, shell/Python controller scripts.

**Spec:** `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` from `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`.

## Global Constraints

- Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.
- Stage-A certification closeout/base lineage: `certification/macos-stage-a-py314-post-remediation-20260913@95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.
- Stage-B implementation branch MUST be created from `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`, not canonical `main`.
- Gate-0 maturity remains `M3_SYNTHETIC_READY`; Stage B is execution-boundary feasibility, not retrieval scoring.
- Synthetic/non-protected assets only. No protected/archive media.
- CPU only. No MPS/CUDA.
- No provider/cloud inference and no model download/change.
- No Issue #17 activation and no Gate promotion.
- No deprecated `sandbox-exec`, Linux VM/container, Network Extension, or system-wide packet filter.
- Preserve `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`, `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`, and historical blocked Stage-A `5cf695b47ba03f96984ac955950d57c012b9cef6` unchanged.
- Every child agent MUST have verified effective `gpt-5.6-luna`, reasoning `medium` unless the user explicitly overrides repository policy.
- Use isolated worktrees, exclusive writer ownership, controller-only integration, normal non-force pushes, and rolling-frontier scheduling.
- Do not use hard reset, `git clean`, force push, reflog destruction, or branch/preservation destruction.
- Semantic/model timestamps remain candidate evidence only; exact temporal evidence remains source-native PTS/timebase. Never infer VFR frame identity with seconds × nominal FPS.

---

## Evidence-backed implementation choice

Use a **SwiftPM-built Foundation-only executable staged inside a minimal `.app` bundle** rather than creating a full Xcode GUI project.

Rationale:

1. Apple documents App Sandbox as kernel-enforced access control configured through entitlements.
2. Apple documents that child processes created with `Foundation.Process` inherit the sandbox of the parent app.
3. Stage B requires same-boundary inherited child execution, not XPC privilege separation and not a GUI.
4. The repository currently has no Swift/Xcode product; a small SwiftPM package introduces less generated project metadata and keeps the feasibility surface auditable.
5. A real `.app` bundle plus code signature is still required so the App Sandbox entitlement, bundle identity, designated requirement, and container identity can be inspected and measured.

Primary Apple references for implementation/review:

- `https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox`
- `https://developer.apple.com/documentation/foundation/process`
- `https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox`
- `https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox`
- `https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements`
- archived entitlement reference for inheritance and narrowly scoped temporary file exceptions.

The main app has `com.apple.security.app-sandbox = true` and deliberately omits `com.apple.security.network.client` and `com.apple.security.network.server`. Do not add `com.apple.security.inherit` to the main executable. Do not re-sign or mutate the frozen Python/FFmpeg executables merely to add child entitlements; their inherited behavior is the feasibility question being measured.

For fixed external Stage-A paths, the spike may render narrowly scoped `com.apple.security.temporary-exception.files.absolute-path.read-only` and `.read-write` arrays. These temporary exceptions are **feasibility-only evidence**, never production authorization. Security-scoped bookmarks do not by themselves permit arbitrary external executable launch, so they are not the default automation mechanism for this spike. If the exact external runtime cannot execute under the narrow policy, return `NEEDS_WORK`/`BLOCKED`; do not vendor or substitute a runtime.

Signing discovery must prefer an already-installed `Apple Development` identity. Apple documents that ad-hoc signatures have identity tied to a specific code version rather than a stable development signer. Therefore ad-hoc signing may be used only for diagnostic preflight; **final Stage-B PASS requires a stable observed Apple Development signing identity**. If none exists, terminal disposition is `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED` with blocker `BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY` after any useful ad-hoc diagnostic evidence is saved.

---

## Implementation base and run roots

Implementation branch name:

`implementation/macos-stage-b-app-sandbox-feasibility-20260913`

Create it from exactly:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

Run ID:

`run-20260913-macos-stage-b-app-sandbox-feasibility`

External run root:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-app-sandbox-feasibility`

External build root:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-app-sandbox-feasibility/build`

External writable output root:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-app-sandbox-feasibility/output`

External deny-sentinel root, deliberately outside the output entitlement:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-deny-sentinel`

Certified Stage-A venv:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`

Certified Stage-A synthetic root:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/synthetic`

Post-remediation receipt used to recover the exact frozen model root:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/post-remediation-repeat-1.json`

The controller must extract `model.root` from that receipt, verify revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, and verify `model.safetensors` SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` before using it.

---

## File map and exclusive ownership

Shared-contract owner (controller integrates before parallel implementation):

- Create `src/gate0/feasibility/macos_stage_b_contract.py`
- Create `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`
- Create `tests/gate0/unit/test_macos_stage_b_contract.py`

Runner lane only:

- Create `macos/stage_b/Package.swift`
- Create `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
- Create `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift`
- Create `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
- Create `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
- Create `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift`
- Create `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift`

Lifecycle lane only:

- Create `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
- Create `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`

Signing/build lane only:

- Create `macos/stage_b/Info.plist`
- Create `scripts/stage-b-discover-host.py`
- Create `scripts/stage-b-render-entitlements.py`
- Create `scripts/stage-b-build-app.sh`
- Create `tests/gate0/unit/test_stage_b_entitlements.py`

Worker/filesystem lane only:

- Create `src/gate0/feasibility/macos_stage_b_worker.py`
- Create `tests/gate0/unit/test_macos_stage_b_worker.py`

Network-sentinel lane only:

- Create `src/gate0/feasibility/macos_stage_b_network.py`
- Create `scripts/stage-b-loopback-sentinel.py`
- Create `tests/gate0/unit/test_macos_stage_b_network.py`

Verifier/orchestration lane only:

- Create `scripts/run-stage-b-feasibility.sh`
- Create `scripts/verify-stage-b-sandbox.py`
- Create `tests/gate0/integration/test_macos_stage_b_sandbox.py`

Controller-owned durable evidence only after execution:

- Create `docs/agent-runs/run-20260913-macos-stage-b-app-sandbox-feasibility/ledger.md`
- Create lane memos under `docs/agent-runs/run-20260913-macos-stage-b-app-sandbox-feasibility/lanes/`
- Create `docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md`
- Create `docs/audits/2026-09-13-macos-stage-b-app-sandbox-verification.md`

No two active candidate-writing lanes may own the same file.

---

### Task 1: Preflight authority, toolchain, signing, and certified dependency identity

**Files:**
- Read only until preflight passes.
- Evidence is later persisted by the signing/build lane and controller ledger.

**Interfaces:**
- Consumes: certification closeout `95cb7c045...`, candidate `8bbb1288...`, Stage-A external runtime/model/tool evidence.
- Produces: frozen measured host/tool/signing/runtime inputs used by every later task.

- [ ] **Step 1: Create an isolated implementation worktree from the certification closeout**

Run:

```bash
git fetch --prune origin
git rev-parse origin/certification/macos-stage-a-py314-post-remediation-20260913
git worktree add /tmp/vip-stage-b-20260913 -b implementation/macos-stage-b-app-sandbox-feasibility-20260913 95cb7c0458c4acbc1f4c71819db07e1e20aec7c7
cd /tmp/vip-stage-b-20260913
git rev-parse HEAD
git status --short
```

Require exact HEAD `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7` and clean status.

- [ ] **Step 2: Reverify preservation refs and certified candidate ancestry**

```bash
git merge-base --is-ancestor 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428 HEAD
git rev-parse origin/archive/linux-bwrap-pre-macos-pivot-20260913
git rev-parse origin/archive/macos-native-pivot-base-20260913
git rev-parse origin/implementation/macos-stage-a-20260913
```

Require the frozen SHAs in Global Constraints.

- [ ] **Step 3: Discover the local macOS build/signing toolchain without mutation**

```bash
uname -a
uname -m
xcode-select -p
xcrun --find swiftc
swift --version
security find-identity -p codesigning -v
/usr/bin/codesign --version
/usr/bin/plutil -help >/dev/null
/usr/bin/otool -hV /opt/homebrew/bin/ffmpeg | head
```

Require Darwin/arm64 and a working Swift toolchain. Select a currently valid `Apple Development:` identity if present; persist its certificate SHA-1/common name and later designated requirement. If absent, record `BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY`; an ad-hoc diagnostic may continue, but final PASS is unavailable.

- [ ] **Step 4: Reverify the certified Stage-A runtime and model before any Stage-B build**

```bash
/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python - <<'PY'
import hashlib, json, pathlib, platform, sys
receipt = pathlib.Path('/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/post-remediation-repeat-1.json')
data = json.loads(receipt.read_text())
model = pathlib.Path(data['model']['root'])
weights = model / 'model.safetensors'
print(sys.version.split()[0], platform.machine())
print(data['model']['revision'])
print(hashlib.sha256(weights.read_bytes()).hexdigest())
print(model)
PY
/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pip check
```

Require Python `3.14.7`, `arm64`, frozen model revision/hash, and clean pip check.

- [ ] **Step 5: Stop on authority or identity drift**

Any mismatch before code changes returns `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`; do not repair Stage A in this packet.

---

### Task 2: Freeze the Stage-B macOS-specific receipt contract first

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_contract.py`
- Create: `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`
- Create: `tests/gate0/unit/test_macos_stage_b_contract.py`

**Interfaces:**
- Consumes: exact Stage-A identity fields and Stage-B security requirements.
- Produces: `STAGE_B_SCHEMA_VERSION = "stage-b-app-sandbox.v1"`, `validate_stage_b_receipt(mapping)`, and `compare_stage_b_receipts(first, second)` used by worker/verifier/controller.

- [ ] **Step 1: Write failing unit tests for required receipt fields and fail-closed semantics**

The test must require at least:

```python
REQUIRED = {
    "schema_version", "status", "backend_id", "run_id",
    "certified_stage_a_candidate_sha", "bundle", "signing", "entitlements",
    "runtime_identity", "model", "ffmpeg", "filesystem", "network",
    "child_inheritance", "lifecycle", "repeatability", "prohibited_actions",
}
```

Assertions must reject:

```python
assert receipt["schema_version"] == "stage-b-app-sandbox.v1"
assert receipt["backend_id"] == "macos_app_sandbox_v1"
assert receipt["certified_stage_a_candidate_sha"] == "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"
assert receipt["entitlements"]["app_sandbox"] is True
assert receipt["entitlements"]["network_client"] is False
assert receipt["entitlements"]["network_server"] is False
```

and must fail if a required denial probe is absent, has `transmitted_bytes > 0`, or is classified as timeout/refused/unreachable instead of an OS-boundary denial.

- [ ] **Step 2: Run the new tests and verify RED**

```bash
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_macos_stage_b_contract.py
```

Expected: FAIL because the contract module/schema do not exist.

- [ ] **Step 3: Implement minimal contract and deterministic comparison**

`compare_stage_b_receipts()` compares all identity/security/scientific fields while excluding only explicit run-variant measurements such as wall-clock durations and process IDs. It must not erase or normalize a failed/denied outcome into equality.

- [ ] **Step 4: Run GREEN and static schema checks**

```bash
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_macos_stage_b_contract.py
python3 -m json.tool schemas/gate0/stage-b-app-sandbox-receipt.schema.json >/dev/null
git diff --check
```

- [ ] **Step 5: Commit the shared contract and freeze its commit SHA**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py schemas/gate0/stage-b-app-sandbox-receipt.schema.json tests/gate0/unit/test_macos_stage_b_contract.py
git commit -m "feat: define Stage-B App Sandbox receipt contract"
```

No parallel candidate writer begins until this commit is integrated by the controller.

---

### Task 3: Build the Foundation-only SwiftPM sandbox runner

**Files:**
- Create: `macos/stage_b/Package.swift`
- Create: `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
- Create: `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift`
- Create: `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
- Create: `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
- Create tests listed in the file map.

**Interfaces:**
- Consumes a single JSON config path argument.
- Produces `runner-attestation.json` and launches exactly one Stage-B Python worker using absolute paths and a sanitized environment.

- [ ] **Step 1: Write Swift tests for configuration rejection and environment sanitization**

The config fields are exactly:

```text
run_id
repo_root
python_executable
model_root
synthetic_root
synthetic_media
ffmpeg_path
ffprobe_path
output_root
deny_root
worker_receipt
runner_attestation
loopback_port
proxy_port
```

Reject relative paths, empty run IDs, output outside the authorized output root, or missing files.

Environment allowlist constructed by the runner:

```text
PATH=/usr/bin:/bin
PYTHONNOUSERSITE=1
PYTHONPATH=<repo_root>/src
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
TOKENIZERS_PARALLELISM=false
OMP_NUM_THREADS=1
MKL_NUM_THREADS=1
VECLIB_MAXIMUM_THREADS=1
XDG_CACHE_HOME=<output_root>/cache
HF_HOME=<output_root>/hf-home
TMPDIR=<output_root>/tmp
VIP_STAGE_B_RUN_ID=<run_id>
```

Explicitly exclude `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`, provider credentials, cloud credentials, API keys, and inherited arbitrary environment variables.

- [ ] **Step 2: Run Swift tests and verify RED**

```bash
swift test --package-path macos/stage_b
```

- [ ] **Step 3: Implement minimal runner and child launch**

Use `Foundation.Process`:

```swift
let process = Process()
process.executableURL = URL(fileURLWithPath: config.pythonExecutable)
process.arguments = ["-m", "gate0.feasibility.macos_stage_b_worker", "--config", configPath]
process.environment = sanitizedEnvironment
```

Capture stdout/stderr to files under output root, record child PID/exit status, and reject nonzero worker exit.

- [ ] **Step 4: Write deterministic runner attestation**

Include bundle identifier, executable path/digest, config digest, child executable path, child PID, exit status, sanitized environment-key set, and output artifact digests. Do not include credential values.

- [ ] **Step 5: Run GREEN and commit**

```bash
swift test --package-path macos/stage_b
git add macos/stage_b/Package.swift macos/stage_b/Sources/StageBSandboxRunner macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift
git commit -m "feat: add minimal Stage-B sandbox runner"
```

---

### Task 4: Add explicit bounded child lifecycle control

**Files:**
- Create: `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
- Create: `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`

**Interfaces:**
- Consumes: launched `Process` and child PID.
- Produces: deterministic normal-exit / signal-exit lifecycle evidence and no surviving runner-owned direct child.

- [ ] **Step 1: Write RED tests for SIGINT/SIGTERM cleanup**

Use a synthetic `/bin/sleep 60` child in Swift tests. Tests must signal the lifecycle controller and assert bounded termination and no live direct child PID after the deadline.

- [ ] **Step 2: Implement `ChildLifecycleController`**

Use `DispatchSource.makeSignalSource` for `SIGINT` and `SIGTERM`, call `process.terminate()`, wait a bounded interval, and use Darwin `kill(pid, SIGKILL)` only for the still-running owned PID after the grace period. Record `termination_reason`, `graceful`, `forced`, and elapsed cleanup time.

- [ ] **Step 3: Do not claim Linux parent-death semantics**

Receipt wording must be `explicit_parent_lifecycle_control`; never claim `PDEATHSIG`, namespace death, or kernel equivalence.

- [ ] **Step 4: Run GREEN and commit**

```bash
swift test --package-path macos/stage_b
git add macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift
git commit -m "feat: bound Stage-B child lifecycle"
```

---

### Task 5: Render exact App Sandbox entitlements and build/sign the minimal app bundle

**Files:**
- Create: `macos/stage_b/Info.plist`
- Create: `scripts/stage-b-discover-host.py`
- Create: `scripts/stage-b-render-entitlements.py`
- Create: `scripts/stage-b-build-app.sh`
- Create: `tests/gate0/unit/test_stage_b_entitlements.py`

**Interfaces:**
- Produces host discovery JSON, rendered entitlements, signed `StageBSandboxRunner.app`, signing/entitlement attestation JSON.

- [ ] **Step 1: Write RED tests for entitlement minimization**

Require generated plist to contain:

```xml
<key>com.apple.security.app-sandbox</key><true/>
```

and to omit:

```text
com.apple.security.network.client
com.apple.security.network.server
com.apple.security.inherit
```

Require read-only absolute-path exceptions to be normalized exact directories/files and the write exception to be only the Stage-B output root. Reject `/Users/`, `/Users/yusuf/`, `/opt/homebrew/`, `/`, or any broader root when a measured formula/version root is available.

- [ ] **Step 2: Implement host/dependency discovery**

The host discovery script must:

- identify the selected Apple Development signing identity;
- hash `swiftc`, Stage-A Python, FFmpeg, ffprobe;
- resolve symlinks;
- use `/usr/bin/otool -L` recursively outside the sandbox to enumerate non-system dylib closure for Python/FFmpeg/ffprobe;
- collapse only to exact versioned formula roots, not broad Homebrew/user roots;
- extract the model root from the certified post-remediation receipt;
- emit canonical JSON used by the entitlement renderer.

- [ ] **Step 3: Render deterministic Info.plist and entitlements**

Bundle identity:

```text
CFBundleIdentifier = org.centaurioun.video-intelligence-pipeline.gate0.stageb
CFBundleExecutable = StageBSandboxRunner
CFBundlePackageType = APPL
CFBundleName = StageBSandboxRunner
LSBackgroundOnly = true
```

The entitlement renderer adds only:

- App Sandbox true;
- exact measured read-only roots for the implementation worktree `src`, certified venv/Python dependency closure, model root, synthetic root, FFmpeg/ffprobe dependency closure;
- exact Stage-B output root as read-write.

The deny-sentinel root must be absent.

- [ ] **Step 4: Build and stage deterministic `.app`**

```bash
swift build -c release --package-path macos/stage_b
mkdir -p "$STAGE_B_BUILD_ROOT/StageBSandboxRunner.app/Contents/MacOS"
cp macos/stage_b/Info.plist "$STAGE_B_BUILD_ROOT/StageBSandboxRunner.app/Contents/Info.plist"
cp macos/stage_b/.build/release/StageBSandboxRunner "$STAGE_B_BUILD_ROOT/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner"
```

Do not commit `.build` or the app bundle.

- [ ] **Step 5: Sign with the selected Apple Development identity**

```bash
/usr/bin/codesign --force --sign "$STAGE_B_SIGN_IDENTITY" --entitlements "$STAGE_B_ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$STAGE_B_APP"
/usr/bin/codesign --verify --strict --verbose=4 "$STAGE_B_APP"
/usr/bin/codesign -dvvv --entitlements :- "$STAGE_B_APP"
/usr/bin/codesign -d -r- "$STAGE_B_APP"
```

Persist actual signer common name/certificate identity, designated requirement, entitlements, executable digest, bundle digest manifest, and bundle identifier.

If no Apple Development identity exists, an ad-hoc-sign diagnostic may run with `--sign -`, but final PASS remains blocked.

- [ ] **Step 6: Run tests and commit scripts/source only**

```bash
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_stage_b_entitlements.py
bash -n scripts/stage-b-build-app.sh
git diff --check
git add macos/stage_b/Info.plist scripts/stage-b-discover-host.py scripts/stage-b-render-entitlements.py scripts/stage-b-build-app.sh tests/gate0/unit/test_stage_b_entitlements.py
git commit -m "feat: build and attest signed Stage-B sandbox app"
```

---

### Task 6: Implement the sandboxed Python worker and filesystem proof

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_worker.py`
- Create: `tests/gate0/unit/test_macos_stage_b_worker.py`

**Interfaces:**
- Consumes: runner JSON config and frozen Stage-A runtime/model/tool paths.
- Produces: Stage-A subreceipt plus filesystem/tool/child-inheritance evidence for the Stage-B receipt.

- [ ] **Step 1: Write RED tests with mocked filesystem/process seams**

The worker must prove:

```text
repo/source read: ALLOW
repo/source write: DENY
model/weights read: ALLOW
model/root write: DENY
synthetic media read: ALLOW
synthetic root write: DENY
Stage-B output write/read-back: ALLOW
deny-sentinel root read: DENY
```

A DENY is acceptable only when the operation raises an OS permission error (`EPERM` or `EACCES`) or a persisted sandbox violation maps to that operation. Plain file-not-found is not security evidence.

- [ ] **Step 2: Reuse the exact certified Stage-A smoke path**

Call existing `run_stage_a(...)` with the frozen model, synthetic media, absolute FFmpeg/ffprobe paths, CPU runtime identity, and an output receipt inside Stage-B output. Do not duplicate SigLIP or PTS logic.

- [ ] **Step 3: Prove FFmpeg/ffprobe inherited filesystem restrictions**

Run ffprobe successfully on the entitled synthetic fixture, then ask ffprobe to read the deliberately non-entitled deny-sentinel file. Require permission-denied behavior rather than ordinary parse failure or missing file.

- [ ] **Step 4: Hash immutable roots before/after**

At minimum hash the frozen model weights, config/tokenizer/preprocessor files, selected synthetic fixture, Python executable, FFmpeg and ffprobe before and after the Stage-B run. Any mutation is terminal `NEEDS_WORK` and invalidates PASS.

- [ ] **Step 5: Run GREEN and commit**

```bash
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_macos_stage_b_worker.py
git add src/gate0/feasibility/macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_worker.py
git commit -m "feat: add Stage-B inherited worker and filesystem probes"
```

---

### Task 7: Implement active network-denial sentinels

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_network.py`
- Create: `scripts/stage-b-loopback-sentinel.py`
- Create: `tests/gate0/unit/test_macos_stage_b_network.py`

**Interfaces:**
- Produces five normalized probe records: `remote_tcp`, `loopback_tcp`, `dns_udp`, `proxy_shaped`, `provider_shaped`.

- [ ] **Step 1: Write RED tests for outcome classification**

Each probe result contains:

```python
{
    "name": "remote_tcp",
    "attempted": True,
    "os_denied": True,
    "errno": 1,
    "attempted_bytes": 0,
    "transmitted_bytes": 0,
    "connected": False,
}
```

Only `EPERM`/`EACCES` (or a directly correlated macOS sandbox violation) is `os_denied=True`. `ECONNREFUSED`, timeout, NXDOMAIN, no route, or ordinary TLS/application failure is not enough for PASS.

- [ ] **Step 2: Implement fixed harmless probes**

Use:

- remote TCP: connect-only to `1.1.1.1:443`, close immediately if unexpectedly connected, send no application payload;
- loopback TCP: connect-only to an external host-side sentinel on `127.0.0.1:<loopback_port>`, no payload;
- DNS/UDP: `sendto()` fixed bytes `VIP-STAGE-B-DNS-SENTINEL` to `1.1.1.1:53`; PASS requires the send to be denied before bytes are accepted by the socket call;
- proxy-shaped: connect-only to a second host-side loopback sentinel `<proxy_port>`, no payload;
- provider-shaped: connect-only to `api.openai.com:443`, close immediately if unexpectedly connected, send no application payload.

If any connection/send succeeds, record exact success and transmitted byte count, mark Stage B `NEEDS_WORK`, and stop further network probes. Do not send archive/model/user data.

- [ ] **Step 3: Implement host-side loopback listeners**

`stage-b-loopback-sentinel.py` opens two loopback listeners, prints their chosen ports as JSON, records accepted connections and bytes received, and terminates after the bounded run. PASS requires no accepted connection for either listener.

- [ ] **Step 4: Verify proxy/provider environment stripping**

The worker asserts proxy variables and known provider credential variables are absent from the child environment. The network probes themselves remain active OS-boundary tests, not substitutes for environment sanitization.

- [ ] **Step 5: Run GREEN and commit**

```bash
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_macos_stage_b_network.py
git add src/gate0/feasibility/macos_stage_b_network.py scripts/stage-b-loopback-sentinel.py tests/gate0/unit/test_macos_stage_b_network.py
git commit -m "feat: add Stage-B active network denial sentinels"
```

---

### Task 8: Integrate the real signed sandbox run, repeatability, and verifier

**Files:**
- Create: `scripts/run-stage-b-feasibility.sh`
- Create: `scripts/verify-stage-b-sandbox.py`
- Create: `tests/gate0/integration/test_macos_stage_b_sandbox.py`

**Interfaces:**
- Consumes all integrated Stage-B components.
- Produces two independent run receipts, signing/runner attestations, sentinel logs, and a deterministic PASS/NEEDS_WORK/BLOCKED verifier result.

- [ ] **Step 1: Write the integration test before the orchestration script exists**

The test must be gated by `VIP_RUN_STAGE_B_SANDBOX=1`, Darwin/arm64, exact certified venv/model/tool identity, and available stable signing identity. It runs the controller script and validates the resulting receipt with `validate_stage_b_receipt()`.

- [ ] **Step 2: Verify RED**

```bash
VIP_RUN_STAGE_B_SANDBOX=1 PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/integration/test_macos_stage_b_sandbox.py
```

- [ ] **Step 3: Implement the orchestration script in this exact order**

```text
fresh authority/preservation check
→ create external run/build/output/deny roots
→ create deny sentinel file outside entitlements
→ discover host/runtime/model/tool/dylib closure
→ render minimal entitlements
→ Swift build
→ stage deterministic .app
→ sign app
→ verify codesign + entitlements + designated requirement
→ start loopback/proxy sentinel listeners
→ launch signed app bundle executable directly for run-1
→ stop/check host sentinels
→ validate receipt
→ repeat from same signed immutable app for run-2 with fresh output subdir
→ compare identity/security/scientific receipt fields
→ run verifier
```

Do not rebuild or re-sign between repeatability run 1 and run 2.

- [ ] **Step 4: Verify actual App Sandbox identity before accepting denial behavior**

Require both:

```bash
/usr/bin/codesign -dvvv --entitlements :- "$STAGE_B_APP"
/usr/bin/codesign -d -r- "$STAGE_B_APP"
```

plus measured sandbox denial behavior from the child probes. An entitlement declaration without measured denial is insufficient; a denial without the expected signed App Sandbox identity is also insufficient.

- [ ] **Step 5: Build `verify-stage-b-sandbox.py` as a fail-closed verifier**

It must reject unless all user-defined Stage-B PASS criteria are satisfied. It must print one machine-readable summary and exit nonzero on any missing/failed property. No required field may be silently accepted as `NOT_OBSERVED`.

- [ ] **Step 6: Run GREEN and full regression**

```bash
VIP_RUN_STAGE_B_SANDBOX=1 PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/integration/test_macos_stage_b_sandbox.py
PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit tests/gate0/integration
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/gate0
swift test --package-path macos/stage_b
python3 scripts/verify-stage-b-sandbox.py --run-root /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-app-sandbox-feasibility
git diff --check
```

- [ ] **Step 7: Commit integration code/tests**

```bash
git add scripts/run-stage-b-feasibility.sh scripts/verify-stage-b-sandbox.py tests/gate0/integration/test_macos_stage_b_sandbox.py
git commit -m "test: verify real Stage-B App Sandbox boundary"
```

---

### Task 9: Controller integration, deterministic checks, and one bounded remediation generation

**Files:**
- Controller-owned ledger/audit/receipt paths from the file map.

**Interfaces:**
- Consumes all candidate lane heads/memos.
- Produces one frozen integrated Stage-B candidate SHA.

- [ ] **Step 1: Integrate only verified lane commits in dependency order**

Required order:

```text
shared contract
→ runner + lifecycle + signing/build + worker/filesystem + network lanes as dependencies permit
→ verifier/orchestration last
```

Before each integration confirm lane base, exclusive path set, RED/GREEN memo, effective Luna Medium model, and no unauthorized paths.

- [ ] **Step 2: Run mechanical checks before reviewers**

```bash
git diff --check
python3 -m compileall -q src/gate0 scripts/verify-stage-b-sandbox.py scripts/stage-b-discover-host.py scripts/stage-b-render-entitlements.py
bash -n scripts/stage-b-build-app.sh
bash -n scripts/run-stage-b-feasibility.sh
swift test --package-path macos/stage_b
```

Run existing secret/prohibited-artifact verifier checks and confirm no `.app`, `.build`, venv, model weight, media, cache, signing private material, or secret is tracked.

- [ ] **Step 3: Run one parallel review wave from the same frozen candidate**

Independent review scopes:

1. authority/preservation/scope;
2. macOS App Sandbox/signing/entitlement correctness;
3. scientific/runtime/PTS/model identity;
4. network/filesystem/lifecycle evidence semantics;
5. test/receipt/verifier closure.

All reviewers are verified Luna Medium and write unique lane memos only.

- [ ] **Step 4: Union/deduplicate findings and remediate once**

Use `receiving-code-review` before applying review findings. If justified blockers exist, one bounded controller remediation generation is allowed with TDD for behavior changes. Then rerun the complete candidate verification. Do not enter serial reviewer-patch loops.

- [ ] **Step 5: Freeze `CERTIFICATION_CANDIDATE_SHA` only after fresh full verification**

Do not change production code after this SHA without invalidating certification.

---

### Task 10: Three-lane final certification and terminal closeout

**Files:**
- Create three unique certification memos under the run lane directory.
- Controller creates/updates run ledger, feasibility receipt, verification audit.

**Interfaces:**
- All certifiers consume the exact same frozen candidate SHA.
- Produces terminal disposition and, on PASS, distinct candidate/closeout/durability identities.

- [ ] **Step 1: Dispatch three independent verified Luna Medium certifiers concurrently**

Certifier A — authority/safety/preservation:

```text
scope and explicit authorization
synthetic/non-protected only
preservation refs unchanged
no Issue #17/Gate promotion/MPS/provider/model mutation
no destructive Git operation
```

Certifier B — App Sandbox/security boundary:

```text
signing identity and designated requirement
actual app-sandbox entitlement
no network client/server entitlements
child inheritance evidence
filesystem allow/deny behavior
all five active network denial probes
zero successful application payload transmission
lifecycle/no-orphan evidence
```

Certifier C — runtime/science/evidence:

```text
Stage-A Python/model/tool identities unchanged
CPU-only SigLIP smoke
FFmpeg/ffprobe and source-native PTS/timebase
receipt schema and repeatability
verifier/full regression evidence
NOT_OBSERVED discipline
```

Each memo returns exactly `PASS`, `NEEDS_WORK`, or `BLOCKED` and records the exact target SHA.

- [ ] **Step 2: Apply terminal disposition rules**

PASS only when all three certifiers PASS and controller fresh verification passes:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_PASS`

A substantive security/runtime/test defect:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

Missing stable signing identity, missing required host/tool capability, preservation/authority drift, or inability to execute the authorized probe at all:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

Do not weaken the pass criteria to escape NEEDS_WORK/BLOCKED.

- [ ] **Step 3: On PASS, record identities separately**

```text
CERTIFIED_CANDIDATE_SHA = <exact substantive SHA certified by all three lanes>
CLOSEOUT_HEAD_SHA = <later documentation-only closeout SHA>
REMOTE_DURABILITY = PASS only after fresh fetch confirms remote equality
```

The closeout SHA is never described as if substantive certification ran on it.

- [ ] **Step 4: Push normally and verify remote durability**

Fresh-fetch before push, require fast-forward safety, push the implementation branch without force, fetch again, require local HEAD == remote implementation branch. Reverify preservation refs after push.

- [ ] **Step 5: Stop**

After terminal closeout do not begin protected/archive media, held-out/scored Gate-0, Issue #17, MPS, Gate promotion, or Stage-C/production work.

---

## Rolling-frontier parallel schedule

Use this dependency graph rather than coarse waves:

```text
T1 preflight
  ↓
T2 shared contract freeze
  ↓
  ├─ T3 runner ───────┐
  ├─ T4 lifecycle ────┤
  ├─ T5 signing/build ┤
  ├─ T6 worker/fs ────┤
  └─ T7 network ──────┤
                      ↓
                 T8 integration/verifier
                      ↓
                 T9 review/remediation
                      ↓
                 T10 certification/closeout
```

T3–T7 may execute concurrently once T2 is integrated and their exclusive file ownership is recorded. T8 waits only for the interfaces it actually consumes. Review/certification lanes are read-only except their unique memos.

---

## Strict Stage-B PASS checklist

The final verifier and all certifiers must establish:

- signed real `.app` bundle with stable observed Apple Development identity;
- `com.apple.security.app-sandbox = true`;
- no outgoing network-client entitlement;
- no incoming network-server entitlement;
- real Python child behavior consistent with inherited App Sandbox;
- FFmpeg/ffprobe child behavior consistent with inherited App Sandbox;
- exact Stage-A Python 3.14.7/arm64 executable identity unchanged;
- exact frozen dependency-lock identity unchanged;
- exact SigLIP revision/weights unchanged, local-only, CPU-only;
- CPU SigLIP smoke succeeds inside the sandbox boundary;
- FFmpeg/ffprobe synthetic PTS smoke succeeds inside the boundary;
- source/model/repo/runtime read access limited to declared policy;
- writes to read-only roots denied;
- output-root write succeeds;
- non-entitled deny root access denied;
- remote TCP denied by OS boundary;
- loopback TCP denied by OS boundary;
- DNS/UDP denied by OS boundary;
- proxy-shaped attempt denied by OS boundary;
- provider-shaped attempt denied by OS boundary;
- denied probes record zero successful application payload transmission;
- proxy/provider credential environment stripped;
- child lifecycle bounded, no surviving Stage-B-owned direct child;
- two runs from the same signed app compare equal on identity/security/scientific fields;
- no provider/model fallback;
- full Stage-A/Gate-0 regression remains passing;
- no protected media used;
- no preservation mutation.

If any required property is not measured, do not convert it from `NOT_OBSERVED` to PASS.

---

## Stop conditions

Stop immediately with `BLOCKED` or `NEEDS_WORK` as appropriate if:

- current GitHub authority/preservation refs drift unexpectedly;
- certified Stage-A runtime/model/tool identity drifts;
- no usable Swift/macOS build toolchain exists;
- no stable Apple Development signing identity exists for final certification;
- the app cannot acquire actual App Sandbox identity;
- external frozen Python/FFmpeg cannot execute under the narrow declared policy;
- PyTorch/Transformers/SigLIP cannot load under the inherited sandbox;
- a required filesystem denial cannot be attributed to the sandbox boundary;
- any required network probe connects/sends application payload or fails only for ordinary routing/refusal/timeout reasons;
- the real child stack demonstrates egress or fallback;
- production code changes after the frozen certification candidate;
- passing Stage B would require `sandbox-exec`, a VM/container, Network Extension/system filtering, model replacement, protected media, MPS, or another unapproved architecture change.

Those outcomes are evidence for architecture reconsideration, not permission to widen this packet.

---

## Plan self-review

- Spec coverage: Stage-B runner, inherited Python/FFmpeg, signing/entitlements, filesystem policy, no-egress probes, lifecycle, model/cache controls, repeatability, attestation, review, certification, and stop boundaries are each mapped to explicit tasks.
- Placeholder scan: no implementation `TBD`, deferred pseudo-step, or unspecified pass condition remains; dynamic host values are resolved by explicit discovery commands and fail closed if unavailable.
- Type/interface consistency: the JSON config is owned by the runner contract; Stage-B receipt schema is frozen before parallel lanes; worker/network outputs feed the same receipt validator; final verifier consumes that same schema.
- Architecture discipline: no Linux/bwrap schema reinterpretation, no GUI requirement, no protected/scored Gate-0, no provider fallback, no silent security relaxation.
