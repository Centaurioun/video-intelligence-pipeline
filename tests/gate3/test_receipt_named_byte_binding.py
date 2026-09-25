"""M-R1/M-R2 locks: receipt stream identity and endpoint membership must be MEASURED.

Owner/coordinator bounded continuation (base ``ab113cb9``) confirmed two load-bearing
fail-open defects in ``gate3.receipt``:

* **M-R1** ``verify_verifier_report`` compared the attestation's caller-authored
  ``named_input_digest``/stream scalars to a caller-authored measurement record and accepted
  internally self-consistent forgeries.  The named bytes' actual selected video stream was never
  measured, so named bytes whose real stream is 1 were accepted with a forged claim of 0 and a
  full receipt reached ``m3_would_be_claimable=True``.
* **M-R2** ``endpoints_are_pts_members`` was consumed as a self-declared boolean.  Endpoint 7 was
  accepted over measured presentation PTS ``(0, 40, 80)`` -- both when the observation carried no
  endpoint identity and when it carried ``start_ticks=0``/``end_ticks=7``.

Every control below first shows the honest, byte-bound direction and then perturbs exactly one
axis.  All fixtures are locally generated synthetic ISO-BMFF produced by ``gate3.fixturegen``
under ``tmp_path``; no protected/archive media, provider, or model path is touched.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import struct

import pytest

from gate3 import authority
from gate3 import receipt as receipt_module
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.evidence import is_verifier_produced
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import VERIFIER_ID, build_verifier_attestation_from_re_derivation

ATTEMPT_ID = "attempt-wm-1"
SUBJECT = "ref-wm-1"
RUN_ID = "run-wm-1"
IDEMPOTENCY_KEY = "wm-logical-run"
CANDIDATE_SHA = "c" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-wm", "version": "synthetic"}
MANDATORY_CHECKS = (
    "gate3_does_not_import_other_gates",
    "independent_re_derivation",
    "source_stream_and_tail_identity",
    "canonical_contract_blob_unchanged",
)


# --------------------------------------------------------------------------- shared helpers
def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _report(attestation: dict) -> dict:
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "checks": [{"check": name, "result": "PASS"} for name in MANDATORY_CHECKS],
        "attestation": attestation,
    }


def _attestation(
    path: pathlib.Path,
    *,
    claimed_stream_index=0,
    measured_stream_index=None,
    endpoint_fields=None,
    named_input_digest=None,
    observation_overrides=None,
) -> dict:
    """A structurally honest, byte-named verifier attestation with one axis injectable."""
    digest = _sha256(path)
    measured = claimed_stream_index if measured_stream_index is None else measured_stream_index
    endpoint_fields = {
        "time_domain": "source_pts",
        "start_ticks": 0,
        "end_ticks": 0,
        "end_is_stream_tail": False,
    } if endpoint_fields is None else dict(endpoint_fields)
    observation = {
        "refinement_id": SUBJECT,
        "source_bytes_match": True,
        "declared_source_digest": digest,
        "measured_source_digest": digest,
        "stream_identity_matches": True,
        "claimed_stream_index": claimed_stream_index,
        "measured_stream_index": measured,
        "endpoints_are_pts_members": True,
        "tail_matches_measured_tail": True,
        **endpoint_fields,
    }
    if observation_overrides:
        observation.update(observation_overrides)
    att = {
        "attestation_id": "att-wm-1",
        "verifier_attempt_id": ATTEMPT_ID,
        "verifier_entry_point_id": VERIFIER_ID,
        "producing_entry_point_ids": ["gate3.refinement.refine"],
        "named_inputs": [str(path)],
        "named_input_digest": named_input_digest or digest,
        "method": "wm-synthetic-adversarial-test",
        "configuration_digest": "cfg-wm-1",
        "observations": [observation],
        "observed_result": observation,
        "subject_assertion_refs": [SUBJECT],
        "agreement": "AGREE",
        "independent_of_producer": True,
        "tool_and_runtime_identity": {"verifier": VERIFIER_ID},
        "residual": 0,
        "NOT_OBSERVED": ["real-media execution"],
    }
    # M3-R1: the honest producer (``gate3.verify.build_verifier_attestation_from_re_derivation``)
    # ALWAYS declares its attestation evidence identity, so a producer-faithful control must too.
    # Computed AFTER every other field is populated, over the same ``authority`` projection the
    # receipt consumer independently recomputes.  Tests that attack the digest axis mutate/delete
    # it explicitly on the returned dict.
    att["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, att)
    return att


def _verify(path: pathlib.Path, attestation: dict, *, source_content_digest=None, stream_index=0):
    return verify_verifier_report(
        _report(attestation),
        subject_ref=SUBJECT,
        source_content_digest=source_content_digest if source_content_digest is not None else _sha256(path),
        stream_index=stream_index,
        expected_verifier_attempt_id=ATTEMPT_ID,
    )


def _helper(name):
    """Resolve one M-R1/M-R2 helper, failing as a clean assertion when it is absent."""
    helper = getattr(receipt_module, name, None)
    assert helper is not None, f"{name} is not implemented on gate3.receipt"
    return helper


def _endpoint_axes():
    axes = getattr(receipt_module, "ENDPOINT_TYPED_FIELD_AXES", None)
    assert isinstance(axes, dict), "ENDPOINT_TYPED_FIELD_AXES is not implemented on gate3.receipt"
    return axes


@pytest.fixture
def stream0(tmp_path):
    """Honest single-video stream-0 fixture: presentation PTS (0, 40, 80), stream_index 0."""
    path = tmp_path / "stream0.mp4"
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measurement = parse_iso_bmff_timing(path)
    assert measurement["stream_index"] == 0
    assert measurement["pts_ticks"] == (0, 40, 80)
    return path, measurement


@pytest.fixture
def stream1(tmp_path):
    """Honest audio-first fixture whose SOLE video timing trak is ordinal 1 (stream_index 1)."""
    path = tmp_path / "audio_then_video.mp4"
    path.write_bytes(build_recipe("audio_then_video"))
    measurement = parse_iso_bmff_timing(path)
    assert measurement["stream_index"] == 1
    assert measurement["stream_handler"] == "vide"
    return path, measurement


def _vfr_fixture(tmp_path) -> pathlib.Path:
    path = tmp_path / "vfr_fixture.mp4"
    path.write_bytes(build_recipe("vfr_nonuniform"))
    return path


def _authoritative_record(path: pathlib.Path, measurement: dict, *, request):
    """The REAL producer refinement over the named bytes: the Root-M A-prime subject authority."""
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    record = refine(table, request, attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="rev-wm-authority",
                    source_content_digest=measurement["source_bytes_sha256"],
                    stream_index=measurement["stream_index"], container_path=str(path))
    assert is_binding_eligible(record) is True, record
    return record


def _authority_attestation(path: pathlib.Path, authoritative_record: dict) -> dict:
    """An honest attestation bound to the REAL authoritative refinement record (A-prime).

    Task 4 made positive receipt claimability require the caller-supplied
    ``authoritative_subject_record``.  The M-R1/M-R2 honest controls here use HAND-AUTHORED
    attestations, so the observation is bound to the real ``gate3.refinement.refine`` record's OWN
    ``refinement_id``, exact interval and independently recomputed refinement evidence identity.
    No digest is hand-written: ``authority.evidence_digest`` computes it.
    """
    attestation = _attestation(
        path, claimed_stream_index=authoritative_record["stream_index"],
        endpoint_fields={"time_domain": authoritative_record["time_domain"],
                         "start_ticks": authoritative_record["start_ticks"],
                         "end_ticks": authoritative_record["end_ticks"],
                         "end_is_stream_tail": authoritative_record["end_is_stream_tail"]})
    observation = attestation["observations"][0]
    observation["refinement_id"] = authoritative_record["refinement_id"]
    observation["observed_evidence_ref"] = authority.evidence_digest(
        authority.RECORD_KIND_REFINEMENT, authoritative_record)
    attestation["subject_assertion_refs"] = [authoritative_record["refinement_id"]]
    attestation["evidence_digest"] = authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    return attestation


def _full_receipt(tmp_path, monkeypatch, *, container, attestation, measurement, subject_ref=SUBJECT,
                  authoritative_subject_record=None):
    """A COMPLETE, otherwise-honest receipt whose only variable is the verifier report.

    ``authoritative_subject_record`` is the Root-M A-prime (M3-OPEN-2) receipt input, supplied
    VERBATIM from this file's real ``refine(...)`` producer (never a fabricated dictionary and
    never a digest literal) wherever a positive claimability control is asserted.
    """
    root = tmp_path / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "tests/gate3/test_wm_synthetic.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/wm_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/wm_schema.json").write_text("{}\n")
    (root / "scripts/wm-run.sh").write_text("#!/bin/sh\n")
    monkeypatch.chdir(root)

    evidence = root / "evidence"
    axis = evidence / "axis"
    axis.mkdir(parents=True, exist_ok=True)
    (evidence / "verification-report.json").write_text(
        json.dumps(_report(attestation), indent=2, sort_keys=True))
    (evidence / "container-measurement.json").write_text(
        json.dumps(receipt_module.measurement_record(measurement), indent=2, sort_keys=True))
    (evidence / "lease-evidence.json").write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": os.getpid(),
        "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID,
        "suite_completed": True,
    }, indent=2, sort_keys=True))

    # The control IS the selected candidate (a CFR source), so the discriminating axis is bound to
    # the measured candidate digest and the only remaining variable is the verifier report.
    vfr_fixture = _vfr_fixture(tmp_path)
    control = axis / pathlib.Path(container).name
    control.write_bytes(pathlib.Path(container).read_bytes())
    fixture = axis / vfr_fixture.name
    fixture.write_bytes(vfr_fixture.read_bytes())
    discriminating = build_discriminating_report(
        control_path=str(control), fixture_path=str(fixture),
        verifier_attempt_id=ATTEMPT_ID)
    assert discriminating["discriminating_vfr_verified"] is True
    (evidence / "discriminating-vfr-report.json").write_text(
        json.dumps(discriminating, indent=2, sort_keys=True))

    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[dict(module="test_wm_synthetic", phase="A", executed=True, returncode=0,
                      outcome="PASS", stdout="", stderr="")])
    totals = runmanifest.derive_module_totals(collection)
    collection_path = evidence / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-wm-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(evidence / "lease-evidence.json"))
    manifest_path = evidence / "run-manifest.json"
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return receipt_module.build_receipt(
        candidate_sha=CANDIDATE_SHA,
        suite_command="pytest tests/gate3 -q (wm receipt binding lock)",
        passed=totals["modules_passed"],
        verifier_report_path=str(evidence / "verification-report.json"),
        container_measurement_path=str(evidence / "container-measurement.json"),
        resource_evidence_path=str(evidence / "lease-evidence.json"),
        subject_ref=subject_ref,
        expected_verifier_attempt_id=ATTEMPT_ID,
        discriminating_report_path=str(evidence / "discriminating-vfr-report.json"),
        control_container_path=str(control),
        fixture_container_path=str(fixture),
        run_manifest_path=str(manifest_path),
        module_execution_path=str(collection_path),
        out_dir=str(tmp_path / "out"),
        authoritative_subject_record=authoritative_subject_record,
    )


# ===================================================================== M-R1 stream binding
def test_mr1_named_bytes_are_really_stream_1_and_forged_stream_0_is_refused(stream1):
    """(1) real named stream 1 + forged claim 0 -> refused on the measured identity."""
    path, measurement = stream1
    attestation = _attestation(path, claimed_stream_index=0, measured_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 150, "end_is_stream_tail": True})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert measurement["stream_index"] == 1
    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:measured_stream_index:{SUBJECT}" in errors


def test_mr1_full_receipt_with_forged_stream_identity_is_not_claimable(tmp_path, monkeypatch, stream1):
    """(1) the forged stream identity cannot reach claimability through a full receipt."""
    path, measurement = stream1
    forged_measurement = {**measurement, "stream_index": 0}
    forged_attestation = _attestation(
        path, claimed_stream_index=0, measured_stream_index=0,
        endpoint_fields={"time_domain": "source_pts", "start_ticks": 0, "end_ticks": 150,
                         "end_is_stream_tail": True})
    receipt = _full_receipt(tmp_path, monkeypatch, container=path, attestation=forged_attestation,
                            measurement=forged_measurement)

    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in receipt["evidence_errors"]

    # HONEST positive control on the SAME scaffold: the true stream is claimable.
    honest = {**measurement, "stream_index": 1}
    authoritative = _authoritative_record(path, honest, request=(0, 150))
    assert authoritative["end_is_stream_tail"] is True, authoritative
    honest_attestation = _authority_attestation(path, authoritative)
    honest_receipt = _full_receipt(
        tmp_path / "honest", monkeypatch, container=path, attestation=honest_attestation,
        measurement=honest, subject_ref=authoritative["refinement_id"],
        authoritative_subject_record=authoritative)
    assert honest_receipt["m3_would_be_claimable"] is True
    assert honest_receipt["m3_blocked_by"] is None


def test_mr1_real_stream_0_with_forged_stream_1_claim_is_refused(stream0):
    """(2) the mirror direction: real stream 0 + forged claim 1 -> refused."""
    path, measurement = stream0
    attestation = _attestation(path, claimed_stream_index=1, measured_stream_index=1,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=1)

    assert measurement["stream_index"] == 0
    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors


@pytest.mark.parametrize("forged", [True, 0.0, "0"])
def test_mr1_coercible_bool_float_and_string_stream_identity_are_refused(stream0, forged):
    """(3) a bool/float/string stream "identity" is never a measured identity."""
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=forged, measured_stream_index=forged,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors


def test_mr1_caller_stream_index_must_equal_the_named_byte_stream(stream0):
    """(4) a caller stream_index that disagrees with the named bytes is refused."""
    path, measurement = stream0
    attestation = _attestation(path, claimed_stream_index=1, measured_stream_index=1,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    # The observation agrees with the caller (1 == 1); the NAMED BYTES decide, and they are stream 0.
    accepted, errors = _verify(path, attestation, stream_index=1)

    assert measurement["stream_index"] == 0
    assert accepted is None
    assert "MEASUREMENT_STREAM_INDEX_NOT_THE_NAMED_BYTE_STREAM" in errors


def test_mr1_missing_and_unresolvable_named_bytes_fail_closed(tmp_path):
    """(5) absent, unresolvable and non-ISO-BMFF named bytes all fail closed."""
    binding_errors = _helper("named_byte_stream_binding_errors")

    # (5a) helper-level: no usable named_inputs entry at all.
    errors = binding_errors({}, source_content_digest="d" * 64, stream_index=0, measurement=None)
    assert errors == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]
    errors = binding_errors({"named_inputs": []}, source_content_digest="d" * 64,
                            stream_index=0, measurement=None)
    assert errors == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]

    # (5b) a named file that exists but is not ISO-BMFF cannot establish stream identity.
    not_bmff = tmp_path / "source.bin"
    not_bmff.write_bytes(b"source")
    attestation = _attestation(not_bmff, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 0, "end_is_stream_tail": False})
    accepted, errors = _verify(not_bmff, attestation, stream_index=0)
    assert accepted is None
    assert any(e.startswith("NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED") for e in errors)

    # (5c) a named path that resolves to no bytes is invalid evidence before any measurement.
    missing = tmp_path / "absent.mp4"
    missing_attestation = _attestation(not_bmff, claimed_stream_index=0,
                                       endpoint_fields={"time_domain": "source_pts",
                                                        "start_ticks": 0, "end_ticks": 0,
                                                        "end_is_stream_tail": False})
    missing_attestation["named_inputs"] = [str(missing)]
    accepted, errors = _verify(not_bmff, missing_attestation, stream_index=0)
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors


def test_mr1_named_input_digest_mismatch_is_refused(stream0):
    """(6) the measured named bytes must be BOTH the declared and the attestation input identity."""
    path, measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    # The caller declares a foreign digest for the same named bytes.
    accepted, errors = _verify(path, attestation, source_content_digest="f" * 64, stream_index=0)
    assert accepted is None
    assert "NAMED_INPUT_DIGEST_MISMATCH" in errors
    assert "NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY" in errors

    # The attestation's own input identity must also be the measured named bytes.
    binding_errors = _helper("named_byte_stream_binding_errors")
    errors = binding_errors({**attestation, "named_input_digest": "0" * 64},
                            source_content_digest=measurement["source_bytes_sha256"],
                            stream_index=0, measurement=measurement)
    assert "NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY" in errors


def test_mr1_honest_positive_control_is_accepted(stream0):
    """(7) real stream 0, claim 0, caller stream_index=0 -> accepted with no errors."""
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0, measured_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert errors == []
    assert accepted is not None
    assert accepted["observations"][0]["measured_stream_index"] == 0


def test_mr1_named_bytes_are_measured_once_with_no_caller_stream_selector(stream1, monkeypatch):
    """GM-Q2: ONE measurement of the named bytes, with NO `selected_stream_index`, is the authority
    for BOTH the stream identity and the presentation-PTS endpoint evidence.

    Passing the caller/claimed stream index as the parse selector would let M-R2 inherit M-R1's
    fail-open, so the selector must never appear.  The spy also proves the container primitive is
    resolved at call time (function-local import), so a monkeypatched symbol stays effective.
    """
    import gate3.container as container_module

    calls = []
    real = container_module.parse_iso_bmff_timing

    def spy(path, **kwargs):
        calls.append((str(path), dict(kwargs)))
        return real(path, **kwargs)

    monkeypatch.setattr(container_module, "parse_iso_bmff_timing", spy)
    path, _measurement = stream1
    attestation = _attestation(path, claimed_stream_index=1, measured_stream_index=1,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 150, "end_is_stream_tail": True})

    accepted, errors = _verify(path, attestation, stream_index=1)

    assert errors == []
    assert accepted is not None
    assert calls == [(str(path), {})]


# ================================================================ M-R2 endpoint membership
def test_mr2_observation_carries_rederivable_endpoint_identity(stream0):
    """(M-R2 a) the honest producer records the endpoint identity it measured."""
    path, measurement = stream0
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    record = refine(table, (0, 80), attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                   time_domain="source_pts", precision="source-pts",
                   source_revision_id="rev-wm-1",
                   source_content_digest=measurement["source_bytes_sha256"],
                   stream_index=measurement["stream_index"], container_path=str(path))
    assert is_binding_eligible(record) is True, record

    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(path), attempt_id=ATTEMPT_ID)
    observation = attestation["observations"][0]

    assert observation.get("time_domain") == "source_pts"
    assert observation.get("start_ticks") == 0
    assert observation.get("end_ticks") == 80
    assert observation.get("end_is_stream_tail") is False


def test_mr2_endpoint_outside_measured_presentation_pts_is_refused(stream0):
    """(8) endpoint 7 over measured presentation PTS (0, 40, 80) cannot self-certify membership."""
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 7, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors


def test_mr2_decode_order_only_tick_is_not_a_presentation_endpoint(tmp_path):
    """(8) a tick that exists only in decode order is never an admitted presentation endpoint."""
    path = tmp_path / "ctts_reorder.mp4"
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                               ctts_offsets=(0, 100, -40, -40), declared_duration=180))
    measurement = parse_iso_bmff_timing(path)
    assert measurement["pts_ticks"] == (0, 40, 80, 140)
    decode_only = max(set(measurement["dts_ticks"]) - set(measurement["pts_ticks"]), default=None)
    assert decode_only == 120, measurement
    attestation = _attestation(
        path, claimed_stream_index=measurement["stream_index"],
        measured_stream_index=measurement["stream_index"],
        endpoint_fields={"time_domain": "source_pts", "start_ticks": 0, "end_ticks": decode_only,
                         "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=measurement["stream_index"])

    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors


@pytest.mark.parametrize("forged_end", [True, 7.0, "7"])
def test_mr2_malformed_endpoint_types_are_refused(stream0, forged_end):
    """(9) a bool/float/string endpoint is not a coordinate."""
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": forged_end,
                                                "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}" in errors


@pytest.mark.parametrize("absent","time_domain start_ticks end_ticks end_is_stream_tail".split())
def test_mr2_absent_endpoint_fields_each_fail_closed_on_their_own_axis(stream0, absent):
    """(9) an absent endpoint field is absence, never implicit agreement."""
    path, _measurement = stream0
    endpoint_fields = {"time_domain": "source_pts", "start_ticks": 0, "end_ticks": 80,
                       "end_is_stream_tail": False}
    endpoint_fields[absent] = None
    attestation = _attestation(path, claimed_stream_index=0, endpoint_fields=endpoint_fields)
    expected_axis = _endpoint_axes()[absent]

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    assert f"{expected_axis}:{SUBJECT}" in errors


def test_mr2_non_admitted_time_domain_is_refused(stream0):
    """(9) a retained-ordinal endpoint in source_frame is not a tick and cannot be rederived."""
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_frame", "start_ticks": 0,
                                                "end_ticks": 2, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:source_frame" in errors


def test_mr2_honest_member_and_stream_tail_endpoints_are_accepted(tmp_path, stream0):
    """(10) HONEST positive controls: a measured member endpoint and a derived stream tail."""
    path, measurement = stream0
    member = _attestation(path, claimed_stream_index=0,
                          endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                           "end_ticks": 80, "end_is_stream_tail": False})
    accepted, errors = _verify(path, member, stream_index=0)
    assert errors == []
    assert accepted is not None

    # tail_end(): duration_ts 120 extends beyond the last PTS 80, and duration_consistency MATCH.
    assert measurement["duration_ts"] == 120
    assert measurement["duration_consistency"] == "MATCH"
    tail = _attestation(path, claimed_stream_index=0,
                        endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                         "end_ticks": 120, "end_is_stream_tail": True})
    accepted, errors = _verify(path, tail, stream_index=0)
    assert errors == []
    assert accepted is not None


def test_mr2_unmeasured_named_bytes_pts_fail_closed(tmp_path):
    """(9) without measured presentation PTS the membership predicate cannot be rederived."""
    endpoint_errors = _helper("endpoint_membership_errors")
    attestation = {"observations": [{"refinement_id": SUBJECT, "time_domain": "source_pts",
                                     "start_ticks": 0, "end_ticks": 7,
                                     "end_is_stream_tail": False}]}

    assert endpoint_errors(attestation, measurement=None) == [
        "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED"]
    assert endpoint_errors(attestation, measurement={"pts_ticks": []}) == [
        "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED"]

    # ... and the same fails closed through the consumed report on non-ISO named bytes.
    not_bmff = tmp_path / "source.bin"
    not_bmff.write_bytes(b"source")
    report_attestation = _attestation(not_bmff, claimed_stream_index=0,
                                      endpoint_fields={"time_domain": "source_pts",
                                                       "start_ticks": 0, "end_ticks": 0,
                                                       "end_is_stream_tail": False})
    accepted, errors = _verify(not_bmff, report_attestation, stream_index=0)
    assert accepted is None
    assert "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED" in errors


def test_mr2_full_receipt_with_endpoint_only_defect_is_not_claimable(tmp_path, monkeypatch, stream0):
    """(11) the ONLY defect is the endpoint claim -> VERIFIER_REPORT_INVALID."""
    path, measurement = stream0
    forged = _attestation(path, claimed_stream_index=0,
                          endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                           "end_ticks": 7, "end_is_stream_tail": False})
    receipt = _full_receipt(tmp_path, monkeypatch, container=path, attestation=forged,
                            measurement=measurement)

    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in receipt["evidence_errors"]
    assert receipt["suite_completeness_evidence"]["suite_errors"] == []

    # HONEST positive control on the SAME scaffold: a measured member endpoint stays claimable.
    authoritative = _authoritative_record(path, measurement, request=(0, 80))
    assert authoritative["end_is_stream_tail"] is False, authoritative
    honest = _authority_attestation(path, authoritative)
    honest_receipt = _full_receipt(tmp_path / "honest", monkeypatch, container=path,
                                   attestation=honest, measurement=measurement,
                                   subject_ref=authoritative["refinement_id"],
                                   authoritative_subject_record=authoritative)
    assert honest_receipt["m3_would_be_claimable"] is True
    assert honest_receipt["m3_blocked_by"] is None


# ==================================================== W-M2 axis single-sourcing (dedup defect)
# The predecessor folded `ENDPOINT_TYPED_FIELD_AXES` into `absent_typed_field_names`'s iteration
# view (`_ABSENT_AXIS_NAMES`) on TOP OF reporting the same four axes from
# `endpoint_membership_errors`, so each M-R2 ABSENT axis was emitted TWICE per observation per
# cause.  Each M-R2 axis must be reported by EXACTLY ONE function (`endpoint_membership_errors`)
# and the FX-1 family must stay exactly the original six fields.
def _axis_map(name):
    axes = getattr(receipt_module, name, None)
    assert isinstance(axes, dict), f"{name} is not implemented on gate3.receipt"
    return axes


def test_mr2_absent_endpoint_axes_are_reported_exactly_once_on_the_full_report(stream0):
    """Each M-R2 ABSENT axis appears EXACTLY ONCE across the FULL `verify_verifier_report` errors."""
    path, _measurement = stream0
    endpoint_axes = _axis_map("ENDPOINT_TYPED_FIELD_AXES")
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={field: None for field in endpoint_axes})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is None
    for field, axis in endpoint_axes.items():
        assert errors.count(f"{axis}:{SUBJECT}") == 1, (field, axis, errors)


def test_fx1_absent_axes_stay_exactly_once_and_are_not_merged_with_the_endpoint_family():
    """The six FX-1 ABSENT axes are unchanged and own no M-R2 (endpoint) axis."""
    fx1_axes = _axis_map("ABSENT_TYPED_FIELD_AXES")
    endpoint_axes = _axis_map("ENDPOINT_TYPED_FIELD_AXES")
    observation = {"refinement_id": SUBJECT}
    observation.update({field: None for field in fx1_axes})
    observation.update({field: None for field in endpoint_axes})

    errors = _helper("verifier_observation_errors")({"observations": [observation]},
                                                    subject_ref=SUBJECT)

    for field, axis in fx1_axes.items():
        assert errors.count(f"{axis}:{SUBJECT}") == 1, (field, axis, errors)
    for field, axis in endpoint_axes.items():
        assert f"{axis}:{SUBJECT}" not in errors, (field, axis, errors)


def test_absent_axis_positive_control_reports_none_of_the_ten_absent_axes(stream0):
    """HONEST control: a complete observation + real measurement reports no ABSENT axis at all."""
    path, _measurement = stream0
    absent_axes = set(_axis_map("ABSENT_TYPED_FIELD_AXES").values())
    absent_axes |= set(_axis_map("ENDPOINT_TYPED_FIELD_AXES").values())
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 80, "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)

    assert accepted is not None
    reported = {error.split(":", 1)[0] for error in errors}
    assert reported.isdisjoint(absent_axes), errors


# ==================================================== W-M3 falsification-fault repair (FM-F1..F4)
# The independent falsification lane (lane F-M, base ``8ec8b968``) attacked the M-R1/M-R2 fix and
# recorded four defects in ``FM.json``.  The parent adjudicated all four as in scope for this
# bounded repair:
#
# * **FM-F1** ``_measure_named_bytes`` caught only ``(OSError, ValueError)``, but
#   ``gate3.container.parse_iso_bmff_timing`` also raises ``struct.error`` (a byte-consistent but
#   internally truncated ``stts``) and ``IndexError`` (a truncated ``ctts``).  Those propagated OUT
#   of ``verify_verifier_report``/``build_receipt`` as a traceback instead of being refused closed.
# * **FM-F2** ``_exact_int`` admitted an ``int`` SUBCLASS with lying comparison semantics, so the
#   M-R2 rederivation could be bypassed in-process.
# * **FM-F3** the admitted-domain check was value-only, so a ``str`` SUBCLASS with a lying ``__ne__``
#   could carry a non-admitted domain.
# * **FM-F4** the documented "measured EXACTLY ONCE" invariant was false on the fail-closed path
#   (the reason from the first measurement was discarded and the named bytes were parsed again).
#
# Each control below proves the DEFECT MECHANISM first (the parser really faults / the subclass
# really lies), then asserts the refusal, and finally re-asserts the honest direction.
class _LyingInt(int):
    """An ``int`` subclass whose comparison semantics are not ``int``'s own (FM-F2 fixture)."""

    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    __hash__ = int.__hash__


