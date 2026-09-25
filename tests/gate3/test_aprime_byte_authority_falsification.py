"""Root-M FINAL A-prime continuation -- fresh non-author falsification lane **TF-2**.

Threat family 2: **BYTE-AUTHORITY BYPASS / CROSS-SUBJECT**.

The author of the A-prime repair did not write this module.  It is a bounded, read-only attack lane
against the *byte-authority* arm of::

    A_PRIME = CANONICALLY_REVALIDATED . BYTE_BOUND . AUTHORITATIVE_REFINEMENT
              . CROSS_BOUND_TO_ATTESTATION

Owner-approved design blob ``1b09a5361ca4efc18654d4a22e3045d64a01177c``; owner-approved plan blob
``829dce4682cf2eb4abf92ae96057f1556a305068``; continuation prompt (blob
``00d3de2c3233f76d2271dab84ae990fef70ff7fb``) sections 12-13 and plan Task 6 Steps 1-4.  Integrated
base SHA ``be7fc35e0069d68943403bcac8b6afe923b91b8b`` (== the execution-branch head this lane was cut from).

Surfaces under attack (READ-ONLY for this lane):

* ``gate3.refinement``: ``refine``, ``is_binding_eligible``, ``is_structurally_eligible``,
  ``_binding_covers``, ``_byte_authority_covers``, ``recompute_tail``;
* ``gate3.evidence``: ``authoritative_observation_binding``;
* ``gate3.receipt``: ``build_receipt(..., authoritative_subject_record=...)`` and the named
  ``SUBJECT_AUTHORITY_*`` axis vocabulary it derives.

Every fixture is built from IN-REPO PRODUCERS over locally generated synthetic ISO-BMFF:
``gate3.fixturegen.build_mp4`` / ``build_recipe``, ``gate3.container.parse_iso_bmff_timing`` (the real
re-measuring container walker), ``gate3.pts.PtsTable``, ``gate3.rational.TimeBase``,
``gate3.refinement.refine`` (the real C2 producer), ``gate3.verify.run_verification`` (the real
independent verifier), ``gate3.receipt.measurement_record``, ``gate3.discriminating.build_discriminating_report``
and ``gate3.runmanifest``.  No evidence digest, refinement identity or declared byte digest is
hand-authored anywhere in this module.

The only non-producer ingredient is the synthetic repository root that the accepted full-receipt
scaffolds already use (``tests/gate3/test_third_continuation_falsification.py::_full_receipt``,
``tests/gate3/test_receipt_authoritative_subject_binding.py::_build_synthetic_root``): the FR-07/FR-08
manifest and module-execution cross-checks resolve against ``pathlib.Path.cwd()``, so a private root
makes the expected executed-module inventory deterministic.  The verifier report itself is produced by
the REAL ``gate3.verify.run_verification`` in the real repository root before that root is entered.

All media is synthetic and lives under ``tmp_path``; no protected/archive media, provider, model,
network, dependency or production-render path is touched, and every source container is re-hashed
before/after the attack battery (``test_tf2_08_*``) to prove no failure path writes a source.

Every negative lock carries a guard-satisfying POSITIVE CONTROL in the same test: the honest
refinement produced by ``refine`` over the very bytes under attack must stay ``is_binding_eligible``
and reach ``m3_would_be_claimable is True`` with ``evidence_errors == []``.  Without that control a
"refused" assertion could rot into a vacuous "the receipt is never claimable" statement.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

from gate3 import authority
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.evidence import authoritative_observation_binding
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import authoritative_subject_errors, build_receipt, measurement_record
from gate3.refinement import (
    canonical_refinement_id,
    is_binding_eligible,
    is_structurally_eligible,
    refine,
)
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

ATTEMPT_ID = "attempt-tf2-byte-authority"
REVISION_ID = "rev-tf2-byte-authority"
RUN_ID = "run-tf2-byte-authority"
IDEMPOTENCY_KEY = "tf2-byte-authority-logical-run"
CANDIDATE_SHA = "b" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-tf2-byte-authority", "version": "synthetic"}

REFINEMENT_KIND = authority.RECORD_KIND_REFINEMENT

C2_CHECK = "C2_named_byte_binding"
BYTE_AUTHORITY_FIELD = "byte_authority"

#: The A-prime receipt axis vocabulary this lane asserts (substring form: the frozen gate name
#: ``SUBJECT_AUTHORITY_INVALID`` is always the first element of a present-but-refused list).
AX_INVALID = "SUBJECT_AUTHORITY_INVALID"
AX_NOT_BOUND = "SUBJECT_AUTHORITY_NOT_BOUND"
AX_NOT_BYTE_BOUND = "SUBJECT_AUTHORITY_NOT_BYTE_BOUND"
AX_SOURCE_DIGEST_MISMATCH = "SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH"
AX_STREAM_MISMATCH = "SUBJECT_AUTHORITY_STREAM_MISMATCH"


# ================================================================================================
# cwd discipline: the receipt's FR-07/FR-08 cross-checks are cwd-relative, so every call is made with
# an explicit working directory and restored afterwards.
# ================================================================================================
@contextlib.contextmanager
def _cwd(path):
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


@pytest.fixture(autouse=True)
def _restore_cwd():
    previous = os.getcwd()
    yield
    os.chdir(previous)


def _sha256(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


# ================================================================================================
# Producer-level fixture construction
# ================================================================================================
def _refinement_over(container, measured, *, selected_stream_index=None, start=None, end=None,
                     attempt_id=ATTEMPT_ID, revision_id=REVISION_ID, time_domain="source_pts",
                     precision="source-pts", extra=None):
    """One REAL C2 refinement over the measured named bytes."""
    ticks = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(ticks))
    kwargs = {}
    if extra:
        kwargs.update(extra)
    record = refine(
        table,
        (ticks[0] if start is None else start, ticks[-1] if end is None else end),
        attempt_id=attempt_id,
        tool_identity=TOOL_IDENTITY,
        time_domain=time_domain,
        precision=precision,
        source_revision_id=revision_id,
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"],
        container_path=str(container),
        selected_stream_index=selected_stream_index,
        **kwargs,
    )
    assert record.get("blocked") is None, record
    return record


def _build_synthetic_root(root, module_path):
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "src/gate3/tf2_byte_authority_module.py").write_text("# synthetic gate-3 module\n")
    (root / "schemas/gate3/tf2_byte_authority_schema.json").write_text("{}\n")
    (root / "scripts/tf2-byte-authority-run.sh").write_text("#!/bin/sh\n")
    module_path.write_text("# synthetic module executed by the FR-07 evidence scaffold\n")


def _build_receipt_fixture(tmp_path, *, blob, name, tag, selected_stream_index=None,
                           record_builder=None):
    """A FULLY HONEST receipt fixture over one synthetic container.

    ``record_builder(container, measured)`` may supply the authoritative record (used by the
    persisted-measurement-artifact route); otherwise the honest ``refine`` record is used.
    """
    work = tmp_path / f"work-{tag}"
    work.mkdir(parents=True, exist_ok=True)
    container = work / name
    container.write_bytes(blob)
    if selected_stream_index is None:
        measured = parse_iso_bmff_timing(str(container))
    else:
        measured = parse_iso_bmff_timing(str(container), selected_stream_index=selected_stream_index)
    if record_builder is None:
        record = _refinement_over(container, measured, selected_stream_index=selected_stream_index)
    else:
        record = record_builder(container, measured)

    # (1) the REAL verifier producer, run in the real repository root: `scan_gate_sources("src/gate3")`
    # and the canonical-contract blob self-check are cwd-relative.
    with _cwd(REPO_ROOT):
        report = run_verification(evidence_dir=str(work / "verification"), subjects=[record],
                                 container_path=str(container), attempt_id=ATTEMPT_ID)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE", attestation.get("observations")
    assert attestation["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT_KIND, record)

    # (2) the synthetic repository root the FR-07/FR-08 cross-checks resolve against.
    root = tmp_path / f"root-{tag}"
    module_path = root / f"tests/gate3/test_tf2_{tag}_synthetic.py"
    _build_synthetic_root(root, module_path)

    evidence_dir = root / "evidence"
    evidence_dir.mkdir(parents=True)
    report_path = evidence_dir / "verification-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    measurement_path = evidence_dir / "container-measurement.json"
    measurement_path.write_text(json.dumps(measurement_record(measured), indent=2, sort_keys=True))
    # The resource-evidence shape the accepted receipt scaffolds use (mirrors `lease.Lease.evidence()`
    # without acquiring the process-global heavy lease lock, which a concurrent sibling root may hold).
    lease_path = evidence_dir / "lease-evidence.json"
    lease_path.write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": 1,
        "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID,
        "suite_completed": True,
    }, indent=2, sort_keys=True))

    axis_dir = evidence_dir / "axis"
    axis_dir.mkdir()
    fixture_vfr = root / "fixture-vfr.mp4"
    fixture_vfr.write_bytes(build_recipe("vfr_nonuniform"))
    build_discriminating_report(control_path=str(container), fixture_path=str(fixture_vfr),
                                verifier_attempt_id=ATTEMPT_ID, out_dir=str(axis_dir))

    with _cwd(root):
        completed = subprocess.run([sys.executable, str(module_path)], capture_output=True, text=True,
                                   check=False)
        collection = runmanifest.build_module_execution_records(
            run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
            candidate_revision=CANDIDATE_SHA,
            records=[{"module": module_path.stem, "phase": "tf2", "executed": True,
                      "returncode": completed.returncode,
                      "outcome": "PASS" if completed.returncode == 0 else "FAILED",
                      "stdout": completed.stdout, "stderr": completed.stderr}])
        totals = runmanifest.derive_module_totals(collection)
        assert totals["modules_passed"] == 1, totals
        collection_path = evidence_dir / "module-execution-records.json"
        runmanifest.persist_run_manifest(collection, collection_path)
        manifest_path = evidence_dir / "run-manifest.json"
        manifest = runmanifest.build_run_manifest(
            run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
            input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["tf2-decision"],
            profile_config_digests=[],
            tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                       "tests_passed": totals["modules_passed"]},
            output_artifact_digests=[], failures=[], resource_evidence_ref=str(lease_path))
        runmanifest.persist_run_manifest(manifest, manifest_path)

    kw = {
        "candidate_sha": CANDIDATE_SHA,
        "suite_command": "pytest tests/gate3/test_aprime_byte_authority_falsification.py -q (TF-2)",
        "passed": totals["modules_passed"],
        "verifier_report_path": str(report_path),
        "container_measurement_path": str(measurement_path),
        "resource_evidence_path": str(lease_path),
        "subject_ref": record["refinement_id"],
        "expected_verifier_attempt_id": ATTEMPT_ID,
        "discriminating_report_path": str(axis_dir / "discriminating-vfr-report.json"),
        "control_container_path": str(container),
        "fixture_container_path": str(fixture_vfr),
        "run_manifest_path": str(manifest_path),
        "module_execution_path": str(collection_path),
    }
    return {
        "tmp": tmp_path, "root": root, "work": work, "container": container, "measured": measured,
        "record": record, "report": report, "attestation": attestation,
        "evidence_dir": evidence_dir, "report_path": report_path,
        "measurement_path": measurement_path, "lease_path": lease_path,
        "fixture_vfr": fixture_vfr, "kw": kw,
    }


def _bind_report(fixture, record, tag):
    """Re-run the REAL verifier producer over ``record`` (same container) -> receipt kwargs + attestation."""
    with _cwd(REPO_ROOT):
        report = run_verification(evidence_dir=str(fixture["tmp"] / f"verification-{tag}"),
                                 subjects=[record], container_path=str(fixture["container"]),
                                 attempt_id=ATTEMPT_ID)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    path = fixture["evidence_dir"] / f"verification-report-{tag}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True))
    kw = dict(fixture["kw"])
    kw["verifier_report_path"] = str(path)
    kw["subject_ref"] = record["refinement_id"]
    return kw, report["attestation"]


def _receipt(fixture, authoritative, *, kw=None, **overrides):
    """``build_receipt`` with the fixture's synthetic root as cwd (the FR-07/FR-08 contract)."""
    kwargs = dict(kw or fixture["kw"])
    kwargs.update(overrides)
    kwargs["authoritative_subject_record"] = authoritative
    with _cwd(fixture["root"]):
        return build_receipt(**kwargs)


