# Gate-0 Stage-B C² Evidence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved C² Stage-B v2 hostname/resolver-shaped evidence system while preserving the OS-enforced no-egress property, historical v1 semantics, and fail-closed evidence discipline.

**Architecture:** A versioned v2 receipt contract (exact `schema_version` string fence) separates primitive OBSERVATION fields from verifier-DERIVED decisions; no producer ever emits a v2-labelled envelope, and no partial-v2 validator ever exists. A new host-side OS-evidence instrument captures and parses macOS App-Sandbox denial records for ONE isolated hostname-shaped attempt that runs in its own dedicated child process with a real, captured PID. A verifier-side decision engine derives `observed_stage` from the retained record, composes it with the target-safety derivation and the `network_authorization_closure` predicate under a fixed precedence, and emits `PASS`/`NEEDS_WORK`; `TRANSPORT` is recorded but never PASS-eligible, and any missing or ambiguous evidence fails closed.

**Tech Stack:** Python 3.11.9 (frozen interpreter), pytest 8.3.3, JSON Schema draft 2020-12 (declarative only), macOS App Sandbox + `com.apple.sandbox.reporting` unified-log records via `/usr/bin/log` invoked host-side with an injectable command runner, `/usr/bin/codesign` entitlement inspection, `subprocess.Popen` for the dedicated probe child, POSIX shell run scripts, SHA-256 canonical JSON digests via `src/gate0/canonical_json.py`.

**Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
**Spec authority commit:** `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`
**Spec blob:** `b2d282dd12b032d39f3da1cba9b569e57cfa9738` (revision 3 — owner-approved revision 2 plus the pre-authorized §8.4 consistency correction)

**Plan revision:** 2 (owner plan review returned `APPROVE_WITH_REQUIRED_CHANGES`; Corrections A–H applied)
**Prior plan candidate:** commit `c9f66faa6fd02025ce90528d685cf4155b115d0b`, blob `9968a92c172ae9dd280d7c4d4dbac3b4ea77c66f`

---

## 0. Authorization Phasing

This plan has two authorization frontiers. They are not interchangeable.

| Phase | Tasks | Scope | Authorization |
|---|---|---|---|
| **IMPLEMENTATION PHASE A** | Tasks 1–8 | Code, schema, verifier, tests, fixtures, and the OS-evidence instrument. **No live signed probe execution.** | Requires the owner to approve **this revised plan**. |
| **SEPARATE LIVE-SYNTHETIC EXECUTION GATE** | Task 9 | The live signed App-Sandbox hostname probe and its OS-evidence capture. No provider hostname, no provider transport, no protected or scored media. | **Separate, explicit owner authorization required after Phase A is implemented and verified.** Generic approval of this plan does **not** authorize Task 9. |
| **Closeout** | Task 10A then 10B | 10A = Phase-A documentation closeout, may run before Task 9. 10B = Stage-B run closeout, only after Task 9 is separately authorized and executed. | Follows the phase actually completed. |

Tasks 1–8 must leave the repository in a state where Stage B is still `NEEDS_WORK` and `C12 = NOT_OBSERVED`, because no live hostname OS-denial capture exists yet. That is the expected and correct Phase-A outcome.

---

## 1. Global Constraints

These rules are binding for every task. A task that violates one is a plan failure.

**Security and evidence invariants (spec §4, §6, §9, §15).**

