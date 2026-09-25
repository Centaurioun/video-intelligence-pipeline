"""Adversarial binding closure for the REAL preview QC and verifier seams (W6b).

Repair of the generation-1 W6 root-cause family: a verifier must MEASURE the
source-byte identity rather than requiring the producer to DECLARE it inside an
artifact that cannot honestly carry it.

* QC seam: a caller-supplied ``measured_output_streams`` may only CONFIRM the
  verifier's own independent measurement.  Any disagreement, and any attempt to
  supply a measurement the verifier did not observe, BLOCKs with a distinct
  reason code.
* verifier seam: ``verify_preview`` independently hashes the named source bytes
  and binds that hash to the sealed authorization's ``source_sha256``.  An
  evidence artifact that omits ``source_bytes_sha256`` no longer skips the
  binding; a present-but-wrong declared value remains an additional cross-check.

Every fixture here is locally generated synthetic bytes or an in-memory
dataclass: no protected/archive media, no provider/model call, and no
production render.  A generated-media PASS proves technical behavior only and
is never visual or audio editorial observation.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from dataclasses import replace
from types import SimpleNamespace
from pathlib import Path

import pytest

from vip_fvs.real_preview_qc import TechnicalQC
from vip_fvs.real_preview_verifier import PreviewVerification, verify_preview

from tests.vip_fvs.adversarial.test_real_preview_verifier_qc import _authority, _sealed_artifact


_SEALED_STREAM = 2
_SEALED_TIMEBASE = (1, 1000)
_SEALED_INTERVAL = (100, 137)
_SOURCE_BYTES = b"synthetic-source-bytes"
_PTS_TICKS = (100, 137, 191)


def _source_probe_stdout() -> bytes:
    """A synthetic ffprobe payload for the sealed stream only."""
    return json.dumps({"streams": [{"index": _SEALED_STREAM, "codec_type": "video",
                                    "time_base": f"{_SEALED_TIMEBASE[0]}/{_SEALED_TIMEBASE[1]}"}]}).encode()


def _source_probe_runner(*args, **kwargs) -> SimpleNamespace:
    return SimpleNamespace(returncode=0, stdout=_source_probe_stdout(), stderr=b"")


def _sealed_case(tmp_path: Path, *, evidence: dict | None = None):
    """Build a synthetic source/output pair with a sealed plan and evidence file."""
    source, output = tmp_path / "generated-source.mp4", tmp_path / "generated-preview.mp4"
    source.write_bytes(_SOURCE_BYTES)
    output.write_bytes(b"synthetic-preview-bytes")
    plan, auth, evidence_path = _authority(tmp_path, source, pts=_PTS_TICKS)
    if evidence is not None:
        payload = json.dumps(evidence, sort_keys=True, separators=(",", ":")) + "\n"
        evidence_path.write_text(payload)
        refinement = plan.plan.pinned_refinements["ref-1"]
        refinement["evidence_digest"] = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
        refinement.pop("source_probe_artifact_ref", None)
        refinement.pop("source_probe_digest", None)
    # Synthetic executable stand-ins: the verifier re-hashes the declared tool
    # bytes and re-binds them to the sealed authorization, so both must exist.
    probe_tool = tmp_path / "ffprobe-stand-in"
    ffmpeg_tool = tmp_path / "ffmpeg-stand-in"
    probe_tool.write_bytes(b"synthetic-ffprobe-stand-in")
    ffmpeg_tool.write_bytes(b"synthetic-ffmpeg-stand-in")
    auth.ffprobe_tool_digest = hashlib.sha256(probe_tool.read_bytes()).hexdigest()
    auth.ffmpeg_tool_digest = hashlib.sha256(ffmpeg_tool.read_bytes()).hexdigest()
    artifact = replace(_sealed_artifact(source, output, plan, auth, attempt="producer-attempt"),
                       source_revision_id="rev-sealed",
                       selected_stream_index=_SEALED_STREAM,
                       source_timebase_num=_SEALED_TIMEBASE[0],
                       source_timebase_den=_SEALED_TIMEBASE[1],
                       source_start_pts=_SEALED_INTERVAL[0],
                       source_end_pts=_SEALED_INTERVAL[1],
                       ffprobe_tool={"path": str(probe_tool), "sha256": auth.ffprobe_tool_digest},
                       ffmpeg_tool={"path": str(ffmpeg_tool), "sha256": auth.ffmpeg_tool_digest})
    return artifact, plan, auth, evidence_path


def _verify(artifact, plan, auth, evidence_path, *, source_path=None):
    return verify_preview(artifact,
                          source_path=source_path if source_path is not None
                          else artifact.output_path.with_name("generated-source.mp4"),
                          attempt_id="attempt-1", plan_artifacts=plan, authorization=auth,
                          source_evidence_path=evidence_path, source_probe_runner=_source_probe_runner)


def _evidence_without_identity() -> dict:
    """Canonical probe-shaped evidence: raw ffprobe output carries no byte digest."""
    return {"stream_index": _SEALED_STREAM, "media_timescale": _SEALED_TIMEBASE[1],
            "pts_ticks": list(_PTS_TICKS)}


def _evidence_with_identity(source_sha256: str) -> dict:
    return {**_evidence_without_identity(), "source_bytes_sha256": source_sha256}


def _verification(*, measured_output_streams: int | None) -> PreviewVerification:
    """A PASS verifier result whose only interesting field is the observed stream count."""
    return PreviewVerification(
        status="PASS", attempt_id="attempt-1", source_sha256="s" * 64, output_sha256="o" * 64,
        source_byte_count=1, output_byte_count=1, artifact_id="v" * 64, checks=(),
        reason_codes=(), independent_of_producer=True, production_eligible=False,
        export_eligible=False, measured_output_streams=measured_output_streams,
        measured_output_timebase="1/1000", measured_output_duration_ticks=30,
        expected_output_duration_ticks=30,
    )


# --- QC: the verifier's measurement is the only authority -------------------------


def test_qc_blocks_caller_stream_count_that_contradicts_the_verifier_measurement():
    """A QC PASS may never contradict the independent measurement it consumes."""
    report = TechnicalQC.evaluate(_verification(measured_output_streams=3), measured_output_streams=1)
    assert report.status == "BLOCKED"
    assert "OUTPUT_STREAM_MEASUREMENT_CONTRADICTION" in report.reason_codes


def test_qc_confirmation_matching_the_verifier_measurement_is_unchanged():
    """A caller value equal to the verifier's own measurement is a no-op confirmation."""
    report = TechnicalQC.evaluate(_verification(measured_output_streams=1), measured_output_streams=1)
    assert report.status == "PASS"
    assert report.reason_codes == ()


