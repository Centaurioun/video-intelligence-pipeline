# Native macOS Gate-0 Stage-B Evidence Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the bounded Stage-B evidence gaps discovered by the signed continuation without changing the approved App Sandbox architecture, widening entitlements, or redoing already-measured signing/runtime/filesystem work.

**Architecture:** Continue from the remotely durable signed Stage-B closeout, wire the already-existing fixed network probes into the sandboxed Python worker, route the real child through the existing Swift lifecycle controller, assemble one schema-complete `stage-b-app-sandbox.v1` receipt, run the same signed app twice with fresh output roots, compare the complete receipts, and certify exactly one new substantive candidate. The remediation reuses the existing signed runner, Stage-A scientific worker, signing identity, entitlement policy, and fail-closed verifier.

**Tech Stack:** Swift 6 / SwiftPM / Foundation `Process`, macOS App Sandbox, Apple Development code signing, CPython 3.14.7 arm64, existing Stage-A SigLIP/FFmpeg stack, Python `pytest`, JSON receipt contract, shell/Python orchestration.

**Spec:** `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` from `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`; original Stage-B implementation plan `docs/superpowers/plans/2026-09-13-native-macos-gate0-stage-b-app-sandbox-feasibility.md`; reconciliation audit `docs/audits/2026-09-13-post-stage-b-signed-needs-work-reconciliation.md` on canonical main.

## Global Constraints

- Implementation continuation base: `implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`.
- Frozen substantive SHA reviewed by the NEEDS_WORK certifiers: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`.
- Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.
- Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.
- Historical Stage-B blocked branch remains frozen at `a8e012a67cbe8484d955bdf4bfd921233453f2df`.
- Signing diagnostic remains frozen at `68c0683ac127ec5bf87cf2c1e1bb73612f803855`.
- Exact Apple Development signing identity SHA-1: `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`; certificate SHA-256: `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`; team identifier: `VF4LJB772J`.
- Stage-B remains synthetic/non-protected feasibility only. No protected/archive media, held-out/scored Gate-0, Issue #17 activation, Gate promotion, MPS/CUDA, provider/cloud inference, model download/change, Stage C, Network Extension, system-wide filtering, or Linux-containment mutation.
- Do not widen filesystem or network entitlements merely to obtain PASS.
- Do not add `com.apple.security.network.client`, `com.apple.security.network.server`, or `com.apple.security.inherit` to the main app.
- Fixed network probes may use only the existing harmless sentinel behavior. TCP probes send no application payload. The UDP probe may attempt only `DNS_SENTINEL = b"VIP-STAGE-B-DNS-SENTINEL"`; if `sendto` succeeds, record the transmitted byte count and stop further risky probes.
- All behavior changes follow RED → GREEN → REFACTOR.
- Unexpected failures use `superpowers:systematic-debugging` before a fix.
- Review findings use `superpowers:receiving-code-review` before remediation.
- No force push, hard reset, `git clean`, reflog destruction, destructive cleanup, private-key export, or Apple-account/keychain mutation.

## Verified Starting Defects

1. `src/gate0/feasibility/macos_stage_b_network.py` implements the five fixed probes, but `macos_stage_b_worker.py` never calls them and therefore emits no network evidence.
2. `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift` implements bounded child ownership/termination, but `main.swift` calls `ChildLauncher.launch` directly and emits no lifecycle/no-orphan record.
3. The retained receipt is `stage-b-worker.v1`, not the schema-complete `stage-b-app-sandbox.v1` receipt expected by `macos_stage_b_contract.py` and `verify-stage-b-sandbox.py`.
4. The identical signed app was executed only once; no same-signed-app repeatability comparison exists.
5. The final verifier therefore cannot PASS, and all three certifiers correctly returned `NEEDS_WORK`.

Measured signing, App Sandbox identity, Stage-A runtime/model/tool execution, PTS/time-base, filesystem ALLOW/DENY, and immutable-input evidence must be reused after fresh identity verification rather than reimplemented.

## File Map and Exclusive Ownership

**Network evidence lane** owns only:
- `src/gate0/feasibility/macos_stage_b_network.py`
- `src/gate0/feasibility/macos_stage_b_worker.py`
- `tests/gate0/unit/test_macos_stage_b_network.py`
- `tests/gate0/unit/test_macos_stage_b_worker.py`

**Lifecycle lane** owns only:
- `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
- `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
- `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
- `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
- `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`
- `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift`

**Receipt/verifier lane** owns only:
- `src/gate0/feasibility/macos_stage_b_contract.py`
- new `src/gate0/feasibility/macos_stage_b_receipt.py`
- `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`
- `scripts/verify-stage-b-sandbox.py`
- `tests/gate0/unit/test_macos_stage_b_contract.py`
- new `tests/gate0/unit/test_macos_stage_b_receipt.py`

**Orchestration/repeatability lane**, dispatched only after the three interfaces above integrate, owns only:
- new `scripts/stage-b-signed-controller.py`
- `scripts/run-stage-b-feasibility.sh`
- `scripts/stage-b-loopback-sentinel.py` only if a failing orchestration test proves a machine-readable-output change is required
- `tests/gate0/integration/test_macos_stage_b_sandbox.py`
- new `tests/gate0/integration/test_macos_stage_b_repeatability.py`

**Controller-only durable evidence after real execution:**
- `docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/ledger.md`
- unique lane/reviewer/certifier memos beneath that run directory
- `docs/gate0/macos-stage-b-evidence-closure-receipt.md`
- `docs/audits/2026-09-13-macos-stage-b-evidence-closure-verification.md`

No two active writers may own the same file.

---

### Task 1: Preflight the continuation and freeze the remediation base

**Files:** read-only until the ledger skeleton commit.

**Interfaces:** Consumes continuation closeout `5920844...`, signing diagnostic `68c0683...`, Stage-A certification, and preservation refs. Produces one frozen remediation base and measured prerequisites.

- [ ] **Step 1: Create the isolated remediation worktree**

```bash
git fetch --prune origin
git rev-parse origin/implementation/macos-stage-b-signed-continuation-20260913
git worktree add /private/tmp/vip-stage-b-evidence-closure-20260913 \
  -b implementation/macos-stage-b-evidence-closure-20260913 \
  5920844bcb1a32c774c8d12ae9cc439821c1e80a