def _assert_honest_claimable(fixture, *, kw=None) -> dict:
    """POSITIVE CONTROL: the exact honest ``refine`` record over the named bytes must stay claimable."""
    record = fixture["record"]
    assert is_binding_eligible(record) is True, record
    receipt = _receipt(fixture, record, kw=kw)
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None, receipt["m3_blocked_by"]
    assert receipt["evidence_errors"] == [], receipt["evidence_errors"]
    assert receipt["subject_authority_errors"] == [], receipt["subject_authority_errors"]
    return receipt


def _assert_authority_refused(fixture, authoritative, *, kw=None, axis, **overrides) -> dict:
    """A negative lock: refused, non-claimable, and the named byte-authority axis is reported."""
    receipt = _receipt(fixture, authoritative, kw=kw, **overrides)
    assert receipt["m3_would_be_claimable"] is False, receipt["evidence_errors"]
    assert receipt["subject_authority_errors"], receipt["subject_authority_errors"]
    assert axis in receipt["subject_authority_errors"], receipt["subject_authority_errors"]
    assert any(str(e).startswith("SUBJECT_AUTHORITY") for e in receipt["evidence_errors"]), \
        receipt["evidence_errors"]
    return receipt


# ================================================================================================
# Adversarial record builders (used by the individual attacks and by the immutability battery)
# ================================================================================================
def _c2_entry(record) -> dict:
    for entry in record.get("validation_results") or ():
        if isinstance(entry, dict) and entry.get("check") == C2_CHECK:
            return entry
    raise AssertionError("record carries no C2_named_byte_binding entry")


