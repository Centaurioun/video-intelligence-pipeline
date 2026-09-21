# Lane cert-c — whole-branch certification (review only)

## Identity and scope

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=cert-c
branch=agent/run-20260921-local-semantic-pilot-implementation/cert-c
base_sha=08fbc67a0b32a1d6841b70809b904f0395948836
head_sha_before_memo=08fbc67a0b32a1d6841b70809b904f0395948836
effective_model_reasoning=VERIFIED EFFECTIVE gpt-5.6-luna/medium
write_mode=REVIEW_ONLY
allowed_write_path=docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/cert-c.md
```

Reviewed `docs/INDEX.md`, the Gate-0 implementation/specification handoff,
the implementation receipt and run ledger, FVS coordinator/CLI/local-semantic,
authorization/report seams, persistent-index lifecycle/CLI, and the FVS,
Gate-0, and Gate-3 tests. No production, fixture, schema, or test files were
modified.

## Checks

- `python3 -m compileall -q src experiments/persistent_local_index tests/vip_fvs tests/gate3/test_fvs_synthetic.py`: PASS (exit 0).
- The available Python environments on this lane do not include the required NumPy/Pillow runtime. The attempted focused pytest collection therefore stopped at import with `ModuleNotFoundError: numpy` (and the Gate-0 environment also lacks NumPy). This is an environment limitation; the receipt's previously recorded green suite results were not independently reproduced here.
- No model, real media, provider, network, or archive execution was performed.

## Findings

### C1 — VFR local-pass path does not include Gate-3 module-execution health (P1, remediation required)

In `src/vip_fvs/coordinator.py:238-270`, module subprocess outcomes are
persisted and passed to `build_receipt`, but the run manifest hard-codes
`"failures": []`. More importantly, `local_temporal_pass` at lines 295-297
checks only scenario, verifier, technical QC, and a shallow manifest identity
check; it does not require `module_totals["modules_passed"] ==
module_totals["modules_executed"]`, an empty module-execution error set, or
`gate3_receipt["m3_would_be_claimable"]`. Consequently, a failed Gate-3
synthetic module can leave a VFR run with `all_checks_passed=True` and
`receipt_status=PASS` while the embedded authoritative receipt is blocked.
The CFR branch is protected by `m3_would_be_claimable`, but the VFR exception
creates a report-truthfulness gap. Fix by making the VFR local-temporal pass
condition explicitly require the persisted module evidence to be healthy (or
by propagating the authoritative Gate-3 blocker into the local status), and
add an adversarial test that forces a module subprocess failure.

### C2 — Fresh-process readback label is narrower than its name (P2)

The returned `fresh_process_readback_ok` at `coordinator.py:315` is computed by
in-process `json.loads(receipt_path.read_text())`, not a fresh interpreter.
There is a separate test that performs subprocess readback, but the public
summary field can overstate what it verified if consumed outside that test.
Rename the field to reflect persisted readback or perform an actual bounded
fresh-process check before setting it. This is a truthfulness/documentation
issue, not a current export-enablement path.

### C3 — Real-mode CLI is intentionally authorization-gated and not a runnable
local-model path at this receipt (P2 / scope note)

`vip_fvs.cli` exposes only `--fake-embedder`; omitting it enters the
authorization path, but the CLI cannot supply a model contract, authorization
artifact, or checked local runtime. This correctly prevents accidental model or
network execution under the current synthetic-only scope, and the receipt makes
real-media/model execution `NOT_OBSERVED`. It should not be described as a
working real local-model CLI until a separately authorized pilot adds explicit
inputs and service wiring. No change is recommended within this bounded task.

## Boundary and lifecycle verdict

Source preservation, semantic-vs-source-PTS separation, explicit fake mode,
export-ineligible rendering, local-only/non-claim language, authorization
fail-closed checks, persistent-index staging cleanup/atomic publication, and
Gate-0/Gate-3 artifact-boundary intent are visible in the reviewed code. The
one load-bearing certification blocker is C1: VFR can report local success
without requiring Gate-3 module execution to have passed. Therefore this lane
verdict is **CERT-C NEEDS WORK (C1)**; C2/C3 are non-blocking hardening/scope
notes. No production edits were made in this lane.

candidate_files_changed=NONE (memo only)
