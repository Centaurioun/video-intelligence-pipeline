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

---

## Verified Starting Defects

The remediation is limited to these verified gaps:

1. `src/gate0/feasibility/macos_stage_b_network.py` implements the five fixed probes, but `macos_stage_b_worker.py` never calls them and therefore emits no network evidence.
2. `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift` implements bounded child ownership/termination, but `main.swift` calls `ChildLauncher.launch` directly and emits no lifecycle/no-orphan record.
3. The retained receipt is `stage-b-worker.v1`, not the schema-complete `stage-b-app-sandbox.v1` receipt expected by `macos_stage_b_contract.py` and `verify-stage-b-sandbox.py`.
4. The identical signed app was executed only once; no same-signed-app repeatability comparison exists.
5. The final verifier therefore cannot PASS, and all three certifiers correctly returned `NEEDS_WORK`.

Measured signing, App Sandbox identity, Stage-A runtime/model/tool execution, PTS/time-base, filesystem ALLOW/DENY, and immutable-input evidence must be reused after fresh identity verification rather than reimplemented.

---

## File Map and Exclusive Ownership

**Network evidence lane** owns only:
- Modify `src/gate0/feasibility/macos_stage_b_network.py`
- Modify `src/gate0/feasibility/macos_stage_b_worker.py`
- Modify `tests/gate0/unit/test_macos_stage_b_network.py`
- Modify `tests/gate0/unit/test_macos_stage_b_worker.py`

**Lifecycle lane** owns only:
- Modify `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
- Modify `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`
- Modify `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift`

**Receipt/verifier lane** owns only:
- Modify `src/gate0/feasibility/macos_stage_b_contract.py`
- Create `src/gate0/feasibility/macos_stage_b_receipt.py`
- Modify `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`
- Modify `scripts/verify-stage-b-sandbox.py`
- Modify `tests/gate0/unit/test_macos_stage_b_contract.py`
- Create `tests/gate0/unit/test_macos_stage_b_receipt.py`

**Orchestration/repeatability lane** owns only after the three interfaces above are integrated:
- Create `scripts/stage-b-signed-controller.py`
- Modify `scripts/run-stage-b-feasibility.sh`
- Modify `scripts/stage-b-loopback-sentinel.py` only if deterministic machine-readable output is required by a failing orchestration test
- Modify `tests/gate0/integration/test_macos_stage_b_sandbox.py`
- Create `tests/gate0/integration/test_macos_stage_b_repeatability.py`

**Controller-only evidence after real execution:**
- Create/update `docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/ledger.md`
- Create lane/reviewer/certifier memos under that run directory
- Create `docs/gate0/macos-stage-b-evidence-closure-receipt.md`
- Create `docs/audits/2026-09-13-macos-stage-b-evidence-closure-verification.md`

No two active writers may own the same file.

---

### Task 1: Preflight the continuation without changing evidence

**Files:** read-only.

**Interfaces:**
- Consumes: continuation closeout `5920844...`, signing diagnostic `68c0683...`, Stage-A certification, preservation refs.
- Produces: one frozen remediation base SHA and measured signing/runtime prerequisites.

- [ ] **Step 1: Fetch and create an isolated remediation worktree from the signed continuation closeout**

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

Require exact base `5920844bcb1a32c774c8d12ae9cc439821c1e80a` and clean status.

- [ ] **Step 2: Reverify signing identity and preservation refs**

```bash
security find-identity -v -p codesigning
security verify-cert -c /tmp/vip-stage-b-signing-cert.cer -p codeSign 2>/dev/null || true
git rev-parse origin/archive/linux-bwrap-pre-macos-pivot-20260913
git rev-parse origin/archive/macos-native-pivot-base-20260913
git rev-parse origin/implementation/macos-stage-a-20260913
git rev-parse origin/implementation/macos-stage-b-app-sandbox-feasibility-20260913
git rev-parse origin/diagnostic/stage-b-signing-identity-root-cause-20260913
```

The certificate-file command is informational only when a fresh exported public certificate file is already available; do not create/export private-key material. Require the exact repository SHAs from Global Constraints and exact identity SHA-1 from Global Constraints.

- [ ] **Step 3: Reverify certified Stage-A runtime/model/tool identities**

Use the preserved Stage-A venv and receipts. Require Python `3.14.7` arm64, dependency-lock digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`, model revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, FFmpeg/ffprobe `9.0.1` arm64, and `pip check` PASS.