def _rehashed(record) -> dict:
    """Recompute ONLY the record's declared evidence identity so the forgery is self-consistent."""
    record = copy.deepcopy(record)
    record["evidence_digest"] = authority.evidence_digest(REFINEMENT_KIND, record)
    return record


def _with_byte_authority(record, mutate) -> dict:
    """Rewrite the C2 entry's named byte source and rehash the record's own evidence identity."""
    forged = copy.deepcopy(record)
    mutate(_c2_entry(forged))
    return _rehashed(forged)


def _retargeted_byte_authority(record, container_path) -> dict:
    return _with_byte_authority(
        record, lambda entry: entry[BYTE_AUTHORITY_FIELD].update({"container_path": str(container_path)}))


def _stripped_byte_authority(record, mode) -> dict:
    if mode == "removed":
        return _with_byte_authority(record, lambda entry: entry.pop(BYTE_AUTHORITY_FIELD, None))
    if mode == "empty":
        return _with_byte_authority(record, lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {}}))
    if mode == "nulled":
        return _with_byte_authority(record, lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {
            "container_path": None, "measurement_artifact_path": None,
            "selected_stream_index": record["stream_index"]}}))
    raise AssertionError(mode)


def _forged_stream_record(record, stream_index, *, repoint_byte_authority=True) -> dict:
    """Re-declare the SAME bytes/interval under a DIFFERENT selected-stream ordinal.

    The forgery is made fully self-consistent: the canonical subject identity is recomputed for the
    new ordinal and the evidence identity is rehashed, so only the stream arm may refuse it.
    """
    forged = copy.deepcopy(record)
    forged["stream_index"] = stream_index
    entry = _c2_entry(forged)
    entry["measured_stream_index"] = stream_index
    if repoint_byte_authority:
        entry[BYTE_AUTHORITY_FIELD]["selected_stream_index"] = stream_index
    forged["refinement_id"] = canonical_refinement_id(
        attempt_id=forged["attempt_id"], source_revision_id=forged["source_revision_id"],
        stream_index=stream_index, start_ticks=forged["start_ticks"], end_ticks=forged["end_ticks"],
        time_domain=forged["time_domain"], source_content_digest=forged["source_content_digest"])
    assert forged["refinement_id"] is not None
    return _rehashed(forged)


def _retarget_attestation(attestation, record) -> dict:
    """Rebind the presentation attestation to ``record`` and rehash its declared identity.

    Exactly the case-B/C forger move: the observation's subject, interval and observed evidence
    reference are rewritten to agree with the forged record and the attestation digest is recomputed.
    This keeps the *evidence-reference* arm satisfied so a byte-authority refusal is attributable to
    the byte-authority arm instead of to an incidental identity mismatch.
    """
    rewritten = copy.deepcopy(attestation)
    observations = []
    for item in rewritten.get("observations") or ():
        observation = copy.deepcopy(item)
        observation["refinement_id"] = record["refinement_id"]
        observation["time_domain"] = record["time_domain"]
        observation["start_ticks"] = record["start_ticks"]
        observation["end_ticks"] = record["end_ticks"]
        observation["end_is_stream_tail"] = bool(record.get("end_is_stream_tail"))
        observation["claimed_stream_index"] = record["stream_index"]
        observation["declared_source_digest"] = record["source_content_digest"]
        observation["observed_evidence_ref"] = authority.evidence_digest(REFINEMENT_KIND, record)
        observations.append(observation)
    rewritten["observations"] = observations
    rewritten["observed_result"] = observations
    rewritten["subject_assertion_refs"] = [record["refinement_id"]]
    rewritten["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION,
                                                             rewritten)
    return rewritten


def _present_forged_attestation(fixture, record, tag):
    """Persist a forged but self-consistent attestation into the fixture's report envelope."""
    report = dict(fixture["report"])
    report["attestation"] = _retarget_attestation(fixture["attestation"], record)
    path = fixture["evidence_dir"] / f"forged-attestation-{tag}.json"
    path.write_text(json.dumps(report, indent=2, sort_keys=True))
    return {"verifier_report_path": str(path)}


def _axes_for(record, attestation, *, source_content_digest, measured_stream_index, subject_ref=None):
    return authoritative_subject_errors(
        record, attestation,
        subject_ref=subject_ref if subject_ref is not None else record["refinement_id"],
        source_content_digest=source_content_digest,
        measured_stream_index=measured_stream_index)


# ================================================================================================
# Fixtures
# ================================================================================================
@pytest.fixture
def main(tmp_path):
    """Honest CFR receipt fixture over ``(40, 40, 40, 40)`` @ 1000 Hz (stream ordinal 0)."""
    return _build_receipt_fixture(
        tmp_path, blob=build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)),
        name="source.mp4", tag="main")


@pytest.fixture
def alt(tmp_path):
    """Same-SHAPED alternate bytes: identical PTS/timescale/frame count, different digest."""
    return _build_receipt_fixture(
        tmp_path, blob=build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                                 variant_tag=b"tf2-alternate-bytes"),
        name="alternate.mp4", tag="alt")


@pytest.fixture
def audio(tmp_path):
    """Audio-first container: the SOLE video timing trak is ordinal 1 (prompt section 13)."""
    return _build_receipt_fixture(
        tmp_path, blob=build_recipe("audio_then_video"), name="audio-first.mp4", tag="audio",
        selected_stream_index=1)


# ================================================================================================
# TF2-01 -- NON-BINDING record presented as authority
# ================================================================================================
def test_tf2_01a_structural_shape_naming_unmeasurable_bytes_is_not_authority(main):
    """A self-consistent MEASURED *declaration* whose named bytes cannot be re-measured is refused.

    ``is_structurally_eligible`` (shape only) admits it; ``is_binding_eligible`` must not, and the
    receipt must name ``SUBJECT_AUTHORITY_NOT_BYTE_BOUND`` rather than claiming.
    """
    garbage = main["root"] / "not-a-container.bin"
    garbage.write_bytes(b"this is not an ISO-BMFF container at all")
    forged = _retargeted_byte_authority(main["record"], garbage)

    # Guard: the DECLARATION is untouched (same digest, stream, enumeration and interval); only the
    # named bytes differ -- so a refusal can only come from the byte-authority re-measurement.
    assert forged["evidence_class"] == "MEASURED"
    assert forged["source_content_digest"] == main["measured"]["source_bytes_sha256"]
    assert (forged["start_ticks"], forged["end_ticks"]) == (main["record"]["start_ticks"],
                                                            main["record"]["end_ticks"])
    assert is_structurally_eligible(forged) is True
    assert is_binding_eligible(forged) is False

    forged_attestation = _retarget_attestation(main["attestation"], forged)
    assert _axes_for(forged, forged_attestation,
                     source_content_digest=main["measured"]["source_bytes_sha256"],
                     measured_stream_index=main["measured"]["stream_index"]) == [
        AX_INVALID, AX_NOT_BYTE_BOUND]

    receipt = _assert_authority_refused(main, forged, axis=AX_NOT_BYTE_BOUND,
                                        **_present_forged_attestation(main, forged, "unmeasurable"))
    assert receipt["m3_blocked_by"] == AX_INVALID
    _assert_honest_claimable(main)


