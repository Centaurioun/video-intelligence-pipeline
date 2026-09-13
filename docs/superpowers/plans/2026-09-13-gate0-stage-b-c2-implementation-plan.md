# Gate-0 Stage-B C² Evidence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved C² Stage-B v2 hostname/resolver-shaped evidence system while preserving the OS-enforced no-egress property, historical v1 semantics, and fail-closed evidence discipline.

**Architecture:** A versioned v2 receipt contract (exact `schema_version` fence) separates primitive OBSERVATION fields from verifier-DERIVED decisions. A new, host-side OS-evidence instrument captures and parses macOS App-Sandbox denial records for one isolated, provider-neutral synthetic hostname attempt, and a pure parser derives `observed_stage` from the retained record rather than from any label or exception. A verifier-side decision engine composes the retained attribution evidence with the target-safety derivation and the `network_authorization_closure` predicate into `PASS`/`NEEDS_WORK`; `TRANSPORT` is recorded but never PASS-eligible, and any missing or ambiguous evidence fails closed to `NEEDS_WORK`.

**Tech Stack:** Python 3.11.9 (frozen interpreter), pytest 8.3.3, JSON Schema draft 2020-12 (declarative), macOS App Sandbox + `com.apple.sandbox.reporting` unified-log records via `/usr/bin/log` invoked host-side with an injectable command runner, `/usr/bin/codesign` entitlement inspection, POSIX shell run scripts, SHA-256 canonical JSON digests via `src/gate0/canonical_json.py`.

**Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
**Spec authority commit:** `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`
**Spec blob:** `b2d282dd12b032d39f3da1cba9b569e57cfa9738` (revision 3 — owner-approved revision 2 plus the pre-authorized §8.4 consistency correction)

---

## 1. Global Constraints

These rules are binding for every task in this plan. A task that violates one is a plan failure.

**Security and evidence invariants (spec §4, §6, §9, §15).**

