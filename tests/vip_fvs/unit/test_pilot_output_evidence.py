from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest


def _sealed_nonqualifying_real_eg2_fixture(tmp_path):
    """Build local synthetic bytes under REAL_EG2 schema for software-contract checks only."""
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization, build_video_identity,
        open_video_revision, resume_video_finalization, video_revision_paths,
    )

    spec = replace(VideoBuildSpec.synthetic_fixture(), qualification_mode="REAL_EG2")
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    expected = spec.expected_coverage[0]
    window = OrderedVideoWindow(
        expected["source_sha256"], expected["stream_index"], expected["start_pts"],
        expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
        expected["construction_id"], expected["sampling_policy_id"], expected["sampling_policy_version"],
        (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
    )
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1,
        None, "preflight", None, None,
    )
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store, window, receipt, expected["occurrence_bindings"], np.asarray([1.0, 0.0], dtype=np.float32),
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    return paths, identity, seal


def test_output_inspector_reopens_and_recomputes_sealed_artifacts(tmp_path):
    from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output

    paths, identity, seal = _sealed_nonqualifying_real_eg2_fixture(tmp_path)
    observed = inspect_sealed_pilot_build_output(
        paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
    )

    assert observed.build_mode == "REAL_EG2"
    assert observed.generation_id == seal["generation_id"]
    assert observed.revision_id == seal["revision_id"]
    assert observed.window_fingerprints == tuple(item["window_fingerprint"] for item in identity.expected_coverage)
    assert observed.assets == tuple((item["source_sha256"], item["source_revision_id"], item["authorization_ref"])
                                    for item in identity.declared_inventory)
    assert set(observed.artifact_inventory) == {"manifest", "database", "vectors", "seal"}
    assert observed.artifact_inventory["vectors"] == hashlib.sha256(paths.vectors.read_bytes()).hexdigest()
    assert len(observed.execution_output_evidence_sha256) == 64
    assert not paths.admission_receipt.exists()


def test_output_inspector_refuses_tampered_vector_bytes(tmp_path):
    from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output

    paths, identity, _ = _sealed_nonqualifying_real_eg2_fixture(tmp_path)
    paths.vectors.write_bytes(paths.vectors.read_bytes() + b"tamper")

    with pytest.raises(ValueError, match="SEALED_PAYLOAD_DIGEST_MISMATCH"):
        inspect_sealed_pilot_build_output(
            paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        )


def test_output_inspector_reconciles_active_attempt_and_completed_build_checkpoint(tmp_path):
    import json
    import os

    from vip_fvs.pilot_execution import PilotAttemptRunner, consume_operational_reservation, write_completed_build_checkpoint
    from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output

    paths, identity, _ = _sealed_nonqualifying_real_eg2_fixture(tmp_path)
    observed = inspect_sealed_pilot_build_output(
        paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
    )
    evidence = tmp_path / "attempt-evidence"
    evidence.mkdir()
    command = ["python", "-c", "pass"]
    reservation = {
        "reservation_id": "reservation-out-001", "workload_sha256": "1" * 64,
        "release_sha256": "2" * 64, "execution_command": command,
        "configuration_sha256": "3" * 64, "execution_identity_sha256": "4" * 64,
        "build_authority_sha256": "5" * 64, "runtime_representation_identity_sha256": "6" * 64,
        "evidence_namespace": str(evidence),
    }
    record = {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-out-001",
        "input_sha256": reservation["workload_sha256"], "config_sha256": reservation["configuration_sha256"],
        "command_sha256": hashlib.sha256(json.dumps(command, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest(),
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(os.fsencode(str(evidence.resolve()))).hexdigest(),
        "operational_reservation": reservation,
    }
    PilotAttemptRunner._reserve(evidence / "attempt-out-001.json", record)
    consume_operational_reservation({**reservation, "attempt_id": "attempt-out-001"}, reservation_dir=evidence)
    telemetry = {
        "model_loads": 1, "image_inputs": 0, "video_inputs": 1, "text_inputs": 0,
        "is_test_double": False, "terminal_stopped": False, "stop_reason": None,
        "operations": [{"operation": "pre_video", "unit_count": 1}, {"operation": "video", "unit_count": 1}],
        "peak_rss_bytes": 1024, "peak_mps_driver_bytes": 2048,
        "resource_snapshots": [{"elapsed_seconds": 2.0, "peak_rss_bytes": 1024,
                                 "mps_allocated_bytes": None, "mps_driver_bytes": 2048, "temp_bytes": 64}],
    }
    budget = {
        "authority_id": "test-only-build", "authority_sha256": reservation["build_authority_sha256"],
        "limits": {"max_runtime_seconds": 20}, "query_invocations": 0, "asset_count": 1,
        "window_count": 1, "elapsed_seconds": 2.0, "refusal_count": 0,
        "refusal_reasons": [], "terminal": False, "stop_reason": None,
    }
    ceilings = {"max_model_loads": 1, "max_encoded_inputs": 2, "max_wall_clock_seconds": 10,
                "max_rss_bytes": 2048, "max_mps_driver_bytes": 4096, "max_temp_bytes": 1024}
    output = {"generation_id": observed.generation_id, "revision_id": observed.revision_id,
              "observed_index_representation_sha256": observed.observed_index_representation_sha256,
              "observed_inventory_coverage_sha256": observed.observed_inventory_coverage_sha256,
              "execution_output_evidence_sha256": observed.execution_output_evidence_sha256,
              "artifact_inventory": dict(observed.artifact_inventory)}
    checkpoint_path, checkpoint_sha = write_completed_build_checkpoint(
        evidence, attempt_id="attempt-out-001", reservation_id=reservation["reservation_id"],
        release_sha256=reservation["release_sha256"], workload_sha256=reservation["workload_sha256"],
        build_authority_sha256=reservation["build_authority_sha256"],
        execution_identity_sha256=reservation["execution_identity_sha256"],
        runtime_representation_identity_sha256=reservation["runtime_representation_identity_sha256"],
        stage_c_telemetry=telemetry, budget_snapshot=budget, resource_ceilings=ceilings,
        source_window_manifest_sha256="7" * 64,
        ordered_window_fingerprints=observed.window_fingerprints,
        sealed_output_commitments=output,
    )
    authenticated = inspect_sealed_pilot_build_output(
        paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        execution_evidence_dir=evidence, attempt_id="attempt-out-001",
        expected_checkpoint_sha256=checkpoint_sha,
    )
    assert authenticated.execution_checkpoint_sha256 == checkpoint_sha
    assert authenticated.execution_checkpoint["phase_state"] == "BUILD_COMPLETED"

    checkpoint_path.write_bytes(checkpoint_path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="CHECKPOINT_INVALID"):
        inspect_sealed_pilot_build_output(
            paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
            execution_evidence_dir=evidence, attempt_id="attempt-out-001",
            expected_checkpoint_sha256=checkpoint_sha,
        )


def test_output_observation_cannot_be_directly_constructed():
    from vip_fvs.pilot_output_evidence import ObservedPilotBuildOutput

    with pytest.raises(TypeError, match="issued only by the read-only inspector"):
        ObservedPilotBuildOutput(
            "a" * 64, "revision", "REAL_EG2", "b" * 64, "c" * 64, "d" * 64,
            "e" * 64, "f" * 64, ("g" * 64,), (("h" * 64, "revision", "auth"),),
            {name: "b" * 64 for name in ("manifest", "database", "vectors", "seal")},
            "c" * 64, "d" * 64, "e" * 64, None, None, object(), None, object(),
        )
