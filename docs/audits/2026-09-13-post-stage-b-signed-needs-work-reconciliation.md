# Post-Stage-B Signed Continuation NEEDS_WORK — Independent Reconciliation

**Date:** 2026-09-13  
**Role:** independent reconciliation of the signed Stage-B App Sandbox continuation  
**Canonical main observed before reconciliation:** `e9914e06b9175e06e183b45b95ccb19ed4dff2c5`  
**Signed continuation branch:** `implementation/macos-stage-b-signed-continuation-20260913@5920844bcb1a32c774c8d12ae9cc439821c1e80a`

## 1. Verified terminal state

Fresh GitHub verification confirms the continuation branch is remotely durable at `5920844bcb1a32c774c8d12ae9cc439821c1e80a` and the terminal disposition is:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

The substantive SHA reviewed by all three certifier lanes is:

`b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`

The closeout commit `5920844...` is documentation-only and records the certification-wave outcome.

No Stage-B `CERTIFIED_CANDIDATE_SHA` exists.

## 2. Measured positive evidence

The signed continuation materially advances Stage-B feasibility evidence beyond the earlier signing blocker:

- the exact Apple Development identity is usable;
- a real arm64 Stage-B `.app` was signed and passed strict/deep codesign verification;
- effective entitlements include `com.apple.security.app-sandbox=true` and omit network client/server and inherit entitlements;
- a real signed synthetic run exited `0`;
- the inherited Python child executed inside the App Sandbox boundary;
- CPython `3.14.7` arm64, the frozen dependency-lock identity, frozen SigLIP model/revision/weights identity, CPU-only 768-dimensional finite/non-zero representations, FFmpeg/ffprobe `9.0.1`, source-native time base `1/1000`, and PTS `[0, 200, 400, 600]` were re-observed;
- immutable Python/model/tool/synthetic identities remained unchanged before/after;
- declared source/model/synthetic/runtime/tool reads and output read/write succeeded;
- repository write, model-root write, synthetic-root write, and a deliberately non-entitled Desktop read were denied by the OS with `errno=1`.

These are measured Stage-B subclaims. They are not sufficient for Stage-B PASS.

## 3. Independently verified certifier findings

All three certifier memos reviewed exactly `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3` and returned `NEEDS_WORK`.

The findings are technically supported by the current code and receipt surfaces:

1. `src/gate0/feasibility/macos_stage_b_network.py` already implements the five fixed denial probes, but `macos_stage_b_worker.py` does not invoke them or materialize their records into the worker receipt.
2. `Lifecycle.swift` implements bounded child ownership/termination evidence, but `main.swift` currently calls `ChildLauncher.launch` directly; the lifecycle controller is therefore not the measured launch path and no lifecycle/no-orphan record is emitted.
3. Only one signed Stage-B app execution was retained. No second run of the identical signed app and no receipt comparison were produced.
4. The retained `stage-b-worker.v1` subreceipt is not the schema-complete `stage-b-app-sandbox.v1` receipt expected by `macos_stage_b_contract.py` and `verify-stage-b-sandbox.py`.
5. The fail-closed verifier consequently reports required top-level signing/bundle/runtime/model/FFmpeg/network/lifecycle/repeatability/policy closure fields as missing.

The correct classification is therefore `NEEDS_WORK`, not `BLOCKED`: external signing authority is now available, the signed sandboxed runtime works for measured subclaims, and the remaining gaps are bounded implementation/evidence closure work.

## 4. Current evidence boundary

Still `NOT_OBSERVED` at the required Stage-B receipt/certification level:

- remote TCP App-Sandbox denial;
- loopback TCP App-Sandbox denial;
- DNS/UDP App-Sandbox denial;
- proxy-shaped App-Sandbox denial;
- provider-shaped App-Sandbox denial;
- successful application-payload-byte accounting for all required probes;
- explicit lifecycle/no-orphan receipt;
- same-signed-app two-run repeatability;
- schema-complete Stage-B receipt;
- final Stage-B verifier PASS;
- final three-certifier PASS.

Do not infer these from absent network entitlements or from source-side probe implementations.

## 5. Narrow next action

Do not reopen the approved architecture and do not regenerate the signed Stage-B runner.

The next task is a bounded evidence-closure remediation based on `implementation/macos-stage-b-signed-continuation-20260913@5920844...`:

1. wire the existing five network probes into the sandboxed worker and map only genuine OS-boundary denials to the Stage-B contract;
2. route the real child launch through the existing lifecycle controller and persist explicit no-orphan evidence;
3. assemble the runner attestation, worker subreceipt, signing/bundle identity, runtime/model/FFmpeg/filesystem/network/lifecycle evidence into one schema-complete `stage-b-app-sandbox.v1` receipt;
4. build/sign once and execute that identical signed app twice using fresh output roots;
5. compare the two complete receipts using the existing repeatability contract;
6. run the final verifier and regressions;
7. freeze one new substantive candidate and run three independent certifiers on exactly that SHA;
8. return one new Stage-B terminal disposition and stop.

No entitlement widening is authorized merely to obtain PASS. Any forbidden network success is evidence for `NEEDS_WORK`.

## 6. Project state

Stage A remains:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`

Gate-0 maturity remains:

`M3_SYNTHETIC_READY`

Issue #17 remains:

`INACTIVE`

No Gate promotion occurred.

Linux/bwrap remains frozen dormant.

Protected/archive media, held-out/scored Gate-0, MPS/CUDA, provider/cloud inference, Stage C, Network Extension/system filtering, model mutation/download, and destructive Git operations remain outside this remediation scope.

## 7. Independent disposition

`STAGE_B_SIGNED_RUNTIME_AND_FILESYSTEM_SUBCLAIMS_MEASURED_EVIDENCE_CLOSURE_NEEDS_WORK`

The current Stage-B result is a bounded implementation/evidence-completeness state, not a negative native-macOS/App-Sandbox feasibility conclusion and not Gate-0 retrieval-quality evidence.
