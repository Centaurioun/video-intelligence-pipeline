"""Task-9 integration tests: the independent Gate-2 evidence-bundle verifier.

The twelve blueprint node ids are implemented verbatim, plus one structural drift
guard.  Every mutation node materializes ONE valid bundle with the REAL producer
(``gate2.artifacts.write_bundle``) and applies exactly ONE mutation, so a failure is
attributable to the mutation rather than to a broken fixture.  This test module may
import producers; ``src/gate2/verify.py`` may not, and the independence node proves it.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import threading

import pytest

from gate0.canonical_json import canonical_bytes, canonical_jsonl_bytes
from gate0.identity import digest_bytes, opaque_id
from gate2 import artifacts as artifacts_module
from gate2 import contracts as contracts_module
from gate2 import decision as decision_module
from gate2 import verify as verify_module
from gate2.artifacts import BundleSource, write_bundle
from gate2.contracts import (
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    DecisionResult,
    Disposition,
    EvidenceClass,
    MetricObservation,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    VerificationReport,
)
from gate2.decision import derive_disposition
from gate2.measurement import AccountingError, reconcile_attempts
from gate2.preregistration import seal_preregistration
from gate2.workload import WorkloadSpec, build_workload, workload_document

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SRC = REPOSITORY_ROOT / "src"
SCHEMAS = REPOSITORY_ROOT / "schemas" / "gate2"
EXPERIMENTS = REPOSITORY_ROOT / "experiments"
VERIFY_SOURCE = SRC / "gate2" / "verify.py"

GOVERNED_TYPES = ("preregistration", "workload", "attempts", "observations",
                  "fault_recovery", "decision", "bundle")
FIXTURE_DIGEST = "2" * 64
ASSERTION_FIXTURE_DIGEST = "3" * 64
NON_OUTCOME = ("PRECONDITION_UNMET", "INVALID_PROTOCOL", "INSUFFICIENT_EVIDENCE")
BASE_BOUNDS = (
    ("source_count", 1, 4), ("fixture_bytes", 0, 256), ("source_revision", 0, 4),
    ("source_order", 0, 3), ("sampling_interval_ms", 1, 100), ("sample_count", 0, 8),
    ("vector_dimension", 1, 8), ("committed_rows", 0, 8), ("committed_bytes", 0, 4096),
    ("active_proportion_pct", 0, 100), ("query_count", 1, 4), ("top_k", 1, 4),
    ("tie_count", 0, 4), ("fault_repetitions", 1, 3), ("observation_repetitions", 1, 3),
)
_UNSET = object()


@pytest.fixture(autouse=True)
def _stable_execution_identity(monkeypatch):
    """The documented preregistration identity seam (tests/gate2/unit/test_preregistration.py)."""
    monkeypatch.setattr(
        "gate2.preregistration.resolve_execution_identity",
        lambda: ("a" * 40, "1" * 64),
    )


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
def _host_runtime_identity():
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


def _policy_refs():
    return {name: {"decision": "ALLOW", "decision_id": f"policy-{name}"} for name in GOVERNED_TYPES}


def _latency_metric(required=True):
    return {
        "metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
        "aggregation": "raw", "required": required, "denominator": "all-attempts",
        "exclusions": [],
    }


def _assertion_metric():
    return {
        "metric_id": "classification", "unit": "class", "derivation": "editorial-register",
        "aggregation": "raw", "required": False, "denominator": "all-attempts",
        "exclusions": [],
    }


def _mechanism_a():
    return {
        "mechanism_id": "mechanism-a", "cause_id": "cause-a", "addresses_metric_id": "query_latency",
        "description": "short vector append truncates the committed generation",
    }


def _preregistration_payload(*, expected_attempt_ids=("attempt-1", "attempt-2", "attempt-3"),
                             fresh=None, permitted=True, mechanisms=_UNSET, confirmation_required=False,
                             fault_point="none", metrics=None, threshold=None):
    attempt_ids = list(expected_attempt_ids)
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-bundle-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "1" * 64,
        "root_c_commit": "ba4e0f84d957c048fd77f6b48e32506fd5975b73",
        "workload_generator": "gate2.synthetic.rootc",
        "workload_version": "1.0",
        "seed": 7,
        "scenario": "unchanged_reindex",
        "fixture_digests": {"fixture-1": FIXTURE_DIGEST, "fixture-2": ASSERTION_FIXTURE_DIGEST},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": attempt_ids,
        "fresh_process_requirements": fresh if fresh is not None else {a: True for a in attempt_ids},
        "fault_point": fault_point,
        "fault_schedule": "declared-once",
        "fault_injection_confirmation": {
            "required": confirmation_required, "method": "declared-injection-evidence",
        },
        "metrics": metrics if metrics is not None else [_latency_metric()],
        "threshold": threshold or {"metric_id": "query_latency", "operator": "lte", "value": 100},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": _host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": _policy_refs(),
        "scope": "synthetic_local",
        "allowed_exclusions": [],
        "candidate_mechanisms": [_mechanism_a()] if mechanisms is _UNSET else mechanisms,
        "blocked_pre_attempt_state": {
            "permitted": permitted,
            "reason": "the frozen protocol permits a blocked pre-attempt state",
        },
    }


def _sealed(payload=None):
    return seal_preregistration(payload if payload is not None else _preregistration_payload())


def _workload_payload():
    spec = WorkloadSpec(
        workload_id="wl-bundle-1", generator="gate2.synthetic.rootc", generator_version="1.0",
        seed=7, scenario="unchanged_reindex", dimension_bounds=BASE_BOUNDS,
    )
    return workload_document(build_workload(spec))


def _attempt(attempt_id, *, terminal_state=AttemptTerminalState.COMPLETED,
             validity=ProtocolValidity.VALID, run_id="run-1", process_id=None):
    return AttemptRecord(
        run_id=run_id, attempt_id=attempt_id, process_id=process_id or f"proc-{attempt_id}",
        terminal_state=terminal_state, validity=validity,
    )


def _latency_observation(attempt_id, value=42, *, run_id="run-1", source_digest=FIXTURE_DIGEST,
                         availability=Availability.OBSERVED, reason=None, metric_id="query_latency",
                         unit="ms", derivation="monotonic-clock"):
    return MetricObservation(
        metric_id=metric_id, unit=unit, value=value, derivation=derivation,
        source_digest=source_digest, run_id=run_id, attempt_id=attempt_id, evidence_class=None,
        availability=availability, reason=reason,
    )


def _assertion_observation(attempt_id, *, run_id="run-1", evidence_class=EvidenceClass.MEASURED,
                           input_refs=("preregistration_ref",),
                           source_digest=ASSERTION_FIXTURE_DIGEST):
    return MetricObservation(
        metric_id="classification", unit="class", value=1.0, derivation="editorial-register",
        source_digest=source_digest, run_id=run_id, attempt_id=attempt_id,
        evidence_class=evidence_class, is_assertion=True, subject_id="subject-1",
        predicate="is_relevant", value_type="boolean", producer="analyst",
        producer_ref="analyst-1", input_refs=tuple(input_refs), input_coverage="full",
        uncertainty="none", assertion_status="asserted",
    )


def _recovery(attempt_id, *, run_id="run-1", predicate_results=(("cause-a", True),),
              injection_confirmed=True, harness_failed=False, observed_fault_point="none",
              availability=Availability.OBSERVED):
    return RecoveryAssessment(
        assessment_id=f"assessment-{attempt_id}", run_id=run_id, attempt_id=attempt_id,
        predicate_results=tuple(predicate_results), invariant_preserved=True,
        availability=availability, observed_fault_point=observed_fault_point,
        injection_confirmed=injection_confirmed, harness_failed=harness_failed, reason=None,
    )


def _source(*, preregistration=None, attempts=_UNSET, observations=_UNSET, recovery=(), decision=None,
            run_id="run-1"):
    sealed = preregistration if preregistration is not None else _sealed(_preregistration_payload())
    if attempts is _UNSET:
        attempts = tuple(_attempt(f"attempt-{index}") for index in (1, 2, 3))
    if observations is _UNSET:
        observations = tuple(_latency_observation(f"attempt-{index}", value)
                             for index, value in ((1, 42), (2, 44), (3, 52)))
    attempts, observations, recovery = tuple(attempts), tuple(observations), tuple(recovery)
    if decision is None:
        accounting = reconcile_attempts(sealed, attempts, observations).accounting
        decision = derive_disposition(sealed, accounting, recovery)
    return BundleSource(
        bundle_id="bundle-1", preregistration_id=sealed.payload["preregistration_id"],
        run_id=run_id, attempt_records=attempts, metric_observations=observations,
        artifact_refs=(), scope=Scope.SYNTHETIC_LOCAL, preregistration=sealed,
        workload=_workload_payload(), faults=(), recovery=recovery, decision=decision,
        producer_id="gate2-producer", producer_version="1.0", payloads=None,
    )


def _publish(tmp_path, label, **kwargs):
    root = Path(tmp_path) / label
    write_bundle(_source(**kwargs), root)
    return root


def _crossed_case(tmp_path, label, **overrides):
    """Three independent attempts that all CROSS the preregistered boundary."""
    kwargs = dict(
        attempts=tuple(_attempt(f"attempt-{index}") for index in (1, 2, 3)),
        observations=tuple(_latency_observation(f"attempt-{index}", value)
                           for index, value in ((1, 120), (2, 131), (3, 145))),
        recovery=tuple(_recovery(f"attempt-{index}") for index in (1, 2, 3)),
    )
    kwargs.update(overrides)
    return _publish(tmp_path, label, **kwargs)


def _assertion_case(tmp_path, label, **overrides):
    """A valid bundle carrying one canonical assertion observation row."""
    sealed = _sealed(_preregistration_payload(metrics=[_latency_metric(), _assertion_metric()]))
    kwargs = dict(
        preregistration=sealed,
        observations=tuple(_latency_observation(f"attempt-{index}", value)
                           for index, value in ((1, 42), (2, 44), (3, 52)))
        + (_assertion_observation("attempt-1"),),
    )
    kwargs.update(overrides)
    return _publish(tmp_path, label, **kwargs)


def _blocked_case(tmp_path, label="blocked", **overrides):
    decision = DecisionResult(
        validity=ProtocolValidity.VALID, disposition=Disposition.INSUFFICIENT_EVIDENCE,
        eligible_candidate_id=None, reasons=("INSUFFICIENT_REPETITIONS:0",),
        supporting_attempt_ids=(), rule_version="gate2-decision-v1",
    )
    kwargs = dict(preregistration=_sealed(_preregistration_payload()), attempts=(),
                  observations=(), decision=decision)
    kwargs.update(overrides)
    return _publish(tmp_path, label, **kwargs)


# --------------------------------------------------------------------------- #
# Bundle mutation helpers (each mutation keeps the directory hash-consistent
# wherever the node needs the digest shortcut removed)
# --------------------------------------------------------------------------- #
def _manifest(root):
    return json.loads((Path(root) / "bundle.json").read_bytes())


def _write_manifest(root, record):
    (Path(root) / "bundle.json").write_bytes(canonical_bytes(record))


def _entry(record, name):
    return next(item for item in record["artifacts"] if item["path"] == name)


def _payload(root, name):
    return json.loads((Path(root) / name).read_bytes())


def _rows(root, name):
    raw = (Path(root) / name).read_bytes()
    return [] if raw == b"" else [json.loads(line) for line in raw.decode("utf-8").splitlines()]


def _write_payload(root, name, value):
    """Rewrite one payload canonically and re-seal its manifest entry."""
    if name.endswith(".jsonl"):
        value = sorted(value, key=lambda row: row["record_id"])
        raw, count = canonical_jsonl_bytes(value), len(value)
    else:
        raw, count = canonical_bytes(value), 1
    (Path(root) / name).write_bytes(raw)
    record = _manifest(root)
    entry = _entry(record, name)
    entry["digest"], entry["byte_count"], entry["record_count"] = digest_bytes(raw), len(raw), count
    _write_manifest(root, record)


def _write_raw(root, name, raw, record_count):
    (Path(root) / name).write_bytes(raw)
    record = _manifest(root)
    entry = _entry(record, name)
    entry["digest"], entry["byte_count"], entry["record_count"] = digest_bytes(raw), len(raw), record_count
    _write_manifest(root, record)


@pytest.mark.parametrize("field,value", [
    ("sources", []), ("generator", ""), ("dimension_bounds", {}),
    ("scenario", "INVENTED_SCENARIO"), ("identity_digest", "0" * 64),
    ("workload_digest", "0" * 64),
], ids=("empty-sources", "empty-generator", "empty-dimensions", "unknown-scenario",
       "forged-identity-digest", "forged-workload-digest"))
def test_verifier_rejects_redigested_semantically_invalid_workload(tmp_path, field, value):
    """The original Root-O bypass: coherent bytes and manifest, invalid workload."""
    root = _publish(tmp_path, "root-o-workload-bypass")
    workload = _payload(root, "workload.json")
    # The sources case retains valid workload digests because sources are outside
    # the legacy digest recipe. Every case reseals the member and manifest digests.
    workload[field] = value
    _write_payload(root, "workload.json", workload)

    report = verify_module.verify_bundle(root)

    assert report.valid is False, (report.valid, report.failures)


@pytest.mark.parametrize("mutate", [
    lambda workload: workload.update(vectors=[]),
    lambda workload: workload.update(queries=[]),
    lambda workload: workload["sources"][0].update(scope="archive"),
    lambda workload: workload["observations"].update(method="invented"),
    lambda workload: workload.update(seed=True),
], ids=("empty-vectors", "empty-queries", "source-enum", "observation-enum", "boolean-seed"))
def test_verifier_rejects_schema_invalid_redigested_workload(tmp_path, mutate):
    root = _publish(tmp_path, "schema-invalid-workload")
    workload = _payload(root, "workload.json")
    mutate(workload)
    _write_payload(root, "workload.json", workload)

    report = verify_module.verify_bundle(root)

    assert report.valid is False, (report.valid, report.failures)


def test_verifier_binds_workload_to_sealed_preregistration(tmp_path):
    root = _publish(tmp_path, "workload-preregistration-drift")
    workload = workload_document(build_workload(WorkloadSpec(
        workload_id="wl-bundle-1", generator="gate2.synthetic.rootc", generator_version="1.0",
        seed=7, scenario="failed_write", dimension_bounds=BASE_BOUNDS,
    )))
    _write_payload(root, "workload.json", workload)

    report = verify_module.verify_bundle(root)

    assert report.valid is False
    assert any("IDENTITY_DRIFT" in failure for failure in report.failures)


def _reseal_all(root):
    """Recompute EVERY manifest digest/size/count from disk (removes the digest shortcut)."""
    record = _manifest(root)
    for entry in record["artifacts"]:
        raw = (Path(root) / entry["path"]).read_bytes()
        entry["digest"], entry["byte_count"] = digest_bytes(raw), len(raw)
        entry["record_count"] = (0 if raw == b"" else len(raw.decode("utf-8").splitlines())) \
            if entry["media_type"] == "application/x-ndjson" else 1
    _write_manifest(root, record)


def _assert_hash_consistent(root):
    """Premise of every semantic-tamper param: no digest is left to catch the attack."""
    record = _manifest(root)
    for entry in record["artifacts"]:
        raw = (Path(root) / entry["path"]).read_bytes()
        assert entry["digest"] == digest_bytes(raw), entry["path"]
        assert entry["byte_count"] == len(raw), entry["path"]


def _codes(report):
    return {failure.split(":", 1)[0] for failure in report.failures}


def _assert_refused(root, *codes):
    report = verify_module.verify_bundle(Path(root))
    assert report.valid is False, f"{Path(root).name}: expected refusal, got {report.failures}"
    assert report.failures, f"{Path(root).name}: a refusal must carry failures"
    present = _codes(report)
    for code in codes:
        assert code in present, f"{Path(root).name}: expected {code}, got {sorted(present)}"
    return report


def _assert_accepted(root, **expected):
    report = verify_module.verify_bundle(Path(root))
    assert report.valid is True, f"{Path(root).name}: expected acceptance, got {report.failures}"
    assert report.failures == ()
    assert report.protocol_validity is ProtocolValidity.VALID
    for name, value in expected.items():
        assert getattr(report, name) == value, f"{Path(root).name}: {name}={getattr(report, name)!r}"
    return report


def _tree_state(root):
    return {path.name: (digest_bytes(path.read_bytes()), path.stat().st_mtime_ns)
            for path in sorted(Path(root).iterdir())}


def _assert_exact_members(root):
    assert sorted(path.name for path in Path(root).iterdir()) == \
        sorted(artifacts_module.EXPECTED_BUNDLE_PATHS)


def _sentinel_row(reason="no preregistered attempt began", *, run_id="run-1", attempt_id=None,
                  record_id="run_sentinel", status="NOT_STARTED"):
    return {"record_id": record_id, "record_kind": "RUN", "run_id": run_id, "status": status,
            "attempt_id": attempt_id, "reason": reason}


def _extra_recovery_row(attempt_id, *, observed_fault_point="commit_boundary", run_id="run-1",
                        assessment_id="assessment-extra", injection_confirmed=True):
    return {
        "record_id": opaque_id("recovery", [run_id, attempt_id, assessment_id]),
        "record_kind": "RECOVERY_ASSESSMENT", "assessment_id": assessment_id, "run_id": run_id,
        "attempt_id": attempt_id,
        "predicate_results": [{"name": "cause-a", "result": True}],
        "invariant_preserved": True, "availability": "OBSERVED",
        "observed_fault_point": observed_fault_point,
        "injection_confirmed": injection_confirmed, "harness_failed": False, "reason": None,
    }


# =========================================================================== #
# Node 1 - positive control
# =========================================================================== #
def test_verifier_accepts_valid_closed_bundle(tmp_path):
    """POSITIVE CONTROL: a real producer bundle verifies from bytes, twice, relocated."""
    root = _publish(tmp_path, "valid")
    _assert_exact_members(root)
    first = _assert_accepted(
        root, recomputed_disposition=Disposition.NO_DEFICIT_OBSERVED, eligible_candidate_id=None)
    # the report is returned, never persisted into the bundle
    _assert_exact_members(root)
    second = verify_module.verify_bundle(root)
    assert first == second
    # byte-identical copy at a different absolute path -> identical report
    relocated = tmp_path / "relocated"
    shutil.copytree(root, relocated)
    assert verify_module.verify_bundle(relocated) == first
    # the derived bundle digest is recomputed independently and agrees with the producer
    assert verify_module.verified_bundle_digest(root) == artifacts_module.derive_bundle_digest(root)

    # eligible terminal: three independent crossed attempts, one declared mechanism
    eligible = _crossed_case(tmp_path, "eligible")
    report = _assert_accepted(eligible, recomputed_disposition=Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
                              eligible_candidate_id="mechanism-a")
    assert report.protocol_validity is ProtocolValidity.VALID

    # blocked pre-attempt publication: exactly one RUN sentinel, no attempt fabricated
    blocked = _blocked_case(tmp_path, "blocked")
    _assert_accepted(blocked, recomputed_disposition=Disposition.INSUFFICIENT_EVIDENCE,
                     eligible_candidate_id=None)
    assert [row["record_kind"] for row in _rows(blocked, "attempts.jsonl")] == ["RUN"]
    assert verify_module.verify_bundle(blocked).valid is True


# =========================================================================== #
# Node 2 - forged validity with raw attempt evidence
# =========================================================================== #
def test_verifier_rejects_forged_validity_with_raw_attempts(tmp_path):
    """A claimed VALID/INVALID must be the verifier's own recomputation, not a field."""

    def drop_required_cell(root):
        _write_payload(root, "observations.jsonl",
                       [row for row in _rows(root, "observations.jsonl")
                        if row["attempt_id"] != "attempt-1"])

    def foreign_source_digest(root):
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-2":
                row["source_digest"] = "9" * 64
        _write_payload(root, "observations.jsonl", rows)

    def duplicate_process_identity(root):
        rows = _rows(root, "attempts.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-2":
                row["process_id"] = "proc-attempt-1"
        _write_payload(root, "attempts.jsonl", rows)

    def wrong_fault_point(root):
        rows = _rows(root, "fault_recovery.jsonl")
        rows.append(_extra_recovery_row("attempt-1"))
        _write_payload(root, "fault_recovery.jsonl", rows)

    def claimed_invalid_but_consistent(root):
        rows = _rows(root, "attempts.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-1":
                row["validity"] = "INVALID"
        _write_payload(root, "attempts.jsonl", rows)
        decision = _payload(root, "decision.json")
        decision["validity"] = "INVALID"
        _write_payload(root, "decision.json", decision)

    cases = (
        ("attempt claims VALID with no required observation cell",
         drop_required_cell, ("CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",)),
        ("attempt claims VALID with a foreign fixture digest",
         foreign_source_digest, ("CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION", "FIXTURE_DIGEST_NOT_PREREGISTERED")),
        ("attempt claims VALID while a fresh-process identity is shared",
         duplicate_process_identity, ("CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",)),
        ("attempt claims VALID while the observed fault point is not preregistered",
         wrong_fault_point, ("INVALID_WRONG_FAULT_POINT", "CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION")),
        ("REVERSE: validity INVALID while every raw cell is consistent",
         claimed_invalid_but_consistent, ("CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",)),
    )
    for index, (label, mutate, codes) in enumerate(cases):
        root = _publish(tmp_path, f"forged-validity-{index}")
        mutate(root)
        report = _assert_refused(root, *codes)
        assert report.recomputed_disposition is not None, label
    # the unmutated fixture still verifies
    _assert_accepted(_publish(tmp_path, "forged-validity-control"))


# =========================================================================== #
# Node 3 - forged decision and disposition
# =========================================================================== #
def test_verifier_rejects_forged_decision_and_disposition(tmp_path):
    """The disposition is recomputed through the reducer precedence; claims never win."""

    def forge_disposition(root, **fields):
        decision = _payload(root, "decision.json")
        decision.update(fields)
        _write_payload(root, "decision.json", decision)

    def missing_required_cell_then_claim_clean(root):
        _write_payload(root, "observations.jsonl",
                       [row for row in _rows(root, "observations.jsonl")
                        if row["attempt_id"] != "attempt-1"])
        forge_disposition(root, disposition="NO_DEFICIT_OBSERVED")

    def single_attempt_claims_deficit(root):
        forge_disposition(root, disposition="DEFICIT_REPRODUCED",
                          reasons=["OUTCOME_DEFICIT_REPRODUCED"],
                          supporting_attempt_ids=["attempt-1"], validity="VALID")

    def non_independent_claims_deficit(root):
        forge_disposition(root, disposition="DEFICIT_REPRODUCED",
                          reasons=["OUTCOME_DEFICIT_REPRODUCED"],
                          supporting_attempt_ids=["attempt-1", "attempt-2", "attempt-3"],
                          validity="VALID")

    def mixed_direction_claims_deficit(root):
        values = {"attempt-1": 42, "attempt-2": 120, "attempt-3": 52}
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            row["value"] = values[row["attempt_id"]]
        _write_payload(root, "observations.jsonl", rows)
        forge_disposition(root, disposition="DEFICIT_REPRODUCED",
                          reasons=["OUTCOME_DEFICIT_REPRODUCED"],
                          supporting_attempt_ids=["attempt-1", "attempt-2", "attempt-3"],
                          validity="VALID")

    def eligible_id_without_eligible_disposition(root):
        forge_disposition(root, eligible_candidate_id="mechanism-a")

    def undeclared_candidate(root):
        forge_disposition(root, disposition="ELIGIBLE_FOR_LATER_EVALUATION",
                          eligible_candidate_id="mechanism-z",
                          reasons=["ELIGIBLE_CANDIDATE_SUPPORTED"],
                          supporting_attempt_ids=["attempt-1", "attempt-2", "attempt-3"])

    def dangling_supporting_attempt(root):
        forge_disposition(root, supporting_attempt_ids=["attempt-1", "attempt-2", "attempt-9"])

    def free_text_reason(root):
        forge_disposition(root, reasons=["the production run looked totally fine to me"])

    def unknown_reason_code(root):
        forge_disposition(root, reasons=["TOTALLY_UNKNOWN_CODE"])

    def validity_contradicts_recomputation(root):
        forge_disposition(root, validity="INVALID")

    def adoption_disposition(root):
        forge_disposition(root, disposition="ADOPTED")

    # a single-attempt preregistration for the repetition floor param
    single_preregistration = _sealed(_preregistration_payload(expected_attempt_ids=("attempt-1",)))

    cases = (
        ("disposition clean-negative while a required cell is absent",
         "default", missing_required_cell_then_claim_clean, ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("disposition deficit with a single attempt",
         "single", single_attempt_claims_deficit, ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("disposition deficit with a non-independent decisive set",
         "non-independent", non_independent_claims_deficit, ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("disposition deficit with mixed boundary directions",
         "default", mixed_direction_claims_deficit, ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("eligible candidate id with a non-eligible disposition",
         "default", eligible_id_without_eligible_disposition, ("DECISION_RECORD_INVALID",)),
        ("eligible candidate id absent from the declared mechanism map",
         "eligible", undeclared_candidate, ("ELIGIBLE_CANDIDATE_MISMATCH",)),
        ("supporting attempt id that is not in the bundle",
         "default", dangling_supporting_attempt, ("DANGLING_REFERENCE",)),
        ("free-text reason instead of a closed reason code",
         "default", free_text_reason, ("REASON_GRAMMAR_VIOLATION",)),
        ("reason beginning with a non-closed code",
         "default", unknown_reason_code, ("UNKNOWN_REASON_CODE",)),
        ("claimed validity contradicting the recomputation",
         "default", validity_contradicts_recomputation, ("CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION",)),
        ("adoption disposition outside the closed eight-value set",
         "default", adoption_disposition, ("DECISION_RECORD_INVALID",)),
    )
    for index, (label, kind, mutate, codes) in enumerate(cases):
        if kind == "single":
            root = _publish(tmp_path, f"forged-decision-{index}",
                            preregistration=single_preregistration, attempts=(_attempt("attempt-1"),),
                            observations=(_latency_observation("attempt-1", 42),))
        elif kind == "non-independent":
            root = _publish(
                tmp_path, f"forged-decision-{index}",
                preregistration=_sealed(_preregistration_payload(
                    fresh={"attempt-1": True, "attempt-2": False, "attempt-3": False})),
                observations=tuple(_latency_observation(f"attempt-{i}", v)
                                   for i, v in ((1, 120), (2, 131), (3, 145))),
                recovery=tuple(_recovery(f"attempt-{i}") for i in (1, 2, 3)))
        elif kind == "eligible":
            root = _crossed_case(tmp_path, f"forged-decision-{index}")
        else:
            root = _publish(tmp_path, f"forged-decision-{index}")
        mutate(root)
        report = _assert_refused(root, *codes)
        assert report.recomputed_disposition is None or isinstance(
            report.recomputed_disposition, Disposition), label
    _assert_accepted(_publish(tmp_path, "forged-decision-control"))


# =========================================================================== #
# Node 4 - digest, reference and closure tampering
# =========================================================================== #
def test_verifier_rejects_digest_reference_and_closure_tampering(tmp_path):
    """Digests, declared sizes/counts, refs and byte-level canonicality are recomputed."""

    def stale_digest(root):
        raw = (root / "workload.json").read_bytes()
        (root / "workload.json").write_bytes(raw + b" ")

    def zero_digest(root):
        record = _manifest(root)
        _entry(record, "decision.json")["digest"] = "0" * 64
        _write_manifest(root, record)

    def swapped_digests(root):
        record = _manifest(root)
        first, second = _entry(record, "observations.jsonl"), _entry(record, "attempts.jsonl")
        first["digest"], second["digest"] = second["digest"], first["digest"]
        _write_manifest(root, record)

    def dangling_assertion_input_ref(root):
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            if row["is_assertion"]:
                row["input_refs"] = ["bogus_ref"]
        _write_payload(root, "observations.jsonl", rows)

    def wrong_byte_count(root):
        record = _manifest(root)
        entry = _entry(record, "preregistration.json")
        entry["byte_count"] = entry["byte_count"] + 1
        _write_manifest(root, record)

    def wrong_record_count(root):
        record = _manifest(root)
        _entry(record, "observations.jsonl")["record_count"] = 2
        _write_manifest(root, record)

    def duplicate_attempt_id(root):
        rows = _rows(root, "attempts.jsonl")
        rows.append(dict(rows[0]))
        # written by hand: canonical_jsonl refuses duplicate record_ids by construction
        raw = b"".join(canonical_bytes(row) + b"\n" for row in rows)
        _write_raw(root, "attempts.jsonl", raw, len(rows))

    def non_canonical_but_hash_consistent(root):
        value = _payload(root, "workload.json")
        raw = json.dumps(value, indent=2, sort_keys=True).encode("utf-8")  # semantically equal
        _write_raw(root, "workload.json", raw, 1)

    cases = (
        ("payload bytes changed without updating the manifest digest",
         None, stale_digest, ("DIGEST_MISMATCH",)),
        ("manifest digest replaced with zeros", None, zero_digest, ("DIGEST_MISMATCH",)),
        ("two payload digests swapped", None, swapped_digests, ("DIGEST_MISMATCH",)),
        ("assertion input ref absent from the manifest input refs",
         "assertion", dangling_assertion_input_ref, ("DANGLING_REFERENCE",)),
        ("declared byte_count disagrees with the file", None, wrong_byte_count, ("BYTE_COUNT_MISMATCH",)),
        ("declared record_count disagrees with the rows", None, wrong_record_count,
         ("RECORD_COUNT_MISMATCH",)),
        ("duplicate row identity (duplicate attempt id)",
         None, duplicate_attempt_id, ("NON_CANONICAL_BYTES",)),
        ("non-canonical bytes with a correctly re-sealed digest",
         None, non_canonical_but_hash_consistent, ("NON_CANONICAL_BYTES",)),
    )
    for index, (label, kind, mutate, codes) in enumerate(cases):
        root = _assertion_case(tmp_path, f"closure-{index}") if kind == "assertion" \
            else _publish(tmp_path, f"closure-{index}")
        mutate(root)
        _assert_refused(root, *codes)
    _assert_accepted(_publish(tmp_path, "closure-control"))


# =========================================================================== #
# Node 5 - manifest rewrite cannot prune or add artifacts
# =========================================================================== #
def test_manifest_rewrite_cannot_prune_or_add_artifacts(tmp_path):
    """A self-consistent manifest cannot widen or narrow the independent allowlist."""

    def prune_artifact(root):
        (root / "observations.jsonl").unlink()
        record = _manifest(root)
        record["artifacts"] = [e for e in record["artifacts"] if e["path"] != "observations.jsonl"]
        _write_manifest(root, record)

    def add_artifact(root):
        extra = canonical_bytes({"record_id": "extra-1", "record_kind": "EXTRA"})
        (root / "extra.json").write_bytes(extra)
        record = _manifest(root)
        record["artifacts"].append({
            "path": "extra.json", "artifact_type": "observations",
            "schema_version": "gate2.measurement.v1", "media_type": "application/x-ndjson",
            "digest": digest_bytes(extra), "byte_count": len(extra), "record_count": 1,
        })
        _write_manifest(root, record)

    def rename_artifact(root):
        (root / "observations.jsonl").rename(root / "evidence.jsonl")
        record = _manifest(root)
        _entry(record, "observations.jsonl")["path"] = "evidence.jsonl"
        _write_manifest(root, record)

    def unreference_only(root):
        record = _manifest(root)
        record["artifacts"] = [e for e in record["artifacts"] if e["path"] != "observations.jsonl"]
        _write_manifest(root, record)

    def duplicate_reference(root):
        record = _manifest(root)
        record["artifacts"].append(dict(_entry(record, "observations.jsonl")))
        _write_manifest(root, record)

    def absolute_reference(root):
        record = _manifest(root)
        _entry(record, "observations.jsonl")["path"] = "/tmp/observations.jsonl"
        _write_manifest(root, record)

    def dot_segment_reference(root):
        record = _manifest(root)
        _entry(record, "observations.jsonl")["path"] = "../observations.jsonl"
        _write_manifest(root, record)

    cases = (
        ("pruned artifact and its reference", prune_artifact, ("MISSING_ARTIFACT",)),
        ("added artifact and a correct reference", add_artifact, ("UNEXPECTED_ARTIFACT",)),
        ("renamed artifact path", rename_artifact, ("UNEXPECTED_PATH", "MISSING_ARTIFACT")),
        ("reference dropped while the file remains", unreference_only, ("UNREFERENCED_ARTIFACT",)),
        ("duplicate reference for one path", duplicate_reference, ("DUPLICATE_REF",)),
        ("absolute manifest path", absolute_reference, ("ABSOLUTE_PATH",)),
        ("manifest path with a dot segment", dot_segment_reference, ("PATH_ESCAPE",)),
    )
    for index, (label, mutate, codes) in enumerate(cases):
        root = _publish(tmp_path, f"prune-add-{index}")
        mutate(root)
        _assert_refused(root, *codes)
    _assert_accepted(_publish(tmp_path, "prune-add-control"))


# =========================================================================== #
# Node 6 - schema downgrade / artifact-supplied schema path
# =========================================================================== #
def test_verifier_rejects_schema_downgrade_or_untrusted_schema_path(tmp_path):
    """Schema dispatch is a verifier-internal allowlist; no artifact names a schema."""

    def downgraded_version(root):
        record = _manifest(root)
        _entry(record, "attempts.jsonl")["schema_version"] = "gate2.measurement.v0"
        _write_manifest(root, record)

    def wrong_family_version(root):
        record = _manifest(root)
        _entry(record, "decision.json")["schema_version"] = "gate2.workload.v1"
        _write_manifest(root, record)

    def bare_numeric_version(root):
        record = _manifest(root)
        _entry(record, "workload.json")["schema_version"] = 1
        _write_manifest(root, record)

    def missing_version(root):
        record = _manifest(root)
        del _entry(record, "workload.json")["schema_version"]
        _write_manifest(root, record)

    def payload_version_downgrade(root):
        decision = _payload(root, "decision.json")
        decision["schema_version"] = "2.0"
        _write_payload(root, "decision.json", decision)

    def artifact_supplied_schema_path(root):
        # the attacker's schema is INVALID JSON: opening it would raise, not refuse
        (root.parent / "loose.json").write_bytes(b"{")
        decision = _payload(root, "decision.json")
        decision["schema_path"] = str(root.parent / "loose.json")
        _write_payload(root, "decision.json", decision)

    def unknown_discriminator(root):
        rows = _rows(root, "attempts.jsonl")
        rows[0]["record_kind"] = "RUN_V2"
        _write_payload(root, "attempts.jsonl", rows)

    def invalid_terminal_state(root):
        rows = _rows(root, "attempts.jsonl")
        rows[0]["terminal_state"] = "SUCCEEDED"
        _write_payload(root, "attempts.jsonl", rows)

    def payload_additional_property(root):
        decision = _payload(root, "decision.json")
        decision["extra_key"] = "x"
        _write_payload(root, "decision.json", decision)

    def manifest_additional_property(root):
        record = _manifest(root)
        record["verified_at"] = "now"
        _write_manifest(root, record)

    def artifact_type_mismatch(root):
        record = _manifest(root)
        _entry(record, "attempts.jsonl")["artifact_type"] = "decision"
        _write_manifest(root, record)

    def media_type_mismatch(root):
        record = _manifest(root)
        _entry(record, "attempts.jsonl")["media_type"] = "application/json"
        _write_manifest(root, record)

    cases = (
        ("manifest schema version downgraded", downgraded_version, ("SCHEMA_VERSION_UNTRUSTED",)),
        ("manifest schema version of another family", wrong_family_version,
         ("SCHEMA_VERSION_DISAGREEMENT",)),
        ("bare numeric schema version", bare_numeric_version, ("SCHEMA_VERSION_UNTRUSTED",)),
        ("missing schema version key", missing_version, ("MANIFEST_FIELD_MISMATCH",)),
        ("payload schema_version downgraded", payload_version_downgrade,
         ("SCHEMA_VERSION_UNTRUSTED",)),
        ("artifact-supplied schema_path", artifact_supplied_schema_path,
         ("SCHEMA_PATH_ARTIFACT_SUPPLIED",)),
        ("unknown record_kind discriminator", unknown_discriminator, ("UNKNOWN_VARIANT",)),
        ("terminal state outside the closed enum", invalid_terminal_state,
         ("ATTEMPT_FIELD_INVALID",)),
        ("undeclared payload property", payload_additional_property,
         ("ADDITIONAL_PROPERTY_FORBIDDEN",)),
        ("digest-of-self key on the manifest", manifest_additional_property,
         ("ADDITIONAL_PROPERTY_FORBIDDEN",)),
        ("artifact type disagreeing with the dispatch", artifact_type_mismatch,
         ("ARTIFACT_TYPE_MISMATCH",)),
        ("media type disagreeing with the dispatch", media_type_mismatch, ("MEDIA_TYPE_MISMATCH",)),
    )
    for index, (label, mutate, codes) in enumerate(cases):
        root = _publish(tmp_path, f"schema-{index}")
        mutate(root)
        _assert_refused(root, *codes)
    # the artifact-supplied file was never opened: its bytes are untouched
    assert (tmp_path / "loose.json").read_bytes() == b"{"
    _assert_accepted(_publish(tmp_path, "schema-control"))


# =========================================================================== #
# Node 7 - symlink escape, non-regular members, unreferenced files
# =========================================================================== #
def _verify_bounded(root, timeout=20.0):
    """Run the verifier on a worker thread so a FIFO hang is a bounded failure."""
    box = {}

    def run():
        try:
            box["report"] = verify_module.verify_bundle(Path(root))
        except BaseException as error:  # noqa: BLE001 - reported as a test failure
            box["error"] = error

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout)
    assert not thread.is_alive(), "the verifier blocked on a non-regular member"
    assert "error" not in box, box.get("error")
    return box["report"]


def test_verifier_rejects_symlink_escape_nonregular_and_unreferenced_files(tmp_path):
    """Members are lstat-ed before any open; listings are checked unfiltered."""

    def symlink_escape(root):
        target = tmp_path / "outside-observations.jsonl"
        target.write_bytes((root / "observations.jsonl").read_bytes())
        (root / "observations.jsonl").unlink()
        os.symlink(target, root / "observations.jsonl")

    def symlink_inside_root(root):
        source = root / "decision.json"
        (root / "observations.jsonl").unlink()
        os.symlink(source, root / "observations.jsonl")
        record = _manifest(root)
        entry = _entry(record, "observations.jsonl")
        raw = source.read_bytes()
        entry["digest"], entry["byte_count"], entry["record_count"] = digest_bytes(raw), len(raw), 1
        _write_manifest(root, record)

    def fifo_member(root):
        (root / "observations.jsonl").unlink()
        os.mkfifo(root / "observations.jsonl")

    def directory_member(root):
        (root / "observations.jsonl").unlink()
        (root / "observations.jsonl").mkdir()
        (root / "observations.jsonl" / "inner.json").write_text("{}")

    def unreferenced_member(root):
        record = _manifest(root)
        record["artifacts"] = [e for e in record["artifacts"] if e["path"] != "observations.jsonl"]
        _write_manifest(root, record)

    def junk_member(root):
        (root / "notes.txt").write_text("junk")

    def hardlink_member(root):
        target = tmp_path / "hardlink-source.jsonl"
        target.write_bytes((root / "observations.jsonl").read_bytes())
        (root / "observations.jsonl").unlink()
        os.link(target, root / "observations.jsonl")

    cases = (
        ("symlink escaping the bundle root", symlink_escape, ("SYMLINK_NOT_REGULAR",)),
        ("symlink inside the bundle root", symlink_inside_root, ("SYMLINK_NOT_REGULAR",)),
        ("FIFO at a member path", fifo_member, ("NON_REGULAR_FILE",)),
        ("directory at a member path", directory_member, ("PAYLOAD_PATH_IS_DIRECTORY",)),
        ("payload on disk with no manifest reference", unreferenced_member,
         ("UNREFERENCED_ARTIFACT",)),
        ("unexpected junk member", junk_member, ("UNEXPECTED_ARTIFACT",)),
    )
    for index, (label, mutate, codes) in enumerate(cases):
        root = _publish(tmp_path, f"nonregular-{index}")
        mutate(root)
        report = _verify_bounded(root)
        assert report.valid is False, label
        assert set(codes) <= _codes(report), (label, sorted(_codes(report)))
    # bundle_root itself is a symlink -> refused consistently, never half-read
    real = _publish(tmp_path, "root-target")
    link = tmp_path / "root-link"
    os.symlink(real, link)
    _assert_refused(link, "BUNDLE_ROOT_SYMLINK")
    # documented scope limit: a hardlink IS a regular file and is accepted as one
    hardlinked = _publish(tmp_path, "hardlinked")
    hardlink_member(hardlinked)
    assert os.stat(hardlinked / "observations.jsonl").st_nlink == 2
    _assert_accepted(hardlinked, recomputed_disposition=Disposition.NO_DEFICIT_OBSERVED)


# =========================================================================== #
# Node 8 - semantic tamper after every digest has been recomputed
# =========================================================================== #
def test_verifier_rejects_semantic_tamper_after_all_digests_recomputed(tmp_path):
    """After re-sealing there is no digest left; only recomputed MEANING can refuse."""

    def value_crosses_the_boundary(root):
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-1":
                row["value"] = 12000
        _write_payload(root, "observations.jsonl", rows)

    def terminal_state_flip(root):
        rows = _rows(root, "attempts.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-1":
                row["terminal_state"] = "FAILED"
        _write_payload(root, "attempts.jsonl", rows)

    def delete_required_cell(root):
        _write_payload(root, "observations.jsonl",
                       [row for row in _rows(root, "observations.jsonl")
                        if row["attempt_id"] != "attempt-2"])

    def recovery_not_confirmed(root):
        rows = _rows(root, "fault_recovery.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-1":
                row["injection_confirmed"] = False
        _write_payload(root, "fault_recovery.jsonl", rows)

    def not_observed_reason(root):
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            if row["attempt_id"] == "attempt-1":
                row["availability"] = "NOT_OBSERVED"
                row["value"] = None
                row["reason"] = "instrument unavailable during the sampling window"
        _write_payload(root, "observations.jsonl", rows)

    def swap_cell_record_ids(root):
        rows = _rows(root, "observations.jsonl")
        cells = {row["attempt_id"]: row for row in rows if not row["is_assertion"]}
        first, second = cells["attempt-1"], cells["attempt-2"]
        first["record_id"], second["record_id"] = second["record_id"], first["record_id"]
        _write_payload(root, "observations.jsonl", rows)

    def run_id_relabel(root):
        for name in ("attempts.jsonl", "observations.jsonl", "fault_recovery.jsonl"):
            rows = _rows(root, name)
            for row in rows:
                row["run_id"] = "run-9"
            _write_payload(root, name, rows)
        record = _manifest(root)
        record["run_id"] = "run-9"
        _write_manifest(root, record)

    def evidence_class_relabel(root):
        rows = _rows(root, "observations.jsonl")
        for row in rows:
            if row["is_assertion"]:
                row["evidence_class"] = "CERTIFIED"
        _write_payload(root, "observations.jsonl", rows)

    cases = (
        ("observation value changes the recomputed outcome", "default", None, value_crosses_the_boundary,
         ("RECOMPUTED_DISPOSITION_MISMATCH", "SUMMARY_MISMATCH")),
        ("terminal state flipped to FAILED", "default", None, terminal_state_flip,
         ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("required metric cell deleted", "default", None, delete_required_cell,
         ("REQUIRED_CELL_MISSING",)),
        ("fault injection no longer confirmed", "confirmed-required",
         {"preregistration": _sealed(_preregistration_payload(confirmation_required=True))},
         recovery_not_confirmed, ("RECOVERY_NOT_OBSERVED", "RECOMPUTED_DISPOSITION_MISMATCH")),
        # FINDING F1: an honest, reasoned NOT_OBSERVED row is an availability
        # status and a DISPOSITION-level omission, never an attempt-validity
        # defect, so the refusal here is the disposition disagreement alone.  The
        # derived disposition falls to INSUFFICIENT_EVIDENCE while the untouched
        # decision still claims NO_DEFICIT_OBSERVED; the attack is still refused.
        ("NOT_OBSERVED relabelled as satisfaction", "default", None, not_observed_reason,
         ("RECOMPUTED_DISPOSITION_MISMATCH",)),
        ("cell record ids swapped between attempts", "default", None, swap_cell_record_ids,
         ("CELL_BINDING_MISMATCH",)),
        ("run identity relabelled consistently everywhere", "default", None, run_id_relabel,
         ("RUN_ID_MISMATCH",)),
        ("assertion evidence class outside the closed set", "assertion", None, evidence_class_relabel,
         ("EVIDENCE_CLASS_INSUFFICIENT",)),
    )
    for index, (label, kind, build, mutate, codes) in enumerate(cases):
        if kind == "assertion":
            root = _assertion_case(tmp_path, f"semantic-{index}")
        elif kind == "confirmed-required":
            root = _crossed_case(tmp_path, f"semantic-{index}", **build)
        else:
            root = _publish(tmp_path, f"semantic-{index}")
        mutate(root)
        _reseal_all(root)
        _assert_hash_consistent(root)  # premise: the digest shortcut is fully closed
        _assert_refused(root, *codes)
    _assert_accepted(_publish(tmp_path, "semantic-control"))


# =========================================================================== #
# Node 8b - FINDING F1: honest required NOT_OBSERVED round trip
# =========================================================================== #
def test_honest_required_not_observed_round_trip_matches_the_producer(tmp_path):
    """FINDING F1 round trip: producer and verifier agree on a COMPLETED attempt
    whose REQUIRED cell is an honest, reasoned NOT_OBSERVED row.

    The producer's pinned reading (gate2.measurement.required_observations_complete
    + gate2.decision.derive_disposition) is: the attempt stays VALID, the protocol
    stays VALID, ``required_observations_complete`` is False, and the disposition
    is INSUFFICIENT_EVIDENCE.  The verifier must recompute exactly that, so a
    legitimately published bundle VERIFIES instead of being refused with
    INVALID_PROTOCOL.

    Falsifier: verify.py feeds required-cell coverage back into derived ATTEMPT
    validity, which makes the attempt INVALID, the protocol INVALID, and the
    recomputation INVALID_PROTOCOL -- refusing a bundle the producer published.
    """
    preregistration = _sealed(_preregistration_payload())
    attempts = tuple(_attempt(f"attempt-{index}") for index in (1, 2, 3))
    recovery = tuple(_recovery(f"attempt-{index}") for index in (1, 2, 3))
    observations = (
        _latency_observation("attempt-1", 42),
        _latency_observation("attempt-2", 44),
        # the honest omission: no value, an explicit reason, cell retained
        _latency_observation("attempt-3", None, availability=Availability.NOT_OBSERVED,
                             reason="the required synthetic observation was not obtained"),
    )

    # -- premise: the producer itself derives INSUFFICIENT_EVIDENCE --------- #
    accounting = reconcile_attempts(preregistration, attempts, observations).accounting
    assert accounting.protocol_valid is True
    assert accounting.required_observations_complete is False
    decision = derive_disposition(preregistration, accounting, recovery)
    assert decision.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert decision.validity is ProtocolValidity.VALID

    # -- the producer publishes it, and the verifier AGREES ----------------- #
    root = _publish(tmp_path, "honest-not-observed", preregistration=preregistration,
                    attempts=attempts, observations=observations, recovery=recovery)
    cells = {row["attempt_id"]: row for row in _rows(root, "observations.jsonl")
             if not row["is_assertion"]}
    assert cells["attempt-3"]["availability"] == "NOT_OBSERVED"
    assert cells["attempt-3"]["value"] is None
    assert cells["attempt-3"]["reason"].strip()
    report = _assert_accepted(root, recomputed_disposition=Disposition.INSUFFICIENT_EVIDENCE,
                              eligible_candidate_id=None)
    assert report.protocol_validity is ProtocolValidity.VALID
    assert report.recomputed_disposition is not Disposition.INVALID_PROTOCOL
    assert report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED

    # -- companion leg: a DROPPED required cell is still refused ------------ #
    # The producer refuses to even reconcile it, so no honest publication exists.
    dropped = observations[:2]
    with pytest.raises(AccountingError) as refusal:
        reconcile_attempts(preregistration, attempts, dropped)
    assert "required metric cell missing" in str(refusal.value)

    # An attacker-forged bundle that drops the required cell and claims the
    # matching INSUFFICIENT_EVIDENCE disposition is refused by the verifier's own
    # structural recomputation (absence is invalidity, never a satisfaction).
    forged_root = _publish(tmp_path, "dropped-required-cell", preregistration=preregistration,
                           attempts=attempts, observations=observations, recovery=recovery)
    _write_payload(forged_root, "observations.jsonl",
                   [row for row in _rows(forged_root, "observations.jsonl")
                    if row["attempt_id"] != "attempt-3"])
    forged = _payload(forged_root, "decision.json")
    forged.update({"validity": "VALID", "disposition": "INSUFFICIENT_EVIDENCE",
                   "eligible_candidate_id": None,
                   "reasons": ["INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"],
                   "supporting_attempt_ids": ["attempt-1", "attempt-2"]})
    _write_payload(forged_root, "decision.json", forged)
    refused = _assert_refused(forged_root, "REQUIRED_CELL_MISSING")
    assert refused.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert refused.protocol_validity is ProtocolValidity.INVALID

    # -- positive control: the relaxation is not an always-refusing verifier - #
    _assert_accepted(_publish(tmp_path, "f1-control"),
                     recomputed_disposition=Disposition.NO_DEFICIT_OBSERVED)


# =========================================================================== #
# Node 9 - synthetic_local only; no archive/production relabel
# =========================================================================== #
def test_verifier_rejects_synthetic_to_archive_or_production_relabel(tmp_path):
    """Scope is structural and closed; free text can neither upgrade nor supply it."""

    def manifest_production(root):
        record = _manifest(root)
        record["scope"] = "production"
        _write_manifest(root, record)

    def payload_archive_scope(root):
        workload = _payload(root, "workload.json")
        workload["scope"] = "archive"
        _write_payload(root, "workload.json", workload)

    def evidence_scope_relabel(root):
        workload = _payload(root, "workload.json")
        workload["evidence_scope"] = "REAL_ARCHIVE"
        _write_payload(root, "workload.json", workload)

    def provenance_archive_block(root):
        workload = _payload(root, "workload.json")
        workload["provenance"] = {"media_class": "protected_archive"}
        _write_payload(root, "workload.json", workload)

    def free_text_production(root):
        decision = _payload(root, "decision.json")
        decision["reasons"] = ["production-ready"]
        _write_payload(root, "decision.json", decision)

    def production_eligible_flag(root):
        decision = _payload(root, "decision.json")
        decision["production_eligible"] = True
        _write_payload(root, "decision.json", decision)

    cases = (
        ("manifest scope production", manifest_production, ("SCOPE_NOT_SYNTHETIC_LOCAL",)),
        ("payload scope archive", payload_archive_scope, ("SCOPE_NOT_SYNTHETIC_LOCAL",)),
        ("evidence_scope REAL_ARCHIVE", evidence_scope_relabel, ("SCOPE_NOT_SYNTHETIC_LOCAL",)),
        ("provenance block claiming protected archive media", provenance_archive_block,
         ("SCOPE_NOT_SYNTHETIC_LOCAL",)),
        ("free-text production claim in reasons", free_text_production,
         ("REASON_GRAMMAR_VIOLATION",)),
        ("production_eligible flag", production_eligible_flag, ("ADDITIONAL_PROPERTY_FORBIDDEN",)),
    )
    for index, (label, mutate, codes) in enumerate(cases):
        root = _publish(tmp_path, f"scope-{index}")
        mutate(root)
        report = _assert_refused(root, *codes)
        # free text never becomes an upgraded scope or disposition in the report
        assert report.recomputed_disposition is None or \
            report.recomputed_disposition.value in Disposition.__members__, label
    # mixed scope across artifacts is refused by the same closed rule
    mixed = _publish(tmp_path, "scope-mixed")
    workload = _payload(mixed, "workload.json")
    workload["scope"] = "production"
    _write_payload(mixed, "workload.json", workload)
    assert _manifest(mixed)["scope"] == "synthetic_local"
    _assert_refused(mixed, "SCOPE_NOT_SYNTHETIC_LOCAL")
    # the free-text param is refused by the grammar, and never upgrades the disposition
    free_text = _publish(tmp_path, "scope-free-text")
    free_text_decision = _payload(free_text, "decision.json")
    free_text_decision["reasons"] = ["production-ready"]
    _write_payload(free_text, "decision.json", free_text_decision)
    assert verify_module.verify_bundle(free_text).recomputed_disposition is \
        Disposition.NO_DEFICIT_OBSERVED
    _assert_accepted(_publish(tmp_path, "scope-control"))


# =========================================================================== #
# Node 10 - eligibility is recomputed, never adopted
# =========================================================================== #
def test_verifier_recomputes_eligibility_without_adoption(tmp_path):
    """ELIGIBLE_FOR_LATER_EVALUATION is recomputed; no adoption surface is representable."""

    eligible = _crossed_case(tmp_path, "eligibility-eligible")
    report = _assert_accepted(
        eligible, recomputed_disposition=Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
        eligible_candidate_id="mechanism-a")
    assert report.eligible_candidate_id == "mechanism-a"
    field_names = tuple(item.name for item in dataclasses.fields(VerificationReport))
    assert field_names == ("valid", "protocol_validity", "recomputed_disposition",
                          "eligible_candidate_id", "failures")
    for banned in ("adopt", "export", "production", "promote", "enable", "authoriz", "approve"):
        assert not any(banned in name for name in field_names), banned

    # (b) two attempts sharing one process identity cannot be eligible
    shared = _crossed_case(tmp_path, "eligibility-shared-process")
    rows = _rows(shared, "attempts.jsonl")
    for row in rows:
        if row["attempt_id"] == "attempt-2":
            row["process_id"] = "proc-attempt-1"
    _write_payload(shared, "attempts.jsonl", rows)
    shared_report = _assert_refused(shared, "CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION")
    assert shared_report.recomputed_disposition is not Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert shared_report.eligible_candidate_id is None

    # (c) mixed boundary directions while the decision claims eligibility
    mixed = _publish(
        tmp_path, "eligibility-mixed",
        observations=tuple(_latency_observation(f"attempt-{i}", v)
                           for i, v in ((1, 120), (2, 44), (3, 145))),
        recovery=tuple(_recovery(f"attempt-{i}") for i in (1, 2, 3)))
    decision = _payload(mixed, "decision.json")
    decision.update({"disposition": "ELIGIBLE_FOR_LATER_EVALUATION",
                     "eligible_candidate_id": "mechanism-a",
                     "reasons": ["ELIGIBLE_CANDIDATE_SUPPORTED"],
                     "supporting_attempt_ids": ["attempt-1", "attempt-2", "attempt-3"]})
    _write_payload(mixed, "decision.json", decision)
    mixed_report = _assert_refused(mixed, "RECOMPUTED_DISPOSITION_MISMATCH")
    assert mixed_report.recomputed_disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert mixed_report.eligible_candidate_id is None

    # (d) two attempts with an eligibility claim cannot be eligible
    two = tmp_path / "eligibility-two"
    two_preregistration = _sealed(_preregistration_payload(expected_attempt_ids=("attempt-1", "attempt-2")))
    _publish(tmp_path, "eligibility-two", preregistration=two_preregistration,
             attempts=(_attempt("attempt-1"), _attempt("attempt-2")),
             observations=(_latency_observation("attempt-1", 120), _latency_observation("attempt-2", 131)),
             recovery=(_recovery("attempt-1"), _recovery("attempt-2")))
    decision = _payload(two, "decision.json")
    decision.update({"disposition": "ELIGIBLE_FOR_LATER_EVALUATION",
                     "eligible_candidate_id": "mechanism-a",
                     "reasons": ["ELIGIBLE_CANDIDATE_SUPPORTED"],
                     "supporting_attempt_ids": ["attempt-1", "attempt-2"]})
    _write_payload(two, "decision.json", decision)
    two_report = _assert_refused(two, "RECOMPUTED_DISPOSITION_MISMATCH")
    assert two_report.recomputed_disposition is not Disposition.ELIGIBLE_FOR_LATER_EVALUATION

    # (e) the report is returned, not persisted: no member is created or modified
    before = _tree_state(eligible)
    verify_module.verify_bundle(eligible)
    assert _tree_state(eligible) == before
    _assert_exact_members(eligible)


# =========================================================================== #
# Node 11 - the independence proof (three legs)
# =========================================================================== #
_SENTINEL_PREAMBLE = r'''
import importlib.abc, importlib.machinery, sys, types
BLOCKED = ("gate2.decision", "gate2.artifacts", "gate2.measurement", "gate2.preregistration",
           "gate2.workload", "gate2.faults", "gate2.recovery")
_META = {"__name__", "__spec__", "__loader__", "__package__", "__path__", "__file__",
         "__class__", "__builtins__", "__verifier_sentinel__"}
REFUSALS = []
class _Refuse(types.ModuleType):
    def __getattribute__(self, attr):
        if attr in _META:
            return types.ModuleType.__getattribute__(self, attr)
        REFUSALS.append((types.ModuleType.__getattribute__(self, "__name__"), attr))
        raise AttributeError("PRODUCER_ACCESS_BLOCKED "
                             + types.ModuleType.__getattribute__(self, "__name__")
                             + "." + attr)
class _ProducerFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in BLOCKED:
            return importlib.machinery.ModuleSpec(fullname, None)
        return None
def _install():
    for _name in BLOCKED:
        _module = _Refuse(_name)
        _module.__verifier_sentinel__ = True
        sys.modules[_name] = _module
    sys.meta_path.insert(0, _ProducerFinder())
_install()
'''
_SENTINEL_ACCEPT_PROGRAM = '''
from pathlib import Path
from gate2.verify import verify_bundle
report = verify_bundle(Path({root!r}))
assert report.valid is True, (report.valid, report.failures)
assert report.recomputed_disposition is not None
assert report.recomputed_disposition.value == "NO_DEFICIT_OBSERVED", report.recomputed_disposition
import sys
installed = [name for name in BLOCKED if type(sys.modules[name]).__name__ != "_Refuse"]
assert installed == [], installed
assert REFUSALS == [], REFUSALS
print("SENTINEL_OK")
'''


def _run_under_sentinel(program, *, pythonpath=None):
    env = dict(os.environ)
    env["PYTHONPATH"] = pythonpath or f"{SRC}:{EXPERIMENTS}"
    return subprocess.run(
        [sys.executable, "-c", _SENTINEL_PREAMBLE + program], cwd=str(REPOSITORY_ROOT),
        text=True, capture_output=True, timeout=300, env=env,
    )


def test_verifier_does_not_call_producer_reducer_or_bundle_builder(tmp_path):
    """Leg (a) AST allowlist equality, (b) runtime sentinel, (c) non-vacuity self-test."""
    # ---- leg (a): static import/call allowlist on src/gate2/verify.py ---------- #
    tree = ast.parse(VERIFY_SOURCE.read_text(encoding="utf-8"))
    gate0_modules, gate2_modules, gate0_names, contract_names, identifiers = set(), set(), set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.startswith("gate0"):
                gate0_modules.add(module)
                gate0_names |= {alias.name for alias in node.names}
            if module.startswith("gate2"):
                gate2_modules.add(module)
                contract_names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("gate2"):
                    gate2_modules.add(alias.name)
                if alias.name.startswith("gate0"):
                    gate0_modules.add(alias.name)
        elif isinstance(node, ast.Name):
            identifiers.add(node.id)
        elif isinstance(node, ast.Attribute):
            identifiers.add(node.attr)
    assert gate2_modules == {"gate2.contracts"}, sorted(gate2_modules)
    assert gate0_modules == {"gate0.canonical_json", "gate0.identity"}, sorted(gate0_modules)
    assert contract_names == set(verify_module._CONTRACT_CLASS_ALLOWLIST)
    for name in contract_names:
        assert inspect.isclass(getattr(contracts_module, name)), name
    assert gate0_names == set(verify_module._SHARED_PRIMITIVE_ALLOWLIST), sorted(gate0_names)
    forbidden = {
        "derive_disposition", "reconcile_attempts", "summarize", "write_bundle", "build_bundle",
        "validate_artifact_set", "evaluate_recovery", "verify_preregistration", "build_workload",
        "_validate_workload_document", "validate_workload_document",
        "EXPECTED_BUNDLE_PATHS", "EXPECTED_BUNDLE_FILES",
    }
    assert not (identifiers & forbidden), sorted(identifiers & forbidden)
    # the verifier's own path allowlist is never the producer constant
    assert "_EXPECTED_BUNDLE_PATHS" not in identifiers
    assert "EXPECTED_BUNDLE_FILES" not in identifiers

    # ---- leg (b): runtime sentinel in an isolated subprocess ------------------ #
    root = _publish(tmp_path, "sentinel-valid")
    accepted = _run_under_sentinel(_SENTINEL_ACCEPT_PROGRAM.format(root=str(root)))
    assert accepted.returncode == 0 and "SENTINEL_OK" in accepted.stdout, \
        f"stdout={accepted.stdout!r} stderr={accepted.stderr!r}"

    # ---- leg (b2): filesystem-level shadow corroboration --------------------- #
    shadow = tmp_path / "shadow"
    (shadow / "gate2").mkdir(parents=True)
    (shadow / "gate2" / "__init__.py").write_text("")
    for name in ("contracts.py", "verify.py"):
        shutil.copy2(SRC / "gate2" / name, shadow / "gate2" / name)
    poisoned = ("def __getattr__(name):\n"
                "    raise AttributeError('PRODUCER_ACCESS_BLOCKED ' + __name__ + '.' + name)\n")
    for name in ("decision", "artifacts", "measurement", "preregistration", "workload", "faults",
                 "recovery"):
        (shadow / "gate2" / f"{name}.py").write_text(poisoned)
    shadowed = subprocess.run(
        [sys.executable, "-c",
         "from pathlib import Path\nfrom gate2.verify import verify_bundle\n"
         f"report = verify_bundle(Path({str(root)!r}))\n"
         "assert report.valid is True, report.failures\nprint('SHADOW_OK')\n"],
        cwd=str(REPOSITORY_ROOT), text=True, capture_output=True, timeout=300,
        env={**os.environ, "PYTHONPATH": f"{shadow}:{SRC}:{EXPERIMENTS}"})
    assert shadowed.returncode == 0 and "SHADOW_OK" in shadowed.stdout, shadowed.stderr

    # ---- leg (c): the harness actually trips on a deliberate producer call ---- #
    probes = (
        'import sys\nsys.modules["gate2.decision"].derive_disposition\n',
        'import sys\nsys.modules["gate2.artifacts"].EXPECTED_BUNDLE_PATHS\n',
        'import sys\nsys.modules["gate2.measurement"].reconcile_attempts\n',
    )
    for probe in probes:
        tripped = _run_under_sentinel(probe)
        assert tripped.returncode != 0, probe
        assert "PRODUCER_ACCESS_BLOCKED" in tripped.stderr, (probe, tripped.stderr)
    from_probe = (
        "try:\n"
        "    from gate2.workload import build_workload\n"
        "except ImportError:\n"
        "    assert REFUSALS, 'the sentinel recorded no refusal'\n"
        "    print('FROM_IMPORT_TRIPPED')\n"
        "    raise SystemExit(0)\n"
        "raise SystemExit(3)\n"
    )
    trip = _run_under_sentinel(from_probe)
    assert trip.returncode == 0 and "FROM_IMPORT_TRIPPED" in trip.stdout, trip.stderr


# =========================================================================== #
# Node 12 - a RUN sentinel cannot cover a missing attempt
# =========================================================================== #
def test_started_run_cannot_use_run_sentinel_to_cover_missing_attempt(tmp_path):
    """RUN and ATTEMPT are disjunct counting spaces; started evidence is cross-file."""

    def substitute_sentinel_for_attempt(root):
        rows = [row for row in _rows(root, "attempts.jsonl") if row["attempt_id"] != "attempt-2"]
        rows.append(_sentinel_row())
        _write_payload(root, "attempts.jsonl", rows)

    def add_sentinel_to_complete_attempts(root):
        rows = _rows(root, "attempts.jsonl")
        rows.append(_sentinel_row())
        _write_payload(root, "attempts.jsonl", rows)

    def sentinel_only_but_observations_remain(root):
        _write_payload(root, "attempts.jsonl", [_sentinel_row()])

    def sentinel_names_the_deleted_attempt(root):
        rows = [row for row in _rows(root, "attempts.jsonl") if row["attempt_id"] != "attempt-2"]
        rows.append(_sentinel_row(attempt_id="attempt-2"))
        _write_payload(root, "attempts.jsonl", rows)

    def sentinel_with_fault_recovery_rows(root):
        rows = [row for row in _rows(root, "attempts.jsonl") if row["attempt_id"] != "attempt-2"]
        rows.append(_sentinel_row())
        _write_payload(root, "attempts.jsonl", rows)

    def decision_names_the_deleted_attempt(root):
        rows = [row for row in _rows(root, "attempts.jsonl") if row["attempt_id"] != "attempt-2"]
        rows.append(_sentinel_row())
        _write_payload(root, "attempts.jsonl", rows)
        decision = _payload(root, "decision.json")
        decision.update({"disposition": "INSUFFICIENT_EVIDENCE", "validity": "VALID",
                         "reasons": ["INSUFFICIENT_REPETITIONS:2"],
                         "supporting_attempt_ids": ["attempt-2"]})
        _write_payload(root, "decision.json", decision)

    cases = (
        ("attempt replaced by a RUN sentinel", "default", substitute_sentinel_for_attempt,
         ("RUN_SENTINEL_WITH_STARTED_ATTEMPTS", "ATTEMPT_CONSERVATION_VIOLATION")),
        ("RUN sentinel added beside complete attempts", "default", add_sentinel_to_complete_attempts,
         ("RUN_SENTINEL_WITH_STARTED_ATTEMPTS",)),
        ("sentinel-only attempts file with observation rows", "default",
         sentinel_only_but_observations_remain, ("RUN_SENTINEL_WITH_STARTED_ATTEMPTS",)),
        ("sentinel carries the deleted attempt id", "default", sentinel_names_the_deleted_attempt,
         ("SENTINEL_ATTEMPT_ID_NOT_NULL", "RUN_SENTINEL_WITH_STARTED_ATTEMPTS")),
        ("sentinel beside fault/recovery rows", "faults", sentinel_with_fault_recovery_rows,
         ("RUN_SENTINEL_WITH_STARTED_ATTEMPTS",)),
        ("decision supporting the deleted attempt", "default", decision_names_the_deleted_attempt,
         ("DANGLING_REFERENCE", "RUN_SENTINEL_WITH_STARTED_ATTEMPTS")),
    )
    for index, (label, kind, mutate, codes) in enumerate(cases):
        if kind == "faults":
            root = _publish(tmp_path, f"sentinel-{index}", recovery=(_recovery("attempt-1"),))
        else:
            root = _publish(tmp_path, f"sentinel-{index}")
        mutate(root)
        _assert_refused(root, *codes)
    _assert_accepted(_publish(tmp_path, "sentinel-control"))


# =========================================================================== #
# Node 13 - structural drift guard (the allowlist agrees with the producer and
# the checked-in schema documents WITHOUT importing either at verify time)
# =========================================================================== #
def test_verifier_allowlist_matches_producer_and_schema_documents(tmp_path):
    """The verifier's own allowlist is pinned to the producer dispatch and the schemas."""
    verify = verify_module
    assert tuple(verify._CANONICAL_BUNDLE_MEMBERS) == tuple(artifacts_module.EXPECTED_BUNDLE_PATHS)
    assert tuple(verify._PAYLOAD_MEMBERS) == tuple(artifacts_module.PAYLOAD_PATHS)
    assert verify._MANIFEST_MEMBER == artifacts_module.BUNDLE_MANIFEST_PATH
    for path, binding in artifacts_module.SCHEMA_DISPATCH.items():
        mine = verify._PATH_DISPATCH[path]
        assert (mine.artifact_type, mine.schema_document, mine.schema_version, mine.media_type,
                mine.wire_type) == (binding.artifact_type, binding.schema_document,
                                    binding.schema_version, binding.media_type, binding.wire_type)
    assert tuple(verify._MANIFEST_KEYS) == tuple(artifacts_module.MANIFEST_KEYS)
    assert verify._MANIFEST_FORBIDDEN_KEYS == set(artifacts_module.MANIFEST_FORBIDDEN_KEYS)
    assert tuple(verify._GOVERNED_PAYLOAD_ARTIFACT_TYPES) == \
        tuple(artifacts_module.GOVERNED_PAYLOAD_ARTIFACT_TYPES)
    assert tuple(verify._GOVERNED_ARTIFACT_TYPES) == tuple(artifacts_module.GOVERNED_ARTIFACT_TYPES)
    for mine, theirs in ((verify._ATTEMPT_ROW_FIELDS, artifacts_module.ATTEMPT_ROW_FIELDS),
                         (verify._RUN_SENTINEL_ROW_FIELDS, artifacts_module.RUN_SENTINEL_ROW_FIELDS),
                         (verify._OBSERVATION_ROW_FIELDS, artifacts_module.OBSERVATION_ROW_FIELDS),
                         (verify._RECOVERY_ROW_FIELDS, artifacts_module.RECOVERY_ROW_FIELDS),
                         (verify._FAULT_EVENT_ROW_FIELDS, artifacts_module.FAULT_EVENT_ROW_FIELDS)):
        assert set(mine) == set(theirs), mine
    assert set(verify._PREREGISTRATION_REQUIRED_FIELDS) == \
        set(contracts_module.PREREGISTRATION_REQUIRED_FIELDS)
    assert set(verify._REASON_CODES) == set(decision_module.REASON_CODES)
    assert verify._RULE_VERSION == decision_module.RULE_VERSION
    assert verify._MIN_INDEPENDENT_ATTEMPTS == decision_module.MIN_INDEPENDENT_ATTEMPTS

    manifest_schema = json.loads((SCHEMAS / "evidence_bundle.json").read_text())
    assert tuple(manifest_schema["required"]) == tuple(verify._MANIFEST_KEYS)
    assert manifest_schema["additionalProperties"] is False
    for index, item in enumerate(manifest_schema["properties"]["artifacts"]["prefixItems"]):
        path = item["properties"]["path"]["const"]
        assert path == verify._PAYLOAD_MEMBERS[index]
        mine = verify._PATH_DISPATCH[path]
        assert item["properties"]["artifact_type"]["const"] == mine.artifact_type
        assert item["properties"]["schema_version"]["const"] == mine.schema_version
        assert item["properties"]["media_type"]["const"] == mine.media_type
        assert set(item["required"]) == set(verify._ARTIFACT_ENTRY_FIELDS)
    measurement_schema = json.loads((SCHEMAS / "measurement.json").read_text())
    assert set(measurement_schema["$defs"]["attemptRecord"]["required"]) == \
        set(verify._ATTEMPT_ROW_FIELDS)
    assert set(measurement_schema["$defs"]["observation"]["required"]) == \
        set(verify._OBSERVATION_ROW_FIELDS)
    assert set(measurement_schema["$defs"]["runSentinel"]["required"]) == \
        set(verify._RUN_SENTINEL_ROW_FIELDS)
    fault_schema = json.loads((SCHEMAS / "fault_recovery.json").read_text())
    assert set(fault_schema["$defs"]["faultEvent"]["required"]) == set(verify._FAULT_EVENT_ROW_FIELDS)
    assert set(fault_schema["$defs"]["recoveryAssessment"]["required"]) == \
        set(verify._RECOVERY_ROW_FIELDS)
    preregistration_schema = json.loads((SCHEMAS / "preregistration.json").read_text())
    assert set(preregistration_schema["required"]) == set(verify._PREREGISTRATION_REQUIRED_FIELDS)
    decision_schema = json.loads((SCHEMAS / "decision.json").read_text())
    assert set(decision_schema["required"]) == set(verify._DECISION_DOCUMENT_FIELDS)
    # the derived bundle digest is a pure function of the seven member bytes
    root = _publish(tmp_path, "digest-guard")
    assert verify.verified_bundle_digest(root) == artifacts_module.derive_bundle_digest(root)
