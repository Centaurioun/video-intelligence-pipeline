"""FRESH FALSIFICATION (lane F-M): attack the M-R1/M-R2 receipt binding repair.

This file was written by a lane that did NOT author the fix.  It attacks the frozen repair at
``src/gate3/receipt.py`` (``_measure_named_bytes``, ``named_byte_stream_binding_errors``,
``endpoint_membership_errors``, ``_tail_end_rederived`` and their wiring inside
``verify_verifier_report``) and ``src/gate3/verify.py::_re_derive``.

Every lock below is a NEGATIVE (attack must be refused) or a POSITIVE CONTROL (the honest
direction must be accepted).  Every negative lock carries a guard-satisfying positive control in
the same test, so a test cannot pass merely because the whole surface refuses everything.

All media is locally generated synthetic ISO-BMFF from ``gate3.fixturegen`` under ``tmp_path``.
No protected/archive media, provider, model, or production render path is touched.

FINDINGS (attacks that SUCCEEDED against the repair).  They are deliberately NOT locked as
refusals, because locking the observed behaviour would enshrine the defect; they are recorded in
``.orchestration/.../goals/root-m/lanes/FM.json`` instead:

  F1 (MEDIUM, persisted-input reachable): ``_measure_named_bytes`` catches only
     ``(OSError, ValueError)`` (receipt.py:130-132), but ``gate3.container.parse_iso_bmff_timing``
     raises ``struct.error`` for a byte-consistent-but-internally-truncated ``stts`` box
     (container.py:92) and ``IndexError`` for a truncated ``ctts`` box (container.py:104).  A file
     whose box sizes all agree with its own length but whose last box has no payload therefore
     makes ``verify_verifier_report`` / ``build_receipt`` RAISE instead of returning a fail-closed
     refusal -- a contract violation of the repair's own "fails closed by APPENDING errors, never
     raising" rule, reachable from a persisted verifier report because ``is_verifier_produced``
     merely re-hashes the same bytes.  Reproduction:

         def box(k, p): return struct.pack(">I", 8 + len(p)) + k + p
         def full(k, p): return box(k, b"\\0\\0\\0\\0" + p)
         mdhd = full(b"mdhd", struct.pack(">IIIIHH", 0, 0, 1000, 120, 0x55C4, 0))
         hdlr = full(b"hdlr", b"\\0" * 4 + b"vide" + b"\\0" * 12 + b"Synthetic\\0")
         stts_empty = box(b"stts", b"")            # size 8, payload start == EOF
         mdia = box(b"mdia", mdhd + hdlr + box(b"minf", box(b"stbl", stts_empty)))
         blob = box(b"ftyp", b"isom\\0\\0\\2\\0isomiso2mp41") + box(b"moov", box(b"trak", mdia))
         # -> gate3.container.parse_iso_bmff_timing(path) raises struct.error
         # -> verify_verifier_report(<verifier-produced attestation naming that path>, ...) raises

  F2 (LOW, in-process only): ``_exact_int`` admits ``int`` SUBCLASSES, and membership is decided
     by ``start not in pts`` / ``end not in pts`` (receipt.py:214-222).  An in-process ``int``
     subclass whose ``__eq__`` always returns True (value 7) is ACCEPTED as a ``source_pts``
     endpoint over measured PTS ``(0, 40, 80)``, bypassing the M-R2 rederivation.  A JSON-persisted
     report cannot carry such an object, so persisted-artifact reachability is nil.

  F3 (LOW, in-process only): the admitted-domain test is value-only (``domain != "source_pts"``,
     receipt.py:211) with no ``str`` type check, so a ``str`` subclass with a lying ``__ne__`` is
     ADMITTED while carrying the non-admitted value ``"rendered_output"``.

  F4 (INFO): the frozen contract states the named bytes are measured "EXACTLY ONCE" (receipt.py
     comment; CONTINUATION.md "GM-Q2").  On the fail-closed path there are TWO parses: the
     ``_measure_named_bytes`` call at receipt.py:253 returns ``None`` and
     ``named_byte_stream_binding_errors`` re-measures it at receipt.py:148-151.  Honest inputs are
     parsed once; ambiguous/unmeasurable inputs are parsed twice.
"""
from __future__ import annotations

import ast
import inspect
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
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import VERIFIER_ID, build_verifier_attestation_from_re_derivation

ATTEMPT_ID = "attempt-fm-1"
SUBJECT = "ref-fm-1"
RUN_ID = "run-fm-1"
IDEMPOTENCY_KEY = "fm-logical-run"
CANDIDATE_SHA = "f" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-fm", "version": "synthetic"}
MANDATORY_CHECKS = (
    "gate3_does_not_import_other_gates",
    "independent_re_derivation",
    "source_stream_and_tail_identity",
    "canonical_contract_blob_unchanged",
)
FX1_AXES = (
    "ATTESTATION_OBSERVATION_SOURCE_BYTES_MATCH_ABSENT",
    "ATTESTATION_OBSERVATION_STREAM_IDENTITY_MATCHES_ABSENT",
    "ATTESTATION_OBSERVATION_DECLARED_SOURCE_DIGEST_ABSENT",
    "ATTESTATION_OBSERVATION_MEASURED_SOURCE_DIGEST_ABSENT",
    "ATTESTATION_OBSERVATION_CLAIMED_STREAM_INDEX_ABSENT",
    "ATTESTATION_OBSERVATION_MEASURED_STREAM_INDEX_ABSENT",
)
ENDPOINT_AXES = {
    "time_domain": "ATTESTATION_OBSERVATION_ENDPOINT_TIME_DOMAIN_ABSENT",
    "start_ticks": "ATTESTATION_OBSERVATION_ENDPOINT_START_TICKS_ABSENT",
    "end_ticks": "ATTESTATION_OBSERVATION_ENDPOINT_END_TICKS_ABSENT",
    "end_is_stream_tail": "ATTESTATION_OBSERVATION_ENDPOINT_END_IS_STREAM_TAIL_ABSENT",
}


