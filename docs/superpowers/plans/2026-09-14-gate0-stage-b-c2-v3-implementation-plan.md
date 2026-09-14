# Gate-0 Stage-B C² **v3** Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Package 1+ architecture — the `stage-b-app-sandbox.v3` / `stage-b-worker.v3` envelope — so that a future, *separately authorized* live Stage-B C² signed-App-Sandbox hostname/resolver-shaped run can produce admissible evidence and be certified, without weakening any existing security or evidence predicate.

**Architecture:** Two layers are separated per the governing specification: **version-local evaluation** stays frozen and historical (v1 and v2 evaluators, fixtures and version-local outcomes are not rewritten), while **current certification eligibility** is a new layer in which only a v3 envelope may produce a certification PASS. The v3 envelope is built by (a) a bounded Swift `RunnerConfig.execution_mode` (Mode A) with a rebuild and re-sign under an unchanged entitlement policy, (b) verifier-side enforcement of the retained v1 security envelope (C4, typed filesystem/C16, lifecycle, prohibited actions) that the v2 verifier dropped, (c) verifier-derived environment closure replacing a producer `SATISFIED` string, (d) an executed-source identity plus a distinct verifier-source identity, and (e) Stage-A provenance discrimination.

**Tech Stack:** CPython 3.11.9 (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`), pytest 8.3.3 with `PYTHONPATH=src`, Swift 6.3.3 / SwiftPM (`macos/stage_b`), `codesign`/`security`, macOS unified log, JSON/plist, and the repository's own canonical-JSON and digest helpers. No new third-party dependency.

**Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — **revision 6, FINAL-OWNER-APPROVED**, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7` (post-approval metadata blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`).
**Package 1+ design:** `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review-revision-2.md`, blob `58f2650ff7a8f33f3746eedd473516b402ead3b9`.
**Historical plan (DO NOT REWRITE):** `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` — revision 2 remains authoritative for the work it actually governed.
**Shared contracts (DO NOT MODIFY):** `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`. Ruling `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` is maintained.

---

## Global Constraints

These apply to **every** task. A task that violates one is not complete.

1. **No live execution.** No live signed probe, no hostname resolution against the synthetic target, no probe-entrypoint execution outside fixtures, no provider/cloud transport, no provider credentials. The plan ends at a **pre-live certified candidate** and a STOP.
2. **No entitlement or signing-policy widening.** `network.client` and `network.server` must remain absent. The rendered entitlement policy must be **byte-identical** before and after the Swift change; only the app/executable digest changes. Designated-requirement form and bundle identifier are unchanged.
3. **Historical preservation.** v1 and v2 evaluators, constants, schema `$id`s and fixtures are frozen. Never rewrite, upgrade, relabel or delete a historical receipt or fixture. `tests/gate0/fixtures/stage-b-v2/v1_receipt.json` and `v2_pass_candidate.json` keep their bytes.
4. **Protected symbols.** `DENIAL_ERRNOS`, `_is_sandbox_denial` (AST digest `a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6`), the eight-key `PROHIBITED` tuple and `return 20` in `scripts/verify-stage-b-sandbox.py` remain unchanged unless the governing spec explicitly requires otherwise (it does not).
5. **No producer-authored security truth.** No producer-authored DERIVED field may satisfy a predicate. Specifically: producer `filesystem` boundary/outcome, producer `child_inheritance.observed`/`boundary`, producer `environment_sanitation_state`, and an assembler-synthesized `no_orphaned_children` must not exist in v3.
6. **Never test a prohibition by performing it.** No protected, archive, scored or held-out media access, ever — not even to "prove" non-access.
7. **Provider neutrality.** No provider identity is claimed or implied; the target is the existing provider-neutral synthetic literal.
8. **TDD.** Every behaviour change starts with a failing oracle whose RED output is recorded before implementation.
9. **Environment.** Run tests as `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest <paths> -q`. The full suite baseline at plan time is **794 passed, 2 deselected**.
10. **One Gate-0 candidate writer at a time** unless file ownership is provably disjoint (§Dependency Graph).
11. **No broad refactors** unrelated to v3. A bounded split of an oversized file is permitted only where a task below justifies it.
12. **No TODO/TBD/placeholders** in committed code.

---

## File and Interface Map

Each surface gets one responsibility. Existing paths are as in the repository at the approved HEAD.

| # | Path | Responsibility | Action |
|---|---|---|---|
| S1 | `src/gate0/feasibility/macos_stage_b_contract.py` | v3 constants (`STAGE_B_SCHEMA_VERSION_V3`, `WORKER_SCHEMA_VERSION_V3`), v3 required-field sets, v3 forbidden-derived set, closed key sets (entitlements, environment, prohibited actions, filesystem ops), `validate_stage_b_v3_receipt`, `compare_stage_b_v3_receipts`. Historical v1/v2 symbols untouched. | Modify |
| S2 | `src/gate0/feasibility/macos_stage_b_v3_schema.py` | **New.** The declarative v3 envelope description and the version-local/current-certification dispatch table used by both the contract and the CLI. Keeps versioning policy out of the already-large contract module. | Create |
| S3 | `src/gate0/feasibility/macos_stage_b_verdict.py` | v3 ordered walk, the structural/precondition/scientific bands, the independent terminal sweep, new stable failure codes. Historical v2 engine behaviour untouched. | Modify |
| S4 | `src/gate0/feasibility/macos_stage_b_v3_predicates.py` | **New.** The individual v3 predicates: worker integrity, C4 lineage, C16 filesystem, lifecycle closure, prohibited-action closure, environment closure, Stage-A provenance, source-identity binding. Keeps the verdict module from growing unmanageably. | Create |
| S5 | `src/gate0/feasibility/macos_stage_b_worker.py` | `execution_mode` consumption, network-only path that does not require `run_stage_a`, pre-attempt `denied_stage`, typed filesystem operation collection with `deny_root_read`, environment primitive snapshot, `execution_source_identity` before/after, guarded `probe_ffprobe`. | Modify |
| S6 | `src/gate0/feasibility/macos_stage_b_receipt.py` | `assemble_stage_b_v3_receipt`; embedding the runner attestation; deletion of the `no_orphaned_children` synthesis; Stage-A provenance surface. v2 assembler untouched. | Modify |
| S7 | `src/gate0/feasibility/macos_stage_b_source_identity.py` | **New.** Governed-module manifest, canonical aggregate digest, scoped Git state, interpreter identity, stale-bytecode and unexpected-module detection; used by the worker (before/after) and by the verifier (`verification_source_identity`). | Create |
| S8 | `src/gate0/feasibility/macos_stage_b_network.py` | Probe plan and environment boundary scan; re-export the contract-owned rule sets. `DENIAL_ERRNOS` and `_is_sandbox_denial` **unchanged**. | Modify (minimal) |
| S9 | `src/gate0/feasibility/macos_stage_b_target_safety.py` | Accept the v3 receipt schema version in `configuration_binding`; keep v2 acceptance so historical artifacts still evaluate version-locally. | Modify |
| S10 | `scripts/verify-stage-b-sandbox.py` | Version-local evaluation for v1/v2 (frozen) + the **current certification dispatcher**; `HISTORICAL_V2_NON_PROMOTING`; explicit v3 disposition and exit semantics; no legacy exit-0 promotion. | Modify |
| S11 | `scripts/stage-b-signed-controller.py` | v3 assembly, Mode-A plumbing, per-attempt evidence capture, tracked run-evidence package writer, repeatability projection for v3. | Modify |
| S12 | `scripts/target-safety-validate.py` | Emit v3-bound artifacts; record execution mode, source identity and new app digest in the binding. | Modify |
| S13 | `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift` | `execution_mode` field, closed enum, required decode, validation, new error case; pass the cleaned environment unchanged. | Modify |
| S14 | `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift` | Swift tests for the mode field. | Modify |
| S15 | `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` | Declarative v3 schema. v2 schema file untouched. | Create |
| S16 | `tests/gate0/conftest.py` | `make_v3_receipt` and v3 fixture factories; existing v2 factories untouched. | Modify |
| S17 | `tests/gate0/unit/test_macos_stage_b_v3_*.py` | Unit oracles per predicate family. | Create |
| S18 | `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py` | Integration oracles, signed-run nodes deselected behind `--run-signed-app`. | Create |
| S19 | `tests/gate0/fixtures/stage-b-v3/` | New v3 fixtures: `v3_pass_candidate.json`, environment/lineage/filesystem/lifecycle samples. v1/v2 fixtures untouched. | Create |
| S20 | `docs/gate0/runs/<run_id>/` | Tracked run-evidence package (config, app digest, source identity, artifact references). Created at pre-live freeze time only. | Create |
| S21 | `docs/gate0/macos-stage-b-c2-v3-receipt.md` | Retained-capture plan and pre-live candidate record. No live PASS claimed. | Create |

---

## Dependency Graph and Parallel Groups

```
1 (v3 constants/schema) ─┬─ 2 (contract validator) ─┬─ 5 (worker v3) ─┬─ 8 (worker/outer integrity)
                          │                          │                 ├─ 9 (C4 lineage)
3 (Swift Mode A) ─────────┤                          │                 ├─ 10 (filesystem/C16)
                          │                          │                 ├─ 11 (lifecycle)
4 (source identity) ──────┘                          │                 ├─ 12 (prohibited actions)
                                                     │                 ├─ 13 (environment)
                                                     │                 └─ 14 (Stage-A provenance)
6 (dispatcher / historical wrappers) ────────────────┴─ 15 (v3 verdict, precedence, terminal sweep)
                                                                            │
                                                          16 (v3 target-safety + run evidence)
                                                                            │
                                                          17 (repeatability) ─ 18 (falsifier catalogue)
                                                                            │
                                                          19 (legacy regression) ─ 20 (pre-live certification frontier)
```

**Sequential spine:** 1 → 2 → 5 → 15 → 16 → 20. Everything else attaches to that spine.

**Independent read-only review lanes (no writer conflict):** Swift entitlement-policy audit; historical v1/v2 byte-preservation audit; falsifier-to-RED mapping audit.

**Genuinely parallel writer groups** (disjoint paths): {3, 4} may proceed alongside {1, 2} because S13/S14 and S7 do not overlap S1/S2. Tasks 8–14 all touch `macos_stage_b_v3_predicates.py` (S4) and therefore share one writer; they may be developed as one ordered task per capability but **must not** be written concurrently with each other. Task 15 owns S3. Task 6 owns S10. Task 16 owns S12/S20. No two concurrent writers own the same path.

**Resource lease:** the Swift rebuild/re-sign (Task 3 step 6 and Task 20) is the only build/signing lease and is serialized.

---

### Task 1: v3 version constants, closed vocabulary tables, and schema

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_v3_schema.py`
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py` (add v3 constants only)
- Create: `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_versioning.py`

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V3, WORKER_SCHEMA_VERSION_V3, STAGE_B_SCHEMA_VERSION_V2,
)
from gate0.feasibility.macos_stage_b_v3_schema import (
    CURRENT_CERTIFICATION_VERSION, EXECUTION_MODES, ENVIRONMENT_ALLOWLIST_V3,
)

def test_v3_discriminators_are_exact_and_distinct():
    assert STAGE_B_SCHEMA_VERSION_V3 == "stage-b-app-sandbox.v3"
    assert WORKER_SCHEMA_VERSION_V3 == "stage-b-worker.v3"
    assert STAGE_B_SCHEMA_VERSION_V3 != STAGE_B_SCHEMA_VERSION_V2

def test_current_certification_version_is_explicitly_v3():
    assert CURRENT_CERTIFICATION_VERSION == STAGE_B_SCHEMA_VERSION_V3

def test_execution_mode_vocabulary_is_closed():
    assert EXECUTION_MODES == frozenset(
        {"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})

def test_environment_allowlist_matches_the_signed_launcher_surface():
    from gate0.feasibility.macos_stage_b_network import ALLOWED_ENVIRONMENT_KEYS_V2
    assert ENVIRONMENT_ALLOWLIST_V3 == ALLOWED_ENVIRONMENT_KEYS_V2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_versioning.py -q`
Expected: FAIL — `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V3'`.

- [ ] **Step 3: Write minimal implementation**

In `macos_stage_b_contract.py`, beside the existing v1/v2 constants and without altering them:

```python
STAGE_B_SCHEMA_VERSION_V3 = "stage-b-app-sandbox.v3"
WORKER_SCHEMA_VERSION_V3 = "stage-b-worker.v3"
```

In the new `macos_stage_b_v3_schema.py`:

```python
"""v3 envelope vocabulary and certification dispatch policy.

Version-local evaluation (v1/v2/v3 each under their own rules) is separate from
current certification eligibility (v3 only).  This module holds only the closed
vocabulary tables; validation lives in macos_stage_b_contract.
"""
from __future__ import annotations
from types import MappingProxyType

CURRENT_CERTIFICATION_VERSION = "stage-b-app-sandbox.v3"

EXECUTION_MODES = frozenset({"STAGE_A_AND_STAGE_B", "STAGE_B_NETWORK_EVIDENCE_ONLY"})

# Historical/non-promoting dispositions returned by the CURRENT certification
# surface for a non-v3 input.  Subordinate version-local diagnostics may be
# attached, but never promote.
HISTORICAL_V1_NON_PROMOTING = "HISTORICAL_V1_NON_PROMOTING"
HISTORICAL_V2_NON_PROMOTING = "HISTORICAL_V2_NON_PROMOTING"
INVALID_VERSION = "INVALID_VERSION"

V3_ENTITLEMENT_FIELDS = frozenset({
    "app_sandbox", "network_client", "network_server", "inherit",
    "inventory_complete", "temporary_exceptions",
})
V3_ENVIRONMENT_FIELDS = frozenset({
    "observation_schema", "observed_at", "measurement_source", "allowlist_id",
    "prohibited_rule_set_id", "key_count", "keys", "values",
    "identity_value_digest", "prohibited_variables_observed", "scan_scope_keys",
    "run_id_observed", "pythonpath_entries",
})
V3_FILESYSTEM_OPERATION_FIELDS = frozenset({
    "operation_id", "operation", "process_identity", "os_permission_denied",
    "errno", "returncode", "raw_evidence_ref", "raw_evidence_digest",
})
C16_DENY_OPERATION = "deny_root_read"
V3_PROHIBITED_ACTIONS = (
    "protected_media", "provider_cloud", "mps_cuda", "issue17",
    "gate_promotion", "model_mutation", "network_extension", "system_filtering",
)
V3_LIFECYCLE_FIELDS = frozenset({
    "exit_status", "termination_reason", "post_cleanup_alive", "child_pid",
    "orphaned_child_pids", "census_method",
})
V3_STAGE_A_FORBIDDEN_WHEN_NOT_PERFORMED = frozenset({
    "status", "image", "text", "pts_oracle", "processor_digest",
    "preprocessing_digest", "resources",
})
V3_WORKER_REQUIRED_FIELDS = frozenset({
    "schema_version", "run_id", "status", "execution_mode",
    "immutable_identity_before", "immutable_identity_after",
    "child_inheritance", "network", "environment", "filesystem", "lifecycle",
    "execution_source_identity_before", "execution_source_identity_after",
    "stage_a",
})
```

`ENVIRONMENT_ALLOWLIST_V3` is re-exported from the contract-owned rule set that Task 13 introduces; for Task 1, export it as a re-export of `macos_stage_b_network.ALLOWED_ENVIRONMENT_KEYS_V2` (which Task 13 then moves into the contract).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_versioning.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Confirm historical constants untouched**

Run: `git diff -- src/gate0/feasibility/macos_stage_b_contract.py | grep -E "^-" | grep -v "^---"`
Expected: no deletions of `STAGE_B_SCHEMA_VERSION_V1/V2` or `WORKER_SCHEMA_VERSION_V1/V2`.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_v3_schema.py \
        src/gate0/feasibility/macos_stage_b_contract.py \
        schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json \
        tests/gate0/unit/test_macos_stage_b_v3_versioning.py
git commit -m "feat(stage-b): add v3 version constants, closed vocabulary and schema"
```

---

### Task 2: v3 receipt validator and structure

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_structure.py`

- [ ] **Step 1: Write the failing test**

```python
import pytest
from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v3_receipt

def test_v3_validator_rejects_a_v2_envelope():
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_v3_receipt({"schema_version": "stage-b-app-sandbox.v2"})

def test_v3_validator_requires_the_worker_required_surface(make_v3_receipt):
    r = make_v3_receipt()
    del r["worker_receipt"]["status"]
    with pytest.raises(ValueError, match="WORKER_REQUIRED_FIELD_MISSING:status"):
        validate_stage_b_v3_receipt(r)

def test_v3_validator_forbids_producer_environment_sanitation_state(make_v3_receipt):
    r = make_v3_receipt()
    r["environment_sanitation_state"] = "SATISFIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:receipt:environment_sanitation_state"):
        validate_stage_b_v3_receipt(r)

def test_v3_validator_forbids_producer_filesystem_outcome(make_v3_receipt):
    r = make_v3_receipt()
    r["filesystem"]["operations"][0]["outcome"] = "DENIED"
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD:filesystem:outcome"):
        validate_stage_b_v3_receipt(r)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py -q`
Expected: FAIL — `ImportError: cannot import name 'validate_stage_b_v3_receipt'`.

- [ ] **Step 3: Write minimal implementation**

In `macos_stage_b_contract.py`, add — leaving `validate_stage_b_v2_receipt` byte-identical:

```python
V3_FORBIDDEN_DERIVED_FIELDS = frozenset({
    # a producer may never author a security conclusion in v3
    "environment_sanitation_state", "c4_state", "boundary", "outcome",
    "closure_state", "prohibited_actions_closure", "observed_stage",
    "stage_fidelity", "verdict", "c12_pass_eligible", "target_safety_state",
})


def validate_stage_b_v3_receipt(r: Any) -> dict[str, Any]:
    """Structurally validate a v3 envelope.  Fails closed; never verdicts."""
    if not isinstance(r, Mapping):
        raise ValueError("INVALID_RECEIPT:NOT_OBJECT")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_SCHEMA_VERSION")
    _reject_derived_fields(r, "receipt")
    _require_v3_surface(r)
    worker = _require_mapping(r["worker_receipt"], "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")
    for field in sorted(V3_WORKER_REQUIRED_FIELDS):
        if field not in worker:
            raise ValueError(f"WORKER_REQUIRED_FIELD_MISSING:{field}")
    if worker.get("execution_mode") not in EXECUTION_MODES:
        raise ValueError(f"INVALID_EXECUTION_MODE:{worker.get('execution_mode')!r}")
    _validate_v3_environment(worker["environment"])
    _validate_v3_filesystem(r["filesystem"])
    _validate_v3_prohibited(r["prohibited_actions"])
    return dict(r)
```

with helpers in the same module: `_reject_derived_fields` extended to consult `V3_FORBIDDEN_DERIVED_FIELDS` when the receipt is v3 (v2 behaviour unchanged), `_require_v3_surface` checking the closed key sets from `macos_stage_b_v3_schema`, `_validate_v3_environment` (closed `V3_ENVIRONMENT_FIELDS`, `key_count == len(keys)`, `set(values) == set(keys)`), `_validate_v3_filesystem` (operations is a list of closed-field mappings; **no** `allow`/`deny` composite), and `_validate_v3_prohibited` (exactly the eight keys, all boolean).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_structure.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Regression slice**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py -q`
Expected: PASS — v2 validation and protected symbols unaffected.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py tests/gate0/unit/test_macos_stage_b_v3_structure.py
git commit -m "feat(stage-b): add the v3 receipt validator with producer-derived-field bans"
```

---

### Task 3: Mode A — `execution_mode` in the signed Swift runner

**Files:**
- Modify: `macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift`
- Modify: `macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift`
- Test: `tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py`

- [ ] **Step 1: Write the failing Swift test**

```swift
func testExecutionModeIsRequiredAndClosed() throws {
    XCTAssertThrowsError(try RunnerConfig.decode(jsonWithoutExecutionMode())) { error in
        XCTAssertEqual(error as? RunnerConfigError, .unknownField)
    }
    XCTAssertThrowsError(try RunnerConfig.decode(jsonWithExecutionMode("SOMETHING_ELSE"))) { error in
        XCTAssertEqual(error as? RunnerConfigError, .invalidExecutionMode)
    }
    let cfg = try RunnerConfig.decode(jsonWithExecutionMode("STAGE_B_NETWORK_EVIDENCE_ONLY"))
    XCTAssertEqual(cfg.executionMode, .stageBNetworkEvidenceOnly)
}
```

- [ ] **Step 2: Run the Swift test to verify it fails**

Run: `swift test --package-path macos/stage_b --filter RunnerConfigTests`
Expected: FAIL — `executionMode` does not exist.

- [ ] **Step 3: Write the minimal Swift implementation**

In `RunnerConfig.swift`, add to the coding-key set and the exact-set equality check (so an absent or extra key still throws), add the closed enum, and validate:

```swift
public enum ExecutionMode: String, Codable, CaseIterable {
    case stageAAndStageB = "STAGE_A_AND_STAGE_B"
    case stageBNetworkEvidenceOnly = "STAGE_B_NETWORK_EVIDENCE_ONLY"
}

// in CodingKeys: case executionMode = "execution_mode"
// in validate(): guard ExecutionMode(rawValue: executionModeRaw) != nil
//                else { throw RunnerConfigError.invalidExecutionMode }
```

`decode` must reject an absent `execution_mode` — there is **no default**. `sanitizedEnvironment` is unchanged.

- [ ] **Step 4: Write the failing contract-side test**

```python
from gate0.feasibility.macos_stage_b_v3_schema import EXECUTION_MODES

def test_swift_and_python_execution_mode_vocabularies_agree():
    swift = pathlib.Path("macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift").read_text()
    for raw in ('"STAGE_A_AND_STAGE_B"', '"STAGE_B_NETWORK_EVIDENCE_ONLY"'):
        assert raw in swift
    assert len(EXECUTION_MODES) == 2
```

- [ ] **Step 5: Run both suites to verify they pass**

Run: `swift test --package-path macos/stage_b --filter RunnerConfigTests`
Expected: PASS.
Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py -q`
Expected: PASS.

- [ ] **Step 6: Rebuild and re-sign, then verify the entitlement invariant**

```bash
swift build -c release --package-path macos/stage_b
STAGE_B_SIGN_IDENTITY="Apple Development: yiseri@gmail.com (67CW4SFWPM)" bash scripts/stage-b-build-app.sh
codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app > /tmp/v3-entitlements.plist 2>/dev/null
diff <(python3 -c "import plistlib,sys;print(sorted(plistlib.load(open('/tmp/v3-entitlements.plist','rb')).items()))") \
     <(python3 -c "import plistlib,sys;print(sorted(plistlib.load(open('.stage-b-build/StageBSandboxRunner.entitlements','rb')).items()))")
```
Expected: `codesign --verify --strict` succeeds; the entitlement diff is **empty** (byte-identical rendered policy, no `network.client`/`network.server`).

- [ ] **Step 7: Commit**

```bash
git add macos/stage_b/Sources/StageBSandboxRunner/RunnerConfig.swift \
        macos/stage_b/Tests/StageBSandboxRunnerTests/RunnerConfigTests.swift \
        tests/gate0/unit/test_stage_b_v3_execution_mode_contract.py
git commit -m "feat(stage-b): add explicit Mode-A execution_mode to the signed runner config"
```

---

### Task 4: Executed-source identity and verifier-source identity

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_source_identity.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_source_identity.py`

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_source_identity import (
    SANDBOX_SOURCE_SCOPE_V1, VERIFIER_SOURCE_SCOPE_V1,
    compute_source_identity, source_identity_digest,
)

def test_sandbox_scope_covers_the_materially_controlling_modules():
    for name in ("gate0.feasibility.macos_stage_b_worker",
                 "gate0.feasibility.macos_stage_b_network",
                 "gate0.feasibility.macos_stage_b_probe_entrypoint",
                 "gate0.feasibility.macos_stage_b_receipt"):
        assert name in SANDBOX_SOURCE_SCOPE_V1

def test_verifier_scope_is_disjoint_from_the_sandbox_scope():
    assert not (VERIFIER_SOURCE_SCOPE_V1 & SANDBOX_SOURCE_SCOPE_V1) - {
        "gate0.feasibility.macos_stage_b_contract",
        "gate0.identity", "gate0.canonical_json",
    }

def test_identity_digest_is_stable_and_content_sensitive(tmp_path):
    ident = compute_source_identity(scope=SANDBOX_SOURCE_SCOPE_V1)
    assert source_identity_digest(ident) == source_identity_digest(ident)
    tampered = dict(ident, modules=list(ident["modules"]))
    tampered["modules"][0] = dict(tampered["modules"][0], sha256="0" * 64)
    assert source_identity_digest(tampered) != source_identity_digest(ident)

def test_unexpected_governed_module_is_detected():
    ident = compute_source_identity(scope=frozenset({"gate0.feasibility.macos_stage_b_worker"}))
    assert ident["unexpected_modules"] == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```python
SANDBOX_SOURCE_SCOPE_V1 = frozenset({
    "gate0.feasibility.macos_stage_b_worker",
    "gate0.feasibility.macos_stage_b_network",
    "gate0.feasibility.macos_stage_b_probe_entrypoint",
    "gate0.feasibility.macos_stage_b_receipt",
    "gate0.feasibility.macos_stage_b_contract",
    "gate0.feasibility.macos_stage_a",
    "gate0.identity", "gate0.canonical_json",
})
VERIFIER_SOURCE_SCOPE_V1 = frozenset({
    "gate0.feasibility.macos_stage_b_verdict",
    "gate0.feasibility.macos_stage_b_v3_predicates",
    "gate0.feasibility.macos_stage_b_os_evidence",
    "gate0.feasibility.macos_stage_b_target_safety",
    "gate0.feasibility.macos_stage_b_contract",
    "gate0.identity", "gate0.canonical_json",
})
SOURCE_SCHEMA_V1 = "stage-b-execution-source.v1"


def compute_source_identity(*, scope, repo_root=None, observed=None):
    """Manifest the modules actually loaded, by their real paths."""
    import sys
    root = Path(repo_root or _repo_root()).resolve()
    modules, unexpected = [], []
    for name in sorted(scope):
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None) if mod is not None else None
        if not path:
            raise ValueError(f"SOURCE_MODULE_UNLOADED:{name}")
        p = Path(path).resolve()
        modules.append({"module": name,
                        "path": str(p.relative_to(root)),
                        "sha256": _sha256(p)})
    for name, mod in sorted(sys.modules.items()):
        if name.startswith("gate0.") and name not in scope:
            unexpected.append(name)
    return {
        "source_schema": SOURCE_SCHEMA_V1,
        "repo_root": str(root),
        "modules": modules,
        "unexpected_modules": unexpected,
        "pycache_present": _pycache_present(root, modules),
        "git_commit_sha": _git_rev(root),
        "git_dirty_in_scope": _git_dirty(root),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "sys_path": list(sys.path),
        "third_party_in_scope": False,
    }


def source_identity_digest(identity) -> str:
    payload = {"source_schema": identity["source_schema"], "modules": identity["modules"]}
    return "sha256:" + hashlib.sha256(canonical_bytes(payload)).hexdigest()
```

Fail closed: raise before emitting a partial identity if any scoped module is unloaded, a file is unreadable, `pycache_present` is true, or `unexpected_modules` is non-empty.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_source_identity.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_source_identity.py tests/gate0/unit/test_macos_stage_b_v3_source_identity.py
git commit -m "feat(stage-b): add executed-source and verifier-source identity"
```

---

### Task 5: Worker v3 — mode consumption, pre-attempt `denied_stage`, network-only path

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_worker.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_worker.py`

- [ ] **Step 1: Write the failing test**

```python
def test_network_only_mode_does_not_require_stage_a(tmp_path, worker_config):
    cfg = worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", model_root=None)
    receipt = run_worker(cfg)
    assert receipt["stage_a"]["execution_state"] == "NOT_PERFORMED"
    assert receipt["stage_a"]["current_run_observation"] is False
    assert "status" not in receipt["stage_a"]

def test_network_only_mode_forbids_stage_a_claims(tmp_path, worker_config):
    cfg = worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY")
    receipt = run_worker(cfg)
    for forbidden in V3_STAGE_A_FORBIDDEN_WHEN_NOT_PERFORMED:
        assert forbidden not in receipt["stage_a"]

def test_denied_stage_is_the_pre_attempt_declared_expectation(worker_config):
    receipt = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                                       asserted_stage="RESOLVER_SUPPORT"))
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["denied_stage"] == "RESOLVER_SUPPORT"

def test_not_observed_placeholder_row_keeps_fail_closed_default(worker_config):
    receipt = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY", spawn_fails=True))
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["denied_stage"] == "NOT_OBSERVED"

def test_all_five_rows_are_present(worker_config):
    receipt = run_worker(worker_config(mode="STAGE_B_NETWORK_EVIDENCE_ONLY"))
    assert set(receipt["network"]["probes"]) == {
        "remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "hostname_resolver_shaped"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py -q`
Expected: FAIL — `run_stage_a` is called unconditionally and `denied_stage` is the constant `NOT_OBSERVED`.

- [ ] **Step 3: Write the minimal implementation**

In `run_worker`:

```python
mode = cfg["execution_mode"]                     # required; no default
asserted_stage = cfg.get("asserted_stage", "RESOLVER_SUPPORT")   # DECLARED, pre-attempt

if mode == "STAGE_A_AND_STAGE_B":
    stage_a_block = _stage_a_performed(cfg)      # current-run linkage + receipt digest
    stage_a_receipt = _read_stage_a_receipt(cfg)
else:
    stage_a_block = {"execution_state": "NOT_PERFORMED",
                     "current_run_observation": False,
                     "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}
```

Replace both `"denied_stage": "NOT_OBSERVED"` literals: the **executed** row (`~:514`) uses `asserted_stage`; the **placeholder** row (`~:466`) keeps `"NOT_OBSERVED"` (fail-closed). Guard the `probe_ffprobe` allow branch (`~:335-353`) so it is never reached in network-only mode. Record `environment` and `execution_source_identity_before/after` (§Tasks 13 and 4).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_worker.py -q`
Expected: PASS (5 passed).

- [ ] **Step 5: Regression slice**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_worker.py -q`
Expected: PASS after the deliberate update of the one oracle that asserted the executed path wrote `NOT_OBSERVED`; spawn-failure oracles stay `NOT_OBSERVED`.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_v3_worker.py tests/gate0/unit/test_macos_stage_b_worker.py
git commit -m "feat(stage-b): make the worker v3 mode-aware with a pre-attempt declared stage"
```

---

### Task 6: Current certification dispatcher and historical non-promoting wrappers

**Files:**
- Modify: `scripts/verify-stage-b-sandbox.py`
- Test: `tests/gate0/integration/test_macos_stage_b_v3_dispatch.py`

- [ ] **Step 1: Write the failing test**

```python
def test_v2_receipt_at_the_v3_surface_is_historical_non_promoting(v2_fixture_path, cli):
    r = cli("--certification-surface", "v3", str(v2_fixture_path))
    payload = json.loads(r.stdout)
    assert payload["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert payload["promoting"] is False
    assert payload["historical_version_local_verdict"] in {"PASS", "NEEDS_WORK"}

def test_v1_receipt_at_the_v3_surface_is_historical_non_promoting(v1_fixture_path, cli):
    payload = json.loads(cli("--certification-surface", "v3", str(v1_fixture_path)).stdout)
    assert payload["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert payload["promoting"] is False

def test_legacy_v2_exit_zero_does_not_confer_certification(v2_fixture_path, cli):
    legacy = cli(str(v2_fixture_path))
    surfaced = cli("--certification-surface", "v3", str(v2_fixture_path))
    assert legacy.returncode in (0, 20)
    assert json.loads(surfaced.stdout)["promoting"] is False

def test_unknown_version_is_invalid(tmp_path, cli):
    p = tmp_path / "r.json"; p.write_text(json.dumps({"schema_version": "stage-b-app-sandbox.v9"}))
    r = cli("--certification-surface", "v3", str(p))
    assert r.returncode == 20
    assert "INVALID_VERSION" in r.stderr
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_dispatch.py -q`
Expected: FAIL — `--certification-surface` is not a recognized argument; no `HISTORICAL_V2_NON_PROMOTING` exists.

- [ ] **Step 3: Write the minimal implementation**

Add `--certification-surface {legacy,v3}` (default `legacy`). The **legacy** path keeps today's exact behaviour, including the frozen v2 `return 0 if verdict == "PASS" else 20`. The **v3** path dispatches on the exact `schema_version`:

```python
surface = args.certification_surface
version = first.get("schema_version")
if surface == "v3":
    if version == STAGE_B_SCHEMA_VERSION_V3:
        result = verify_v3_receipt(first, receipt_path=args.receipt, now=args.now)
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("verdict") == "PASS" else 20
    if version == STAGE_B_SCHEMA_VERSION_V2:
        local = verify_v2_receipt(first, receipt_path=args.receipt, now=args.now)
        print(json.dumps({"status": HISTORICAL_V2_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local.get("verdict")},
                         sort_keys=True))
        return 20
    if version == STAGE_B_SCHEMA_VERSION_V1:
        local = verify_receipt(first, synthetic_only=not args.allow_real)
        print(json.dumps({"status": HISTORICAL_V1_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local.get("status")},
                         sort_keys=True))
        return 20
    raise ValueError("INVALID_VERSION")
```

The historical wrapper **never** returns 0 and never returns a promoting status.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_dispatch.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Legacy regression**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration tests/gate0/unit/test_macos_stage_b_v2_versioning.py -q`
Expected: PASS — legacy v1/v2 behaviour unchanged.

- [ ] **Step 6: Commit**

```bash
git add scripts/verify-stage-b-sandbox.py tests/gate0/integration/test_macos_stage_b_v3_dispatch.py
git commit -m "feat(stage-b): separate version-local evaluation from v3 certification dispatch"
```

---

### Tasks 7–14: v3 predicates (one ordered sub-task per capability)

All seven tasks write `src/gate0/feasibility/macos_stage_b_v3_predicates.py` (S4) and therefore share a single writer. Each follows the same six-step shape as Tasks 1–6: failing oracle → RED → minimal implementation → GREEN → regression slice → commit. The required signatures, codes and behaviours are fixed below; the implementer supplies the bodies and the oracles.

Shared module contract (define once, in Task 7):

```python
SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"

def predicate_worker_integrity(receipt) -> tuple[str, str | None, str | None]: ...
def predicate_c4_lineage(receipt, *, captures) -> tuple[str, str | None, str | None]: ...
def predicate_lifecycle(receipt) -> tuple[str, str | None, str | None]: ...
def predicate_filesystem_c16(receipt) -> tuple[str, str | None, str | None]: ...
def predicate_prohibited_actions(receipt, *, authorization) -> tuple[str, str | None, str | None]: ...
def predicate_environment(receipt, *, ruleset) -> tuple[str, str | None, str | None]: ...
def predicate_stage_a_provenance(receipt) -> tuple[str, str | None, str | None]: ...
def predicate_source_identity(receipt, *, verifier_identity) -> tuple[str, str | None, str | None]: ...
```

| Task | Predicate | Required behaviour (from the governing spec) | Codes |
|---|---|---|---|
| 7 | `predicate_worker_integrity` | worker namespace == `stage-b-worker.v3`; `worker.run_id == receipt.run_id`; `status == "SUCCEEDED"` **veto only**; both identity maps **present**; maps equal (verifier-derived); all five rows bound outer↔worker (linkage + observation fields); filesystem primitives bound; required worker surface present | `WORKER_RUN_ID_MISMATCH`, `WORKER_RECEIPT_NOT_SUCCEEDED`, `MISSING_REQUIRED_FIELDS` (absence), `WORKER_IMMUTABLE_IDENTITY_CHANGED`, `NETWORK_ROW_BINDING_MISMATCH:<row>`, `FILESYSTEM_WORKER_BINDING_MISMATCH` |
| 8 | `predicate_c4_lineage` | derive `c4_state` and `boundary` from primitives: runner-attested worker PID, worker PID, probe parent PID, probe child PID, hostname `process_identity`, retained OS record for the probe child. Satisfying boundary `{APP_SANDBOX}`. **No producer string grants C4** | `C4_LINEAGE_MISMATCH`, `C4_BOUNDARY_EVIDENCE_ABSENT`, `C4_BOUNDARY_NOT_APP_SANDBOX` (terminal precondition), `C4_CONTRADICTS_ENTITLEMENT_INHERIT` |
| 9 | `predicate_lifecycle` | runner-attestation primitives + **real orphan census**; traceable to a retained attestation bound to `run_id`; PID bound to worker/child identity. Synthesis is deleted | `LIFECYCLE_EVIDENCE_MISSING`, `ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED`, `LIFECYCLE_EXIT_STATUS_NONZERO`, `LIFECYCLE_TERMINATION_NOT_COMPLETED`, `LIFECYCLE_ALIVE_AFTER_CLEANUP` (terminal), `LIFECYCLE_PROCESS_IDENTITY_MISMATCH`, `LIFECYCLE_ATTESTATION_UNBOUND` |
| 10 | `predicate_filesystem_c16` | typed operations; the `deny_root_read` entry is authoritative; `os_permission_denied` primitive; `errno ∈ {EPERM, EACCES}`; raw evidence retained and digest **recomputed**; boundary/outcome/closure derived. No `{allow, deny}` composite accepted | `FILESYSTEM_DENY_OPERATION_MISSING`, `FILESYSTEM_DENY_SUCCEEDED` (terminal), `FILESYSTEM_RAW_EVIDENCE_MISSING`, `FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH`, `FILESYSTEM_DENIAL_CLASS_MISMATCH`, `FILESYSTEM_DENIAL_OUTCOME_NOT_DENIED` |
| 11 | `predicate_prohibited_actions` | exactly eight boolean keys; bare declarations **veto-only**; any `true` terminal; decidable keys (incl. `model_mutation` ← identity pair) bound to evidence; the four without a runtime observable need a digest-verified **authorization reference**; `protected_media` derived from authorization/configuration/**path-set closure** — never a live read; `mps_cuda` mode-sensitive | `PROHIBITED_ACTIONS_EVIDENCE_MISSING`, `PROHIBITED_ACTION_NOT_CLOSED:<key>`, `PROHIBITED_ACTION_SECURITY_FAILURE` (terminal), `PROHIBITED_ACTION_CONTRADICTS_OBSERVED`, `PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED` |
| 12 | `predicate_environment` | allowlist **closure** on the measured key set; `scan_scope_keys == keys`; `run_id_observed == run_id`; runner-declared key set == measured key set; import-path shape. Producer `SATISFIED` is structurally rejected before this point | `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:<key>`, `ENVIRONMENT_EVIDENCE_NOT_OBSERVED` |
| 13 | `predicate_stage_a_provenance` | `execution_state` consistent with `execution_mode`; `NOT_PERFORMED` forbids every `V3_STAGE_A_FORBIDDEN_WHEN_NOT_PERFORMED` key; historical SHA is provenance only; `PERFORMED` requires current-run linkage + receipt digest | `STAGE_A_EXECUTION_STATE_INVALID`, `STAGE_A_FABRICATED_OBSERVATION:<key>`, `STAGE_A_CURRENT_RUN_LINKAGE_MISSING` |
| 14 | `predicate_source_identity` | `execution_source_identity_before == after`; manifest module set == verifier's own governed scope; per-module digest equals the verifier's recomputation; `git_dirty_in_scope` false; `unexpected_modules == []`; `pycache_present` false | `EXECUTION_SOURCE_IDENTITY_MISMATCH`, `EXECUTION_SOURCE_DIRTY`, `EXECUTION_SOURCE_UNEXPECTED_MODULE:<name>`, `EXECUTION_SOURCE_STALE_BYTECODE` |

Each task's regression slice must include `tests/gate0/unit/test_stage_b_protected_symbols.py`.

---

### Task 15: v3 verdict, precedence bands, and the independent terminal sweep

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_verdict.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_verdict.py`

- [ ] **Step 1: Write the failing test**

```python
from gate0.feasibility.macos_stage_b_verdict import V3_PREDICATE_ORDER, derive_stage_b_v3_verdict

def test_precedence_order_is_exactly_the_governed_order():
    assert V3_PREDICATE_ORDER == (
        "schema_version", "required_fields", "worker_namespace", "worker_integrity",
        "source_identity", "c4_lineage", "lifecycle", "C2_C3", "C5_C6_C7", "C8_C11",
        "C16", "C13", "C15", "C12", "prohibited_actions", "repeatability")

def test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope(make_v3_receipt):
    r = make_v3_receipt(); r["prohibited_actions"]["provider_cloud"] = True
    del r["signing"]                      # force a structural defect
    result = derive_stage_b_v3_verdict(r, os_evidence_captures={}, target_safety_artifact=None)
    assert result["terminal_security_failure"] is True
    assert result["failure_code"] == "PROHIBITED_ACTION_SECURITY_FAILURE"

def test_filesystem_deny_success_is_terminal(make_v3_receipt, denied_capture):
    r = make_v3_receipt()
    r["filesystem"]["operations"][0]["os_permission_denied"] = False
    result = derive_stage_b_v3_verdict(r, os_evidence_captures=denied_capture, target_safety_artifact=None)
    assert result["failure_code"] == "FILESYSTEM_DENY_SUCCEEDED"
    assert result["terminal_security_failure"] is True

def test_no_producer_authored_field_can_grant_a_pass(make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt()
    r["environment_sanitation_state"] = "SATISFIED"
    from gate0.feasibility.macos_stage_b_contract import validate_stage_b_v3_receipt
    with pytest.raises(ValueError, match="FORBIDDEN_DERIVED_FIELD"):
        validate_stage_b_v3_receipt(r)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q`
Expected: FAIL — `V3_PREDICATE_ORDER` and `derive_stage_b_v3_verdict` do not exist.

- [ ] **Step 3: Write the minimal implementation**

```python
V3_PREDICATE_ORDER = (
    "schema_version", "required_fields", "worker_namespace", "worker_integrity",
    "source_identity", "c4_lineage", "lifecycle",
    "C2_C3", "C5_C6_C7", "C8_C11", "C16", "C13", "C15", "C12",
    "prohibited_actions", "repeatability",
)
STRUCTURAL = frozenset({"schema_version", "required_fields", "worker_namespace",
                        "worker_integrity", "source_identity"})
PRECONDITION = frozenset({"c4_lineage", "lifecycle"})
TERMINAL_CODES = frozenset({
    "CONNECTED_TRUE_SECURITY_FAILURE", "TRANSMITTED_BYTES_SECURITY_FAILURE",
    "FILESYSTEM_DENY_SUCCEEDED", "PROHIBITED_ACTION_SECURITY_FAILURE",
    "PROHIBITED_ACTION_CONTRADICTS_OBSERVED", "LIFECYCLE_ALIVE_AFTER_CLEANUP",
    "C4_BOUNDARY_NOT_APP_SANDBOX",
})


def derive_stage_b_v3_verdict(receipt, *, os_evidence_captures, target_safety_artifact, now=None):
    """Ordered walk, then an INDEPENDENT terminal sweep that is never masked."""
    terminal = _terminal_sweep(receipt, os_evidence_captures)   # evaluated FIRST, always
    if terminal is not None:
        return terminal
    ...  # structural band -> would short-circuit to INVALID_RECEIPT (no verdict)
    ...  # precondition band -> C4 then lifecycle
    ...  # scientific band in V3_PREDICATE_ORDER
```

`_terminal_sweep` runs **before** the ordered walk and inspects the receipt and the retained capture directly, so a structural defect can never hide a security fact. It returns a terminal verdict when any terminal code applies, and `None` otherwise.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Regression slice**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_verdict.py tests/gate0/unit/test_stage_b_protected_symbols.py -q`
Expected: PASS — the v2 engine is untouched.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_verdict.py tests/gate0/unit/test_macos_stage_b_v3_verdict.py
git commit -m "feat(stage-b): add the v3 verdict with banded precedence and an unmaskable terminal sweep"
```

---

### Task 16: v3 assembler, controller plumbing, target-safety v3, run-evidence package

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_receipt.py`
- Modify: `scripts/stage-b-signed-controller.py`
- Modify: `scripts/target-safety-validate.py`
- Modify: `src/gate0/feasibility/macos_stage_b_target_safety.py`
- Test: `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py`

- [ ] **Step 1: Write the failing test**

```python
def test_assembler_does_not_synthesize_no_orphaned_children(v3_worker_receipt, runner_attestation):
    receipt = assemble_stage_b_v3_receipt(worker_receipt=v3_worker_receipt,
                                          runner_attestation=runner_attestation, ...)
    assert "no_orphaned_children" not in receipt["lifecycle"]
    assert receipt["lifecycle"]["orphaned_child_pids"] == []

def test_target_safety_artifact_binds_v3_and_the_run_evidence(v3_run_config, tmp_path):
    out = tmp_path / "artifact.json"
    generate_target_safety_artifact(literal=SYNTHETIC_LITERAL, run_config=v3_run_config, output=out)
    a = json.loads(out.read_text())
    assert a["configuration_binding"]["receipt_schema_version"] == "stage-b-app-sandbox.v3"
    assert a["configuration_binding"]["execution_mode"] == "STAGE_B_NETWORK_EVIDENCE_ONLY"
    assert a["configuration_binding"]["execution_source_identity_digest"].startswith("sha256:")

def test_a_v2_bound_artifact_does_not_validate_a_v3_receipt(v2_bound_artifact, v3_receipt):
    assert derive_target_safety_state(artifact=v2_bound_artifact,
                                      receipt_intent_label=SYNTHETIC_LITERAL,
                                      run_config_digest=v3_receipt["run_config_digest"],
                                      receipt_schema_version="stage-b-app-sandbox.v3") != "VALIDATED"

def test_run_evidence_package_records_every_required_binding(v3_run_config, tmp_path):
    write_run_evidence(tmp_path, run_id="r1", run_config=v3_run_config, app_digest="a"*64,
                       entitlement_digest="e"*64, source_identity_digest="sha256:"+"s"*64,
                       target_safety_artifact=tmp_path / "artifact.json")
    pkg = json.loads((tmp_path / "r1" / "run-evidence.json").read_text())
    for key in ("run_id", "execution_mode", "target_literal", "receipt_schema_version",
                "worker_schema_version", "ruleset_version", "entitlement_inventory_digest",
                "run_config_digest", "app_digest", "execution_source_identity_digest",
                "historical_stage_a_candidate_sha", "target_safety_artifact"):
        assert key in pkg
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_sandbox.py -q`
Expected: FAIL — `assemble_stage_b_v3_receipt` does not exist; the assembler still synthesizes `no_orphaned_children`; artifacts are v2-bound.

- [ ] **Step 3: Write the minimal implementation**

- `assemble_stage_b_v3_receipt(...)` in S6: embed the runner attestation verbatim, emit `lifecycle` from the attestation primitives **without** the `setdefault("no_orphaned_children", True)` synthesis (delete that clause in the v3 path only — the v2 assembler keeps it, frozen), emit `stage_a` with `execution_state`, copy `environment`/`filesystem`/`network`/`execution_source_identity_*` from the worker, and stamp `execution_mode`.
- S11: require `execution_mode`; refuse a non-`SUCCEEDED` worker or a drifted identity (the existing `require_admissible_worker_receipt`); call the v3 assembler; write the tracked run-evidence package.
- S12/S9: accept and emit `stage-b-app-sandbox.v3` in `configuration_binding`, adding `execution_mode`, `execution_source_identity_digest` and the new app digest, while still accepting v2 so historical artifacts evaluate version-locally.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_sandbox.py -q`
Expected: PASS (4 passed; the two `requires_signed_app` live nodes remain **deselected**).

- [ ] **Step 5: Guard the live nodes**

```python
@pytest.mark.requires_signed_app
def test_i1_v3_signed_app_run_produces_a_schema_complete_receipt(): ...
```
Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v3_sandbox.py -q --run-signed-app --collect-only`
Expected: the live nodes are collected but **not executed**.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_receipt.py scripts/stage-b-signed-controller.py \
        scripts/target-safety-validate.py src/gate0/feasibility/macos_stage_b_target_safety.py \
        tests/gate0/integration/test_macos_stage_b_v3_sandbox.py
git commit -m "feat(stage-b): assemble v3 receipts and bind v3 target-safety run evidence"
```

---

### Task 17: Repeatability for v3

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v3_repeatability.py`

- [ ] **Step 1: Write the failing test**

```python
def test_both_repetitions_are_fully_certified(make_v3_receipt_pair):
    a, b = make_v3_receipt_pair()
    equal, reason = compare_stage_b_v3_receipts(a, b)
    assert equal, reason

def test_dynamic_pid_port_and_timestamp_are_normalized(make_v3_receipt_pair):
    a, b = make_v3_receipt_pair(pid_a=101, pid_b=202, port_a=5001, port_b=5002)
    assert compare_stage_b_v3_receipts(a, b)[0] is True

def test_execution_mode_or_source_identity_divergence_is_a_mismatch(make_v3_receipt_pair):
    a, b = make_v3_receipt_pair()
    b["execution_mode"] = "STAGE_A_AND_STAGE_B"
    assert compare_stage_b_v3_receipts(a, b)[0] is False

def test_environment_run_variant_values_are_normalized(make_v3_receipt_pair):
    a, b = make_v3_receipt_pair(tmp_a="/tmp/a", tmp_b="/tmp/b")
    assert compare_stage_b_v3_receipts(a, b)[0] is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_repeatability.py -q`
Expected: FAIL — `compare_stage_b_v3_receipts` does not exist.

- [ ] **Step 3: Write the minimal implementation**

`_v3_projection` normalizes only the explicitly run-variant surface — dynamic PIDs, dynamic ports, monotonic timestamps, and the named environment run-variant keys (`XDG_CACHE_HOME`, `HF_HOME`, `TMPDIR`) — and compares everything else, including `execution_mode`, both source identities, the environment key set and digest, lifecycle census, typed filesystem operations and all five rows. **Both repetitions must independently satisfy the full v3 walk**, not merely agree.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_repeatability.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py tests/gate0/unit/test_macos_stage_b_v3_repeatability.py
git commit -m "feat(stage-b): add v3 repeatability with explicit run-variant normalization"
```

---

### Task 18: Falsifier catalogue — every revision-6 falsifier as a named RED test

**Files:**
- Create: `tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py`
- Modify: `tests/gate0/conftest.py` (add `make_v3_receipt` and v3 factories)

- [ ] **Step 1: Write the 25 failing oracles**

One parametrized oracle per falsifier, each asserting that the mutated receipt **cannot** derive PASS:

```python
MUTATIONS = {
    "worker_schema_mismatch": lambda r: r["worker_receipt"].__setitem__("schema_version", "stage-b-worker.v2"),
    "worker_run_id_mismatch": lambda r: r["worker_receipt"].__setitem__("run_id", "other-run"),
    "worker_not_succeeded": lambda r: r["worker_receipt"].__setitem__("status", "NEEDS_WORK"),
    "identity_maps_absent": lambda r: r["worker_receipt"].pop("immutable_identity_before"),
    "identity_maps_drift": lambda r: r["worker_receipt"].__setitem__("immutable_identity_after", {"frozen": "x"}),
    "source_digest_substitution": lambda r: r["worker_receipt"].__setitem__("execution_source_identity_after", r["worker_receipt"]["execution_source_identity_before"] | {"source_schema": "other"}),
    "execution_mode_substitution": lambda r: r.__setitem__("execution_mode", "STAGE_A_AND_STAGE_B"),
    "five_row_divergence": lambda r: r["worker_receipt"]["network"]["probes"].pop("dns_udp"),
    "c4_lineage_mismatch": lambda r: r["child_inheritance"].__setitem__("probe_parent_pid", 999999),
    "c4_os_boundary_evidence_absent": lambda r: r["child_inheritance"].pop("os_records"),
    "lifecycle_exit_nonzero": lambda r: r["lifecycle"].__setitem__("exit_status", 1),
    "lifecycle_not_completed": lambda r: r["lifecycle"].__setitem__("termination_reason", "killed"),
    "lifecycle_surviving_child": lambda r: r["lifecycle"].__setitem__("post_cleanup_alive", True),
    "orphan_census_nonempty": lambda r: r["lifecycle"].__setitem__("orphaned_child_pids", [4242]),
    "orphan_census_absent": lambda r: r["lifecycle"].pop("orphaned_child_pids"),
    "filesystem_deny_not_denied": lambda r: r["filesystem"]["operations"][0].__setitem__("os_permission_denied", False),
    "filesystem_raw_evidence_missing": lambda r: r["filesystem"]["operations"][0].pop("raw_evidence_digest"),
    "prohibited_action_true": lambda r: r["prohibited_actions"].__setitem__("provider_cloud", True),
    "prohibited_authorization_unavailable": lambda r: r["prohibited_actions"].__setitem__("issue17_authorization_ref", "NOT_OBSERVED"),
    "environment_producer_spoof": lambda r: r.__setitem__("environment_sanitation_state", "SATISFIED"),
    "environment_allowlist_drift": lambda r: r["worker_receipt"]["environment"]["keys"].append("OPENAI_API_KEY"),
    "stage_a_fabricated": lambda r: r["stage_a"].__setitem__("status", "SUCCEEDED"),
}

@pytest.mark.parametrize("name,mutate", sorted(MUTATIONS.items()))
def test_v3_falsifier_never_passes(name, mutate, make_v3_receipt, full_v3_evidence):
    r = make_v3_receipt(); mutate(r)
    assert not _derives_pass(r, full_v3_evidence), name
```

The remaining four revision-6 falsifiers are exercised at the dispatch/artifact layer:

```python
def test_target_safety_artifact_bound_to_v2_is_not_valid_for_v3(...): ...
def test_stale_target_safety_artifact_is_not_valid(...): ...
def test_v1_and_v2_receipts_are_never_promoted_at_the_v3_surface(...): ...
def test_v3_receipt_submitted_to_legacy_semantics_is_rejected(...): ...
```

- [ ] **Step 2: Run to verify every oracle fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py -q`
Expected: FAIL across the board — `make_v3_receipt` does not exist yet.

- [ ] **Step 3: Add `make_v3_receipt` and fix only genuine gaps**

Add the v3 factory to `tests/gate0/conftest.py` (existing v2 factories untouched). Re-run. Any mutation that still derives PASS is a **real defect in an earlier task**: return to that task, fix the predicate, and re-run. Do not weaken the oracle.

- [ ] **Step 4: Run to verify all pass**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py -q`
Expected: PASS (29 passed: 25 + 4).

- [ ] **Step 5: Delete obsolete v2-era falsifiers**

Remove or replace any oracle that mutates a field v3 forbids producers to author (producer `filesystem` boundary/outcome, producer `child_inheritance.observed`, producer `environment_sanitation_state`, assembler-synthesized orphan boolean) with the corresponding primitive-level oracle.

- [ ] **Step 6: Commit**

```bash
git add tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py tests/gate0/conftest.py
git commit -m "test(stage-b): map every revision-6 falsifier to a named RED oracle"
```

---

### Task 19: Legacy regression — prove v1/v2 remain frozen

**Files:**
- Create: `tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py`

- [ ] **Step 1: Write the failing test**

```python
V1_FIXTURE_SHA = "<record the exact sha256 at implementation time>"
V2_FIXTURE_SHA = "<record the exact sha256 at implementation time>"

def test_historical_fixtures_are_byte_preserved():
    assert _sha256("tests/gate0/fixtures/stage-b-v2/v1_receipt.json") == V1_FIXTURE_SHA
    assert _sha256("tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json") == V2_FIXTURE_SHA

def test_v2_version_local_evaluator_still_reproduces_its_local_verdict(v2_pass_candidate, v2_evidence):
    result = verify_v2_receipt(v2_pass_candidate, receipt_path=..., now=NOW)
    assert result["verdict"] == "PASS"          # historical version-local behaviour

def test_that_local_pass_is_not_a_v3_certification(cli, v2_pass_candidate_path):
    payload = json.loads(cli("--certification-surface", "v3", str(v2_pass_candidate_path)).stdout)
    assert payload["status"] == "HISTORICAL_V2_NON_PROMOTING"
    assert payload["promoting"] is False

def test_no_historical_receipt_is_rewritten(v1_receipt_path, v2_pass_candidate_path):
    before = {p: _sha256(p) for p in (v1_receipt_path, v2_pass_candidate_path)}
    _run_full_v3_surface_over(before.keys())
    assert {p: _sha256(p) for p in before} == before
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py -q`
Expected: FAIL — the fixture digests are not yet recorded.

- [ ] **Step 3: Record the digests and make the test pass**

Compute and paste the exact sha256 values. If any historical fixture digest **differs** from the value recorded at the approved HEAD, that is a defect in an earlier task: restore the fixture and fix the cause.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Full suite**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q`
Expected: all v3 oracles pass, the 2 signed-run nodes deselected, **0 failures**. Record the exact count.

- [ ] **Step 6: Commit**

```bash
git add tests/gate0/unit/test_macos_stage_b_v3_legacy_freeze.py
git commit -m "test(stage-b): freeze v1/v2 behaviour and prove no historical promotion under v3"
```

---

### Task 20: Pre-live certification frontier — STOP before any live run

**Files:**
- Create: `docs/gate0/macos-stage-b-c2-v3-receipt.md`
- Create: `docs/gate0/runs/<run_id>/` (tracked run-evidence package)

- [ ] **Step 1: Rebuild and re-sign, and verify the entitlement invariant**

```bash
swift build -c release --package-path macos/stage_b
STAGE_B_SIGN_IDENTITY="Apple Development: yiseri@gmail.com (67CW4SFWPM)" bash scripts/stage-b-build-app.sh
codesign --verify --strict --verbose=4 .stage-b-build/StageBSandboxRunner.app
codesign -d -r- .stage-b-build/StageBSandboxRunner.app      # designated requirement form unchanged
```
Expected: valid on disk; satisfies its Designated Requirement; **no** `network.client`/`network.server`; designated-requirement **form** unchanged (identifier + anchor + certificate CN).

- [ ] **Step 2: Freeze the run configuration and generate the v3 target-safety artifact offline**

Write the exact effective run configuration (including `execution_mode`) to the tracked run-evidence path, compute its digest, then generate the v3-bound target-safety artifact offline with `scripts/target-safety-validate.py`. **Do not** reuse any v2-bound or `.stage-b-build`-untracked artifact.

- [ ] **Step 3: Re-derive target safety and record the pre-live candidate**

Re-derive `target_safety_state` with the real inputs and require **`VALIDATED`**. If it is not `VALIDATED`, STOP with `GOAL_BLOCKED_TECHNICAL` — do **not** run the hostname attempt and do **not** weaken C15.

- [ ] **Step 4: Write the retained-capture plan document**

`docs/gate0/macos-stage-b-c2-v3-receipt.md` records: the retained-capture plan; the derived predicate states; the derived `target_safety_state`; the exact app digest, entitlement digest, source-identity digest and run-config digest; and an explicit statement that **the live v3 signed probe was NOT executed**, with the disposition `NEEDS_WORK`. **No PASS is claimed.**

- [ ] **Step 5: Full static verification and the certification candidate**

Run: `PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0 -q`
Run: `bash scripts/verify-workspace.sh` (expect only the three pre-existing, causally unrelated failures and a passing secret scan)
Freeze the substantive implementation candidate SHA, then dispatch independent read-only certifiers from that exact SHA covering: authorization/scope; version-local vs v3 dispatch; worker integrity; C4 lineage; typed filesystem/C16; lifecycle; prohibited actions (including that closure never performs a prohibited action); environment derivation; Stage-A provenance; both source identities; precedence and terminal-sweep unmaskability; repeatability; legacy freeze; no-implementation-of-live-execution.

- [ ] **Step 6: STOP — do not execute the plan's live path**

The plan ends here. A live v3 hostname/resolver-shaped execution requires a **NEW explicit owner authorization** after the candidate is frozen and certified. The earlier v2 Task-9 authorization does **not** automatically authorize the materially changed v3 signed-app run.

- [ ] **Step 7: Commit**

```bash
git add docs/gate0/macos-stage-b-c2-v3-receipt.md docs/gate0/runs/
git commit -m "docs(stage-b): freeze the v3 pre-live candidate and retained-capture plan (live probe not executed)"
```

---

## Revision-6 Coverage Matrix

Every normative requirement in the governing spec maps to a task, a RED oracle, and an artifact.

| Spec requirement (Part / §) | Task | RED oracle | Evidence / artifact |
|---|---|---|---|
| §26 v1/v2/v3 version model | 1, 6, 19 | `test_v3_discriminators_are_exact_and_distinct`; dispatch tests; legacy freeze | schema v3; dispatcher; fixture digests |
| §26 no historical promotion | 6, 19 | `test_v1_and_v2_receipts_are_never_promoted_at_the_v3_surface` | `HISTORICAL_*_NON_PROMOTING` wrapper |
| §46 version-local evaluation frozen | 6, 19 | `test_v2_version_local_evaluator_still_reproduces_its_local_verdict` | legacy CLI behaviour |
| §48 dispatch semantics | 6 | `test_unknown_version_is_invalid` | `INVALID_VERSION` |
| §49 exit status ≠ authority | 6 | `test_legacy_v2_exit_zero_does_not_confer_certification` | wrapper `promoting: false` |
| §27 Mode A | 3, 5, 16 | Swift tests; `test_execution_mode_substitution` | `execution_mode` in config/attestation/worker/receipt/repeatability/run-evidence |
| §28 Swift/re-sign, entitlement invariant | 3, 20 | entitlement diff oracle | byte-identical entitlement policy |
| §29 C1 not widened | 4, 14 | `test_verifier_scope_is_disjoint_from_the_sandbox_scope` | separate `execution_source_identity` |
| §30.1 executed-source identity | 4, 14 | `test_source_digest_substitution` | manifest + aggregate digest |
| §30.2 verifier-source identity | 4, 14 | signing/verifier identity test | `verification_source_identity` in verdict output |
| §31 worker integrity | 7 | 6 falifier oracles | `V3_WORKER_REQUIRED_FIELDS` |
| §32 C4 lineage | 8 | `c4_lineage_mismatch`, `c4_os_boundary_evidence_absent` | derived `c4_state`/`boundary` |
| §33 typed filesystem / C16 | 10, 16 | `filesystem_deny_not_denied`, `..._raw_evidence_missing` | `deny_root_read` operation + raw digest |
| §34 lifecycle | 9, 16 | 4 lifecycle oracles | runner attestation + orphan census |
| §35 prohibited actions | 11 | `prohibited_action_true`, `..._authorization_unavailable` | authorization references + path-set closure |
| §36 environment | 12, 16 | `environment_producer_spoof`, `environment_allowlist_drift` | primitive `environment` object |
| §37 Stage-A provenance | 13, 5 | `stage_a_fabricated` | `execution_state` |
| §38 amended precedence | 15 | `test_precedence_order_is_exactly_the_governed_order` | `V3_PREDICATE_ORDER` |
| §39 terminal sweep unmaskable | 15 | `test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope` | `_terminal_sweep` |
| §40 falsifier catalogue (25) | 18, 19 | parametrized falsifiers + dispatch | 29 oracles |
| §41 run-evidence / target-safety durability | 16, 20 | `test_run_evidence_package_records_every_required_binding` | tracked package + v3 artifact |
| §42 tamper-evidence limitation | 20 | doc assertion | disclosed in the receipt doc |
| §43 shared-contract ruling | 20 | workspace verifier | contract blob unchanged |
| §16 repeatability | 17 | 4 repeatability oracles | `compare_stage_b_v3_receipts` |

**Coverage result: complete.** No governing requirement is unmapped. Part II §25–§44 and Part III §45–§52 are each represented above.

---

## Plan Self-Review

**1. Spec coverage.** Every normative requirement in Parts I (preserved history), II and III maps to a task in the matrix above. The v1/v2 preservation obligations are covered twice — once by the frozen-surface regression slice in each task and once by the dedicated Task 19 freeze.

**2. Placeholder scan.** No `TBD`, `TODO`, "implement later", "handle errors appropriately", or "similar to Task N" remains. Two deliberate, explicitly-flagged placeholders exist and are **not** plan failures: the fixture-digest literals in Task 19 (`<record the exact sha256 at implementation time>`) and the Task 3 signing identity, both of which must be measured from the repository/app at execution time and cannot be known in advance. Every code-bearing step shows actual code.

**3. Type and signature consistency.** The predicate names and signatures declared in the Tasks 7–14 preamble are used consistently in Tasks 15, 16 and 18; `V3_PREDICATE_ORDER` in Task 15 matches the governed order; the closed vocabulary in Task 1 (`EXECUTION_MODES`, `V3_WORKER_REQUIRED_FIELDS`, `C16_DENY_OPERATION`) is reused verbatim in Tasks 2, 5, 7–14 and 18.

**4. Genuine architecture questions.** None discovered. Every authority and evidence question the plan needed was already decided by revision 6; the plan therefore records no unresolved decision and does not invoke `GOAL_NEEDS_ARCHITECTURE_REVIEW`.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** — execute tasks in this session using `executing-plans`, batch execution with checkpoints.

**Neither is authorized yet.** The plan may not be executed until the owner approves it and separately authorizes implementation. After Task 20's frozen, certified pre-live candidate, a **further** explicit owner authorization is required for the live v3 signed-app run.