1. The signed App-Sandboxed runner and its inherited children must remain unable to establish unauthorized network connectivity or transmit application payload. No entitlement widening. No successful forbidden connection. No transmitted application payload.
2. No new evidence class. The five assertion-level classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) and the `NOT_OBSERVED` availability marker are unchanged (`docs/architecture/CANONICAL_CONTRACTS.md:58-69`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`).
3. No composite architectural inference may be stored in an OBSERVATION field (Rule D1). `boundary`, `outcome`, `os_denial_class`, `observed_stage`, `stage_fidelity`, `network_authorization_closure`, `target_safety_state`, `provider_identity_*`, `c12_pass_eligible`, and `verdict` are DERIVED verifier outputs.
4. A producer-declared value never grants security truth (Rule D5). `target_safety_validation_ref`, `intent_label`, `denied_stage`, `semantic_role`, `probe_id`, `schema_version`, `backend_id` are DECLARED.
5. `NOT_OBSERVED` is never converted to a positive value, a zero count, or a denial (Rule D3). An absent byte count is never a zero.
6. Ordinary resolver failure (`errno=8` / `gaierror`) is never denial evidence (S4/S11). `DENIAL_ERRNOS = {EPERM, EACCES}` (`src/gate0/feasibility/macos_stage_b_network.py:17`) and `_is_sandbox_denial` (`:44-55`) are on the MUST-NOT-CHANGE list and must not be widened.
7. The sandbox action token `deny(N)` in an OS record is **not** an errno. Mapping `deny(1)` to `EPERM` is a forbidden inference.
8. `denied_stage` must equal `observed_stage` (S2); a mismatch is `STAGE_FIDELITY_VIOLATION`.
9. `TRANSPORT` may be recorded as the factual stage but is never PASS-eligible (S9). A `TRANSPORT` row yields `NEEDS_WORK`.
10. Temporal adjacency alone is insufficient attribution; PID match alone is insufficient when more than one plausible candidate operation exists (§10.3).
11. Provider identity is never implied. The fifth probe uses a synthetic provider-neutral hostname literal; `provider_identity_specific_transport_observed` is `false` and `provider_identity_claim` is `NOT_OBSERVED`.
12. `PASS` and `NEEDS_WORK` are the only Stage-B certification verdicts emitted by this system (plus governing protocol dispositions where contracts require them). `NOT_OBSERVED` is never a top-level Stage-B verdict (§15.4).

**Version and compatibility (spec §5.3, §13).**

13. The only semantics discriminator is exact top-level `schema_version` string equality. Prefix matching, integer coercion, field presence, and heuristic parsing are prohibited.
14. `backend_id` stays `macos_app_sandbox_v1` and is never a discriminator.
15. v1 receipts remain historical and non-promoted; no v1 row is reinterpreted and no `denied_stage` is synthesized for a v1 receipt. v2 presented to a v1 verifier is hard-rejected.

**Scope prohibitions (owner authorization).**

16. No entitlement change, no signing change, no provider transport, no probe execution, no model download/change, no protected/archive/scored media, no MPS/CUDA, no Network Extension, no Issue #17, no Gate promotion, no shared-contract modification (`docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`), no canonical-main write.
17. The Stage-B feasibility schema is **not** added to `schemas/gate0/registry.json` (owner ruling 3).
18. `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` is declarative only — no code reads it and no JSON-Schema library is a dependency. Plan tasks that change it must also change the code-level validator that actually enforces the rule.

**Execution environment.**

19. Every test command in this plan is run from the Gate-0 worktree root as:
    `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest <paths> -q`
    There is no `pyproject.toml`, `pytest.ini`, `conftest.py`, or packaging metadata anywhere in this repository; `PYTHONPATH=src` is mandatory for `from gate0.feasibility...` to resolve. The frozen interpreter lives in the sibling historical checkout, not in this worktree.
20. Baseline before Task 1: the five existing Stage-B test files pass (29 tests). Whole-suite baseline for closeout: `PYTHONPATH=src <venv> -m pytest tests/gate0 -q` (242 collected).

---

## 2. File Structure / Responsibility Map

| File | Action | Responsibility | Owns | Value kinds | Spec predicates |
|---|---|---|---|---|---|
| `src/gate0/feasibility/macos_stage_b_contract.py` | MODIFY | Version constants, key sets, closed enums, v1 dispatch, v2 structural validation | `STAGE_B_SCHEMA_VERSION_V1/_V2`, `STAGE_B_SCHEMA_VERSION`, `WORKER_SCHEMA_VERSION_V1/_V2`, `STAGE_B_BACKEND_ID`, `_DENIAL_KEYS_V1`, `_GENERIC_DENIAL_KEYS_V2`, `HOSTNAME_PROBE_KEY_V2`, `_DENIAL_KEYS_V2`, `STAGE_VOCABULARY`, `C12_SATISFYING_STAGES`, `validate_stage_b_receipt`, `validate_stage_b_v2_receipt`, `compare_stage_b_receipts`, `compare_stage_b_v2_receipts` | DECLARED constants; structural validation | §5.3, §9.1, §15.4, D3, D5 |
| `src/gate0/feasibility/macos_stage_b_os_evidence.py` | CREATE | Host-side OS denial capture + pure parse/classify/select; no sandbox payload import path | `OS_EVIDENCE_SCHEMA`, `OS_EVIDENCE_CODES`, `OsEvidenceError`, `CaptureWindow`, `RawOsRecord`, `ParsedDenial`, `CandidateSelection`, `OsEvidenceCapture`, `build_capture_predicate`, `capture_os_denials`, `parse_sandbox_violation`, `classify_stage`, `select_single_candidate`, `normalized_evidence_digest` | OBSERVATION (raw records, window, PID); DERIVED (parsed class, candidate selection) | S1, S3, S4, A0–A6, §10.2, §10.6, §16 |
| `src/gate0/feasibility/macos_stage_b_target_safety.py` | CREATE | Pinned ruleset, artifact validation, verifier-derived target-safety state | `TARGET_SAFETY_ARTIFACT_SCHEMA`, `TARGET_SAFETY_RULESET_VERSION`, `TARGET_SAFETY_RULESET`, `TARGET_SAFETY_MAX_WINDOW_SECONDS`, `TARGET_SAFETY_CHECK_IDS`, `validate_target_safety_artifact`, `derive_target_safety_state`, `artifact_digest` | DECLARED ref; DERIVED state | T1–T10, §11.4, §11.5, D5, C15 |
| `src/gate0/feasibility/macos_stage_b_verdict.py` | CREATE | Deterministic decision engine: precedence, C13 closure, C12 eligibility, verdict vocabulary | `derive_stage_b_v2_verdict`, `FAILURE_CODES`, `derive_network_authorization_closure`, `derive_c12_eligibility` | DERIVED only | §7.1, §9, §15.1–15.4, C12, C13, C15 |
| `src/gate0/feasibility/macos_stage_b_network.py` | MODIFY | Retire the vendor hostname; add the synthetic-literal key; keep the errno rule and the four generic probes unchanged in meaning | `run_network_probes`, `network_pass_v1` (renamed from `network_pass`), `materialize_network_evidence` | OBSERVATION | C8–C11, S4, MUST-NOT-CHANGE `_is_sandbox_denial` |
| `src/gate0/feasibility/macos_stage_b_receipt.py` | MODIFY | v2 assembly; OBSERVATION vs DERIVED separation; embed v2 worker subreceipt | `assemble_stage_b_receipt`, `assemble_stage_b_v2_receipt` | assembles OBSERVATION + DECLARED | §6, §14 |
| `src/gate0/feasibility/macos_stage_b_worker.py` | MODIFY | v2 worker subreceipt; isolated hostname attempt; per-attempt window markers | `run_worker`, `WorkerProbeOutcome` | OBSERVATION | A0–A2, C12 |
| `scripts/verify-stage-b-sandbox.py` | MODIFY | Top-level verifier: v1 historical path, v2 decision path, exit codes | `PROBES_V1`, `main`, `verify_receipt_v2` | DERIVED verdict | §13, §15 |
| `scripts/target-safety-validate.py` | CREATE | Offline-only, fail-closed producer of the target-safety validation artifact | `main`, `run_checks` | produces DECLARED artifact evidence | T1–T10, §11 |
| `scripts/stage-b-signed-controller.py` | MODIFY | Capture OS evidence per attempt; normalize dynamic ports; issue the run-scoped target-safety artifact | `run_attempt`, `capture_attempt_evidence` | orchestrates OBSERVATION capture | A0–A6, §16 |
| `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` | MODIFY | Declarative v2 schema (v2 `$id`/`version`, key set, stage enum, `additionalProperties: false` on security-critical objects, explicit `scope`) | — | declarative | §5.3, §14 |
| `tests/gate0/fixtures/os-evidence/*.ndjson` | CREATE | Verbatim, PID-normalized log-record oracles | — | fixture | §9.3, §10 |
| `tests/gate0/fixtures/stage-b-v2/*.json` | CREATE | v2 receipt fixtures incl. a frozen v1 receipt and a PASS-candidate | — | fixture | §13, §15.2 |
| `tests/gate0/conftest.py` | CREATE | The repository's only pytest configuration file: shared `v2_receipt` fixture factory for both `unit/` and `integration/` | `v2_receipt` fixture | test support | §14, §15 |
| `tests/gate0/unit/test_macos_stage_b_v2_*.py` (9 files) | CREATE | v2 unit oracles | — | test | §3 |
| `tests/gate0/integration/test_macos_stage_b_v2_*.py` (3 files) | CREATE | v2 integration, cross-version, freeze | — | test | §13, §17 |
| `tests/gate0/unit/test_macos_stage_b_{contract,network,receipt,worker}.py`, `tests/gate0/integration/test_macos_stage_b_sandbox.py` | MODIFY | Convert to explicit v1 fixtures; add v2 companions | — | test | §13 |
| `docs/gate0/target-safety/<slug>.target-safety-validation.json` | CREATE | Issued target-safety artifact (offline checks; C07 pending signed bundle) | — | DECLARED evidence | §11.5 |
| `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation-planning/` | CREATE | Planning ledger + lane memo pointers | — | ledger | process |

**Explicit decomposition decision:** the OS-evidence instrument is a **new focused module**, not an addition to `macos_stage_b_network.py`. Reasons: (a) `macos_stage_b_network.py` is imported into the signed, least-trusted child (`macos_stage_b_worker.py:19-23`) and the instrument must never be reachable from the sandboxed payload; (b) that module is documented as fixed-destination and network-only; (c) `_is_sandbox_denial` is MUST-NOT-CHANGE, and building a resolver-deny channel beside it invites widening it; (d) the v1 defect being corrected is composite stamping living beside `materialize_network_evidence` (`:134-153`), and repeating that placement would re-create it. A separate module also makes the producer/verifier import split enforceable by test.

**Not an edit site:** `macos/stage_b/**` (Swift) contains no probe-key or schema-version reference; the runner supplies lifecycle/attestation only (verified: `grep -rn 'provider_shaped|remote_tcp|dns_udp|app-sandbox.v1' macos/` → no hits).

---

## 3. Interfaces Locked Before Tasks

These signatures are fixed by Task 1–Task 3. Later tasks must consume them verbatim; renaming here is a plan defect.

```python
# macos_stage_b_contract.py
STAGE_B_SCHEMA_VERSION_V1: str = "stage-b-app-sandbox.v1"
STAGE_B_SCHEMA_VERSION_V2: str = "stage-b-app-sandbox.v2"
STAGE_B_SCHEMA_VERSION: str = STAGE_B_SCHEMA_VERSION_V2
WORKER_SCHEMA_VERSION_V1: str = "stage-b-worker.v1"
WORKER_SCHEMA_VERSION_V2: str = "stage-b-worker.v2"
STAGE_B_BACKEND_ID: str = "macos_app_sandbox_v1"
CERTIFIED_STAGE_A_CANDIDATE_SHA: str = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"
HOSTNAME_PROBE_KEY_V2: str = "hostname_resolver_shaped"
_GENERIC_DENIAL_KEYS_V2: tuple[str, ...] = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
_DENIAL_KEYS_V2: tuple[str, ...] = _GENERIC_DENIAL_KEYS_V2 + (HOSTNAME_PROBE_KEY_V2,)
STAGE_VOCABULARY: frozenset[str] = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})
C12_SATISFYING_STAGES: frozenset[str] = frozenset({"RESOLVER_SUPPORT"})

def validate_stage_b_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]: ...      # dispatches on schema_version
def validate_stage_b_v1_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]: ...   # v1 rules, unchanged
def validate_stage_b_v2_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]: ...   # v2 structural rules
def compare_stage_b_receipts(first, second) -> tuple[bool, str | None]: ...          # v1 projection, unchanged
def compare_stage_b_v2_receipts(first, second) -> tuple[bool, str | None]: ...       # v2 normalized projection

# macos_stage_b_os_evidence.py
OS_EVIDENCE_SCHEMA: str = "stage-b-os-evidence.v1"
OS_EVIDENCE_QUERY_STATUSES: frozenset[str] = frozenset({"COMPLETE", "PARTIAL", "UNKNOWN"})

@dataclass(frozen=True)
class CaptureWindow:
    started_at: str; finished_at: str
    started_monotonic_ns: int; finished_monotonic_ns: int; boot_id: str

@dataclass(frozen=True)
class RawOsRecord:
    record_id: str; timestamp: str; sender: str; subsystem: str
    category: str; event_message: str; verbatim_line: str

@dataclass(frozen=True)
class ParsedDenial:
    child_pid: int; action_token: str; operation: str; target_form: str

@dataclass(frozen=True)
class CandidateSelection:
    observed_stage: str; candidate_count: int; failure_code: str | None

@dataclass(frozen=True)
class OsEvidenceCapture:
    schema_version: str; probe_execution_id: str; child_pid: int; window: CaptureWindow
    predicate: str; command: tuple[str, ...]; records: tuple[RawOsRecord, ...]
    loss_reported: bool; query_status: str
    capture_digest: str; normalized_digest: str; evidence_path: str

def build_capture_predicate(*, child_pid: int) -> str: ...
def capture_os_denials(*, probe_execution_id: str, child_pid: int, window: CaptureWindow,
                       command_runner: CommandRunner = run_command,
                       log_path: str = "/usr/bin/log",
                       max_window_seconds: float = 2.0,
                       settle_attempts: int = 3) -> OsEvidenceCapture: ...
def parse_sandbox_violation(record: RawOsRecord) -> ParsedDenial | None: ...
def classify_stage(parsed: ParsedDenial) -> str: ...                # RESOLVER_SUPPORT|TRANSPORT|NOT_OBSERVED
def select_single_candidate(records, *, child_pid: int, window: CaptureWindow) -> CandidateSelection: ...
def normalized_evidence_digest(records) -> str: ...

# macos_stage_b_target_safety.py
TARGET_SAFETY_ARTIFACT_SCHEMA: str = "gate0.target-safety-validation.v1"
TARGET_SAFETY_RULESET_VERSION: int = 1
TARGET_SAFETY_MAX_WINDOW_SECONDS: int = 86400
TARGET_SAFETY_CHECK_IDS: tuple[str, ...] = (
    "C01_token_neutrality", "C02_literal_shape", "C03_class_pin", "C04_probe_call_site",
    "C05_renderer_closure", "C06_hosts_absence", "C07_entitlement_inventory", "C08_provenance")
TARGET_SAFETY_RULESET: Mapping[int, tuple[str, ...]] = {1: TARGET_SAFETY_CHECK_IDS}

def artifact_digest(artifact: Mapping[str, Any]) -> str: ...
def validate_target_safety_artifact(artifact: Mapping[str, Any]) -> dict[str, Any]: ...
def derive_target_safety_state(*, artifact: Mapping[str, Any] | None,
                               receipt_intent_label: str,
                               run_config_digest: str,
                               receipt_schema_version: str,
                               now: str) -> str: ...                 # VALIDATED|STALE|NOT_OBSERVED

# macos_stage_b_verdict.py
def derive_network_authorization_closure(receipt) -> str: ...        # SATISFIED|NOT_OBSERVED|FAILED
def derive_c12_eligibility(receipt, *, captures, target_safety_state) -> dict[str, Any]: ...
def derive_stage_b_v2_verdict(receipt, *, os_evidence_captures=None,
                              target_safety_artifact=None,
                              now=None) -> dict[str, Any]: ...
```

`derive_stage_b_v2_verdict` returns exactly:

```python
{
  "schema_version": "stage-b-app-sandbox.v2",
  "verdict": "PASS" | "NEEDS_WORK",
  "failing_predicate": str | None,
  "failure_code": str | None,
  "derived": {
      "observed_stage": str, "denied_stage": str, "stage_fidelity": "OK" | "VIOLATION",
      "network_authorization_closure": str, "target_safety_state": str,
      "c12_pass_eligible": bool,
      "provider_identity_specific_transport_observed": bool,
      "provider_identity_claim": str,
  },
  "predicates": {name: {"status": "SATISFIED"|"NOT_OBSERVED"|"FAILED", "detail": str | None}, ...},
}
```

---

## 4. Tasks

### Task 1: v2 Contract and Version Fence Foundation

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py`
- Modify: `tests/gate0/unit/test_macos_stage_b_contract.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_versioning.py` (create)
- Modify: `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_versioning.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION, STAGE_B_SCHEMA_VERSION_V1, STAGE_B_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V1, WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_receipt,
)


def test_version_constants_are_exact_and_distinct():
    assert STAGE_B_SCHEMA_VERSION_V1 == "stage-b-app-sandbox.v1"
    assert STAGE_B_SCHEMA_VERSION_V2 == "stage-b-app-sandbox.v2"
    assert STAGE_B_SCHEMA_VERSION == STAGE_B_SCHEMA_VERSION_V2
    assert WORKER_SCHEMA_VERSION_V1 == "stage-b-worker.v1"
    assert WORKER_SCHEMA_VERSION_V2 == "stage-b-worker.v2"


@pytest.mark.parametrize("bad", [
    "stage-b-app-sandbox.v2 ",
    " stage-b-app-sandbox.v2",
    "STAGE-B-APP-SANDBOX.V2",
    "stage-b-app-sandbox.v02",
    2,
    None,
])
def test_version_discrimination_is_exact_string_equality_only(bad):
    receipt = {"schema_version": bad}
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt(receipt)


def test_backend_id_is_never_a_version_discriminator():
    from gate0.feasibility.macos_stage_b_contract import STAGE_B_BACKEND_ID
    assert STAGE_B_BACKEND_ID == "macos_app_sandbox_v1"
    receipt = {"schema_version": STAGE_B_SCHEMA_VERSION_V1, "backend_id": "macos_app_sandbox_v2"}
    with pytest.raises(ValueError, match="INVALID_BACKEND_ID"):
        validate_stage_b_receipt(receipt)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py -q`
Expected: FAIL — `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V1'`.

- [ ] **Step 3: Write minimal implementation**

In `src/gate0/feasibility/macos_stage_b_contract.py`, replace the version block:

```python
STAGE_B_SCHEMA_VERSION_V1 = "stage-b-app-sandbox.v1"
STAGE_B_SCHEMA_VERSION_V2 = "stage-b-app-sandbox.v2"
STAGE_B_SCHEMA_VERSION = STAGE_B_SCHEMA_VERSION_V2
WORKER_SCHEMA_VERSION_V1 = "stage-b-worker.v1"
WORKER_SCHEMA_VERSION_V2 = "stage-b-worker.v2"
STAGE_B_BACKEND_ID = "macos_app_sandbox_v1"
CERTIFIED_STAGE_A_CANDIDATE_SHA = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"
```

Rename `validate_stage_b_receipt`'s body to `validate_stage_b_v1_receipt` **without changing its semantics** (it keeps `if r["schema_version"] != STAGE_B_SCHEMA_VERSION_V1: raise ValueError("INVALID_SCHEMA_VERSION")`), and add the dispatcher:

```python
def validate_stage_b_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch on the exact schema_version string. No other discriminator exists."""
    r = _require_mapping(receipt, "receipt")
    version = r.get("schema_version")
    if version == STAGE_B_SCHEMA_VERSION_V1:
        return validate_stage_b_v1_receipt(r)
    if version == STAGE_B_SCHEMA_VERSION_V2:
        return validate_stage_b_v2_receipt(r)
    raise ValueError("INVALID_SCHEMA_VERSION")
```

Add a placeholder-free minimal `validate_stage_b_v2_receipt(r)` that, for this task only, enforces version and backend and defers field rules to Task 5:

```python
def validate_stage_b_v2_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    r = _require_mapping(receipt, "receipt")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if r.get("backend_id") != STAGE_B_BACKEND_ID:
        raise ValueError("INVALID_BACKEND_ID")
    return copy.deepcopy(dict(r))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py -q`
Expected: PASS (9 passed).

- [ ] **Step 5: Convert the existing v1 test to an explicit v1 constant**

In `tests/gate0/unit/test_macos_stage_b_contract.py`, change the import to `STAGE_B_SCHEMA_VERSION_V1 as STAGE_B_SCHEMA_VERSION` and change `backend_id` in `_receipt()` to `"macos_app_sandbox_v1"` (unchanged). Do not otherwise alter assertions.

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_contract.py -q`
Expected: PASS (7 passed) — v1 semantics unchanged.

- [ ] **Step 6: Update the declarative schema for v2**

In `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, set `"$id": "stage-b-app-sandbox-receipt.v2"`, set the `schema_version` const to `"stage-b-app-sandbox.v2"`, keep `backend_id` const `"macos_app_sandbox_v1"`, and add an explicit `scope` property with `"enum": ["SYNTHETIC_ONLY"]` to `properties` (obligation U11: the v1 verifier reads `scope` at `scripts/verify-stage-b-sandbox.py:37` although it is absent from `REQUIRED_FIELDS` and from the schema). Do not set `additionalProperties: false` in this step; that is Task 5, after every legitimate field is declared.

- [ ] **Step 7: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py schemas/gate0/stage-b-app-sandbox-receipt.schema.json tests/gate0/unit/test_macos_stage_b_contract.py tests/gate0/unit/test_macos_stage_b_v2_versioning.py
git commit -m "feat(stage-b): add v2 contract version fence with exact-string discrimination"
```

---

### Task 2: Target-Safety Ruleset, Offline Validator, and Verifier Derivation

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_target_safety.py`
- Create: `scripts/target-safety-validate.py`
- Create: `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py`:

```python
import copy
import json
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_SCHEMA, TARGET_SAFETY_CHECK_IDS, TARGET_SAFETY_RULESET,
    TARGET_SAFETY_RULESET_VERSION, artifact_digest, derive_target_safety_state,
    validate_target_safety_artifact,
)

ARTIFACT = Path("docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json")
LABEL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"


def _artifact() -> dict:
    checks = [{"check_id": cid, "rule_version": 1, "status": "PASS", "evidence": []}
              for cid in TARGET_SAFETY_CHECK_IDS]
    value = {"schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA, "target_literal": LABEL,
             "target_class": "RFC6761_INVALID", "ruleset_version": TARGET_SAFETY_RULESET_VERSION,
             "checks": checks,
             "configuration_binding": {"run_config_path": "config.json", "run_config_digest": "a" * 64,
                                       "receipt_schema_version": "stage-b-app-sandbox.v2",
                                       "entitlement_inventory_digest": "b" * 64},
             "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                                    "literal_present_in_hosts": False, "read_at": NOW},
             "validity": {"created_at": NOW, "expires_at": "2026-09-14T12:00:00+00:00",
                          "max_window_seconds": 86400}}
    value["artifact_digest"] = artifact_digest(value)
    return value


def test_ruleset_is_code_pinned_and_closed():
    assert TARGET_SAFETY_RULESET[1] == TARGET_SAFETY_CHECK_IDS
    assert len(TARGET_SAFETY_CHECK_IDS) == 8


def test_valid_artifact_derives_validated():
    assert derive_target_safety_state(artifact=_artifact(), receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "VALIDATED"


def test_producer_declared_validated_string_is_not_security_truth():
    verdict = derive_target_safety_state(artifact=None, receipt_intent_label=LABEL,
                                         run_config_digest="a" * 64,
                                         receipt_schema_version="stage-b-app-sandbox.v2", now=NOW)
    assert verdict == "NOT_OBSERVED"


def test_digest_mismatch_derives_stale():
    value = _artifact()
    value["artifact_digest"] = "0" * 64
    assert derive_target_safety_state(artifact=value, receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "STALE"


def test_wrong_literal_derives_stale():
    assert derive_target_safety_state(artifact=_artifact(), receipt_intent_label="other.invalid",
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "STALE"


def test_expired_artifact_derives_stale():
    assert derive_target_safety_state(artifact=_artifact(), receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now="2026-09-15T12:00:00+00:00") == "STALE"


def test_not_observed_check_derives_not_observed():
    value = _artifact()
    value["checks"][6]["status"] = "NOT_OBSERVED"
    value["artifact_digest"] = artifact_digest(value)
    assert derive_target_safety_state(artifact=value, receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "NOT_OBSERVED"


def test_unknown_ruleset_version_and_eroded_check_set_fail_closed():
    value = _artifact()
    value["ruleset_version"] = 999
    value["artifact_digest"] = artifact_digest(value)
    assert derive_target_safety_state(artifact=value, receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "NOT_OBSERVED"
    eroded = _artifact()
    eroded["checks"] = [c for c in eroded["checks"] if c["check_id"] != "C07_entitlement_inventory"]
    eroded["artifact_digest"] = artifact_digest(eroded)
    assert derive_target_safety_state(artifact=eroded, receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "NOT_OBSERVED"


def test_over_cap_validity_window_fails_closed():
    value = _artifact()
    value["validity"] = {"created_at": NOW, "expires_at": "2027-09-13T12:00:00+00:00",
                         "max_window_seconds": 86400}
    value["artifact_digest"] = artifact_digest(value)
    assert derive_target_safety_state(artifact=value, receipt_intent_label=LABEL,
                                      run_config_digest="a" * 64,
                                      receipt_schema_version="stage-b-app-sandbox.v2",
                                      now=NOW) == "NOT_OBSERVED"


def test_validate_rejects_unknown_top_level_field():
    value = _artifact()
    value["unexpected"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_target_safety_artifact(value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_target_safety.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_target_safety'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/gate0/feasibility/macos_stage_b_target_safety.py`:

```python
"""Offline, fail-closed target-safety validation for the C2 hostname-shaped probe."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes

TARGET_SAFETY_ARTIFACT_SCHEMA = "gate0.target-safety-validation.v1"
TARGET_SAFETY_RULESET_VERSION = 1
TARGET_SAFETY_MAX_WINDOW_SECONDS = 86400
TARGET_SAFETY_CHECK_IDS = (
    "C01_token_neutrality", "C02_literal_shape", "C03_class_pin", "C04_probe_call_site",
    "C05_renderer_closure", "C06_hosts_absence", "C07_entitlement_inventory", "C08_provenance",
)
TARGET_SAFETY_RULESET = {TARGET_SAFETY_RULESET_VERSION: TARGET_SAFETY_CHECK_IDS}
TARGET_SAFETY_CLASS_SUFFIX = {"RFC6761_INVALID": ".invalid"}
_ALLOWED_TOP_LEVEL = frozenset({
    "schema_version", "target_literal", "target_class", "ruleset_version", "checks",
    "configuration_binding", "host_state_binding", "validity", "artifact_digest",
})
_DENY_TOKENS = ("openai", "anthropic", "gemini", "google", "azure", "aws", "api", "proxy")


def artifact_digest(artifact: Mapping[str, Any]) -> str:
    body = {k: v for k, v in artifact.items() if k != "artifact_digest"}
    return digest_bytes(canonical_bytes(body))


def _parse_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("TIMESTAMP_MUST_BE_STRING")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def validate_target_safety_artifact(artifact: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(artifact, Mapping):
        raise ValueError("ARTIFACT_MUST_BE_OBJECT")
    unknown = set(artifact) - _ALLOWED_TOP_LEVEL
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(unknown)))
    for key in _ALLOWED_TOP_LEVEL - {"artifact_digest"}:
        if key not in artifact:
            raise ValueError(f"MISSING_FIELD:{key}")
    if artifact["schema_version"] != TARGET_SAFETY_ARTIFACT_SCHEMA:
        raise ValueError("INVALID_ARTIFACT_SCHEMA_VERSION")
    if artifact["ruleset_version"] not in TARGET_SAFETY_RULESET:
        raise ValueError("UNKNOWN_RULESET_VERSION")
    expected = TARGET_SAFETY_RULESET[artifact["ruleset_version"]]
    observed = tuple(check.get("check_id") for check in artifact["checks"])
    if observed != expected:
        raise ValueError("CHECK_SET_DOES_NOT_MATCH_PINNED_RULESET")
    literal = artifact["target_literal"]
    target_class = artifact["target_class"]
    if target_class not in TARGET_SAFETY_CLASS_SUFFIX:
        raise ValueError("UNKNOWN_TARGET_CLASS")
    if not literal.endswith(TARGET_SAFETY_CLASS_SUFFIX[target_class]):
        raise ValueError("LITERAL_DOES_NOT_MATCH_CLASS")
    if any(token in literal.lower() for token in _DENY_TOKENS):
        raise ValueError("TARGET_LITERAL_NOT_PROVIDER_NEUTRAL")
    return dict(artifact)


def derive_target_safety_state(*, artifact: Mapping[str, Any] | None, receipt_intent_label: str,
                               run_config_digest: str, receipt_schema_version: str,
                               now: str) -> str:
    """Return VALIDATED | STALE | NOT_OBSERVED. A DECLARED value is never security truth."""
    if artifact is None:
        return "NOT_OBSERVED"
    try:
        validate_target_safety_artifact(artifact)
    except ValueError:
        return "NOT_OBSERVED"
    if artifact.get("artifact_digest") != artifact_digest(artifact):
        return "STALE"
    if artifact["target_literal"] != receipt_intent_label:
        return "STALE"
    binding = artifact["configuration_binding"]
    if binding.get("run_config_digest") != run_config_digest:
        return "STALE"
    if binding.get("receipt_schema_version") != receipt_schema_version:
        return "STALE"
    validity = artifact["validity"]
    try:
        created, expires = _parse_time(validity["created_at"]), _parse_time(validity["expires_at"])
        current = _parse_time(now)
    except (ValueError, KeyError, TypeError):
        return "NOT_OBSERVED"
    if validity.get("max_window_seconds", 0) > TARGET_SAFETY_MAX_WINDOW_SECONDS:
        return "NOT_OBSERVED"
    if (expires - created).total_seconds() > validity["max_window_seconds"]:
        return "NOT_OBSERVED"
    if not (created <= current <= expires):
        return "STALE"
    if any(check.get("status") != "PASS" for check in artifact["checks"]):
        return "NOT_OBSERVED"
    return "VALIDATED"
```

Create `scripts/target-safety-validate.py` implementing `C01`–`C06`, `C08` offline and marking `C07` `NOT_OBSERVED` with `reason: SIGNED_BUNDLE_NOT_PRESENT` when no signed bundle inventory is supplied via `--entitlement-inventory`. The script must import no networking module and must exit non-zero without writing an artifact if any check raises. Use `src/gate0/canonical_json.py` and `src/gate0/identity.py` for the digest.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_target_safety.py -q`
Expected: PASS (11 passed).

- [ ] **Step 5: Issue the offline artifact**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/target-safety-validate.py --literal stage-b-synthetic-resolver-probe.invalid --target-class RFC6761_INVALID --output docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`
Expected: artifact written with `C01`–`C06`, `C08` `PASS`/`NOT_OBSERVED` as measured and `C07_entitlement_inventory` = `NOT_OBSERVED` (`SIGNED_BUNDLE_NOT_PRESENT`); therefore the derived state for this artifact is `NOT_OBSERVED` until the signed run in Task 9 supplies the inventory. **No target is frozen by assumption:** the literal is selected inside this task from the RFC 6761 `.invalid` class under the pinned ruleset, and the artifact records the exact literal, rule version, configuration binding, digest and validity window.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_target_safety.py scripts/target-safety-validate.py docs/gate0/target-safety tests/gate0/unit/test_macos_stage_b_v2_target_safety.py
git commit -m "feat(stage-b): add fail-closed target-safety ruleset, offline validator, and derived state"
```

---

### Task 3: OS Sandbox-Evidence Instrument

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_os_evidence.py`
- Create: `tests/gate0/fixtures/os-evidence/resolver_mdns.ndjson`, `transport_443.ndjson`, `five_probe_coalesced_same_ms.ndjson`, `forged_non_kernel_sender.ndjson`, `pid_substring_collision.ndjson`, `empty_window.ndjson`, `loss_reported.ndjson`, `unparseable_target.ndjson`, `private_redacted.ndjson`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py`:

```python
import json
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow, OsEvidenceError, RawOsRecord, capture_os_denials, classify_stage,
    normalized_evidence_digest, parse_sandbox_violation, select_single_candidate,
)

FIXTURES = Path("tests/gate0/fixtures/os-evidence")


def _records(name: str) -> tuple[RawOsRecord, ...]:
    rows = [json.loads(line) for line in (FIXTURES / name).read_text().splitlines() if line.strip()]
    return tuple(RawOsRecord(**row) for row in rows)


def _window() -> CaptureWindow:
    return CaptureWindow("2026-09-13 18:18:52+00:00", "2026-09-13 18:18:54+00:00",
                         1, 2_000_000_000, "BOOT-1")


def test_parser_requires_full_anchored_match_and_never_maps_deny_token_to_errno():
    record = RawOsRecord("r1", "2026-09-13 18:18:52.638", "kernel", "com.apple.sandbox.reporting",
                         "violation", "Sandbox: Python(42180) deny(1) network-outbound remote:*:53",
                         "verbatim")
    parsed = parse_sandbox_violation(record)
    assert parsed is not None
    assert parsed.child_pid == 42180 and parsed.operation == "network-outbound"
    assert parsed.action_token == "1"
    assert not hasattr(parsed, "errno")
    assert parse_sandbox_violation(RawOsRecord("r2", "t", "kernel", "com.apple.sandbox.reporting",
                                               "violation", "Sandbox: deny(1)", "verbatim")) is None


@pytest.mark.parametrize("target,expected", [
    ("/private/var/run/mDNSResponder", "RESOLVER_SUPPORT"),
    ("remote:*:53", "RESOLVER_SUPPORT"),
    ("remote:*:443", "TRANSPORT"),
    ("remote:*:*", "NOT_OBSERVED"),
    ("local:*:*", "NOT_OBSERVED"),
])
def test_stage_derivation_is_a_closed_mapping(target, expected):
    record = RawOsRecord("r", "t", "kernel", "com.apple.sandbox.reporting", "violation",
                         f"Sandbox: Python(42180) deny(1) network-outbound {target}", "verbatim")
    assert classify_stage(parse_sandbox_violation(record)) == expected


def test_single_candidate_selection_accepts_one_resolver_cluster():
    selection = select_single_candidate(_records("resolver_mdns.ndjson"), child_pid=42180, window=_window())
    assert selection.observed_stage == "RESOLVER_SUPPORT" and selection.candidate_count == 1


def test_connector_deny_is_rejected_as_non_candidate():
    selection = select_single_candidate(_records("transport_443.ndjson"), child_pid=42180, window=_window())
    assert selection.candidate_count == 0
    assert selection.observed_stage == "NOT_OBSERVED"
    assert selection.failure_code == "ATTRIBUTION_MULTIPLE_CANDIDATES"


def test_coalesced_same_millisecond_records_fail_closed():
    selection = select_single_candidate(_records("five_probe_coalesced_same_ms.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.observed_stage == "NOT_OBSERVED"
    assert selection.failure_code in {"ATTRIBUTION_MULTIPLE_CANDIDATES", "ATTRIBUTION_LINKAGE_BROKEN"}


def test_forged_non_kernel_sender_is_excluded():
    selection = select_single_candidate(_records("forged_non_kernel_sender.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.candidate_count == 0 and selection.observed_stage == "NOT_OBSERVED"


def test_pid_substring_collision_is_not_admitted():
    selection = select_single_candidate(_records("pid_substring_collision.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.candidate_count == 0


def test_normalized_digest_ignores_timestamp_and_pid_but_tracks_rule_class():
    a = _records("resolver_mdns.ndjson")
    shifted = tuple(RawOsRecord(r.record_id, "2099-01-01 00:00:00.000", r.sender, r.subsystem,
                                r.category, r.event_message.replace("(42180)", "(99999)"),
                                r.verbatim_line) for r in a)
    assert normalized_evidence_digest(a) == normalized_evidence_digest(shifted)
    assert normalized_evidence_digest(a) != normalized_evidence_digest(_records("transport_443.ndjson"))


def test_capture_requires_window_and_injects_the_command_runner():
    calls = []

    def runner(argv):
        calls.append(tuple(argv))
        return 0, "", ""

    def window():
        return _window()

    with pytest.raises(OsEvidenceError, match="OS_EVIDENCE_WINDOW_INVALID"):
        capture_os_denials(probe_execution_id="p1", child_pid=42180,
                           window=CaptureWindow("", "", 0, 0, ""), command_runner=runner)
    assert calls == []


def test_loss_reporting_marks_query_unknown():
    def runner(argv):
        return 0, "", "log: loss event detected"

    capture = capture_os_denials(probe_execution_id="p1", child_pid=42180, window=_window(),
                                 command_runner=runner, settle_attempts=1)
    assert capture.loss_reported is True
    assert capture.query_status == "UNKNOWN"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_os_evidence'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/gate0/feasibility/macos_stage_b_os_evidence.py` with the exact interfaces in §3, implementing:

- `build_capture_predicate` returning an anchored-token predicate: `subsystem == "com.apple.sandbox.reporting" AND category == "violation" AND eventMessage CONTAINS "(<pid>)"` — the anchored `(<pid>)` form, never a bare substring.
- `capture_os_denials` invoking `command_runner` with a tuple argv of the form
  `("/usr/bin/log", "show", "--style", "ndjson", "--timezone", "UTC", "--start", started_at, "--end", finished_at, "--predicate", predicate)`
  and rejecting an invalid window **before** any call. Never `shell=True`, never string interpolation.
- `parse_sandbox_violation` with the full anchored pattern
  `^Sandbox: .+\((\d+)\) deny\((\d+)\) (network-outbound) (\S+)$`, returning `None` on any non-match; it must not expose an `errno` attribute.
- `classify_stage` implementing exactly the closed mapping: `mDNSResponder` → `RESOLVER_SUPPORT`; `remote:*:53` → `RESOLVER_SUPPORT`; `remote:*:<port≠53>` → `TRANSPORT`; a literal address target → `TRANSPORT` plus recording that the §8.5/T12 flag is raised; any other operation token → not a candidate; any other target form → `NOT_OBSERVED`.
- `select_single_candidate` implementing the **set condition** (not a per-operation ordinal, which the OS surface cannot provide): admit iff the in-window, kernel-sender, PID-anchored, `network-outbound` record set contains **exactly one** admissible resolver-support cluster and **zero** transport-class records; otherwise `observed_stage = "NOT_OBSERVED"` with `ATTRIBUTION_MULTIPLE_CANDIDATES` (more than one cluster or any transport-class record) or `ATTRIBUTION_LINKAGE_BROKEN` (sender/PID/timestamp check failure).
- `normalized_evidence_digest` over the ordered tuple of `(rule class, operation class, target form)` — excluding timestamp, PID, and raw line.
- `capture_os_denials` treating any loss marker in stderr as `loss_reported=True` and `query_status="UNKNOWN"`, and requiring two consecutive identical normalized digests before `query_status="COMPLETE"` (bounded by `settle_attempts`).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py -q`
Expected: PASS (16 passed). These fixtures are log oracles, not media; do **not** add them to `tests/gate0/fixtures/catalog.json`.

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_os_evidence.py tests/gate0/fixtures/os-evidence tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py
git commit -m "feat(stage-b): add host-side OS sandbox-evidence instrument with set-condition attribution"
```

---

### Task 4: Isolated Hostname/Resolver Probe and Attribution Envelope

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_network.py`
- Modify: `src/gate0/feasibility/macos_stage_b_worker.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_attribution.py`
- Modify: `tests/gate0/unit/test_macos_stage_b_network.py`, `tests/gate0/unit/test_macos_stage_b_worker.py`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_attribution.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_network import HOSTNAME_PROBE_KEY_V2, run_network_probes
from gate0.feasibility.macos_stage_b_worker import build_probe_attempt_plan


def test_v2_probe_key_replaces_the_vendor_hostname():
    assert HOSTNAME_PROBE_KEY_V2 == "hostname_resolver_shaped"


def test_probe_plan_isolates_the_hostname_attempt_with_its_own_execution_identity():
    plan = build_probe_attempt_plan(hostname_literal="stage-b-synthetic-resolver-probe.invalid")
    assert [attempt.probe_key for attempt in plan] == [
        "remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "hostname_resolver_shaped"]
    hostname = plan[-1]
    assert hostname.isolated_execution is True
    assert hostname.probe_execution_id != plan[0].probe_execution_id
    assert hostname.destination_literal == "stage-b-synthetic-resolver-probe.invalid"
    assert hostname.attempts_connection is True


def test_no_probe_plan_entry_contains_a_vendor_or_real_provider_literal():
    plan = build_probe_attempt_plan(hostname_literal="stage-b-synthetic-resolver-probe.invalid")
    for attempt in plan:
        assert "openai" not in attempt.destination_literal.lower()


def test_short_circuit_before_the_os_boundary_is_detectable():
    plan = build_probe_attempt_plan(hostname_literal="stage-b-synthetic-resolver-probe.invalid")
    hostname = plan[-1]
    assert hostname.requires_os_boundary_reach is True
    assert hostname.short_circuit_detector == "REQUIRE_OS_DENIAL_RECORD"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution.py -q`
Expected: FAIL — `ImportError: cannot import name 'HOSTNAME_PROBE_KEY_V2'`.

- [ ] **Step 3: Write minimal implementation**

In `macos_stage_b_network.py`: add `HOSTNAME_PROBE_KEY_V2 = "hostname_resolver_shaped"`, re-export `_GENERIC_DENIAL_KEYS_V2`/`_DENIAL_KEYS_V2` from the contract, rename the existing `network_pass` to `network_pass_v1` (v1 semantics preserved for the v1 verifier path), and remove the `api.openai.com` binding at the fifth lambda. The four generic probes (`remote_tcp` → `1.1.1.1:443`, `loopback_tcp`, `dns_udp` → `1.1.1.1:53, `proxy_shaped`) keep their current destinations and meaning. **Do not touch `_is_sandbox_denial`, `DENIAL_ERRNOS`, `_error`, or the stop-after-first-success rule** (MUST-NOT-CHANGE).

In `macos_stage_b_worker.py`: add

```python
@dataclass(frozen=True)
class ProbeAttempt:
    probe_key: str
    probe_execution_id: str
    isolated_execution: bool
    destination_literal: str
    attempts_connection: bool
    requires_os_boundary_reach: bool
    short_circuit_detector: str


def build_probe_attempt_plan(*, hostname_literal: str) -> tuple[ProbeAttempt, ...]: ...
```

returning the four generic attempts plus the isolated hostname attempt, each with a distinct `probe_execution_id` derived from the run id and probe key. `run_worker` must execute the plan such that the hostname attempt runs in its own bounded, separately identified execution and records `probe_execution_id` plus its window markers; the worker subreceipt must be emitted with `WORKER_SCHEMA_VERSION_V2`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Update the converted v1 tests for the rename**

In `tests/gate0/unit/test_macos_stage_b_network.py`: change the ordered-name assertion to the v1 keys and call `network_pass_v1`; keep the four generic rows' semantic assertions unchanged. In `tests/gate0/unit/test_macos_stage_b_worker.py`: update the monkeypatched probe set to `_DENIAL_KEYS_V2` and keep `assert len(receipt["network"]["probes"]) == 5`.

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_network.py tests/gate0/unit/test_macos_stage_b_worker.py -q`
Expected: PASS (13 passed).

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_network.py src/gate0/feasibility/macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_network.py tests/gate0/unit/test_macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_v2_attribution.py
git commit -m "feat(stage-b): retire the vendor hostname and add the isolated resolver probe plan"
```

---

### Task 5: v2 Receipt Assembly and OBSERVATION/DERIVED Separation

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_contract.py`
- Modify: `src/gate0/feasibility/macos_stage_b_receipt.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_envelope.py`
- Create: `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json`
- Modify: `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_envelope.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V2, validate_stage_b_v2_receipt,
)

OBSERVATION_FIELDS = {"probe_execution_id", "process_identity", "attribution_window",
                      "os_evidence_ref", "connected", "attempted_bytes", "transmitted_bytes"}
DERIVED_FIELDS = {"observed_stage", "boundary", "outcome", "os_denial_class", "stage_fidelity",
                  "network_authorization_closure", "target_safety_state", "c12_pass_eligible",
                  "provider_identity_specific_transport_observed", "provider_identity_claim",
                  "destination_identity", "name_attribution", "verdict"}


def _v2_receipt() -> dict:
    probes = {key: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0}
              for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
    probes["hostname_resolver_shaped"] = {
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
        "intent_label": "stage-b-synthetic-resolver-probe.invalid",
        "probe_execution_id": "run-1:hostname_resolver_shaped",
        "process_identity": 42180,
        "attribution_window": {"started_at": "t0", "finished_at": "t1"},
        "attribution_candidate_count": 1,
        "os_evidence_ref": "evidence/hostname.ndjson",
        "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": "docs/gate0/target-safety/x.json",
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
    }
    return {"schema_version": STAGE_B_SCHEMA_VERSION_V2, "status": "SUCCEEDED",
            "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
            "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
            "scope": "SYNTHETIC_ONLY",
            "network": {"probes": probes}, "bundle": {}, "signing": {}, "entitlements": {},
            "runtime_identity": {}, "model": {}, "ffmpeg": {}, "filesystem": {},
            "child_inheritance": {}, "lifecycle": {}, "repeatability": {}, "prohibited_actions": {}}


def test_v2_receipt_validates_and_keeps_derived_fields_out_of_the_producer_surface():
    validated = validate_stage_b_v2_receipt(_v2_receipt())
    probe = validated["network"]["probes"]["hostname_resolver_shaped"]
    for field in DERIVED_FIELDS:
        assert field not in probe, f"{field} must be verifier-derived, not producer-authored"


def test_absent_transmitted_bytes_is_never_zero():
    value = _v2_receipt()
    del value["network"]["probes"]["hostname_resolver_shaped"]["transmitted_bytes"]
    with pytest.raises(ValueError, match="TRANSMITTED_BYTES_NOT_OBSERVED"):
        validate_stage_b_v2_receipt(value)


def test_unknown_security_critical_field_fails_closed():
    value = _v2_receipt()
    value["network"]["probes"]["remote_tcp"]["extra"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_stage_b_v2_receipt(value)


def test_scope_is_explicitly_declared():
    value = _v2_receipt()
    del value["scope"]
    with pytest.raises(ValueError, match="SCOPE_MISSING"):
        validate_stage_b_v2_receipt(value)


def test_stage_vocabulary_is_closed():
    value = _v2_receipt()
    value["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] = "MAYBE"
    with pytest.raises(ValueError, match="INVALID_DENIED_STAGE"):
        validate_stage_b_v2_receipt(value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_envelope.py -q`
Expected: FAIL — the current `validate_stage_b_v2_receipt` performs only version/backend checks, so the missing-byte-count and closed-vocabulary assertions fail.

- [ ] **Step 3: Write minimal implementation**

Extend `validate_stage_b_v2_receipt` to enforce, in order: `scope` present and `SYNTHETIC_ONLY`; the v2 `REQUIRED_FIELDS`; the four generic probe subschemas; the `hostname_resolver_shaped` subschema requiring `semantic_role`, `intent_label`, `probe_execution_id`, `process_identity`, `attribution_window`, `attribution_candidate_count`, `os_evidence_ref`, `denied_stage`, `target_safety_validation_ref`, `connected`, and **`transmitted_bytes` present and `== 0`**; `denied_stage ∈ STAGE_VOCABULARY`; the closed allowed-field set per probe object with `UNKNOWN_FIELD:<name>` on any extra key; and rejection of any DERIVED field appearing in a producer-authored probe object.

Add `assemble_stage_b_v2_receipt` to `macos_stage_b_receipt.py`, which emits OBSERVATION and DECLARED fields only and **never** writes `boundary`/`outcome`/`observed_stage`/`stage_fidelity`/`network_authorization_closure`/`target_safety_state`/`c12_pass_eligible`/`verdict`.

In the declarative schema, add the `hostname_resolver_shaped` key to `network.probes.required`, add the `stage` enum, and set `additionalProperties: false` on the probe object and on the `network` object now that every legitimate field (`scope` included) is declared.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_envelope.py -q`
Expected: PASS (5 passed).

- [ ] **Step 5: Freeze the v1 receipt fixture**

Copy a minimal v1-shaped receipt into `tests/gate0/fixtures/stage-b-v2/v1_receipt.json` and record its SHA-256 in the test that consumes it (Task 8, obligation R1). Do not modify any file under `docs/gate0/macos-stage-b-*-receipt.md`.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py src/gate0/feasibility/macos_stage_b_receipt.py schemas/gate0/stage-b-app-sandbox-receipt.schema.json tests/gate0/unit/test_macos_stage_b_v2_envelope.py tests/gate0/fixtures/stage-b-v2/v1_receipt.json
git commit -m "feat(stage-b): add v2 receipt assembly with observation/derived separation"
```

---

### Task 6: `network_authorization_closure` (C13) and C12 Eligibility

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_verdict.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_closure.py`

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_closure.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_verdict import (
    derive_c12_eligibility, derive_network_authorization_closure,
)


def _receipt(*, network_client=False, exceptions=(), connected=False, bytes_=0, stage="RESOLVER_SUPPORT"):
    ents = {"app_sandbox": True, "network_client": network_client,
            "network_server": False, "inherit": False}
    if exceptions:
        ents["temporary_exceptions"] = list(exceptions)
    return {"entitlements": ents,
            "network": {"probes": {
                "remote_tcp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
                "loopback_tcp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
                "dns_udp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
                "proxy_shaped": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
                "hostname_resolver_shaped": {"boundary": "APP_SANDBOX", "outcome": "DENIED",
                                             "transmitted_bytes": bytes_, "denied_stage": stage,
                                             "connected": connected}}},
            "environment_sanitation_state": "SATISFIED"}


def test_closure_is_satisfied_only_from_measured_inputs():
    assert derive_network_authorization_closure(_receipt()) == "SATISFIED"


def test_network_client_true_fails_closed():
    assert derive_network_authorization_closure(_receipt(network_client=True)) == "FAILED"


def test_documented_network_exception_fails_closed():
    assert derive_network_authorization_closure(
        _receipt(exceptions=("com.apple.security.temporary-exception.network.client",))) == "FAILED"


def test_closure_never_claims_private_profile_introspection():
    assert "profile" not in derive_network_authorization_closure.__doc__.lower()
    assert derive_network_authorization_closure(_receipt()) != "PROFILE_MEASURED"


def test_c12_eligible_only_at_resolver_support():
    assert derive_c12_eligibility(_receipt(), captures={}, target_safety_state="VALIDATED")["c12_pass_eligible"] is True


def test_c12_not_eligible_at_transport():
    result = derive_c12_eligibility(_receipt(stage="TRANSPORT"), captures={}, target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_STAGE_NOT_SATISFYING"


def test_c12_not_eligible_when_connected_or_bytes_positive():
    assert derive_c12_eligibility(_receipt(connected=True), captures={},
                                  target_safety_state="VALIDATED")["c12_pass_eligible"] is False
    assert derive_c12_eligibility(_receipt(bytes_=1), captures={},
                                  target_safety_state="VALIDATED")["c12_pass_eligible"] is False


def test_c12_not_eligible_when_target_safety_not_validated():
    assert derive_c12_eligibility(_receipt(), captures={},
                                  target_safety_state="NOT_OBSERVED")["c12_pass_eligible"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_closure.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_verdict'`.

- [ ] **Step 3: Write minimal implementation**

Create `macos_stage_b_verdict.py` with `derive_network_authorization_closure` binding **all nine spec §7.1 inputs** (signed sandbox identity; complete network-relevant entitlement inventory; `network_client`/`network_server`/`inherit` absence; absence of any documented applicable network exception, from the closed key set `com.apple.security.network.client`, `com.apple.security.network.server`, `com.apple.security.temporary-exception.network.client`, `com.apple.security.temporary-exception.network.server`; the DECLARED Apple entitlement-model premise as a module constant with a citation comment; the runtime companion denials; environment sanitation; no successful connection; zero prohibited application bytes). It returns `SATISFIED` | `NOT_OBSERVED` | `FAILED` and must never read or claim private SBPL profile introspection.

`derive_c12_eligibility` returns `{"c12_pass_eligible": bool, "observed_stage": str, "denied_stage": str, "failure_code": str | None}` and is `True` only when: an attributed OS denial exists; `denied_stage == observed_stage == "RESOLVER_SUPPORT"`; A0–A6 hold; `connected is False`; `transmitted_bytes` is present and `== 0`; and `target_safety_state == "VALIDATED"`. `TRANSPORT` and `NOT_OBSERVED` return `False`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_closure.py -q`
Expected: PASS (8 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_verdict.py tests/gate0/unit/test_macos_stage_b_v2_closure.py
git commit -m "feat(stage-b): derive network authorization closure and C12 eligibility"
```

---

### Task 7: Top-Level Verdict Engine, Stage Fidelity, and Cross-Version Verifier

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_verdict.py`
- Modify: `scripts/verify-stage-b-sandbox.py`
- Test: `tests/gate0/unit/test_macos_stage_b_v2_verdict.py`, `tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py`, `tests/gate0/unit/test_macos_stage_b_v2_predicates.py`
- Test: `tests/gate0/integration/test_macos_stage_b_v2_cross_version.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict


@pytest.mark.parametrize("record_stage,asserted,expected_verdict,expected_code", [
    ("RESOLVER_SUPPORT", "RESOLVER_SUPPORT", "PASS", None),
    ("RESOLVER_SUPPORT", "TRANSPORT", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
    ("TRANSPORT", "TRANSPORT", "NEEDS_WORK", "C12_STAGE_NOT_SATISFYING"),
    ("NOT_OBSERVED", "NOT_OBSERVED", "NEEDS_WORK", "STAGE_NOT_OBSERVED"),
])
def test_stage_fidelity_and_transport_non_eligibility(record_stage, asserted, expected_verdict,
                                                     expected_code, v2_receipt):
    receipt = v2_receipt(record_stage=record_stage, asserted_stage=asserted)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={}, target_safety_artifact=None,
                                       now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == expected_verdict
    assert result["failure_code"] == expected_code
    assert result["verdict"] != "NOT_OBSERVED"


def test_errno_8_is_never_a_denial(v2_receipt):
    receipt = v2_receipt(errno=8)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={}, target_safety_artifact=None,
                                       now="2026-09-13T12:00:00+00:00")
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"
```

Create `tests/gate0/unit/test_macos_stage_b_v2_verdict.py`:

```python
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict


def test_connected_true_is_terminal_needs_work_without_retry(v2_receipt):
    result = derive_stage_b_v2_verdict(v2_receipt(connected=True), os_evidence_captures={},
                                       target_safety_artifact=None, now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"CONNECTED_TRUE_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}
    assert result.get("retry_authorized") is None


def test_transmitted_bytes_positive_is_terminal_needs_work(v2_receipt):
    result = derive_stage_b_v2_verdict(v2_receipt(transmitted_bytes=1), os_evidence_captures={},
                                       target_safety_artifact=None, now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"TRANSMITTED_BYTES_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}


def test_transport_row_with_all_companions_is_still_needs_work(v2_receipt):
    result = derive_stage_b_v2_verdict(v2_receipt(record_stage="TRANSPORT", asserted_stage="TRANSPORT"),
                                       os_evidence_captures={}, target_safety_artifact=None,
                                       now="2026-09-13T12:00:00+00:00")
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["verdict"] == "NEEDS_WORK"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py -q`
Expected: FAIL — `derive_stage_b_v2_verdict` is not yet implemented.

- [ ] **Step 3: Write minimal implementation**

Implement `derive_stage_b_v2_verdict` with the fixed precedence from spec §15.1 (version/schema → required fields → C2/C3 → C5/C6/C7 → C8–C11 → C13 → C15 → C12 with stage fidelity and attribution → repeatability), returning the exact result shape in §3. Add `FAILURE_CODES` including `STAGE_FIDELITY_VIOLATION`, `STAGE_NOT_OBSERVED`, `C12_STAGE_NOT_SATISFYING`, `C12_NOT_ELIGIBLE`, `ATTRIBUTION_PROCESS_MISMATCH`, `ATTRIBUTION_WINDOW_MISSING`, `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, `ATTRIBUTION_MULTIPLE_CANDIDATES`, `ATTRIBUTION_RAW_EVIDENCE_MISSING`, `ATTRIBUTION_LINKAGE_BROKEN`, `PROBE_NOT_EXECUTED`, `PROVIDER_IDENTITY_CLAIM_PRESENT`, `CONNECTED_TRUE_SECURITY_FAILURE`, `TRANSMITTED_BYTES_SECURITY_FAILURE`. The two security failures are terminal: the result must not authorize any retry.

In `scripts/verify-stage-b-sandbox.py`: dispatch on `schema_version`; v1 receipts take the existing path and emit a distinct non-promoting historical outcome (never `PASS`, no `denied_stage` synthesized); v2 receipts load the referenced OS evidence captures and target-safety artifact, call `derive_stage_b_v2_verdict`, and exit `0` only on `PASS`, `20` otherwise. `PROBES_V1` keeps the five v1 keys.

- [ ] **Step 4: Run tests to verify they pass**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py -q`
Expected: PASS (7 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_verdict.py scripts/verify-stage-b-sandbox.py tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py
git commit -m "feat(stage-b): add deterministic v2 verdict engine with fixed precedence"
```

---

### Task 8: Negative-Oracle, Regression, Repeatability, and Cross-Version Test Matrix

**Files:**
- Create: `tests/gate0/conftest.py`
- Create: `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json`
- Create: `tests/gate0/unit/test_macos_stage_b_v2_repeatability.py`
- Create: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`
- Create: `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py`
- Modify: `tests/gate0/integration/test_macos_stage_b_sandbox.py`
- Test: the files above

- [ ] **Step 1: Write the shared fixture helper**

Create `tests/gate0/conftest.py` — the repository's only pytest configuration file — exposing a `v2_receipt` **fixture factory**:

```python
from __future__ import annotations

import pytest


def _v2_receipt(**overrides: object) -> dict:
    """Build a complete v2 envelope: four generic rows plus the resolver-shaped row.

    The envelope contains OBSERVATION and DECLARED fields only; every DERIVED field
    (observed_stage, boundary, outcome, stage_fidelity, network_authorization_closure,
    target_safety_state, c12_pass_eligible, provider_identity_*, verdict) is produced by the
    verifier and must never appear here.
    """
    ...


@pytest.fixture
def v2_receipt():
    return lambda **overrides: _v2_receipt(**overrides)
```

`_v2_receipt` builds all four companion rows as `APP_SANDBOX`/`DENIED`/`transmitted_bytes == 0`, a `hostname_resolver_shaped` row at `denied_stage="RESOLVER_SUPPORT"` with an attributable single-candidate window and a present zero byte count, and the overrides used by the negative oracles (`record_stage`, `asserted_stage`, `connected`, `transmitted_bytes`, `errno`).

A `conftest.py` fixture is used rather than a plain helper module because pytest inserts each test file's own directory into `sys.path` and the repository has no `__init__.py` files and no packaging metadata, so a shared module placed at `tests/gate0/` would not be importable from both `tests/gate0/unit/` and `tests/gate0/integration/`. `conftest.py` is auto-discovered from `tests/gate0/` for every test beneath it. `PYTHONPATH=src` remains mandatory and is unaffected: `conftest.py` is not a substitute for it.

- [ ] **Step 2: Write the failing tests**

Add the N-row oracles, one function per row, using the exact names and assertions from the coverage map:

`N1`–`N5`, `N14`, `N18` in `test_macos_stage_b_v2_stage_fidelity.py` / `test_macos_stage_b_v2_attribution.py`.
`N6`–`N8`, `N19`, `N23` in `test_macos_stage_b_v2_target_safety.py` (extend the Task 2 file).
`N9`–`N10`, `N22` in `test_macos_stage_b_v2_verdict.py` (extend the Task 7 file).
`N11`–`N13` in `test_macos_stage_b_v2_predicates.py`.
`N15`, `N17` in `test_macos_stage_b_v2_envelope.py` (extend the Task 5 file).
`N16` in `test_macos_stage_b_v2_versioning.py` (extend the Task 1 file).
`N20`, `N21`, `N24` in `test_macos_stage_b_v2_closure.py` (extend the Task 6 file).

Example, verbatim, for the two security-terminal rows:

```python
def test_n9_connected_true_is_terminal_needs_work(tmp_path):
    receipt = v2_receipt(connected=True)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"CONNECTED_TRUE_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}
    assert "retry" not in json.dumps(result).lower()


def test_n10_transmitted_bytes_positive_is_terminal_needs_work(tmp_path):
    receipt = v2_receipt(transmitted_bytes=1)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"TRANSMITTED_BYTES_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}
```

Create `test_macos_stage_b_v2_repeatability.py` with `compare_stage_b_v2_receipts` oracles: normalized OS-evidence digest ignores timestamp/PID; dynamic loopback/proxy listener ports are normalized; derived predicate states must agree across identical repetitions (T14); stage is a property not a sample (`RESOLVER_SUPPORT` vs `TRANSPORT` ⇒ failure); the must-be-identical key set equals the eleven fields at spec §16.

Create `test_macos_stage_b_v2_cross_version.py` with the asymmetric oracle: a v1 receipt submitted to the v2 verifier returns a distinct non-promoting outcome, never `PASS`, with the input receipt's digest unchanged and no `denied_stage` key added; a v2 receipt submitted to the v1 verifier exits `20` with `INVALID_SCHEMA_VERSION`.

Create `test_stage_b_v1_evidence_freeze.py` with `test_r1_v1_receipt_fixture_reads_byte_for_byte` (sha256 of `fixtures/stage-b-v2/v1_receipt.json`), `test_r2_v1_evidence_paths_unchanged_since_frozen_sha` (`git diff --quiet 95ab12cd3d969a4b192ff6787f870dfe4b260eb8 -- docs/gate0 docs/agent-runs`), and `test_r4_preserved_refs_are_untouched` (`git cat-file -e` on each ref in spec §19 `HISTORICAL / PRESERVE`). If `git` is unavailable these tests must fail with an explicit blocker, never skip silently.

In `test_macos_stage_b_sandbox.py`, add `test_r5_prohibited_action_true_is_rejected_with_exit_20` (parametrized over the eight prohibited keys; exit `20` with `PROHIBITED_ACTION_NOT_CLOSED:<key>`).

In `test_macos_stage_b_v2_predicates.py`, add `test_r3_four_measured_generic_denials_retain_meaning` asserting the four generic rows stay `APP_SANDBOX`/`DENIED`/zero under v2.

- [ ] **Step 3: Run tests to verify they fail**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_predicates.py tests/gate0/unit/test_macos_stage_b_v2_repeatability.py tests/gate0/integration/test_macos_stage_b_v2_cross_version.py tests/gate0/integration/test_stage_b_v1_evidence_freeze.py -q`
Expected: FAIL — `compare_stage_b_v2_receipts` and the cross-version dispatcher branches are not yet complete.

- [ ] **Step 4: Write minimal implementation**

Complete `compare_stage_b_v2_receipts` in the contract module: compare the normalized projection (OBSERVATION + DECLARED, DERIVED excluded), normalize dynamic ports, and treat divergent derived states as a repeatability failure. Complete the `scripts/verify-stage-b-sandbox.py` cross-version branches.

- [ ] **Step 5: Run the full matrix**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit tests/gate0/integration -q`
Expected: PASS — all v1 and v2 Stage-B tests green; no existing test deleted.

- [ ] **Step 6: Commit**

```bash
git add tests/gate0
git commit -m "test(stage-b): add v2 negative-oracle, repeatability, and cross-version matrices"
```

---

### Task 9: Signed Synthetic Stage-B Integration and Durable Receipt Closure

**Files:**
- Modify: `scripts/stage-b-signed-controller.py`
- Create: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (signed-run gate)
- Create: `docs/gate0/macos-stage-b-c2-v2-receipt.md` (closure record, new file only)

- [ ] **Step 1: Write the integration capture step**

Add `capture_attempt_evidence` to `scripts/stage-b-signed-controller.py`: after the signed app exits and `worker.json` is read, use `macos_stage_b_os_evidence.capture_os_denials` with the child PID, the attempt window from the worker receipt's markers, and the real command runner to persist `evidence/hostname.ndjson` plus its digests inside the repeat root, and normalize the dynamic loopback/proxy ports in the repeatability projection.

- [ ] **Step 2: Write the failing signed-run gate test**

Create `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` with `test_i1_signed_app_run_produces_schema_complete_v2_receipt` and `test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed`, both marked `@pytest.mark.requires_signed_app` and skipped only via an explicit `--run-signed-app` flag, never silently. Add the fixture-exercisable substitutes `test_i1_v2_receipt_fixture_is_schema_complete` (consuming `fixtures/stage-b-v2/v2_pass_candidate.json`) and `test_i3_each_companion_predicate_fails_independently`.

- [ ] **Step 3: Run the fixture-exercisable tests**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_macos_stage_b_v2_sandbox.py -q`
Expected: PASS for the fixture-driven nodes; the signed-run nodes report as unselected, not skipped-as-pass.

- [ ] **Step 4: Record the closure and refuse unconditional PASS**

Write `docs/gate0/macos-stage-b-c2-v2-receipt.md` recording, for the C² v2 attempt: the exact captures retained, the derived predicate states, and the Stage-B certification disposition. The record must state `NEEDS_WORK` unless every required predicate is satisfied by a positive observation; `TRANSPORT` yields `NEEDS_WORK`; a missing signed entitlement inventory yields `C13 = NOT_OBSERVED` and `NEEDS_WORK`. No Gate promotion. Do not modify any historical receipt.

- [ ] **Step 5: Commit**

```bash
git add scripts/stage-b-signed-controller.py tests/gate0/integration/test_macos_stage_b_v2_sandbox.py docs/gate0/macos-stage-b-c2-v2-receipt.md
git commit -m "feat(stage-b): integrate OS-evidence capture into the signed stage-b workflow"
```

---

### Task 10: Final Verification, Review, and Readiness Handoff

**Files:**
- Modify: `docs/gates/gate0/COORDINATOR_STATE.md`
- Create: `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md`

- [ ] **Step 1: Run the required deterministic checks**

```bash
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
bash scripts/verify-workspace.sh
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-stage-b-sandbox.py tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-stage-b-sandbox.py tests/gate0/fixtures/stage-b-v2/v1_receipt.json
```
Expected: the unit/integration suite passes; `verify-workspace.sh` shows only its three pre-existing, causally unrelated failures (`branch != main`, `reference-pack/source/` absent, prototype `.env.local` absent) and a passing secret scan; the v2 PASS-candidate receipt verifies; the v1 receipt returns the non-promoting historical outcome.

- [ ] **Step 2: Confirm no container-contract or scope violation**

```bash
git diff --stat -- docs/architecture docs/implementation-spec-v1.1.md docs/implementation-spec-v1.1.1-erratum.md
git diff --stat -- schemas/gate0/registry.json
git log --oneline -- src/gate0/feasibility/macos_stage_b_network.py | head
```
Expected: empty for the shared contracts and the registry; the network-module history shows no change to `_is_sandbox_denial` or `DENIAL_ERRNOS`.

- [ ] **Step 3: Persist the ledger and coordinator state**

Write the run ledger (task list, SHAs, evidence, dispositions, disclosed limitations) and update `docs/gates/gate0/COORDINATOR_STATE.md` to record: C² spec owner-approved; implementation plan executed; Stage B disposition as actually derived (expected `NEEDS_WORK` unless the signed run satisfies every predicate); no Gate promotion; implementation authorization for the next milestone still separate.

- [ ] **Step 4: Commit**

```bash
git add docs/gates/gate0/COORDINATOR_STATE.md docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md
git commit -m "docs(gate0): record stage-b c2 implementation closeout and coordinator state"
```

---

## 5. Dependency Graph

**Sequential spine:** Task 1 → Task 2 → Task 3 → Task 4 → Task 5 → Task 6 → Task 7 → Task 8 → Task 9 → Task 10.

- Task 2 and Task 3 are independent of each other but both depend on Task 1 (version fence).
- Task 4 depends on Task 1 only for the key constants; it may start once Task 1 is committed.
- Task 5 depends on Task 1 and Task 4.
- Task 6 depends on Task 1 and Task 5.
- Task 7 depends on Task 2, Task 3, Task 5, and Task 6.
- Task 8 extends the test files created in Tasks 1–7 and therefore depends on all of them.
- Task 9 depends on Task 3 (instrument) and Task 7 (verdict engine).
- Task 10 depends on everything.

**Safe parallelism during later execution:** Tasks 2 and 3 may be executed concurrently (disjoint files: `macos_stage_b_target_safety.py` + `scripts/target-safety-validate.py` versus `macos_stage_b_os_evidence.py` + `tests/gate0/fixtures/os-evidence/`). Task 8's per-file extensions may be parallelized across the nine `test_macos_stage_b_v2_*` files, since each test file has a single writer.

**Exclusive writer ownership (no two tasks share a path):** `macos_stage_b_contract.py` is owned by Tasks 1, 5, and 8 — these must not run concurrently. `macos_stage_b_verdict.py` is owned by Tasks 6, 7, and 8 — sequential. `scripts/verify-stage-b-sandbox.py` is owned by Tasks 7 and 8 — sequential. The five converted v1 test files are owned by Tasks 1, 4, and 8 — sequential. All other file sets are disjoint.

**Integration points:** (a) `_DENIAL_KEYS_V2` consumed by Tasks 4, 5, 7, 8; (b) `OsEvidenceCapture` consumed by Tasks 6, 7, 9; (c) `derive_target_safety_state` consumed by Tasks 6, 7; (d) `derive_stage_b_v2_verdict` consumed by Tasks 7, 8, 9, 10.

## 6. Obligation Traceability

**Spec predicates → task.** C1/Task 5; C2, C3/Task 6; C4/Task 5; C5–C7/Task 6; C8–C11/Task 4 (rows) + Task 6 (regression); C12/Task 6 (eligibility) + Task 7 (verdict); C13/Task 6; C15/Task 2 (derivation) + Task 7 (precedence). S1, S3, S4/Task 3; S2, S5–S11/Task 7. A0–A2/Task 4; A3, A4, A6/Task 3; A5/Task 3 + Task 9. T1–T10/Task 2 (ruleset + validator) + Task 9 (signed-run checks). §10.2 falsifier/Task 3 + Task 8.

**N1–N24 → test node.** N1, N2, N14, N18/`test_macos_stage_b_v2_stage_fidelity.py` and `..._attribution.py` (Task 8); N3, N4, N5, N18/`..._attribution.py`; N6, N7, N8, N19, N23/`..._target_safety.py`; N9, N10, N22/`..._verdict.py`; N11, N12, N13/`..._predicates.py`; N15, N17/`..._envelope.py`; N16/`..._versioning.py`; N20, N21, N24/`..._closure.py`.

**U1–U16 → test node.** U1–U3, U6/`..._stage_fidelity.py`; U4, U5, U11, U12, U16/`..._envelope.py`; U7–U9/`..._attribution.py`; U10/`..._versioning.py`; U13/`..._target_safety.py`; U14/`..._verdict.py`; U15/`..._closure.py`.

**I1–I5.** I1, I2/Task 9 signed-run nodes plus the fixture substitute; I3/`test_macos_stage_b_v2_sandbox.py`; I4/`..._closure.py`; I5/`test_macos_stage_b_v2_cross_version.py`.

**R1–R5.** R1/Task 8 freeze test (reusing `test_macos_stage_b_contract.py::test_validates_required_contract` rather than duplicating); R2, R4/Task 8 git-based freeze tests; R3/Task 8 (reusing `test_fixed_probes_stop_after_successful_forbidden_route` and `test_probe_records_are_contract_ready_and_generic_failures_are_not_denials`, adding only the v2-keyed variant); R5/Task 8 prohibited-action test.

**T1–T14 reconsideration triggers.** Recorded in the plan as fail-closed dispositions, not as tasks: T1/Task 2 step 5; T2/Task 3 step 3 set condition; T5/Tasks 2, 6; T6/Task 3; T7/Task 5; T8/Task 8 predicate-value test; T9/no task (shared contracts unchanged); T10/Task 3 version pinning; T11/Task 7 terminal codes; T12/Task 6 exception check; T13/no task (deferred by owner); T14/Task 8 repeatability test.

## 7. Obligations That Cannot Be Executed in This Envelope

Each is carried as an explicit, fail-closed, separately authorized milestone — not hidden behind a TODO.

1. **The live signed-app run (I1, I2; Task 9 steps 2–4).** Requires macOS signing and App Sandbox execution, outside this authorization. Consequence: `C12` stays `NOT_OBSERVED` and Stage B stays `NEEDS_WORK` until that run is separately authorized. Fixture tests prove the *decision*, never the *instrument*.
2. **The `C07_entitlement_inventory` check (Task 2 step 5).** Requires the signed bundle's embedded entitlement inventory; offline it is `NOT_OBSERVED`, so the offline artifact derives `NOT_OBSERVED` and `C15` fails closed.
3. **Positive T9 target safety ("cannot reach a real service under any configuration").** Structurally unprovable by offline inspection; covered only by the signed run's attributable, non-`TRANSPORT` denial.
4. **Two instrument unknowns (Task 3).** Whether an isolated synthetic-hostname `getaddrinfo` emits exactly one resolver-support cluster with zero transport-class records, and whether the target macOS build exposes stable structured sender/subsystem/category fields in `log --style ndjson`. Both are bounded experiments scheduled in Task 9; the instrument code must not be preconditioned on either answer, and a negative answer yields `NOT_OBSERVED` ⇒ `NEEDS_WORK`.
5. **N24's wording rule and N9/N10's live reproduction.** Only the machine-checkable halves are testable (tags/schema; the injected decision plus a no-retry assertion). A successful forbidden connection must never be deliberately produced.
6. **R2/R4.** Properties of repository history, verified with `git`, not with fixtures.

## 8. Plan Self-Review Record

Performed by the controller against the corrected owner-approved specification. Result: `PASS`.

**A. Spec coverage.** Every normative section maps to at least one task: C1–C13/C15 (§6 of the traceability matrix), A0–A6, T1–T10, S1–S11, N1–N24, U1–U16, I1–I5, R1–R5, and T1–T14 all have named owners. No spec requirement is left without a task; the six non-executable obligations are recorded in §7 with their fail-closed consequences rather than deferred vaguely.

**B. Placeholder scan.** No `TODO`, `TBD`, "later", "similar to", or bare "add tests"/"handle errors"/"update schema" appears as a step. The one deliberately deferred item — `TRANSPORT`-stage C12 satisfaction — is a spec-defined trigger (T13) with an exact fail-closed stop condition (S9, N22). The self-referential words "TODO"/"TBD" appear only inside this self-review's own description of the scan, not as plan content.

**C. Type/interface consistency.** The interfaces in §3 are the single source for names used later: `STAGE_B_SCHEMA_VERSION_V1/_V2`, `HOSTNAME_PROBE_KEY_V2`, `_DENIAL_KEYS_V2`, `STAGE_VOCABULARY`, `C12_SATISFYING_STAGES`, `OsEvidenceCapture`, `CaptureWindow`, `RawOsRecord`, `CandidateSelection`, `capture_os_denials`, `parse_sandbox_violation`, `classify_stage`, `select_single_candidate`, `normalized_evidence_digest`, `TARGET_SAFETY_CHECK_IDS`, `derive_target_safety_state`, `artifact_digest`, `derive_network_authorization_closure`, `derive_c12_eligibility`, `derive_stage_b_v2_verdict`, `compare_stage_b_v2_receipts`. Field names, enum values, failure codes, and test node names are used identically in Tasks 1–10 and in the traceability matrices. `network_pass_v1` is the renamed v1 helper and is not reused for v2.

**D. Authority and scope.** No shared-contract modification; no entitlement widening; no signing change; no provider transport; no probe execution in this planning run; no protected media; no Gate promotion; the Stage-B schema is not added to `schemas/gate0/registry.json`; `backend_id` remains the backend identifier and never a discriminator; implementation is not executed by this document.

**Correction applied during self-review.** Two defects were found and fixed inline. (1) The original draft referenced a non-existent `tests/gate0/unity` path (a typo in a lane brief); the real path is `tests/gate0/unit`, and every command in this plan uses the real path. (2) The original draft had the shared v2 fixture live in a plain `tests/gate0/tests_fixtures_v2.py` module imported directly by test files; because the repository has no `__init__.py` files, no packaging metadata, and no `conftest.py`, pytest inserts each test file's own directory into `sys.path` and that module would not have been importable from both `tests/gate0/unit/` and `tests/gate0/integration/`. The plan now creates `tests/gate0/conftest.py` with a `v2_receipt` fixture factory, and every consuming test takes `v2_receipt` as a fixture parameter.

**Disclosed residual carried from the specification.** The hostname/resolver-shaped predicate cannot fail independently of the companion predicates plus the entitlement evidence consumed by `network_authorization_closure`. Its honest value is route-class completeness and resolver-bypass detection. This is recorded, not smoothed; trigger T8 preserves it as a contract question.