- [ ] **Step 4: Freeze the remediation base and create the durable run ledger**

Run ID:

`run-20260913-macos-stage-b-evidence-closure`

Commit only the ledger skeleton before parallel candidate writers begin. Record predecessor `5920844...`, substantive predecessor `b9d92f6...`, Stage-A certification, signing diagnostic, preservation refs, exact child-model policy, and exclusive writer map.

---

### Task 2: Materialize the five existing network probes inside the sandboxed worker

**Files:**
- Modify `src/gate0/feasibility/macos_stage_b_network.py`
- Modify `src/gate0/feasibility/macos_stage_b_worker.py`
- Modify `tests/gate0/unit/test_macos_stage_b_network.py`
- Modify `tests/gate0/unit/test_macos_stage_b_worker.py`

**Interfaces:**
- Consumes: `run_network_probes(loopback_port, proxy_port, ...)` and runner config fields `loopback_port`, `proxy_port`.
- Produces: worker subreceipt field `network.probes` keyed by `remote_tcp`, `loopback_tcp`, `dns_udp`, `proxy_shaped`, `provider_shaped`, each carrying contract-ready `outcome`, `boundary`, `errno`, `attempted_bytes`, `transmitted_bytes`, and `connected`.

- [ ] **Step 1: Write RED tests for contract-ready probe records**

Add tests that require conversion semantics:

```python
assert record["boundary"] == "APP_SANDBOX"
assert record["outcome"] == "DENIED"
assert record["transmitted_bytes"] == 0
```

only when `os_denied is True`.

For timeout/refused/unreachable results require:

```python
assert record["boundary"] == "NOT_OBSERVED"
assert record["outcome"] == "NOT_OBSERVED"
```

For successful TCP connect require `connected is True`, `outcome == "ALLOWED"`, and zero application payload bytes.

For successful UDP `sendto`, require `outcome == "ALLOWED"` and the measured `transmitted_bytes > 0`.

Run:

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_network.py -q
```

Require RED before production edits.

- [ ] **Step 2: Implement one explicit conversion function**

Add:

```python
def materialize_network_evidence(results: tuple[dict[str, object], ...] | list[dict[str, object]]) -> dict[str, dict[str, object]]:
    ...
```

Rules:

- `os_denied=True` → `boundary="APP_SANDBOX"`, `outcome="DENIED"`.
- `connected=True` or `transmitted_bytes>0` → `boundary="APP_SANDBOX"`, `outcome="ALLOWED"`.
- ordinary timeout/refusal/unreachable/non-permission error → `boundary="NOT_OBSERVED"`, `outcome="NOT_OBSERVED"`.
- never turn ordinary network failure into sandbox evidence.
- preserve exact measured byte counts and errno.

- [ ] **Step 3: Write RED worker test proving the worker invokes the probe seam exactly once**

Patch `run_network_probes` with deterministic fake results and require the worker subreceipt to contain:

```python
receipt["network"]["probes"]["remote_tcp"]
receipt["network"]["probes"]["loopback_tcp"]
receipt["network"]["probes"]["dns_udp"]
receipt["network"]["probes"]["proxy_shaped"]
receipt["network"]["probes"]["provider_shaped"]
```

and reject proxy/provider environment variables using `environment_boundary_violations` before probes run.

- [ ] **Step 4: Wire probes into `run_worker`**

Before Stage-A model execution, fail closed if `environment_boundary_violations()` is non-empty. Run the fixed network probes with integer `loopback_port` and `proxy_port` from config. Materialize the contract-ready network mapping into the worker receipt.

Do not accept caller-supplied remote/provider hosts or payloads.

- [ ] **Step 5: GREEN and focused regression**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_network.py \
             tests/gate0/unit/test_macos_stage_b_worker.py -q
```