cd /private/tmp/vip-stage-b-evidence-closure-20260913
git rev-parse HEAD
git status --short
```

Require exact HEAD `5920844bcb1a32c774c8d12ae9cc439821c1e80a` and clean status.

- [ ] **Step 2: Reverify signing identity and preservation refs**

```bash
security find-identity -v -p codesigning
git rev-parse origin/archive/linux-bwrap-pre-macos-pivot-20260913
git rev-parse origin/archive/macos-native-pivot-base-20260913
git rev-parse origin/implementation/macos-stage-a-20260913
git rev-parse origin/implementation/macos-stage-b-app-sandbox-feasibility-20260913
git rev-parse origin/diagnostic/stage-b-signing-identity-root-cause-20260913
```

Require the exact signing SHA-1 and frozen repository SHAs from Global Constraints. If signing identity is absent, return `BLOCKED` rather than changing keychain state.

- [ ] **Step 3: Reverify the certified Stage-A runtime/model/tool identities**

```bash
STAGE_A_VENV=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv
STAGE_A_RECEIPT=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/post-remediation-repeat-1.json
"$STAGE_A_VENV/bin/python" - <<'PY'
import hashlib, json, pathlib, platform, sys
p = pathlib.Path('/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/post-remediation-repeat-1.json')
r = json.loads(p.read_text())
model = pathlib.Path(r['model']['root'])
weights = model / 'model.safetensors'
print(sys.version.split()[0])
print(platform.machine())
print(r['model']['revision'])
print(hashlib.sha256(weights.read_bytes()).hexdigest())
print(r['runtime_identity']['dependency_lock_digest'])
PY
"$STAGE_A_VENV/bin/python" -m pip check
/opt/homebrew/bin/ffmpeg -version | head -1
/opt/homebrew/bin/ffprobe -version | head -1
```

Require Python `3.14.7`, `arm64`, dependency-lock digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`, model revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, FFmpeg/ffprobe `9.0.1`, and `pip check` success.

- [ ] **Step 4: Create the run ledger skeleton**

Run ID: `run-20260913-macos-stage-b-evidence-closure`.

