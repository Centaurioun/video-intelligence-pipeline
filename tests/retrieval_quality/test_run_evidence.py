import json
import os
import subprocess
from pathlib import Path
import sys

import pytest

import experiments.retrieval_quality.metrics_v2  # noqa: F401
from experiments.retrieval_quality.run_evidence import (
    PublicationEvidence,
    RunEvidenceRecorder,
    publication_transition,
)

ROOT = Path(__file__).resolve().parents[2]
PYTHON = Path("/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python")


def prereg(tmp_path, *, root=ROOT):
    safe = tmp_path / "safe-output"
    safe.mkdir(exist_ok=True)
    git_env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    git_dirty = bool(subprocess.run(["git", "-C", str(root), "status", "--porcelain"], check=True, capture_output=True, text=True, env=git_env).stdout)
    return safe / "run-001", {
        "schema_version": "vip.retrieval_quality.run_evidence.v1", "run_id": "run-001", "attempt_id": "attempt-001", "source_identity": "synthetic-source",
        "source_provenance": [{"source_alias": "fixture-A", "source_revision": "fixture-v1", "source_sha256": "b" * 64, "stream_index": 0, "timebase": {"num": 1, "den": 30}}],
        "model_identity": {"model_id": "SYNTHETIC", "revision": "fixture-v1", "weights_sha256": "c" * 64}, "environment": {"backend": "CPU_SYNTHETIC"}, "config_digest": "a" * 64,
        "permissions": ["SYNTHETIC_TEST_ONLY"], "scope": "SYNTHETIC_ONLY",
        "expected_artifact_roles": ["result", "missing"], "safe_output_root": str(safe),
        "expected_checkout": str(root), "expected_git_sha": subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True, env={k:v for k,v in os.environ.items() if not k.startswith("GIT_CONFIG_")}).stdout.strip(),
        "expected_git_dirty": git_dirty, "expected_python": str(PYTHON),
        "import_modules": ["experiments.retrieval_quality.metrics_v2"],
    }


def test_valid_pre_run_does_not_require_future_payloads(tmp_path):
    run_root, data = prereg(tmp_path)
    prepared = RunEvidenceRecorder().prepare(run_root, data)
    assert prepared["status"] == "PREPARED"
    assert not (run_root / "artifacts" / "result").exists()
    assert not prepared["expected_artifact_roles"]["result"].get("sha256")


def test_pre_run_refuses_wrong_checkout_identity_and_unsafe_path(tmp_path):
    run_root, data = prereg(tmp_path)
    data["expected_git_sha"] = "0" * 40
    with pytest.raises(ValueError, match="Git SHA"):
        RunEvidenceRecorder().prepare(run_root, data)
    run_root, data = prereg(tmp_path)
    with pytest.raises(ValueError, match="safe output root"):
        RunEvidenceRecorder().prepare(Path(data["expected_checkout"]) / "unsafe-run", data)


def test_in_run_is_append_only_and_post_run_hashes_actual_outputs(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder()
    recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "e1", "stage_id": "synthetic", "status": "started", "monotonic_ns": 10})
    with pytest.raises(ValueError, match="source PTS provenance"):
        recorder.record_event({"event_id": "bad-source-pts", "pts": 11})
    recorder.record_event({"event_id": "e2", "stage_id": "synthetic", "status": "warning", "warning_code": "W_TEST", "source_alias": "fixture-A", "stream_index": 0, "pts": 30, "timebase": {"num": 1, "den": 30}, "monotonic_ns": 20})
    with pytest.raises(ValueError, match="sequence"):
        recorder.record_event({"event_id": "e3", "sequence": 1, "stage_id": "synthetic", "status": "started"})
    output = run_root / "artifacts" / "result.json"
    output.parent.mkdir(); output.write_text('{"ok":true}\n')
    receipt = recorder.finalize({"result": ["artifacts/result.json"], "missing": ["absent.json"]})
    assert receipt["status"] == "INCOMPLETE"
    assert receipt["artifacts"][0]["sha256"]
    assert "missing" in receipt["missing_roles"]
    assert receipt["resource_metrics_status"] == "NOT_OBSERVED"
    events = (run_root / "events.jsonl").read_text().splitlines()
    assert [json.loads(line)["event_id"] for line in events] == ["e1", "e2"]


def test_publication_requires_review_push_and_exact_api_readback():
    reviewed = PublicationEvidence(allowlist_reviewed=True, allowlist_review_digest="a" * 64)
    invalid_push = PublicationEvidence(pushed=True, signed_commit_sha="sha", signature_verified=True)
    verified_push = PublicationEvidence(pushed=True, signed_commit_sha="a" * 40,
                                       signature_verified=True, readback_commit_sha="a" * 40,
                                       readback_files_match=True)
    mismatched_readback = PublicationEvidence(pushed=True, signed_commit_sha="a" * 40,
                                              signature_verified=True, readback_commit_sha="b" * 40,
                                              readback_files_match=True)
    assert publication_transition("LOCAL_ONLY", reviewed) == "READY_FOR_REVIEW"
    assert publication_transition("READY_FOR_REVIEW", invalid_push) == "BLOCKED"
    assert publication_transition("READY_FOR_REVIEW", verified_push) == "PUBLISHED"
    assert publication_transition("READY_FOR_REVIEW", mismatched_readback) == "BLOCKED"
    with pytest.raises(ValueError):
        publication_transition("PUBLISHED", verified_push)