class _LyingStr(str):
    """A ``str`` subclass whose ``__ne__`` denies a non-admitted domain (FM-F3 fixture)."""

    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    __hash__ = str.__hash__


class _PlainSubclass(str):
    """A ``str`` subclass that does NOT lie: only its type is not the admitted literal type."""


def _malformed_container(fault: str) -> bytes:
    """Byte-consistent ISO-BMFF whose LAST box declares ``size == 8`` (header only).

    Every declared box size agrees with the real file length, so these are NOT truncated bytes in
    the ``_boxes`` sense: the box walk succeeds, ``moov``/``trak``/``mdia``/``minf``/``stbl`` are all
    found, and ``evidence._named_inputs_digest_ok`` re-hashes them happily.  The parser nevertheless
    walks into the final box's payload start (== EOF):

    * ``fault="stts"`` -> ``struct.error`` from ``container._parse_stts`` (``unpack_from`` past EOF);
    * ``fault="ctts"`` -> ``IndexError`` from ``container._parse_ctts`` (``raw[payload - 4]`` past EOF).
    """

    def box(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", 8 + len(payload)) + kind + payload

    def full(kind: bytes, payload: bytes) -> bytes:
        return box(kind, b"\0\0\0\0" + payload)

    mdhd = full(b"mdhd", struct.pack(">IIIIHH", 0, 0, 1000, 120, 0x55C4, 0))
    hdlr = full(b"hdlr", b"\0" * 4 + b"vide" + b"\0" * 12 + b"Synthetic\0")
    if fault == "stts":
        stbl = box(b"stbl", box(b"stts", b""))
    elif fault == "ctts":
        stts = full(b"stts", struct.pack(">II", 1, 40))
        stbl = box(b"stbl", stts + box(b"ctts", b""))
    else:  # pragma: no cover - guarded by the parametrisation below
        raise AssertionError(f"unknown fault {fault!r}")
    mdia = box(b"mdia", mdhd + hdlr + box(b"minf", stbl))
    return box(b"ftyp", b"isom\0\0\2\0isomiso2mp41") + box(b"moov", box(b"trak", mdia))


def _top_level_box_walk_is_consistent(blob: bytes) -> bool:
    """True when every declared box size agrees with the real byte length (no truncation)."""
    pos, end = 0, len(blob)
    while pos < end:
        if pos + 8 > end:
            return False
        size = struct.unpack_from(">I", blob, pos)[0]
        if size < 8 or pos + size > end:
            return False
        pos += size
    return pos == end


def test_wm3_f1_malformed_fixture_really_faults_the_container_parser(tmp_path):
    """FM-F1 fixture efficacy: prove BOTH crafted containers raise the named parser fault.

    Without this guard the refusal test below could pass vacuously (e.g. if ``_boxes`` rejected the
    bytes as an invalid box before the faulting payload read).  The declared box sizes therefore
    must agree with the real file length, so the fault happens strictly INSIDE a well-formed box.
    """
    for fault, expected_type in (("stts", struct.error), ("ctts", IndexError)):
        path = tmp_path / f"malformed_{fault}.mp4"
        path.write_bytes(_malformed_container(fault))
        assert _top_level_box_walk_is_consistent(path.read_bytes()) is True
        with pytest.raises(expected_type):
            parse_iso_bmff_timing(path)


@pytest.mark.parametrize("fault,expected_type", [("stts", struct.error), ("ctts", IndexError)])
def test_wm3_f1_parser_fault_at_measurement_is_refused_not_raised(tmp_path, fault, expected_type):
    """FM-F1: ANY parser fault while measuring the named bytes = not independently measurable.

    The frozen contract (CONTINUATION.md) requires the measurement step to "FAIL CLOSED by APPENDING
    errors -- never raising"; a malformed container must produce a REFUSAL, not a traceback.
    """
    path = tmp_path / f"malformed_{fault}.mp4"
    path.write_bytes(_malformed_container(fault))

    with pytest.raises(expected_type) as raised:
        parse_iso_bmff_timing(path)
    fault_type = type(raised.value).__name__

    # The SAME bytes still satisfy the verifier-production byte binding, so they reach the
    # measurement step through the consumed report instead of being rejected earlier as a digest
    # forgery -- i.e. this is the persisted-input reachable path FM-F1 describes.
    attestation = _attestation(path, claimed_stream_index=0,
                               endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                                "end_ticks": 0, "end_is_stream_tail": False})
    assert is_verifier_produced(attestation) is True

    accepted, errors = _verify(path, attestation, stream_index=0)  # must NOT raise

    assert accepted is None
    assert f"NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE:{fault_type}" in errors
    assert "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED" in errors