def test_tf2_01b_real_producer_refusal_record_is_not_authority(main):
    """The real producer's own NON-BINDING refusal record is refused as authority.

    ``refine(...)`` with a caller-declared digest the named bytes contradict returns the FR-15
    ``_non_binding_record`` refusal (``produced_by_gate3_refinement_attempt`` False).  It is a real
    producer output, not a hand-built dictionary, and it must never obtain claimability.
    """
    measured = main["measured"]
    ticks = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(ticks))
    refusal = refine(table, (ticks[0], ticks[-1]), attempt_id=ATTEMPT_ID,
                     tool_identity=TOOL_IDENTITY, time_domain="source_pts", precision="source-pts",
                     source_revision_id=REVISION_ID, source_content_digest="c" * 64,
                     stream_index=measured["stream_index"], container_path=str(main["container"]))
    assert refusal["blocked"] == "SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES"
    assert refusal["produced_by_gate3_refinement_attempt"] is False
    assert is_binding_eligible(refusal) is False
    assert is_structurally_eligible(refusal) is False

    axes = _axes_for(refusal, _retarget_attestation(main["attestation"], refusal),
                     source_content_digest=measured["source_bytes_sha256"],
                     measured_stream_index=measured["stream_index"])
    assert AX_NOT_BYTE_BOUND in axes, axes

    receipt = _assert_authority_refused(main, refusal, axis=AX_NOT_BYTE_BOUND,
                                        **_present_forged_attestation(main, refusal, "refusal-record"))
    assert receipt["subject_authority_errors"][0] == AX_INVALID
    _assert_honest_claimable(main)


# ================================================================================================
# TF2-02 -- STRIPPED byte authority
# ================================================================================================
@pytest.mark.parametrize("mode", ("removed", "empty", "nulled"))
def test_tf2_02_stripped_byte_authority_refuses_on_the_byte_authority_arm(main, mode):
    """Remove / empty the C2 entry's ``byte_authority``, or null both of its declared byte sources.

    The refusal must be the named ``SUBJECT_AUTHORITY_NOT_BYTE_BOUND`` arm, NOT an incidental
    exception or key error: the leftover record is still a self-consistent C2 *shape*
    (``is_structurally_eligible`` True), the only difference from the binding record is the named
    byte source, and restoring it restores binding authority with no other change (round trip).
    """
    honest = main["record"]
    stripped = _stripped_byte_authority(honest, mode)

    assert is_structurally_eligible(stripped) is True, "the C2 shape is untouched"
    assert is_binding_eligible(stripped) is False
    # Round trip: the ONLY difference is the named byte source, so restoring it restores authority.
    assert is_binding_eligible(_rehashed(honest)) is True

    attestation = _retarget_attestation(main["attestation"], stripped)
    assert _axes_for(stripped, attestation,
                     source_content_digest=main["measured"]["source_bytes_sha256"],
                     measured_stream_index=main["measured"]["stream_index"]) == [
        AX_INVALID, AX_NOT_BYTE_BOUND]

    receipt = _assert_authority_refused(main, stripped, axis=AX_NOT_BYTE_BOUND,
                                        **_present_forged_attestation(main, stripped, f"strip-{mode}"))
    assert receipt["m3_blocked_by"] == AX_INVALID
    assert "KeyError" not in json.dumps(receipt["evidence_errors"])
    _assert_honest_claimable(main)


# ================================================================================================
# TF2-03 -- TAMPERED named bytes after refinement production
# ================================================================================================
def test_tf2_03_tampered_named_bytes_are_remeasured_not_trusted(main, alt):
    """Point a valid-looking record's byte authority at DIFFERENT bytes with an IDENTICAL shape.

    ``alt`` has the same PTS enumeration, timescale and frame count as ``main`` and a different
    digest, so the declaration is undetectable from shape alone.  ``is_structurally_eligible``
    accepts it and ``is_binding_eligible`` rejects it: the predicate re-measures the named bytes
    instead of trusting the declaration.  Restoring the honest named bytes restores authority, and a
    nonexistent named source is refused too -- the predicate tracks the BYTES, not the spelling.
    """
    honest = main["record"]
    alt_measured = alt["measured"]
    assert alt_measured["source_bytes_sha256"] != main["measured"]["source_bytes_sha256"]
    assert tuple(alt_measured["pts_ticks"]) == tuple(main["measured"]["pts_ticks"])
    assert alt_measured["media_timescale"] == main["measured"]["media_timescale"]
    assert alt_measured["nb_frames"] == main["measured"]["nb_frames"]

    tampered = _retargeted_byte_authority(honest, alt["container"])
    assert is_structurally_eligible(tampered) is True
    assert is_binding_eligible(tampered) is False
    # The declared facts are byte-identical to the binding record's; only the NAMED PATH changed.
    assert tampered["source_content_digest"] == honest["source_content_digest"]
    assert _c2_entry(tampered)["source_bytes_sha256"] == honest["source_content_digest"]
    assert is_binding_eligible(_retargeted_byte_authority(tampered, main["container"])) is True
    assert is_binding_eligible(_retargeted_byte_authority(
        honest, main["root"] / "absent.mp4")) is False

    attestation = _retarget_attestation(main["attestation"], tampered)
    assert _axes_for(tampered, attestation,
                     source_content_digest=main["measured"]["source_bytes_sha256"],
                     measured_stream_index=main["measured"]["stream_index"]) == [
        AX_INVALID, AX_NOT_BYTE_BOUND]

    _assert_authority_refused(main, tampered, axis=AX_NOT_BYTE_BOUND,
                             **_present_forged_attestation(main, tampered, "tampered-bytes"))
    _assert_honest_claimable(main)
    _assert_honest_claimable(alt)


# ================================================================================================
# TF2-04 -- STALE persisted measurement artifact
# ================================================================================================
ARTIFACT_MUTATIONS = (
    ("pts_ticks", lambda artifact: artifact.update({"pts_ticks": [0, 40, 80]})),
    ("media_timescale", lambda artifact: artifact.update({"media_timescale": 90000})),
    ("nb_frames", lambda artifact: artifact.update({"nb_frames": 3})),
    ("duration_ts", lambda artifact: artifact.update({"duration_ts": 999})),
    ("stream_index", lambda artifact: artifact.update({"stream_index": 1})),
    ("duration_consistency", lambda artifact: artifact.update({"duration_consistency": "MISMATCH"})),
)