def test_pre_run_rejects_missing_identity_wrong_interpreter_and_unresolved_import(tmp_path):
    run_root, data = prereg(tmp_path); del data["model_identity"]
    with pytest.raises(ValueError, match="incomplete"):
        RunEvidenceRecorder().prepare(run_root, data)
    run_root, data = prereg(tmp_path); data["expected_python"] = "/usr/bin/python3"
    with pytest.raises(ValueError, match="sys.executable mismatch"):
        RunEvidenceRecorder().prepare(run_root, data)
    run_root, data = prereg(tmp_path); data["schema_version"] = "vip.retrieval_quality.run_evidence.v0"
    with pytest.raises(ValueError, match="schema version"):
        RunEvidenceRecorder().prepare(run_root, data)
    run_root, data = prereg(tmp_path); data["import_modules"] = ["json"]
    with pytest.raises(ValueError, match="import origin"):
        RunEvidenceRecorder().prepare(run_root, data)


def test_post_run_marks_failed_child_and_extra_outputs_incomplete(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "child-failed", "stage_id": "synthetic", "status": "failed", "exit_code": 9})
    (run_root / "unexpected.bin").write_bytes(b"extra")
    receipt = recorder.finalize({"result": [] , "missing": []})
    assert receipt["status"] == "INCOMPLETE"
    assert "FAILED_OR_INTERRUPTED_EVENT" in receipt["incomplete_reasons"]
    assert "UNDECLARED_EXTRA_FILES" in receipt["incomplete_reasons"]


def test_post_run_detects_event_log_tampering(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "e1", "stage_id": "synthetic", "status": "started"})
    events = run_root / "events.jsonl"
    events.write_text(events.read_text().replace("started", "changed"))
    receipt = recorder.finalize({"result": [], "missing": []})
    assert receipt["status"] == "INCOMPLETE"
    assert "EVENT_LOG_INTEGRITY_FAILURE" in receipt["incomplete_reasons"]


def test_post_run_malformed_non_object_event_writes_incomplete_receipt(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "child", "status": "started"})
    recorder.record_event({"event_id": "done", "stage_id": "child", "status": "completed"})
    roles = _write_all_declared_artifacts(run_root)
    (run_root / "events.jsonl").write_text("[]\n")
    receipt = recorder.finalize(roles)
    assert receipt["status"] == "INCOMPLETE"
    assert "EVENT_LOG_INTEGRITY_FAILURE" in receipt["incomplete_reasons"]
    assert (run_root / "receipt.json").is_file()