Commit the lane candidate and durable memo.

---

### Task 3: Put the real child launch through the existing lifecycle controller

**Files:**
- Modify `macos/stage_b/Sources/StageBSandboxRunner/Lifecycle.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/RunnerAttestation.swift`
- Modify `macos/stage_b/Sources/StageBSandboxRunner/main.swift`
- Modify `macos/stage_b/Tests/StageBSandboxRunnerTests/LifecycleTests.swift`
- Modify `macos/stage_b/Tests/StageBSandboxRunnerTests/ChildLauncherTests.swift`

**Interfaces:**
- Produces one real `ChildLifecycleRecord` for the Python worker launch.
- `ChildResult` gains `lifecycle: ChildLifecycleRecord`.
- `RunnerAttestation` serializes the same lifecycle record without recomputing or inferring it.

- [ ] **Step 1: RED — prove `ChildLauncher` currently bypasses lifecycle ownership**

Add a test that launches a short-lived synthetic child through `ChildLauncher` and requires `ChildResult.lifecycle.postCleanupAlive == false`, `terminationReason == .completed`, and a non-nil PID. The current `ChildResult` has no lifecycle field, so the test must fail to compile before production changes.

Run:

```bash
cd macos/stage_b
swift test --filter ChildLauncherTests
```

Require RED.

- [ ] **Step 2: Add a normal-completion lifecycle path**

Add to `ChildLifecycleController`:

```swift
public func waitForCompletion() throws -> ChildLifecycleRecord
```

It must:

- require one owned child;
- wait for normal termination;
- record the owned child PID and exit status;
- return `terminationReason = .completed`;
- return `graceful = true`, `forced = false`;
- record `postCleanupAlive = false`;
- clear only the owned child;
- not claim Linux parent-death semantics.

- [ ] **Step 3: Route `ChildLauncher.launch` through `ChildLifecycleController`**

Preserve the sanitized environment and stdout/stderr files. Extend the controller launch seam narrowly so the controller-owned `Process` receives the existing stdout/stderr handles. Install signal handlers before launch and remove them after completion. `ChildLauncher.launch` returns a `ChildResult` containing the resulting lifecycle record.

Do not maintain a parallel unmanaged `Process` path.

- [ ] **Step 4: Persist lifecycle in `RunnerAttestation`**

Add:

```swift
public let lifecycle: ChildLifecycleRecord
```

and populate it from `child.lifecycle`.

- [ ] **Step 5: GREEN and lifecycle regression**

```bash
cd macos/stage_b
swift test --filter LifecycleTests
swift test --filter ChildLauncherTests
swift test
```

Require the existing graceful/forced cleanup tests plus the new real-launch integration seam to pass.

Commit the lane candidate and memo.

---

### Task 4: Assemble a schema-complete Stage-B receipt and strengthen validation

**Files:**
- Modify `src/gate0/feasibility/macos_stage_b_contract.py`
- Create `src/gate0/feasibility/macos_stage_b_receipt.py`
- Modify `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`
- Modify `scripts/verify-stage-b-sandbox.py`
- Modify `tests/gate0/unit/test_macos_stage_b_contract.py`
- Create `tests/gate0/unit/test_macos_stage_b_receipt.py`

**Interfaces:**
- Produces:

```python
def assemble_stage_b_receipt(*, run_id: str, worker_receipt: Mapping[str, object], runner_attestation: Mapping[str, object], signing: Mapping[str, object], bundle: Mapping[str, object], entitlements: Mapping[str, object], prohibited_actions: Mapping[str, object], repeatability: Mapping[str, object]) -> dict[str, object]:
    ...
```

