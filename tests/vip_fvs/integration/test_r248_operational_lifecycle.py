"""Nonqualifying R248 fixtures for supervised lifecycle ordering and refusal."""
from __future__ import annotations

import json
import os
import sys
import time
from types import SimpleNamespace

import pytest

from test_pilot_execution import (
    _build_checkpoint_inputs,
    _running_consumed_operational_attempt,
)
from vip_fvs.pilot_execution import (
    PilotAttemptError,
    PilotAttemptRunner,
    _sequence_pilot_lifecycle,
    read_attempt_operational_handoff,
    read_completed_build_checkpoint,
    write_completed_build_checkpoint,
    write_terminal_phase_evidence,
)


def test_production_lifecycle_entrypoint_rejects_test_only_release_before_startup(tmp_path, monkeypatch):
    from test_eg2_candidate_identity import _signed_operational_fixture
    from vip_fvs.pilot_execution import run_actual_pilot_lifecycle

    _record, _payload, _envelope, _digest, _trust, _current, release = _signed_operational_fixture(
        evidence_namespace=str(tmp_path / "evidence"),
    )
    monkeypatch.setenv("VIP_PILOT_DEADLINE_MONOTONIC", repr(time.monotonic() + 10))
    with pytest.raises(PilotAttemptError, match="ACTUAL_PILOT_VERIFIED_RELEASE_REQUIRED"):
        run_actual_pilot_lifecycle(
            runtime_startup={"execution_mode": "ACTUAL_PILOT", "operational_release": release},
            spec=None, windows=(), index_root=tmp_path / "index", query="fixture query",
        )
    assert not (tmp_path / "index").exists()


