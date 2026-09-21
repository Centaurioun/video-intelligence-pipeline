from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from vip_fvs.local_preview import PreviewArtifact
from vip_fvs.real_preview_qc import TechnicalQC
from vip_fvs.real_preview_verifier import PreviewVerification, verify_preview


def _artifact(source: Path, output: Path, *, attempt: str = "attempt-1") -> PreviewArtifact:
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    output_hash = hashlib.sha256(output.read_bytes()).hexdigest()
    return PreviewArtifact(
        output, output.stat().st_size, output_hash, source_hash, source_hash,
        source.stat().st_size, source.stat().st_size, "rev-1", 0, 1, 1000, 10, 40,
        "p" * 64, "l" * 64, "m" * 64, "a" * 64, ("ffprobe",), ("ffmpeg",),
        {"sha256": "b" * 64}, {"sha256": "c" * 64}, False, False, "MEASURED", attempt,
    )


def test_independent_verifier_rechecks_output_and_attempt_binding(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    artifact = _artifact(source, output, attempt="producer-attempt")

    verified = verify_preview(artifact, source_path=source, attempt_id="attempt-1")

    assert isinstance(verified, PreviewVerification)
    assert verified.status == "PASS"
    assert verified.source_sha256 == artifact.source_sha256_before
    assert verified.output_sha256 == artifact.output_sha256
    assert verified.attempt_id == "attempt-1"


def test_verifier_fails_closed_on_output_tamper(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    artifact = _artifact(source, output, attempt="producer-attempt")
    output.write_bytes(b"tampered")

    with pytest.raises(ValueError, match="OUTPUT_DIGEST_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1")


def test_verifier_rejects_attempt_mismatch(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    with pytest.raises(ValueError, match="ATTEMPT_MISMATCH"):
        verify_preview(_artifact(source, output, attempt="attempt-1"), source_path=source, attempt_id="attempt-1")


def test_qc_does_not_promote_verifier_contradiction(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    verification = verify_preview(_artifact(source, output, attempt="producer-attempt"), source_path=source, attempt_id="attempt-1")
    report = TechnicalQC.evaluate(verification, measured_output_streams=0)
    assert report.status == "BLOCKED"
    assert "OUTPUT_STREAM_NOT_OBSERVED" in report.reason_codes


def test_qc_pass_requires_verified_nonproduction_artifact(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    verification = verify_preview(_artifact(source, output, attempt="producer-attempt"), source_path=source, attempt_id="attempt-1")
    report = TechnicalQC.evaluate(verification, measured_output_streams=1)
    assert report.status == "PASS"
    assert report.production_eligible is False
    assert report.export_eligible is False


def test_verifier_rejects_bound_digest_and_pts_mismatches(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    artifact = _artifact(source, output, attempt="producer-attempt")
    with pytest.raises(ValueError, match="PLAN_DIGEST_MISMATCH"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1", expected_plan_digest="x" * 64)
    with pytest.raises(ValueError, match="PTS_NOT_MEASURED"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1", measured_source_pts=[0, 1])


def test_verifier_fails_closed_on_independently_measured_multi_stream_output(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    artifact = _artifact(source, output, attempt="producer-attempt")

    class Result:
        returncode = 0
        stdout = b'{"streams":[{"codec_type":"video","time_base":"1/1000"},{"codec_type":"video","time_base":"1/1000"}]}'

    with pytest.raises(ValueError, match="OUTPUT_STREAM_AMBIGUOUS"):
        verify_preview(artifact, source_path=source, attempt_id="attempt-1", probe_runner=lambda *a, **k: Result())