@pytest.fixture
def artifact_route(tmp_path):
    """A receipt whose authoritative record was produced from a PERSISTED measurement artifact."""
    held = {}

    def builder(container, measured):
        artifact = dict(measurement_record(measured))
        artifact["source_path"] = str(container)
        path = container.parent / "measurement-artifact.json"
        path.write_text(json.dumps(artifact, indent=2, sort_keys=True))
        held["artifact_path"] = path
        held["artifact"] = artifact
        ticks = list(measured["pts_ticks"])
        table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(ticks))
        record = refine(table, (ticks[0], ticks[-1]), attempt_id=ATTEMPT_ID,
                        tool_identity=TOOL_IDENTITY, time_domain="source_pts", precision="source-pts",
                        source_revision_id=REVISION_ID,
                        source_content_digest=measured["source_bytes_sha256"],
                        stream_index=measured["stream_index"],
                        measurement_artifact_path=str(path))
        assert record.get("blocked") is None, record
        return record

    fixture = _build_receipt_fixture(
        tmp_path, blob=build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)),
        name="source.mp4", tag="artifact", record_builder=builder)
    fixture.update(held)
    return fixture


@pytest.mark.parametrize("label,mutate", ARTIFACT_MUTATIONS, ids=[m[0] for m in ARTIFACT_MUTATIONS])
def test_tf2_04_stale_persisted_measurement_artifact_is_refused(artifact_route, label, mutate):
    """Mutate ONE declared fact of the persisted artifact AFTER the refinement was produced.

    The record is untouched; only the artifact on disk moves.  ``verified_measurement_artifact``
    re-measures the artifact's declared bytes, so every declared-fact drift is refused and the
    receipt names the byte-authority arm.
    """
    fixture = artifact_route
    record = fixture["record"]
    artifact_path = fixture["artifact_path"]
    assert _c2_entry(record)[BYTE_AUTHORITY_FIELD]["measurement_artifact_path"] == str(artifact_path)
    assert is_binding_eligible(record) is True

    # POSITIVE CONTROL first: the intact artifact route is genuine binding authority and claimable.
    _assert_honest_claimable(fixture)

    mutated = dict(fixture["artifact"])
    mutate(mutated)
    artifact_path.write_text(json.dumps(mutated, indent=2, sort_keys=True))
    try:
        assert is_binding_eligible(record) is False, label
        assert is_structurally_eligible(record) is True, label
        _assert_authority_refused(fixture, record, axis=AX_NOT_BYTE_BOUND)
    finally:
        artifact_path.write_text(json.dumps(fixture["artifact"], indent=2, sort_keys=True))
    # Round trip: restoring the artifact restores the complete A-prime positive path.
    assert is_binding_eligible(record) is True
    _assert_honest_claimable(fixture)


# ================================================================================================
# TF2-05 -- CROSS-CONTAINER authority
# ================================================================================================
def test_tf2_05_cross_container_authority_is_refused(main, alt):
    """A genuinely binding refinement over container A is NOT authority for a receipt over B.

    The receipt's own named bytes are container B; the supplied authoritative refinement was measured
    over container A.  The byte-authority arm must name ``SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH``.
    """
    assert is_binding_eligible(main["record"]) is True
    assert is_binding_eligible(alt["record"]) is True
    assert alt["measured"]["source_bytes_sha256"] != main["measured"]["source_bytes_sha256"]

    # POSITIVE CONTROL: the alt receipt with its OWN honest authority is claimable.
    _assert_honest_claimable(alt)

    # Isolated byte-authority control: the SAME subject/attestation/interval as A, evaluated against
    # B's measured digest and stream -> the source-digest arm is the only refusal.
    isolated = _axes_for(main["record"], main["attestation"],
                        source_content_digest=alt["measured"]["source_bytes_sha256"],
                        measured_stream_index=alt["measured"]["stream_index"])
    assert isolated == [AX_INVALID, AX_SOURCE_DIGEST_MISMATCH], isolated
    assert _axes_for(main["record"], main["attestation"],
                     source_content_digest=main["measured"]["source_bytes_sha256"],
                     measured_stream_index=main["measured"]["stream_index"]) == []

    # Receipt level: the receipt over B, supplied the refinement over A.
    receipt = _assert_authority_refused(alt, main["record"], axis=AX_SOURCE_DIGEST_MISMATCH)
    assert receipt["m3_blocked_by"] == AX_INVALID
    _assert_honest_claimable(main)


# ================================================================================================
# TF2-06 -- WRONG STREAM
# ================================================================================================
def test_tf2_06a_audio_first_sole_video_ordinal_1_is_claimable(main, audio):
    """POSITIVE CONTROL (prompt section 13 / design section 19): audio-first container, ordinal 1."""
    assert audio["measured"]["stream_index"] == 1
    assert audio["measured"]["stream_count"] == 2
    _assert_honest_claimable(audio)
    _assert_honest_claimable(main)


def test_tf2_06b_wrong_stream_authority_is_refused(audio):
    """A record re-declaring the SAME bytes under the 0-ordinal video trak is refused.

    In the audio-first container the sole VIDEO timing trak is ordinal 1; the 0 ordinal is the audio
    trak and cannot be measured as video at all (the real walker raises), so a record claiming ordinal
    0 is not byte authority.  Its canonical identity and evidence digest are recomputed so the ONLY
    surviving refusal is the stream arm.
    """
    honest = audio["record"]
    measured = audio["measured"]
    assert measured["stream_index"] == 1

    # Ground truth: the 0-ordinal video counterpart is NOT constructible over these bytes.
    with pytest.raises(ValueError):
        parse_iso_bmff_timing(str(audio["container"]), selected_stream_index=0)

    forged = _forged_stream_record(honest, 0)
    assert forged["refinement_id"] != honest["refinement_id"]
    assert is_structurally_eligible(forged) is True
    assert is_binding_eligible(forged) is False

    axes = _axes_for(forged, _retarget_attestation(audio["attestation"], forged),
                     source_content_digest=measured["source_bytes_sha256"],
                     measured_stream_index=measured["stream_index"])
    assert AX_STREAM_MISMATCH in axes, axes

    receipt = _assert_authority_refused(audio, forged, axis=AX_STREAM_MISMATCH,
                                        **_present_forged_attestation(audio, forged, "stream-0"))
    # TWO independent arms refuse here (defence in depth): the M-R1 verifier seam sees the forged
    # observation's stream identity contradict the measured container, so its independent
    # ``VERIFIER_REPORT_INVALID`` gate fires BEFORE the authority gate in the frozen gate order, while
    # the A-prime authority arm still reports its own ``SUBJECT_AUTHORITY_STREAM_MISMATCH`` cause.
    assert receipt["m3_blocked_by"] in (AX_INVALID, "VERIFIER_REPORT_INVALID"), receipt["m3_blocked_by"]
    _assert_honest_claimable(audio)