def test_source_pts_event_must_match_preregistered_stream_and_timebase(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    with pytest.raises(ValueError, match="does not match preregistered"):
        recorder.record_event({"event_id": "wrong-stream", "source_alias": "fixture-A", "stream_index": 2, "pts": 3, "timebase": {"num": 1, "den": 30}})


def test_post_run_binds_receipt_to_preregistration_bytes(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    prereg_file = run_root / "preregistration.json"
    prereg_file.write_text(prereg_file.read_text().replace("synthetic-source", "changed-source"))
    receipt = recorder.finalize({"result": [], "missing": []})
    assert receipt["status"] == "INCOMPLETE"
    assert receipt["preregistration_valid"] is False
    assert "PREREGISTRATION_INTEGRITY_FAILURE" in receipt["incomplete_reasons"]


def test_post_run_requires_every_file_in_a_multi_file_role(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    (run_root / "one.bin").write_bytes(b"one")
    receipt = recorder.finalize({"result": ["one.bin", "two.bin"], "missing": ["absent.bin"]})
    assert receipt["status"] == "INCOMPLETE"
    assert "result" in receipt["missing_roles"]


def test_corrupt_event_jsonl_and_nested_control_named_file_yield_incomplete_receipt(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    events = run_root / "events.jsonl"
    events.write_text("{bad json\n")
    nested = run_root / "nested"; nested.mkdir(); (nested / "receipt.json").write_text("unexpected")
    receipt = recorder.finalize({"result": [], "missing": []})
    assert receipt["status"] == "INCOMPLETE"
    assert "EVENT_LOG_INTEGRITY_FAILURE" in receipt["incomplete_reasons"]
    assert any(row["path"] == "nested/receipt.json" for row in receipt["extra_files"])


def test_empty_expected_artifact_roles_are_rejected(tmp_path):
    run_root, data = prereg(tmp_path); data["expected_artifact_roles"] = []
    with pytest.raises(ValueError, match="at least one"):
        RunEvidenceRecorder().prepare(run_root, data)


def test_finalized_receipt_and_events_cannot_be_rewritten(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "e1", "stage_id": "synthetic", "status": "completed"})
    receipt = recorder.finalize({"result": ["absent"], "missing": ["absent"]})
    receipt_path = run_root / "receipt.json"; before = receipt_path.read_bytes()
    with pytest.raises(ValueError, match="finalized"):
        recorder.record_event({"event_id": "e2", "stage_id": "synthetic", "status": "late"})
    with pytest.raises(ValueError, match="already finalized"):
        recorder.finalize({"result": [], "missing": []})
    assert receipt_path.read_bytes() == before
    assert json.loads(receipt_path.read_bytes()) == receipt


def _write_all_declared_artifacts(run_root):
    (run_root / "result.json").write_text('{"ok":true}\n')
    (run_root / "missing.json").write_text('{"also":"present"}\n')
    return {"result": ["result.json"], "missing": ["missing.json"]}


def test_finalize_refuses_complete_when_artifacts_exist_but_event_log_is_empty(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    receipt = recorder.finalize(_write_all_declared_artifacts(run_root))
    assert receipt["status"] == "INCOMPLETE"
    assert "NO_EXECUTION_EVENTS" in receipt["incomplete_reasons"]


def test_finalize_complete_requires_started_and_completed_stage(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "index", "status": "started"})
    recorder.record_event({"event_id": "finish", "stage_id": "index", "status": "completed"})
    receipt = recorder.finalize(_write_all_declared_artifacts(run_root))
    assert receipt["status"] == "COMPLETE"
    assert receipt["execution_state"] == "COMPLETE"


def test_finalize_refuses_nonzero_exit_even_if_child_reports_completed(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "child", "status": "started"})
    recorder.record_event({"event_id": "terminal", "stage_id": "child", "status": "completed", "exit_code": 7})
    receipt = recorder.finalize(_write_all_declared_artifacts(run_root))
    assert receipt["status"] == "INCOMPLETE"
    assert receipt["execution_state"] == "INCOMPLETE"
    assert "FAILED_OR_INTERRUPTED_EVENT" in receipt["incomplete_reasons"]


def test_finalize_refuses_complete_when_started_stage_has_no_terminal_event(tmp_path):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "child", "status": "started"})
    receipt = recorder.finalize(_write_all_declared_artifacts(run_root))
    assert receipt["status"] == "INCOMPLETE"
    assert "UNTERMINATED_STAGE" in receipt["incomplete_reasons"]


@pytest.mark.parametrize("status", ["failed", "interrupted"])
def test_finalize_refuses_complete_when_child_terminal_state_is_unsuccessful(tmp_path, status):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "child", "status": "started"})
    recorder.record_event({"event_id": "terminal", "stage_id": "child", "status": status})
    receipt = recorder.finalize(_write_all_declared_artifacts(run_root))
    assert receipt["status"] == "INCOMPLETE"
    assert "FAILED_OR_INTERRUPTED_EVENT" in receipt["incomplete_reasons"]


@pytest.mark.parametrize("mutation", ["event_chain", "preregistration"])
def test_finalize_refuses_complete_when_frozen_evidence_changes(tmp_path, mutation):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    recorder.record_event({"event_id": "start", "stage_id": "child", "status": "started"})
    recorder.record_event({"event_id": "terminal", "stage_id": "child", "status": "completed"})
    roles = _write_all_declared_artifacts(run_root)
    if mutation == "event_chain":
        events = run_root / "events.jsonl"
        events.write_text(events.read_text().replace('"completed"', '"changed"'))
    else:
        path = run_root / "preregistration.json"
        path.write_text(path.read_text().replace("synthetic-source", "changed-source"))
    receipt = recorder.finalize(roles)
    assert receipt["status"] == "INCOMPLETE"
    expected = "EVENT_LOG_INTEGRITY_FAILURE" if mutation == "event_chain" else "PREREGISTRATION_INTEGRITY_FAILURE"
    assert expected in receipt["incomplete_reasons"]


def test_prepare_serializes_before_creating_run_directory(tmp_path):
    run_root, data = prereg(tmp_path)
    data["environment"] = {"unserializable": object()}
    recorder = RunEvidenceRecorder()
    with pytest.raises(TypeError):
        recorder.prepare(run_root, data)
    assert not run_root.exists()
    assert recorder.run_root is None


def test_prepare_rejects_symlink_alias_for_canonical_venv(tmp_path):
    run_root, data = prereg(tmp_path)
    alias = tmp_path / "alternate-venv-python"
    alias.symlink_to(PYTHON)
    data["expected_python"] = str(alias)
    with pytest.raises(ValueError, match="sys.executable mismatch|canonical repository"):
        RunEvidenceRecorder().prepare(run_root, data)


@pytest.mark.parametrize("field", ["event_sha256", "previous_event_sha256"])
def test_record_event_rejects_caller_supplied_chain_hash_fields(tmp_path, field):
    run_root, data = prereg(tmp_path)
    recorder = RunEvidenceRecorder(); recorder.prepare(run_root, data)
    with pytest.raises(ValueError, match="reserved event field"):
        recorder.record_event({"event_id": "spoof", "stage_id": "child", "status": "started", field: "0" * 64})
    assert not (run_root / "events.jsonl").exists()