def test_qc_blocks_caller_supplied_measurement_the_verifier_never_observed():
    """A caller cannot manufacture the independent measurement."""
    report = TechnicalQC.evaluate(_verification(measured_output_streams=None), measured_output_streams=1)
    assert report.status == "BLOCKED"
    assert "OUTPUT_STREAM_NOT_OBSERVED" in report.reason_codes
    assert "OUTPUT_STREAM_MEASUREMENT_CONTRADICTION" in report.reason_codes


# --- verifier: source-byte identity is MEASURED, not declared ---------------------


def test_verifier_measures_identity_when_evidence_omits_it(tmp_path: Path):
    """The production prepare->preview evidence shape (raw ffprobe) must verify.

    The pinned evidence artifact is the canonicalized RAW ffprobe payload, which
    cannot carry ``source_bytes_sha256``.  The verifier hashes the named source
    itself, so omission must not skip the binding.
    """
    source_sha = hashlib.sha256(_SOURCE_BYTES).hexdigest()
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path, evidence=_evidence_without_identity())
    assert "source_bytes_sha256" not in json.loads(evidence_path.read_text())
    assert auth.source_sha256 == source_sha
    verified = _verify(artifact, plan, auth, evidence_path)
    assert verified.status == "PASS"
    assert verified.source_sha256 == source_sha


def test_verifier_refuses_when_measured_source_bytes_contradict_authorization(tmp_path: Path):
    """The measured source hash must equal the authorization's source_sha256."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path, evidence=_evidence_without_identity())
    auth.source_sha256 = "0" * 64
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        _verify(artifact, plan, auth, evidence_path)


def test_verifier_refuses_declared_identity_that_disagrees_with_authorization(tmp_path: Path):
    """A present-but-wrong source_bytes_sha256 keeps its own reason code."""
    artifact, plan, auth, evidence_path = _sealed_case(
        tmp_path, evidence=_evidence_with_identity("0" * 64))
    assert auth.source_sha256 == hashlib.sha256(_SOURCE_BYTES).hexdigest()
    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        _verify(artifact, plan, auth, evidence_path)


def test_verifier_refuses_declared_identity_that_contradicts_measured_source_bytes(tmp_path: Path):
    """A declared identity agreeing with auth but not with measured bytes fails closed."""
    artifact, plan, auth, evidence_path = _sealed_case(
        tmp_path, evidence=_evidence_with_identity(hashlib.sha256(_SOURCE_BYTES).hexdigest()))
    # Tamper the named source AFTER the authorization/evidence were sealed: the
    # declared digest now agrees with the authorization but not with the bytes.
    artifact.output_path.with_name("generated-source.mp4").write_bytes(b"tampered-source-bytes")
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_MISMATCH"):
        _verify(artifact, plan, auth, evidence_path)


def test_verifier_fails_closed_when_source_bytes_are_not_measurable(tmp_path: Path):
    """An unreadable named source is a refusal, never a skipped binding."""
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path, evidence=_evidence_without_identity())
    missing = tmp_path / "absent-source.mp4"
    assert not missing.exists()
    with pytest.raises(ValueError, match="SOURCE_BYTES_IDENTITY_NOT_MEASURABLE"):
        _verify(artifact, plan, auth, evidence_path, source_path=missing)


# --- read-only CLI caller compatibility -------------------------------------------


def test_verifier_keeps_the_dead_strict_artifact_digests_parameter(tmp_path: Path):
    """The read-only CLI caller passes ``strict_artifact_digests=True``; keep it accept-don't-care."""
    assert "strict_artifact_digests" in inspect.signature(verify_preview).parameters
    artifact, plan, auth, evidence_path = _sealed_case(tmp_path, evidence=_evidence_without_identity())
    verified = verify_preview(artifact, source_path=artifact.output_path.with_name("generated-source.mp4"),
                              attempt_id="attempt-1", plan_artifacts=plan, authorization=auth,
                              source_evidence_path=evidence_path,
                              source_probe_runner=_source_probe_runner,
                              strict_artifact_digests=True)
    assert verified.status == "PASS"
