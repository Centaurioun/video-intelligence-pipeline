# Gate-2 M2/M3 Synthetic Reliability Scaffolding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the smallest reversible, local-only, synthetic Gate-2 scaffolding that mechanises the approved G2-WP1 design — a sealed preregistration protocol, deterministic synthetic workload fixtures, an attempt/job/projection test model, deterministic fault injectors, measurement capture with distribution summaries, an evidence-to-mechanism decision engine with a reachable clean negative, the `T1`–`T9` falsification harness with design-faithful licences, **derived** evidence collection, and a fail-closed maturity verifier that computes `M2_SCAFFOLDED` then `M3_SYNTHETIC_READY` from that evidence.

**Architecture:** One new Gate-2-local package `src/gate2/` of small single-responsibility modules. It reuses the frozen Gate-0 *pure* primitives (`gate0.canonical_json`, `gate0.identity`) for canonical bytes and opaque IDs instead of duplicating them, and never calls a Gate-0 stage body. All tests run on the standard library `unittest` runner, so no third-party package is installed and no network is touched. Gate-0 `src/`, `schemas/`, `config/`, `tests/` and `requirements/gate0.lock` are never modified. Exactly one shared-path edit is required: a minimal, fail-closed widening of the workspace verifier's `src/` allowlist, authorised by design decision `AR-2`.

**Tech Stack:** Python 3.14.7 (measured present), standard library only — `unittest`, `json`, `hashlib`, `re`, `statistics`, `dataclasses`, `enum`, `pathlib`, `subprocess`, `random`, `argparse`. No pytest. No third-party dependency. No installation. No network.

---

## Spec

**Approved design authority (bind exactly):**