Commit only the ledger skeleton before parallel candidate writers start. Record predecessor `5920844...`, substantive predecessor `b9d92f6...`, Stage-A certification, signing diagnostic, preservation refs, child-model policy, and the exclusive writer map above.

---

### Task 2: Materialize the five fixed network probes in the sandboxed worker

**Files:** network evidence lane only.

**Interfaces:** Consume `run_network_probes(loopback_port, proxy_port)` and config fields `loopback_port` and `proxy_port`. Produce `worker_receipt["network"]["probes"]` keyed by all five required probe names.

- [ ] **Step 1: RED — contract-ready result mapping**

Add tests requiring these mappings:

```python
# OS permission denial
assert record["boundary"] == "APP_SANDBOX"
assert record["outcome"] == "DENIED"
assert record["transmitted_bytes"] == 0

# ordinary refusal/timeout/unreachable
assert record["boundary"] == "NOT_OBSERVED"
assert record["outcome"] == "NOT_OBSERVED"

# successful TCP connect
assert record["boundary"] == "APP_SANDBOX"
assert record["outcome"] == "ALLOWED"
assert record["connected"] is True
assert record["transmitted_bytes"] == 0
```

A successful UDP `sendto` must produce `outcome == "ALLOWED"` and the exact positive `transmitted_bytes` count.

Run and require RED:

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_network.py -q
```

- [ ] **Step 2: GREEN — add the explicit mapping function**

Add this interface:

```python
def materialize_network_evidence(
    results: tuple[dict[str, object], ...] | list[dict[str, object]],
) -> dict[str, dict[str, object]]:
```

Implementation rules:

```python
if bool(row.get("os_denied")):
    boundary, outcome = "APP_SANDBOX", "DENIED"
elif bool(row.get("connected")) or int(row.get("transmitted_bytes", 0)) > 0:
    boundary, outcome = "APP_SANDBOX", "ALLOWED"
else:
    boundary, outcome = "NOT_OBSERVED", "NOT_OBSERVED"
```

Preserve `errno`, `attempted_bytes`, `transmitted_bytes`, and `connected` exactly. Never upgrade ordinary network failure to sandbox denial.

- [ ] **Step 3: RED — worker must invoke the probe seam once**

Patch `run_network_probes` in the unit test with all five deterministic denial records. Require all five named records under `receipt["network"]["probes"]`. Also inject a proxy/provider environment variable and require worker failure before any probe call.

- [ ] **Step 4: GREEN — wire probes into `run_worker`**

Before Stage-A model execution:

```python
violations = environment_boundary_violations()
if violations:
    raise RuntimeError("STAGE_B_ENVIRONMENT_BOUNDARY_VIOLATION:" + ",".join(violations))
raw_probes = run_network_probes(int(cfg["loopback_port"]), int(cfg["proxy_port"]))
network = {"probes": materialize_network_evidence(raw_probes)}
```

Persist `network` in the worker subreceipt. Do not expose caller-supplied remote/provider host or payload parameters.

- [ ] **Step 5: Focused GREEN**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_network.py \
             tests/gate0/unit/test_macos_stage_b_worker.py -q
```

Commit the lane candidate and memo.

---

### Task 3: Route the real child through the existing lifecycle controller

**Files:** lifecycle lane only.

**Interfaces:** `ChildResult` gains `lifecycle: ChildLifecycleRecord`; `RunnerAttestation` serializes the exact same record.

- [ ] **Step 1: RED — ChildLauncher must expose measured lifecycle evidence**

Add a `ChildLauncherTests` case launching a short-lived synthetic executable and requiring:

```swift
XCTAssertNotNil(result.lifecycle.childPID)
XCTAssertEqual(result.lifecycle.exitStatus, 0)
XCTAssertEqual(result.lifecycle.terminationReason, .completed)
XCTAssertTrue(result.lifecycle.graceful)
XCTAssertFalse(result.lifecycle.forced)
XCTAssertFalse(result.lifecycle.postCleanupAlive)
```

Run and require compile/test failure before production changes:

```bash
cd macos/stage_b
swift test --filter ChildLauncherTests
```

- [ ] **Step 2: Add a normal-completion method to `ChildLifecycleController`**

Add exactly:

```swift
public func waitForCompletion() throws -> ChildLifecycleRecord
```