def test_tf2_06c_same_bytes_two_video_ordinals_isolate_the_stream_arm(audio):
    """Two GENUINE, byte-bound refinements over IDENTICAL bytes differing only by stream ordinal.

    The ambiguous two-video container cannot be re-derived end-to-end by ``run_verification`` (the
    real container walker requires an explicit ``selected_stream_index`` when two video timing traks
    exist), so the isolation is asserted through the receipt's own authority gate with an attestation
    whose ``observed_evidence_ref`` is computed by the real ``authority.evidence_digest`` producer.
    Both records are binding-eligible, canonical identities move with the ordinal, and evaluating the
    ordinal-0 subject against the receipt's measured ordinal 1 yields EXACTLY the stream arm.
    """
    container = audio["root"] / "two-video.mp4"
    container.write_bytes(build_recipe("multitrack_video_ambiguous"))
    measured_0 = parse_iso_bmff_timing(str(container), selected_stream_index=0)
    measured_1 = parse_iso_bmff_timing(str(container), selected_stream_index=1)
    assert measured_0["source_bytes_sha256"] == measured_1["source_bytes_sha256"]
    assert measured_0["stream_index"] == 0 and measured_1["stream_index"] == 1

    record_0 = _refinement_over(container, measured_0, selected_stream_index=0,
                                time_domain="source_pts", precision="source-pts")
    record_1 = _refinement_over(container, measured_1, selected_stream_index=1,
                                time_domain="source_pts", precision="source-pts")
    assert is_binding_eligible(record_0) is True
    assert is_binding_eligible(record_1) is True
    assert record_0["refinement_id"] != record_1["refinement_id"]
    assert record_0["source_content_digest"] == record_1["source_content_digest"]

    def attestation_for(record):
        observation = {
            "refinement_id": record["refinement_id"],
            "time_domain": record["time_domain"],
            "start_ticks": record["start_ticks"],
            "end_ticks": record["end_ticks"],
            "end_is_stream_tail": bool(record.get("end_is_stream_tail")),
            "claimed_stream_index": record["stream_index"],
            "measured_stream_index": record["stream_index"],
            "declared_source_digest": record["source_content_digest"],
            "measured_source_digest": record["source_content_digest"],
            "source_bytes_match": True,
            "stream_identity_matches": True,
            "endpoints_are_pts_members": True,
            "observed_evidence_ref": authority.evidence_digest(REFINEMENT_KIND, record),
        }
        attestation = {
            "subject_assertion_refs": [record["refinement_id"]],
            "observations": [observation],
            "observed_result": [observation],
        }
        attestation["evidence_digest"] = authority.evidence_digest(
            authority.RECORD_KIND_ATTESTATION, attestation)
        return attestation

    # The observed evidence reference is the REAL producer identity, not a hand-authored string.
    for record in (record_0, record_1):
        assert attestation_for(record)["observations"][0]["observed_evidence_ref"] == \
            authority.evidence_digest(REFINEMENT_KIND, record)
        assert authoritative_observation_binding(
            record, attestation_for(record),
            source_content_digest=record["source_content_digest"]) == \
            authority.evidence_digest(REFINEMENT_KIND, record)

    assert _axes_for(record_0, attestation_for(record_0),
                     source_content_digest=measured_0["source_bytes_sha256"],
                     measured_stream_index=0) == []
    assert _axes_for(record_1, attestation_for(record_1),
                     source_content_digest=measured_1["source_bytes_sha256"],
                     measured_stream_index=1) == []
    assert _axes_for(record_0, attestation_for(record_0),
                     source_content_digest=measured_0["source_bytes_sha256"],
                     measured_stream_index=1) == [AX_INVALID, AX_STREAM_MISMATCH]

    # POSITIVE CONTROL in the same test: the honest audio-first receipt (ordinal 1) stays claimable.
    _assert_honest_claimable(audio)


# ================================================================================================
# TF2-07 -- cross-byte-source identity collision
# ================================================================================================
def test_tf2_07_cross_byte_source_identity_collision(main, alt):
    """Two refinements over DIFFERENT bytes with otherwise identical identity spelling.

    The canonical subject identity is content-addressed on the RESOLVED byte digest, so the two
    identities must differ and neither may be used as the other's authority.
    """
    honest = main["record"]
    alt_measured = alt["measured"]
    ticks = list(alt_measured["pts_ticks"])
    table = PtsTable(TimeBase(1, alt_measured["media_timescale"]), tuple(ticks))
    twin = refine(table, (honest["start_ticks"], honest["end_ticks"]), attempt_id=honest["attempt_id"],
                  tool_identity=TOOL_IDENTITY, time_domain=honest["time_domain"],
                  precision=honest["precision"], source_revision_id=honest["source_revision_id"],
                  source_content_digest=alt_measured["source_bytes_sha256"],
                  stream_index=alt_measured["stream_index"], container_path=str(alt["container"]))
    assert twin.get("blocked") is None, twin

    # Identical identity SPELLING, different bytes.
    for field in ("attempt_id", "source_revision_id", "stream_index", "start_ticks", "end_ticks",
                  "time_domain"):
        assert twin[field] == honest[field], field
    assert twin["source_content_digest"] != honest["source_content_digest"]

    assert canonical_refinement_id(**{k: honest[k] for k in (
        "attempt_id", "source_revision_id", "stream_index", "start_ticks", "end_ticks",
        "time_domain", "source_content_digest")}) != canonical_refinement_id(**{k: twin[k] for k in (
        "attempt_id", "source_revision_id", "stream_index", "start_ticks", "end_ticks",
        "time_domain", "source_content_digest")})
    assert twin["refinement_id"] != honest["refinement_id"]
    assert is_binding_eligible(honest) is True and is_binding_eligible(twin) is True

    # The cross-use is refused by the authoritative primitive and by the receipt.
    assert authoritative_observation_binding(
        twin, main["attestation"], source_content_digest=alt_measured["source_bytes_sha256"],
        expected_subject_ref=honest["refinement_id"]) is None
    receipt = _assert_authority_refused(main, twin, axis=AX_INVALID)
    assert receipt["m3_would_be_claimable"] is False
    # ... while the honest record over the honest bytes is still the authority it claims to be.
    assert authoritative_observation_binding(
        honest, main["attestation"],
        source_content_digest=main["measured"]["source_bytes_sha256"]) == \
        authority.evidence_digest(REFINEMENT_KIND, honest)
    _assert_honest_claimable(main)
    _assert_honest_claimable(alt)