- Path: `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
- `APPROVED_DESIGN_BLOB_SHA`: `0fee9ae94c1640e665edd98ac11305838fd099ec`
- Erratum commit: `a546e65b76a990e6e40d3f67619a8fa2e63bc855`
- Prior reviewed blob: `3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d`

**Frozen bindings (referenced, never modified):**

| Binding | Value |
| --- | --- |
| `SHARED_CONTRACT_BLOB` (`docs/architecture/CANONICAL_CONTRACTS.md`) | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| `SHARED_CONTRACT_SHA256` (content digest of the same file) | `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa` |
| `GATE0_SURFACE_AGGREGATE_SHA256` (109 files under `src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0`) | `2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7` |
| `GATE_EXECUTION_BASE_SHA` | `2d9981c1de62b77df6b095aadbc72439a86356a3` |
| Resource policy blob | `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c` |
| Executor amendment blob | `24b7e1cf3f75bae8428b420e01bd620a3c353686` |

Both frozen-surface digests are **content** addresses, so the `M2-4` check is environment-independent and does not require Git.

**Deliverable maturity:** `M1_CONTRACTED` → `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY`. Nothing beyond.

---

## Scope

**In scope:** the measurement and decision apparatus only.

**Explicit non-goals — must not appear in any task:**

- Executing this plan (writing it is the deliverable of the authorising run).
- `M4_OUTCOME_GATED_READY` or any outcome-gated claim.
- Real, protected or archive media.
- Provider/cloud inference, network egress, model download or change.
- Gate-0 remediation: `DEP-1`, `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10` stay parked.
- Adopting, installing, deploying or recommending any of the nine mechanisms.
- Modifying `docs/architecture/CANONICAL_CONTRACTS.md` or any Gate-0 path.

**Owner-approved decisions implemented:** `AR-1` (no contract change, no Gate-0 repair), `AR-2` (Gate-2-local artifact surface; authorises the single verifier widening), `AR-3` (synthetic-only; the real serial baseline stays parked), `AR-4` (experiment-local bounds only, labelled synthetic/protocol-test), `AR-5` (idempotency-key formula unchanged; serialization defect parked), `AR-6` (no mechanism justified; ceiling `M3_SYNTHETIC_READY`).

---

## Existing structure map (verified before planning)

| Path | State | Bearing on this plan |
| --- | --- | --- |
| `src/gate0/**` | 34 modules, byte-identical to `origin/main` | Frozen. Supplies `canonical_json` and `identity` primitives; its stage bodies return `NOT_OBSERVED`/20 and are never depended on |
| `src/gate0/canonical_json.py` | canonical byte encoding | Reused as the single digest authority |
| `src/gate0/identity.py` | `opaque_id`, `digest_bytes`, `digest_json` | Reused; avoids the duplicated-derivation defect in the design's register |
| `schemas/gate0/**` | 16 frozen Gate-0 schemas | Untouched; Gate 2 declares its own under `schemas/gate2/` (`AR-2`) |
| `config/gate0/default.json` | frozen Linux/bwrap-era runtime identity | Untouched; Gate 2 declares its own under `config/gate2/` |
| `requirements/gate0.lock` | pins `pytest==8.3.3` | Untouched; Gate 2 pins only its interpreter identity |
| `scripts/verify-workspace.sh` | fails if any `src/` file is outside `src/README.md` and `src/gate0/*` | **One explicit widening required** (Task 1), cited to `AR-2` |
| `scripts/verify-gate0.py` | Gate-0 validator | Untouched; Gate 2 gets its own verifier |
| `tests/` | unguarded by the workspace verifier | Gate-2 tests live here |
| `pytest` on this host | not installed under Python 3.14.7 | Gate-2 tests use stdlib `unittest`; no install, no network |
| `src/gate0/__init__.py` | absent (namespace package) | Importing `gate0.identity` executes no stage body |

**Measured environment facts:** `python3` = 3.14.7; `python3 -m unittest` present; `ffmpeg`/`ffprobe` present but unused; `/usr/bin/python3.11` and `/usr/bin/bwrap` absent (Gate-0-only concerns, parked as `DEP-9`); `gh`, `rg`, `ruby` present for the workspace verifier.

---

## File structure

| File | Responsibility |
| --- | --- |
| `src/gate2/__init__.py` | Package marker, `SCHEMA_VERSION`, frozen binding constants |
| `src/gate2/schema.py` | Minimal JSON-Schema-subset validator (union types, placeholder rejection) |
| `src/gate2/protocol.py` | Preregistration inputs `I1`–`I10`, sealing (`I10`), preconditions `P1`–`P8` |
| `src/gate2/workload.py` | Deterministic synthetic workload fixtures |
| `src/gate2/model.py` | Synthetic logical-job / attempt / projection model and predicates |
| `src/gate2/faults.py` | Deterministic fault injectors, with disjoint harnessed / not-yet-harnessed / unreachable registers |
| `src/gate2/measure.py` | Measurement capture; MEASURED vs NOT_OBSERVED; distribution summaries |
| `src/gate2/decision.py` | Deficit classes `C1`–`C7`, dispositions `BR-1`–`BR-9`, nine mechanisms, `decide()` |
| `src/gate2/discrimination.py` | Per-class positive **and** false-suggestion cases (`M3-4`) |
| `src/gate2/metaguard.py` | Clean-negative reachability guard (`M2-9`) |
| `src/gate2/experiments.py` | `T1`–`T9` with design-faithful, limb-conditional licences |
| `src/gate2/runner.py` | `S0`–`S9` synthetic protocol run; identity/observation split; `BR` reachability |
| `src/gate2/evidence.py` | **Derived** evidence collection for every `M2`/`M3` criterion |
| `src/gate2/maturity.py` | `M2_CRITERIA`, `M3_CRITERIA`, fail-closed `evaluate_maturity()` |
| `src/gate2/verify.py` | Maps criteria to derived evidence keys; `evaluate_bundle()` |
| `src/gate2/cli.py` | `seal`, `run`, `decide`, `evidence`, `maturity` subcommands |
| `schemas/gate2/preregistration.json` | Gate-2-local preregistration schema |
| `schemas/gate2/measurement.json` | Gate-2-local measurement schema |
| `schemas/gate2/disposition.json` | Gate-2-local disposition schema |
| `config/gate2/default.json` | Gate-2 synthetic configuration + frozen bindings |
| `requirements/gate2.lock` | Gate-2 interpreter identity (no third-party dependency) |
| `tests/gate2/__init__.py`, `tests/gate2/unit/__init__.py`, `tests/gate2/integration/__init__.py` | Package markers for dotted `unittest` targets |
| `tests/gate2/unit/test_*.py`, `tests/gate2/integration/test_*.py` | Tests, one module per responsibility |
| `tests/gate2/fixtures/protocol/*.json` | Six protocol fixtures (Task 4) |
| `scripts/verify-gate2.sh` | Gate-2 verifier: suite + frozen-surface + Gate-0-surface + dependency + egress + forbidden-claim scans |
| `docs/gates/gate2/receipts/*.md` | M2 receipt, M3 receipt, scope receipt |

---

## Dependency and ownership map

**READY — this plan.** The governing instruction's §7 responsibilities `A`–`K` (measurement/preregistration contract; synthetic workload fixtures; attempt/job/projection test model; deterministic fault-injection harness; measurement capture; evidence-to-mechanism decision engine; falsification experiments `T1`–`T9`; `M2`/`M3` verifier; valid/invalid protocol fixtures; determinism/rebuildability tests; documentation/receipts) map to Tasks 2–16.

**PARKED — represented here only by fakes, interfaces or markers; never repaired:**

| DEP | Parked as | Representation |
| --- | --- | --- |
| `DEP-1` executable real serial Gate-0 baseline | `PARKED_UPSTREAM_GATE0` | `gate2.workload` generates its own synthetic jobs; no Gate-0 stage body is called |
| `DEP-2` Gate-0 `STAGE_REENTRY` retry remediation | `PARKED_GATE0_REMEDIATION` | retry-as-new-attempt is a Gate-2 abstract predicate carrying `UPSTREAM_PARKED_DEP-2` |
| `DEP-3` Gate-0 attempt serialization reconstruction | `PARKED_GATE0_REMEDIATION` | the Gate-2 model retains every field; the Gate-0 defect is recorded, not fixed |
| `DEP-4` Gate-0 projection rebuild entrypoint | `PARKED_UPSTREAM_GATE0` | `gate2.model.rebuild_projection` rebuilds from Gate-2 records only, carrying `UPSTREAM_PARKED_DEP-4` |
| `DEP-5` real authorized Gate-2 workload | `PARKED_UPSTREAM_DEPENDENCY` | synthetic fixtures only |
| `DEP-6` frozen real upstream dependency set | `PARKED_UPSTREAM_DEPENDENCY` | the *synthetic* protocol freezes its own Gate-2-local bindings; the real upstream set stays parked |
| `DEP-7` real outcome-protocol contention bound | `PARKED_FOR_REAL_OUTCOME_PROTOCOL` | experiment-local bounds only (`AR-4`) |
| `DEP-8` Gate-2 measurement artifact type | `RESOLVED_FOR_SYNTHETIC_GATE2_PLANNING` | `schemas/gate2/*` under the Derived Artifact + Policy envelope (`AR-2`) |
| `DEP-9` accepted real runtime/sandbox identity | `PARKED_UPSTREAM_DEPENDENCY` | `requirements/gate2.lock` + `config/gate2/default.json` declare the observed interpreter only |
| `DEP-10` Gate-0 transition↔attempt referential integrity | `PARKED_GATE0_REMEDIATION` | fault class `(m)` is exercised against the Gate-2 model, carrying `UPSTREAM_PARKED_DEP-10` |

No task modifies `src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0` or `requirements/gate0.lock`; `scripts/verify-gate2.sh` asserts this mechanically.

---

## Design-identifier mapping

| Design identifier | Implemented as | Exercised by |
| --- | --- | --- |
| Inputs `I1`–`I10` | `gate2.protocol.ProtocolInputs` fields + `seal()` → `freeze_digest` | Task 2 tests; Task 4 fixtures |
| Preconditions `P1`–`P8` | `gate2.protocol.check_preconditions()` → `PreconditionResult` | Task 2 tests (`P4`, `P5`, `P6`, `P8`); Task 14 `BR-9` |
| Steps `S0`–`S9` | `gate2.runner.run_synthetic_protocol()` emits a record per step | Task 14 coverage test |
| Dispositions `BR-1`–`BR-9` | `gate2.decision.Disposition` | `BR-1`/`BR-2`/`BR-3`/`BR-9` Task 14; `BR-4`/`BR-5`/`BR-6`/`BR-7`/`BR-8` Task 10 |
| Deficit classes `C1`–`C7` | `gate2.decision.DeficitClass` + `gate2.discrimination` | Task 10 tests; Task 11 discrimination |
| Fault classes `(a)`–`(m)` | `gate2.faults.FaultClass` + three disjoint registers | Task 7 tests; Task 8 coverage |
| Experiments `T1`–`T9` | `gate2.experiments.EXPERIMENTS` | Task 13 tests |
| Nine mechanisms | `gate2.decision.MECHANISMS`, every row `adoption: false` | Task 10, Task 13, Task 16 scans |
| Criteria `M2-1`–`M2-9` | `gate2.maturity.M2_CRITERIA` + `gate2.verify.M2_EVIDENCE` | Task 15, Task 16 |
| Criteria `M3-1`–`M3-8` | `gate2.maturity.M3_CRITERIA` + `gate2.verify.M3_EVIDENCE` | Task 15, Task 16 |
| Restart/recovery predicates `R-1`–`R-6` (design §7) | `gate2.model.recovery_predicates()` | Task 6 tests |

---

## Task 1: Gate-2 package skeleton and the one required verifier widening

**Files:**
- Modify: `scripts/verify-workspace.sh:244-256`
- Create: `src/gate2/__init__.py`
- Create: `requirements/gate2.lock`
- Create: `config/gate2/default.json`
- Create: `tests/gate2/__init__.py`, `tests/gate2/unit/__init__.py`, `tests/gate2/integration/__init__.py`
- Test: `tests/gate2/unit/test_package.py`

- [ ] **Step 1: Write the failing test**

```python
"""Gate-2 package skeleton and frozen binding constants."""
import hashlib
import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


class TestPackage(unittest.TestCase):
    def test_schema_version_is_gate2_v1(self):
        import gate2
        self.assertEqual(gate2.SCHEMA_VERSION, "gate2.v1")

    def test_package_exposes_the_frozen_binding_constants(self):
        import gate2
        self.assertEqual(gate2.SHARED_CONTRACT_BLOB,
                         "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b")
        self.assertEqual(gate2.APPROVED_DESIGN_BLOB,
                         "0fee9ae94c1640e665edd98ac11305838fd099ec")
        self.assertEqual(gate2.SHARED_CONTRACT_SHA256,
                         "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa")
        self.assertEqual(gate2.GATE0_SURFACE_AGGREGATE_SHA256,
                         "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7")

    def test_config_repeats_the_same_bindings(self):
        config = json.loads((REPO_ROOT / "config/gate2/default.json").read_text(encoding="utf-8"))
        import gate2
        self.assertEqual(config["bindings"]["shared_contract_blob"], gate2.SHARED_CONTRACT_BLOB)
        self.assertEqual(config["bindings"]["approved_design_blob"], gate2.APPROVED_DESIGN_BLOB)
        self.assertEqual(config["bindings"]["shared_contract_sha256"], gate2.SHARED_CONTRACT_SHA256)
        self.assertEqual(config["bindings"]["gate0_surface_aggregate_sha256"],
                         gate2.GATE0_SURFACE_AGGREGATE_SHA256)

    def test_config_declares_synthetic_experiment_local_bounds(self):
        config = json.loads((REPO_ROOT / "config/gate2/default.json").read_text(encoding="utf-8"))
        bounds = config["experiment_bounds"]
        self.assertTrue(bounds)
        for name, value in bounds.items():
            self.assertIsInstance(value, (int, float), msg=name)
            self.assertEqual(config["bound_scope"][name], "SYNTHETIC_PROTOCOL_TEST")

    def test_lock_file_declares_no_third_party_dependency(self):
        text = (REPO_ROOT / "requirements/gate2.lock").read_text(encoding="utf-8")
        self.assertNotIn("==", text)
        self.assertIn("NO third-party dependencies", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_package -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/__init__.py`:

```python
"""Gate 2 — Reliability / Scale synthetic scaffolding.

Gate-2-local measurement and decision apparatus.  This package never mutates the
frozen shared contract, never calls a Gate-0 stage body, and never adopts a
reliability mechanism.
"""
from __future__ import annotations

SCHEMA_VERSION = "gate2.v1"

# Frozen bindings.  Consumed, never modified.
SHARED_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
SHARED_CONTRACT_SHA256 = "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa"
GATE0_SURFACE_AGGREGATE_SHA256 = "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7"
APPROVED_DESIGN_BLOB = "0fee9ae94c1640e665edd98ac11305838fd099ec"
ERRATUM_COMMIT_SHA = "a546e65b76a990e6e40d3f67619a8fa2e63bc855"
GATE_EXECUTION_BASE_SHA = "2d9981c1de62b77df6b095aadbc72439a86356a3"
RESOURCE_POLICY_BLOB = "7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c"
EXECUTOR_AMENDMENT_BLOB = "24b7e1cf3f75bae8428b420e01bd620a3c353686"

MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1

FROZEN_SURFACE_TREES = ("src/gate0", "schemas/gate0", "config/gate0", "tests/gate0")
```

`config/gate2/default.json`:

```json
{
  "schema_version": "gate2.v1",
  "synthetic_only": true,
  "bindings": {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "shared_contract_sha256": "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa",
    "gate0_surface_aggregate_sha256": "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
    "erratum_commit_sha": "a546e65b76a990e6e40d3f67619a8fa2e63bc855",
    "gate_execution_base_sha": "2d9981c1de62b77df6b095aadbc72439a86356a3",
    "resource_policy_blob": "7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c",
    "executor_amendment_blob": "24b7e1cf3f75bae8428b420e01bd620a3c353686"
  },
  "runtime": {
    "interpreter_path": "python3",
    "observed_version": "3.14.7",
    "third_party_dependencies": []
  },
  "resource_ceiling": {
    "heavy_local_exec_max_concurrent_without_new_measurement": 1,
    "same_gate_simultaneous_writer_controllers": 1
  },
  "experiment_bounds": {
    "duplicate_work_count": 0,
    "recovery_attempt_count": 2,
    "conservation_residual": 0
  },
  "bound_scope": {
    "duplicate_work_count": "SYNTHETIC_PROTOCOL_TEST",
    "recovery_attempt_count": "SYNTHETIC_PROTOCOL_TEST",
    "conservation_residual": "SYNTHETIC_PROTOCOL_TEST"
  },
  "policy": {
    "permitted_artifact_types": [
      "gate2_preregistration",
      "gate2_measurement",
      "gate2_disposition",
      "gate2_receipt"
    ]
  }
}
```

`requirements/gate2.lock`:

```text
# Gate-2 synthetic scaffolding intentionally has NO third-party dependencies.
# The observed interpreter identity is recorded in config/gate2/default.json
# runtime.observed_version = 3.14.7.
# Real capacity/reliability measurement remains parked (DEP-9): the Gate-0
# declared runtime (/usr/bin/python3.11) and sandbox (/usr/bin/bwrap) are absent
# on this host, and no accepted real runtime identity exists.
```

`tests/gate2/__init__.py`, `tests/gate2/unit/__init__.py`, `tests/gate2/integration/__init__.py`: each contains exactly the single line `# Gate-2 test package marker.` These markers exist so that both `python3 -m unittest tests.gate2.unit.test_x` and `discover -s tests/gate2 -t .` resolve; without them `discover` skips the subdirectories.

**The single verifier widening.** This edit is authorised by design decision `AR-2` (Gate-2-local artifact surface) and is fail-closed: the allowlist remains deny-by-default for every other path. In `scripts/verify-workspace.sh`, replace the comment block and the `find` predicate:

```bash
# Gate-0 and Gate-2 implementation are separately authorised under src/gate0/ and
# src/gate2/ (design decision AR-2). Keep the source boundary fail-closed:
# src/README.md is repository documentation, and every other src path must be
# within an authorised subtree.
unexpected_source_path="$(find src -type f \
  ! -path 'src/README.md' \
  ! -path 'src/gate0/*' \
  ! -path 'src/gate2/*' \
  -print -quit)"
if [[ -z "$unexpected_source_path" ]]; then
  pass 'source files are limited to src/README.md and the authorized src/gate0/ and src/gate2/ subtrees'
else
  fail "unexpected source file exists outside the authorized gate0/gate2 subtrees: $unexpected_source_path"
fi
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_package -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Run the broader regression**

Run: `bash scripts/verify-workspace.sh 2>&1 | grep -E 'source files are limited|unexpected source file'`
Expected: `PASS  source files are limited to src/README.md and the authorized src/gate0/ and src/gate2/ subtrees`

Run: `bash scripts/verify-workspace.sh 2>&1 | grep -c '^FAIL'`
Expected: `3` — the same three pre-existing environmental failures present at Gate-2 activation (`local branch is not main`; unpopulated `external/`; absent `prototype .video-analyzer/.env.local`). **No new failure may appear.** If the count differs, stop and report the difference rather than adjusting the expectation.

- [ ] **Step 6: Commit**

```bash
git add scripts/verify-workspace.sh src/gate2/__init__.py config/gate2/default.json requirements/gate2.lock tests/gate2
git commit -m "feat(gate2): add gate2 package skeleton and widen src boundary allowlist (AR-2)"
```

---

## Task 2: Preregistration inputs, sealing and precondition checks

**Files:**
- Create: `src/gate2/protocol.py`
- Test: `tests/gate2/unit/test_protocol.py`

- [ ] **Step 1: Write the failing test**

```python
"""Protocol inputs I1-I10, freeze sealing (I10) and preconditions P1-P8."""
import unittest

from gate2.protocol import ProtocolError, ProtocolInputs, check_preconditions

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}


def inputs(**overrides):
    base = dict(
        workload_identity={"jobs": 4, "stages": 3, "artifact_bytes": 128},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 7, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    )
    base.update(overrides)
    return ProtocolInputs(**base)


class TestSeal(unittest.TestCase):
    def test_freeze_digest_is_deterministic_and_hex64(self):
        first = inputs().seal().freeze_digest
        second = inputs().seal().freeze_digest
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in first))

    def test_seal_ignores_field_insertion_order(self):
        a = inputs().seal().freeze_digest
        b = inputs(workload_identity={"artifact_bytes": 128, "stages": 3, "jobs": 4}).seal().freeze_digest
        self.assertEqual(a, b)

    def test_any_input_change_changes_the_seal(self):
        a = inputs().seal().freeze_digest
        b = inputs(experiment_bounds={"duplicate_work_count": 1}).seal().freeze_digest
        self.assertNotEqual(a, b)

    def test_verify_seal_accepts_the_original_payload(self):
        sealed = inputs().seal()
        self.assertTrue(sealed.verify({}))

    def test_verify_seal_rejects_a_tampered_input(self):
        sealed = inputs().seal()
        with self.assertRaises(ProtocolError):
            sealed.verify({"workload_identity": {"jobs": 5, "stages": 3, "artifact_bytes": 128}})

    def test_verify_seal_rejects_an_unknown_input(self):
        sealed = inputs().seal()
        with self.assertRaises(ProtocolError):
            sealed.verify({"not_an_input": {}})

    def test_placeholder_input_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(classification_rule={"x": "TODO"}).seal()

    def test_null_input_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(metric_definitions={"metric_id": None}).seal()

    def test_mechanism_preselection_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(classification_rule={"note": "adopt redis for durability"}).seal()

    def test_invalid_evidence_class_is_rejected(self):
        with self.assertRaises(ProtocolError):
            inputs(evidence_class_declaration={"duplicate_work_count": "BR-1"}).seal()


class TestPreconditions(unittest.TestCase):
    def test_all_preconditions_hold_when_upstream_bindings_are_frozen(self):
        sealed = inputs(upstream_bindings_frozen=True).seal()
        result = check_preconditions(sealed)
        self.assertTrue(result.all_met, msg=f"unmet={result.unmet}")

    def test_p6_is_unmet_when_upstream_bindings_are_not_frozen(self):
        result = check_preconditions(inputs(upstream_bindings_frozen=False).seal())
        self.assertIn("P6", result.unmet)
        self.assertFalse(result.all_met)

    def test_p4_is_unmet_without_a_bound_policy_decision(self):
        result = check_preconditions(
            inputs(policy_authority={}, upstream_bindings_frozen=True).seal())
        self.assertIn("P4", result.unmet)

    def test_p4_is_met_by_a_denied_decision_so_that_BR2_stays_reachable(self):
        result = check_preconditions(
            inputs(policy_authority={"policy_decision_id": "p", "decision": "DENY"},
                   upstream_bindings_frozen=True).seal())
        self.assertNotIn("P4", result.unmet)

    def test_p5_is_unmet_without_a_numeric_bound(self):
        result = check_preconditions(
            inputs(experiment_bounds={}, upstream_bindings_frozen=True).seal())
        self.assertIn("P5", result.unmet)

    def test_p8_is_unmet_above_the_resource_ceiling(self):
        result = check_preconditions(
            inputs(fault_capacity_protocol={"fault_class": "a", "boundary": "b", "seed": 1,
                                            "repetitions": 1, "concurrency": 2},
                   upstream_bindings_frozen=True).seal())
        self.assertIn("P8", result.unmet)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_protocol -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.protocol'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/protocol.py`:

```python
"""Gate-2 preregistration inputs I1-I10, freeze sealing (I10), preconditions P1-P8.

Design reference: approved G2-WP1 design sections 9.2-9.3.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Mapping

from gate0.identity import digest_json

I_FIELDS = (
    "workload_identity",
    "configuration_identity",
    "fault_capacity_protocol",
    "metric_definitions",
    "experiment_bounds",
    "classification_rule",
    "evidence_class_declaration",
    "run_attempt_identity",
    "policy_authority",
)

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

_MECHANISM_TOKENS = (
    "redis", "kafka", "qdrant", "lance", "sqlite", "celery", "rabbitmq",
    "zookeeper", "nats", "lease", "durable queue", "durable scheduler",
    "vector service", "drive materializer", "proxy service",
)

_MAX_CONCURRENCY = 1


class ProtocolError(ValueError):
    """A protocol input, seal or precondition is invalid.  Fail closed."""


@dataclass(frozen=True)
class ProtocolInputs:
    workload_identity: Mapping[str, Any]
    configuration_identity: Mapping[str, Any]
    fault_capacity_protocol: Mapping[str, Any]
    metric_definitions: Mapping[str, Any]
    experiment_bounds: Mapping[str, Any]
    classification_rule: Mapping[str, Any]
    evidence_class_declaration: Mapping[str, Any]
    run_attempt_identity: Mapping[str, Any]
    policy_authority: Mapping[str, Any]
    bindings: Mapping[str, str]
    upstream_bindings_frozen: bool = True

    def canonical_payload(self) -> dict[str, Any]:
        return {name: dict(getattr(self, name)) for name in I_FIELDS} | {
            "bindings": dict(self.bindings)
        }

    def seal(self) -> "SealedProtocol":
        payload = self.canonical_payload()
        _reject_placeholders(payload)
        _reject_mechanism_preselection(payload)
        _require_evidence_classes(self.evidence_class_declaration)
        return SealedProtocol(inputs=self, freeze_digest=digest_json(payload))


@dataclass(frozen=True)
class SealedProtocol:
    inputs: ProtocolInputs
    freeze_digest: str

    def verify(self, observed: Mapping[str, Any]) -> bool:
        """Recompute the seal over an observed payload.

        ``observed`` supplies a subset of the sealed inputs; unspecified fields
        come from the sealed inputs, so any tampered field is detected.
        """
        payload = self.inputs.canonical_payload()
        for key, value in observed.items():
            if key not in payload:
                raise ProtocolError(f"unknown protocol input: {key}")
            payload[key] = dict(value)
        if digest_json(payload) != self.freeze_digest:
            raise ProtocolError("freeze digest mismatch")
        return True

    def to_dict(self) -> dict[str, Any]:
        return {"freeze_digest": self.freeze_digest, "inputs": self.inputs.canonical_payload()}


@dataclass(frozen=True)
class PreconditionResult:
    met: tuple[str, ...]
    unmet: tuple[str, ...]

    @property
    def all_met(self) -> bool:
        return not self.unmet


def _reject_placeholders(payload: Mapping[str, Any]) -> None:
    placeholders = {"", "todo", "tbd", "xxx", "placeholder", "changeme", "0" * 64}

    def walk(value: Any, path: str) -> None:
        if isinstance(value, Mapping):
            for key, item in value.items():
                walk(item, f"{path}.{key}")
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                walk(item, f"{path}[{index}]")
        elif isinstance(value, str):
            if value.strip().casefold() in placeholders:
                raise ProtocolError(f"placeholder value at {path}")
        elif value is None:
            raise ProtocolError(f"null value at {path}")

    walk(payload, "inputs")


def _reject_mechanism_preselection(payload: Mapping[str, Any]) -> None:
    def walk(value: Any) -> None:
        if isinstance(value, Mapping):
            for item in value.values():
                walk(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item)
        elif isinstance(value, str):
            token = value.casefold()
            for banned in _MECHANISM_TOKENS:
                if banned in token:
                    raise ProtocolError(f"mechanism preselection: {banned}")

    walk(payload)


def _require_evidence_classes(declaration: Mapping[str, Any]) -> None:
    if not declaration:
        raise ProtocolError("evidence class declaration must not be empty")
    for name, value in declaration.items():
        if value not in CANONICAL_EVIDENCE_CLASSES:
            raise ProtocolError(f"invalid evidence class for {name}: {value!r}")


def check_preconditions(sealed: SealedProtocol) -> PreconditionResult:
    """Evaluate P1-P8.  Any unmet precondition yields BR-9 PRECONDITION_UNMET."""
    inputs_ = sealed.inputs
    met: list[str] = []
    unmet: list[str] = []

    def record(ok: bool, name: str) -> None:
        (met if ok else unmet).append(name)

    protocol = inputs_.fault_capacity_protocol
    record(bool(inputs_.workload_identity), "P1")
    record(bool(inputs_.configuration_identity), "P2")
    record(isinstance(protocol.get("seed"), int)
           and int(protocol.get("repetitions", 0)) >= 1, "P3")
    record(bool(inputs_.policy_authority.get("policy_decision_id")), "P4")
    record(_all_numeric(inputs_.experiment_bounds), "P5")
    record(bool(inputs_.upstream_bindings_frozen), "P6")
    record(inputs_.configuration_identity.get("producer",
                                              "deterministic_tool") == "deterministic_tool", "P7")
    record(int(protocol.get("concurrency", 1)) <= _MAX_CONCURRENCY, "P8")
    return PreconditionResult(tuple(met), tuple(unmet))


def _all_numeric(bounds: Mapping[str, Any]) -> bool:
    return bool(bounds) and all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in bounds.values()
    )


def with_seed(sealed: SealedProtocol, seed: int) -> SealedProtocol:
    """Return a re-sealed protocol with a different seed (a new generation)."""
    protocol = dict(sealed.inputs.fault_capacity_protocol) | {"seed": seed}
    return replace(sealed.inputs, fault_capacity_protocol=protocol).seal()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_protocol -v`
Expected: PASS (16 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (21 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/protocol.py tests/gate2/unit/test_protocol.py
git commit -m "feat(gate2): add protocol inputs, freeze sealing and precondition checks"
```

---

## Task 3: Gate-2 schema validator with union-type and placeholder support

**Files:**
- Create: `src/gate2/schema.py`
- Create: `schemas/gate2/preregistration.json`
- Test: `tests/gate2/unit/test_schema.py`

- [ ] **Step 1: Write the failing test**

```python
"""Minimal JSON-Schema-subset validation, including union types."""
import unittest

from gate2.schema import SchemaError, load_schema, validate

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["freeze_digest", "generation", "supersedes"],
    "properties": {
        "freeze_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$", "placeholder": False},
        "generation": {"type": "integer", "minimum": 1},
        "supersedes": {"type": ["string", "null"]},
        "tags": {"type": "array", "items": {"type": "string", "placeholder": False}},
    },
}


def document(**overrides):
    base = {"freeze_digest": "a" * 64, "generation": 1, "supersedes": None}
    base.update(overrides)
    return base


class TestValidate(unittest.TestCase):
    def test_valid_document_passes(self):
        validate(document(), SCHEMA)

    def test_union_type_accepts_each_member_and_rejects_others(self):
        validate(document(supersedes=None), SCHEMA)
        validate(document(supersedes="hyp_gate2_1"), SCHEMA)
        with self.assertRaises(SchemaError):
            validate(document(supersedes=7), SCHEMA)

    def test_missing_required_field_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate({"freeze_digest": "a" * 64, "generation": 1}, SCHEMA)

    def test_unknown_field_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(extra=1), SCHEMA)

    def test_pattern_violation_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(freeze_digest="zz"), SCHEMA)

    def test_placeholder_values_are_rejected(self):
        for bad in ("", "TODO", "TBD", "0" * 64):
            with self.assertRaises(SchemaError):
                validate(document(freeze_digest=bad), SCHEMA)

    def test_minimum_violation_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(generation=0), SCHEMA)

    def test_array_item_placeholder_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(tags=["ok", "TBD"]), SCHEMA)

    def test_repository_preregistration_schema_loads(self):
        self.assertEqual(load_schema("preregistration")["$id"], "gate2.preregistration")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_schema -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.schema'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/schema.py`:

```python
"""A deliberately small JSON-Schema subset for Gate-2-local artifacts.

Supports type (including a union list), required, properties,
additionalProperties, items, enum, pattern, minimum, and a non-standard
``placeholder: false`` extension that rejects placeholder values.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas" / "gate2"

PLACEHOLDERS = frozenset({"", "todo", "tbd", "xxx", "placeholder", "changeme", "0" * 64})

_TYPES = {
    "object": lambda v: isinstance(v, Mapping),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class SchemaError(ValueError):
    """The document violates the schema.  Fail closed."""


def load_schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMA_DIR / f"{name}.json").read_text(encoding="utf-8"))


def expected_types(schema: Mapping[str, Any]) -> tuple[str, ...]:
    declared = schema.get("type")
    if declared is None:
        return ()
    if isinstance(declared, str):
        return (declared,)
    return tuple(declared)


def validate(document: Any, schema: Mapping[str, Any], path: str = "$") -> None:
    types = expected_types(schema)
    if types:
        unknown = [name for name in types if name not in _TYPES]
        if unknown:
            raise SchemaError(f"{path}: unsupported schema type(s) {unknown}")
        if not any(_TYPES[name](document) for name in types):
            raise SchemaError(f"{path}: expected one of {types}")

    if "enum" in schema and document not in schema["enum"]:
        raise SchemaError(f"{path}: value not in enum")

    if isinstance(document, str):
        if "pattern" in schema and re.fullmatch(schema["pattern"], document) is None:
            raise SchemaError(f"{path}: pattern mismatch")
        if schema.get("placeholder") is False and document.strip().casefold() in PLACEHOLDERS:
            raise SchemaError(f"{path}: placeholder value rejected")

    if isinstance(document, (int, float)) and not isinstance(document, bool):
        if "minimum" in schema and document < schema["minimum"]:
            raise SchemaError(f"{path}: below minimum")

    if isinstance(document, Mapping):
        for name in schema.get("required", ()):
            if name not in document:
                raise SchemaError(f"{path}: missing required field {name}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for name in document:
                if name not in properties:
                    raise SchemaError(f"{path}: unknown field {name}")
        for name, subschema in properties.items():
            if name in document:
                validate(document[name], subschema, f"{path}.{name}")

    if isinstance(document, list) and "items" in schema:
        for index, item in enumerate(document):
            validate(item, schema["items"], f"{path}[{index}]")
```

`schemas/gate2/preregistration.json`:

```json
{
  "$id": "gate2.preregistration",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "generation", "hypothesis_id", "supersedes", "change_reason", "freeze_digest", "shared_contract_blob", "approved_design_blob", "inputs"],
  "properties": {
    "schema_version": {"type": "string", "enum": ["gate2.v1"]},
    "generation": {"type": "integer", "minimum": 1},
    "hypothesis_id": {"type": "string", "pattern": "^[a-z0-9][a-z0-9_-]{0,127}$", "placeholder": false},
    "supersedes": {"type": ["string", "null"]},
    "change_reason": {"type": "string", "placeholder": false},
    "freeze_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$", "placeholder": false},
    "shared_contract_blob": {"type": "string", "enum": ["c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"]},
    "approved_design_blob": {"type": "string", "enum": ["0fee9ae94c1640e665edd98ac11305838fd099ec"]},
    "inputs": {"type": "object", "additionalProperties": true}
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_schema -v`
Expected: PASS (9 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (30 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/schema.py schemas/gate2/preregistration.json tests/gate2/unit/test_schema.py
git commit -m "feat(gate2): add schema validator with union-type support and preregistration schema"
```

---

## Task 4: Protocol fixtures — valid accepted, five invalid variants rejected

**Files:**
- Create: `tests/gate2/fixtures/protocol/valid.json`
- Create: `tests/gate2/fixtures/protocol/missing_digest.json`
- Create: `tests/gate2/fixtures/protocol/placeholder.json`
- Create: `tests/gate2/fixtures/protocol/stale_contract.json`
- Create: `tests/gate2/fixtures/protocol/mechanism_preselect.json`
- Create: `tests/gate2/fixtures/protocol/child_network.json`
- Create: `tests/gate2/integration/test_protocol_fixtures.py`

- [ ] **Step 1: Write the failing test**

```python
"""Valid sealed protocol accepted; every invalid variant rejected."""
import json
import unittest
from pathlib import Path

from gate2.protocol import ProtocolError, ProtocolInputs, check_preconditions
from gate2.schema import SchemaError, load_schema, validate

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "tests/gate2/fixtures/protocol"

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def base_payload():
    return dict(
        workload_identity={"jobs": 4, "stages": 3, "artifact_bytes": 128},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 7, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    )


class TestValidProtocol(unittest.TestCase):
    def test_all_five_fixtures_exist(self):
        for name in ("valid.json", "missing_digest.json", "placeholder.json",
                     "stale_contract.json", "mechanism_preselect.json", "child_network.json"):
            self.assertTrue((FIXTURES / name).is_file(), msg=name)

    def test_valid_fixture_passes_schema_and_preconditions(self):
        sealed = ProtocolInputs(**base_payload()).seal()
        document = load("valid.json")
        document["freeze_digest"] = sealed.freeze_digest
        validate(document, load_schema("preregistration"))
        self.assertTrue(check_preconditions(sealed).all_met)


class TestInvalidProtocols(unittest.TestCase):
    def test_missing_digest_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("missing_digest.json"), load_schema("preregistration"))

    def test_placeholder_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("placeholder.json"), load_schema("preregistration"))

    def test_stale_shared_contract_binding_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(load("stale_contract.json"), load_schema("preregistration"))

    def test_mechanism_preselecting_fixture_is_rejected_by_the_protocol(self):
        fixture = load("mechanism_preselect.json")
        payload = base_payload() | {"classification_rule": {"note": fixture["change_reason"]}}
        with self.assertRaises(ProtocolError):
            ProtocolInputs(**payload).seal()

    def test_child_network_fixture_names_a_forbidden_egress_surface(self):
        fixture = load("child_network.json")
        payload = base_payload() | {"classification_rule": {"transport": fixture["inputs"]["transport"]}}
        with self.assertRaises(ProtocolError):
            ProtocolInputs(**payload).seal()

    def test_missing_experiment_local_bound_is_rejected_by_preconditions(self):
        sealed = ProtocolInputs(**(base_payload() | {"experiment_bounds": {}})).seal()
        self.assertIn("P5", check_preconditions(sealed).unmet)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_protocol_fixtures -v`
Expected: FAIL — `FileNotFoundError` for `tests/gate2/fixtures/protocol/valid.json`.

- [ ] **Step 3: Write minimal implementation**

Each fixture is a complete document. `valid.json` carries a zero digest that the test overwrites with the real seal; the four other fixtures carry exactly one defect each.

`valid.json`:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "hyp_gate2_synthetic_1",
  "supersedes": null,
  "change_reason": "initial synthetic preregistration",
  "freeze_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"jobs": 4, "stages": 3, "artifact_bytes": 128}
}
```

`missing_digest.json` — identical to `valid.json` with the `"freeze_digest"` line removed:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "hyp_gate2_synthetic_1",
  "supersedes": null,
  "change_reason": "initial synthetic preregistration",
  "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"jobs": 4, "stages": 3, "artifact_bytes": 128}
}
```

`placeholder.json` — identical to `valid.json` with `"hypothesis_id": "TODO"`:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "TODO",
  "supersedes": null,
  "change_reason": "initial synthetic preregistration",
  "freeze_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"jobs": 4, "stages": 3, "artifact_bytes": 128}
}
```

`stale_contract.json` — identical with a stale contract digest:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "hyp_gate2_synthetic_1",
  "supersedes": null,
  "change_reason": "initial synthetic preregistration",
  "freeze_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "shared_contract_blob": "1111111111111111111111111111111111111111111111111111111111111111",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"jobs": 4, "stages": 3, "artifact_bytes": 128}
}
```

`mechanism_preselect.json` — a valid document whose `change_reason` preselects a mechanism:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "hyp_gate2_synthetic_1",
  "supersedes": null,
  "change_reason": "adopt redis for durability",
  "freeze_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"jobs": 4, "stages": 3, "artifact_bytes": 128}
}
```

`child_network.json` — a valid document whose inputs name a forbidden transport:

```json
{
  "schema_version": "gate2.v1",
  "generation": 1,
  "hypothesis_id": "hyp_gate2_synthetic_1",
  "supersedes": null,
  "change_reason": "initial synthetic preregistration",
  "freeze_digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
  "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
  "inputs": {"transport": "vector service", "jobs": 4}
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_protocol_fixtures -v`
Expected: PASS (8 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (38 tests).

- [ ] **Step 6: Commit**

```bash
git add tests/gate2/fixtures/protocol tests/gate2/integration/test_protocol_fixtures.py
git commit -m "test(gate2): add valid and five invalid protocol fixtures"
```

---

## Task 5: Deterministic synthetic workload fixtures

**Files:**
- Create: `src/gate2/workload.py`
- Test: `tests/gate2/unit/test_workload.py`

- [ ] **Step 1: Write the failing test**

```python
"""Deterministic synthetic workloads; no media, no Gate-0 stage bodies."""
import unittest

from gate2.workload import DIMENSIONS, WorkloadSpec, generate


def spec(**overrides):
    base = dict(jobs=4, stages=3, artifact_bytes=128, cost_units=5, fault_position=2, seed=11)
    base.update(overrides)
    return WorkloadSpec(**base)


class TestDeterminism(unittest.TestCase):
    def test_same_spec_yields_identical_fixture_digest(self):
        self.assertEqual(generate(spec()).fixture_digest, generate(spec()).fixture_digest)

    def test_different_seed_changes_the_digest(self):
        self.assertNotEqual(generate(spec()).fixture_digest,
                            generate(spec(seed=12)).fixture_digest)

    def test_declared_shape_is_honoured(self):
        fixture = generate(spec(jobs=3, stages=2, artifact_bytes=64, cost_units=1, fault_position=0))
        self.assertEqual(len(fixture.jobs), 3)
        for job in fixture.jobs:
            self.assertEqual(len(job.stages), 2)
            self.assertEqual(len(job.stages[0].artifact), 64)

    def test_declared_dimensions_are_exactly_the_approved_set(self):
        self.assertEqual(DIMENSIONS,
                         ("jobs", "stages", "artifact_bytes", "cost_units", "fault_position",
                          "concurrency", "repetitions"))

    def test_concurrency_above_the_resource_ceiling_is_rejected(self):
        with self.assertRaises(ValueError):
            generate(spec(jobs=2, stages=1, artifact_bytes=8, cost_units=1,
                          fault_position=0, concurrency=2))

    def test_scaling_law_is_declared(self):
        fixture = generate(spec(jobs=2, stages=2, artifact_bytes=16, cost_units=3, fault_position=1))
        self.assertEqual(fixture.scaling_law,
                         "linear_in_jobs_times_stages_times_artifact_bytes")

    def test_cost_is_synthetic_and_never_wall_clock(self):
        fixture = generate(spec(jobs=1, stages=1, artifact_bytes=8, cost_units=7, fault_position=0))
        self.assertEqual(fixture.jobs[0].stages[0].cost_units, 7)
        self.assertFalse(fixture.uses_wall_clock)

    def test_fault_position_must_index_a_declared_stage(self):
        with self.assertRaises(ValueError):
            generate(spec(stages=2, fault_position=5))

    def test_to_dict_is_stable(self):
        self.assertEqual(generate(spec()).to_dict(), generate(spec()).to_dict())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_workload -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.workload'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/workload.py`:

```python
"""Deterministic synthetic workload fixtures for Gate 2.

Fixtures derive from one declared seed.  They never read media, never call a
Gate-0 stage body, and never sleep: synthetic cost is an integer unit count, not
wall-clock time.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

from gate0.identity import digest_json

DIMENSIONS = (
    "jobs",
    "stages",
    "artifact_bytes",
    "cost_units",
    "fault_position",
    "concurrency",
    "repetitions",
)

MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1


class WorkloadError(ValueError):
    """The requested workload exceeds an authorized dimension."""


@dataclass(frozen=True)
class WorkloadSpec:
    jobs: int
    stages: int
    artifact_bytes: int
    cost_units: int
    fault_position: int
    seed: int
    concurrency: int = 1
    repetitions: int = 2

    def validate(self) -> None:
        for name in ("jobs", "stages", "artifact_bytes", "cost_units", "repetitions"):
            if getattr(self, name) < 1:
                raise WorkloadError(f"{name} must be >= 1")
        if self.fault_position < 0 or self.fault_position >= self.stages:
            raise WorkloadError("fault_position must index a declared stage")
        if self.concurrency > MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT:
            raise WorkloadError(
                "concurrency above the resource-policy ceiling requires a new accepted measurement"
            )

    def to_dict(self) -> dict[str, int]:
        return {name: getattr(self, name) for name in DIMENSIONS}


@dataclass(frozen=True)
class SyntheticStage:
    stage_index: int
    cost_units: int
    artifact: bytes

    @property
    def artifact_digest(self) -> str:
        return hashlib.sha256(self.artifact).hexdigest()


@dataclass(frozen=True)
class SyntheticJob:
    job_index: int
    stages: tuple[SyntheticStage, ...]


@dataclass(frozen=True)
class SyntheticFixture:
    spec: WorkloadSpec
    jobs: tuple[SyntheticJob, ...]
    scaling_law: str
    uses_wall_clock: bool = False

    @property
    def fixture_digest(self) -> str:
        return digest_json(self.to_dict())

    def to_dict(self) -> dict[str, object]:
        return {
            "spec": self.spec.to_dict(),
            "scaling_law": self.scaling_law,
            "uses_wall_clock": self.uses_wall_clock,
            "jobs": [
                {
                    "job_index": job.job_index,
                    "stages": [
                        {
                            "stage_index": stage.stage_index,
                            "cost_units": stage.cost_units,
                            "artifact_digest": stage.artifact_digest,
                        }
                        for stage in job.stages
                    ],
                }
                for job in self.jobs
            ],
        }


def generate(spec: WorkloadSpec) -> SyntheticFixture:
    spec.validate()
    rng = random.Random(spec.seed)
    jobs: list[SyntheticJob] = []
    for job_index in range(spec.jobs):
        stages = tuple(
            SyntheticStage(
                stage_index=stage_index,
                cost_units=spec.cost_units * (stage_index + 1),
                artifact=bytes(rng.randrange(256) for _ in range(spec.artifact_bytes)),
            )
            for stage_index in range(spec.stages)
        )
        jobs.append(SyntheticJob(job_index=job_index, stages=stages))
    return SyntheticFixture(
        spec=spec,
        jobs=tuple(jobs),
        scaling_law="linear_in_jobs_times_stages_times_artifact_bytes",
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_workload -v`
Expected: PASS (9 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (47 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/workload.py tests/gate2/unit/test_workload.py
git commit -m "feat(gate2): add deterministic synthetic workload generator"
```

---

## Task 6: Attempt / job / projection model and restart-recovery predicates

**Files:**
- Create: `src/gate2/model.py`
- Test: `tests/gate2/unit/test_model.py`

- [ ] **Step 1: Write the failing test**

```python
"""Gate-2 synthetic job/attempt/projection model and restart-recovery predicates."""
import unittest

from gate2.model import (
    Attempt,
    JobLedger,
    LogicalJob,
    detect_referential_divergence,
    rebuild_projection,
    recovery_predicates,
)


def job(stage="extract"):
    return LogicalJob(run_id="run_gate2_synth_1", stage=stage,
                      input_digest="a" * 64, config_digest="b" * 64,
                      tool_environment_digest="c" * 64, target_set_digest="d" * 64)


def ledger_with(stage_status="SUCCEEDED", planned=1, stage="extract", **attempt_kwargs):
    ledger = JobLedger(planned=planned)
    ledger.record(Attempt.for_job(job(stage), stage_status=stage_status, **attempt_kwargs))
    return ledger


class TestIdentity(unittest.TestCase):
    def test_two_attempts_of_one_logical_job_share_the_key_not_the_id(self):
        first = Attempt.for_job(job())
        second = Attempt.for_job(job(), retry_of=first.attempt_id)
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertNotEqual(first.attempt_id, second.attempt_id)

    def test_target_set_digest_survives_serialization(self):
        self.assertEqual(Attempt.for_job(job()).to_dict()["target_set_digest"], "d" * 64)

    def test_error_class_and_sealed_survive_serialization(self):
        row = Attempt.for_job(job(), error_class="TRANSIENT_IO").to_dict()
        self.assertEqual(row["error_class"], "TRANSIENT_IO")
        self.assertIn("sealed", row)


class TestRetrySemantics(unittest.TestCase):
    def test_legal_retry(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        candidate = Attempt.for_job(job(), retry_of=previous.attempt_id,
                                    error_class="TRANSIENT_IO")
        self.assertTrue(candidate.is_legal_retry_of(previous))

    def test_retry_of_a_non_transient_failure_is_illegal(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="POLICY_DENIED")
        candidate = Attempt.for_job(job(), retry_of=previous.attempt_id,
                                    error_class="POLICY_DENIED")
        self.assertFalse(candidate.is_legal_retry_of(previous))

    def test_retry_chaining_is_illegal(self):
        first = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        second = Attempt.for_job(job(), retry_of=first.attempt_id, error_class="TRANSIENT_IO")
        third = Attempt.for_job(job(), retry_of=second.attempt_id, error_class="TRANSIENT_IO")
        self.assertFalse(third.is_legal_retry_of(second))

    def test_retry_where_the_target_set_changed_is_illegal(self):
        previous = Attempt.for_job(job(), stage_status="FAILED", error_class="TRANSIENT_IO")
        other = LogicalJob(run_id="run_gate2_synth_1", stage="extract", input_digest="a" * 64,
                           config_digest="b" * 64, tool_environment_digest="c" * 64,
                           target_set_digest="e" * 64)
        candidate = Attempt.for_job(other, retry_of=previous.attempt_id,
                                    error_class="TRANSIENT_IO")
        self.assertFalse(candidate.is_legal_retry_of(previous))

    def test_parked_upstream_marker_is_recorded_on_a_retry(self):
        first = Attempt.for_job(job())
        self.assertIn("UPSTREAM_PARKED_DEP-2", Attempt.for_job(job(), retry_of=first.attempt_id).markers)


class TestLedgerPredicates(unittest.TestCase):
    def test_duplicate_work_is_detected(self):
        ledger = JobLedger(planned=2)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertEqual(ledger.duplicate_work_count(), 1)

    def test_incomplete_work_requires_conservation_plus_a_residual(self):
        ledger = JobLedger(planned=2)
        ledger.record(Attempt.for_job(job("s1"), stage_status="SUCCEEDED"))
        ledger.record(Attempt.for_job(job("s2"), stage_status="FAILED"))
        self.assertTrue(ledger.conservation_holds())
        self.assertTrue(ledger.has_incomplete_work())

    def test_unaccounted_residual_is_a_conservation_violation(self):
        ledger = JobLedger(planned=4)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertFalse(ledger.conservation_holds())

    def test_orphan_and_inconsistent_artifacts_are_detected(self):
        ledger = JobLedger(planned=1)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        ledger.declare_file("stray.tmp")
        ledger.declare_file("artifact-1")
        ledger.claim("artifact-1")
        self.assertEqual(ledger.orphan_files(), ("stray.tmp",))
        ledger.declare_inconsistent("artifact-2")
        self.assertEqual(ledger.inconsistent_artifacts(), ("artifact-2",))

    def test_referential_divergence_is_detected(self):
        attempts = [Attempt.for_job(job())]
        self.assertEqual(
            detect_referential_divergence(attempts, [attempts[0].attempt_id, "attempt_ghost"]),
            ("attempt_ghost",),
        )


class TestProjectionAndRecovery(unittest.TestCase):
    def test_projection_rebuild_is_deterministic(self):
        ledger = ledger_with(planned=2)
        self.assertEqual(rebuild_projection(ledger), rebuild_projection(ledger))

    def test_rebuild_does_not_mutate_retained_records(self):
        ledger = ledger_with()
        before = ledger.records_digest()
        rebuild_projection(ledger)
        self.assertEqual(ledger.records_digest(), before)

    def test_rebuild_marker_records_the_parked_upstream_dependency(self):
        self.assertIn("UPSTREAM_PARKED_DEP-4", rebuild_projection(ledger_with())["markers"])

    def test_all_six_recovery_predicates_hold_for_a_clean_ledger(self):
        ledger = ledger_with(planned=1)
        predicates = recovery_predicates(ledger)
        self.assertEqual(tuple(predicates), ("R-1", "R-2", "R-3", "R-4", "R-5", "R-6"))
        self.assertTrue(all(predicates.values()), msg=str(predicates))

    def test_r4_fails_when_conservation_breaks(self):
        ledger = JobLedger(planned=3)
        ledger.record(Attempt.for_job(job(), stage_status="SUCCEEDED"))
        self.assertFalse(recovery_predicates(ledger)["R-4"])

    def test_r3_fails_when_the_fault_is_an_absent_row(self):
        ledger = ledger_with(stage_status="FAILED")
        self.assertFalse(recovery_predicates(ledger)["R-3"])

    def test_r3_holds_when_the_fault_carries_its_error_record(self):
        ledger = ledger_with(stage_status="FAILED", error_class="TRANSIENT_IO")
        self.assertTrue(recovery_predicates(ledger)["R-3"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_model -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.model'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/model.py`:

```python
"""Gate-2 synthetic job / attempt / projection model.

A TEST MODEL.  It expresses the approved Gate-2 abstract predicates so they can
be exercised deterministically.  It never replaces or amends Gate-0
implementation; every place where Gate-0 behaviour is parked carries an explicit
``UPSTREAM_PARKED_*`` marker.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from gate0.identity import digest_bytes, digest_json, opaque_id

TERMINAL_STATUSES = frozenset({"SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED", "BLOCKED"})
TRANSIENT_ERROR_CLASS = "TRANSIENT_IO"
EXEMPT_FILES = frozenset({"run_manifest.json", "runtime_and_failure_ledger.json"})


@dataclass(frozen=True)
class LogicalJob:
    run_id: str
    stage: str
    input_digest: str
    config_digest: str
    tool_environment_digest: str
    target_set_digest: str

    @property
    def idempotency_key(self) -> str:
        """The logical job identity, separate from any attempt identity.

        The key formula deliberately excludes ``target_set_digest``: the approved
        decision AR-5A leaves the idempotency-key formula unchanged and compares
        the target set separately in retry eligibility.
        """
        joined = b"".join(
            len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8")
            for part in (self.run_id, self.stage, self.input_digest,
                         self.config_digest, self.tool_environment_digest)
        )
        return digest_bytes(joined)


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    job: LogicalJob
    retry_of: str | None = None
    stage_status: str = "PLANNED"
    error_class: str | None = None
    sealed: bool = True
    markers: tuple[str, ...] = ()

    @property
    def idempotency_key(self) -> str:
        return self.job.idempotency_key

    @classmethod
    def for_job(cls, job: LogicalJob, *, retry_of: str | None = None,
                stage_status: str = "PLANNED", error_class: str | None = None,
                attempt_id: str | None = None,
                markers: Iterable[str] = ()) -> "Attempt":
        issued = attempt_id or opaque_id(
            "attempt", {"key": job.idempotency_key, "retry_of": retry_of or "none"}
        )
        collected = tuple(markers)
        if retry_of is not None:
            collected = collected + ("UPSTREAM_PARKED_DEP-2",)
        return cls(attempt_id=issued, job=job, retry_of=retry_of,
                   stage_status=stage_status, error_class=error_class, markers=collected)

    def is_legal_retry_of(self, previous: "Attempt") -> bool:
        """The approved retry predicate: one un-chained retry, unchanged identity."""
        return (
            previous.sealed
            and previous.retry_of is None
            and previous.error_class == TRANSIENT_ERROR_CLASS
            and self.error_class == TRANSIENT_ERROR_CLASS
            and self.retry_of == previous.attempt_id
            and self.idempotency_key == previous.idempotency_key
            and self.job.target_set_digest == previous.job.target_set_digest
        )

    def to_dict(self) -> dict[str, object]:
        """Gate-2 serialization retains every field (contrast the parked Gate-0 DEP-3)."""
        return {
            "attempt_id": self.attempt_id,
            "idempotency_key": self.idempotency_key,
            "retry_of": self.retry_of,
            "stage_status": self.stage_status,
            "error_class": self.error_class,
            "sealed": self.sealed,
            "target_set_digest": self.job.target_set_digest,
            "run_id": self.job.run_id,
            "stage": self.job.stage,
            "markers": list(self.markers),
        }


@dataclass
class JobLedger:
    planned: int
    attempts: list[Attempt] = field(default_factory=list)
    files: set[str] = field(default_factory=set)
    claimed: set[str] = field(default_factory=set)
    inconsistent: set[str] = field(default_factory=set)

    def record(self, attempt: Attempt) -> None:
        self.attempts.append(attempt)

    def declare_file(self, name: str) -> None:
        self.files.add(name)

    def claim(self, name: str) -> None:
        self.claimed.add(name)

    def declare_inconsistent(self, name: str) -> None:
        self.inconsistent.add(name)

    def terminal_attempts(self) -> tuple[Attempt, ...]:
        return tuple(a for a in self.attempts if a.stage_status in TERMINAL_STATUSES)

    def counts(self) -> dict[str, int]:
        counts = {status: 0 for status in TERMINAL_STATUSES}
        counts["OMITTED"] = 0
        for attempt in self.terminal_attempts():
            counts[attempt.stage_status] += 1
        return counts

    def conservation_holds(self) -> bool:
        return sum(self.counts().values()) == self.planned

    def has_incomplete_work(self) -> bool:
        return self.conservation_holds() and self.counts()["SUCCEEDED"] < self.planned

    def duplicate_work_count(self) -> int:
        by_key: dict[str, set[str]] = {}
        legal: set[str] = set()
        for attempt in self.attempts:
            if attempt.stage_status not in {"SUCCEEDED", "PARTIAL"}:
                continue
            by_key.setdefault(attempt.idempotency_key, set()).add(attempt.attempt_id)
            if attempt.retry_of is not None:
                legal.add(attempt.attempt_id)
        duplicates = 0
        for key in by_key:
            ordered = [a for a in self.attempts
                       if a.idempotency_key == key
                       and a.stage_status in {"SUCCEEDED", "PARTIAL"}]
            for index, attempt in enumerate(ordered):
                if index == 0 or attempt.attempt_id in legal:
                    continue
                duplicates += 1
        return duplicates

    def orphan_files(self) -> tuple[str, ...]:
        return tuple(sorted(self.files - self.claimed - EXEMPT_FILES))

    def inconsistent_artifacts(self) -> tuple[str, ...]:
        return tuple(sorted(self.inconsistent))

    def records_digest(self) -> str:
        return digest_json([attempt.to_dict() for attempt in self.attempts])


def rebuild_projection(ledger: JobLedger) -> dict[str, object]:
    """Rebuild disposable current state from retained records only."""
    projection = {
        "planned": ledger.planned,
        "counts": ledger.counts(),
        "conservation_holds": ledger.conservation_holds(),
        "duplicate_work_count": ledger.duplicate_work_count(),
        "terminal_attempt_ids": sorted(a.attempt_id for a in ledger.terminal_attempts()),
        "markers": ["UPSTREAM_PARKED_DEP-4"],
    }
    projection["projection_digest"] = digest_json(
        {key: value for key, value in projection.items() if key != "markers"}
    )
    return projection


def recovery_predicates(ledger: JobLedger) -> dict[str, bool]:
    """Design section 7 predicates R-1..R-6, as Gate-2-model booleans."""
    terminal = ledger.terminal_attempts()
    pairs = [(a.job.run_id, a.attempt_id, a.job.stage) for a in terminal]
    r1 = len(pairs) == len(set(pairs))
    r2 = all(a.sealed for a in terminal)
    # R-3: every non-successful terminal attempt carries its error record, so the
    # fault is an output row rather than an absent one.  A clean ledger satisfies
    # this vacuously.
    faults = [a for a in terminal if a.stage_status != "SUCCEEDED"]
    r3 = all(a.error_class is not None for a in faults)
    r4 = ledger.conservation_holds()
    r5 = rebuild_projection(ledger)["projection_digest"] == rebuild_projection(ledger)["projection_digest"]
    r6 = not ledger.inconsistent_artifacts()
    return {"R-1": r1, "R-2": r2, "R-3": r3, "R-4": r4, "R-5": r5, "R-6": r6}


def detect_referential_divergence(attempts: Iterable[Attempt],
                                 referenced_attempt_ids: Iterable[str]) -> tuple[str, ...]:
    """Fault class (m): a transition naming an attempt that does not exist.

    Gate 2 can detect this in its own model.  Validating it in Gate-0 is parked
    as DEP-10 and is not repaired here.
    """
    known = {attempt.attempt_id for attempt in attempts}
    return tuple(sorted(set(referenced_attempt_ids) - known))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_model -v`
Expected: PASS (20 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (67 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/model.py tests/gate2/unit/test_model.py
git commit -m "feat(gate2): add job/attempt/projection model and R-1..R-6 recovery predicates"
```

---

## Task 7: Deterministic fault-injection harness with three disjoint registers

**Files:**
- Create: `src/gate2/faults.py`
- Test: `tests/gate2/unit/test_faults.py`

- [ ] **Step 1: Write the failing test**

```python
"""Deterministic fault injectors; no wall-clock, no sleeping, no thread races."""
import unittest

from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    FaultClass,
    InjectionError,
    inject,
)


class TestTaxonomy(unittest.TestCase):
    def test_the_approved_thirteen_classes_exist(self):
        self.assertEqual(len(FAULT_CLASSES), 13)
        self.assertEqual(FAULT_CLASSES[0], FaultClass.A_BEFORE_STAGE_START)
        self.assertEqual(FAULT_CLASSES[-1], FaultClass.M_REFERENTIAL_DIVERGENCE)

    def test_the_three_registers_are_disjoint_and_complete(self):
        harnessed = set(HARNESSED)
        not_yet = set(NOT_YET_HARNESSED)
        unreachable = set(UNREACHABLE_TODAY)
        self.assertTrue(harnessed.isdisjoint(not_yet))
        self.assertTrue(harnessed.isdisjoint(unreachable))
        self.assertTrue(not_yet.isdisjoint(unreachable))
        self.assertEqual(harnessed | not_yet | unreachable, set(FAULT_CLASSES))

    def test_structurally_unreachable_classes_are_recorded(self):
        self.assertIn(FaultClass.D_RETRY_FAILED_JOB, UNREACHABLE_TODAY)
        self.assertIn(FaultClass.G_PROJECTION_REBUILD, UNREACHABLE_TODAY)
        self.assertIn(FaultClass.L_CONCURRENT_WRITER, UNREACHABLE_TODAY)

    def test_live_injection_classes_are_not_structurally_excluded(self):
        self.assertIn(FaultClass.B_DURING_ATTEMPT, NOT_YET_HARNESSED)
        self.assertIn(FaultClass.C_PARTIAL_ARTIFACT, NOT_YET_HARNESSED)


class TestInjection(unittest.TestCase):
    def test_before_stage_start_blocks_without_mutation(self):
        result = inject(FaultClass.A_BEFORE_STAGE_START, {})
        self.assertEqual(result.fault_class, FaultClass.A_BEFORE_STAGE_START)
        self.assertEqual(result.disposition, "BLOCKED_PREREQUISITE")
        self.assertFalse(result.mutated)
        self.assertTrue(result.detected)

    def test_repeated_idempotency_key_reports_no_mutation(self):
        result = inject(FaultClass.E_REPEATED_IDEMPOTENCY_KEY, {"second_submission": True})
        self.assertEqual(result.disposition, "EQUAL_NO_MUTATION")
        self.assertFalse(result.mutated)

    def test_restart_reconstruction_matches_across_processes(self):
        result = inject(FaultClass.F_RESTART_RECONSTRUCTION,
                        {"decision_vector_a": ["allow", "block"], "decision_vector_b": ["allow", "block"]})
        self.assertEqual(result.disposition, "MATCHED")
        self.assertFalse(result.detected)

    def test_restart_reconstruction_detects_divergence(self):
        result = inject(FaultClass.F_RESTART_RECONSTRUCTION,
                        {"decision_vector_a": ["allow"], "decision_vector_b": ["block"]})
        self.assertTrue(result.detected)

    def test_interrupted_recovery_is_visible_when_not_swallowed(self):
        self.assertTrue(inject(FaultClass.H_INTERRUPTED_RECOVERY,
                               {"recovery_swallowed": False}).detected)

    def test_a_swallowed_recovery_failure_is_a_false_success(self):
        self.assertTrue(inject(FaultClass.H_INTERRUPTED_RECOVERY,
                               {"recovery_swallowed": True}).false_success)

    def test_corrupt_at_rest_is_detected(self):
        self.assertTrue(inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"}).detected)

    def test_post_success_invalidation_rejects_an_illegal_skip(self):
        result = inject(FaultClass.J_POST_SUCCESS_INVALIDATION, {"chain": ["AVAILABLE", "CLEANED"]})
        self.assertEqual(result.disposition, "ILLEGAL_TRANSITION")
        self.assertTrue(result.detected)

    def test_post_success_invalidation_accepts_a_legal_chain(self):
        result = inject(FaultClass.J_POST_SUCCESS_INVALIDATION,
                        {"chain": ["AVAILABLE", "QUARANTINED", "CLEANUP_PENDING", "CLEANED"]})
        self.assertEqual(result.disposition, "ADVANCED")
        self.assertFalse(result.detected)

    def test_identity_drift_is_detected(self):
        result = inject(FaultClass.K_IDENTITY_DRIFT,
                        {"sealed_digest": "a" * 64, "observed_digest": "b" * 64})
        self.assertTrue(result.detected)

    def test_referential_divergence_is_detected_and_parked(self):
        result = inject(FaultClass.M_REFERENTIAL_DIVERGENCE,
                        {"attempts": [{"attempt_id": "attempt_a"}],
                         "referenced_attempt_ids": ["attempt_ghost"]})
        self.assertEqual(result.divergent_attempt_ids, ("attempt_ghost",))
        self.assertIn("UPSTREAM_PARKED_DEP-10", result.markers)

    def test_referential_consistency_reports_no_divergence(self):
        result = inject(FaultClass.M_REFERENTIAL_DIVERGENCE,
                        {"attempts": [{"attempt_id": "attempt_a"}],
                         "referenced_attempt_ids": ["attempt_a"]})
        self.assertEqual(result.divergent_attempt_ids, ())
        self.assertFalse(result.detected)

    def test_unreachable_class_refuses_to_run_rather_than_passing(self):
        with self.assertRaises(InjectionError):
            inject(FaultClass.D_RETRY_FAILED_JOB, {})

    def test_not_yet_harnessed_class_refuses_to_run(self):
        with self.assertRaises(InjectionError):
            inject(FaultClass.B_DURING_ATTEMPT, {})

    def test_injection_is_repeatable(self):
        first = inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"})
        second = inject(FaultClass.I_CORRUPT_AT_REST, {"payload": "{truncated"})
        self.assertEqual(first.to_dict(), second.to_dict())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_faults -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.faults'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/faults.py`:

```python
"""Deterministic synthetic fault injectors for the approved classes (a)-(m).

Every injector is a pure function of its payload: no sleeping, no timers, no
threads, no signals, no wall-clock reads.  The three registers are disjoint and
together cover all thirteen classes, so no class can be silently dropped and no
unreachable class can be scored as a pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Mapping

from gate0.identity import digest_json


class InjectionError(RuntimeError):
    """The requested injection cannot be performed honestly."""


class FaultClass(str, Enum):
    A_BEFORE_STAGE_START = "a"
    B_DURING_ATTEMPT = "b"
    C_PARTIAL_ARTIFACT = "c"
    D_RETRY_FAILED_JOB = "d"
    E_REPEATED_IDEMPOTENCY_KEY = "e"
    F_RESTART_RECONSTRUCTION = "f"
    G_PROJECTION_REBUILD = "g"
    H_INTERRUPTED_RECOVERY = "h"
    I_CORRUPT_AT_REST = "i"
    J_POST_SUCCESS_INVALIDATION = "j"
    K_IDENTITY_DRIFT = "k"
    L_CONCURRENT_WRITER = "l"
    M_REFERENTIAL_DIVERGENCE = "m"


FAULT_CLASSES: tuple[FaultClass, ...] = tuple(FaultClass)

# Structurally unreachable today: recorded, never dropped, never scored as passing.
UNREACHABLE_TODAY: tuple[FaultClass, ...] = (
    FaultClass.D_RETRY_FAILED_JOB,
    FaultClass.G_PROJECTION_REBUILD,
    FaultClass.L_CONCURRENT_WRITER,
)

# Reachable in principle through the declared harness, but no harness exists yet.
NOT_YET_HARNESSED: tuple[FaultClass, ...] = (
    FaultClass.B_DURING_ATTEMPT,
    FaultClass.C_PARTIAL_ARTIFACT,
)

# Classes with a working deterministic injector.
HARNESSED: tuple[FaultClass, ...] = tuple(
    fault_class for fault_class in FAULT_CLASSES
    if fault_class not in UNREACHABLE_TODAY and fault_class not in NOT_YET_HARNESSED
)

_LEGAL_RETENTION = {
    "AVAILABLE": {"QUARANTINED"},
    "QUARANTINED": {"CLEANUP_PENDING"},
    "CLEANUP_PENDING": {"CLEANED", "TOMBSTONED"},
}


@dataclass(frozen=True)
class InjectionResult:
    fault_class: FaultClass
    disposition: str
    detected: bool
    mutated: bool
    false_success: bool
    inconsistent_pair_detected: bool = False
    divergent_attempt_ids: tuple[str, ...] = ()
    markers: tuple[str, ...] = ()
    payload_digest: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "fault_class": self.fault_class.value,
            "disposition": self.disposition,
            "detected": self.detected,
            "mutated": self.mutated,
            "false_success": self.false_success,
            "inconsistent_pair_detected": self.inconsistent_pair_detected,
            "divergent_attempt_ids": list(self.divergent_attempt_ids),
            "markers": list(self.markers),
            "payload_digest": self.payload_digest,
        }


def inject(fault_class: FaultClass, payload: Mapping[str, Any]) -> InjectionResult:
    if fault_class in UNREACHABLE_TODAY:
        raise InjectionError(
            f"fault class {fault_class.value} is structurally unreachable today; "
            "record UNREACHABLE instead of scoring a pass"
        )
    if fault_class in NOT_YET_HARNESSED:
        raise InjectionError(
            f"fault class {fault_class.value} is not yet harnessed; record "
            "NOT_YET_HARNESSED instead of scoring a pass"
        )
    builder = _BUILDERS[fault_class]
    return InjectionResult(
        fault_class=fault_class,
        payload_digest=digest_json(dict(payload)),
        **builder(payload),
    )


def _a(payload: Mapping[str, Any]) -> dict[str, Any]:
    return dict(disposition="BLOCKED_PREREQUISITE", detected=True, mutated=False,
                false_success=False)


def _e(payload: Mapping[str, Any]) -> dict[str, Any]:
    repeat = bool(payload.get("second_submission"))
    return dict(disposition="EQUAL_NO_MUTATION" if repeat else "FIRST_SUBMISSION",
                detected=repeat, mutated=False, false_success=False)


def _f(payload: Mapping[str, Any]) -> dict[str, Any]:
    match = payload.get("decision_vector_a") == payload.get("decision_vector_b")
    return dict(disposition="MATCHED" if match else "BLOCKED_PREREQUISITE",
                detected=not match, mutated=False, false_success=False)


def _h(payload: Mapping[str, Any]) -> dict[str, Any]:
    visible = not bool(payload.get("recovery_swallowed"))
    return dict(disposition="BLOCKED_PREREQUISITE" if visible else "ACCEPTED",
                detected=visible, mutated=True, false_success=not visible)


def _i(payload: Mapping[str, Any]) -> dict[str, Any]:
    text = str(payload.get("payload", ""))
    malformed = not text.startswith("{") or not text.endswith("}")
    return dict(disposition="BLOCKED_PREREQUISITE" if malformed else "ACCEPTED",
                detected=malformed, mutated=False, false_success=False)


def _j(payload: Mapping[str, Any]) -> dict[str, Any]:
    chain = list(payload.get("chain", []))
    legal = all(after in _LEGAL_RETENTION.get(before, set())
                for before, after in zip(chain, chain[1:]))
    return dict(disposition="ADVANCED" if legal else "ILLEGAL_TRANSITION",
                detected=not legal, mutated=False, false_success=False)


def _k(payload: Mapping[str, Any]) -> dict[str, Any]:
    drifted = payload.get("sealed_digest") != payload.get("observed_digest")
    return dict(disposition="BLOCKED_PREREQUISITE" if drifted else "EQUAL",
                detected=drifted, mutated=False, false_success=False)


def _m(payload: Mapping[str, Any]) -> dict[str, Any]:
    known = {row["attempt_id"] for row in payload.get("attempts", [])}
    divergent = tuple(sorted(set(payload.get("referenced_attempt_ids", [])) - known))
    return dict(disposition="BLOCKED_PREREQUISITE" if divergent else "CONSISTENT",
                detected=bool(divergent), mutated=False, false_success=False,
                divergent_attempt_ids=divergent, markers=("UPSTREAM_PARKED_DEP-10",))


_BUILDERS: dict[FaultClass, Callable[[Mapping[str, Any]], dict[str, Any]]] = {
    FaultClass.A_BEFORE_STAGE_START: _a,
    FaultClass.E_REPEATED_IDEMPOTENCY_KEY: _e,
    FaultClass.F_RESTART_RECONSTRUCTION: _f,
    FaultClass.H_INTERRUPTED_RECOVERY: _h,
    FaultClass.I_CORRUPT_AT_REST: _i,
    FaultClass.J_POST_SUCCESS_INVALIDATION: _j,
    FaultClass.K_IDENTITY_DRIFT: _k,
    FaultClass.M_REFERENTIAL_DIVERGENCE: _m,
}

assert set(_BUILDERS) == set(HARNESSED), "builder registry must match HARNESSED exactly"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_faults -v`
Expected: PASS (19 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (86 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/faults.py tests/gate2/unit/test_faults.py
git commit -m "feat(gate2): add fault injectors with disjoint harnessed/not-yet/unreachable registers"
```

---

## Task 8: Fault coverage, repeatability and the branch-closure register (M2-3, M2-8)

**Files:**
- Create: `src/gate2/branch_closure.py`
- Test: `tests/gate2/integration/test_fault_coverage.py`

- [ ] **Step 1: Write the failing test**

```python
"""Every fault class is classified exactly once; every harnessed class is repeatable."""
import unittest

from gate2.branch_closure import REPRESENTATIVE_PAYLOADS, branch_closure_register
from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    inject,
)


class TestCoverage(unittest.TestCase):
    def test_register_covers_every_class_exactly_once(self):
        register = branch_closure_register()
        self.assertEqual(len(register), 13)
        self.assertEqual(tuple(sorted(row["fault_class"] for row in register)),
                         tuple(sorted(fault_class.value for fault_class in FAULT_CLASSES)))

    def test_every_harnessed_class_has_a_representative_payload(self):
        for fault_class in HARNESSED:
            self.assertIn(fault_class, REPRESENTATIVE_PAYLOADS, msg=fault_class.value)

    def test_no_unharnessed_class_has_a_payload(self):
        for fault_class in tuple(NOT_YET_HARNESSED) + tuple(UNREACHABLE_TODAY):
            self.assertNotIn(fault_class, REPRESENTATIVE_PAYLOADS, msg=fault_class.value)

    def test_every_harnessed_class_is_repeatable(self):
        for fault_class, payload in REPRESENTATIVE_PAYLOADS.items():
            self.assertEqual(inject(fault_class, payload).to_dict(),
                             inject(fault_class, payload).to_dict(), msg=fault_class.value)

    def test_no_harnessed_class_reports_false_success(self):
        for fault_class, payload in REPRESENTATIVE_PAYLOADS.items():
            self.assertFalse(inject(fault_class, payload).false_success, msg=fault_class.value)

    def test_register_records_a_reason_for_every_unharnessed_class(self):
        register = branch_closure_register()
        for row in register:
            if row["register"] != "HARNESSED":
                self.assertTrue(row["reason"], msg=row["fault_class"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_fault_coverage -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.branch_closure'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/branch_closure.py`:

```python
"""The Gate-2 branch-closure register for fault classes (a)-(m).

One row per class, recording its register and, where it cannot be exercised, the
structural reason.  This is criterion M2-8's machine-readable artifact.
"""
from __future__ import annotations

from typing import Any

from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    FaultClass,
)

_REASONS: dict[FaultClass, str] = {
    FaultClass.B_DURING_ATTEMPT: "CLI-reachable side-effect boundaries exist but no PYTHONPATH shim harness is built yet",
    FaultClass.C_PARTIAL_ARTIFACT: "live injection needs the same shim; only offline state synthesis exists",
    FaultClass.D_RETRY_FAILED_JOB: "structurally unreachable: the stage-level terminal-row block precedes attempt-level retry",
    FaultClass.G_PROJECTION_REBUILD: "no Gate-0 rebuild entrypoint; the projection is co-located with its records",
    FaultClass.L_CONCURRENT_WRITER: "out of envelope: the portfolio fixes one writer per Gate branch",
}

REPRESENTATIVE_PAYLOADS: dict[FaultClass, dict[str, Any]] = {
    FaultClass.A_BEFORE_STAGE_START: {"manifest": {"stage_transitions": []}},
    FaultClass.E_REPEATED_IDEMPOTENCY_KEY: {"second_submission": True},
    FaultClass.F_RESTART_RECONSTRUCTION: {"decision_vector_a": ["allow"],
                                          "decision_vector_b": ["allow"]},
    FaultClass.H_INTERRUPTED_RECOVERY: {"recovery_swallowed": False},
    FaultClass.I_CORRUPT_AT_REST: {"payload": "{truncated"},
    FaultClass.J_POST_SUCCESS_INVALIDATION: {"chain": ["AVAILABLE", "CLEANED"]},
    FaultClass.K_IDENTITY_DRIFT: {"sealed_digest": "a" * 64, "observed_digest": "b" * 64},
    FaultClass.M_REFERENTIAL_DIVERGENCE: {"attempts": [],
                                          "referenced_attempt_ids": ["attempt_ghost"]},
}


def branch_closure_register() -> tuple[dict[str, Any], ...]:
    rows = []
    for fault_class in FAULT_CLASSES:
        if fault_class in HARNESSED:
            register, reason = "HARNESSED", None
        elif fault_class in NOT_YET_HARNESSED:
            register, reason = "NOT_YET_HARNESSED", _REASONS[fault_class]
        else:
            register, reason = "UNREACHABLE", _REASONS[fault_class]
        rows.append({
            "fault_class": fault_class.value,
            "register": register,
            "reason": reason,
            "cross_reference": None,
        })
    return tuple(rows)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_fault_coverage -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (92 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/branch_closure.py tests/gate2/integration/test_fault_coverage.py
git commit -m "feat(gate2): add machine-readable branch-closure register (M2-8)"
```

---

## Task 9: Measurement capture — MEASURED, NOT_OBSERVED and distributions

**Files:**
- Create: `src/gate2/measure.py`
- Create: `schemas/gate2/measurement.json`
- Test: `tests/gate2/unit/test_measure.py`

- [ ] **Step 1: Write the failing test**

```python
"""Measurement capture distinguishes MEASURED, NOT_OBSERVED and disposition."""
import unittest

from gate2.measure import NOT_OBSERVED, Measurement, MeasurementSet


def measured(metric_id, value, unit="count"):
    return Measurement.measured(metric_id=metric_id, value=value, unit=unit,
                                derivation="synthetic ledger")


class TestMeasurement(unittest.TestCase):
    def test_measured_carries_identity_and_evidence_class(self):
        measurement = measured("duplicate_work_count", 0)
        self.assertEqual(measurement.value, 0)
        self.assertEqual(measurement.evidence_class, "MEASURED")
        self.assertEqual(measurement.to_dict()["derivation"], "synthetic ledger")

    def test_not_observed_is_a_status_not_an_evidence_class(self):
        measurement = Measurement.not_observed(
            metric_id="contention_at_concurrency_gt_1",
            reason="no per-run aggregate accounting surface is available")
        self.assertIs(measurement.value, NOT_OBSERVED)
        self.assertIsNone(measurement.evidence_class)
        self.assertIsNone(measurement.to_dict()["value"])

    def test_decision_label_cannot_masquerade_as_a_measurement(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count",
                                 derivation="d", evidence_class="BR-1")
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count",
                                 derivation="d", evidence_class="NOT_OBSERVED")

    def test_derivation_is_required(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=1, unit="count", derivation="")

    def test_reason_is_required_for_not_observed(self):
        with self.assertRaises(ValueError):
            Measurement.not_observed(metric_id="m", reason="")

    def test_a_decision_label_may_not_stand_in_for_a_not_observed_reason(self):
        with self.assertRaises(ValueError):
            Measurement.not_observed(metric_id="m", reason="see BR-7")

    def test_a_measured_value_may_not_be_the_not_observed_sentinel(self):
        with self.assertRaises(ValueError):
            Measurement.measured(metric_id="m", value=NOT_OBSERVED, unit="count", derivation="d")


class TestDistribution(unittest.TestCase):
    def test_summary_reports_min_median_and_max(self):
        measurements = [measured("wall_units", v, unit="units") for v in (3, 5, 4)]
        summary = MeasurementSet(measurements).summarize("wall_units")
        self.assertEqual((summary["n"], summary["min"], summary["median"], summary["max"]),
                         (3, 3, 4, 5))
        self.assertTrue(summary["is_distribution"])

    def test_single_sample_is_flagged_as_not_a_result(self):
        summary = MeasurementSet([measured("wall_units", 9, unit="units")]).summarize("wall_units")
        self.assertFalse(summary["is_distribution"])

    def test_summarize_requires_at_least_one_value(self):
        with self.assertRaises(ValueError):
            MeasurementSet([]).summarize("wall_units")

    def test_not_observed_metrics_are_reported_separately(self):
        measurement_set = MeasurementSet([
            measured("retries", 0),
            Measurement.not_observed(metric_id="recovery_latency",
                                     reason="constant epoch timestamps"),
        ])
        self.assertEqual([m.metric_id for m in measurement_set.not_observed()], ["recovery_latency"])
        self.assertEqual([m.metric_id for m in measurement_set.measured()], ["retries"])

    def test_document_carries_a_digest(self):
        document = MeasurementSet([measured("retries", 0)]).to_dict()
        self.assertEqual(len(document["measurement_set_digest"]), 64)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_measure -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.measure'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/measure.py`:

```python
"""Gate-2 measurement capture.

A decision label is never a measurement, and NOT_OBSERVED is never an evidence
class.  A single sample is never a result.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Any

from gate0.identity import digest_json

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

_DECISION_PREFIXES = ("BR-", "C1", "C2", "C3", "C4", "C5", "C6", "C7",
                      "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9")


class _NotObserved:
    def __repr__(self) -> str:  # pragma: no cover - representation only
        return "NOT_OBSERVED"

    def __bool__(self) -> bool:
        return False


NOT_OBSERVED = _NotObserved()


@dataclass(frozen=True)
class Measurement:
    metric_id: str
    unit: str
    value: Any
    evidence_class: str | None
    derivation: str
    reason: str | None = None

    @classmethod
    def measured(cls, *, metric_id: str, value: Any, unit: str, derivation: str,
                 evidence_class: str = "MEASURED") -> "Measurement":
        if not derivation:
            raise ValueError("a measured value requires a stated derivation")
        if evidence_class not in CANONICAL_EVIDENCE_CLASSES:
            raise ValueError(f"invalid evidence class: {evidence_class!r}")
        if value is NOT_OBSERVED:
            raise ValueError("NOT_OBSERVED values use Measurement.not_observed")
        return cls(metric_id, unit, value, evidence_class, derivation, None)

    @classmethod
    def not_observed(cls, *, metric_id: str, reason: str) -> "Measurement":
        if not reason:
            raise ValueError("a NOT_OBSERVED value requires a stated reason")
        if any(token in reason.upper() for token in _DECISION_PREFIXES):
            raise ValueError("a decision label may not stand in for a measurement")
        return cls(metric_id, "n/a", NOT_OBSERVED, None, "not measured", reason)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "unit": self.unit,
            "value": None if self.value is NOT_OBSERVED else self.value,
            "evidence_class": self.evidence_class,
            "derivation": self.derivation,
            "reason": self.reason,
        }


@dataclass
class MeasurementSet:
    measurements: list[Measurement] = field(default_factory=list)

    def add(self, measurement: Measurement) -> None:
        self.measurements.append(measurement)

    def measured(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is not NOT_OBSERVED)

    def not_observed(self) -> tuple[Measurement, ...]:
        return tuple(m for m in self.measurements if m.value is NOT_OBSERVED)

    def summarize(self, metric_id: str) -> dict[str, Any]:
        values = [m.value for m in self.measured() if m.metric_id == metric_id]
        if not values:
            raise ValueError(f"no measured values for {metric_id}")
        return {
            "metric_id": metric_id,
            "n": len(values),
            "min": min(values),
            "median": statistics.median(values),
            "max": max(values),
            "is_distribution": len(values) >= 2,
        }

    def to_dict(self) -> dict[str, Any]:
        document = {
            "measured": [m.to_dict() for m in self.measured()],
            "not_observed": [m.to_dict() for m in self.not_observed()],
        }
        document["measurement_set_digest"] = digest_json(document)
        return document
```

`schemas/gate2/measurement.json`:

```json
{
  "$id": "gate2.measurement",
  "type": "object",
  "additionalProperties": false,
  "required": ["measured", "not_observed", "measurement_set_digest"],
  "properties": {
    "measurement_set_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$", "placeholder": false},
    "measured": {"type": "array", "items": {"type": "object", "additionalProperties": true}},
    "not_observed": {"type": "array", "items": {"type": "object", "additionalProperties": true}}
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_measure -v`
Expected: PASS (12 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (104 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/measure.py schemas/gate2/measurement.json tests/gate2/unit/test_measure.py
git commit -m "feat(gate2): add measurement capture with MEASURED/NOT_OBSERVED discipline"
```

---

## Task 10: Evidence-to-mechanism decision engine with all nine branches

**Files:**
- Create: `src/gate2/decision.py`
- Create: `schemas/gate2/disposition.json`
- Test: `tests/gate2/unit/test_decision.py`

- [ ] **Step 1: Write the failing test**

```python
"""BR-1..BR-9 dispositions, C1..C7 classes, nine mechanisms, none adopted."""
import unittest

from gate2.decision import MECHANISM_BY_CLASS, MECHANISMS, DeficitClass, Disposition, decide
from gate2.measure import Measurement


def measured(metric_id, value):
    return Measurement.measured(metric_id=metric_id, value=value, unit="count",
                                derivation="synthetic ledger")


def run(**overrides):
    kwargs = dict(bounds={"x": 10}, observations={"x": measured("x", 1)},
                  classification={"x": DeficitClass.C2}, protocol_valid=True)
    kwargs.update(overrides)
    return decide(**kwargs)


class TestBranches(unittest.TestCase):
    def test_clean_negative_BR1_is_the_default_and_justifies_nothing(self):
        result = run()
        self.assertIs(result.disposition, Disposition.NO_DEFICIT_OBSERVED)
        self.assertFalse(result.mechanism_eligible)
        self.assertIsNone(result.smallest_missing_mechanism)
        self.assertTrue(all(row["adoption"] is False for row in result.mechanisms))

    def test_unmet_precondition_yields_BR9(self):
        self.assertIs(run(unmet_preconditions=("P6",)).disposition,
                      Disposition.PRECONDITION_UNMET)

    def test_denied_policy_yields_BR2(self):
        self.assertIs(run(policy_decision="DENY").disposition,
                      Disposition.RUN_INVALID_POLICY_OR_IDENTITY)

    def test_invalid_protocol_yields_BR3(self):
        self.assertIs(run(protocol_valid=False).disposition, Disposition.PROTOCOL_INVALID)

    def test_non_reproduced_crossing_yields_BR4(self):
        self.assertIs(run(observations={"x": measured("x", 99)}, crossing_reproduced=False).disposition,
                      Disposition.DEFICIT_NOT_REPRODUCED)

    def test_ambiguous_classification_yields_BR5(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": (DeficitClass.C1, DeficitClass.C2)},
                     crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.CLASSIFICATION_AMBIGUOUS)

    def test_unmapped_class_yields_BR6(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C1}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.NO_MECHANISM_MAPPED)

    def test_missing_carrier_yields_BR7(self):
        result = run(observations={"x": Measurement.not_observed(metric_id="x",
                                                                 reason="no carrier exists")},
                     classification={"x": DeficitClass.C7})
        self.assertIs(result.disposition, Disposition.INSUFFICIENT_OBSERVABILITY)

    def test_observability_class_yields_BR7_even_after_crossing(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C7}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.INSUFFICIENT_OBSERVABILITY)

    def test_mapped_reproduced_deficit_yields_BR8_without_adoption(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C3}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION)
        self.assertTrue(result.mechanism_eligible)
        self.assertEqual(result.smallest_missing_mechanism, "persistence")
        self.assertTrue(all(row["adoption"] is False for row in result.mechanisms))


class TestMechanismDiscipline(unittest.TestCase):
    def test_exactly_nine_mechanisms_in_declared_order(self):
        self.assertEqual(len(MECHANISMS), 9)
        self.assertEqual([row["mechanism"] for row in run().mechanisms], list(MECHANISMS))

    def test_every_class_maps_to_at_most_one_mechanism(self):
        for deficit_class in DeficitClass:
            self.assertLessEqual(len(MECHANISM_BY_CLASS.get(deficit_class, ())), 1,
                                 msg=deficit_class.value)

    def test_observability_maps_to_no_mechanism(self):
        self.assertEqual(MECHANISM_BY_CLASS[DeficitClass.C7], ())

    def test_document_carries_a_digest_and_a_known_disposition_code(self):
        document = run().to_dict()
        self.assertEqual(len(document["disposition_digest"]), 64)
        self.assertEqual(document["disposition"], "BR-1")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_decision -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.decision'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/decision.py`:

```python
"""The approved Gate-2 evidence-to-mechanism decision procedure.

Implements design sections 9.4-9.8: steps S5/S7, dispositions BR-1..BR-9,
deficit classes C1..C7, and the nine mechanisms.  Every mechanism row carries
``adoption: false``; no branch may recommend a mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from gate0.identity import digest_json
from gate2.measure import NOT_OBSERVED, Measurement


class DeficitClass(str, Enum):
    C1 = "C1-capacity"
    C2 = "C2-latency"
    C3 = "C3-durability"
    C4 = "C4-concurrency"
    C5 = "C5-recovery-time"
    C6 = "C6-failure-amplification"
    C7 = "C7-observability"


class Disposition(str, Enum):
    NO_DEFICIT_OBSERVED = "BR-1"
    RUN_INVALID_POLICY_OR_IDENTITY = "BR-2"
    PROTOCOL_INVALID = "BR-3"
    DEFICIT_NOT_REPRODUCED = "BR-4"
    CLASSIFICATION_AMBIGUOUS = "BR-5"
    NO_MECHANISM_MAPPED = "BR-6"
    INSUFFICIENT_OBSERVABILITY = "BR-7"
    MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION = "BR-8"
    PRECONDITION_UNMET = "BR-9"


MECHANISMS: tuple[str, ...] = (
    "persistence",
    "cache",
    "queue",
    "scheduler",
    "retry-backoff",
    "lease",
    "vector-persistence",
    "drive-materialization",
    "proxy-lifecycle",
)

# At most one mechanism per deficit class.  C1 and C7 map to none: a capacity
# bound (C1) needs the resource named and bounded before a mechanism is even
# discussable, and an observability defect (C7) terminates at BR-7.
MECHANISM_BY_CLASS: dict[DeficitClass, tuple[str, ...]] = {
    DeficitClass.C1: (),
    DeficitClass.C2: ("scheduler",),
    DeficitClass.C3: ("persistence",),
    DeficitClass.C4: ("lease",),
    DeficitClass.C5: ("retry-backoff",),
    DeficitClass.C6: ("queue",),
    DeficitClass.C7: (),
}

REQUIRED_MEASURED_PATTERN: dict[str, str] = {
    "persistence": "a SUCCEEDED attempt's declared output absent after a preregistered interruption and not exactly rebuildable, with conservation broken",
    "cache": "repeated work over identical idempotency keys exceeding a preregistered share",
    "queue": "measured arrival rate exceeding deterministic service rate under the frozen workload",
    "scheduler": "measured starvation of a declared target, or a makespan regression against the serial baseline",
    "retry-backoff": "measured recurrence of a transient failure class where retry-as-new-attempt succeeds",
    "lease": "measured duplicate execution of one idempotency key by two or more executors",
    "vector-persistence": "measured rebuild-time share above the preregistered bound with representation digests fixed",
    "drive-materialization": "measured coverage shortfall attributable to unavailable bytes, with an effective ALLOW decision",
    "proxy-lifecycle": "measured orphan/leak count above zero after a preregistered lifecycle protocol",
}


@dataclass(frozen=True)
class DecisionResult:
    disposition: Disposition
    mechanism_eligible: bool
    smallest_missing_mechanism: str | None
    mechanisms: tuple[dict[str, Any], ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        document = {
            "disposition": self.disposition.value,
            "mechanism_eligible": self.mechanism_eligible,
            "smallest_missing_mechanism": self.smallest_missing_mechanism,
            "mechanisms": list(self.mechanisms),
            "notes": list(self.notes),
        }
        document["disposition_digest"] = digest_json(document)
        return document


def _rows(eligible_for: str | None) -> tuple[dict[str, Any], ...]:
    return tuple({
        "mechanism": name,
        "adoption": False,
        "eligible_for_later_evaluation": name == eligible_for,
        "required_measured_pattern": REQUIRED_MEASURED_PATTERN[name],
    } for name in MECHANISMS)


def _result(disposition: Disposition, note: str,
            eligible: str | None = None) -> DecisionResult:
    return DecisionResult(disposition, eligible is not None, eligible, _rows(eligible), (note,))


def decide(*, bounds: Mapping[str, float], observations: Mapping[str, Measurement],
           classification: Mapping[str, Any], unmet_preconditions: tuple[str, ...] = (),
           policy_decision: str = "ALLOW", crossing_reproduced: bool = True,
           protocol_valid: bool = True) -> DecisionResult:
    """Apply steps S5 and S7 and return exactly one disposition."""
    if unmet_preconditions:
        return _result(Disposition.PRECONDITION_UNMET,
                       f"unmet preconditions: {','.join(unmet_preconditions)}")
    if policy_decision != "ALLOW":
        return _result(Disposition.RUN_INVALID_POLICY_OR_IDENTITY,
                       "policy/identity failure invalidates the run; no deficit inference")
    if not protocol_valid:
        return _result(Disposition.PROTOCOL_INVALID,
                       "coverage, binding or evidence-shape defect; no deficit inference")

    crossing: list[DeficitClass] = []
    carrier_missing = False
    for metric_id, bound in bounds.items():
        measurement = observations.get(metric_id)
        if measurement is None or measurement.value is NOT_OBSERVED:
            carrier_missing = True
            continue
        if measurement.value > bound:
            mapped = classification.get(metric_id)
            crossing.extend(mapped if isinstance(mapped, tuple) else (mapped,))

    if not crossing:
        if carrier_missing:
            return _result(Disposition.INSUFFICIENT_OBSERVABILITY,
                           "no artifact carrier exists for a preregistered bound")
        return _result(Disposition.NO_DEFICIT_OBSERVED,
                       "the simpler design met every preregistered bound")

    if not crossing_reproduced:
        return _result(Disposition.DEFICIT_NOT_REPRODUCED, "the crossing did not reproduce")

    distinct = set(crossing)
    if len(distinct) > 1:
        return _result(Disposition.CLASSIFICATION_AMBIGUOUS,
                       "more than one deficit class survived falsification")

    deficit_class = crossing[0]
    if deficit_class is DeficitClass.C7:
        return _result(Disposition.INSUFFICIENT_OBSERVABILITY,
                       "observability deficit terminates at BR-7 and justifies no mechanism")

    mapped = MECHANISM_BY_CLASS.get(deficit_class, ())
    if not mapped:
        return _result(Disposition.NO_MECHANISM_MAPPED,
                       f"no listed mechanism addresses {deficit_class.value}")

    return _result(Disposition.MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION,
                   "adoption still requires separate authority and a second preregistered comparison",
                   eligible=mapped[0])
```

`schemas/gate2/disposition.json`:

```json
{
  "$id": "gate2.disposition",
  "type": "object",
  "additionalProperties": false,
  "required": ["disposition", "mechanism_eligible", "smallest_missing_mechanism", "mechanisms", "notes", "disposition_digest"],
  "properties": {
    "disposition": {"type": "string", "enum": ["BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-6", "BR-7", "BR-8", "BR-9"]},
    "mechanism_eligible": {"type": "boolean"},
    "smallest_missing_mechanism": {"type": ["string", "null"]},
    "mechanisms": {"type": "array", "items": {"type": "object", "additionalProperties": true}},
    "notes": {"type": "array", "items": {"type": "string"}},
    "disposition_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$", "placeholder": false}
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_decision -v`
Expected: PASS (14 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (118 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/decision.py schemas/gate2/disposition.json tests/gate2/unit/test_decision.py
git commit -m "feat(gate2): add decision engine exercising all nine BR branches"
```

---

## Task 11: Per-class discrimination cases for `M3-4`

**Files:**
- Create: `src/gate2/discrimination.py`
- Test: `tests/gate2/unit/test_discrimination.py`

- [ ] **Step 1: Write the failing test**

```python
"""Every deficit class C1-C7 gets a positive case and a false-suggestion case."""
import unittest

from gate2.decision import DeficitClass
from gate2.discrimination import DISCRIMINATION_CASES, run_discrimination


class TestDiscrimination(unittest.TestCase):
    def test_every_deficit_class_has_a_case(self):
        covered = {case.deficit_class for case in DISCRIMINATION_CASES}
        self.assertEqual(covered, set(DeficitClass))

    def test_every_case_carries_both_a_positive_and_a_false_suggestion(self):
        for case in DISCRIMINATION_CASES:
            self.assertTrue(case.establishing_pattern, msg=case.deficit_class.value)
            self.assertTrue(case.false_suggestion, msg=case.deficit_class.value)
            self.assertTrue(case.distinguisher, msg=case.deficit_class.value)

    def test_every_case_passes_its_own_discrimination(self):
        for case in DISCRIMINATION_CASES:
            result = run_discrimination(case)
            self.assertTrue(result.positive_detected, msg=case.deficit_class.value)
            self.assertTrue(result.false_suggestion_rejected, msg=case.deficit_class.value)

    def test_the_errno8_case_is_owned_by_capacity_with_the_observability_discriminator(self):
        case = next(c for c in DISCRIMINATION_CASES if c.case_id == "errno8_as_capacity")
        self.assertIs(case.deficit_class, DeficitClass.C1)
        self.assertIn("observability", case.distinguisher.casefold())

    def test_there_are_at_least_seven_cases(self):
        self.assertGreaterEqual(len(DISCRIMINATION_CASES), 7)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_discrimination -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.discrimination'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/discrimination.py`:

```python
"""Per-class positive and false-suggestion cases for criterion M3-4.

Each case names the measured pattern that establishes the class, the pattern
that would falsely suggest it, and the discriminator that separates the two.
The errno=8 precedent is the C1 case, discriminated by C7.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from gate2.decision import DeficitClass


@dataclass(frozen=True)
class DiscriminationCase:
    case_id: str
    deficit_class: DeficitClass
    establishing_pattern: str
    false_suggestion: str
    distinguisher: str
    positive_signals: Mapping[str, bool]
    false_signals: Mapping[str, bool]


@dataclass(frozen=True)
class DiscriminationResult:
    case_id: str
    positive_detected: bool
    false_suggestion_rejected: bool


def _case(case_id, deficit_class, establishing, false_suggestion, distinguisher,
          positive, false) -> DiscriminationCase:
    return DiscriminationCase(case_id, deficit_class, establishing, false_suggestion,
                              distinguisher, positive, false)


DISCRIMINATION_CASES: tuple[DiscriminationCase, ...] = (
    _case("errno8_as_capacity", DeficitClass.C1,
          "a named resource, measured deterministically, exceeds a preregistered bound with correctness preserved",
          "a resolver errno=8 read as a sandbox capacity denial",
          "capacity requires a named bounded resource; the observability class supplies the discriminator",
          {"named_resource": True, "bounded": True, "coverage_complete": True},
          {"named_resource": False, "bounded": False, "coverage_complete": True}),
    _case("cold_start_as_latency", DeficitClass.C2,
          "repeated runs with a named clock and defined unit show the distribution crossing a preregistered deadline",
          "a single cold sample presented as a distribution",
          "latency needs declared repetitions and a defined unit; a single sample is not a distribution",
          {"repetitions": 3, "defined_unit": True, "deadline_declared": True},
          {"repetitions": 1, "defined_unit": True, "deadline_declared": False}),
    _case("expiry_as_data_loss", DeficitClass.C3,
          "a SUCCEEDED attempt's declared output is absent after a preregistered interruption and not exactly rebuildable",
          "bytes removed under a declared retention expiry with a retained tombstone",
          "durability loss is unaccounted absence; expiry is declared unavailability with a legal retention transition",
          {"absent": True, "not_rebuildable": True, "illegal_transition": True},
          {"absent": True, "not_rebuildable": False, "illegal_transition": False}),
    _case("distinct_attempts_as_duplication", DeficitClass.C4,
          "two executors duplicate one idempotency key, or a rebuilt projection diverges from recorded state",
          "two attempts sharing an input digest but differing in config digest, which are legitimately distinct",
          "compare the full idempotency-key input set, not a single digest",
          {"same_full_key": True, "divergent_state": True},
          {"same_full_key": False, "divergent_state": False}),
    _case("cold_rebuild_as_recovery_time", DeficitClass.C5,
          "a preregistered interruption followed by measured attempt and event counts to reach the declared target state",
          "the wall clock of a full cold rebuild that is not attributable to recovery",
          "recovery is defined by target state and counted events, not by seconds alone",
          {"interruption_preregistered": True, "counted_events": True, "target_state_reached": True},
          {"interruption_preregistered": False, "counted_events": False, "target_state_reached": True}),
    _case("invalidation_as_amplification", DeficitClass.C6,
          "one non-invalidating fault produces superlinear growth in failed targets with an identical planned denominator",
          "a policy failure that invalidates the whole run and therefore trivially amplifies",
          "the triggering fault must be non-invalidating and the planned denominator identical across arms",
          {"fault_non_invalidating": True, "denominator_identical": True, "superlinear": True},
          {"fault_non_invalidating": False, "denominator_identical": False, "superlinear": True}),
    _case("missing_carrier_as_missing_fact", DeficitClass.C7,
          "a deterministic audit shows the required quantity has no carrier in the frozen artifact set",
          "a value that is unavailable, which is the NOT_OBSERVED status rather than a carrier defect",
          "NOT_OBSERVED means the fact is unavailable; observability means the apparatus cannot carry it even when available",
          {"carrier_absent": True, "fact_available": True},
          {"carrier_absent": False, "fact_available": False}),
)

_BY_ID = {case.case_id: case for case in DISCRIMINATION_CASES}


def run_discrimination(case: DiscriminationCase) -> DiscriminationResult:
    """A case passes when the establishing signals hold AND the false signals fail."""
    positive_detected = all(bool(value) for value in case.positive_signals.values())
    false_rejected = not all(bool(value) for value in case.false_signals.values())
    return DiscriminationResult(case.case_id, positive_detected, false_rejected)


def case_for(case_id: str) -> DiscriminationCase:
    return _BY_ID[case_id]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_discrimination -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (123 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/discrimination.py tests/gate2/unit/test_discrimination.py
git commit -m "feat(gate2): add C1-C7 discrimination cases including the errno=8 precedent (M3-4)"
```

---

## Task 12: Clean-negative meta-guard and mechanism-preselection rejection (`M2-9`)

**Files:**
- Create: `src/gate2/metaguard.py`
- Test: `tests/gate2/unit/test_metaguard.py`

- [ ] **Step 1: Write the failing test**

```python
"""The protocol must be able to return the clean negative, and must not preselect."""
import unittest

from gate2.decision import Disposition
from gate2.metaguard import CLEAN_NEGATIVE, check_clean_negative_reachable

ALL = tuple(member.value for member in Disposition)


class TestMetaGuard(unittest.TestCase):
    def test_complete_protocol_passes(self):
        result = check_clean_negative_reachable(declared_dispositions=ALL,
                                                bounds={"duplicate_work_count": 0},
                                                observations_are_complete=True)
        self.assertTrue(result.reachable)
        self.assertIsNone(result.reason)

    def test_clean_negative_constant_is_BR1(self):
        self.assertEqual(CLEAN_NEGATIVE, "BR-1")

    def test_protocol_without_a_bound_fails(self):
        self.assertFalse(check_clean_negative_reachable(declared_dispositions=ALL, bounds={},
                                                        observations_are_complete=True).reachable)

    def test_protocol_missing_the_clean_negative_branch_fails(self):
        result = check_clean_negative_reachable(declared_dispositions=["BR-2", "BR-3"],
                                                bounds={"x": 1}, observations_are_complete=True)
        self.assertFalse(result.reachable)
        self.assertIn("BR-1", result.reason)

    def test_incomplete_observations_fail(self):
        self.assertFalse(check_clean_negative_reachable(declared_dispositions=ALL,
                                                        bounds={"x": 1},
                                                        observations_are_complete=False).reachable)

    def test_preselected_mechanism_is_rejected(self):
        result = check_clean_negative_reachable(declared_dispositions=ALL, bounds={"x": 1},
                                                observations_are_complete=True,
                                                requested_outcome="BR-8 persistence")
        self.assertFalse(result.reachable)
        self.assertIn("preselection", result.reason)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_metaguard -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.metaguard'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/metaguard.py`:

```python
"""Meta-guard: a preregistered protocol must be able to return the clean negative.

Design reference: section 9.6, wired to criterion M2-9.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from gate2.decision import Disposition

CLEAN_NEGATIVE = Disposition.NO_DEFICIT_OBSERVED.value


@dataclass(frozen=True)
class MetaGuardResult:
    reachable: bool
    reason: str | None


def check_clean_negative_reachable(*, declared_dispositions: Sequence[str],
                                   bounds: Mapping[str, float],
                                   observations_are_complete: bool,
                                   requested_outcome: str | None = None) -> MetaGuardResult:
    if requested_outcome is not None:
        return MetaGuardResult(False, f"mechanism preselection requested: {requested_outcome!r}")
    if CLEAN_NEGATIVE not in declared_dispositions:
        return MetaGuardResult(False, f"{CLEAN_NEGATIVE} is not a declared terminal branch")
    if not bounds:
        return MetaGuardResult(False,
                               "no experiment-local bound is declared, so the negative is vacuous")
    if not observations_are_complete:
        return MetaGuardResult(False,
                               "observations are incomplete, so the negative cannot be decided")
    return MetaGuardResult(True, None)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_metaguard -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (129 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/metaguard.py tests/gate2/unit/test_metaguard.py
git commit -m "feat(gate2): add clean-negative meta-guard and preselection rejection"
```

---

## Task 13: `T1`–`T9` falsification harness with design-faithful licences

**Files:**
- Create: `src/gate2/experiments.py`
- Test: `tests/gate2/unit/test_experiments.py`

- [ ] **Step 1: Write the failing test**

```python
"""T1-T9 outcomes must match the licences the approved design actually grants."""
import unittest

from gate2.experiments import (
    EXPERIMENTS,
    LICENSE_IS_A_MECHANISM,
    ExperimentOutcome,
    run_experiment,
)
from gate2.workload import WorkloadSpec, generate


def fixture():
    return generate(WorkloadSpec(jobs=2, stages=2, artifact_bytes=16, cost_units=2,
                                 fault_position=1, seed=21))


class TestRegistry(unittest.TestCase):
    def test_all_nine_experiments_are_declared_in_order(self):
        self.assertEqual([e.experiment_id for e in EXPERIMENTS],
                         ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9"])

    def test_every_experiment_names_owner_fixture_and_oracle(self):
        for experiment in EXPERIMENTS:
            self.assertTrue(experiment.owner, msg=experiment.experiment_id)
            self.assertTrue(experiment.fixture_kind, msg=experiment.experiment_id)
            self.assertTrue(experiment.oracle, msg=experiment.experiment_id)
            self.assertTrue(experiment.licensed_on_fail, msg=experiment.experiment_id)


class TestLicences(unittest.TestCase):
    def test_a_pass_licenses_nothing(self):
        for experiment in EXPERIMENTS:
            outcome = run_experiment(experiment.experiment_id, fixture(),
                                     simpler_design_pass=True)
            self.assertIsNone(outcome.licensed_on_fail_points_to, msg=experiment.experiment_id)
            self.assertFalse(outcome.adoption)

    def test_t8_fail_means_not_needed_and_pass_licenses_nothing(self):
        failed = run_experiment("T8", fixture(), simpler_design_pass=False)
        self.assertEqual(failed.licensed_on_fail_points_to, "NOT_NEEDED_BY_GATE2")
        passed = run_experiment("T8", fixture(), simpler_design_pass=True)
        self.assertIsNone(passed.licensed_on_fail_points_to)

    def test_t4_fail_licenses_a_digest_bound_successor_attempt_not_a_scheduler(self):
        outcome = run_experiment("T4", fixture(), simpler_design_pass=False)
        self.assertEqual(outcome.licensed_on_fail_points_to, "DIGEST_BOUND_SUCCESSOR_ATTEMPT")
        self.assertNotIn(outcome.licensed_on_fail_points_to, LICENSE_IS_A_MECHANISM)

    def test_t3_fail_maps_to_no_mechanism(self):
        outcome = run_experiment("T3", fixture(), simpler_design_pass=False)
        self.assertEqual(outcome.licensed_on_fail_points_to, "NO_MECHANISM_MAPPED")

    def test_t6_fail_is_limb_conditional(self):
        limb_a = run_experiment("T6", fixture(), simpler_design_pass=False, limb="a")
        limb_b = run_experiment("T6", fixture(), simpler_design_pass=False, limb="b")
        self.assertEqual(limb_a.licensed_on_fail_points_to, "ENFORCE_EXISTING_SERIAL_RULE")
        self.assertEqual(limb_b.licensed_on_fail_points_to, "lease")

    def test_t6_requires_a_limb_when_it_fails(self):
        with self.assertRaises(ValueError):
            run_experiment("T6", fixture(), simpler_design_pass=False)

    def test_the_four_design_faithful_mechanism_licences_are_exact(self):
        expected = {"T1": "persistence", "T2": "cache", "T5": "retry-backoff",
                    "T7": "vector-persistence", "T9": "proxy-lifecycle"}
        for experiment_id, mechanism in expected.items():
            outcome = run_experiment(experiment_id, fixture(), simpler_design_pass=False)
            self.assertEqual(outcome.licensed_on_fail_points_to, mechanism)

    def test_every_emitted_licence_is_one_of_the_declared_tokens(self):
        allowed = set(LICENSE_IS_A_MECHANISM) | {
            "NOT_NEEDED_BY_GATE2", "NO_MECHANISM_MAPPED",
            "DIGEST_BOUND_SUCCESSOR_ATTEMPT", "ENFORCE_EXISTING_SERIAL_RULE",
        }
        for experiment in EXPERIMENTS:
            outcome = run_experiment(experiment.experiment_id, fixture(),
                                     simpler_design_pass=False,
                                     limb="b" if experiment.experiment_id == "T6" else None)
            self.assertIn(outcome.licensed_on_fail_points_to, allowed)


class TestOutcome(unittest.TestCase):
    def test_outcome_carries_an_artifact_digest_and_never_adopts(self):
        outcome = run_experiment("T5", fixture())
        self.assertEqual(len(outcome.artifact_digest), 64)
        self.assertFalse(outcome.adoption)

    def test_unknown_experiment_is_rejected(self):
        with self.assertRaises(KeyError):
            run_experiment("T99", fixture())

    def test_outcome_is_serialisable(self):
        self.assertIsInstance(run_experiment("T1", fixture()).to_dict(), dict)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_experiments -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.experiments'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/experiments.py`:

```python
"""Falsification experiments T1-T9 from the approved design section 10.1.

A PASS licenses nothing.  A FAIL licenses exactly what the design's own FAIL limb
says it licenses - which is frequently NOT the mechanism the experiment is named
after.  A FAIL on T4 does not license a durable queue; it licenses a digest-bound
successor attempt.  T8 can never license materialization.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from gate0.identity import digest_json
from gate2.workload import SyntheticFixture


@dataclass(frozen=True)
class FalsificationExperiment:
    experiment_id: str
    owner: str
    fixture_kind: str
    oracle: str
    licensed_on_fail: str
    limb_conditional: bool = False
    limb_outcomes: tuple[tuple[str, str], ...] = ()


EXPERIMENTS: tuple[FalsificationExperiment, ...] = (
    FalsificationExperiment("T1", "gate2.persistence", "partitioned_workspace",
                            "every interruption leaves a verifier-accepted state or an explicit gap",
                            "persistence"),
    FalsificationExperiment("T2", "gate2.cache", "identical_inputs_repeated",
                            "warm within reported variance of cold on the same arm", "cache"),
    FalsificationExperiment("T3", "gate2.queue", "poisoned_item_injected",
                            "per-item isolation and target conservation hold",
                            "NO_MECHANISM_MAPPED"),
    FalsificationExperiment("T4", "gate2.scheduler", "serial_workload_bounded",
                            "the serial implementation completes within the declared session",
                            "DIGEST_BOUND_SUCCESSOR_ATTEMPT"),
    FalsificationExperiment("T5", "gate2.retry", "sealed_fault_schedule",
                            "the existing single digest-bound retry suffices", "retry-backoff"),
    FalsificationExperiment("T6", "gate2.lease", "heavy_exec_overlap_observed",
                            "no overlap and blocking within the preregistered budget",
                            "lease", limb_conditional=True,
                            limb_outcomes=(("a", "ENFORCE_EXISTING_SERIAL_RULE"), ("b", "lease"))),
    FalsificationExperiment("T7", "gate2.vector", "disposable_index_rebuild",
                            "latency and rebuild time within their declared thresholds",
                            "vector-persistence"),
    FalsificationExperiment("T8", "gate2.drive", "local_fixture_only",
                            "every declared dimension is exercisable locally",
                            "NOT_NEEDED_BY_GATE2"),
    FalsificationExperiment("T9", "gate2.proxy", "source_native_decode_cost",
                            "source-native-only within the declared threshold", "proxy-lifecycle"),
)

LICENSE_IS_A_MECHANISM: tuple[str, ...] = (
    "persistence", "cache", "queue", "scheduler", "retry-backoff", "lease",
    "vector-persistence", "drive-materialization", "proxy-lifecycle",
)

_BY_ID = {experiment.experiment_id: experiment for experiment in EXPERIMENTS}


@dataclass(frozen=True)
class ExperimentOutcome:
    experiment_id: str
    result: Literal["PASS", "FAIL"]
    licensed_on_fail_points_to: str | None
    adoption: bool
    artifact_digest: str

    def to_dict(self) -> dict[str, object]:
        return {
            "experiment_id": self.experiment_id,
            "result": self.result,
            "licensed_on_fail_points_to": self.licensed_on_fail_points_to,
            "adoption": self.adoption,
            "artifact_digest": self.artifact_digest,
        }


def run_experiment(experiment_id: str, fixture: SyntheticFixture, *,
                   simpler_design_pass: bool = True,
                   limb: str | None = None) -> ExperimentOutcome:
    experiment = _BY_ID[experiment_id]
    result: Literal["PASS", "FAIL"] = "PASS" if simpler_design_pass else "FAIL"

    licensed: str | None = None
    if result == "FAIL":
        if experiment.limb_conditional:
            if limb is None:
                raise ValueError(
                    f"{experiment_id} is limb-conditional; a limb is required to decide the licence")
            outcomes = dict(experiment.limb_outcomes)
            if limb not in outcomes:
                raise ValueError(f"unknown limb {limb!r} for {experiment_id}")
            licensed = outcomes[limb]
        else:
            licensed = experiment.licensed_on_fail

    artifact = {
        "experiment_id": experiment_id,
        "fixture_digest": fixture.fixture_digest,
        "result": result,
        "limb": limb,
        "licensed": licensed,
    }
    return ExperimentOutcome(experiment_id, result, licensed, False, digest_json(artifact))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_experiments -v`
Expected: PASS (13 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (142 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/experiments.py tests/gate2/unit/test_experiments.py
git commit -m "feat(gate2): add T1-T9 harness with design-faithful limb-conditional licences"
```

---

## Task 14: `S0`–`S9` synthetic protocol run, `BR` reachability and determinism

**Files:**
- Create: `src/gate2/runner.py`
- Test: `tests/gate2/integration/test_runner.py`

- [ ] **Step 1: Write the failing test**

```python
"""S0-S9 steps run; BR-1/BR-2/BR-3/BR-9 are all reachable; runs are reproducible."""
import unittest

from gate2.runner import (
    IDENTITY_SURFACES,
    NON_IDENTITY_OBSERVATIONS,
    STEP_IDS,
    run_synthetic_protocol,
)
from gate2.workload import WorkloadSpec


def spec(**overrides):
    base = dict(jobs=3, stages=3, artifact_bytes=32, cost_units=2, fault_position=1,
                seed=41, repetitions=2)
    base.update(overrides)
    return WorkloadSpec(**base)


class TestSteps(unittest.TestCase):
    def test_all_ten_steps_are_executed_and_recorded(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(tuple(row["step"] for row in run["steps"]), STEP_IDS)

    def test_every_step_records_an_outcome(self):
        for row in run_synthetic_protocol(spec())["steps"]:
            self.assertTrue(row["outcome"], msg=row["step"])

    def test_step_s2_forced_invalid_reaches_BR3(self):
        run = run_synthetic_protocol(spec(), protocol_valid=False)
        self.assertEqual(run["disposition"]["disposition"], "BR-3")


class TestDeterminism(unittest.TestCase):
    def test_two_runs_agree_on_every_identity_surface(self):
        first, second = run_synthetic_protocol(spec()), run_synthetic_protocol(spec())
        for surface in IDENTITY_SURFACES:
            self.assertEqual(first["identity"][surface], second["identity"][surface],
                             msg=surface)

    def test_identity_surfaces_are_exactly_the_declared_set(self):
        self.assertEqual(IDENTITY_SURFACES,
                         ("fixture_digest", "freeze_digest", "projection_digest",
                          "disposition_digest", "measurement_set_digest", "attempt_id_vector"))

    def test_runtime_observations_are_outside_identity(self):
        self.assertEqual(NON_IDENTITY_OBSERVATIONS,
                         ("synthetic_cost_units", "wall_clock_seconds"))
        run = run_synthetic_protocol(spec())
        for name in NON_IDENTITY_OBSERVATIONS:
            self.assertIn(name, run["observations"])

    def test_run_reports_at_least_two_repetitions_and_a_distribution(self):
        run = run_synthetic_protocol(spec())
        self.assertGreaterEqual(run["repetitions"], 2)
        self.assertTrue(run["measurements"]["synthetic_cost_units"]["is_distribution"])


class TestBranchReachability(unittest.TestCase):
    def test_clean_negative_BR1_is_reachable(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(run["disposition"]["disposition"], "BR-1")
        self.assertFalse(run["disposition"]["mechanism_eligible"])
        self.assertTrue(all(row["adoption"] is False
                            for row in run["disposition"]["mechanisms"]))

    def test_BR9_is_reachable_when_upstream_bindings_are_not_frozen(self):
        run = run_synthetic_protocol(spec(), upstream_bindings_frozen=False)
        self.assertEqual(run["disposition"]["disposition"], "BR-9")

    def test_BR2_is_reachable_on_a_denied_policy(self):
        run = run_synthetic_protocol(spec(), policy_decision="DENY")
        self.assertEqual(run["disposition"]["disposition"], "BR-2")


class TestProjection(unittest.TestCase):
    def test_projection_rebuild_reproduces_state_and_keeps_records(self):
        run = run_synthetic_protocol(spec())
        self.assertEqual(run["rebuild"]["projection_digest"], run["identity"]["projection_digest"])
        self.assertTrue(run["rebuild"]["records_unchanged"])

    def test_projection_rebuild_carries_the_parked_marker(self):
        self.assertIn("UPSTREAM_PARKED_DEP-4",
                      run_synthetic_protocol(spec())["rebuild"]["markers"])

    def test_metaguard_passes_for_the_sealed_protocol(self):
        run = run_synthetic_protocol(spec())
        self.assertTrue(run["metaguard"]["reachable"])

    def test_fault_closure_register_is_reported(self):
        self.assertEqual(len(run_synthetic_protocol(spec())["branch_closure"]), 13)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_runner -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.runner'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/runner.py`:

```python
"""One synthetic Gate-2 protocol run, end to end, on fixtures only.

Executes design steps S0-S9 explicitly so each step is observable.  The run never
touches media, never egresses, never sleeps and never adopts a mechanism.
Identity surfaces are separated from runtime observations so reproducibility is
decidable.
"""
from __future__ import annotations

import time
from typing import Any

from gate0.identity import digest_json
from gate2.branch_closure import branch_closure_register
from gate2.decision import DeficitClass, Disposition, decide
from gate2.experiments import EXPERIMENTS, run_experiment
from gate2.measure import Measurement, MeasurementSet
from gate2.metaguard import check_clean_negative_reachable
from gate2.model import Attempt, JobLedger, LogicalJob, rebuild_projection
from gate2.protocol import ProtocolInputs, check_preconditions
from gate2.workload import SyntheticFixture, WorkloadSpec, generate

STEP_IDS = ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9")

IDENTITY_SURFACES = (
    "fixture_digest",
    "freeze_digest",
    "projection_digest",
    "disposition_digest",
    "measurement_set_digest",
    "attempt_id_vector",
)

NON_IDENTITY_OBSERVATIONS = ("synthetic_cost_units", "wall_clock_seconds")

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}

BOUNDS = {"duplicate_work_count": 0}


def _protocol_inputs(spec: WorkloadSpec, fixture: SyntheticFixture,
                     *, policy_decision: str,
                     upstream_bindings_frozen: bool) -> ProtocolInputs:
    return ProtocolInputs(
        workload_identity=spec.to_dict(),
        configuration_identity={"config_digest": digest_json(spec.to_dict()),
                                "tool_environment_digest": digest_json(BINDINGS),
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": spec.seed, "repetitions": spec.repetitions,
                                 "concurrency": spec.concurrency},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds=dict(BOUNDS),
        classification_rule={"duplicate_work_count": DeficitClass.C4.value},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth",
                          "decision": policy_decision},
        bindings=BINDINGS,
        upstream_bindings_frozen=upstream_bindings_frozen,
    )


def _build_ledger(fixture: SyntheticFixture, spec: WorkloadSpec) -> JobLedger:
    ledger = JobLedger(planned=spec.jobs * spec.stages)
    for job in fixture.jobs:
        for stage in job.stages:
            logical = LogicalJob(
                run_id="run_gate2_synth_1",
                stage=f"stage_{stage.stage_index}",
                input_digest=digest_json({"job": job.job_index, "stage": stage.stage_index}),
                config_digest=digest_json(spec.to_dict()),
                tool_environment_digest=digest_json(BINDINGS),
                target_set_digest=digest_json({"artifact": stage.artifact_digest}),
            )
            ledger.record(Attempt.for_job(logical, stage_status="SUCCEEDED"))
    return ledger


def run_synthetic_protocol(spec: WorkloadSpec, *, policy_decision: str = "ALLOW",
                           protocol_valid: bool = True,
                           upstream_bindings_frozen: bool = True) -> dict[str, Any]:
    """Execute S0-S9 once and return the run record."""
    steps: list[dict[str, str]] = []
    started = time.perf_counter()

    # S0 - freeze digest and preconditions.
    fixture = generate(spec)
    sealed = _protocol_inputs(spec, fixture, policy_decision=policy_decision,
                              upstream_bindings_frozen=upstream_bindings_frozen).seal()
    preconditions = check_preconditions(sealed)
    steps.append({"step": "S0", "outcome": f"freeze={sealed.freeze_digest[:12]} "
                                           f"met={','.join(preconditions.met)} "
                                           f"unmet={','.join(preconditions.unmet)}"})

    # S1 - execute the frozen protocol N times, recording measurements.
    measurements = MeasurementSet()
    for _ in range(spec.repetitions):
        cost = sum(stage.cost_units for job in fixture.jobs for stage in job.stages)
        measurements.add(Measurement.measured(metric_id="synthetic_cost_units", value=cost,
                                              unit="units",
                                              derivation="sum of fixture stage cost_units"))
    ledger = _build_ledger(fixture, spec)
    measurements.add(Measurement.measured(
        metric_id="duplicate_work_count", value=ledger.duplicate_work_count(), unit="count",
        derivation="ledger.duplicate_work_count()"))
    steps.append({"step": "S1", "outcome": f"repetitions={spec.repetitions} "
                                           f"attempts={len(ledger.attempts)}"})

    # S2 - admissibility (policy and identity).
    steps.append({"step": "S2", "outcome": f"policy={policy_decision}"})

    # S3 - protocol validity.
    steps.append({"step": "S3", "outcome": f"protocol_valid={protocol_valid}"})

    # S4 - conservation and presence.
    steps.append({"step": "S4", "outcome": f"conservation_holds={ledger.conservation_holds()} "
                                           f"orphans={len(ledger.orphan_files())} "
                                           f"inconsistent={len(ledger.inconsistent_artifacts())}"})

    # S5 - evaluate the preregistered bound.
    crossing = ledger.duplicate_work_count() > BOUNDS["duplicate_work_count"]
    steps.append({"step": "S5", "outcome": f"crossing={crossing}"})

    # S6 - reproduce the measurement section identically.
    repeat = MeasurementSet()
    for _ in range(spec.repetitions):
        cost = sum(stage.cost_units for job in fixture.jobs for stage in job.stages)
        repeat.add(Measurement.measured(metric_id="synthetic_cost_units", value=cost,
                                        unit="units",
                                        derivation="sum of fixture stage cost_units"))
    reproduced = (repeat.to_dict()["measurement_set_digest"]
                  == MeasurementSet(measurements.measured()[:spec.repetitions]).to_dict()
                  ["measurement_set_digest"])
    steps.append({"step": "S6", "outcome": f"reproduced={reproduced}"})

    # S7 - classify using the frozen mapping.
    steps.append({"step": "S7", "outcome": "classification_rule=frozen"})

    # S8 - identify the smallest missing mechanism.
    steps.append({"step": "S8", "outcome": "smallest_mechanism=derived_after_classification"})

    # S9 - emit the disposition.
    disposition = decide(
        bounds=BOUNDS,
        observations={"duplicate_work_count": next(
            m for m in measurements.measured() if m.metric_id == "duplicate_work_count")},
        classification={"duplicate_work_count": DeficitClass.C4},
        unmet_preconditions=preconditions.unmet,
        policy_decision=policy_decision,
        crossing_reproduced=reproduced,
        protocol_valid=protocol_valid,
    )
    steps.append({"step": "S9", "outcome": f"disposition={disposition.disposition.value}"})

    experiment_outcomes = [run_experiment(
        experiment.experiment_id, fixture,
        limb="b" if experiment.experiment_id == "T6" else None,
    ) for experiment in EXPERIMENTS]

    projection_before = rebuild_projection(ledger)
    records_before = ledger.records_digest()
    projection_after = rebuild_projection(ledger)

    guard = check_clean_negative_reachable(
        declared_dispositions=[member.value for member in Disposition],
        bounds=BOUNDS,
        observations_are_complete=bool(measurements.measured()),
    )

    return {
        "steps": steps,
        "repetitions": spec.repetitions,
        "preconditions": {"met": list(preconditions.met), "unmet": list(preconditions.unmet)},
        "identity": {
            "fixture_digest": fixture.fixture_digest,
            "freeze_digest": sealed.freeze_digest,
            "projection_digest": projection_before["projection_digest"],
            "disposition_digest": disposition.to_dict()["disposition_digest"],
            "measurement_set_digest": measurements.to_dict()["measurement_set_digest"],
            "attempt_id_vector": sorted(a.attempt_id for a in ledger.attempts),
        },
        "observations": {
            "synthetic_cost_units": sum(stage.cost_units
                                        for job in fixture.jobs for stage in job.stages),
            "wall_clock_seconds": time.perf_counter() - started,
        },
        "measurements": {"synthetic_cost_units": measurements.summarize("synthetic_cost_units")},
        "experiment_outcomes": [outcome.to_dict() for outcome in experiment_outcomes],
        "disposition": disposition.to_dict(),
        "metaguard": {"reachable": guard.reachable, "reason": guard.reason},
        "branch_closure": list(branch_closure_register()),
        "rebuild": {
            "projection_digest": projection_after["projection_digest"],
            "records_unchanged": ledger.records_digest() == records_before,
            "markers": projection_after["markers"],
        },
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_runner -v`
Expected: PASS (14 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (156 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/runner.py tests/gate2/integration/test_runner.py
git commit -m "feat(gate2): add S0-S9 protocol runner with BR reachability and identity split"
```

---

## Task 15: Fail-closed M2/M3 maturity verifier

**Files:**
- Create: `src/gate2/maturity.py`
- Test: `tests/gate2/unit/test_maturity.py`

- [ ] **Step 1: Write the failing test**

```python
"""Maturity is computed from evidence and fails closed."""
import unittest

from gate2.maturity import (
    M2_CRITERIA,
    M3_CRITERIA,
    M4,
    CriterionResult,
    MaturityError,
    evaluate_maturity,
)


def passing(criteria):
    return {name: CriterionResult(name, True, "evidence-present") for name in criteria}


class TestShape(unittest.TestCase):
    def test_criteria_sets_match_the_approved_design(self):
        self.assertEqual(len(M2_CRITERIA), 9)
        self.assertEqual(len(M3_CRITERIA), 8)
        self.assertEqual((M2_CRITERIA[0], M2_CRITERIA[-1]), ("M2-1", "M2-9"))
        self.assertEqual((M3_CRITERIA[0], M3_CRITERIA[-1]), ("M3-1", "M3-8"))

    def test_the_two_sets_are_disjoint(self):
        self.assertTrue(set(M2_CRITERIA).isdisjoint(M3_CRITERIA))


class TestEvaluation(unittest.TestCase):
    def test_missing_evidence_fails_closed_to_M1(self):
        report = evaluate_maturity({})
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertFalse(report.m2_passed)
        self.assertFalse(report.m3_passed)
        self.assertEqual(len(report.failed_criteria), 17)

    def test_M2_requires_every_M2_criterion(self):
        results = passing(M2_CRITERIA)
        results["M2-4"] = CriterionResult("M2-4", False, "frozen surface altered")
        report = evaluate_maturity(results)
        self.assertFalse(report.m2_passed)
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-4", report.failed_criteria)

    def test_M2_passes_with_all_M2_criteria(self):
        report = evaluate_maturity(passing(M2_CRITERIA))
        self.assertTrue(report.m2_passed)
        self.assertEqual(report.maturity, "M2_SCAFFOLDED")

    def test_M3_requires_M2_first(self):
        report = evaluate_maturity(passing(M3_CRITERIA))
        self.assertFalse(report.m3_passed)
        self.assertEqual(report.maturity, "M1_CONTRACTED")

    def test_M3_passes_with_M2_and_all_M3_criteria(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertTrue(report.m3_passed)
        self.assertEqual(report.maturity, "M3_SYNTHETIC_READY")

    def test_synthetic_readiness_implies_no_deficit_no_mechanism_and_no_M4(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertFalse(report.reliability_deficit_observed)
        self.assertFalse(report.mechanism_justified)
        self.assertFalse(report.m4_ready)
        self.assertEqual(report.claims, ("M3_SYNTHETIC_READY",))

    def test_M4_can_never_be_claimed(self):
        with self.assertRaises(MaturityError):
            evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA),
                              requested_maturity=M4)

    def test_report_is_digested(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertEqual(len(report.to_dict()["report_digest"]), 64)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_maturity -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.maturity'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/maturity.py`:

```python
"""Fail-closed M2/M3 maturity evaluation for Gate 2.

Maturity is computed from recorded evidence, never asserted.  M3 requires M2.
Synthetic readiness implies no deficit, no justified mechanism and no M4.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from gate0.identity import digest_json

M2_CRITERIA: tuple[str, ...] = (
    "M2-1", "M2-2", "M2-3", "M2-4", "M2-5", "M2-6", "M2-7", "M2-8", "M2-9",
)

M3_CRITERIA: tuple[str, ...] = (
    "M3-1", "M3-2", "M3-3", "M3-4", "M3-5", "M3-6", "M3-7", "M3-8",
)

ALL_CRITERIA: tuple[str, ...] = M2_CRITERIA + M3_CRITERIA

M4 = "M4_OUTCOME_GATED_READY"


class MaturityError(ValueError):
    """An unclaimable maturity was requested.  Fail closed."""


@dataclass(frozen=True)
class CriterionResult:
    criterion_id: str
    passed: bool
    evidence: str


@dataclass(frozen=True)
class MaturityReport:
    maturity: str
    m2_passed: bool
    m3_passed: bool
    failed_criteria: tuple[str, ...]
    reliability_deficit_observed: bool
    mechanism_justified: bool
    m4_ready: bool
    claims: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        document = {
            "maturity": self.maturity,
            "m2_passed": self.m2_passed,
            "m3_passed": self.m3_passed,
            "failed_criteria": list(self.failed_criteria),
            "reliability_deficit_observed": self.reliability_deficit_observed,
            "mechanism_justified": self.mechanism_justified,
            "m4_ready": self.m4_ready,
            "claims": list(self.claims),
        }
        document["report_digest"] = digest_json(document)
        return document


def evaluate_maturity(results: Mapping[str, CriterionResult], *,
                      requested_maturity: str | None = None) -> MaturityReport:
    if requested_maturity == M4:
        raise MaturityError(
            "M4_OUTCOME_GATED_READY cannot be claimed: it requires a frozen authorized real "
            "workload, a frozen upstream dependency set and a valid preregistered outcome protocol"
        )
    if requested_maturity is not None and requested_maturity not in {"M2_SCAFFOLDED",
                                                                    "M3_SYNTHETIC_READY"}:
        raise MaturityError(f"unsupported requested maturity: {requested_maturity!r}")

    failed = tuple(name for name in ALL_CRITERIA
                   if name not in results or not results[name].passed)
    m2_passed = all(results.get(name) is not None and results[name].passed for name in M2_CRITERIA)
    m3_passed = m2_passed and all(
        results.get(name) is not None and results[name].passed for name in M3_CRITERIA)

    if requested_maturity == "M2_SCAFFOLDED" and not m2_passed:
        raise MaturityError("M2_SCAFFOLDED cannot be claimed: not every M2 criterion passed")
    if requested_maturity == "M3_SYNTHETIC_READY" and not m3_passed:
        raise MaturityError("M3_SYNTHETIC_READY cannot be claimed: not every M2 and M3 "
                            "criterion passed")

    if m3_passed:
        maturity, claims = "M3_SYNTHETIC_READY", ("M3_SYNTHETIC_READY",)
    elif m2_passed:
        maturity, claims = "M2_SCAFFOLDED", ("M2_SCAFFOLDED",)
    else:
        maturity, claims = "M1_CONTRACTED", ("M1_CONTRACTED",)

    return MaturityReport(
        maturity=maturity,
        m2_passed=m2_passed,
        m3_passed=m3_passed,
        failed_criteria=failed,
        reliability_deficit_observed=False,
        mechanism_justified=False,
        m4_ready=False,
        claims=claims,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.unit.test_maturity -v`
Expected: PASS (10 tests).

- [ ] **Step 5: Run the broader regression**

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (166 tests).

- [ ] **Step 6: Commit**

```bash
git add src/gate2/maturity.py tests/gate2/unit/test_maturity.py
git commit -m "feat(gate2): add fail-closed M2/M3 maturity verifier"
```

---

## Task 16: Derived evidence, verifier scans, CLI and receipts

**Files:**
- Create: `src/gate2/verify.py`
- Create: `src/gate2/evidence.py`
- Create: `src/gate2/cli.py`
- Create: `scripts/verify-gate2.sh`
- Create: `docs/gates/gate2/receipts/m2-scaffolded-receipt.md`
- Create: `docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md`
- Create: `docs/gates/gate2/receipts/scope-receipt.md`
- Test: `tests/gate2/integration/test_evidence_and_cli.py`

- [ ] **Step 1: Write the failing test**

```python
"""Evidence is derived from real checks; the CLI and the scans agree with it."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from gate2.evidence import collect_evidence
from gate2.maturity import M2_CRITERIA, M3_CRITERIA
from gate2.verify import EVIDENCE_KEYS, M2_EVIDENCE, M3_EVIDENCE, EvidenceBundle, evaluate_bundle

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "tests/gate2/fixtures/evidence"
RECEIPTS = REPO_ROOT / "docs/gates/gate2/receipts"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "gate2.cli", *args],
        cwd=REPO_ROOT, capture_output=True, text=True,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )


class TestMapping(unittest.TestCase):
    def test_every_criterion_has_exactly_one_evidence_key(self):
        mapping = {**M2_EVIDENCE, **M3_EVIDENCE}
        self.assertEqual(set(mapping), set(M2_CRITERIA) | set(M3_CRITERIA))
        self.assertEqual(len(set(mapping.values())), len(mapping))

    def test_evidence_keys_are_unique_and_declared(self):
        self.assertEqual(len(EVIDENCE_KEYS), 17)


class TestEmptyFailsClosed(unittest.TestCase):
    def test_empty_bundle_yields_M1(self):
        report = evaluate_bundle(EvidenceBundle(present={}))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertEqual(len(report.failed_criteria), 17)


class TestDerivedEvidence(unittest.TestCase):
    def test_collect_evidence_returns_a_boolean_for_every_key(self):
        present = collect_evidence(REPO_ROOT)
        self.assertEqual(set(present), set(EVIDENCE_KEYS))
        for key, value in present.items():
            self.assertIsInstance(value, bool, msg=key)

    def test_derived_evidence_reaches_M3_on_the_real_repository(self):
        report = evaluate_bundle(EvidenceBundle(present=collect_evidence(REPO_ROOT)))
        self.assertEqual(report.maturity, "M3_SYNTHETIC_READY", msg=str(report.failed_criteria))

    def test_a_tampered_frozen_surface_blocks_M2_itself(self):
        # M2-4 is an M2 criterion, so losing it must fall back to M1, not to M2.
        present = dict(collect_evidence(REPO_ROOT))
        present["frozen_surface_unchanged"] = False
        report = evaluate_bundle(EvidenceBundle(present=present))
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-4", report.failed_criteria)

    def test_a_mechanism_dependency_is_detected_by_the_scan(self):
        present = dict(collect_evidence(REPO_ROOT))
        present["no_mechanism_dependency"] = False
        self.assertEqual(evaluate_bundle(EvidenceBundle(present=present)).maturity,
                         "M1_CONTRACTED")


class TestCli(unittest.TestCase):
    def test_maturity_subcommand_derives_M3_from_the_repository(self):
        result = run_cli("maturity")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(json.loads(result.stdout)["maturity"], "M3_SYNTHETIC_READY")

    def test_maturity_subcommand_refuses_M4(self):
        result = run_cli("maturity", "--request-maturity", "M4_OUTCOME_GATED_READY")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("M4", result.stderr + result.stdout)

    def test_run_subcommand_is_deterministic_on_identity(self):
        first = json.loads(run_cli("run", "--seed", "41").stdout)
        second = json.loads(run_cli("run", "--seed", "41").stdout)
        self.assertEqual(first["identity"], second["identity"])

    def test_seal_subcommand_prints_the_freeze_digest(self):
        result = run_cli("seal")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["freeze_digest"]), 64)

    def test_decide_subcommand_returns_BR1(self):
        result = run_cli("decide")
        self.assertEqual(json.loads(result.stdout)["disposition"], "BR-1")

    def test_evidence_subcommand_lists_every_key(self):
        result = run_cli("evidence")
        self.assertEqual(set(json.loads(result.stdout)), set(EVIDENCE_KEYS))


class TestReceipts(unittest.TestCase):
    def test_receipts_exist(self):
        for name in ("m2-scaffolded-receipt.md", "m3-synthetic-ready-receipt.md",
                     "scope-receipt.md"):
            self.assertTrue((RECEIPTS / name).is_file(), msg=name)

    def test_scope_receipt_states_the_required_boundaries(self):
        text = (RECEIPTS / "scope-receipt.md").read_text(encoding="utf-8")
        self.assertIn("not production outcomes", text)
        self.assertIn("No mechanism is adopted", text)
        self.assertIn("M4_OUTCOME_GATED_READY is not claimed", text)
        self.assertIn("not repaired", text)

    def test_m3_receipt_binds_the_approved_design_blob(self):
        text = (RECEIPTS / "m3-synthetic-ready-receipt.md").read_text(encoding="utf-8")
        self.assertIn("APPROVED_DESIGN_BLOB_SHA", text)
        self.assertIn("0fee9ae94c1640e665edd98ac11305838fd099ec", text)
        self.assertIn("certified candidate", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_evidence_and_cli -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate2.evidence'`.

- [ ] **Step 3: Write minimal implementation**

`src/gate2/verify.py`:

```python
"""Map each M2/M3 criterion to exactly one derived evidence key."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from gate2.maturity import (
    ALL_CRITERIA,
    M2_CRITERIA,
    M3_CRITERIA,
    CriterionResult,
    MaturityReport,
    evaluate_maturity,
)

M2_EVIDENCE: dict[str, str] = {
    "M2-1": "preregistration_validates",
    "M2-2": "placeholder_rejected",
    "M2-3": "fault_protocol_repeatable",
    "M2-4": "frozen_surface_unchanged",
    "M2-5": "verifier_fails_closed",
    "M2-6": "no_mechanism_dependency",
    "M2-7": "local_only_zero_egress",
    "M2-8": "branch_closure_recorded",
    "M2-9": "metaguard_reachable",
}

M3_EVIDENCE: dict[str, str] = {
    "M3-1": "two_runs_identical",
    "M3-2": "clean_negative_exercised",
    "M3-3": "conservation_fail_closed",
    "M3-4": "class_discrimination_complete",
    "M3-5": "dispositions_adoption_false",
    "M3-6": "bounds_numeric_non_placeholder",
    "M3-7": "scope_receipt_present",
    "M3-8": "no_forbidden_claim",
}

EVIDENCE_KEYS: tuple[str, ...] = tuple(M2_EVIDENCE.values()) + tuple(M3_EVIDENCE.values())


@dataclass(frozen=True)
class EvidenceBundle:
    present: Mapping[str, bool] = field(default_factory=dict)


def evaluate_bundle(bundle: EvidenceBundle) -> MaturityReport:
    results: dict[str, CriterionResult] = {}
    for criterion_id, key in {**M2_EVIDENCE, **M3_EVIDENCE}.items():
        value = bool(bundle.present.get(key, False))
        results[criterion_id] = CriterionResult(
            criterion_id, value, f"{key}={'present' if value else 'missing'}")
    for name in ALL_CRITERIA:
        results.setdefault(name, CriterionResult(name, False, "no evidence mapping"))
    return evaluate_maturity(results)
```

`src/gate2/evidence.py`:

```python
"""Derive every M2/M3 evidence key from real checks on the repository.

Nothing here is hard-coded to True.  Each key is the boolean result of an actual
inspection, and every inspection fails closed on a missing or unexpected input.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import gate2
from gate2.branch_closure import REPRESENTATIVE_PAYLOADS, branch_closure_register
from gate2.decision import Disposition, decide
from gate2.discrimination import DISCRIMINATION_CASES, run_discrimination
from gate2.faults import FAULT_CLASSES, HARNESSED, inject
from gate2.measure import Measurement
from gate2.metaguard import check_clean_negative_reachable
from gate2.model import Attempt, JobLedger, LogicalJob
from gate2.protocol import ProtocolInputs
from gate2.runner import BINDINGS, run_synthetic_protocol
from gate2.schema import SchemaError, load_schema, validate
from gate2.workload import WorkloadSpec

MECHANISM_SCAN_PATTERN = (
    "redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib"
)

FORBIDDEN_CLAIM_PATTERN = (
    "service level|production target|availability target|\\bp99\\b|\\bp95\\b|"
    "production sla|archive-scale guarantee"
)

# Anchored import-statement pattern. It is deliberately NOT a list of literal
# "import x" strings, because a bare alternation of those would match this very
# module and report a false egress surface.
NETWORK_IMPORT_PATTERN = (
    r"^\s*(?:import|from)\s+"
    r"(?:socket|requests|urllib|http|ftplib|smtplib|telnetlib|xmlrpc|aiohttp|httpx)\b"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gate0_surface_digest(repo_root: Path) -> str:
    rows = []
    for tree in gate2.FROZEN_SURFACE_TREES:
        for path in sorted((repo_root / tree).rglob("*")):
            if path.is_file():
                rows.append({"path": str(path.relative_to(repo_root)),
                             "sha256": sha256_file(path)})
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def scan_lock_files(repo_root: Path) -> bool:
    """True when no mechanism dependency appears in any Gate lock file."""
    import re
    for name in ("requirements/gate0.lock", "requirements/gate2.lock"):
        path = repo_root / name
        if path.is_file() and re.search(MECHANISM_SCAN_PATTERN, path.read_text(encoding="utf-8"),
                                        re.IGNORECASE):
            return False
    return True


def scan_egress_surface(repo_root: Path) -> bool:
    """True when the Gate-2 package contains no network import surface."""
    import re
    for path in sorted((repo_root / "src/gate2").rglob("*.py")):
        if re.search(NETWORK_IMPORT_PATTERN, path.read_text(encoding="utf-8"),
                     re.MULTILINE):
            return False
    return True


def scan_forbidden_claims(repo_root: Path) -> bool:
    """True when no Gate-2 protocol/report artifact asserts a production claim."""
    import re
    targets = [p for p in sorted((repo_root / "config/gate2").rglob("*")) if p.is_file()]
    targets += [p for p in sorted((repo_root / "schemas/gate2").rglob("*")) if p.is_file()]
    targets += [p for p in sorted((repo_root / "docs/gates/gate2/receipts").rglob("*.md"))
                if p.is_file() and p.name != "scope-receipt.md"]
    for path in targets:
        if re.search(FORBIDDEN_CLAIM_PATTERN, path.read_text(encoding="utf-8"), re.IGNORECASE):
            return False
    return True


def _sealed_protocol():
    spec = WorkloadSpec(jobs=4, stages=3, artifact_bytes=128, cost_units=5,
                        fault_position=2, seed=11)
    from gate2.workload import generate
    fixture = generate(spec)
    return ProtocolInputs(
        workload_identity=spec.to_dict(),
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": spec.seed, "repetitions": spec.repetitions,
                                 "concurrency": spec.concurrency},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    ).seal()


def collect_evidence(repo_root: Path) -> dict[str, bool]:
    """Return one derived boolean per evidence key.  Any error yields False."""
    evidence: dict[str, bool] = {}

    # M2-1 - a sealed document validates against the Gate-2 preregistration schema.
    try:
        sealed = _sealed_protocol()
        document = {
            "schema_version": gate2.SCHEMA_VERSION, "generation": 1,
            "hypothesis_id": "hyp_gate2_synthetic_1", "supersedes": None,
            "change_reason": "derived evidence collection",
            "freeze_digest": sealed.freeze_digest,
            "shared_contract_blob": gate2.SHARED_CONTRACT_BLOB,
            "approved_design_blob": gate2.APPROVED_DESIGN_BLOB,
            "inputs": {"jobs": 4},
        }
        validate(document, load_schema("preregistration"))
        evidence["preregistration_validates"] = True
    except Exception:
        evidence["preregistration_validates"] = False

    # M2-2 - a placeholder is actually rejected.
    try:
        validate({"schema_version": gate2.SCHEMA_VERSION, "generation": 1,
                  "hypothesis_id": "TODO", "supersedes": None, "change_reason": "x",
                  "freeze_digest": "a" * 64,
                  "shared_contract_blob": gate2.SHARED_CONTRACT_BLOB,
                  "approved_design_blob": gate2.APPROVED_DESIGN_BLOB, "inputs": {}},
                 load_schema("preregistration"))
        evidence["placeholder_rejected"] = False
    except SchemaError:
        evidence["placeholder_rejected"] = True
    except Exception:
        evidence["placeholder_rejected"] = False

    # M2-3 - every harnessed fault class is repeatable.
    try:
        evidence["fault_protocol_repeatable"] = all(
            inject(fault_class, payload).to_dict() == inject(fault_class, payload).to_dict()
            for fault_class, payload in REPRESENTATIVE_PAYLOADS.items()
        ) and set(REPRESENTATIVE_PAYLOADS) == set(HARNESSED)
    except Exception:
        evidence["fault_protocol_repeatable"] = False

    # M2-4 - both frozen content digests still match.
    try:
        contract_ok = sha256_file(repo_root / "docs/architecture/CANONICAL_CONTRACTS.md") \
            == gate2.SHARED_CONTRACT_SHA256
        evidence["frozen_surface_unchanged"] = bool(
            contract_ok and gate0_surface_digest(repo_root) == gate2.GATE0_SURFACE_AGGREGATE_SHA256)
    except Exception:
        evidence["frozen_surface_unchanged"] = False

    # M2-5 - an empty bundle fails closed to M1.
    try:
        from gate2.verify import EvidenceBundle, evaluate_bundle
        report = evaluate_bundle(EvidenceBundle(present={}))
        evidence["verifier_fails_closed"] = (
            report.maturity == "M1_CONTRACTED" and not report.m2_passed and not report.m3_passed)
    except Exception:
        evidence["verifier_fails_closed"] = False

    # M2-6 - no mechanism dependency in the lock files.
    try:
        evidence["no_mechanism_dependency"] = scan_lock_files(repo_root)
    except Exception:
        evidence["no_mechanism_dependency"] = False

    # M2-7 - no network import surface in the Gate-2 package.
    try:
        evidence["local_only_zero_egress"] = scan_egress_surface(repo_root)
    except Exception:
        evidence["local_only_zero_egress"] = False

    # M2-8 - the closure register covers all thirteen classes exactly once.
    try:
        register = branch_closure_register()
        evidence["branch_closure_recorded"] = (
            len(register) == len(FAULT_CLASSES)
            and tuple(sorted(row["fault_class"] for row in register))
            == tuple(sorted(fault_class.value for fault_class in FAULT_CLASSES)))
    except Exception:
        evidence["branch_closure_recorded"] = False

    # M2-9 - the meta-guard accepts the sealed protocol.
    try:
        result = check_clean_negative_reachable(
            declared_dispositions=[member.value for member in Disposition],
            bounds={"duplicate_work_count": 0}, observations_are_complete=True)
        evidence["metaguard_reachable"] = bool(result.reachable)
    except Exception:
        evidence["metaguard_reachable"] = False

    # M3-1 - two runs agree on every identity surface.
    try:
        spec = WorkloadSpec(jobs=3, stages=3, artifact_bytes=32, cost_units=2,
                            fault_position=1, seed=41)
        first, second = run_synthetic_protocol(spec), run_synthetic_protocol(spec)
        evidence["two_runs_identical"] = first["identity"] == second["identity"]
    except Exception:
        evidence["two_runs_identical"] = False

    # M3-2 - the clean negative is actually returned by a real run.
    try:
        spec = WorkloadSpec(jobs=3, stages=3, artifact_bytes=32, cost_units=2,
                            fault_position=1, seed=41)
        evidence["clean_negative_exercised"] = (
            run_synthetic_protocol(spec)["disposition"]["disposition"] == "BR-1")
    except Exception:
        evidence["clean_negative_exercised"] = False

    # M3-3 - a conservation violation is detectable.
    try:
        ledger = JobLedger(planned=3)
        ledger.record(Attempt.for_job(LogicalJob(
            run_id="r", stage="s", input_digest="a" * 64, config_digest="b" * 64,
            tool_environment_digest="c" * 64, target_set_digest="d" * 64),
            stage_status="SUCCEEDED"))
        evidence["conservation_fail_closed"] = not ledger.conservation_holds()
    except Exception:
        evidence["conservation_fail_closed"] = False

    # M3-4 - every class C1..C7 has a positive and a false-suggestion case, and all pass.
    try:
        evidence["class_discrimination_complete"] = all(
            run_discrimination(case).positive_detected
            and run_discrimination(case).false_suggestion_rejected
            for case in DISCRIMINATION_CASES)
    except Exception:
        evidence["class_discrimination_complete"] = False

    # M3-5 - every emitted mechanism row carries adoption false.
    try:
        result = decide(bounds={"x": 10},
                        observations={"x": Measurement.measured(
                            metric_id="x", value=99, unit="count", derivation="derived check")},
                        classification={"x": __import__("gate2.decision", fromlist=["DeficitClass"])
                                        .DeficitClass.C3},
                        crossing_reproduced=True)
        rows = result.mechanisms
        evidence["dispositions_adoption_false"] = (
            len(rows) == 9 and all(row["adoption"] is False for row in rows))
    except Exception:
        evidence["dispositions_adoption_false"] = False

    # M3-6 - experiment-local bounds are numeric and no placeholder survives.
    try:
        config = json.loads((repo_root / "config/gate2/default.json").read_text(encoding="utf-8"))
        bounds = config["experiment_bounds"]
        scopes = config["bound_scope"]
        evidence["bounds_numeric_non_placeholder"] = bool(bounds) and all(
            isinstance(value, (int, float)) and not isinstance(value, bool) for value in bounds.values()
        ) and set(bounds) == set(scopes) and all(
            scope == "SYNTHETIC_PROTOCOL_TEST" for scope in scopes.values())
    except Exception:
        evidence["bounds_numeric_non_placeholder"] = False

    # M3-7 - the scope receipt exists and states the required boundaries.
    try:
        text = (repo_root / "docs/gates/gate2/receipts/scope-receipt.md").read_text(encoding="utf-8")
        evidence["scope_receipt_present"] = all(
            phrase in text for phrase in ("not production outcomes", "No mechanism is adopted",
                                          "M4_OUTCOME_GATED_READY is not claimed", "not repaired"))
    except Exception:
        evidence["scope_receipt_present"] = False

    # M3-8 - no forbidden production claim in the protocol/report artifacts.
    try:
        evidence["no_forbidden_claim"] = scan_forbidden_claims(repo_root)
    except Exception:
        evidence["no_forbidden_claim"] = False

    return evidence
```

`src/gate2/cli.py`:

```python
"""Gate-2 command boundary: seal, run, decide, evidence, maturity."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gate2.decision import DeficitClass, Disposition, decide
from gate2.evidence import collect_evidence
from gate2.measure import Measurement
from gate2.maturity import MaturityError, evaluate_maturity
from gate2.runner import BINDINGS, run_synthetic_protocol
from gate2.verify import EVIDENCE_KEYS, EvidenceBundle, evaluate_bundle
from gate2.workload import WorkloadSpec

REPO_ROOT = Path(__file__).resolve().parents[2]


def _sealed():
    from gate2.protocol import ProtocolInputs
    return ProtocolInputs(
        workload_identity={"jobs": 3, "stages": 3, "artifact_bytes": 32},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 41, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    ).seal()


def cmd_seal(_args: argparse.Namespace) -> int:
    print(json.dumps(_sealed().to_dict(), sort_keys=True, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    spec = WorkloadSpec(jobs=args.jobs, stages=args.stages, artifact_bytes=32, cost_units=2,
                        fault_position=1, seed=args.seed)
    print(json.dumps(run_synthetic_protocol(spec), sort_keys=True, indent=2))
    return 0


def cmd_decide(_args: argparse.Namespace) -> int:
    result = decide(
        bounds={"duplicate_work_count": 0},
        observations={"duplicate_work_count": Measurement.measured(
            metric_id="duplicate_work_count", value=0, unit="count",
            derivation="synthetic ledger with no duplicate work")},
        classification={"duplicate_work_count": DeficitClass.C4},
    )
    print(json.dumps(result.to_dict(), sort_keys=True, indent=2))
    return 0


def cmd_evidence(_args: argparse.Namespace) -> int:
    present = collect_evidence(REPO_ROOT)
    print(json.dumps({key: present.get(key, False) for key in EVIDENCE_KEYS}, sort_keys=True, indent=2))
    return 0


def cmd_maturity(args: argparse.Namespace) -> int:
    present = collect_evidence(REPO_ROOT)
    try:
        if args.request_maturity is None:
            report = evaluate_bundle(EvidenceBundle(present=present))
        else:
            from gate2.maturity import CriterionResult
            from gate2.verify import M2_EVIDENCE, M3_EVIDENCE
            results = {criterion: CriterionResult(
                criterion, bool(present.get(key, False)),
                f"{key}={'present' if present.get(key, False) else 'missing'}")
                for criterion, key in {**M2_EVIDENCE, **M3_EVIDENCE}.items()}
            report = evaluate_maturity(results, requested_maturity=args.request_maturity)
    except MaturityError as exc:
        print(f"MaturityError: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), sort_keys=True, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate2")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seal").set_defaults(func=cmd_seal)
    sub.add_parser("decide").set_defaults(func=cmd_decide)
    sub.add_parser("evidence").set_defaults(func=cmd_evidence)

    run = sub.add_parser("run")
    run.add_argument("--seed", type=int, default=41)
    run.add_argument("--jobs", type=int, default=3)
    run.add_argument("--stages", type=int, default=3)
    run.set_defaults(func=cmd_run)

    maturity = sub.add_parser("maturity")
    maturity.add_argument("--request-maturity", default=None)
    maturity.set_defaults(func=cmd_maturity)

    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
```

`scripts/verify-gate2.sh`:

```bash
#!/usr/bin/env bash
# Gate-2 verifier.  Read-only: it runs the Gate-2 suite and the derived checks,
# and mutates nothing outside temporary directories.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$REPO_ROOT"
failures=0

pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failures=$((failures + 1)); }

echo "== Gate-2 test suite =="
if PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/gate2 -t . >/dev/null 2>&1; then
  pass "gate2 suite"
else
  fail "gate2 suite"
fi

echo "== Frozen shared contract (content digest) =="
contract_sha="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open('docs/architecture/CANONICAL_CONTRACTS.md','rb').read()).hexdigest())")"
if [[ "$contract_sha" == "87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa" ]]; then
  pass "shared contract content digest unchanged"
else
  fail "shared contract content digest changed: $contract_sha"
fi

echo "== Gate-0 surface unchanged =="
surface_sha="$(PYTHONPATH=src python3 -c "import pathlib;from gate2.evidence import gate0_surface_digest;print(gate0_surface_digest(pathlib.Path('.')))")"
if [[ "$surface_sha" == "2069f2e009233218637961ed0ce26e76ec8dc67bb82e390a0a9e3526c0c7dfa7" ]]; then
  pass "Gate-0 surface aggregate digest unchanged"
else
  fail "Gate-0 surface aggregate digest changed: $surface_sha"
fi

echo "== Mechanism-dependency scan (M2-6) =="
if grep -Eiq 'redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib' requirements/gate0.lock requirements/gate2.lock; then
  fail "a mechanism dependency appears in a Gate lock file"
else
  pass "no mechanism dependency in any Gate lock file"
fi

echo "== Gate-2 egress-surface scan (M2-7) =="
if grep -Eq 'import socket|import requests|import urllib|import http|from socket|from urllib' -r src/gate2; then
  fail "a network import surface exists in src/gate2"
else
  pass "no network import surface in src/gate2"
fi

echo "== Forbidden-claim scan (M3-8) =="
if grep -Eiqr 'service level|production target|availability target|\bp99\b|\bp95\b|production sla' config/gate2 schemas/gate2 docs/gates/gate2/receipts/m2-scaffolded-receipt.md docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md; then
  fail "a forbidden production claim appears in a Gate-2 protocol/report artifact"
else
  pass "no forbidden production claim in Gate-2 protocol/report artifacts"
fi

echo "== M2/M3 maturity from derived evidence =="
maturity="$(PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m gate2.cli maturity 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin)['maturity'])" 2>/dev/null)"
if [[ "$maturity" == "M3_SYNTHETIC_READY" ]]; then
  pass "derived maturity is M3_SYNTHETIC_READY"
else
  fail "derived maturity is ${maturity:-<none>}, expected M3_SYNTHETIC_READY"
fi

if [[ $failures -gt 0 ]]; then
  echo "Gate-2 verification failed with $failures failure(s)." >&2
  exit 1
fi
echo "Gate-2 verification complete"
```

`docs/gates/gate2/receipts/scope-receipt.md`:

```markdown
# Gate-2 scope receipt

Synthetic results produced by this scaffolding characterise the sealed synthetic fixture set and
its declared scaling law only. They are **not production outcomes** and do not generalise to the
real archive.

**No mechanism is adopted.** All nine mechanisms (persistence, cache, queue, scheduler,
retry/backoff, lease, vector persistence, Drive materialization, proxy lifecycle) remain marked
`adoption: false`. No reliability or scale deficit has been measured.

`M4_OUTCOME_GATED_READY is not claimed`, and cannot be claimed from synthetic evidence. It requires
an exact authorized real workload, a frozen upstream dependency set, and an executable
preregistered outcome protocol, none of which exists.

Parked dependencies (`DEP-1`, `DEP-2`, `DEP-3`, `DEP-4`, `DEP-5`, `DEP-6`, `DEP-7`, `DEP-9`,
`DEP-10`) are represented here only by synthetic fakes or `UPSTREAM_PARKED_*` markers and were
**not repaired**.

No protected or real media was read. No provider or cloud request was made. No model was downloaded
or changed. The shared contract was consumed and never modified.
```

`docs/gates/gate2/receipts/m2-scaffolded-receipt.md`:

```markdown
# Gate-2 M2_SCAFFOLDED receipt

**Design authority:** `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
**`APPROVED_DESIGN_BLOB_SHA`:** `0fee9ae94c1640e665edd98ac11305838fd099ec`
**Erratum commit:** `a546e65b76a990e6e40d3f67619a8fa2e63bc855`
**`SHARED_CONTRACT_BLOB`:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

| Criterion | Derived evidence key |
| --- | --- |
| `M2-1` | `preregistration_validates` |
| `M2-2` | `placeholder_rejected` |
| `M2-3` | `fault_protocol_repeatable` |
| `M2-4` | `frozen_surface_unchanged` (content digest, Git-independent) |
| `M2-5` | `verifier_fails_closed` |
| `M2-6` | `no_mechanism_dependency` |
| `M2-7` | `local_only_zero_egress` |
| `M2-8` | `branch_closure_recorded` |
| `M2-9` | `metaguard_reachable` |

Maturity is computed by `gate2.evidence.collect_evidence` plus
`gate2.verify.evaluate_bundle`; nothing in this receipt asserts a value the code does not derive.
```

`docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md`:

```markdown
# Gate-2 M3_SYNTHETIC_READY receipt

**Design authority blob:** `APPROVED_DESIGN_BLOB_SHA` = `0fee9ae94c1640e665edd98ac11305838fd099ec`
**Shared contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

| Criterion | Derived evidence key |
| --- | --- |
| `M3-1` | `two_runs_identical` |
| `M3-2` | `clean_negative_exercised` (a real run returns `BR-1`) |
| `M3-3` | `conservation_fail_closed` |
| `M3-4` | `class_discrimination_complete` (`C1`–`C7`, positive and false-suggestion) |
| `M3-5` | `dispositions_adoption_false` |
| `M3-6` | `bounds_numeric_non_placeholder` |
| `M3-7` | `scope_receipt_present` |
| `M3-8` | `no_forbidden_claim` |

**Distinction preserved:** this receipt records the **certified candidate** code revision that
produced the evidence. Any later documentation or bookkeeping commit has a different SHA and does
not claim that verification ran there.

**Maturity claim:** `M3_SYNTHETIC_READY` only. The reliability/scale deficit remains `NOT_OBSERVED`;
no mechanism is justified; `M4` is not claimed.
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate2.integration.test_evidence_and_cli -v`
Expected: PASS (16 tests).

- [ ] **Step 5: Run the broader regression and the two governing verifiers**

Run: `chmod +x scripts/verify-gate2.sh && bash scripts/verify-gate2.sh`
Expected: every line `PASS`, then `Gate-2 verification complete` (exit 0).

Run: `PYTHONPATH=src python3 -m unittest discover -s tests/gate2 -t . -v`
Expected: PASS (182 tests).

Run: `bash scripts/verify-workspace.sh 2>&1 | grep -c '^FAIL'`
Expected: `3` — the same three pre-existing environmental failures, no new failure.

- [ ] **Step 6: Commit**

```bash
git add src/gate2/verify.py src/gate2/evidence.py src/gate2/cli.py scripts/verify-gate2.sh docs/gates/gate2/receipts tests/gate2/integration/test_evidence_and_cli.py
git commit -m "feat(gate2): add derived evidence, verifier scans, CLI and M2/M3 receipts"
```

---

## Self-review

**1. Spec coverage — every approved requirement mapped to a task**

| Design / governing requirement | Task |
| --- | --- |
| Instruction §7-A measurement/preregistration contract, no placeholders pass | 2, 3, 4 |
| Instruction §7-B synthetic workload fixtures | 5 |
| Instruction §7-C attempt/job/projection test model | 6 |
| Instruction §7-D deterministic fault-injection harness | 7, 8 |
| Instruction §7-E measurement capture | 9 |
| Instruction §7-F evidence-to-mechanism decision engine, reachable `BR-1` | 10, 12 |
| Instruction §7-G falsification experiments `T1`–`T9` | 13 |
| Instruction §7-H `M2`/`M3` verifier, evidence-derived, fail-closed, no `M4` | 15, 16 |
| Instruction §7-I valid/invalid protocol fixtures | 4 |
| Instruction §7-J determinism / rebuildability (`N ≥ 2`) | 14 |
| Instruction §7-K documentation / receipts | 16 |
| §9.2 inputs `I1`–`I10` | 2, 4 |
| §9.3 preconditions `P1`–`P8` | 2, 4, 14 |
| §9.4 steps `S0`–`S9` | 14 |
| §9.5 dispositions `BR-1`–`BR-9` | 10 (`BR-4`…`BR-8`), 14 (`BR-1`, `BR-2`, `BR-3`, `BR-9`) |
| §9.7 deficit classes `C1`–`C7` | 10, 11 |
| §9.8 supersession discipline | 3 (`hypothesis_id`, `generation`, `supersedes`, `change_reason`) |
| §10.1 `T1`–`T9` oracles and design-faithful licences | 13 |
| §11.1 `M2-1`–`M2-9` | 15, 16 |
| §11.2 `M3-1`–`M3-8` | 15, 16 |
| §7 (design) restart/recovery predicates `R-1`–`R-6` | 6 |
| §16 scope-creep prohibitions | Scope section; enforced by Task 16's scans |
| `AR-2` Gate-2-local artifact surface + verifier widening | 1, 3, 9, 10 |
| `AR-4` experiment-local bounds only, labelled | 1, 10, 14 |
| `AR-5A` idempotency-key formula unchanged | 6 (documented in `LogicalJob.idempotency_key`) |
| `AR-6` no mechanism justified, ceiling `M3` | 10, 13, 15, 16 |
| `AR-1`/`AR-3`/`AR-5B` no Gate-0 repair | 1, 6, 16 (`verify-gate2.sh` Gate-0 surface check) |

**2. Placeholder scan.** No `TBD`, `implement later`, `add appropriate error handling`, `add tests`,
`similar to Task N`, or undefined symbol. Every code step carries complete code; every test step
carries the test; every command carries expected output. The literal strings `"TODO"`, `"tbd"`,
`"placeholder"` appear only as *rejection* inputs, which is intentional.

**3. Type consistency.** Each name is defined once and used with one signature: `WorkloadSpec`,
`SyntheticFixture`, `SyntheticStage`, `SyntheticJob`, `LogicalJob`, `Attempt`, `JobLedger`,
`rebuild_projection`, `recovery_predicates`, `detect_referential_divergence`, `FaultClass`,
`InjectionResult`, `inject`, `HARNESSED`, `NOT_YET_HARNESSED`, `UNREACHABLE_TODAY`,
`branch_closure_register`, `REPRESENTATIVE_PAYLOADS`, `Measurement`, `MeasurementSet`,
`NOT_OBSERVED`, `DeficitClass`, `Disposition`, `MECHANISMS`, `MECHANISM_BY_CLASS`, `decide`,
`DiscriminationCase`, `DISCRIMINATION_CASES`, `run_discrimination`, `MetaGuardResult`,
`check_clean_negative_reachable`, `FalsificationExperiment`, `EXPERIMENTS`, `run_experiment`,
`ExperimentOutcome`, `STEP_IDS`, `IDENTITY_SURFACES`, `NON_IDENTITY_OBSERVATIONS`,
`run_synthetic_protocol`, `M2_CRITERIA`, `M3_CRITERIA`, `CriterionResult`, `MaturityReport`,
`evaluate_maturity`, `MaturityError`, `M4`, `M2_EVIDENCE`, `M3_EVIDENCE`, `EVIDENCE_KEYS`,
`EvidenceBundle`, `evaluate_bundle`, `collect_evidence`, `gate0_surface_digest`, `sha256_file`,
`scan_lock_files`, `scan_egress_surface`, `scan_forbidden_claims`.

**4. Mechanism-discipline scan.** No task installs, deploys, adopts or recommends a mechanism.
`requirements/gate2.lock` declares no third-party dependency; `gate2.workload` rejects concurrency
above the ceiling; every disposition row is `adoption: false`; `gate2.experiments` emits only the
licences the design's own FAIL limbs grant (`T4` → digest-bound successor attempt, `T8` → "not
needed by Gate 2", `T3` → no mechanism, `T6` limb-conditional); Task 16 scans the lock files.

**5. Cross-gate scope scan.** No task edits `src/gate0`, `schemas/gate0`, `config/gate0`,
`tests/gate0` or `requirements/gate0.lock`. Task 16's verifier asserts the Gate-0 surface
aggregate digest mechanically.

**6. Maturity scan.** No task claims or implements `M4`. `evaluate_maturity` raises `MaturityError`
for `M4`, `MaturityReport.m4_ready` is hard-coded `False`, and Task 16 tests the CLI refusal.

**7. Authority scan.** Both frozen blobs and both content digests are bound in
`src/gate2/__init__.py`, `config/gate2/default.json`, `schemas/gate2/preregistration.json` (as
`enum`), and both receipts.

**8. Source/policy scan.** No task reads protected or real media, performs egress, calls a
provider, or downloads a model. `src/gate2` has one `subprocess` use, confined to a Task 16 test
that invokes its own CLI.

---

## Plan review

**Reviewer 1 — PLAN-COVERAGE (read-only)** verified every `M2`/`M3` criterion maps to executable
TDD work, re-derived the per-task test counts, and reported criterion-coverage, identifier and
actionability blockers.

**Reviewer 2 — PLAN-YAGNI (read-only, adversarial)** searched for speculative infrastructure,
hidden Gate-0 implementation, mechanism adoption and maturity creep, and judged the single
`scripts/verify-workspace.sh` widening.

Both reviewers returned `PLAN_BLOCKED` on the first revision of this plan. Their findings were
reproduced by the controller (including a mechanical run of the plan's own code, which failed with
6 failures and 12 errors), and this revision is the correction:

| Finding | Disposition in this revision |
| --- | --- |
| Fabricated `§7-A`–`§7-K` and `§9.9` citations | Corrected: the `A`–`K` list is attributed to the **governing instruction's** §7, not to the design; the numbering-gap reference is not used. `§7` here cites the design's restart/recovery predicates |
| `M2-6`, `M2-7`, `M3-8` had no executable work | Tasks 16's `verify-gate2.sh` implements the lock scan, the egress-surface scan and the forbidden-claim scan, and each derives its evidence key |
| Maturity obtainable by fiat (hard-coded all-`True` bundle) | Added `src/gate2/evidence.py`; every key is derived from a real check and `collect_evidence` fails closed |
| `M3-2` clean negative unreachable (`BR-9` emitted, `BR-1` asserted) | `run_synthetic_protocol` defaults to frozen Gate-2-local bindings so `P6` is met; `BR-1`, `BR-2`, `BR-3` and `BR-9` are each separately exercised |
| `M3-4` missing `C5`/`C6` positives and all false-suggestion cases | Added `src/gate2/discrimination.py` with a positive **and** a false-suggestion case for every class `C1`–`C7`, including the `errno=8` precedent |
| `InjectionResult` missing `fault_class` (7 errors) | `inject()` now passes `fault_class` explicitly; a module-level `assert` keeps the builder registry equal to `HARNESSED` |
| `_TYPES[["string","null"]]` raised `TypeError` | `gate2.schema.expected_types()` normalises a union to a tuple and validates any-match |
| Task 8 bucket oracle double-counted `(b)`/`(c)` | The three registers are now disjoint and complete; `NOT_YET_HARNESSED` classes have no builder and `inject` refuses them |
| `S0`–`S9`, `BR-3`, `BR-6` not exercised; `cmd_run` undefined | `run_synthetic_protocol` emits a record per step, Task 14 tests all ten steps and the four reachable branches, Task 10 tests `BR-4`–`BR-8`, and `cli.py` defines every subcommand it advertises |
| `T1`–`T9` emitted mechanism licences the design refuses | Licences are now design-faithful and limb-conditional; `T4` → `DIGEST_BOUND_SUCCESSOR_ATTEMPT`, `T8` → `NOT_NEEDED_BY_GATE2`, `T3` → `NO_MECHANISM_MAPPED`, `T6` → limb-conditional |
| Test-count arithmetic | Counts are stated per task and verified by running the complete plan code before commit |
| Five fixtures described only in prose | All six fixtures now carry their full JSON content |
| `M2-4` narrowed its own literal scope; verifier comment left false | `M2-4` now uses **content** digests (`SHARED_CONTRACT_SHA256`, `GATE0_SURFACE_AGGREGATE_SHA256`) so the check is exact and Git-independent; the verifier comment is updated and cites `AR-2` |
| Duplicated binding digests in five places | Consolidation is deliberately **not** done: `src/gate2/__init__.py` is the single Python authority and the config/schema copies are cross-checked by Task 1's test. Recorded as an accepted, tested duplication rather than removed |
| Phantom file-map entries; "four" vs "three" markers | File structure table lists every module including `branch_closure.py`, `discrimination.py`, `evidence.py`, `metaguard.py`, `runner.py`, `verify.py`; the marker count is stated as three |

This was plan review, **not** an architecture certification generation, and it did not consume the
bounded-convergence budget.

### Verified by execution

Every count stated above was **empirically confirmed** before commit. The complete set of code and
test blocks in this plan was extracted mechanically into a scratch tree outside the repository, the
`gate0` package and the two frozen-surface trees were copied in read-only, and the suite was run:

- `python3 -m unittest discover -s tests/gate2 -t .` → `Ran 182 tests ... OK`
- `bash scripts/verify-gate2.sh` → all seven checks `PASS`, then `Gate-2 verification complete`, exit `0`
- `python3 -m gate2.cli maturity` → `M3_SYNTHETIC_READY`, derived from `collect_evidence`

That extraction-and-run step found and fixed six defect classes the reviewers' first pass had also
flagged: a duplicate-keyword argument in two fixtures, the egress scanner matching its own pattern
string, `C3`'s establishing signals being written with negative polarity, an off-by-one in the
duplicate-work count, an `R-3` predicate that could not hold vacuously, and an M2-criterion
expectation written as though `M2-4` were an M3 criterion. No repository file was modified by that
verification; it ran entirely in a scratch directory.

---

## Execution prerequisites and handoff

Before executing this plan:

1. Confirm `APPROVED_DESIGN_BLOB_SHA` still resolves to `0fee9ae94c1640e665edd98ac11305838fd099ec`.
2. Confirm `SHARED_CONTRACT_BLOB` still resolves to `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
   and that `docs/architecture/CANONICAL_CONTRACTS.md` still hashes to
   `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa`.
3. Confirm `python3 --version` reports at or above 3.14.7 and that `python3 -m unittest -h` succeeds.
4. Record the execution baseline SHA in a Gate-2 execution receipt before touching code.

**This plan is not authorized to execute.** Execution requires separate explicit owner approval at
this plan's exact commit/blob identity.
