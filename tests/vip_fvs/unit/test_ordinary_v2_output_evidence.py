from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from test_ordinary_v2_build_authority import (
    NOW, _build_scope, _release, _source_rights, _trust,
)


def _sealed_fixture(monkeypatch, tmp_path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    inventory = identity.declared_inventory[0]
    rights = _source_rights(
        monkeypatch, source_revision=inventory["source_revision_id"],
        source_sha256=inventory["source_sha256"],
    )
    trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    fingerprint = identity.expected_coverage[0]["window_fingerprint"]
    scope = replace(
        _build_scope(rights.envelope_sha256, trust.status_sha256),
        source_revision=inventory["source_revision_id"], source_sha256=inventory["source_sha256"],
        workload_sha256=hashlib.sha256(b"synthetic-workload").hexdigest(),
        window_fingerprints=(fingerprint,), prepared_frame_ids=("frame-0",),
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        output_root=str(tmp_path),
    )
    release, _, _, _ = _release(monkeypatch, rights=rights, scope=scope)
    reservation = _reserve_ordinary_v2_build_for_test(
        release, reservation_root=tmp_path / "reservations", now_utc=NOW,
    )
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        expected = spec.expected_coverage[0]
        window = OrderedVideoWindow(
            expected["source_sha256"], expected["stream_index"], expected["start_pts"],
            expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
            expected["construction_id"], expected["sampling_policy_id"], expected["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
        )
        receipt = ProcessorReceipt(fingerprint, ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, expected["occurrence_bindings"], np.asarray([1.0, 0.0], dtype=np.float32))
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    return paths, identity, rights, scope, reservation, seal


def test_inspector_reconciles_sealed_unadmitted_synthetic_output(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    paths, identity, rights, scope, reservation, seal = _sealed_fixture(monkeypatch, tmp_path)
    observed = inspect_sealed_ordinary_v2_build_output(
        paths, expected_scope=scope, independently_pinned_workload=identity,
        source_rights_proof=rights, now_utc=NOW,
    )
    assert observed.generation_id == identity.video_generation_id
    assert observed.revision_id == identity.video_revision_id
    assert observed.expected_attempt_id == scope.attempt_id
    assert observed.expected_signed_reservation_id == scope.reservation_id
    assert observed.provenance_disposition == "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    assert observed.coverage_state == "COMPLETE"
    assert observed.test_only is True
    assert observed.semantic_quality == "NOT_OBSERVED"
    assert observed.seal_sha256 == hashlib.sha256(
        b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + paths.seal_receipt.read_bytes()
    ).hexdigest()
    assert not paths.admission_receipt.exists()


def test_inspector_refuses_preexisting_admission_and_extra_files(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_ordinary_v2_build_output,
    )

    paths, identity, rights, scope, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    (paths.root / "unexpected.bin").write_bytes(b"unexpected")
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="INVENTORY_NOT_CLOSED"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )


def test_inspector_refuses_source_or_workload_substitution(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_ordinary_v2_build_output,
    )

    paths, identity, rights, scope, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="SOURCE_RIGHTS_EXPECTATION_MISMATCH"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=replace(scope, source_id="other-source"),
            independently_pinned_workload=identity, source_rights_proof=rights, now_utc=NOW,
        )
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="WORKLOAD_EXPECTATION_MISMATCH"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=replace(scope, revision_id="00000000-0000-4000-8000-000000000000"),
            independently_pinned_workload=identity, source_rights_proof=rights, now_utc=NOW,
        )


def test_operational_build_evidence_reconciles_execution_accounting_and_samples():
    from dataclasses import replace
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, _reconcile_build_execution_accounting,
    )

    scope = replace(_build_scope("a" * 64, "b" * 64),
                    window_fingerprints=("c" * 64,), prepared_frame_ids=("frame-0",))
    record = {
        "classification": "OPERATIONAL", "terminal_disposition": "SUCCEEDED",
        "encoded_input_count": 1, "constructor_count": 1,
        "resource_ceilings": {name: getattr(scope, name) for name in (
            "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
            "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
        )},
        "resource_observations": {"rss_bytes": 10, "mps_driver_bytes": 20, "temp_bytes": 30},
    }
    _reconcile_build_execution_accounting(record, scope)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID"):
        _reconcile_build_execution_accounting({**record, "encoded_input_count": 0}, scope)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID"):
        _reconcile_build_execution_accounting({
            **record, "resource_observations": {"rss_bytes": 10, "mps_driver_bytes": 20, "temp_bytes": 10**30}
        }, scope)


def test_observation_cannot_be_caller_constructed():
    from vip_fvs.ordinary_v2_output_evidence import ObservedOrdinaryV2BuildOutput

    with pytest.raises(TypeError, match="inspector-issued"):
        ObservedOrdinaryV2BuildOutput(
            "a" * 64, "rev", "attempt", "reservation", "b" * 64,
            {}, "c" * 64, "d" * 64, "e" * 64, "f" * 64, "COMPLETE", True,
        )