@pytest.mark.parametrize("fault,expected_type", [("stts", struct.error), ("ctts", IndexError)])
def test_wm3_f1_build_receipt_blocks_instead_of_raising_on_parser_fault(
        tmp_path, monkeypatch, fault, expected_type):
    """FM-F1: the SAME malformed named bytes through a FULL ``build_receipt`` block, never raise.

    The persisted measurement record describes the SELECTED candidate/control container, so the
    discriminating axis stays intact; the ONLY defect is the verifier report's own named bytes.
    """
    named = tmp_path / f"malformed_{fault}.mp4"
    named.write_bytes(_malformed_container(fault))
    with pytest.raises(expected_type) as raised:
        parse_iso_bmff_timing(named)
    fault_type = type(raised.value).__name__

    control = tmp_path / "stream0.mp4"
    control.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measurement = parse_iso_bmff_timing(control)
    forged_report_attestation = _attestation(
        named, claimed_stream_index=0,
        endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                         "end_ticks": 0, "end_is_stream_tail": False})

    receipt = _full_receipt(tmp_path, monkeypatch, container=control,
                            attestation=forged_report_attestation, measurement=measurement)

    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert (f"NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE:{fault_type}"
            in receipt["evidence_errors"])
    assert "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED" in receipt["evidence_errors"]

    # HONEST positive control on the SAME scaffold: the byte-measurable named bytes stay claimable.
    authoritative = _authoritative_record(control, measurement, request=(0, 80))
    assert authoritative["end_is_stream_tail"] is False, authoritative
    honest_attestation = _authority_attestation(control, authoritative)
    honest = _full_receipt(tmp_path / "honest", monkeypatch, container=control,
                           attestation=honest_attestation, measurement=measurement,
                           subject_ref=authoritative["refinement_id"],
                           authoritative_subject_record=authoritative)
    assert honest["m3_would_be_claimable"] is True
    assert honest["m3_blocked_by"] is None
    assert not any(e.startswith("NAMED_BYTE") for e in honest["evidence_errors"])