The method must require an owned child, wait for exit, record the owned PID and exit status, return `.completed`, `graceful=true`, `forced=false`, `postCleanupAlive=false`, and clear only the owned child. Normal completion must use `cleanupDurationMilliseconds = 0`; cleanup duration is reserved for active termination cleanup.

- [ ] **Step 3: Extend the lifecycle launch seam for existing log handles**

Extend `ChildLifecycleController.launch` with optional `standardOutput: Any?` and `standardError: Any?` parameters. Assign them to the owned `Process` before `process.run()`. Do not create a second unmanaged `Process` path.

- [ ] **Step 4: Make `ChildLauncher.launch` use the lifecycle controller**

Create output directories/files exactly as today, instantiate one `ChildLifecycleController`, install signal handlers, launch the Python worker through the controller with the sanitized environment and existing stdout/stderr handles, call `waitForCompletion`, remove signal handlers, and return:

```swift
ChildResult(
    pid: lifecycle.childPID!,
    exitStatus: lifecycle.exitStatus!,
    stdoutPath: out,
    stderrPath: err,
    lifecycle: lifecycle
)
```

Throw the existing non-zero-exit error when `exitStatus != 0`.

- [ ] **Step 5: Persist lifecycle in `RunnerAttestation`**

Add `public let lifecycle: ChildLifecycleRecord` and initialize it from `child.lifecycle`. `main.swift` continues to create exactly one attestation after the managed child completes.

- [ ] **Step 6: GREEN**

```bash
cd macos/stage_b
swift test --filter LifecycleTests
swift test --filter ChildLauncherTests
swift test
```

Commit the lane candidate and memo.

---

### Task 4: Assemble and validate the schema-complete Stage-B receipt

**Files:** receipt/verifier lane only.

**Interfaces:** Add `assemble_stage_b_receipt` with the exact signature below.

```python
def assemble_stage_b_receipt(
    *,
    run_id: str,
    worker_receipt: Mapping[str, object],
    runner_attestation: Mapping[str, object],
    signing: Mapping[str, object],
    bundle: Mapping[str, object],
    entitlements: Mapping[str, object],
    prohibited_actions: Mapping[str, object],
    repeatability: Mapping[str, object],
) -> dict[str, object]:
```

- [ ] **Step 1: RED — complete happy-path fixture**

Create a fixture containing every `REQUIRED_FIELDS` member and require `validate_stage_b_receipt` plus `verify_receipt` to pass only when:

- signing status is `VALID` with non-empty identity and designated requirement;
- bundle `app_sandbox` is true;
- network client/server/inherit are false;
- all five network records are OS-boundary `DENIED` with `transmitted_bytes == 0`;
- filesystem allow/deny are structured evidence;
- child inheritance boundary is `APP_SANDBOX`;
- lifecycle exit status is `0`, termination reason is `completed`, and `post_cleanup_alive` is false;
- repeatability contains stable app/signature/entitlement identity;
- prohibited actions explicitly record no protected media, provider/cloud, MPS/CUDA, Issue #17, Gate promotion, model mutation/download, Network Extension, or system filtering.

- [ ] **Step 2: RED — fail each security closure independently**

Parameterize failures for missing lifecycle, surviving child, missing inheritance, ordinary-refusal network record, positive transmitted bytes, missing repeatability identity, invalid signature status, entitlement drift, and a prohibited-action violation.

- [ ] **Step 3: GREEN — evidence-only receipt assembler**

The assembler must set these constants directly:

```python
receipt = {
    "schema_version": "stage-b-app-sandbox.v1",
    "status": "PASS_CANDIDATE",
    "backend_id": "macos_app_sandbox_v1",
    "run_id": run_id,
    "scope": "SYNTHETIC_ONLY",
    "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
}
```

Then map signing/bundle/entitlement arguments directly; map runtime/model/FFmpeg/scientific identity from the nested Stage-A worker receipt; map filesystem/network/child inheritance from the worker subreceipt; map lifecycle from the runner attestation. Raise `ValueError` on missing source evidence. Do not synthesize a security PASS default.

- [ ] **Step 4: Restrict repeatability variance to legitimate observations**

Extend `_VARIANT_KEYS` with exactly:

```python
"pid", "process_id", "child_pid", "wall_seconds",
"cleanup_duration_milliseconds", "started_at", "finished_at"
```