- The assembler copies measured runtime/model/FFmpeg/filesystem/network/child evidence from the existing worker/Stage-A subreceipts and lifecycle from the runner attestation. It must not synthesize missing security evidence.

- [ ] **Step 1: RED — schema-complete happy-path fixture**

Create one explicit complete fixture containing every field in `REQUIRED_FIELDS`. Require `validate_stage_b_receipt` and `verify_receipt` to PASS only when:

- signing status is `VALID` and identity/designated requirement are non-empty;
- bundle `app_sandbox` is true;
- network client/server/inherit are false;
- all five network probes are OS-boundary `DENIED`/`BLOCKED` with `transmitted_bytes == 0`;
- filesystem ALLOW/DENY fields are structured evidence, not strings;
- child inheritance boundary is `APP_SANDBOX`;
- lifecycle has an owned child PID, exit status `0`, `termination_reason="completed"`, and `post_cleanup_alive=false`;
- repeatability contains one stable same-signed-app profile object;
- prohibited actions explicitly record false/no-use for protected media, provider/cloud, MPS/CUDA, Issue #17, Gate promotion, model mutation/download, Network Extension/system filtering.

- [ ] **Step 2: RED — reject each missing/invalid closure class**

Add parameterized tests for:

- missing lifecycle;
- lifecycle `post_cleanup_alive=true`;
- missing child inheritance;
- network ordinary refusal represented as denial;
- any transmitted network bytes;
- repeatability profile missing app/signature identity;
- signing/bundle/entitlement identity missing;
- prohibited-action violation.

- [ ] **Step 3: Implement the assembler as evidence mapping only**

`assemble_stage_b_receipt` must fail on missing source evidence rather than inventing defaults. Required top-level values:

```python
"schema_version": "stage-b-app-sandbox.v1"
"backend_id": "macos_app_sandbox_v1"
"certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"
"scope": "SYNTHETIC_ONLY"
```

The final receipt must contain stable identity values, not transient output-root paths.

- [ ] **Step 4: Make repeatability comparison ignore only legitimate run-variant observations**

Extend `_VARIANT_KEYS` only for fields that are intentionally variable between identical runs, including:

```python
"pid"
"process_id"
"child_pid"
"wall_seconds"
"cleanup_duration_milliseconds"
"started_at"
"finished_at"
```

Do not exclude signing, entitlement, runtime, model, tool, filesystem, network outcome, vector digest, PTS/time-base, lifecycle termination reason, exit status, or immutable identity fields.

- [ ] **Step 5: Strengthen the JSON schema and verifier to match the Python contract**

The JSON schema must require structured objects for all security-critical fields. `verify-stage-b-sandbox.py` must additionally check child inheritance, lifecycle/no-orphan, prohibited actions, and the stable repeatability profile before returning PASS.

- [ ] **Step 6: GREEN**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_contract.py \
             tests/gate0/unit/test_macos_stage_b_receipt.py -q