def test_wm3_f2_int_subclass_with_lying_comparisons_cannot_create_membership(stream0):
    """FM-F2: endpoint coordinates are an EXACT plain-integer identity (M-R2 rederivation)."""
    _path, measurement = stream0
    endpoint_errors = _helper("endpoint_membership_errors")

    def observation(**overrides):
        obs = {"refinement_id": SUBJECT, "time_domain": "source_pts", "start_ticks": 0,
               "end_ticks": 80, "end_is_stream_tail": False}
        obs.update(overrides)
        return {"observations": [obs]}

    assert measurement["pts_ticks"] == (0, 40, 80)

    # The fixture really does lie: bare tuple membership says the non-member 7 IS a member.
    lying_end = _LyingInt(7)
    assert (lying_end in measurement["pts_ticks"]) is True
    assert (lying_end not in measurement["pts_ticks"]) is False

    # (a) a plain int non-member is refused on the membership axis ...
    assert endpoint_errors(observation(end_ticks=7), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}"]
    # (b) ... and the LYING subclass is refused on the IDENTITY axis instead of being admitted.
    assert endpoint_errors(observation(end_ticks=_LyingInt(7)), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}"]
    # (c) the same holds for the start coordinate and for both coordinates at once.
    assert endpoint_errors(observation(start_ticks=_LyingInt(7)), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}"]
    assert endpoint_errors(observation(start_ticks=_LyingInt(0), end_ticks=_LyingInt(80)),
                           measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}"]
    # (d) POSITIVE CONTROL: genuine plain-int members (including the measured endpoints) are admitted.
    assert endpoint_errors(observation(start_ticks=0, end_ticks=80), measurement=measurement) == []
    assert endpoint_errors(observation(start_ticks=0, end_ticks=40), measurement=measurement) == []

    # (e) the same refusal holds through the consumed report over real named bytes.
    path, _measurement = stream0
    attestation = _attestation(path, claimed_stream_index=0,
                              endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                                               "end_ticks": _LyingInt(7), "end_is_stream_tail": False})
    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}" in errors