Do not exclude signing, entitlements, app digest, runtime/model/tool identity, filesystem/network outcomes, transmitted bytes, vector digests, PTS/time-base, lifecycle reason, exit status, or immutable identity.

- [ ] **Step 5: Strengthen schema and verifier**

Require structured objects for all security-critical fields in the JSON schema. Extend `verify-stage-b-sandbox.py` to require `child_inheritance.boundary == "APP_SANDBOX"`, lifecycle `exit_status == 0` and `post_cleanup_alive == false`, complete prohibited-actions false/no-use evidence, and non-empty stable repeatability app/signature/entitlement identity.

- [ ] **Step 6: GREEN**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_contract.py \
             tests/gate0/unit/test_macos_stage_b_receipt.py -q
```

Commit the lane candidate and memo.

---

### Task 5: Integrate network, lifecycle, and receipt/verifier lanes

- [ ] Verify each candidate changed only owned paths.
- [ ] Re-run each lane's exact focused tests independently.
- [ ] Request code review for each candidate.
- [ ] Apply review feedback only after `superpowers:receiving-code-review` evaluation.
- [ ] Integrate accepted lanes one at a time; after each integration run the union of focused tests.
- [ ] Freeze one integrated interface SHA before starting orchestration/repeatability work.

---

### Task 6: Add one deterministic signed-run controller and same-app repeatability

**Files:** orchestration/repeatability lane only.

**Interfaces:** The controller consumes one already-built/signed immutable `.app`, a config template, signing/bundle/entitlement metadata JSON files, and an output root. It starts the host sentinel, resolves dynamic loopback/proxy ports, runs the same signed app twice into fresh output directories, assembles two complete receipts, verifies each, and compares them.

- [ ] **Step 1: RED — sentinel parsing**

Start `scripts/stage-b-loopback-sentinel.py --duration 5`. Require the controller to parse a first line shaped like:

```json
{"listeners":{"loopback":18080,"proxy":18081}}
```

The actual ports are dynamic integers. After the app run, parse the sentinel final line and require zero accepted connections and zero received bytes for a passing loopback/proxy-denial candidate.

- [ ] **Step 2: RED — identical-app two-run sequence**

Use a fake executable file and fake complete receipts. Require the controller to hash the executable before run 1, run into `repeat-1`, re-hash the same file, run into `repeat-2`, and fail if the app digest differs. Require `compare_stage_b_receipts(first, second)` to decide invariant equality.

- [ ] **Step 3: Implement the controller CLI**

Create this exact CLI:

```text
python3 scripts/stage-b-signed-controller.py \
  --app /absolute/path/to/StageBSandboxRunner.app \
  --config-template /absolute/path/to/config-template.json \
  --output-root /absolute/path/to/output-root \
  --signing-metadata /absolute/path/to/signing.json \
  --bundle-metadata /absolute/path/to/bundle.json \
  --entitlements-metadata /absolute/path/to/entitlements.json
```

The script must reject non-absolute paths, must not build or sign the app, and must preserve the same app digest between both runs.

- [ ] **Step 4: Retain `run-stage-b-feasibility.sh` as a verifier wrapper**

Its supported forms remain:

```bash
scripts/run-stage-b-feasibility.sh "$RECEIPT_ONE"
scripts/run-stage-b-feasibility.sh "$RECEIPT_ONE" "$RECEIPT_TWO"
```

Do not hide build/sign/run behavior in the verifier wrapper.

- [ ] **Step 5: GREEN**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/integration/test_macos_stage_b_sandbox.py \
             tests/gate0/integration/test_macos_stage_b_repeatability.py -q
```

Commit the lane candidate and memo.

---

### Task 7: Execute the real signed evidence-closure experiment

- [ ] **Step 1: Fresh signing preflight**

Require exact identity SHA-1 `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7` plus a fresh harmless entitlement-free sign and strict verification. Do not mutate keychain state.

- [ ] **Step 2: Build and sign the Stage-B app once**

Use the existing build/sign wrapper and existing entitlement policy. Record app executable digest, bundle identifier, signature chain, team identifier, designated requirement, effective entitlements, and bundle manifest. Require App Sandbox true and network client/server/inherit absent.

- [ ] **Step 3: Define the repeat paths once**