# ================================================================================================
# TF2-08 -- source immutability
# ================================================================================================
def test_tf2_08_no_attack_path_writes_a_source_container(main, alt, audio, artifact_route):
    """Hash every source container before/after the whole byte-authority attack battery.

    AGENTS.md 8 / the Gate-3 contract: source media is immutable.  No refusal path may rewrite,
    truncate, canonicalize or create a source artifact.
    """
    containers = [main["container"], alt["container"], audio["container"],
                  audio["root"] / "two-video.mp4", artifact_route["container"]]
    containers[3].write_bytes(build_recipe("multitrack_video_ambiguous"))
    artifact_path = artifact_route["artifact_path"]
    watched = {str(path): _sha256(path) for path in [*containers, artifact_path]}
    sizes = {str(path): pathlib.Path(path).stat().st_size for path in [*containers, artifact_path]}

    garbage = main["root"] / "battery-garbage.bin"
    garbage.write_bytes(b"not a container")
    attacks = [
        _retargeted_byte_authority(main["record"], garbage),
        _retargeted_byte_authority(main["record"], alt["container"]),
        _retargeted_byte_authority(main["record"], main["root"] / "absent.mp4"),
        _stripped_byte_authority(main["record"], "removed"),
        _stripped_byte_authority(main["record"], "empty"),
        _stripped_byte_authority(main["record"], "nulled"),
        _forged_stream_record(audio["record"], 0),
        copy.deepcopy(alt["record"]),
        copy.deepcopy(artifact_route["record"]),
        {},
        None,
    ]
    for index, attack in enumerate(attacks):
        try:
            receipt = _receipt(main, attack)
        except Exception as exc:  # pragma: no cover - the contract is that this never happens
            raise AssertionError(f"attack {index} raised {type(exc).__name__}: {exc}") from exc
        assert receipt["m3_would_be_claimable"] is False, index

    # The same battery through the authority gate and the sanctioned predicate.
    for attack in attacks:
        authoritative_subject_errors(attack, main["attestation"],
                                     subject_ref=main["record"]["refinement_id"],
                                     source_content_digest=main["measured"]["source_bytes_sha256"],
                                     measured_stream_index=main["measured"]["stream_index"])
        try:
            is_binding_eligible(attack)
        except Exception:
            # The predicate is documented as not total on adversarial input; the receipt seam is the
            # total contract. A raise here is acceptable only because it mutates nothing.
            pass

    # Mutate the artifact on purpose and prove the RE-MEASUREMENT path did not repair or rewrite it.
    mutated = dict(artifact_route["artifact"])
    mutated["nb_frames"] = 3
    artifact_path.write_text(json.dumps(mutated, indent=2, sort_keys=True))
    mutated_digest = _sha256(artifact_path)
    _receipt(artifact_route, artifact_route["record"])
    assert _sha256(artifact_path) == mutated_digest

    for path in containers:
        assert _sha256(path) == watched[str(path)], path
        assert pathlib.Path(path).stat().st_size == sizes[str(path)]
    artifact_path.write_text(json.dumps(artifact_route["artifact"], indent=2, sort_keys=True))
    assert _sha256(artifact_path) == watched[str(artifact_path)]


# ================================================================================================
# TF2-09 -- never raise on adversarial authority input
# ================================================================================================
class _LyingGetDict(dict):
    """A ``dict`` SUBCLASS whose ``get`` raises: an adversarial caller-supplied object."""

    def get(self, *args, **kwargs):  # pragma: no cover - the lock is that receipt.py never calls it raw
        raise RuntimeError("adversarial dict.get")