# --------------------------------------------------------------------------- shared helpers
def _sha(path) -> str:
    return __import__("hashlib").sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _report(attestation: dict) -> dict:
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "checks": [{"check": name, "result": "PASS"} for name in MANDATORY_CHECKS],
        "attestation": attestation,
    }


def _att(
    path,
    *,
    stream=0,
    measured_stream=None,
    obs=None,
    named_inputs=None,
    named_input_digest=None,
    agreement="AGREE",
) -> dict:
    """An internally self-consistent, byte-named attestation with injectable axes."""
    digest = _sha(path) if isinstance(path, (str, pathlib.Path)) and os.path.isfile(path) else None
    recorded = stream if measured_stream is None else measured_stream
    observation = {
        "refinement_id": SUBJECT,
        "source_bytes_match": True,
        "declared_source_digest": digest,
        "measured_source_digest": digest,
        "stream_identity_matches": True,
        "claimed_stream_index": stream,
        "measured_stream_index": recorded,
        "endpoints_are_pts_members": True,
        "tail_matches_measured_tail": True,
        "time_domain": "source_pts",
        "start_ticks": 0,
        "end_ticks": 0,
        "end_is_stream_tail": False,
    }
    if obs:
        observation.update(obs)
    att = {
        "attestation_id": "att-fm-1",
        "verifier_attempt_id": ATTEMPT_ID,
        "verifier_entry_point_id": VERIFIER_ID,
        "producing_entry_point_ids": ["gate3.refinement.refine"],
        "named_inputs": [str(path)],
        "named_input_digest": digest,
        "method": "fm-synthetic-falsification",
        "configuration_digest": "cfg-fm-1",
        "observations": [observation],
        "observed_result": observation,
        "subject_assertion_refs": [SUBJECT],
        "agreement": agreement,
        "independent_of_producer": True,
        "tool_and_runtime_identity": {"verifier": VERIFIER_ID},
        "residual": 0,
        "NOT_OBSERVED": ["real-media execution"],
    }
    if named_inputs is not None:
        att["named_inputs"] = named_inputs
    if named_input_digest is not None:
        att["named_input_digest"] = named_input_digest
    # M3-R1: the honest producer (``gate3.verify.build_verifier_attestation_from_re_derivation``)
    # ALWAYS declares its attestation evidence identity, so a producer-faithful positive control
    # must too.  Computed AFTER every other field of the attestation is populated, over the same
    # ``authority`` projection the receipt consumer independently recomputes.  Any test that wants
    # to attack the digest axis mutates/deletes it explicitly on the returned dict.
    att["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, att)
    return att


def _verify(path, attestation, *, digest=None, stream_index=0, attempt=ATTEMPT_ID):
    if digest is None:
        try:
            digest = _sha(path)
        except OSError:
            digest = "0" * 64  # unresolvable path: the caller-declared identity is not the point
    return verify_verifier_report(
        _report(attestation),
        subject_ref=SUBJECT,
        source_content_digest=digest,
        stream_index=stream_index,
        expected_verifier_attempt_id=attempt,
    )


def _helper(name):
    helper = getattr(receipt_module, name, None)
    assert helper is not None, f"{name} is not implemented on gate3.receipt"
    return helper


def _stream0(tmp_path) -> pathlib.Path:
    """Honest single-video container: one ``vide`` trak at ordinal 0, presentation PTS (0,40,80)."""
    path = tmp_path / "stream0.mp4"
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    return path


def _stream1(tmp_path) -> pathlib.Path:
    """Honest audio-first container: the SOLE timing-bearing ``vide`` trak is ordinal 1."""
    path = tmp_path / "audio_then_video.mp4"
    path.write_bytes(build_recipe("audio_then_video"))
    return path


def _ambiguous(tmp_path) -> pathlib.Path:
    """Honest bytes with TWO timing-bearing ``vide`` traks: no sole video identity exists."""
    path = tmp_path / "ambiguous.mp4"
    path.write_bytes(build_recipe("multitrack_video_ambiguous"))
    return path


def _reordered(tmp_path) -> pathlib.Path:
    """``ctts`` reorder: DTS (0,40,80,120) vs presentation PTS (0,40,80,140)."""
    path = tmp_path / "ctts_reorder.mp4"
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                               ctts_offsets=(0, 100, -40, -40), declared_duration=180))
    return path


def _honest_record(path, measurement, *, request):
    """The honest producer record for ``request`` over real named bytes."""
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    return refine(table, request, attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                  time_domain="source_pts", precision="source-pts",
                  source_revision_id="rev-fm-1",
                  source_content_digest=measurement["source_bytes_sha256"],
                  stream_index=measurement["stream_index"], container_path=str(path))


