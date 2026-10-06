from __future__ import annotations

import hashlib
import pathlib
import sys
import types

import pytest

from gate3.qc import QCReport
from gate3.receipt import manifest_inventory_errors, verify_verifier_report
from gate3.verify import VERIFIER_ID
from vip_fvs.real_preview_verifier import PreviewVerification


def _attestation(path: pathlib.Path, *, agreement="AGREE"):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    observation = {
        "refinement_id": "ref-1",
        "source_bytes_match": True,
        "declared_source_digest": digest,
        "measured_source_digest": digest,
        "stream_identity_matches": True,
        "claimed_stream_index": 0,
        "measured_stream_index": 0,
        "endpoints_are_pts_members": True,
        "tail_matches_measured_tail": True,
    }
    return {
        "attestation_id": "att-1",
        "verifier_attempt_id": "attempt-1",
        "verifier_entry_point_id": VERIFIER_ID,
        "producing_entry_point_ids": ["producer.entry"],
        "named_inputs": [str(path)],
        "named_input_digest": digest,
        "method": "synthetic-adversarial-test",
        "configuration_digest": "cfg-1",
        "observations": [observation],
        "observed_result": observation,
        "subject_assertion_refs": ["ref-1"],
        "agreement": agreement,
        "independent_of_producer": True,
        "tool_and_runtime_identity": {"verifier": VERIFIER_ID},
        "residual": 0,
        "NOT_OBSERVED": ["real-media execution"],
    }


def _report(attestation):
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "checks": [
            {"check": name, "result": "PASS"}
            for name in (
                "gate3_does_not_import_other_gates",
                "independent_re_derivation",
                "source_stream_and_tail_identity",
                "canonical_contract_blob_unchanged",
            )
        ],
        "attestation": attestation,
    }


def test_verifier_disagreement_cannot_be_consumed_as_receipt_evidence(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    attestation = _attestation(source, agreement="DISAGREE")

    accepted, errors = verify_verifier_report(
        _report(attestation),
        subject_ref="ref-1",
        source_content_digest=hashlib.sha256(source.read_bytes()).hexdigest(),
        stream_index=0,
        expected_verifier_attempt_id="attempt-1",
    )

    assert accepted is None
    assert "VERIFIER_DID_NOT_AGREE" in errors
    assert any(error.startswith("MANDATORY_CHECK_NOT_PASS:attestation.agreement") for error in errors)


def test_qc_non_pass_is_not_promoted_by_a_valid_verifier(tmp_path, monkeypatch):
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    attestation = _attestation(source)
    monkeypatch.setattr("gate3.qc._named_bytes_stream_index", lambda _att: (0, None))
    report = QCReport(
        report_id="qc-1",
        artifact_id="render-1",
        qc_scope="technical",
        checks=[{"name": "artifact-readable", "result": "FAIL", "evidence_class": "MEASURED"}],
        supporting_evidence_refs=["ref-1"],
        verifier_attestation=attestation,
        support_records={},
        source_content_digest=hashlib.sha256(source.read_bytes()).hexdigest(),
    )

    assert report.status == "REVISE"
    assert report.to_record()["edit_qc_status"] == "REVISE"


def test_manifest_artifact_digest_mismatch_fails_closed(tmp_path):
    artifact = tmp_path / "artifact.json"
    artifact.write_text("{}")
    errors = manifest_inventory_errors(
        {"output_artifact_digests": [f"{artifact.name}:{'0' * 64}"]}, root=tmp_path
    )

    assert any(error.startswith("RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH") for error in errors)


def test_missing_not_observed_invalidates_verifier_attestation(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"source")
    attestation = _attestation(source)
    del attestation["NOT_OBSERVED"]

    accepted, errors = verify_verifier_report(
        _report(attestation),
        subject_ref="ref-1",
        source_content_digest=hashlib.sha256(source.read_bytes()).hexdigest(),
        stream_index=0,
        expected_verifier_attempt_id="attempt-1",
    )

    assert accepted is None
    assert "ATTESTATION_INVALID" in errors


def test_refinement_rejects_source_digest_change_after_refinement(tmp_path, monkeypatch):
    import vip_fvs.refinement_adapter as adapter

    source = tmp_path / "source.mp4"
    source.write_bytes(b"original")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    changed = hashlib.sha256(b"changed").hexdigest()
    calls = {"count": 0}

    monkeypatch.setattr(adapter, "_sha256", lambda _path: calls.update(count=calls["count"] + 1) or (digest if calls["count"] == 1 else changed))
    monkeypatch.setattr(adapter, "_load_gate3", lambda: None, raising=False)
    gate3 = types.ModuleType("gate3")
    container = types.ModuleType("gate3.container")
    container.parse_iso_bmff_timing = lambda *_args, **_kwargs: {"media_timescale": 1000, "pts_ticks": (0, 10, 20)}
    refinement = types.ModuleType("gate3.refinement")
    refinement.is_binding_eligible = lambda _record: True
    refinement.refine = lambda _table, requested, **_kwargs: {"evidence_class": "MEASURED", "time_domain": "source_pts", "start_ticks": requested[0], "end_ticks": requested[1]}
    ingress = types.ModuleType("gate3.ingress")
    ingress.validate_candidate = lambda raw, **_kwargs: {"disposition": "ADMITTED", "reason_codes": [], "record": {**raw, "binding_eligible": False}}
    pts = types.ModuleType("gate3.pts")
    pts.PtsTable = lambda time_base, ticks: types.SimpleNamespace(time_base=time_base, ticks=ticks)
    rational = types.ModuleType("gate3.rational")
    rational.TimeBase = lambda num, den: (num, den)
    for name, module in (("container", container), ("refinement", refinement), ("ingress", ingress), ("pts", pts), ("rational", rational)):
        setattr(gate3, name, module)
        monkeypatch.setitem(sys.modules, "gate3." + name, module)
    monkeypatch.setitem(sys.modules, "gate3", gate3)

    with pytest.raises(adapter.RefinementRefusal, match="changed during refinement"):
        adapter.refine_retrieval_candidate(
            {"source_path": str(source), "source_sha256": digest, "pts": 10, "rank": 1, "score": 1.0},
            source_revision_id="rev-1",
            requested_pts=(10, 20),
        )


def test_preview_verification_binds_ordered_multi_source_lineage():
    """A receipt cannot claim generalized lineage the verifier did not attest."""
    verification = PreviewVerification(
        status="PASS",
        attempt_id="attempt-1",
        source_sha256="a" * 64,
        output_sha256="b" * 64,
        source_byte_count=1,
        output_byte_count=1,
        artifact_id="preview-1",
        checks=(),
    ).to_record()

    assert "ordered_source_pins" in verification
    assert "placement_digests" in verification
    assert "mapping_digests" in verification