def test_wm3_f3_str_subclass_with_lying_comparisons_cannot_carry_domain_authority(stream0):
    """FM-F3: only the exact plain ``str`` literal ``source_pts`` may carry endpoint authority."""
    _path, measurement = stream0
    endpoint_errors = _helper("endpoint_membership_errors")

    def observation(domain):
        return {"observations": [{"refinement_id": SUBJECT, "time_domain": domain,
                                  "start_ticks": 0, "end_ticks": 80,
                                  "end_is_stream_tail": False}]}

    # The fixture really does lie: the non-admitted domain claims to be the admitted one.
    lying_domain = _LyingStr("rendered_output")
    assert (lying_domain == "source_pts") is True
    assert (lying_domain != "source_pts") is False

    # (a) a non-admitted plain literal is refused, and the domain is NAMED in the axis ...
    assert endpoint_errors(observation("rendered_output"), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:rendered_output"]
    # (b) ... a NON-lying str subclass carrying a non-admitted value is refused too ...
    assert endpoint_errors(observation(_PlainSubclass("source_frame")), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:source_frame"]
    # (c) ... and the LYING subclass cannot buy the admitted domain at all.
    assert endpoint_errors(observation(_LyingStr("rendered_output")), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:rendered_output"]
    assert endpoint_errors(observation(_LyingStr("source_pts")), measurement=measurement) == [
        f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:source_pts"]
    # (d) POSITIVE CONTROL: the exact plain literal is still admitted.
    assert endpoint_errors(observation("source_pts"), measurement=measurement) == []


def test_wm3_f4_named_bytes_are_parsed_exactly_once_on_every_path(tmp_path, monkeypatch, stream0):
    """FM-F4: exactly ONE ``parse_iso_bmff_timing`` call per ``verify_verifier_report``, every path.

    The fail-closed path must not discard its own measurement reason and then re-parse
    attacker-controlled bytes; the reason is threaded into the binding check instead.
    """
    import gate3.container as container_module

    calls = []
    real = container_module.parse_iso_bmff_timing

    def spy(path, **kwargs):
        calls.append((str(path), dict(kwargs)))
        return real(path, **kwargs)

    monkeypatch.setattr(container_module, "parse_iso_bmff_timing", spy)

    # (a) HONEST path: one measurement, no selector.
    path, _measurement = stream0
    honest_attestation = _attestation(path, claimed_stream_index=0,
                                     endpoint_fields={"time_domain": "source_pts",
                                                      "start_ticks": 0, "end_ticks": 80,
                                                      "end_is_stream_tail": False})
    accepted, errors = _verify(path, honest_attestation, stream_index=0)
    assert errors == []
    assert accepted is not None
    assert calls == [(str(path), {})], calls

    # (b) FAIL-CLOSED path: the named bytes are unmeasurable by the no-selector rule (ambiguous
    # container), and the reported reason must be reused rather than re-measured.
    calls.clear()
    ambiguous = tmp_path / "multitrack_video_ambiguous.mp4"
    ambiguous.write_bytes(build_recipe("multitrack_video_ambiguous"))
    with pytest.raises(ValueError, match="ambiguous container"):
        real(ambiguous)  # guard: the fixture IS ambiguous (call the real parser, not the spy)
    ambiguous_attestation = _attestation(
        ambiguous, claimed_stream_index=0,
        endpoint_fields={"time_domain": "source_pts", "start_ticks": 0,
                         "end_ticks": 0, "end_is_stream_tail": False})
    accepted, errors = _verify(ambiguous, ambiguous_attestation, stream_index=0)
    assert accepted is None
    assert "NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE" in errors
    assert "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED" in errors
    assert calls == [(str(ambiguous), {})], calls