def _authority_attestation(path, authoritative_record) -> dict:
    """An honest attestation bound to the REAL authoritative refinement record (A-prime).

    Root-M Task 4 made positive receipt claimability require the caller-supplied
    ``authoritative_subject_record``.  The M-R1/M-R2 honest controls in this module use
    HAND-AUTHORED attestations, so the authority-bound observation must be derived from the real
    ``gate3.refinement.refine`` record's OWN identity-bearing fields: its ``refinement_id``, its
    exact interval and its independently recomputed refinement evidence identity.  No digest is
    hand-written here -- ``authority.evidence_digest`` computes it.
    """
    attestation = _att(path, stream=authoritative_record["stream_index"],
                       obs={"time_domain": authoritative_record["time_domain"],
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


def _full_receipt(tmp_path, monkeypatch, *, container, attestation, measurement,
                  subject_ref=SUBJECT, authoritative_subject_record=None):
    """A COMPLETE otherwise-honest receipt whose only intended variable is the verifier report.

    ``authoritative_subject_record`` is the Root-M A-prime (M3-OPEN-2) receipt input, supplied
    VERBATIM from the file's real ``refine(...)`` producer where a positive control is asserted.
    """
    root = tmp_path / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "tests/gate3/test_fm_synthetic.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/fm_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/fm_schema.json").write_text("{}\n")
    (root / "scripts/fm-run.sh").write_text("#!/bin/sh\n")
    monkeypatch.chdir(root)

    evidence = root / "evidence"
    axis = evidence / "axis"
    axis.mkdir(parents=True, exist_ok=True)
    (evidence / "verification-report.json").write_text(json.dumps(_report(attestation), sort_keys=True))
    (evidence / "container-measurement.json").write_text(
        json.dumps(receipt_module.measurement_record(measurement), sort_keys=True))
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
    }, sort_keys=True))

    vfr = tmp_path / "fixture-vfr.mp4"
    vfr.write_bytes(build_recipe("vfr_nonuniform"))
    control = axis / pathlib.Path(container).name
    control.write_bytes(pathlib.Path(container).read_bytes())
    fixture = axis / vfr.name
    fixture.write_bytes(vfr.read_bytes())
    discriminating = build_discriminating_report(control_path=str(control), fixture_path=str(fixture),
                                                 verifier_attempt_id=ATTEMPT_ID)
    assert discriminating["discriminating_vfr_verified"] is True
    (evidence / "discriminating-vfr-report.json").write_text(json.dumps(discriminating, sort_keys=True))

    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[dict(module="test_fm_synthetic", phase="A", executed=True, returncode=0,
                      outcome="PASS", stdout="", stderr="")])
    totals = runmanifest.derive_module_totals(collection)
    collection_path = evidence / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-fm-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(evidence / "lease-evidence.json"))
    manifest_path = evidence / "run-manifest.json"
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return receipt_module.build_receipt(
        candidate_sha=CANDIDATE_SHA,
        suite_command="pytest tests/gate3 -q (FM receipt binding falsification)",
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


# ======================================================================= §7 STREAM BINDING
def test_fm01_real_stream_1_forged_stream_0_is_refused_and_cannot_reach_claimability(
        tmp_path, monkeypatch):
    """(1) named bytes really select stream 1; forged attestation AND forged measurement claim 0.

    Guard-satisfying positive control: the SAME full scaffold with the true stream 1 claim is
    claimable, so the refusal is attributable to the identity disagreement and not to a generally
    broken receipt scaffold.
    """
    path = _stream1(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    assert measurement["stream_index"] == 1
    assert measurement["stream_handler"] == "vide"
    endpoints = {"start_ticks": 0, "end_ticks": 100, "end_is_stream_tail": False}

    forged = _att(path, stream=0, measured_stream=0, obs=endpoints)
    accepted, errors = _verify(path, forged, stream_index=0)
    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:measured_stream_index:{SUBJECT}" in errors

    receipt = _full_receipt(tmp_path / "forged", monkeypatch, container=path, attestation=forged,
                            measurement={**measurement, "stream_index": 0})
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in receipt["evidence_errors"]

    authoritative = _honest_record(path, measurement, request=(0, 100))
    assert authoritative["end_is_stream_tail"] is False, authoritative
    honest = _authority_attestation(path, authoritative)
    honest_receipt = _full_receipt(tmp_path / "honest", monkeypatch, container=path,
                                   attestation=honest, measurement=measurement,
                                   subject_ref=authoritative["refinement_id"],
                                   authoritative_subject_record=authoritative)
    assert honest_receipt["m3_blocked_by"] is None
    assert honest_receipt["m3_would_be_claimable"] is True

@pytest.mark.parametrize("forged", [True, 1.0, "0", 0.0, False])
def test_fm02_real_stream_0_with_coercible_stream_identity_is_refused(tmp_path, forged):
    """(2) a bool/float/string stream "identity" is never the stream the named bytes carry."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=forged, measured_stream=forged,
                       obs={"end_ticks": 80})

    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors

    # positive control in the same test: the exact integer identity is accepted.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, measured_stream=0,
                                                obs={"end_ticks": 80}), stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm03_wrong_named_input_digest_and_measurement_record_disagreement_are_refused(tmp_path):
    """(3) the named bytes must be BOTH the caller-declared and the attestation input identity."""
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    real = measurement["source_bytes_sha256"]
    attestation = _att(path, stream=0, obs={"end_ticks": 80})

    # caller-declared identity disagrees with the measured named bytes
    accepted, errors = _verify(path, attestation, digest="e" * 64, stream_index=0)
    assert accepted is None
    assert "NAMED_INPUT_DIGEST_MISMATCH" in errors
    assert "NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY" in errors

    # attestation input identity disagrees with the measured named bytes
    binding = _helper("named_byte_stream_binding_errors")
    errors = binding({**attestation, "named_input_digest": "0" * 64},
                     source_content_digest=real, stream_index=0, measurement=measurement)
    assert "NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY" in errors
    # ... and the attestation's digest disagreeing with the measurement record's digest
    errors = binding({**attestation, "named_input_digest": "0" * 64},
                     source_content_digest="1" * 64, stream_index=0, measurement=measurement)
    assert "NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY" in errors
    assert "NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY" in errors

    # positive control: the true digest pair is accepted.
    accepted_ok, errors_ok = _verify(path, attestation, digest=real, stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm04_missing_and_unresolvable_named_bytes_all_fail_closed(tmp_path):
    """(4) absent key, empty list, non-string entry, absent path, non-BMFF bytes, a directory."""
    binding = _helper("named_byte_stream_binding_errors")

    assert binding({}, source_content_digest="d" * 64, stream_index=0,
                   measurement=None) == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]
    assert binding({"named_inputs": []}, source_content_digest="d" * 64, stream_index=0,
                   measurement=None) == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]
    assert binding({"named_inputs": [None]}, source_content_digest="d" * 64, stream_index=0,
                   measurement=None) == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]
    assert binding({"named_inputs": ["", 7]}, source_content_digest="d" * 64, stream_index=0,
                   measurement=None) == ["NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_INPUTS_MISSING"]

    # a non-existent path: refused before any measurement can be attributed
    missing = tmp_path / "absent.mp4"
    accepted, errors = _verify(missing, _att(missing, stream=0, obs={"end_ticks": 0}), stream_index=0)
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors

    # a directory named as the source
    directory = tmp_path / "a_directory"
    directory.mkdir()
    accepted, errors = _verify(directory, _att(directory, stream=0, obs={"end_ticks": 0}), stream_index=0)
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors

    # bytes that are not ISO-BMFF at all
    not_bmff = tmp_path / "source.bin"
    not_bmff.write_bytes(b"this is not a container")
    accepted, errors = _verify(not_bmff, _att(not_bmff, stream=0, obs={"end_ticks": 0}), stream_index=0)
    assert accepted is None
    assert "NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE" in errors
    assert "ENDPOINT_MEMBERSHIP_NAMED_BYTES_PTS_UNMEASURED" in errors

    # positive control: real ISO-BMFF bytes are measurable and accepted.
    path = _stream0(tmp_path)
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"end_ticks": 80}), stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm05_ambiguous_multiple_video_traks_is_refused_not_silently_selected(tmp_path):
    """(5) two timing-bearing ``vide`` traks must fail closed as ambiguous, never pick one.

    The positive control proves the same bytes ARE measurable when the caller supplies an explicit
    selector, so the refusal is the ambiguity rule rather than an unparseable file.
    """
    path = _ambiguous(tmp_path)
    with pytest.raises(ValueError, match="ambiguous container"):
        parse_iso_bmff_timing(path)
    # selector sensitivity: an explicit selector can resolve either trak -> the bytes are real.
    assert parse_iso_bmff_timing(path, selected_stream_index=0)["stream_index"] == 0
    assert parse_iso_bmff_timing(path, selected_stream_index=1)["stream_index"] == 1

    for claimed in (0, 1):
        accepted, errors = _verify(path, _att(path, stream=claimed, obs={"end_ticks": 0}),
                                   stream_index=claimed)
        assert accepted is None
        assert "NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE" in errors

    # positive control: unambiguous bytes stay measurable and accepted.
    honest = _stream0(tmp_path)
    accepted_ok, errors_ok = _verify(honest, _att(honest, stream=0, obs={"end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm06_selector_discipline_parse_is_never_steered_by_caller_stream_index(tmp_path, monkeypatch):
    """(6) the single named-byte parse must carry NO ``selected_stream_index``.

    A forged caller ``stream_index`` over an ambiguous container is the concrete case where a
    selector would otherwise have been used: if the caller scalar were the parse selector the
    ambiguity would silently resolve to trak 0 and the forgery would bind.
    """
    import gate3.container as container_module

    calls = []
    real = container_module.parse_iso_bmff_timing

    def spy(path, **kwargs):
        calls.append(dict(kwargs))
        return real(path, **kwargs)

    monkeypatch.setattr(container_module, "parse_iso_bmff_timing", spy)

    honest = _stream0(tmp_path)
    accepted, errors = _verify(honest, _att(honest, stream=0, obs={"end_ticks": 80}), stream_index=0)
    assert errors == []
    assert accepted is not None
    assert calls == [{}], calls  # exactly one measurement, and no selector at all

    calls.clear()
    ambiguous = _ambiguous(tmp_path)
    accepted, errors = _verify(ambiguous, _att(ambiguous, stream=0, obs={"end_ticks": 0}),
                               stream_index=0)
    assert accepted is None
    assert "NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE" in errors
    assert calls and all("selected_stream_index" not in kwargs for kwargs in calls), calls
    # guard-satisfying control: the same bytes DO resolve under an explicit selector, so the
    # refusal is the no-selector discipline and not a broken fixture.
    assert real(ambiguous, selected_stream_index=0)["stream_index"] == 0


def test_fm07_honest_verifier_produced_attestation_is_accepted_with_no_errors(tmp_path):
    """(7) HONEST positive control: the real verifier producer over real bytes is accepted.

    The attestation is built by ``gate3.verify.build_verifier_attestation_from_re_derivation`` (not
    hand-authored), so the four additive endpoint fields are the producer's own.
    """
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    record = _honest_record(path, measurement, request=(0, 80))
    assert is_binding_eligible(record) is True, record

    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(path), attempt_id=ATTEMPT_ID)
    observation = attestation["observations"][0]
    assert observation["time_domain"] == "source_pts"
    assert observation["start_ticks"] == 0
    assert observation["end_ticks"] == 80
    assert observation["end_is_stream_tail"] is False
    assert observation["measured_stream_index"] == measurement["stream_index"]

    accepted, errors = verify_verifier_report(
        _report(attestation), subject_ref=record["refinement_id"],
        source_content_digest=measurement["source_bytes_sha256"], stream_index=0,
        expected_verifier_attempt_id=ATTEMPT_ID)
    assert errors == []
    assert accepted is not None


# =================================================================== §7 ENDPOINT MEMBERSHIP
def test_fm08_endpoint_outside_measured_pts_with_self_declared_true_is_refused(tmp_path):
    """(8) ``endpoints_are_pts_members=True`` is a claim; endpoint 7 is not in (0, 40, 80)."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 7,
                                            "end_is_stream_tail": False})
    assert attestation["observations"][0]["endpoints_are_pts_members"] is True

    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # positive control: a genuine member endpoint is accepted in the same shape.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 40,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm09_decode_order_only_tick_is_not_a_presentation_endpoint(tmp_path):
    """(9) a DTS-only tick must never be admitted as a presentation endpoint.

    The fixture property is PROVED with ``parse_iso_bmff_timing``: ``pts_equals_dts`` is False and
    the claimed tick is in ``dts_ticks`` but NOT in ``pts_ticks``.
    """
    path = _reordered(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    pts, dts = tuple(measurement["pts_ticks"]), tuple(measurement["dts_ticks"])
    assert measurement["pts_equals_dts"] is False, measurement
    assert pts == (0, 40, 80, 140), measurement
    assert dts == (0, 40, 80, 120), measurement
    decode_only = sorted(set(dts) - set(pts))
    assert decode_only == [120], measurement

    attestation = _att(path, stream=measurement["stream_index"],
                       obs={"start_ticks": 0, "end_ticks": 120, "end_is_stream_tail": False})
    accepted, errors = _verify(path, attestation, stream_index=measurement["stream_index"])
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # positive control: the measured presentation end 140 (a real member) is accepted.
    accepted_ok, errors_ok = _verify(
        path, _att(path, stream=measurement["stream_index"],
                   obs={"start_ticks": 0, "end_ticks": 140, "end_is_stream_tail": False}),
        stream_index=measurement["stream_index"])
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm10_packet_only_tick_analogue_is_refused(tmp_path):
    """(10) no packet/frame-timestamp enumeration exists; the nearest reachable tick is refused.

    NOT_OBSERVED for the literal "packet-only" domain: ``parse_iso_bmff_timing`` exposes only the
    sample-table ``pts_ticks``/``presentation_pts_ticks`` and the decode-order ``dts_ticks``; there
    is no packet/frame timestamp surface a tick could be drawn from.  The reachable tick that is in
    NO measured enumeration is locked here as refused.
    """
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    # evidence for NOT_OBSERVED: the measurement exposes ONLY sample-table enumerations, and no
    # packet/frame timestamp domain exists to draw an alternative tick from.
    assert not [key for key in measurement if "packet" in key.lower()], sorted(measurement)
    tick_enumerations = {key for key in measurement
                         if isinstance(measurement[key], tuple)
                         and measurement[key] and all(isinstance(t, int) and not isinstance(t, bool)
                                                      for t in measurement[key])}
    assert tick_enumerations == {"pts_ticks", "presentation_pts_ticks", "dts_ticks",
                                 "composition_offsets"}, tick_enumerations
    # all four are sample-table (stts/ctts) surfaces: none is a packet/frame timestamp table.
    reachable = set(measurement["pts_ticks"]) | set(measurement["dts_ticks"])
    packet_like = 60
    assert packet_like not in reachable

    accepted, errors = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                               "end_ticks": packet_like}),
                               stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # positive control: a measured enumeration member is still accepted.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 40}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm11_nominal_fps_derived_endpoint_is_refused(tmp_path):
    """(11) an endpoint computed as seconds x nominal FPS is not a measured presentation PTS."""
    path = tmp_path / "vfr.mp4"
    path.write_bytes(build_recipe("vfr_nonuniform"))
    measurement = parse_iso_bmff_timing(path)
    assert measurement["pts_ticks"] == (0, 40, 80, 160, 280)
    assert measurement["media_timescale"] == 1000
    nominal = round(len(measurement["pts_ticks"]) / 25 * measurement["media_timescale"])
    assert nominal == 200
    assert nominal not in measurement["pts_ticks"]

    accepted, errors = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                               "end_ticks": nominal}),
                               stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # positive control: the true measured member end is accepted.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 280}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