def test_supervised_missing_handoff_terminates_without_query_or_retry(tmp_path):
    root = tmp_path / "attempt-r248-missing-handoff"
    root.mkdir()
    command = [sys.executable, "-c", (
        "import os,time; from vip_fvs.pilot_execution import read_attempt_operational_handoff; "
        "read_attempt_operational_handoff(os.environ['VIP_EVIDENCE_NAMESPACE'], "
        "evidence_namespace=os.environ['VIP_EVIDENCE_NAMESPACE'], "
        "attempt_id='attempt-r248', kind='output-attestation', "
        "deadline_monotonic=float(os.environ['VIP_PILOT_DEADLINE_MONOTONIC']), "
        "poll_interval_seconds=0.01)"
    )]
    operational = {
        "reservation_id": "reservation-r248", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64, "execution_command": command,
        "configuration_sha256": "6" * 64, "execution_identity_sha256": "7" * 64,
        "build_authority_sha256": "8" * 64, "runtime_representation_identity_sha256": "9" * 64,
        "evidence_namespace": str(root),
    }
    result = PilotAttemptRunner(root, termination_grace_seconds=0.1).run(
        attempt_id="attempt-r248", command=command,
        input_sha256=operational["workload_sha256"],
        config_sha256=operational["configuration_sha256"], policy_sha256="c" * 64,
        timeout_seconds=0.25, env={
            "VIP_EVIDENCE_NAMESPACE": str(root), "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        },
        operational_reservation=operational,
    )
    assert result.status in {"FAILED", "TIMED_OUT"}
    attempt = json.loads(result.reservation_path.read_text())
    assert attempt["status"] == result.status
    assert attempt["terminal_phase_evidence"] == "NOT_OBSERVED"
    assert not (root / "output-attestation-attempt-r248.json").exists()
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(root).run(
            attempt_id="attempt-r248", command=command,
            input_sha256=operational["workload_sha256"],
            config_sha256=operational["configuration_sha256"], policy_sha256="c" * 64,
            timeout_seconds=0.25, operational_reservation=operational,
        )


def test_nonqualifying_fixture_reconciles_record_a_b_and_c_without_actual_admission(tmp_path):
    root = tmp_path / "r248-fixture-reconciliation"
    operational = _running_consumed_operational_attempt(root)
    telemetry, budget, ceilings, output = _build_checkpoint_inputs(operational)
    budget_identity = object()
    runtime = SimpleNamespace(run_budget=budget_identity, test_only=True)
    fixture_events = []

    def start_runtime():
        fixture_events.append("qualified-runtime-startup")
        return runtime

    def build_and_seal(current_runtime):
        assert current_runtime is runtime
        fixture_events.append("build-and-seal")
        checkpoint_path, checkpoint_sha = write_completed_build_checkpoint(
            root, attempt_id="attempt-001", reservation_id=operational["reservation_id"],
            release_sha256=operational["release_sha256"], workload_sha256=operational["workload_sha256"],
            build_authority_sha256=operational["build_authority_sha256"],
            execution_identity_sha256=operational["execution_identity_sha256"],
            runtime_representation_identity_sha256=operational["runtime_representation_identity_sha256"],
            stage_c_telemetry=telemetry, budget_snapshot=budget, resource_ceilings=ceilings,
            source_window_manifest_sha256="1" * 64, ordered_window_fingerprints=("2" * 64,),
            sealed_output_commitments=output,
        )
        return SimpleNamespace(runtime=current_runtime, run_budget=budget_identity,
                               checkpoint_path=checkpoint_path, checkpoint_sha=checkpoint_sha)

    def verify_output(current_runtime, build):
        assert current_runtime is runtime
        read_completed_build_checkpoint(
            root, attempt_id="attempt-001", expected_checkpoint_sha256=build.checkpoint_sha,
        )
        fixture_events.append("independent-output-verification")
        return {"test_only": True, "verified": True}

    def admit_output(current_runtime, build, verified_output):
        assert current_runtime is runtime and verified_output["test_only"] is True
        fixture_events.append("admission-boundary")
        return {"test_only": True, "actual_admission": "NOT_OBSERVED",
                "build_checkpoint_sha256": build.checkpoint_sha}

    def authorize_retrieval(current_runtime, build, admission):
        assert current_runtime is runtime and admission["actual_admission"] == "NOT_OBSERVED"
        fixture_events.append("retrieval-authority-boundary")
        return SimpleNamespace(run_budget=budget_identity, test_only=True)

    def retrieve_same_session(current_runtime, build, admission, retrieval_authority):
        assert current_runtime is runtime and retrieval_authority.test_only is True
        fixture_events.append("same-session-retrieval-sequence")
        return SimpleNamespace(execution_budget=budget_identity, qualifying=False)

    _runtime, build, verified_output, admission, retrieval, retrieval_result = _sequence_pilot_lifecycle(
        start_runtime=start_runtime, build_and_seal=build_and_seal,
        verify_output=verify_output, admit_output=admit_output,
        authorize_retrieval=authorize_retrieval, retrieve_same_session=retrieve_same_session,
        deadline_check=lambda: None,
    )
    assert fixture_events == [
        "qualified-runtime-startup", "build-and-seal", "independent-output-verification",
        "admission-boundary", "retrieval-authority-boundary", "same-session-retrieval-sequence",
    ]
    assert verified_output["test_only"] is True
    assert admission["actual_admission"] == "NOT_OBSERVED"
    assert retrieval.test_only is True and retrieval_result.qualifying is False
    checkpoint_path, checkpoint_sha = build.checkpoint_path, build.checkpoint_sha
    fixture_budget = {**budget, "query_invocations": 1, "elapsed_seconds": 4.0}
    _, terminal_sha = write_terminal_phase_evidence(
        root, attempt_id="attempt-001", build_checkpoint_sha256=checkpoint_sha,
        outcome="RETRIEVAL_COMPLETED", reason_code=None, budget_snapshot=fixture_budget,
        retrieval_summary={
            "retrieval_authority_sha256": "a" * 64, "query_sha256": "b" * 64,
            "generation_id": "generation-001", "revision_id": "revision-001",
            "hit_count": 1, "ranked_windows_sha256": "c" * 64,
        },
    )
    (root / "stage-c-telemetry-attempt-001.json").write_text(json.dumps(telemetry, sort_keys=True))
    attempt = json.loads((root / "attempt-001.json").read_text())
    attempt.update({"status": "SUCCEEDED", "returncode": 0})
    PilotAttemptRunner._finish(root / "attempt-001.json", attempt)

    record_c = json.loads((root / "attempt-001.json").read_text())
    record_b = read_completed_build_checkpoint(root, attempt_id="attempt-001", expected_checkpoint_sha256=checkpoint_sha)
    assert checkpoint_path.is_file()
    assert record_b["attempt_id"] == record_c["attempt_id"] == "attempt-001"
    assert record_c["completed_build_checkpoint_sha256"] == checkpoint_sha
    assert record_c["terminal_phase_evidence_sha256"] == terminal_sha
    assert record_c["terminal_phase_evidence"]["retrieval_summary"]["hit_count"] == 1