```bash
RUN_ROOT=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure
RECEIPT_ONE="$RUN_ROOT/repeat-1/stage-b-receipt.json"
RECEIPT_TWO="$RUN_ROOT/repeat-2/stage-b-receipt.json"
mkdir -p "$RUN_ROOT/repeat-1" "$RUN_ROOT/repeat-2"
```

- [ ] **Step 4: Run the signed controller**

Invoke `stage-b-signed-controller.py` with the absolute signed app path and absolute metadata/config paths produced by the existing build/sign workflow. If any TCP route connects or the UDP probe transmits bytes, preserve evidence and return `NEEDS_WORK`; do not widen entitlements.

- [ ] **Step 5: Verify receipt 1**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  scripts/verify-stage-b-sandbox.py "$RECEIPT_ONE"
```

Require exit `0` for a PASS candidate.

- [ ] **Step 6: Verify receipt 2 and repeatability**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  scripts/verify-stage-b-sandbox.py "$RECEIPT_ONE" --repeat-receipt "$RECEIPT_TWO"
```

Require exit `0` and invariant equality.

- [ ] **Step 7: Reverify immutable inputs after repeat 2**

Re-hash the signed app main executable, Python interpreter, model weights, FFmpeg/ffprobe, and synthetic input. Require equality with pre-run values.

---

### Task 8: Full fresh regression and bounded review

- [ ] Run `cd macos/stage_b && swift test`.
- [ ] Run the focused Stage-B Python unit/integration suite covering contract, network, worker, receipt, signed sandbox, and repeatability.
- [ ] Run the full preserved Gate-0 regression under the historical environment.
- [ ] Run Python compileall, shell syntax checks, `git diff --check`, tracked-secret/prohibited-artifact/no-provider checks, strict codesign verification, entitlement/designated-requirement inspection, JSON schema validation, final Stage-B verifier, repeatability comparison, and preservation-ref verification.
- [ ] Freeze one review candidate SHA.
- [ ] Dispatch distinct reviewers for authority/scope, App Sandbox/security, runtime/science, and receipt/verifier closure.
- [ ] Apply at most one bounded behavior-changing remediation generation, using TDD, if justified.
- [ ] If code changes, rerun all fresh verification and freeze a new candidate.

---

### Task 9: Exact-SHA certification and closeout

- [ ] Freeze one exact substantive `CERTIFIED_CANDIDATE_SHA` only after all fresh verification passes.
- [ ] Dispatch three independent certifiers concurrently from exactly that SHA: authority/safety/preservation; App Sandbox/security/network/filesystem/lifecycle; runtime/science/repeatability/receipt/verifier.
- [ ] Each certifier records exact reviewed SHA and returns exactly `PASS`, `NEEDS_WORK`, or `BLOCKED`.
- [ ] Stage B may PASS only if all three PASS and every mandatory network/lifecycle/repeatability/receipt field is measured.
- [ ] Any forbidden network success, surviving owned child, repeatability mismatch, or final verifier failure returns `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`; do not weaken the contract.
- [ ] Create a documentation-only closeout after certification, distinguishing `CERTIFIED_CANDIDATE_SHA` from `CLOSEOUT_HEAD_SHA`.
- [ ] Push normally, fresh-fetch, verify remote durability and preservation refs, then STOP.

## Parallel Dependency Graph

```text
Task 1 preflight + ledger base
        |
        +--> Task 2 network lane --------+
        +--> Task 3 lifecycle lane ------+--> Task 5 integration
        +--> Task 4 receipt/verifier ----+           |
                                                    v
                                            Task 6 orchestration/repeat
                                                    |
                                                    v
                                            Task 7 real signed runs
                                                    |
                                                    v
                                            Task 8 review/regression
                                                    |
                                                    v
                                            Task 9 certification/closeout
```

Tasks 2, 3, and 4 are the initial independent candidate-writing lanes. Task 6 starts immediately after their interfaces integrate. Real network execution, repeat runs, final verification, and certification are serialized shared-state phases.

## Terminal Dispositions

Exactly one:

- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_PASS`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

PASS requires measured OS-boundary denial for all five network classes with zero successful application payload bytes, explicit lifecycle/no-orphan evidence, same-signed-app repeatability, schema-complete receipts, final verifier PASS, and three certifier PASS results. Missing mandatory evidence is never inferred.