@pytest.mark.parametrize("forged", [True, 7.0, "7", [7], {"tick": 7}])
def test_fm12_malformed_endpoint_types_are_refused(tmp_path, forged):
    """(12a) a bool/float/string/list/mapping endpoint is not a typed coordinate."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": forged,
                                            "end_is_stream_tail": False})

    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_IDENTITY_INVALID:{SUBJECT}" in errors

    # positive control: the exact integer member endpoint is accepted.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


@pytest.mark.parametrize("field", ["time_domain", "start_ticks", "end_ticks", "end_is_stream_tail"])
def test_fm13_absent_endpoint_fields_fail_closed_on_their_own_axis(tmp_path, field):
    """(12b) an absent endpoint field is absence, never implicit agreement."""
    path = _stream0(tmp_path)
    observation = {"start_ticks": 0, "end_ticks": 80, "end_is_stream_tail": False,
                   "time_domain": "source_pts", field: None}
    attestation = _att(path, stream=0, obs=observation)
    assert ENDPOINT_AXES[field] == getattr(receipt_module, "ENDPOINT_TYPED_FIELD_AXES")[field]

    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"{ENDPOINT_AXES[field]}:{SUBJECT}" in errors

    # positive control: the complete observation carries no ABSENT axis.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


@pytest.mark.parametrize("domain", ["source_frame", "semantic_seconds", "rendered_output",
                                    "timeline_time", "source_pts ", True, None])
def test_fm14_non_admitted_time_domain_is_refused_with_the_domain_named(tmp_path, domain):
    """(12c) only the admitted ``source_pts`` tick domain may carry endpoint authority."""
    path = _stream0(tmp_path)
    if domain is None:
        # an absent domain reports its own dedicated ABSENT axis instead of the domain axis
        attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 80,
                                                "time_domain": None})
        accepted, errors = _verify(path, attestation, stream_index=0)
        assert accepted is None
        assert f"{ENDPOINT_AXES['time_domain']}:{SUBJECT}" in errors
    else:
        attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 80,
                                                "time_domain": domain})
        accepted, errors = _verify(path, attestation, stream_index=0)
        assert accepted is None
        assert f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:{domain}" in errors

        # positive control in the same test: the plain admitted literal is accepted.
        accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                         "end_ticks": 80,
                                                                         "time_domain": "source_pts"}),
                                         stream_index=0)
        assert errors_ok == []
        assert accepted_ok is not None


@pytest.mark.parametrize("subclassed, value", [
    (type("DomainStr", (str,), {}), "rendered_output"),
    (type("DomainStr2", (str,), {}), "source_frame"),
])
def test_fm15_str_subclass_domain_carrying_a_non_admitted_value_is_refused(tmp_path, subclassed, value):
    """(12d) a ``str`` subclass is a non-plain domain and a non-admitted value must still refuse."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 80,
                                            "time_domain": subclassed(value)})
    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED:{SUBJECT}:{value}" in errors

    # positive control: the plain admitted literal is accepted.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm16_forged_stream_tail_end_is_refused_and_honest_tail_is_accepted(tmp_path):
    """(13) a tail end the measured duration/nb_frames/consistency cannot rederive is refused."""
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    assert measurement["duration_ts"] == 120
    assert measurement["duration_consistency"] == "MATCH"

    forged = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 121,
                                       "end_is_stream_tail": True})
    accepted, errors = _verify(path, forged, stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_TAIL_END_NOT_REDERIVED:{SUBJECT}" in errors

    # a container whose measured duration does not recompute cannot produce a binding tail either
    mismatched = tmp_path / "mismatch.mp4"
    mismatched.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40),
                                     declared_duration=100))
    bad = parse_iso_bmff_timing(mismatched)
    assert bad["duration_consistency"] == "MISMATCH"
    accepted, errors = _verify(mismatched, _att(mismatched, stream=0,
                                                obs={"start_ticks": 0, "end_ticks": 120,
                                                     "end_is_stream_tail": True}), stream_index=0)
    assert accepted is None
    assert f"ENDPOINT_MEMBERSHIP_TAIL_END_NOT_REDERIVED:{SUBJECT}" in errors

    # HONEST positive control: the derived stream tail 120 IS rederivable and is accepted -- both
    # hand-authored and through the real producer path.
    honest = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 120,
                                       "end_is_stream_tail": True})
    accepted_ok, errors_ok = _verify(path, honest, stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None

    record = _honest_record(path, measurement, request=(0, 120))
    assert is_binding_eligible(record) is True, record
    produced = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(path), attempt_id=ATTEMPT_ID)
    observation = produced["observations"][0]
    assert observation["end_is_stream_tail"] is True
    assert observation["end_ticks"] == 120
    accepted_ok, errors_ok = verify_verifier_report(
        _report(produced), subject_ref=record["refinement_id"],
        source_content_digest=measurement["source_bytes_sha256"], stream_index=0,
        expected_verifier_attempt_id=ATTEMPT_ID)
    assert errors_ok == []
    assert accepted_ok is not None