```

Commit the lane candidate and memo.

---

### Task 5: Integrate the three lanes before orchestration work

**Files:** controller/ledger only.

- [ ] Verify every candidate changed only owned paths.
- [ ] Run each focused RED/GREEN command independently.
- [ ] Use `superpowers:requesting-code-review` for each candidate.
- [ ] Use `superpowers:receiving-code-review` before applying any finding.
- [ ] Integrate accepted network, lifecycle, and receipt/verifier candidates one at a time.
- [ ] After each integration run the union of focused tests.
- [ ] Freeze one integrated interface SHA before dispatching orchestration/repeatability work.

No orchestration lane may start against unintegrated interface assumptions.

---

### Task 6: Add one controller for host sentinel + same-signed-app two-run execution

**Files:**
- Create `scripts/stage-b-signed-controller.py`
- Modify `scripts/run-stage-b-feasibility.sh`
- Modify `scripts/stage-b-loopback-sentinel.py` only if required by the failing integration test
- Modify `tests/gate0/integration/test_macos_stage_b_sandbox.py`
- Create `tests/gate0/integration/test_macos_stage_b_repeatability.py`

**Interfaces:**
- The controller consumes one already-built/signed immutable `.app`, one config template, exact signing/bundle/entitlement identity metadata, and a run root.
- It starts the existing loopback/proxy sentinel, resolves its two dynamic ports, executes the same signed app twice with identical semantic config but fresh output subdirectories, assembles two complete receipts, runs the fail-closed verifier on each, compares them, and persists host sentinel evidence.

- [ ] **Step 1: RED — host sentinel orchestration test**

Use a subprocess fixture for `stage-b-loopback-sentinel.py`. Require the controller to parse the first JSON line:

```json
{"listeners":{"loopback":<int>,"proxy":<int>}}
```

pass those ports into the Stage-B config, wait for the sentinel's final JSON result, and require zero accepted connections/zero received bytes on a passing denial run.

- [ ] **Step 2: RED — same-signed-app test**

Use a fake immutable app path and two synthetic complete receipts. Require the controller to:

- verify the app executable digest before run 1;
- execute run 1 into `repeat-1/`;
- verify the same app digest again without rebuild/resign;
- execute run 2 into `repeat-2/`;
- call `compare_stage_b_receipts(first, second)`;
- fail closed on any invariant mismatch.

- [ ] **Step 3: Implement controller CLI**

Required CLI:

```text
stage-b-signed-controller.py \
  --app APP_PATH \
  --config-template CONFIG.json \
  --output-root OUTPUT_ROOT \
  --signing-metadata SIGNING.json \
  --bundle-metadata BUNDLE.json \
  --entitlements-metadata ENTITLEMENTS.json
```

The controller may resolve fresh dynamic sentinel ports and repeat output directories. It must not rebuild, re-sign, mutate, or replace the app between repeats.

- [ ] **Step 4: Make `run-stage-b-feasibility.sh` a verifier wrapper only**

Retain backward-compatible verification behavior:

```bash
scripts/run-stage-b-feasibility.sh RECEIPT.json REPEAT_RECEIPT.json
```

Do not hide build/sign/run behavior behind the verifier wrapper.

- [ ] **Step 5: GREEN**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/integration/test_macos_stage_b_sandbox.py \
             tests/gate0/integration/test_macos_stage_b_repeatability.py -q
```

Commit the lane candidate and memo.

---

### Task 7: Execute the real signed evidence-closure run

**Files:** external runtime evidence first; controller-owned docs only after results are known.

- [ ] **Step 1: Fresh signing preflight**

Require the exact identity SHA-1 `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7` and a fresh harmless entitlement-free sign/strict-verify probe. Do not mutate keychain state.

- [ ] **Step 2: Build/sign once**

Use the existing Stage-B build/sign wrapper and exact Stage-B entitlements. Record app main executable digest, bundle identifier, signature chain, team identifier, designated requirement, effective entitlements, and a complete bundle manifest.

Require:

- `com.apple.security.app-sandbox=true`;
- no network client entitlement;
- no network server entitlement;
- no inherit entitlement.

- [ ] **Step 3: Start the host sentinel and run the first signed execution**

Use only the fixed harmless network probes. If any forbidden TCP connect succeeds or any UDP payload is transmitted, preserve evidence, stop subsequent risky probes as implemented, and classify the run `NEEDS_WORK`; do not add entitlements.