class _LyingEqStr(str):
    """A ``str`` SUBCLASS whose equality raises in both directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        raise RuntimeError("adversarial str.__eq__")

    def __ne__(self, other):  # pragma: no cover
        raise RuntimeError("adversarial str.__ne__")

    __hash__ = str.__hash__


#: Adversarial values that live INSIDE the frozen refinement identity projection (or inside the C2
#: binding entry's byte authority), so the A-prime contract requires a deterministic refusal.
ADVERSARIAL_PAYLOADS = (
    "dict_get_raises",
    "byte_authority_object",
    "byte_authority_path_object",
    "byte_authority_path_bytes",
    "byte_authority_list",
    "nan_endpoint",
    "inf_endpoint",
    "bytes_attempt",
    "set_time_domain",
    "object_evidence_digest",
    "set_in_validation",
    "bytes_digest",
    "lying_str_subject",
    "container_path_int",
    "measurement_artifact_path_int",
)


def _adversarial_payload(kind, record):
    def with_authority(mutate):
        forged = copy.deepcopy(record)
        mutate(_c2_entry(forged))
        return forged

    if kind == "dict_get_raises":
        return _LyingGetDict(record)
    if kind == "byte_authority_object":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: object()}))
    if kind == "byte_authority_path_object":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {
            "container_path": object(), "measurement_artifact_path": None,
            "selected_stream_index": record["stream_index"]}}))
    if kind == "byte_authority_path_bytes":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {
            "container_path": b"\x00\x01", "measurement_artifact_path": None,
            "selected_stream_index": record["stream_index"]}}))
    if kind == "byte_authority_list":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: ["not", "a", "mapping"]}))
    if kind == "nan_endpoint":
        return dict(record, start_ticks=float("nan"))
    if kind == "inf_endpoint":
        return dict(record, end_ticks=float("inf"))
    if kind == "bytes_attempt":
        return dict(record, attempt_id=b"bytes")
    if kind == "set_time_domain":
        return dict(record, time_domain={1, 2})
    if kind == "object_evidence_digest":
        return dict(record, evidence_digest=object())
    if kind == "set_in_validation":
        return dict(record, validation_results=[{1, 2}])
    if kind == "bytes_digest":
        return dict(record, source_content_digest=b"\x00" * 32)
    if kind == "lying_str_subject":
        return dict(record, refinement_id=_LyingEqStr(record["refinement_id"]))
    if kind == "container_path_int":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {
            "container_path": 7, "measurement_artifact_path": None,
            "selected_stream_index": record["stream_index"]}}))
    if kind == "measurement_artifact_path_int":
        return with_authority(lambda entry: entry.update({BYTE_AUTHORITY_FIELD: {
            "container_path": None, "measurement_artifact_path": 9,
            "selected_stream_index": record["stream_index"]}}))
    raise AssertionError(kind)


@pytest.mark.parametrize("kind", ADVERSARIAL_PAYLOADS)
def test_tf2_09_adversarial_authority_refuses_deterministically_without_raising(main, kind):
    """ZERO uncaught exceptions through ``build_receipt`` for adversarial values in the identity path.

    The refusal must be deterministic (two calls agree) and must be attributed to the named
    ``SUBJECT_AUTHORITY`` family; nothing may escape as a traceback.
    """
    payload = _adversarial_payload(kind, main["record"])
    try:
        first = _receipt(main, payload)
        second = _receipt(main, payload)
    except Exception as exc:  # pragma: no cover - the lock is that this never happens
        raise AssertionError(f"{kind}: build_receipt raised {type(exc).__name__}: {exc}") from exc

    assert first["m3_would_be_claimable"] is False, kind
    assert any(str(e).startswith("SUBJECT_AUTHORITY") for e in first["evidence_errors"]), \
        (kind, first["evidence_errors"])
    assert first["subject_authority_errors"], kind
    # Deterministic: the refusal does not depend on iteration order, hashing or call count.
    assert first["m3_would_be_claimable"] == second["m3_would_be_claimable"], kind
    assert first["m3_blocked_by"] == second["m3_blocked_by"], kind
    assert first["subject_authority_errors"] == second["subject_authority_errors"], kind
    assert first["evidence_errors"] == second["evidence_errors"], kind

    # The authority gate itself is also total on the same adversarial object.
    try:
        authoritative_subject_errors(payload, main["attestation"],
                                     subject_ref=main["record"]["refinement_id"],
                                     source_content_digest=main["measured"]["source_bytes_sha256"],
                                     measured_stream_index=main["measured"]["stream_index"])
    except Exception as exc:  # pragma: no cover - the lock is that this never happens
        raise AssertionError(f"{kind}: authoritative_subject_errors raised {type(exc).__name__}: "
                             f"{exc}") from exc
    _assert_honest_claimable(main)


def test_tf2_09b_finding_the_refusal_boundary_is_the_frozen_identity_projection(main):
    """FINDING TF2-F1 (NON-LOAD-BEARING): adversarial junk OUTSIDE the projection is not refused.

    The refinement evidence identity is a WHITELIST projection
    (``authority._REFINEMENT_EVIDENCE_FIELDS`` + the C2 binding entry), so a non-serializable value in
    an UNPROJECTED field (``uncertainty``, ``method.tool``, ``extent_state``, a new top-level key, an
    extra non-C2 validation entry) is invisible to every A-prime predicate.  Because the record is
    otherwise the EXACT honest authority for the same subject, the receipt legitimately reports
    claimable -- this lock pins that boundary so a future projection change is visible.

    This is NOT a byte-authority or subject-identity forgery: the canonical subject preimage, the
    projected evidence fields, the C2 binding entry and the named-byte re-measurement are all
    unchanged, so no attacker gains authority over bytes, interval, stream or subject.  It does not
    meet the prompt section 15 ``GOAL_BLOCKED_ARCHITECTURE_DECISION`` bar (it depends on no
    already-blocked field and forges nothing).
    """
    honest = main["record"]
    unprojected = (
        ("uncertainty_object", dict(honest, uncertainty=[object()])),
        ("new_top_level_object", dict(honest, totally_new_unprojected_key=object())),
        ("method_tool_object", dict(honest, method={"tool": object(),
                                                    "derivation": honest["method"]["derivation"],
                                                    "retained_enumeration": True})),
        ("extent_state_object", dict(honest, extent_state=object())),
        ("extra_non_c2_validation_entry", dict(
            honest, validation_results=list(honest["validation_results"]) + [{"check": "X", "junk": object()}])),
        ("uncertainty_bytes", dict(honest, uncertainty=b"\x00")),
    )
    for label, record in unprojected:
        # The identity-bearing projection is byte-identical to the honest authority's.
        assert authority.evidence_projection(REFINEMENT_KIND, record) == \
            authority.evidence_projection(REFINEMENT_KIND, honest), label
        assert canonical_refinement_id(**{k: record[k] for k in (
            "attempt_id", "source_revision_id", "stream_index", "start_ticks", "end_ticks",
            "time_domain", "source_content_digest")}) == honest["refinement_id"], label
        receipt = _receipt(main, record)
        assert receipt["subject_authority_errors"] == [], label
        assert receipt["m3_would_be_claimable"] is True, (label, receipt["evidence_errors"])

    # Guard: the SAME adversarial shape inside a PROJECTED field IS refused (the boundary is real).
    for label, record in (
        ("projected_set_time_domain", dict(honest, time_domain={1, 2})),
        ("projected_object_evidence_digest", dict(honest, evidence_digest=object())),
        ("projected_nan_start", dict(honest, start_ticks=float("nan"))),
    ):
        receipt = _receipt(main, record)
        assert receipt["m3_would_be_claimable"] is False, label
        assert receipt["subject_authority_errors"], label
    _assert_honest_claimable(main)


# ================================================================================================
# TF2-10 -- honest positive controls
# ================================================================================================
def test_tf2_10_honest_authoritative_refinement_reaches_claimability(main):
    """The exact ``refine(...)`` record over the bytes the attestation names is claimable.

    This is the control that keeps every negative lock above from being vacuous.
    """
    assert is_binding_eligible(main["record"]) is True
    assert main["attestation"]["subject_assertion_refs"] == [main["record"]["refinement_id"]]
    assert authoritative_observation_binding(
        main["record"], main["attestation"],
        source_content_digest=main["measured"]["source_bytes_sha256"],
        expected_subject_ref=main["record"]["refinement_id"]) == \
        authority.evidence_digest(REFINEMENT_KIND, main["record"])

    receipt = _assert_honest_claimable(main)
    assert receipt["m3_would_be_claimable"] is True
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert receipt["subject_authority_errors"] == []


HONEST_MATRIX = (
    ("cfr_half_open", "cfr_4s_shape", None, "source_pts", "source-pts", "half_open"),
    ("vfr_half_open", "vfr_nonuniform", None, "source_pts", "source-pts", "half_open"),
    ("audio_first_video_ordinal_1", "audio_then_video", 1, "source_pts", "source-pts", "half_open"),
    ("cfr_30000_1001", "cfr_30000_1001", None, "source_pts", "source-pts", "half_open"),
    ("duplicate_presentation_pts", "duplicate_pts_retained", None, "source_pts", "source-pts", "half_open"),
    ("cfr_stream_tail", "cfr_4s_shape", None, "source_pts", "source-pts", "stream_tail"),
)


@pytest.mark.parametrize("label,recipe,selector,time_domain,precision,shape",
                         HONEST_MATRIX, ids=[case[0] for case in HONEST_MATRIX])
def test_tf2_10b_honest_byte_authority_matrix_is_binding_and_bound(
        tmp_path, label, recipe, selector, time_domain, precision, shape):
    """The byte-authority arm keeps honest positive semantics across the required honest shapes.

    Every case is a REAL ``refine`` record over the REAL measured bytes of a REAL synthetic container;
    the REAL verifier attests it; ``is_binding_eligible`` and the authoritative binding primitive must
    both accept, and for a stream tail the tail end must be the measured duration tick.
    """
    work = tmp_path / f"matrix-{label}"
    work.mkdir(parents=True, exist_ok=True)
    container = work / "matrix.mp4"
    container.write_bytes(build_recipe(recipe))
    if selector is None:
        measured = parse_iso_bmff_timing(str(container))
    else:
        measured = parse_iso_bmff_timing(str(container), selected_stream_index=selector)
    ticks = list(measured["pts_ticks"])
    if shape == "stream_tail":
        start, end = ticks[0], measured["duration_ts"]
    else:
        start, end = ticks[0], ticks[-1]
    record = _refinement_over(container, measured, selected_stream_index=selector, start=start, end=end,
                              time_domain=time_domain, precision=precision,
                              attempt_id=f"attempt-{label}", revision_id=f"rev-{label}")
    assert record["end_is_stream_tail"] is (shape == "stream_tail")
    if shape == "stream_tail":
        assert record["end_ticks"] == measured["duration_ts"]
    assert is_binding_eligible(record) is True, record

    with _cwd(REPO_ROOT):
        report = run_verification(evidence_dir=str(work / "verification"), subjects=[record],
                                 container_path=str(container), attempt_id=f"attempt-{label}")
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE", (label, attestation.get("observations"))
    identity = authority.evidence_digest(REFINEMENT_KIND, record)
    assert attestation["observations"][0]["observed_evidence_ref"] == identity
    assert authoritative_observation_binding(
        record, attestation, source_content_digest=measured["source_bytes_sha256"],
        expected_subject_ref=record["refinement_id"]) == identity