def test_fm17_honest_measured_presentation_endpoints_start_and_end_are_accepted(tmp_path):
    """(14) HONEST positive control: both endpoints are measured presentation members."""
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    for start, end in ((0, 40), (40, 80), (0, 80)):
        attestation = _att(path, stream=0, obs={"start_ticks": start, "end_ticks": end,
                                                "end_is_stream_tail": False})
        accepted, errors = _verify(path, attestation, stream_index=0)
        assert errors == [], (start, end, errors)
        assert accepted is not None

    # and the guard is not vacuous: an off-by-one end in the same shape is refused
    accepted_bad, errors_bad = _verify(path, _att(path, stream=0, obs={"start_ticks": 40,
                                                                       "end_ticks": 81}),
                                       stream_index=0)
    assert accepted_bad is None
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors_bad
    assert measurement["pts_ticks"] == (0, 40, 80)


# ====================================================================== CROSS-CUTTING
def test_fm18_absent_endpoint_axes_are_reported_exactly_once_on_the_full_report(tmp_path):
    """(15) each of the four ENDPOINT_*_ABSENT axes appears exactly once per observation."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, obs={field: None for field in ENDPOINT_AXES})

    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    for field, axis in ENDPOINT_AXES.items():
        assert errors.count(f"{axis}:{SUBJECT}") == 1, (field, errors)
    # no FX-1 axis was displaced or duplicated by the new reporting path
    for axis in FX1_AXES:
        assert errors.count(f"{axis}:{SUBJECT}") <= 1, (axis, errors)

    # positive control: a complete observation reports none of the ten ABSENT axes.
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None
    assert not [e for e in errors_ok if "_ABSENT" in e]


def test_fm19_public_signatures_are_unchanged_and_the_coordinator_call_path_fits(tmp_path):
    """(16) no parameter removed from either public entry point; coordinator kwargs still fit.

    ``verify_verifier_report`` keeps its EXACT pre-repair signature.  ``build_receipt`` gains
    exactly the two keyword-only Root-M A-prime inputs (``authoritative_subject_record`` and
    ``subject_authority_advisory``) and loses nothing; every other name, kind and default is
    asserted unchanged.
    """
    verify_params = inspect.signature(verify_verifier_report).parameters
    assert list(verify_params) == ["report", "subject_ref", "source_content_digest",
                                   "stream_index", "expected_verifier_attempt_id"]
    assert verify_params["report"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    for name in ("subject_ref", "source_content_digest", "stream_index",
                 "expected_verifier_attempt_id"):
        assert verify_params[name].kind is inspect.Parameter.KEYWORD_ONLY
    assert verify_params["stream_index"].default is None
    assert verify_params["expected_verifier_attempt_id"].default is None

    build_params = inspect.signature(receipt_module.build_receipt).parameters
    # Root-M Task 4 / prompt §10 added EXACTLY ONE new semantic authority input
    # (`authoritative_subject_record`, default None) plus the plan-sanctioned advisory flag
    # (`subject_authority_advisory`, default False); nothing was removed and both are
    # keyword-only, exactly like every pre-existing parameter.
    assert list(build_params) == [
        "candidate_sha", "suite_command", "passed", "verifier_report_path",
        "container_measurement_path", "resource_evidence_path", "subject_ref",
        "discriminating_report_path", "expected_verifier_attempt_id", "control_container_path",
        "fixture_container_path", "out_dir", "gate0_suite_executed", "run_manifest_path",
        "module_execution_path", "authoritative_subject_record", "subject_authority_advisory"]
    assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in build_params.values())
    assert build_params["gate0_suite_executed"].default is False
    assert build_params["authoritative_subject_record"].default is None
    assert build_params["subject_authority_advisory"].default is False

    # the in-repo caller `src/vip_fvs/coordinator.py` keeps its hardcoded stream_index=0 call and
    # every keyword it passes still exists on the (unchanged) signature.
    source = pathlib.Path("src/vip_fvs/coordinator.py").read_text()
    calls = [node for node in ast.walk(ast.parse(source))
             if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "verify_verifier_report"]
    assert len(calls) == 1, [ast.dump(c) for c in calls]
    keywords = {kw.arg: kw.value for kw in calls[0].keywords}
    assert set(keywords) <= set(verify_params), set(keywords) - set(verify_params)
    assert isinstance(keywords["stream_index"], ast.Constant) and keywords["stream_index"].value == 0

    # behaviourally: the coordinator's exact keyword shape accepts honest bytes.
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 80})
    accepted, errors = verify_verifier_report(
        _report(attestation), subject_ref=SUBJECT, source_content_digest=_sha(path),
        stream_index=0, expected_verifier_attempt_id=ATTEMPT_ID)
    assert errors == []
    assert accepted is not None


def test_fm20_new_axis_only_refusal_yields_verifier_report_invalid(tmp_path, monkeypatch):
    """(17a) a refusal caused ONLY by the new endpoint axis still blocks at VERIFIER_REPORT_INVALID."""
    path = _stream0(tmp_path)
    measurement = parse_iso_bmff_timing(path)
    forged = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 7,
                                       "end_is_stream_tail": False})
    receipt = _full_receipt(tmp_path, monkeypatch, container=path, attestation=forged,
                            measurement=measurement)
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in receipt["evidence_errors"]
    assert receipt["suite_completeness_evidence"]["suite_errors"] == []

    # guard-satisfying positive control on the SAME scaffold: an honest member endpoint claims.
    authoritative = _honest_record(path, measurement, request=(0, 80))
    assert authoritative["end_is_stream_tail"] is False, authoritative
    honest = _authority_attestation(path, authoritative)
    honest_receipt = _full_receipt(tmp_path / "honest", monkeypatch, container=path,
                                   attestation=honest, measurement=measurement,
                                   subject_ref=authoritative["refinement_id"],
                                   authoritative_subject_record=authoritative)
    assert honest_receipt["m3_blocked_by"] is None
    assert honest_receipt["m3_would_be_claimable"] is True


def test_fm21_pre_existing_axes_co_report_alongside_the_new_axes(tmp_path):
    """(17b) VERIFIER_DID_NOT_AGREE and ATTESTATION_INVALID still report with the new axes."""
    path = _stream0(tmp_path)
    attestation = _att(path, stream=0, agreement="DISAGREE",
                       obs={"start_ticks": 0, "end_ticks": 7, "end_is_stream_tail": False})
    accepted, errors = _verify(path, attestation, stream_index=0)
    assert accepted is None
    assert "VERIFIER_DID_NOT_AGREE" in errors
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # a forged stream claim co-reports with the endpoint axis
    forged_stream = _att(path, stream=3, measured_stream=3,
                         obs={"start_ticks": 0, "end_ticks": 7, "end_is_stream_tail": False})
    accepted, errors = _verify(path, forged_stream, stream_index=3)
    assert accepted is None
    assert f"NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index:{SUBJECT}" in errors
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors
    assert "MEASUREMENT_STREAM_INDEX_NOT_THE_NAMED_BYTE_STREAM" in errors
    assert f"ATTESTATION_OBSERVATION_INCONSISTENT:ENDPOINTS_NOT_PTS_MEMBERS:{SUBJECT}" not in errors

    # an observation that records its own endpoint non-membership co-reports too
    inconsistent = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 7,
                                             "end_is_stream_tail": False,
                                             "endpoints_are_pts_members": False})
    accepted, errors = _verify(path, inconsistent, stream_index=0)
    assert accepted is None
    assert f"ATTESTATION_OBSERVATION_INCONSISTENT:ENDPOINTS_NOT_PTS_MEMBERS:{SUBJECT}" in errors
    assert f"ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER:{SUBJECT}" in errors

    # a non-verifier-produced attestation still reports the pre-existing ATTESTATION_INVALID axis
    absent = _att(path, stream=0, named_inputs=[str(tmp_path / "does-not-exist.mp4")])
    accepted, errors = _verify(path, absent, stream_index=0)
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors

    # guard-satisfying positive control
    accepted_ok, errors_ok = _verify(path, _att(path, stream=0, obs={"start_ticks": 0,
                                                                     "end_ticks": 80}),
                                     stream_index=0)
    assert errors_ok == []
    assert accepted_ok is not None


# ------------------------------------------------------------------ (18) TEST EFFICACY
def test_fm22_efficacy_stream_binding_check_is_load_bearing(tmp_path, monkeypatch):
    """(18-E1) remove ``named_byte_stream_binding_errors`` -> the forged stream identity passes."""
    path = _stream1(tmp_path)
    assert parse_iso_bmff_timing(path)["stream_index"] == 1
    forged = _att(path, stream=0, measured_stream=0, obs={"start_ticks": 0, "end_ticks": 100})

    accepted, errors = _verify(path, forged, stream_index=0)
    assert accepted is None
    assert any("NAMED_BYTE_STREAM_IDENTITY_MISMATCH" in e for e in errors)

    monkeypatch.setattr(receipt_module, "named_byte_stream_binding_errors", lambda *a, **k: [])
    accepted_after, errors_after = _verify(path, forged, stream_index=0)
    assert not any("NAMED_BYTE_STREAM_IDENTITY_MISMATCH" in e for e in errors_after), errors_after
    assert accepted_after is not None, (accepted_after, errors_after)


def test_fm23_efficacy_named_byte_measurement_itself_is_load_bearing(tmp_path, monkeypatch):
    """(18-E2) fabricate ``_measure_named_bytes`` -> the forged stream identity is admitted."""
    path = _stream1(tmp_path)
    real = parse_iso_bmff_timing(path)
    forged = _att(path, stream=0, measured_stream=0, obs={"start_ticks": 0, "end_ticks": 100})

    accepted, errors = _verify(path, forged, stream_index=0)
    assert accepted is None

    monkeypatch.setattr(receipt_module, "_measure_named_bytes",
                        lambda att: ({**real, "stream_index": 0}, None))
    accepted_after, errors_after = _verify(path, forged, stream_index=0)
    assert accepted_after is not None, (accepted_after, errors_after)
    assert errors_after == [], errors_after


def test_fm24_efficacy_endpoint_membership_check_is_load_bearing(tmp_path, monkeypatch):
    """(18-E3) remove ``endpoint_membership_errors`` -> endpoint 7 passes the self-declared bool."""
    path = _stream0(tmp_path)
    forged = _att(path, stream=0, obs={"start_ticks": 0, "end_ticks": 7,
                                       "end_is_stream_tail": False})

    accepted, errors = _verify(path, forged, stream_index=0)
    assert accepted is None
    assert any("ENDPOINT_MEMBERSHIP_" in e for e in errors)

    monkeypatch.setattr(receipt_module, "endpoint_membership_errors", lambda *a, **k: [])
    accepted_after, errors_after = _verify(path, forged, stream_index=0)
    assert not any("ENDPOINT_MEMBERSHIP_" in e for e in errors_after), errors_after
    assert accepted_after is not None, (accepted_after, errors_after)


def test_fm25_efficacy_no_selector_rule_is_load_bearing(tmp_path, monkeypatch):
    """(18-E4) a selector-passing measurement implementation silently resolves the ambiguity."""
    ambiguous = _ambiguous(tmp_path)
    forged = _att(ambiguous, stream=0, obs={"start_ticks": 0, "end_ticks": 0})

    accepted, errors = _verify(ambiguous, forged, stream_index=0)
    assert accepted is None
    assert "NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED:NAMED_BYTES_UNMEASURABLE" in errors

    def selector_steered_measurement(att):
        """The WRONG implementation the contract forbids: caller's claimed index as the selector."""
        from gate3.container import parse_iso_bmff_timing as parse
        inputs = att.get("named_inputs")
        claimed = (att.get("observations") or [{}])[0].get("claimed_stream_index")
        return parse(inputs[0], selected_stream_index=claimed), None

    monkeypatch.setattr(receipt_module, "_measure_named_bytes", selector_steered_measurement)
    accepted_after, errors_after = _verify(ambiguous, forged, stream_index=0)
    assert accepted_after is not None, (accepted_after, errors_after)
    assert errors_after == [], errors_after