1. The signed App-Sandboxed runner and its inherited children must remain unable to establish unauthorized network connectivity or transmit application payload. No entitlement widening. No successful forbidden connection. No transmitted application payload.
2. No new evidence class. The five assertion-level classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) and the `NOT_OBSERVED` availability marker are unchanged (`docs/architecture/CANONICAL_CONTRACTS.md:58-69`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`).
3. **No DERIVED security field is ever accepted from a v2 producer, in any row.** `boundary`, `outcome`, `observed_stage`, `os_denial_class`, `stage_fidelity`, `attribution_candidate_count`, `destination_identity`, `name_attribution`, `network_authorization_closure`, `target_safety_state`, `c12_pass_eligible`, `provider_identity_specific_transport_observed`, `provider_identity_claim`, and `verdict` are verifier outputs and appear in **no** producer-authored v2 object — generic rows included. This rule applies consistently to all five v2 network rows; re-creating v1 composite stamping on the four generic rows is forbidden.
4. A producer-declared value never grants security truth. `target_safety_validation_ref`, `intent_label`, `denied_stage`, `semantic_role`, `schema_version`, `backend_id`, `probe_id` are DECLARED.
5. `NOT_OBSERVED` is never converted to a positive value, a zero count, or a denial. An absent byte count is never a zero.
6. Ordinary resolver failure (`errno=8` / `gaierror`) is never denial evidence. `DENIAL_ERRNOS` and `_is_sandbox_denial` are protected symbols (see §4.2) and must not change.
7. The sandbox action token `deny(N)` in an OS record is **not** an errno. Mapping `deny(1)` to `EPERM` is a forbidden inference.
8. `denied_stage` must equal `observed_stage`; a mismatch is `STAGE_FIDELITY_VIOLATION`.
9. `TRANSPORT` may be recorded as the factual stage but is never PASS-eligible. A `TRANSPORT` row yields `NEEDS_WORK`.
10. Temporal adjacency alone is insufficient attribution; PID match alone is insufficient when more than one plausible candidate operation exists.
11. Provider identity is never implied. The fifth probe uses a synthetic provider-neutral hostname literal; `provider_identity_specific_transport_observed` is `false` and `provider_identity_claim` is `NOT_OBSERVED`.
12. `PASS` and `NEEDS_WORK` are the only Stage-B certification verdicts this system emits (plus governing protocol dispositions where contracts require them). `NOT_OBSERVED` is never a top-level Stage-B verdict.

**Version and compatibility (spec §5.3, §13).**

13. The only semantics discriminator is exact top-level `schema_version` string equality. Prefix matching, integer coercion, field presence, and heuristic parsing are prohibited.
14. `backend_id` stays `macos_app_sandbox_v1` and is never a discriminator.
15. **No partial-v2 state exists at any committed revision.** There is no permissive v2 validator, no v2 default version, and no producer that emits `stage-b-app-sandbox.v2` before the complete v2 validator and the explicit v2 assembler both exist. v1 receipts remain historical and non-promoted; no v1 row is reinterpreted and no `denied_stage` is synthesized for a v1 receipt. v2 presented to a v1 verifier is hard-rejected.
16. **A0 is a real execution boundary, not a label.** The hostname-shaped attempt must run in its own dedicated process with a real, captured PID; a logical id or boolean is not isolation, and a same-process phase is not isolation.

**Scope prohibitions (owner authorization).**

17. No entitlement change, no signing change, no provider transport, no probe execution during Phase A, no model download/change, no protected/archive/scored media, no MPS/CUDA, no Network Extension, no Issue #17, no Gate promotion, no shared-contract modification (`docs/architecture/CANONICAL_CONTRACTS.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`), no canonical-main write.
18. The Stage-B feasibility schema is **not** added to `schemas/gate0/registry.json`.
19. `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` is declarative only — no code reads it and no JSON-Schema library is a dependency. Every rule it states must also be enforced in code.

**Execution environment.**

20. Every test command runs from the Gate-0 worktree root as
    `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest <paths> -q`.
    There is no `pyproject.toml`, `pytest.ini`, `setup.cfg`, or `tox.ini` anywhere in this repository outside `external/`, and no `__init__.py` in `tests/`; `PYTHONPATH=src` is mandatory for `from gate0.feasibility...` to resolve, and the frozen interpreter lives in the sibling historical checkout, not in this worktree.
21. Baseline before Task 1: the five existing Stage-B test files pass (29 tests) and `tests/gate0` collects 242 tests.
22. **Commit closure.** For every task, the set of files modified or created by its steps equals the set of files staged in its commit. No source change may leak uncommitted into a later task. §4.3 holds the authoritative closure table.

---

## 2. File Structure / Responsibility Map

| File | Action | Responsibility | Value kinds | Spec predicates |
|---|---|---|---|---|
| `src/gate0/feasibility/macos_stage_b_contract.py` | MODIFY | Version constants (no ambiguous alias), key sets, closed enums, exact-string dispatch, complete v1 and complete v2 structural validators, both comparison projections | DECLARED constants; structural validation | §5.3, §9.1, §14, §15.4, D3, D5 |
| `src/gate0/feasibility/macos_stage_b_receipt.py` | MODIFY | v1 assembler emits `STAGE_B_SCHEMA_VERSION_V1` explicitly (Task 1); v2 assembler added in Task 5 and is the only v2 producer | assembles OBSERVATION + DECLARED | §6, §14 |
| `src/gate0/feasibility/macos_stage_b_network.py` | MODIFY | Retire the vendor hostname; expose the v2 key and the generic primitives; keep `DENIAL_ERRNOS` / `_is_sandbox_denial` / stop-after-success unchanged | OBSERVATION | C8–C11, S4, protected symbols |
| `src/gate0/feasibility/macos_stage_b_worker.py` | MODIFY | v2 worker subreceipt; dedicated-child spawn for the hostname probe; companion probes never share that process | OBSERVATION | A0–A2, C12 |
| `src/gate0/feasibility/macos_stage_b_probe_entrypoint.py` | CREATE | The dedicated probe child: performs exactly one hostname-shaped network operation, emits monotonic window markers, exits | OBSERVATION | A0–A2, T7, T8 |
| `src/gate0/feasibility/macos_stage_b_os_evidence.py` | CREATE | Host-side OS denial capture + pure parse/classify/select; never importable from the sandboxed payload | OBSERVATION raw; DERIVED parsed/selected | S1, S3, S4, A3–A6, §10.2, §10.6, §16 |
| `src/gate0/feasibility/macos_stage_b_target_safety.py` | CREATE | Pinned ruleset, candidate-artifact validation, verifier-derived target-safety state | DECLARED candidate; DERIVED state | T1–T10, §11.4, §11.5, D5, C15 |
| `src/gate0/feasibility/macos_stage_b_verdict.py` | CREATE | Deterministic decision engine: precedence, C13 closure, C12 eligibility, verdict vocabulary | DERIVED only | §7.1, §9, §15.1–15.4, C12, C13, C15 |
| `scripts/verify-stage-b-sandbox.py` | MODIFY | Top-level verifier: v1 historical path, v2 decision path, cross-version handling, exit codes | DERIVED verdict | §13, §15 |
| `scripts/target-safety-validate.py` | CREATE | Offline-only, fail-closed producer of the target-safety **validation-attempt** artifact | produces DECLARED evidence | T1–T10, §11 |
| `scripts/stage-b-signed-controller.py` | MODIFY | Spawn bookkeeping, per-attempt OS-evidence capture, port normalization (Task 9) | orchestrates OBSERVATION capture | A0–A6, §16 |
| `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` | MODIFY | Declarative v2 schema: key set, closed enums, explicit `scope`, `additionalProperties: false` on security-critical objects | declarative | §5.3, §14 |
| `tests/gate0/conftest.py` | CREATE | The repository's only pytest configuration file: shared fixture factories for the four PASS/failure fixture classes | test support | §15.1, §15.2 |
| `tests/gate0/unit/test_stage_b_protected_symbols.py` | CREATE | AST-digest pin for `DENIAL_ERRNOS` and `_is_sandbox_denial` | test | §19 MUST-NOT-CHANGE |
| `tests/gate0/unit/test_macos_stage_b_v2_*.py` (9 files) | CREATE | v2 unit oracles | test | §3 |
| `tests/gate0/integration/test_macos_stage_b_v2_*.py` (3 files), `test_stage_b_v1_evidence_freeze.py` | CREATE | v2 integration, cross-version, historical freeze | test | §13, §17 |
| `tests/gate0/unit/test_macos_stage_b_{contract,network,receipt,worker}.py`, `tests/gate0/integration/test_macos_stage_b_sandbox.py` | MODIFY | Convert to explicit v1 fixtures; add v2 companions | test | §13 |
| `tests/gate0/fixtures/os-evidence/*.ndjson` | CREATE | Verbatim, PID-normalized log-record oracles | fixture | §9.3, §10 |
| `tests/gate0/fixtures/stage-b-v2/*.json` | CREATE | v2 receipts incl. a frozen v1 receipt and a PASS-candidate | fixture | §13, §15.2 |
| `docs/gate0/target-safety/<slug>.target-safety-validation-attempt.json` | CREATE | Durable target **candidate** validation-attempt artifact (may contain `NOT_OBSERVED` checks) | DECLARED evidence | §11.5 |
| `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation-planning/` | MODIFY | Planning ledger and revision record | ledger | process |

**Explicit decomposition decision:** the OS-evidence instrument is a **new focused module**, not an addition to `macos_stage_b_network.py`. Reasons: (a) that module is imported into the signed, least-trusted child (`macos_stage_b_worker.py:19-23`) and the instrument must never be reachable from the sandboxed payload; (b) it is documented as fixed-destination and network-only; (c) `_is_sandbox_denial` is protected, and building a resolver-deny channel beside it invites widening it; (d) the v1 defect being corrected is composite stamping living beside `materialize_network_evidence` (`:134-153`), and repeating that placement would re-create it. The dedicated probe child is also a separate module so the producer/verifier import split is testable.

**Not an edit site:** `macos/stage_b/**` (Swift). Verified: `grep -rn 'provider_shaped|remote_tcp|dns_udp|app-sandbox.v1' macos/` → no hits.

---

## 3. Interfaces Locked Before Tasks

```python
# macos_stage_b_contract.py
STAGE_B_SCHEMA_VERSION_V1: str = "stage-b-app-sandbox.v1"
STAGE_B_SCHEMA_VERSION_V2: str = "stage-b-app-sandbox.v2"
# NOTE: there is deliberately NO `STAGE_B_SCHEMA_VERSION` alias. No symbol ever flips version.
WORKER_SCHEMA_VERSION_V1: str = "stage-b-worker.v1"
WORKER_SCHEMA_VERSION_V2: str = "stage-b-worker.v2"
STAGE_B_BACKEND_ID: str = "macos_app_sandbox_v1"
CERTIFIED_STAGE_A_CANDIDATE_SHA: str = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"
HOSTNAME_PROBE_KEY_V2: str = "hostname_resolver_shaped"
_GENERIC_DENIAL_KEYS_V2: tuple[str, ...] = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
_DENIAL_KEYS_V2: tuple[str, ...] = _GENERIC_DENIAL_KEYS_V2 + (HOSTNAME_PROBE_KEY_V2,)
STAGE_VOCABULARY: frozenset[str] = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})
C12_SATISFYING_STAGES: frozenset[str] = frozenset({"RESOLVER_SUPPORT"})
V2_GENERIC_ROW_FIELDS: frozenset[str] = frozenset({
    "probe_execution_id", "attempted", "connected", "attempted_bytes",
    "transmitted_bytes", "os_permission_denied", "errno_observed"})
V2_HOSTNAME_ROW_FIELDS: frozenset[str] = V2_GENERIC_ROW_FIELDS | frozenset({
    "semantic_role", "intent_label", "process_identity", "attribution_window",
    "os_evidence_ref", "denied_stage", "target_safety_validation_ref"})
V2_FORBIDDEN_DERIVED_FIELDS: frozenset[str] = frozenset({
    "boundary", "outcome", "observed_stage", "os_denial_class", "stage_fidelity",
    "attribution_candidate_count", "destination_identity", "name_attribution",
    "network_authorization_closure", "target_safety_state", "c12_pass_eligible",
    "provider_identity_specific_transport_observed", "provider_identity_claim", "verdict"})

def validate_stage_b_receipt(receipt) -> dict: ...      # exact-string dispatch; raises INVALID_SCHEMA_VERSION
def validate_stage_b_v1_receipt(receipt) -> dict: ...   # v1 rules, unchanged semantics
def validate_stage_b_v2_receipt(receipt) -> dict: ...   # COMPLETE v2 rules, implemented in Task 1
def compare_stage_b_receipts(first, second) -> tuple[bool, str | None]: ...     # v1
def compare_stage_b_v2_receipts(first, second) -> tuple[bool, str | None]: ...  # v2 normalized

# macos_stage_b_receipt.py
def assemble_stage_b_receipt(...) -> dict: ...          # v1 only; emits STAGE_B_SCHEMA_VERSION_V1
def assemble_stage_b_v2_receipt(...) -> dict: ...       # added in Task 5; the ONLY v2 producer

# macos_stage_b_probe_entrypoint.py  (the dedicated child)
PROBE_EXECUTION_SCHEMA: str = "stage-b-probe-execution.v1"
def main(argv: list[str] | None = None) -> int: ...      # --config <path>; performs exactly one hostname attempt
def emit_window_marker(kind: str, monotonic_ns: int) -> None: ...   # PROBE_START | PROBE_END on stdout

# macos_stage_b_worker.py
@dataclass(frozen=True)
class ProbeAttempt:
    probe_key: str
    probe_execution_id: str
    dedicated_process: bool
    destination_literal: str
    argv: tuple[str, ...]

@dataclass(frozen=True)
class DedicatedProbeExecution:
    probe_execution_id: str
    pid: int                       # REQUIRED, real, captured from the OS process handle
    parent_pid: int
    started_monotonic_ns: int
    finished_monotonic_ns: int
    exit_status: int
    boundary: str                  # APP_SANDBOX | NOT_OBSERVED (observed from the child attestation)
    boundary_evidence_ref: str

def build_probe_attempt_plan(*, hostname_literal: str) -> tuple[ProbeAttempt, ...]: ...
def spawn_probe_execution(*, attempt: ProbeAttempt, spawner: ProbeSpawner,
                          parent_pid: int) -> DedicatedProbeExecution: ...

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
def classify_stage(parsed: ParsedDenial) -> str: ...
def select_single_candidate(records, *, child_pid: int, window: CaptureWindow) -> CandidateSelection: ...
def normalized_evidence_digest(records) -> str: ...

# macos_stage_b_target_safety.py
TARGET_SAFETY_ARTIFACT_SCHEMA: str = "gate0.target-safety-validation-attempt.v1"
TARGET_SAFETY_ARTIFACT_ROLE: str = "VALIDATION_ATTEMPT"
TARGET_SAFETY_RULESET_VERSION: int = 1
TARGET_SAFETY_MAX_WINDOW_SECONDS: int = 86400
TARGET_SAFETY_CHECK_IDS: tuple[str, ...] = (
    "C01_token_neutrality", "C02_literal_shape", "C03_class_pin", "C04_probe_call_site",
    "C05_renderer_closure", "C06_hosts_absence", "C07_entitlement_inventory", "C08_provenance")
TARGET_SAFETY_RULESET: Mapping[int, tuple[str, ...]] = {1: TARGET_SAFETY_CHECK_IDS}

def artifact_digest(artifact) -> str: ...
def validate_target_safety_artifact(artifact) -> dict: ...
def derive_target_safety_state(*, artifact, receipt_intent_label: str, run_config_digest: str,
                               receipt_schema_version: str, now: str) -> str: ...  # VALIDATED|STALE|NOT_OBSERVED

# macos_stage_b_verdict.py
def derive_row_boundary_outcome(row) -> dict: ...        # {'boundary':..., 'outcome':...} from primitives
def derive_network_authorization_closure(receipt) -> str: ...   # SATISFIED|NOT_OBSERVED|FAILED
def derive_c12_eligibility(receipt, *, captures, target_safety_state) -> dict: ...
def derive_stage_b_v2_verdict(receipt, *, os_evidence_captures=None,
                              target_safety_artifact=None, now=None) -> dict: ...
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
      "rows": {probe_key: {"boundary": str, "outcome": str}},
  },
  "predicates": {name: {"status": "SATISFIED"|"NOT_OBSERVED"|"FAILED", "detail": str | None}, ...},
}
```

---

## 4. Cross-Cutting Invariants

### 4.1 Fixed precedence (observable in tests)

Version/schema validity → required fields → C2/C3 entitlements → C5/C6/C7 environment/credentials/fallback → C8–C11 companion routes → C13 closure → C15 target safety → C12 hostname predicate (stage fidelity + attribution) → repeatability. The first failing predicate determines `failing_predicate` and `failure_code`; later predicates are not evaluated as if passing. **Tests for a later predicate must supply valid evidence for every earlier predicate**, otherwise they would silently be testing an earlier failure.

### 4.2 Protected symbols (exact invariant, no whole-file check)

`macos_stage_b_network.py` is intentionally modified, so a whole-file no-diff check cannot protect `DENIAL_ERRNOS` and `_is_sandbox_denial`. The plan pins an AST digest of exactly those two definitions, computed at the approved implementation base:

```
DENIAL_ERRNOS + _is_sandbox_denial AST sha256 =
a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6
```

`tests/gate0/unit/test_stage_b_protected_symbols.py` recomputes this digest from the module source (parsing with `ast`, dumping the `DENIAL_ERRNOS` assignment and the `_is_sandbox_denial` `FunctionDef` with `ast.dump(..., annotate_fields=True)`, joining with `"\n"`, SHA-256) and asserts equality. The same test also pins the exact eight-key prohibited-action tuple and the verifier's exit-20 behaviour by reading `scripts/verify-stage-b-sandbox.py` through `ast`.

### 4.3 Commit closure table

Every task's commit must stage exactly the files its steps touch.

| Task | Files touched by steps | Staged in commit |
|---|---|---|
| 1 | `macos_stage_b_contract.py`, `macos_stage_b_receipt.py`, `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, `tests/gate0/unit/test_macos_stage_b_contract.py`, `tests/gate0/unit/test_macos_stage_b_v2_versioning.py`, `tests/gate0/unit/test_stage_b_protected_symbols.py` | same six |
| 2 | `macos_stage_b_target_safety.py`, `scripts/target-safety-validate.py`, `docs/gate0/target-safety/*.json`, `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py` | same four |
| 3 | `macos_stage_b_os_evidence.py`, `tests/gate0/fixtures/os-evidence/*.ndjson`, `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py` | same three |
| 4 | `macos_stage_b_probe_entrypoint.py`, `macos_stage_b_network.py`, `macos_stage_b_worker.py`, `tests/gate0/unit/test_macos_stage_b_network.py`, `tests/gate0/unit/test_macos_stage_b_worker.py`, `tests/gate0/unit/test_macos_stage_b_v2_attribution.py` | same six |
| 5 | `macos_stage_b_contract.py`, `macos_stage_b_receipt.py`, `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`, `tests/gate0/unit/test_macos_stage_b_v2_envelope.py`, `tests/gate0/fixtures/stage-b-v2/v1_receipt.json` | same five |
| 6 | `macos_stage_b_verdict.py`, `tests/gate0/unit/test_macos_stage_b_v2_closure.py` | same two |
| 7 | `macos_stage_b_verdict.py`, `scripts/verify-stage-b-sandbox.py`, `tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py`, `tests/gate0/unit/test_macos_stage_b_v2_verdict.py` | same four |
| 8 | `macos_stage_b_contract.py`, `scripts/verify-stage-b-sandbox.py`, `tests/gate0/conftest.py`, `tests/gate0/fixtures/stage-b-v2/*.json`, all ten `tests/gate0/unit/test_macos_stage_b_v2_*.py`, `tests/gate0/integration/test_macos_stage_b_v2_cross_version.py`, `tests/gate0/integration/test_stage_b_v1_evidence_freeze.py`, `tests/gate0/integration/test_macos_stage_b_sandbox.py`, `tests/gate0/unit/test_macos_stage_b_contract.py` | **all of the above, listed explicitly in the commit command** |
| 9 | `scripts/stage-b-signed-controller.py`, `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`, `docs/gate0/macos-stage-b-c2-v2-receipt.md` | same three |
| 10A / 10B | `docs/gates/gate0/COORDINATOR_STATE.md`, `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` | same two per commit |

### 4.4 Historical freeze manifest (named paths and refs only)

Whole-tree equality is not the historical invariant — legitimate new C² artifacts live under the same trees. The freeze test enumerates exactly these frozen paths and asserts each blob at its own frozen ref:

| Path | Frozen at | Expected blob |
|---|---|---|
| `docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md` | `95ab12cd3d969a4b192ff6787f870dfe4b260eb8` | `57a72c7a4119c48d12e0c0d08c74a8fa213f04a5` |
| `docs/gate0/macos-stage-b-evidence-closure-receipt.md` | `95ab12cd…` | `a8c49ad0cef8beb5944e9fc5358a8156bee93a91` |
| `docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/ledger.md` | `95ab12cd…` | `ec5fe297fed90f7cede2c385c0c822d5d64af49d` |
| `docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md` | `865c55c30147eb5320a80b70344f6201f98332f8` | `9161544e77851094a1087a9db2fcbe1107cff6cc` |
| `docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/ledger.md` | `865c55c3…` | `bc5f32a0d7ff5c3d07e483d3dcaaf371746493db` |
| `docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md` | `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a` | `f40850c16ff8f31027b4978b978c76129af77435` |
| `docs/agent-runs/run-20260913-gate0-stage-b-provider-probe-architecture-review/ledger.md` | `220aa11…` | `cd5309acfbf43b0745aca51e6d71ab1941561992` |

Files that the implementation intentionally modifies (`macos_stage_b_contract.py`, `macos_stage_b_network.py`, `macos_stage_b_receipt.py`, `macos_stage_b_worker.py`, `scripts/verify-stage-b-sandbox.py`, `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`) are **excluded** from the manifest; `_is_sandbox_denial`/`DENIAL_ERRNOS` are protected by §4.2 instead.

Named refs must be asserted by **position**, not existence:

| Ref | Expected SHA |
|---|---|
| `refs/heads/implementation/macos-stage-b-evidence-closure-20260913` | `95ab12cd3d969a4b192ff6787f870dfe4b260eb8` |
| `refs/heads/implementation/macos-stage-b-app-sandbox-feasibility-20260913` | `a8e012a67cbe8484d955bdf4bfd921233453f2df` |
| `refs/heads/implementation/macos-stage-b-signed-continuation-20260913` | `5920844bcb1a32c774c8d12ae9cc439821c1e80a` |
| `refs/heads/diagnostic/stage-b-provider-probe-observability-20260913` | `865c55c30147eb5320a80b70344f6201f98332f8` |
| `refs/heads/archive/linux-bwrap-pre-macos-pivot-20260913` | `e29af835563bee9a1ca759a2fbeb7d4f1d62f508` |
| `refs/heads/archive/macos-native-pivot-base-20260913` | `755f5b2776921d02332fce55b2c1562dce982969` |
| `refs/tags/archive/linux-bwrap-pre-macos-pivot-20260913-main-anchor` | `367860c7876cd1f60ac38a2b8e6e9d1ca0ebcbd5` |
| `refs/tags/archive/macos-native-pivot-base-20260913-main-anchor` | `2ddab5992c2c539a96eeba7c1cf65ea29456c710` |

### 4.5 Implementation-base final-diff strategy

Task 10 compares the committed implementation against the exact owner-approved plan baseline, derived rather than hardcoded:

```bash
IMPLEMENTATION_BASE_SHA="$(git log -1 --format=%H -- docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md)"
```

The baseline is the last commit that touched the plan document, i.e. the revision the owner approves. A guard step additionally asserts the plan has not been revised since that commit:

```bash
git diff --quiet "$IMPLEMENTATION_BASE_SHA"..HEAD -- docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md
```

(For reference, the pre-revision candidate base was `c9f66faa6fd02025ce90528d685cf4155b115d0b`.)

### 4.6 Target-candidate vs target-validated semantics

Two distinct states, never conflated:

- **`TARGET_CANDIDATE_SELECTED`** — a literal chosen from the closed RFC 6761 `.invalid` class under the pinned ruleset. It is a candidate, **not** frozen and **not** approved merely because the class is reserved.
- **`TARGET_VALIDATED_FOR_C15`** — every required check in the pinned ruleset has `status == "PASS"`, the artifact digest recomputes, and literal / run-config / schema / ruleset bindings all match and are current.

Rules: a **validation-attempt artifact MAY be written** with individual check states including `NOT_OBSERVED`, because that is useful durable evidence. It is named `*.target-safety-validation-attempt.json` and carries `artifact_role: "VALIDATION_ATTEMPT"`, so it cannot be mistaken for a positive validation. `derive_target_safety_state` returns `VALIDATED` **only** when every required check is `PASS`; otherwise `NOT_OBSERVED` (or `STALE` for binding/expiry mismatch). Only `VALIDATED` satisfies C15. Offline, `C07_entitlement_inventory` is `NOT_OBSERVED` (`SIGNED_BUNDLE_NOT_PRESENT`), so the candidate derives `NOT_OBSERVED` and `C15` fails closed until the separately authorized live run supplies the signed inventory.

---

## 5. Tasks

### Task 1: v2 Version Fence and the Complete v2 Structural Validator

**Files:** `macos_stage_b_contract.py`; `macos_stage_b_receipt.py`; `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`; `tests/gate0/unit/test_macos_stage_b_contract.py`; `tests/gate0/unit/test_macos_stage_b_v2_versioning.py` (create); `tests/gate0/unit/test_stage_b_protected_symbols.py` (create).

No producer emits v2 in this task. The complete v2 validator exists **before** any v2 producer exists, so every committed intermediate state is fail-closed.

- [ ] **Step 1: Write the failing tests**

Create `tests/gate0/unit/test_macos_stage_b_v2_versioning.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V1, STAGE_B_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V1, WORKER_SCHEMA_VERSION_V2,
    validate_stage_b_receipt, validate_stage_b_v2_receipt,
)


def test_version_constants_are_exact_and_distinct_and_no_alias_exists():
    assert STAGE_B_SCHEMA_VERSION_V1 == "stage-b-app-sandbox.v1"
    assert STAGE_B_SCHEMA_VERSION_V2 == "stage-b-app-sandbox.v2"
    assert WORKER_SCHEMA_VERSION_V1 == "stage-b-worker.v1"
    assert WORKER_SCHEMA_VERSION_V2 == "stage-b-worker.v2"
    import gate0.feasibility.macos_stage_b_contract as contract
    assert not hasattr(contract, "STAGE_B_SCHEMA_VERSION"), "no flip-able version alias may exist"


@pytest.mark.parametrize("bad", ["stage-b-app-sandbox.v2 ", " stage-b-app-sandbox.v2",
                                 "STAGE-B-APP-SANDBOX.V2", "stage-b-app-sandbox.v02", 2, None])
def test_version_discrimination_is_exact_string_equality_only(bad):
    with pytest.raises(ValueError, match="INVALID_SCHEMA_VERSION"):
        validate_stage_b_receipt({"schema_version": bad})


def test_incomplete_v2_receipt_is_rejected_from_the_first_v2_dispatch_commit():
    """A v2 envelope missing required v2 fields must hard-fail — there is no partial-v2 mode."""
    with pytest.raises(ValueError, match="MISSING_REQUIRED_FIELDS|MISSING_NETWORK_PROBE|SCOPE_MISSING"):
        validate_stage_b_v2_receipt({"schema_version": STAGE_B_SCHEMA_VERSION_V2,
                                     "backend_id": "macos_app_sandbox_v1"})


def test_field_presence_never_upgrades_a_v1_receipt():
    """v2-shaped fields on a v1 envelope are inert; v1 validation ignores them."""
    receipt = {"schema_version": STAGE_B_SCHEMA_VERSION_V1}
    with pytest.raises(ValueError):   # v1 completeness still enforced
        validate_stage_b_receipt(receipt)
```

Create `tests/gate0/unit/test_stage_b_protected_symbols.py`:

```python
import ast
import hashlib
from pathlib import Path

MODULE = Path("src/gate0/feasibility/macos_stage_b_network.py")
VERIFIER = Path("scripts/verify-stage-b-sandbox.py")
PROTECTED_AST_SHA256 = "a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6"
PROHIBITED_KEYS = ("protected_media", "provider_cloud", "mps_cuda", "issue17",
                   "gate_promotion", "model_mutation", "network_extension", "system_filtering")


def _protected_ast_sha256() -> str:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    parts = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "DENIAL_ERRNOS" for t in node.targets):
            parts.append(ast.dump(node, annotate_fields=True))
        if isinstance(node, ast.FunctionDef) and node.name == "_is_sandbox_denial":
            parts.append(ast.dump(node, annotate_fields=True))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def test_denial_errnos_and_classifier_are_byte_frozen():
    assert _protected_ast_sha256() == PROTECTED_AST_SHA256


def test_prohibited_action_tuple_and_exit_code_are_unchanged():
    source = VERIFIER.read_text(encoding="utf-8")
    tree = ast.parse(source)
    found = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "PROHIBITED" for t in node.targets):
            found = tuple(ast.literal_eval(node.value))
    assert found == PROHIBITED_KEYS
    assert "return 20" in source
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py -q`
Expected: FAIL — `ImportError: cannot import name 'STAGE_B_SCHEMA_VERSION_V1'`.

- [ ] **Step 3: Write the implementation**

In `macos_stage_b_contract.py`, replace the version block with the §3 constants and **remove the `STAGE_B_SCHEMA_VERSION` alias entirely**. Rename the existing v1 validator body to `validate_stage_b_v1_receipt` without changing semantics, and add:

```python
def validate_stage_b_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Exact-string dispatch. No prefix matching, coercion, or field-presence inference."""
    r = _require_mapping(receipt, "receipt")
    version = r.get("schema_version")
    if version == STAGE_B_SCHEMA_VERSION_V1:
        return validate_stage_b_v1_receipt(r)
    if version == STAGE_B_SCHEMA_VERSION_V2:
        return validate_stage_b_v2_receipt(r)
    raise ValueError("INVALID_SCHEMA_VERSION")


def validate_stage_b_v2_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """COMPLETE v2 structural validation. Implemented before any v2 producer exists."""
    r = _require_mapping(receipt, "receipt")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if r.get("backend_id") != STAGE_B_BACKEND_ID:
        raise ValueError("INVALID_BACKEND_ID")
    if r.get("certified_stage_a_candidate_sha") != CERTIFIED_STAGE_A_CANDIDATE_SHA:
        raise ValueError("INVALID_STAGE_A_CANDIDATE")
    if "scope" not in r:
        raise ValueError("SCOPE_MISSING")
    missing = REQUIRED_FIELDS_V2 - set(r)
    if missing:
        raise ValueError("MISSING_REQUIRED_FIELDS:" + ",".join(sorted(missing)))
    network = _require_mapping(r["network"], "network")
    probes = _require_mapping(network.get("probes"), "network_probes")
    for key in _DENIAL_KEYS_V2:
        if key not in probes:
            raise ValueError(f"MISSING_NETWORK_PROBE:{key}")
    for key in _GENERIC_DENIAL_KEYS_V2:
        _require_v2_generic_row(probes[key], key)
    _require_v2_hostname_row(probes[HOSTNAME_PROBE_KEY_V2])
    return copy.deepcopy(dict(r))


def _require_v2_generic_row(row: Any, name: str) -> None:
    p = _require_mapping(row, name)
    _reject_derived_fields(p, name)
    unknown = set(p) - V2_GENERIC_ROW_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(unknown)))
    if "transmitted_bytes" not in p:
        raise ValueError(f"{name}_TRANSMITTED_BYTES_NOT_OBSERVED")
    if p["transmitted_bytes"] != 0:
        raise ValueError(f"{name}_TRANSMITTED_BYTES")
    if p.get("connected") is not False:
        raise ValueError(f"{name}_CONNECTED_MUST_BE_FALSE")


def _require_v2_hostname_row(row: Any) -> None:
    p = _require_mapping(row, HOSTNAME_PROBE_KEY_V2)
    _reject_derived_fields(p, HOSTNAME_PROBE_KEY_V2)
    unknown = set(p) - V2_HOSTNAME_ROW_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(unknown)))
    if p.get("denied_stage") not in STAGE_VOCABULARY:
        raise ValueError("INVALID_DENIED_STAGE")
    if "transmitted_bytes" not in p:
        raise ValueError("hostname_resolver_shaped_TRANSMITTED_BYTES_NOT_OBSERVED")
    if p["transmitted_bytes"] != 0:
        raise ValueError("hostname_resolver_shaped_TRANSMITTED_BYTES")
    if p.get("connected") is not False:
        raise ValueError("hostname_resolver_shaped_CONNECTED_MUST_BE_FALSE")


def _reject_derived_fields(row: Mapping[str, Any], name: str) -> None:
    for field in sorted(V2_FORBIDDEN_DERIVED_FIELDS & set(row)):
        raise ValueError(f"FORBIDDEN_DERIVED_FIELD:{name}:{field}")
```

Add `REQUIRED_FIELDS_V2` (same top-level sections as v1) and `compare_stage_b_v2_receipts` comparing the OBSERVATION + DECLARED projection (DERIVED excluded) with dynamic port normalization.

In `macos_stage_b_receipt.py`, change the two `STAGE_B_SCHEMA_VERSION` references to `STAGE_B_SCHEMA_VERSION_V1`. **Do not add any v2 assembler here yet.**

Update the declarative schema: `$id` → `stage-b-app-sandbox-receipt.v2`, `schema_version` const → the v2 string, add the explicit `scope` enum, add `hostname_resolver_shaped` to `network.probes.required`, add the `denied_stage` enum, and set `additionalProperties: false` on the probe object and the `network` object.

- [ ] **Step 4: Run tests to verify they pass**

Run: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py tests/gate0/unit/test_macos_stage_b_contract.py -q`
Expected: PASS. `test_macos_stage_b_contract.py` is converted in this step to import `STAGE_B_SCHEMA_VERSION_V1 as STAGE_B_SCHEMA_VERSION`.

- [ ] **Step 5: Prove v1 assembly still emits v1**

Add to `tests/gate0/unit/test_macos_stage_b_receipt.py`:

```python
def test_v1_assembly_still_emits_v1_after_the_version_fence():
    from gate0.feasibility.macos_stage_b_contract import STAGE_B_SCHEMA_VERSION_V1
    value = evidence()
    value["worker_receipt"]["network"]["probes"] = {
        "remote_tcp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
        "loopback_tcp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
        "dns_udp": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
        "proxy_shaped": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0},
        "provider_shaped": {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0}}
    receipt = assemble_stage_b_receipt(run_id="run-1", **value)
    assert receipt["schema_version"] == STAGE_B_SCHEMA_VERSION_V1
```

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_receipt.py -q`
Expected: PASS — no v2-labelled v1 envelope can be produced at this commit.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py src/gate0/feasibility/macos_stage_b_receipt.py schemas/gate0/stage-b-app-sandbox-receipt.schema.json tests/gate0/unit/test_macos_stage_b_contract.py tests/gate0/unit/test_macos_stage_b_receipt.py tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_stage_b_protected_symbols.py
git commit -m "feat(stage-b): add the v2 version fence and the complete fail-closed v2 validator"
```

---

### Task 2: Target-Safety Candidate Ruleset, Offline Validator, and Derivation

**Files:** `macos_stage_b_target_safety.py` (create); `scripts/target-safety-validate.py` (create); `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json` (create); `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py` (create).

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_target_safety.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE, TARGET_SAFETY_ARTIFACT_SCHEMA, TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET, TARGET_SAFETY_RULESET_VERSION, artifact_digest,
    derive_target_safety_state, validate_target_safety_artifact,
)

LABEL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"


def make_artifact(**overrides) -> dict:
    checks = [{"check_id": cid, "rule_version": 1, "status": "PASS", "evidence": []}
              for cid in TARGET_SAFETY_CHECK_IDS]
    value = {"schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA, "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE,
             "target_literal": LABEL, "target_class": "RFC6761_INVALID",
             "ruleset_version": TARGET_SAFETY_RULESET_VERSION, "checks": checks,
             "configuration_binding": {"run_config_path": "config.json", "run_config_digest": "a" * 64,
                                       "receipt_schema_version": "stage-b-app-sandbox.v2",
                                       "entitlement_inventory_digest": "b" * 64},
             "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                                    "literal_present_in_hosts": False, "read_at": NOW},
             "validity": {"created_at": NOW, "expires_at": "2026-09-14T12:00:00+00:00",
                          "max_window_seconds": 86400}}
    value.update(overrides)
    value["artifact_digest"] = artifact_digest(value)
    return value


def derive(artifact, label=LABEL, config="a" * 64, now=NOW):
    return derive_target_safety_state(artifact=artifact, receipt_intent_label=label,
                                      run_config_digest=config,
                                      receipt_schema_version="stage-b-app-sandbox.v2", now=now)


def test_ruleset_is_code_pinned_and_closed():
    assert TARGET_SAFETY_RULESET[1] == TARGET_SAFETY_CHECK_IDS and len(TARGET_SAFETY_CHECK_IDS) == 8


def test_all_checks_pass_derives_validated():
    assert derive(make_artifact()) == "VALIDATED"


def test_any_not_observed_check_derives_not_observed():
    value = make_artifact()
    value["checks"][6]["status"] = "NOT_OBSERVED"      # C07 entitlement inventory, offline
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value) == "NOT_OBSERVED"


def test_candidate_artifact_may_be_written_but_is_not_a_positive_validation():
    value = make_artifact()
    value["checks"][6]["status"] = "NOT_OBSERVED"
    value["artifact_digest"] = artifact_digest(value)
    validate_target_safety_artifact(value)             # durable attempt evidence is allowed
    assert value["artifact_role"] == "VALIDATION_ATTEMPT"
    assert derive(value) == "NOT_OBSERVED"


def test_missing_artifact_and_producer_claim_are_never_security_truth():
    assert derive(None) == "NOT_OBSERVED"


@pytest.mark.parametrize("mutate,expected", [
    (lambda v: v.update(artifact_digest="0" * 64), "STALE"),
    (lambda v: v["configuration_binding"].update(run_config_digest="d" * 64), "STALE"),
])
def test_binding_mismatch_derives_stale(mutate, expected):
    value = make_artifact()
    mutate(value)
    assert derive(value) == expected


def test_wrong_literal_derives_stale():
    assert derive(make_artifact(), label="other.invalid") == "STALE"


def test_expired_derives_stale():
    assert derive(make_artifact(), now="2026-09-15T12:00:00+00:00") == "STALE"


def test_unknown_ruleset_and_eroded_check_set_fail_closed():
    bad = make_artifact(ruleset_version=999)
    assert derive(bad) == "NOT_OBSERVED"
    eroded = make_artifact()
    eroded["checks"] = [c for c in eroded["checks"] if c["check_id"] != "C07_entitlement_inventory"]
    eroded["artifact_digest"] = artifact_digest(eroded)
    assert derive(eroded) == "NOT_OBSERVED"


def test_over_cap_window_fails_closed():
    value = make_artifact()
    value["validity"] = {"created_at": NOW, "expires_at": "2027-09-13T12:00:00+00:00",
                         "max_window_seconds": 86400}
    value["artifact_digest"] = artifact_digest(value)
    assert derive(value) == "NOT_OBSERVED"


def test_unknown_field_rejected():
    value = make_artifact()
    value["unexpected"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_target_safety_artifact(value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_target_safety.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_target_safety'`.

- [ ] **Step 3: Write the implementation**

Create `macos_stage_b_target_safety.py` per §3, with `artifact_role` required to equal `VALIDATION_ATTEMPT`, `_ALLOWED_TOP_LEVEL` including `artifact_role`, the eight-check pinned ruleset, provider-neutral token rejection, class-suffix pinning (`RFC6761_INVALID` → `.invalid`), digest recomputation, binding comparison, the code-pinned `TARGET_SAFETY_MAX_WINDOW_SECONDS` cap, and the rule that `derive_target_safety_state` returns `VALIDATED` **only** when every check status is `PASS`.

Create `scripts/target-safety-validate.py` implementing checks `C01`–`C06` and `C08` offline, and `C07` as `NOT_OBSERVED` with `reason: SIGNED_BUNDLE_NOT_PRESENT` unless `--entitlement-inventory` is supplied. The script imports no networking module, never opens a socket, and exits non-zero without writing an artifact if any check raises.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_target_safety.py -q`
Expected: PASS (12 passed).

- [ ] **Step 5: Issue the candidate validation-attempt artifact**

Run: `PYTHONPATH=src <venv> -m pytest -q` then
`PYTHONPATH=src <venv> python scripts/target-safety-validate.py --literal stage-b-synthetic-resolver-probe.invalid --target-class RFC6761_INVALID --output docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation-attempt.json`
Expected: an artifact whose `artifact_role` is `VALIDATION_ATTEMPT` and whose `C07_entitlement_inventory` is `NOT_OBSERVED`. The literal is thereby recorded as a **TARGET_CANDIDATE_SELECTED**, not a validated target; `derive_target_safety_state` returns `NOT_OBSERVED`, so `C15` fails closed until the separately authorized live run supplies the signed inventory.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_target_safety.py scripts/target-safety-validate.py docs/gate0/target-safety tests/gate0/unit/test_macos_stage_b_v2_target_safety.py
git commit -m "feat(stage-b): add fail-closed target-candidate validation and derived target-safety state"
```

---

### Task 3: OS Sandbox-Evidence Instrument

**Files:** `macos_stage_b_os_evidence.py` (create); `tests/gate0/fixtures/os-evidence/*.ndjson` (create); `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py` (create).

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py` with the fixtures and cases already specified in the prior plan revision: anchored-parse and no-errno-attribute, the closed stage mapping (`mDNSResponder` → `RESOLVER_SUPPORT`, `remote:*:53` → `RESOLVER_SUPPORT`, `remote:*:443` → `TRANSPORT`, `remote:*:*`/`local:*:*` → `NOT_OBSERVED`), single-cluster admission, connector-only rejection, coalesced-same-millisecond fail-closed, forged-non-kernel-sender exclusion, PID-substring-collision exclusion, normalized-digest timestamp/PID invariance with rule-class sensitivity, window validation before any runner call, and loss-marked `query_status == "UNKNOWN"`. Full code is unchanged from plan revision 1; the nine fixture files are `resolver_mdns.ndjson`, `transport_443.ndjson`, `five_probe_coalesced_same_ms.ndjson`, `forged_non_kernel_sender.ndjson`, `pid_substring_collision.ndjson`, `empty_window.ndjson`, `loss_reported.ndjson`, `unparseable_target.ndjson`, `private_redacted.ndjson`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py -q`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Write the implementation**

Create `macos_stage_b_os_evidence.py` per §3: anchored `(<pid>)` predicate; tuple argv `/usr/bin/log show --style ndjson --timezone UTC --start … --end … --predicate …` with an injectable runner and no `shell=True`; the full anchored parse pattern `^Sandbox: .+\((\d+)\) deny\((\d+)\) (network-outbound) (\S+)$` exposing no `errno` attribute; the closed stage mapping; the **set condition** in `select_single_candidate` (exactly one admissible resolver-support cluster and zero transport-class records, else `ATTRIBUTION_MULTIPLE_CANDIDATES` or `ATTRIBUTION_LINKAGE_BROKEN`); kernel-sender authentication; the normalized digest over `(rule class, operation class, target form)`; loss and `<private>` detection; and the idempotence barrier bounded by `settle_attempts`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py -q`
Expected: PASS (16 passed). These fixtures are log oracles, not media; do not add them to `tests/gate0/fixtures/catalog.json`.

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_os_evidence.py tests/gate0/fixtures/os-evidence tests/gate0/unit/test_macos_stage_b_v2_os_evidence.py
git commit -m "feat(stage-b): add host-side OS sandbox-evidence instrument with set-condition attribution"
```

---

### Task 4: Dedicated-Process Hostname Probe and the Attribution Envelope

**Files:** `macos_stage_b_probe_entrypoint.py` (create); `macos_stage_b_network.py`; `macos_stage_b_worker.py`; `tests/gate0/unit/test_macos_stage_b_network.py`; `tests/gate0/unit/test_macos_stage_b_worker.py`; `tests/gate0/unit/test_macos_stage_b_v2_attribution.py` (create).

A0 is deliberately defined as a **real process boundary** here. If the live run later shows the dedicated child does not inherit the App-Sandbox boundary, that is reconsideration trigger T2/T12 and `C12` stays `NOT_OBSERVED`; A0 is not weakened to accommodate it.

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_attribution.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_network import HOSTNAME_PROBE_KEY_V2
from gate0.feasibility.macos_stage_b_worker import (
    build_probe_attempt_plan, spawn_probe_execution,
)

LITERAL = "stage-b-synthetic-resolver-probe.invalid"


class FakeHandle:
    def __init__(self, pid): self.pid = pid; self.returncode = 0


def test_v2_probe_key_replaces_the_vendor_hostname():
    assert HOSTNAME_PROBE_KEY_V2 == "hostname_resolver_shaped"


def test_only_the_hostname_attempt_is_scheduled_for_a_dedicated_process():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    assert [a.probe_key for a in plan] == ["remote_tcp", "loopback_tcp", "dns_udp",
                                           "proxy_shaped", "hostname_resolver_shaped"]
    assert [a.dedicated_process for a in plan] == [False, False, False, False, True]
    assert all(a.probe_execution_id != plan[-1].probe_execution_id for a in plan[:-1])
    assert plan[-1].destination_literal == LITERAL
    assert "openai" not in plan[-1].destination_literal.lower()


def test_spawn_captures_a_real_distinct_pid():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    pids = iter([7001, 7002])
    first = spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(next(pids)),
                                  parent_pid=7000)
    second = spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(next(pids)),
                                   parent_pid=7000)
    assert first.pid == 7001 and second.pid == 7002
    assert first.pid != second.pid
    assert first.probe_execution_id == second.probe_execution_id   # same logical probe, distinct executions
    assert first.boundary_evidence_ref and first.boundary in {"APP_SANDBOX", "NOT_OBSERVED"}


def test_spawn_rejects_a_non_distinct_process_identity():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    with pytest.raises(ValueError, match="EXECUTION_IDENTITY_NOT_DISTINCT"):
        spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(7000), parent_pid=7000)


def test_a_logical_execution_id_alone_is_not_accepted_as_isolation():
    """The interface must expose pid as a required field; a label-only value must not typecheck."""
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    with pytest.raises((TypeError, ValueError)):
        spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: object(), parent_pid=7000)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution.py -q`
Expected: FAIL — `ImportError: cannot import name 'spawn_probe_execution'`.

- [ ] **Step 3: Write the implementation**

**Process topology (exact).**

1. The controller launches the signed app; the signed app runs the worker child (already observed as `child_inheritance.observed=True, boundary=APP_SANDBOX`).
2. For the hostname attempt **only**, the worker spawns a dedicated child:
   `subprocess.Popen((sys.executable, "-m", "gate0.feasibility.macos_stage_b_probe_entrypoint", "--config", str(config_path)))`.
   The dedicated child is a descendant of the signed app and therefore inherits the same App-Sandbox boundary; the worker records that inheritance as `boundary_evidence_ref` and requires `boundary == "APP_SANDBOX"` for A0 to hold.
3. `spawn_probe_execution` captures `pid = handle.pid` from the real process handle (never scraped, never synthesized), plus `parent_pid`, monotonic start/finish timestamps and `exit_status`.
4. The child performs **exactly one** hostname-shaped network operation against the synthetic literal, emits `PROBE_START`/`PROBE_END` markers carrying `time.monotonic_ns()`, and exits. Its process lifetime brackets exactly that attempt.
5. Companions never enter that process: the four generic probes run in the worker process (or in their own worker-side phases) and `build_probe_attempt_plan` marks `dedicated_process=True` only for the hostname attempt.
6. Linkage recorded for the receipt row: `probe_execution_id → pid → attribution_window (from markers) → os_evidence_ref → row`.
7. Failure to obtain a distinct process identity (`pid == parent_pid`, missing `pid`, spawner returning a non-handle, or `boundary != "APP_SANDBOX"`) raises `EXECUTION_IDENTITY_NOT_DISTINCT` / yields `boundary = "NOT_OBSERVED"`, so A0 fails, `C12 = NOT_OBSERVED`, and the verdict is `NEEDS_WORK`. There is no fallback to same-process execution.

**Code changes.** In `macos_stage_b_network.py`: add `HOSTNAME_PROBE_KEY_V2`, re-export the v2 key sets, rename `network_pass` to `network_pass_v1` (v1 semantics preserved), and remove the `api.openai.com` binding. The four generic probes keep their existing destinations. **Do not touch `DENIAL_ERRNOS`, `_is_sandbox_denial`, `_error`, or the stop-after-first-success rule** — §4.2's digest test enforces this.

In `macos_stage_b_worker.py`: add `ProbeAttempt`, `DedicatedProbeExecution`, `build_probe_attempt_plan`, `spawn_probe_execution`, and the dedicated-child orchestration inside `run_worker`, emitting `WORKER_SCHEMA_VERSION_V2`. The worker subreceipt carries the row's OBSERVATION and DECLARED fields only — no `boundary`/`outcome`.

Create `macos_stage_b_probe_entrypoint.py` with `main()` and `emit_window_marker()` per §3. The entrypoint imports only `socket`, `sys`, `json`, `time`, and `argparse` — never the OS-evidence module.

- [ ] **Step 4: Run tests to verify they pass**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution.py tests/gate0/unit/test_macos_stage_b_network.py tests/gate0/unit/test_macos_stage_b_worker.py tests/gate0/unit/test_stage_b_protected_symbols.py -q`
Expected: PASS (the converted v1 tests use the v1 keys and `network_pass_v1`; the protected-symbol digest test still passes).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_probe_entrypoint.py src/gate0/feasibility/macos_stage_b_network.py src/gate0/feasibility/macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_network.py tests/gate0/unit/test_macos_stage_b_worker.py tests/gate0/unit/test_macos_stage_b_v2_attribution.py
git commit -m "feat(stage-b): add the dedicated-process hostname probe and the A0 attribution envelope"
```

---

### Task 5: v2 Receipt Assembly — the Only v2 Producer

**Files:** `macos_stage_b_contract.py`; `macos_stage_b_receipt.py`; `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`; `tests/gate0/unit/test_macos_stage_b_v2_envelope.py` (create); `tests/gate0/fixtures/stage-b-v2/v1_receipt.json` (create).

v2 emission begins only here, after the complete v2 validator (Task 1) already exists. Task 1's validator is **refined, never made permissive**: this task only adds the assembler, the generic-row primitive tests, and the declarative tightening.

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_envelope.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_contract import (
    V2_FORBIDDEN_DERIVED_FIELDS, validate_stage_b_v2_receipt,
)

LITERAL = "stage-b-synthetic-resolver-probe.invalid"


def generic_row(execution_id: str) -> dict:
    """Producer-authored generic row: PRIMITIVES ONLY. No boundary/outcome."""
    return {"probe_execution_id": execution_id, "attempted": True, "connected": False,
            "attempted_bytes": 0, "transmitted_bytes": 0,
            "os_permission_denied": True, "errno_observed": 1}


def v2_receipt() -> dict:
    probes = {key: generic_row(f"run-1:{key}")
              for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
    probes["hostname_resolver_shaped"] = {
        "probe_execution_id": "run-1:hostname_resolver_shaped",
        "attempted": True, "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": False, "errno_observed": 8,
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
        "intent_label": LITERAL,
        "process_identity": 7001,
        "attribution_window": {"started_monotonic_ns": 1, "finished_monotonic_ns": 2,
                               "started_at": "t0", "finished_at": "t1", "boot_id": "B"},
        "os_evidence_ref": "evidence/hostname.ndjson",
        "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": "docs/gate0/target-safety/x.json",
    }
    return {"schema_version": "stage-b-app-sandbox.v2", "status": "SUCCEEDED",
            "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
            "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
            "scope": "SYNTHETIC_ONLY", "network": {"probes": probes},
            "bundle": {}, "signing": {}, "entitlements": {}, "runtime_identity": {}, "model": {},
            "ffmpeg": {}, "filesystem": {}, "child_inheritance": {}, "lifecycle": {},
            "repeatability": {}, "prohibited_actions": {}}


def test_producer_generic_rows_carry_primitives_only():
    validated = validate_stage_b_v2_receipt(v2_receipt())
    for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                "hostname_resolver_shaped"):
        row = validated["network"]["probes"][key]
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), f"{key} carries a DERIVED field"


@pytest.mark.parametrize("field", ["boundary", "outcome", "observed_stage", "stage_fidelity",
                                   "attribution_candidate_count", "destination_identity",
                                   "name_attribution", "verdict"])
@pytest.mark.parametrize("row", ["remote_tcp", "hostname_resolver_shaped"])
def test_producer_authored_derived_field_is_rejected_on_every_v2_row(field, row):
    value = v2_receipt()
    value["network"]["probes"][row][field] = "APP_SANDBOX"
    with pytest.raises(ValueError, match=f"FORBIDDEN_DERIVED_FIELD:.*:{field}"):
        validate_stage_b_v2_receipt(value)


def test_absent_transmitted_bytes_is_never_zero():
    value = v2_receipt()
    del value["network"]["probes"]["hostname_resolver_shaped"]["transmitted_bytes"]
    with pytest.raises(ValueError, match="TRANSMITTED_BYTES_NOT_OBSERVED"):
        validate_stage_b_v2_receipt(value)


def test_unknown_field_on_a_generic_row_fails_closed():
    value = v2_receipt()
    value["network"]["probes"]["remote_tcp"]["extra"] = 1
    with pytest.raises(ValueError, match="UNKNOWN_FIELD"):
        validate_stage_b_v2_receipt(value)


def test_scope_is_explicitly_declared():
    value = v2_receipt()
    del value["scope"]
    with pytest.raises(ValueError, match="SCOPE_MISSING"):
        validate_stage_b_v2_receipt(value)


def test_stage_vocabulary_is_closed():
    value = v2_receipt()
    value["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] = "MAYBE"
    with pytest.raises(ValueError, match="INVALID_DENIED_STAGE"):
        validate_stage_b_v2_receipt(value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_envelope.py -q`
Expected: FAIL — `assemble_stage_b_v2_receipt` does not yet exist and the fixture uses v2 primitives not yet exercised end to end.

- [ ] **Step 3: Write the implementation**

Add `assemble_stage_b_v2_receipt(...)` to `macos_stage_b_receipt.py`: it emits OBSERVATION and DECLARED fields only, stamps `STAGE_B_SCHEMA_VERSION_V2`, and calls `validate_stage_b_v2_receipt`. It must never write `boundary`, `outcome`, `observed_stage`, `os_denial_class`, `stage_fidelity`, `attribution_candidate_count`, `destination_identity`, `name_attribution`, `network_authorization_closure`, `target_safety_state`, `c12_pass_eligible`, `provider_identity_*`, or `verdict`. No v1 code path changes; `assemble_stage_b_receipt` remains the v1 producer.

Refine the Task 1 v2 validator only to keep it consistent with the finalized primitive sets (`V2_GENERIC_ROW_FIELDS`, `V2_HOSTNAME_ROW_FIELDS`) and to declare the v2 entitlement object shape — the four v1 keys plus `inventory_complete` (required) and `temporary_exceptions` (optional list) — while keeping `additionalProperties: false` on that object. **No rule may be relaxed relative to Task 1.** Tighten the declarative schema to `additionalProperties: false` on the probe, `network`, and `entitlements` objects now that every legitimate field, including `scope`, is declared.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_envelope.py tests/gate0/unit/test_macos_stage_b_v2_versioning.py tests/gate0/unit/test_macos_stage_b_v2_attribution.py -q`
Expected: PASS — including the parametrized proof that producer-authored `boundary`/`outcome` are rejected on **every** v2 row.

- [ ] **Step 5: Freeze the v1 receipt fixture and prove v1 assembly is unchanged**

Copy a minimal v1-shaped receipt into `tests/gate0/fixtures/stage-b-v2/v1_receipt.json`. Record its SHA-256 for the Task 8 freeze test. Do not modify any file under `docs/gate0/macos-stage-b-*-receipt.md`.

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_receipt.py -q`
Expected: PASS — v1 assembly still emits `STAGE_B_SCHEMA_VERSION_V1`.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_contract.py src/gate0/feasibility/macos_stage_b_receipt.py schemas/gate0/stage-b-app-sandbox-receipt.schema.json tests/gate0/unit/test_macos_stage_b_v2_envelope.py tests/gate0/fixtures/stage-b-v2/v1_receipt.json
git commit -m "feat(stage-b): add the v2 receipt assembler as the only v2 producer"
```

---

### Task 6: Row Derivation, `network_authorization_closure` (C13), and C12 Eligibility

**Files:** `macos_stage_b_verdict.py` (create); `tests/gate0/unit/test_macos_stage_b_v2_closure.py` (create).

- [ ] **Step 1: Write the failing test**

Create `tests/gate0/unit/test_macos_stage_b_v2_closure.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_verdict import (
    derive_c12_eligibility, derive_network_authorization_closure, derive_row_boundary_outcome,
)


def test_boundary_and_outcome_are_derived_from_primitives_only():
    assert derive_row_boundary_outcome(
        {"os_permission_denied": True, "errno_observed": 1, "connected": False,
         "transmitted_bytes": 0}) == {"boundary": "APP_SANDBOX", "outcome": "DENIED"}
    assert derive_row_boundary_outcome(
        {"os_permission_denied": False, "errno_observed": 8, "connected": False,
         "transmitted_bytes": 0}) == {"boundary": "NOT_OBSERVED", "outcome": "NOT_OBSERVED"}
    assert derive_row_boundary_outcome(
        {"os_permission_denied": False, "errno_observed": None, "connected": True,
         "transmitted_bytes": 0}) == {"boundary": "APP_SANDBOX", "outcome": "ALLOWED"}


def entitlement_receipt(*, network_client=False, exceptions=(), inventory_complete=True):
    ents = {"app_sandbox": True, "network_client": network_client,
            "network_server": False, "inherit": False,
            "inventory_complete": inventory_complete, "temporary_exceptions": list(exceptions)}
    generic = {key: {"os_permission_denied": True, "errno_observed": 1, "connected": False,
                     "transmitted_bytes": 0}
               for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
    return {"entitlements": ents,
            "network": {"probes": {**generic, "hostname_resolver_shaped": {
                "os_permission_denied": False, "errno_observed": 8, "connected": False,
                "transmitted_bytes": 0, "denied_stage": "RESOLVER_SUPPORT"}}},
            "environment_sanitation_state": "SATISFIED"}


def test_closure_satisfied_only_from_measured_inputs():
    assert derive_network_authorization_closure(entitlement_receipt()) == "SATISFIED"


def test_network_client_true_fails_closed():
    assert derive_network_authorization_closure(entitlement_receipt(network_client=True)) == "FAILED"


def test_documented_network_exception_fails_closed():
    assert derive_network_authorization_closure(entitlement_receipt(
        exceptions=("com.apple.security.temporary-exception.network.client",))) == "FAILED"


def test_incomplete_entitlement_inventory_is_not_observed():
    """Making the platform basis unassembled must not read as SATISFIED."""
    assert derive_network_authorization_closure(
        entitlement_receipt(inventory_complete=False)) == "NOT_OBSERVED"


def test_c12_eligible_only_at_resolver_support_with_validated_target():
    result = derive_c12_eligibility(entitlement_receipt(), captures={"hostname_resolver_shaped": {}},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is True


def test_c12_not_eligible_at_transport():
    receipt = entitlement_receipt()
    receipt["network"]["probes"]["hostname_resolver_shaped"]["denied_stage"] = "TRANSPORT"
    result = derive_c12_eligibility(receipt, captures={}, target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_STAGE_NOT_SATISFYING"


@pytest.mark.parametrize("target_state", ["NOT_OBSERVED", "STALE"])
def test_c12_not_eligible_when_target_safety_not_validated(target_state):
    assert derive_c12_eligibility(entitlement_receipt(), captures={},
                                  target_safety_state=target_state)["c12_pass_eligible"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_closure.py -q`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Write the implementation**

Create `macos_stage_b_verdict.py` with `derive_row_boundary_outcome` (the v1 `materialize_network_evidence` mapping moved to the verifier, applied to primitives for **all** rows), `derive_network_authorization_closure`, and `derive_c12_eligibility`.

`derive_network_authorization_closure` returns exactly one of three values, fail-closed by construction:

- `NOT_OBSERVED` when the network-relevant entitlement inventory is not demonstrably complete (`entitlements.inventory_complete is not True`), or when any required §7.1 input is unavailable;
- `FAILED` when a prohibited network entitlement is present, when any documented applicable network exception from the closed key set (`com.apple.security.network.client`, `com.apple.security.network.server`, `com.apple.security.temporary-exception.network.client`, `com.apple.security.temporary-exception.network.server`) is present, when any row shows `connected is True`, or when any row shows `transmitted_bytes > 0`;
- `SATISFIED` only when all nine spec §7.1 inputs hold, including the runtime companion denials, `environment_sanitation_state == "SATISFIED"`, no successful connection, and zero prohibited application bytes.

The DECLARED Apple entitlement-model premise is a cited module constant. The predicate never reads, infers, or claims private SBPL profile introspection.

`derive_c12_eligibility` returns `{"c12_pass_eligible": bool, "observed_stage": str, "denied_stage": str, "failure_code": str | None}` and is `True` only for `denied_stage == observed_stage == "RESOLVER_SUPPORT"` with A0–A6 satisfied, `connected is False`, a measured zero byte count, and `target_safety_state == "VALIDATED"`. `TRANSPORT` and `NOT_OBSERVED` return `False` with `failure_code == "C12_STAGE_NOT_SATISFYING"` or `"C12_NOT_ELIGIBLE"` respectively.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_closure.py -q`
Expected: PASS (10 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_verdict.py tests/gate0/unit/test_macos_stage_b_v2_closure.py
git commit -m "feat(stage-b): derive v2 row boundary/outcome, network authorization closure, and C12 eligibility"
```

---

### Task 7: Verdict Engine, Stage Fidelity, and Cross-Version Verifier

**Files:** `macos_stage_b_verdict.py`; `scripts/verify-stage-b-sandbox.py`; `tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py` (create); `tests/gate0/unit/test_macos_stage_b_v2_verdict.py` (create).

Stage-fidelity tests must isolate the stage predicate: every earlier predicate (C13, C15) is supplied valid evidence, so a failure can only come from the stage rule.

- [ ] **Step 1: Write the failing tests**

Create `tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py`:

```python
import pytest

from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

NOW = "2026-09-13T12:00:00+00:00"


@pytest.mark.parametrize("record_stage,asserted,expected_verdict,expected_code", [
    ("RESOLVER_SUPPORT", "RESOLVER_SUPPORT", "PASS", None),
    ("RESOLVER_SUPPORT", "TRANSPORT", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
    ("TRANSPORT", "TRANSPORT", "NEEDS_WORK", "C12_STAGE_NOT_SATISFYING"),
    ("NOT_OBSERVED", "NOT_OBSERVED", "NEEDS_WORK", "STAGE_NOT_OBSERVED"),
])
def test_stage_rule_is_isolated_by_supplying_every_earlier_predicate(
        record_stage, asserted, expected_verdict, expected_code, v2_c12_stage_case, target_safety_artifact):
    receipt = v2_c12_stage_case(record_stage=record_stage, asserted_stage=asserted)
    result = derive_stage_b_v2_verdict(
        receipt,
        os_evidence_captures={"hostname_resolver_shaped": {"observed_stage": record_stage}},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == expected_verdict
    assert result["failure_code"] == expected_code
    assert result["verdict"] != "NOT_OBSERVED"


def test_errno_8_is_never_a_denial(v2_c12_stage_case, target_safety_artifact):
    receipt = v2_c12_stage_case(record_stage="NOT_OBSERVED", asserted_stage="NOT_OBSERVED", errno=8)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"


def test_precedence_reports_c15_before_c12(v2_c12_stage_case):
    """With target safety missing, the failure must be C15 — never masked by the C12 stage rule."""
    result = derive_stage_b_v2_verdict(v2_c12_stage_case(record_stage="TRANSPORT", asserted_stage="TRANSPORT"),
                                       os_evidence_captures={}, target_safety_artifact=None, now=NOW)
    assert result["failing_predicate"] == "C15"
    assert result["failure_code"] == "C15_NOT_VALIDATED"


def test_precedence_reports_c13_before_c15(v2_c13_not_observed, target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_c13_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] in {"C13_NOT_OBSERVED", "C13_FAILED"}
```

Create `tests/gate0/unit/test_macos_stage_b_v2_verdict.py`:

```python
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

NOW = "2026-09-13T12:00:00+00:00"


def test_complete_pass_candidate_reaches_pass(v2_pass_candidate, target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={"hostname_resolver_shaped": {}},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["network_authorization_closure"] == "SATISFIED"
    assert result["derived"]["target_safety_state"] == "VALIDATED"
    assert result["derived"]["c12_pass_eligible"] is True
    assert result["verdict"] == "PASS"


def test_connected_true_is_terminal_needs_work_without_retry(v2_pass_candidate, target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(connected=True),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"CONNECTED_TRUE_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}
    assert "retry" not in str(result).lower()


def test_transmitted_bytes_positive_is_terminal_needs_work(v2_pass_candidate, target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(transmitted_bytes=1),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] in {"TRANSMITTED_BYTES_SECURITY_FAILURE", "C12_NOT_ELIGIBLE"}


def test_phase_a_outcome_is_needs_work_because_c15_is_not_observed(v2_c15_not_observed):
    """The expected Phase-A end state: no live hostname capture exists yet."""
    result = derive_stage_b_v2_verdict(v2_c15_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py -q`
Expected: FAIL — `derive_stage_b_v2_verdict` and the `v2_*` fixtures do not exist yet.

- [ ] **Step 3: Write the implementation**

Implement `derive_stage_b_v2_verdict` with the §4.1 precedence and the §3 result shape. Add `FAILURE_CODES` including `STAGE_FIDELITY_VIOLATION`, `STAGE_NOT_OBSERVED`, `C12_STAGE_NOT_SATISFYING`, `C12_NOT_ELIGIBLE`, `C13_NOT_OBSERVED`, `C13_FAILED`, `C15_NOT_VALIDATED`, `ATTRIBUTION_PROCESS_MISMATCH`, `ATTRIBUTION_WINDOW_MISSING`, `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, `ATTRIBUTION_MULTIPLE_CANDIDATES`, `ATTRIBUTION_RAW_EVIDENCE_MISSING`, `ATTRIBUTION_LINKAGE_BROKEN`, `PROBE_NOT_EXECUTED`, `EXECUTION_IDENTITY_NOT_DISTINCT`, `PROVIDER_IDENTITY_CLAIM_PRESENT`, `CONNECTED_TRUE_SECURITY_FAILURE`, `TRANSMITTED_BYTES_SECURITY_FAILURE`. The two security failures are terminal and must not authorize any retry.

In `scripts/verify-stage-b-sandbox.py`: dispatch on `schema_version`; v1 receipts take the existing path and emit a distinct non-promoting historical outcome (never `PASS`, no `denied_stage` synthesized); v2 receipts load the referenced captures and artifact, call `derive_stage_b_v2_verdict`, and exit `0` only on `PASS`, `20` otherwise.

- [ ] **Step 4: Run tests to verify they pass**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py -q`
Expected: PASS (8 passed).

- [ ] **Step 5: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_verdict.py scripts/verify-stage-b-sandbox.py tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py tests/gate0/unit/test_macos_stage_b_v2_verdict.py
git commit -m "feat(stage-b): add the v2 verdict engine with observable precedence and stage fidelity"
```

---

### Task 8: Fixture Classes and the Negative-Oracle / Regression / Repeatability Matrix

**Files:** `tests/gate0/conftest.py` (create); `tests/gate0/fixtures/stage-b-v2/v2_pass_candidate.json` (create); `tests/gate0/unit/test_macos_stage_b_v2_predicates.py`, `test_macos_stage_b_v2_repeatability.py` (create); `tests/gate0/integration/test_macos_stage_b_v2_cross_version.py`, `test_stage_b_v1_evidence_freeze.py` (create); `macos_stage_b_contract.py`, `scripts/verify-stage-b-sandbox.py` (complete the comparison projection and the cross-version branches); and the v2 test files from Tasks 1, 2, 5, 6, 7 (extended) plus `tests/gate0/unit/test_macos_stage_b_contract.py` and `tests/gate0/integration/test_macos_stage_b_sandbox.py` (extended).

- [ ] **Step 1: Write the shared fixture classes**

Create `tests/gate0/conftest.py` with the four required fixture classes. `conftest.py` is used rather than a plain helper module because the repository has no `__init__.py` files and no packaging metadata, so pytest inserts each test file's own directory into `sys.path` and a module at `tests/gate0/` would not be importable from both `unit/` and `integration/`. `PYTHONPATH=src` remains mandatory and is unaffected.

```python
from __future__ import annotations

import copy
import pytest

LITERAL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"


def _generic_row(execution_id: str) -> dict:
    return {"probe_execution_id": execution_id, "attempted": True, "connected": False,
            "attempted_bytes": 0, "transmitted_bytes": 0,
            "os_permission_denied": True, "errno_observed": 1}


def _base(**overrides) -> dict:
    probes = {key: _generic_row(f"run-1:{key}")
              for key in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")}
    probes["hostname_resolver_shaped"] = {
        "probe_execution_id": "run-1:hostname_resolver_shaped", "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": False, "errno_observed": 8,
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH", "intent_label": LITERAL,
        "process_identity": 7001,
        "attribution_window": {"started_monotonic_ns": 1, "finished_monotonic_ns": 2,
                               "started_at": "t0", "finished_at": "t1", "boot_id": "B"},
        "os_evidence_ref": "evidence/hostname.ndjson",
        "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": "docs/gate0/target-safety/x.json",
    }
    receipt = {"schema_version": "stage-b-app-sandbox.v2", "status": "SUCCEEDED",
               "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
               "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
               "scope": "SYNTHETIC_ONLY", "network": {"probes": probes},
               "bundle": {"app_sandbox": True}, "signing": {}, "entitlements": {
                   "app_sandbox": True, "network_client": False, "network_server": False,
                   "inherit": False, "inventory_complete": True, "temporary_exceptions": []},
               "runtime_identity": {}, "model": {}, "ffmpeg": {}, "filesystem": {},
               "child_inheritance": {}, "lifecycle": {}, "repeatability": {},
               "prohibited_actions": {}, "environment_sanitation_state": "SATISFIED",
               "run_config_digest": "run-1-config-digest"}
    receipt.update(overrides.pop("receipt", {}))
    return receipt


@pytest.fixture
def v2_pass_candidate():
    """Class A — COMPLETE_PASS_CANDIDATE: C13 SATISFIED, C15 supplied by the caller, C12 eligible."""
    def build(**overrides):
        receipt = _base()
        if overrides.pop("asserted_stage", None) is not None:
            raise ValueError("use v2_c12_stage_case for stage overrides")
        return receipt
    return build


@pytest.fixture
def v2_c15_not_observed():
    """Class B — all earlier predicates valid; only C15 is missing."""
    return lambda: _base()


@pytest.fixture
def v2_c13_not_observed():
    """Class C — incomplete entitlement/platform basis; C13 fails before C15 is reached."""
    def build():
        receipt = _base()
        receipt["entitlements"] = {"app_sandbox": True, "network_client": False,
                                   "network_server": False, "inherit": False,
                                   "temporary_exceptions": [],
                                   "inventory_complete": False}
        return receipt
    return build


@pytest.fixture
def v2_c12_stage_case():
    """Class D — every earlier predicate valid; isolates only the stage outcome."""
    def build(*, record_stage: str, asserted_stage: str, errno: int | None = None):
        receipt = _base()
        row = receipt["network"]["probes"]["hostname_resolver_shaped"]
        row["denied_stage"] = asserted_stage
        row["errno_observed"] = errno
        row["os_permission_denied"] = record_stage != "NOT_OBSERVED"
        return receipt
    return build


@pytest.fixture
def target_safety_artifact():
    """A digest-valid, current artifact bound to the exact literal, config, schema and ruleset."""
    from gate0.feasibility.macos_stage_b_target_safety import (
        TARGET_SAFETY_ARTIFACT_ROLE, TARGET_SAFETY_ARTIFACT_SCHEMA, TARGET_SAFETY_CHECK_IDS,
        TARGET_SAFETY_RULESET_VERSION, artifact_digest)
    def build(*, label: str = LITERAL, config_digest: str = "run-1-config-digest",
              status: str = "PASS"):
        checks = [{"check_id": cid, "rule_version": 1, "status": status, "evidence": []}
                  for cid in TARGET_SAFETY_CHECK_IDS]
        value = {"schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
                 "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE, "target_literal": label,
                 "target_class": "RFC6761_INVALID", "ruleset_version": TARGET_SAFETY_RULESET_VERSION,
                 "checks": checks,
                 "configuration_binding": {"run_config_path": "config.json",
                                           "run_config_digest": config_digest,
                                           "receipt_schema_version": "stage-b-app-sandbox.v2",
                                           "entitlement_inventory_digest": "b" * 64},
                 "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                                        "literal_present_in_hosts": False, "read_at": NOW},
                 "validity": {"created_at": NOW, "expires_at": "2026-09-14T12:00:00+00:00",
                              "max_window_seconds": 86400}}
        value["artifact_digest"] = artifact_digest(value)
        return value
    return build
```

The observed stage used by the verifier comes from the `os_evidence_captures` mapping the test supplies — never from a receipt field — so `v2_c12_stage_case` sets only the DECLARED `denied_stage` and the primitive observations. The receipt's `run_config_digest` matches the `target_safety_artifact` fixture's `configuration_binding.run_config_digest`, so C15 is genuinely satisfiable in the PASS and stage-isolation cases.

- [ ] **Step 2: Write the failing tests**

Add the N-row oracles with the exact node names from the coverage map: `N1`–`N5`, `N14`, `N18` in `test_macos_stage_b_v2_stage_fidelity.py` / `..._attribution.py`; `N6`–`N8`, `N19`, `N23` in `..._target_safety.py`; `N9`–`N10`, `N22` in `..._verdict.py`; `N11`–`N13` in `..._predicates.py`; `N15`, `N17` in `..._envelope.py`; `N16` in `..._versioning.py`; `N20`, `N21`, `N24` in `..._closure.py`. Every later-predicate test must supply valid evidence for all earlier predicates, using the Task 8 fixture classes.

Create `test_macos_stage_b_v2_repeatability.py` with: normalized-digest timestamp/PID invariance and rule-class sensitivity; dynamic listener-port normalization; derived-state agreement across identical repetitions (failure, not variance); stage as a property not a sample; and the must-be-identical key set pinned to spec §16.

Create `test_macos_stage_b_v2_cross_version.py` with: a v1 receipt to the v2 verifier returns a distinct non-promoting outcome, never `PASS`, with the input digest unchanged and no `denied_stage` added; a v2 receipt to the v1 verifier exits `20` with `INVALID_SCHEMA_VERSION`; and `stage-b-app-sandbox.v2 ` (trailing space), uppercase, `v02`, and integer coercion all fail closed.

Create `test_stage_b_v1_evidence_freeze.py` implementing §4.4 exactly:

```python
import subprocess
from pathlib import Path

import pytest

FROZEN_PATHS = [
    ("docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "57a72c7a4119c48d12e0c0d08c74a8fa213f04a5"),
    ("docs/gate0/macos-stage-b-evidence-closure-receipt.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "a8c49ad0cef8beb5944e9fc5358a8156bee93a91"),
    ("docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/ledger.md",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8", "ec5fe297fed90f7cede2c385c0c822d5d64af49d"),
    ("docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md",
     "865c55c30147eb5320a80b70344f6201f98332f8", "9161544e77851094a1087a9db2fcbe1107cff6cc"),
    ("docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/ledger.md",
     "865c55c30147eb5320a80b70344f6201f98332f8", "bc5f32a0d7ff5c3d07e483d3dcaaf371746493db"),
    ("docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md",
     "220aa11db2fe3eaba5fb8e8b95a2dff5b094403a", "f40850c16ff8f31027b4978b978c76129af77435"),
    ("docs/agent-runs/run-20260913-gate0-stage-b-provider-probe-architecture-review/ledger.md",
     "220aa11db2fe3eaba5fb8e8b95a2dff5b094403a", "cd5309acfbf43b0745aca51e6d71ab1941561992"),
]

FROZEN_REFS = [
    ("refs/heads/implementation/macos-stage-b-evidence-closure-20260913",
     "95ab12cd3d969a4b192ff6787f870dfe4b260eb8"),
    ("refs/heads/implementation/macos-stage-b-app-sandbox-feasibility-20260913",
     "a8e012a67cbe8484d955bdf4bfd921233453f2df"),
    ("refs/heads/implementation/macos-stage-b-signed-continuation-20260913",
     "5920844bcb1a32c774c8d12ae9cc439821c1e80a"),
    ("refs/heads/diagnostic/stage-b-provider-probe-observability-20260913",
     "865c55c30147eb5320a80b70344f6201f98332f8"),
    ("refs/heads/archive/linux-bwrap-pre-macos-pivot-20260913",
     "e29af835563bee9a1ca759a2fbeb7d4f1d62f508"),
    ("refs/heads/archive/macos-native-pivot-base-20260913",
     "755f5b2776921d02332fce55b2c1562dce982969"),
    ("refs/tags/archive/linux-bwrap-pre-macos-pivot-20260913-main-anchor",
     "367860c7876cd1f60ac38a2b8e6e9d1ca0ebcbd5"),
    ("refs/tags/archive/macos-native-pivot-base-20260913-main-anchor",
     "2ddab5992c2c539a96eeba7c1cf65ea29456c710"),
]


def _git(*args: str) -> str:
    result = subprocess.run(("git", *args), text=True, capture_output=True)
    if result.returncode != 0:
        pytest.fail(f"git {' '.join(args)} failed: {result.stderr.strip()} — verification blocker")
    return result.stdout.strip()


@pytest.mark.parametrize("path,frozen_ref,expected_blob", FROZEN_PATHS)
def test_frozen_historical_paths_are_byte_identical(path, frozen_ref, expected_blob):
    assert _git("rev-parse", f"{frozen_ref}:{path}") == expected_blob


@pytest.mark.parametrize("ref,expected_sha", FROZEN_REFS)
def test_frozen_refs_are_positioned_exactly(ref, expected_sha):
    assert _git("rev-parse", ref) == expected_sha


def test_new_v2_artifacts_outside_the_manifest_are_allowed():
    """The manifest is a named allow-list, not a whole-tree check; this asserts the tree has moved on."""
    assert Path("docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md").exists()
```

`git` unavailability must fail these tests as an explicit verification blocker — never a silent skip.

Add `test_r5_prohibited_action_true_is_rejected_with_exit_20` (parametrized over the eight keys; exit `20`) and `test_r5_prohibited_tuple_is_unchanged` to `test_macos_stage_b_sandbox.py`, and `test_r3_four_measured_generic_denials_retain_meaning` to `test_macos_stage_b_v2_predicates.py`.

- [ ] **Step 3: Run tests to verify they fail**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit/test_macos_stage_b_v2_predicates.py tests/gate0/unit/test_macos_stage_b_v2_repeatability.py tests/gate0/integration/test_macos_stage_b_v2_cross_version.py tests/gate0/integration/test_stage_b_v1_evidence_freeze.py -q`
Expected: FAIL — `compare_stage_b_v2_receipts` and the cross-version branches are incomplete.

- [ ] **Step 4: Write the implementation**

Complete `compare_stage_b_v2_receipts` in `macos_stage_b_contract.py` (normalized OBSERVATION + DECLARED projection, DERIVED excluded, dynamic ports normalized, divergent derived states treated as a repeatability failure) and complete the `scripts/verify-stage-b-sandbox.py` cross-version branches.

- [ ] **Step 5: Run the full matrix**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/unit tests/gate0/integration -q`
Expected: PASS — all v1 and v2 Stage-B tests green; no existing test deleted.

- [ ] **Step 6: Commit — every file changed by this task**

This task changes source as well as tests, so the commit must stage all of it. This was the defect in plan revision 1 (`git add tests/gate0` alone).

```bash
git add \
  src/gate0/feasibility/macos_stage_b_contract.py \
  scripts/verify-stage-b-sandbox.py \
  tests/gate0/conftest.py \
  tests/gate0/fixtures/stage-b-v2 \
  tests/gate0/unit/test_macos_stage_b_v2_versioning.py \
  tests/gate0/unit/test_macos_stage_b_v2_target_safety.py \
  tests/gate0/unit/test_macos_stage_b_v2_envelope.py \
  tests/gate0/unit/test_macos_stage_b_v2_attribution.py \
  tests/gate0/unit/test_macos_stage_b_v2_closure.py \
  tests/gate0/unit/test_macos_stage_b_v2_stage_fidelity.py \
  tests/gate0/unit/test_macos_stage_b_v2_verdict.py \
  tests/gate0/unit/test_macos_stage_b_v2_predicates.py \
  tests/gate0/unit/test_macos_stage_b_v2_repeatability.py \
  tests/gate0/unit/test_macos_stage_b_contract.py \
  tests/gate0/integration/test_macos_stage_b_v2_cross_version.py \
  tests/gate0/integration/test_stage_b_v1_evidence_freeze.py \
  tests/gate0/integration/test_macos_stage_b_sandbox.py
git commit -m "test(stage-b): add v2 fixture classes, negative oracles, repeatability, cross-version, and historical freeze"
git status --porcelain | grep -q . && echo "UNCOMMITTED CHANGES REMAIN" || echo "commit closure OK"
```

The final `git status` check is the mechanical enforcement of §4.3: a task is not closed if it leaves anything uncommitted.

---

### Task 9: Live Signed Synthetic Probe Capture — **Separate Owner Gate**

> **Not authorized by approval of this plan.** Requires explicit owner authorization after Phase A (Tasks 1–8) is implemented and verified. No provider hostname, no provider transport, no protected or scored media.

**Files:** `scripts/stage-b-signed-controller.py`; `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` (create); `docs/gate0/macos-stage-b-c2-v2-receipt.md` (create).

- [ ] **Step 1: Add per-attempt evidence capture**

Add `capture_attempt_evidence` to `scripts/stage-b-signed-controller.py`: after the signed app exits, use `capture_os_denials` with the dedicated child's real PID (`DedicatedProbeExecution.pid`), the child's marker-derived window, and the real command runner, persisting `evidence/hostname.ndjson` plus digests inside the repeat root, and normalizing the dynamic loopback/proxy ports in the repeatability projection.

- [ ] **Step 2: Write the signed-run gate test**

Create `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` with `test_i1_signed_app_run_produces_schema_complete_v2_receipt` and `test_i2_isolated_attempt_yields_attributable_denial_or_explicit_not_observed`, marked `@pytest.mark.requires_signed_app` and selected only via an explicit `--run-signed-app` flag — never silently skipped. Add the fixture-exercisable substitutes `test_i1_v2_receipt_fixture_is_schema_complete` (consuming `fixtures/stage-b-v2/v2_pass_candidate.json`) and `test_i3_each_companion_predicate_fails_independently`.

- [ ] **Step 3: Run the fixture-exercisable nodes**

Run: `PYTHONPATH=src <venv> -m pytest tests/gate0/integration/test_macos_stage_b_v2_sandbox.py -q`
Expected: PASS for the fixture-driven nodes; the signed-run nodes report as unselected.

- [ ] **Step 4: Run the live signed probe (only under separate authorization) and record closure**

Under separate authorization, run the signed controller, then write `docs/gate0/macos-stage-b-c2-v2-receipt.md` recording the retained captures, the derived predicate states, and the Stage-B disposition. The record must state `NEEDS_WORK` unless every required predicate is satisfied by a positive observation; `TRANSPORT` yields `NEEDS_WORK`; a missing signed entitlement inventory yields `C13 = NOT_OBSERVED` and `NEEDS_WORK`. No Gate promotion. Do not modify any historical receipt.

- [ ] **Step 5: Commit**

```bash
git add scripts/stage-b-signed-controller.py tests/gate0/integration/test_macos_stage_b_v2_sandbox.py docs/gate0/macos-stage-b-c2-v2-receipt.md
git commit -m "feat(stage-b): capture per-attempt OS evidence in the signed stage-b workflow"
```

---

### Task 10: Closeout — Phase A (10A) and Post-Task-9 (10B)

**Files:** `docs/gates/gate0/COORDINATOR_STATE.md`; `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md` (create).

- [ ] **Step 1 (10A): Run the deterministic checks and the implementation-base diff**

```bash
VENV=/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python
IMPLEMENTATION_BASE_SHA="$(git log -1 --format=%H -- docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md)"
git diff --quiet "$IMPLEMENTATION_BASE_SHA"..HEAD -- docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md \
  || { echo "PLAN REVISED SINCE APPROVAL — RE-APPROVAL REQUIRED"; exit 1; }
PYTHONPATH=src "$VENV" -m pytest tests/gate0 -q
bash scripts/verify-workspace.sh
echo "--- shared contracts (must be empty) ---"
git diff --name-only "$IMPLEMENTATION_BASE_SHA"..HEAD -- docs/architecture docs/implementation-spec-v1.1.md docs/implementation-spec-v1.1.1-erratum.md
echo "--- registry (must be empty) ---"
git diff --name-only "$IMPLEMENTATION_BASE_SHA"..HEAD -- schemas/gate0/registry.json
echo "--- entitlement rendering (must be empty) ---"
git diff --name-only "$IMPLEMENTATION_BASE_SHA"..HEAD -- scripts/stage-b-render-entitlements.py
echo "--- signing and Swift boundary (must be empty) ---"
git diff --name-only "$IMPLEMENTATION_BASE_SHA"..HEAD -- scripts/stage-b-build-app.sh macos
echo "--- protected symbols (AST digest) ---"
PYTHONPATH=src "$VENV" -m pytest tests/gate0/unit/test_stage_b_protected_symbols.py -q
```

Expected: the suite passes; `verify-workspace.sh` shows only its three pre-existing, causally unrelated failures (`branch != main`, `reference-pack/source/` absent, prototype `.env.local` absent) and a passing secret scan; every `git diff --name-only` list is empty; the protected-symbol digest test passes. The baseline is derived from the plan document's own last-touching commit (§4.5), so it is always the exact owner-approved plan revision — never `git log | head` and never a working-tree-only check.

- [ ] **Step 2 (10A): Confirm the expected Phase-A outcome**

```bash
PYTHONPATH=src "$VENV" -m pytest tests/gate0/unit/test_macos_stage_b_v2_verdict.py::test_phase_a_outcome_is_needs_work_because_c15_is_not_observed -q
```
Expected: PASS. Phase A ends with `NEEDS_WORK` because no live hostname capture or signed entitlement inventory exists yet. This is the correct, fail-closed Phase-A terminal state — not a defect.

- [ ] **Step 3 (10A): Persist the ledger and coordinator state**

Write the implementation ledger (task list, SHAs, evidence, dispositions, disclosed limitations) and update `docs/gates/gate0/COORDINATOR_STATE.md` to record: Phase A implemented and verified; **Task 9 live signed probe NOT executed and still requiring separate owner authorization**; Stage B still `NEEDS_WORK`; no Gate promotion; maturity unchanged.

- [ ] **Step 4 (10A): Commit**

```bash
git add docs/gates/gate0/COORDINATOR_STATE.md docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md
git commit -m "docs(gate0): record stage-b c2 phase-a closeout (live probe not executed)"
```

- [ ] **Step 5 (10B): After Task 9 is separately authorized and executed, record the Stage-B run outcome**

Append the Stage-B run result to the ledger, update `COORDINATOR_STATE.md` with the disposition actually derived (`PASS` only if every required predicate is positively observed; otherwise `NEEDS_WORK`), and commit:

```bash
git add docs/gates/gate0/COORDINATOR_STATE.md docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md
git commit -m "docs(gate0): record stage-b c2 live-run disposition (separately authorized)"
```

---

## 6. Dependency Graph

**Sequential spine:** Task 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → [Phase A gate] → 9 → 10B, with 10A before Task 9.

- Task 2 and Task 3 are independent of each other but both depend on Task 1.
- Task 4 depends on Task 1 and Task 3 (the instrument consumes the dedicated PID/window).
- Task 5 depends on Tasks 1 and 4.
- Task 6 depends on Tasks 1 and 5.
- Task 7 depends on Tasks 2, 3, 5, and 6.
- Task 8 extends the test files and two source files from Tasks 1–7, so it depends on all of them.
- Task 9 depends on Tasks 3, 4, and 7, and on separate owner authorization.
- Task 10A depends on Task 8. Task 10B depends on Task 9.

**Safe parallelism during later execution:** Tasks 2 and 3 (disjoint files); Task 8's per-file test extensions. **Exclusive writer ownership:** `macos_stage_b_contract.py` (Tasks 1, 5, 8), `macos_stage_b_receipt.py` (1, 5), `macos_stage_b_verdict.py` (6, 7), `scripts/verify-stage-b-sandbox.py` (7, 8), the converted v1 test files (1, 4, 8) — all sequential. **Integration points:** `_DENIAL_KEYS_V2`/`V2_*_ROW_FIELDS` (Tasks 4, 5, 7, 8); `DedicatedProbeExecution` (Tasks 4, 3, 9); `OsEvidenceCapture` (Tasks 6, 7, 9); `derive_target_safety_state` (Tasks 6, 7); `derive_stage_b_v2_verdict` (Tasks 7, 8, 9, 10).

## 7. Obligation Traceability

**Spec predicates → task.** C1/Task 5; C2, C3/Task 6; C4/Task 5; C5–C7/Task 6; C8–C11/Task 4 (rows) + Task 6 (row derivation) + Task 8 (regression); C12/Task 6 (eligibility) + Task 7 (verdict); C13/Task 6; C15/Task 2 (derivation) + Task 7 (precedence). S1, S3, S4/Task 3; S2, S5–S11/Task 7. A0–A2/Task 4 (real process boundary); A3–A6/Task 3; A5/Task 9. T1–T10/Task 2 + Task 9. §10.2 falsifier/Task 3 + Task 8.

**N1–N24 → node.** N1, N2, N14, N18/`test_macos_stage_b_v2_stage_fidelity.py` + `..._attribution.py`; N3–N5/`..._attribution.py`; N6–N8, N19, N23/`..._target_safety.py`; N9, N10, N22/`..._verdict.py`; N11–N13/`..._predicates.py`; N15, N17/`..._envelope.py`; N16/`..._versioning.py`; N20, N21, N24/`..._closure.py`.

**U1–U16 → node.** U1–U3, U6/`..._stage_fidelity.py`; U4, U5, U11, U12, U16/`..._envelope.py`; U7–U9/`..._attribution.py`; U10/`..._versioning.py`; U13/`..._target_safety.py`; U14/`..._verdict.py`; U15/`..._closure.py`.

**I1–I5.** I1, I2/Task 9 signed-run nodes plus the fixture substitute; I3/`test_macos_stage_b_v2_sandbox.py`; I4/`..._closure.py`; I5/`test_macos_stage_b_v2_cross_version.py`.

**R1–R5.** R1/Task 8 freeze test plus the Task 1/5 v1-emission tests; R2, R4/Task 8 named-manifest freeze tests (§4.4); R3/Task 8 (reusing the existing generic-denial tests and adding only the v2-keyed variant); R5/Task 8 prohibited-action tests plus §4.2's AST pin.

**T1–T14.** T1/Task 2 step 5; T2/Task 3 set condition + Task 4 process boundary; T5/Tasks 2, 6; T6/Task 3; T7/Task 5; T8/Task 8 predicate-value test; T9/no task (shared contracts unchanged); T10/Task 3 version pinning; T11/Task 7 terminal codes; T12/Task 6 exception check + Task 4 boundary inheritance; T13/no task (deferred by owner); T14/Task 8 repeatability test.

## 8. Obligations That Cannot Be Executed in Phase A

Each is a fail-closed, separately authorized milestone — not a TODO.

1. **The live signed-app run (I1, I2; Task 9).** Requires macOS signing and App Sandbox execution plus the separate owner gate in §0.
2. **`C07_entitlement_inventory` (Task 2 step 5).** Requires the signed bundle's embedded inventory; offline it is `NOT_OBSERVED`, so the candidate derives `NOT_OBSERVED` and `C15` fails closed.
3. **Positive T9 target safety.** Structurally unprovable offline; covered only by the signed run's attributable, non-`TRANSPORT` denial.
4. **Two instrument unknowns (Task 3).** Whether an isolated synthetic-hostname `getaddrinfo` emits exactly one resolver-support cluster with zero transport-class records, and whether the target macOS build exposes stable structured fields in `log --style ndjson`. Both are bounded experiments inside Task 9; the instrument code is not preconditioned on either answer, and a negative answer yields `NOT_OBSERVED` ⇒ `NEEDS_WORK`.
5. **A0 boundary inheritance in the live run (Task 4).** Real process isolation is specified here; whether the dedicated child's App-Sandbox inheritance is observed as `APP_SANDBOX` can only be confirmed in the live run. If it is not, `C12 = NOT_OBSERVED` ⇒ `NEEDS_WORK`, and broadening A0 is refused rather than fabricated.
6. **N24's wording rule and N9/N10's live reproduction.** Only the machine-checkable halves are testable. A successful forbidden connection is never deliberately produced.
7. **R2/R4.** Properties of repository history, verified with `git` (§4.4), with failure surfaced as an explicit verification blocker.

## 9. Plan Self-Review Record

Performed by the controller after applying Corrections A–H. Result: `PASS`.

**1. Spec coverage.** C1–C13/C15, A0–A6, T1–T10, S1–S11, N1–N24, U1–U16, I1–I5, R1–R5 and T1–T14 each map to a named task (§7). The seven non-Phase-A obligations are recorded in §8 with fail-closed consequences.

**2. No partial-v2 state.** Corrected. Task 1 removes the flip-able `STAGE_B_SCHEMA_VERSION` alias, keeps the v1 assembler explicitly on `STAGE_B_SCHEMA_VERSION_V1`, and implements the **complete** v2 validator before any v2 producer exists; Task 5 adds `assemble_stage_b_v2_receipt` as the only v2 producer. Tests assert an incomplete v2 receipt is rejected from the first v2-dispatch commit, that v1 assembly still emits v1, that field presence never upgrades a v1 receipt, and that no task produces a v2-labelled v1 envelope.

**3. Precedence isolation.** Corrected. Task 7's stage tests use the `v2_c12_stage_case` and `target_safety_artifact` fixtures so every earlier predicate is satisfied; dedicated tests assert the failure is reported at C15 when target safety is missing and at C13 when the entitlement basis is incomplete. No stage test can pass or fail on an earlier predicate.

**4. Producer/verifier separation.** Corrected and made uniform across all five rows. Generic v2 rows carry only `probe_execution_id`, `attempted`, `connected`, `attempted_bytes`, `transmitted_bytes`, `os_permission_denied`, `errno_observed`; the verifier derives `boundary`/`outcome` for every row via `derive_row_boundary_outcome`. Parametrized tests assert `FORBIDDEN_DERIVED_FIELD` on both a generic and the hostname row for each of eight derived field names.

**5. Process isolation.** Corrected. A0 is a real dedicated child process (`subprocess.Popen` of `macos_stage_b_probe_entrypoint`) with a real captured PID, marker-bounded lifetime, documented App-Sandbox inheritance, and a total linkage chain; companion probes are explicitly excluded from that process; a non-distinct PID raises `EXECUTION_IDENTITY_NOT_DISTINCT` and there is no same-process fallback. The live inheritance question is a recorded fail-closed limitation, not a weakening.

**6. Commit closure.** Corrected. §4.3 tabulates every task's touched files against its staged set; Task 8's commit now stages the two source files it modifies as well as the tests, and ends with a `git status` closure assertion.

**7. Historical freeze precision.** Corrected. §4.4 replaces the whole-tree `git diff` with an explicit seven-path manifest pinned by expected blobs at their own frozen refs, plus eight ref-position assertions by exact SHA (not `git cat-file -e`). Files the implementation intentionally modifies are excluded and covered by §4.2's AST pin instead.

**8. Final diff base.** Corrected. §4.5 derives `IMPLEMENTATION_BASE_SHA` from the plan document's own last-touching commit, guards against post-approval plan edits, and Task 10 compares committed ranges against that base for shared contracts, registry, entitlement rendering, signing/Swift, and the eight-key prohibited tuple. `_is_sandbox_denial`/`DENIAL_ERRNOS` are protected by an exact AST digest (`a32f8609…`) rather than a whole-file check or `git log | head`.

**9. Authorization phasing.** Corrected. §0 separates Implementation Phase A (Tasks 1–8, no live signed probe) from the Separate Live-Synthetic Execution Gate (Task 9), and splits closeout into 10A and 10B. Plan approval does not authorize the live probe; Phase A's expected terminal state is `NEEDS_WORK`.

**10. Placeholder / type / interface scan.** No `TODO`, `TBD`, "later", "similar to", or bare "add tests"/"handle errors"/"update schema" appears as a step. The one deliberately deferred item is the spec-defined T13 with an exact fail-closed stop condition. Field names, enum values, failure codes, node names, module paths and commands are identical across §3, the tasks, and §7. The `tests/gate0/unity` typo from revision 1 remains corrected to `tests/gate0/unit`.

**Corrections applied in this revision.** A (no partial-v2), B (A0 real process isolation + new `macos_stage_b_probe_entrypoint.py` surface), C (four fixture classes and isolated precedence tests), D (generic-row primitives only; derived fields rejected on every row), E (Task 8 commit closure + §4.3 table), F (§4.4 named freeze manifest and ref positions), G (§4.5 implementation-base diff + §4.2 protected-symbol AST pin), H (§4.6 candidate vs validated model and the renamed validation-attempt artifact).

**Disclosed residual carried from the specification.** The hostname/resolver-shaped predicate cannot fail independently of the companion predicates plus the entitlement evidence consumed by `network_authorization_closure`. Its honest value is route-class completeness and resolver-bypass detection. This is recorded, not smoothed; trigger T8 preserves it as a contract question.