- [ ] **Step 4: Require complete receipt 1 to verify**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  scripts/verify-stage-b-sandbox.py <repeat-1-receipt.json>
```

The command must exit `0` before repeat 2 can be considered a PASS candidate. A genuine measured security failure may return `NEEDS_WORK`; missing evidence is not silently tolerated.

- [ ] **Step 5: Execute the same immutable signed app a second time**

Do not rebuild or re-sign. Use a fresh output subdirectory and fresh host sentinel. Re-hash the app before run 2 and require equality with run 1.

- [ ] **Step 6: Verify both receipts and repeatability**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  scripts/verify-stage-b-sandbox.py <repeat-1-receipt.json> \
  --repeat-receipt <repeat-2-receipt.json>
```

Require exit `0` and identity equality.

- [ ] **Step 7: Reverify immutable inputs after run 2**

Re-hash the signed app, Python interpreter, frozen model weights, FFmpeg/ffprobe, and synthetic input. Require equality with pre-run identities.

---

### Task 8: Full fresh regression and review wave

- [ ] Run Swift tests:

```bash
cd macos/stage_b && swift test
```

- [ ] Run focused Stage-B Python tests:

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0/unit/test_macos_stage_b_contract.py \
             tests/gate0/unit/test_macos_stage_b_network.py \
             tests/gate0/unit/test_macos_stage_b_worker.py \
             tests/gate0/unit/test_macos_stage_b_receipt.py \
             tests/gate0/integration/test_macos_stage_b_sandbox.py \
             tests/gate0/integration/test_macos_stage_b_repeatability.py -q
```

- [ ] Run the full preserved Gate-0 regression under the historical environment.
- [ ] Run Python compileall, shell syntax checks, `git diff --check`, tracked-secret/prohibited-artifact/no-provider checks, strict codesign verification, entitlement/designated-requirement inspection, schema validation, final Stage-B verifier, repeatability comparison, and preservation-ref verification.
- [ ] Freeze one review candidate SHA.
- [ ] Dispatch distinct review lanes for authority/scope, App Sandbox/security, runtime/science, and receipt/verifier closure.
- [ ] Apply at most one bounded behavior-changing remediation generation, using TDD, if justified.
- [ ] Rerun all fresh verification after remediation and freeze a new candidate if code changed.

---

### Task 9: Final exact-SHA certification and closeout

- [ ] Freeze one exact substantive `CERTIFIED_CANDIDATE_SHA` only after all fresh verification passes.
- [ ] Dispatch three independent certifiers concurrently from exactly that SHA:
  - authority/safety/preservation;
  - App Sandbox/security/network/filesystem/lifecycle;
  - runtime/science/repeatability/receipt/verifier.
- [ ] Each certifier must record exact reviewed SHA and return exactly `PASS`, `NEEDS_WORK`, or `BLOCKED`.
- [ ] Stage B may PASS only if all three PASS and every mandatory network/lifecycle/repeatability/receipt field is measured.
- [ ] If any forbidden network route succeeds, lifecycle leaves an owned child alive, repeatability differs, or final verifier fails, return `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK` rather than weakening the contract.
- [ ] Create documentation-only closeout after certification, distinguish `CERTIFIED_CANDIDATE_SHA` from `CLOSEOUT_HEAD_SHA`, push normally, fresh-fetch, and verify remote durability.
- [ ] STOP. Do not begin protected/scored Gate-0, Issue #17, MPS, Gate promotion, or Stage C.

---

## Parallel Dependency Graph

```text
Task 1 preflight + ledger base
        |
        +--> Task 2 network lane --------+
        +--> Task 3 lifecycle lane ------+--> Task 5 controller integration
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

Tasks 2, 3, and 4 are the only initial parallel candidate-writing lanes. Task 6 begins immediately after their interfaces are integrated; do not wait on unrelated documentation work. Real network execution, signed repeats, final verifier, and certification are serialized shared-state phases.

## Terminal Dispositions

Exactly one:

- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_PASS`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`
- `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

PASS requires measured OS-boundary denial for all five network classes with zero successful application payload bytes, explicit lifecycle/no-orphan evidence, same-signed-app repeatability, schema-complete receipts, final verifier PASS, and three certifier PASS results. Missing mandatory evidence is never inferred.
