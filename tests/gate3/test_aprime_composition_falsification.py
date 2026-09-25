"""TF-3 composition/regression falsification lane for the Root-M final A-prime closure.

Lane ``agent/root-m/TF3-composition`` (fresh NON-AUTHOR falsification lane: this module did not
author any A-prime product change).  Base: the integrated execution-branch head
``be7fc35e0069d68943403bcac8b6afe923b91b8b``.  Owner authority: continuation prompt blob
``00d3de2c3233f76d2271dab84ae990fef70ff7fb``; approved design blob
``1b09a5361ca4efc18654d4a22e3045d64a01177c``; approved plan blob
``829dce4682cf2eb4abf92ae96057f1556a305068``.

WHAT THIS MODULE LOCKS (Task 6, threat family 3: COMPOSITION + REGRESSION ASSERTIONS)
=====================================================================================
Every accepted closure is RE-LOCKED against the A-prime change, and the COMPOSITION layer the
A-prime closure introduced is probed directly:

1. ``M3-R1`` attestation evidence digest (absence / ``None`` / non-string / 63 / 65 / non-hex /
   uppercase / ``'0'*64`` / lying ``str`` subclass) -> the receipt refuses on its OWN axis AND QC
   reports ``BLOCKED``; the honest producer is accepted and QC reports ``PASS``.
2. ``M3-R2`` observed-evidence-ref equality -> an arbitrary 64-lowercase-hex ref is ``BLOCKED``;
   the exact recomputed identity is ``PASS``; a 64-character NON-hex value and a lying ``str``
   subclass are ``BLOCKED``.
3. ``M-R1`` named-byte/stream binding and ``M-R2`` endpoint-membership rederivation -> a
   representative forgery for each plus its honest positive.
4. Subject-set equality -> ghost append / duplicate declared entry / omitted observed subject are
   refused; honest and shuffled-order declarations are accepted.
5. Verifier-attempt binding, named-input digest binding, verifier/producer disjointness and
   ``agreement`` -> each re-locked.
6. PRECEDENCE: with the authoritative record ABSENT *and* another pre-existing axis broken,
   ``m3_blocked_by`` must still name the PRE-EXISTING blocker (the new gate was APPENDED LAST and
   must not reorder diagnosis), while the receipt is nonclaimable in every combination.
7. ``m3_would_be_claimable`` INVARIANT: True only when the authority is present+valid AND every
   pre-existing axis passes; every enumerated broken pre-existing axis (with valid authority) is
   nonclaimable.
8. ADVISORY MODE: ``subject_authority_advisory=True`` demotes ONLY non-frozen per-cause axes; the
   two FROZEN axes (``SUBJECT_AUTHORITY_NOT_BOUND``, ``SUBJECT_AUTHORITY_INTERVAL_MISMATCH``)
   always gate claimability; the default (``False``) gates the per-cause axes.
9. DETERMINISM: identical inputs produce byte-identical receipts across repeated calls, across an
   ``out_dir`` persisted-JSON write and re-read, and with the authority absent.
10. NEVER-RAISE: fuzzed authority records / receipt inputs / attestation pairs produce ZERO
    uncaught exceptions.

HONESTY / SCOPE
===============
Every fixture is built from the REAL in-repo producers only: ``gate3.fixturegen.build_mp4`` /
``build_recipe``, ``gate3.container.parse_iso_bmff_timing``, ``gate3.pts.PtsTable``,
``gate3.rational.TimeBase``, ``gate3.refinement.refine``, ``gate3.verify.run_verification`` /
``build_verifier_attestation_from_re_derivation``, ``gate3.discriminating.build_discriminating_report``,
``gate3.receipt.measurement_record`` and ``gate3.runmanifest``.  No evidence digest is hand-authored.
All media is locally generated synthetic ISO-BMFF under ``tmp_path``; no protected/archive media,
provider, model, network or production-render path is touched.  Every negative lock carries a
guard-satisfying POSITIVE CONTROL in the SAME test.

The one non-producer ingredient is the synthetic repository root the accepted full-receipt
scaffolds already use (``test_receipt_authoritative_subject_binding.ap`` /
``test_gate3_qc_receipt_negative_controls._synthetic_manifest_root``): the FR-07/FR-08 manifest and
module-execution cross-checks resolve against ``pathlib.Path.cwd()``, so a private root makes the
expected executed-module inventory deterministic instead of dependent on which Gate-3 modules the
repository happens to hold.  The verifier report itself is produced by the REAL
``gate3.verify.run_verification`` in the real repository root before the synthetic root is entered.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import subprocess
import sys

import pytest

from gate3 import authority
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.evidence import authoritative_observation_binding, is_evidence_ref
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.receipt import (
    build_receipt,
    measurement_record,
    verify_verifier_report,
)
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import VERIFIER_ID, run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

ATTEMPT_ID = "attempt-tf3-comp-1"
RUN_ID = "run-tf3-comp-1"
IDEMPOTENCY_KEY = "tf3-comp-logical-run"
CANDIDATE_SHA = "a" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-tf3", "version": "synthetic"}

ATTESTATION = authority.RECORD_KIND_ATTESTATION
REFINEMENT = authority.RECORD_KIND_REFINEMENT

# ------------------------------------------------------------------ FROZEN axis literals
# Deliberately spelled as LITERALS (not imported constants) so this lane locks the frozen
# vocabulary itself rather than tautologically re-asserting whatever the product exports.
AXIS_DIGEST_ABSENT = "ATTESTATION_EVIDENCE_DIGEST_ABSENT"
AXIS_DIGEST_MALFORMED = "ATTESTATION_EVIDENCE_DIGEST_MALFORMED"
AXIS_DIGEST_MISMATCH = "ATTESTATION_EVIDENCE_DIGEST_MISMATCH"
AXIS_SUBJECT_SET = "ATTESTATION_SUBJECT_SET_NOT_OBSERVED"

AXIS_SA_NOT_BOUND = "SUBJECT_AUTHORITY_NOT_BOUND"
AXIS_SA_INVALID = "SUBJECT_AUTHORITY_INVALID"
AXIS_SA_KIND = "SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"
AXIS_SA_CANONICAL = "SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH"
AXIS_SA_EVIDENCE_IDENTITY = "SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID"
AXIS_SA_NOT_BYTE_BOUND = "SUBJECT_AUTHORITY_NOT_BYTE_BOUND"
AXIS_SA_SOURCE = "SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH"
AXIS_SA_STREAM = "SUBJECT_AUTHORITY_STREAM_MISMATCH"
AXIS_SA_SUBJECT = "SUBJECT_AUTHORITY_SUBJECT_MISMATCH"
AXIS_SA_OBS_MISSING = "SUBJECT_AUTHORITY_OBSERVATION_MISSING"
AXIS_SA_OBS_AMBIGUOUS = "SUBJECT_AUTHORITY_OBSERVATION_AMBIGUOUS"
AXIS_SA_INTERVAL = "SUBJECT_AUTHORITY_INTERVAL_MISMATCH"
AXIS_SA_EVIDENCE_REF = "SUBJECT_AUTHORITY_EVIDENCE_REF_MISMATCH"
AXIS_SA_FROZEN = (AXIS_SA_NOT_BOUND, AXIS_SA_INTERVAL)
AXIS_SA_PREFIX = "SUBJECT_AUTHORITY"

AXIS_VERIFIER_ATTEMPT = "VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT"
AXIS_ATTESTATION_INVALID = "ATTESTATION_INVALID"
AXIS_NAMED_INPUT_DIGEST = "NAMED_INPUT_DIGEST_MISMATCH"
AXIS_VERIFIER_DID_NOT_AGREE = "VERIFIER_DID_NOT_AGREE"
AXIS_NAMED_BYTE_STREAM = "NAMED_BYTE_STREAM_IDENTITY_MISMATCH"
AXIS_NAMED_BYTE_DIGEST_ATTESTATION = "NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY"
AXIS_NAMED_BYTE_DIGEST_DECLARED = "NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY"
AXIS_MEASUREMENT_STREAM = "MEASUREMENT_STREAM_INDEX_MISMATCH"
AXIS_ENDPOINT_END = "ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER"
AXIS_ENDPOINT_TAIL = "ENDPOINT_MEMBERSHIP_TAIL_END_NOT_REDERIVED"

# ------------------------------------------------------------------ pre-existing gate names
GATE_NO_VERIFIER_REPORT = "NO_VERIFIER_REPORT"
GATE_NO_CONTAINER_MEASUREMENT = "NO_CONTAINER_MEASUREMENT"
GATE_NO_RESOURCE_EVIDENCE = "NO_RESOURCE_EVIDENCE"
GATE_RESOURCE_FAILURE = "RESOURCE_FAILURE"
GATE_RESOURCE_NOT_SUBSTANTIVE = "RESOURCE_EVIDENCE_NOT_SUBSTANTIVE"
GATE_SUITE = "SUITE_COMPLETENESS_NOT_DERIVED"
GATE_CANDIDATE = "CANDIDATE_IDENTITY_UNBOUND"
GATE_NO_TESTS_PASSED = "NO_TESTS_PASSED"
GATE_VERIFIER_REPORT_INVALID = "VERIFIER_REPORT_INVALID"
GATE_NO_DISCRIMINATING = "NO_DISCRIMINATING_VFR"

PASS_CHECK = {"name": "artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}

#: An identity sentinel: never ``==`` a value a lying subclass could intercept.
_ABSENT = object()


# ============================================================================================
# Adversarial types
# ============================================================================================
class _LyingStr(str):
    """A ``str`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = str.__hash__


class _LyingLenStr(str):
    """A ``str`` SUBCLASS whose ``__len__`` reports 64 for a short string."""

    def __len__(self):  # pragma: no cover - the lock is that this is never consulted
        return 64

    __hash__ = str.__hash__


class _LyingInt(int):
    """An ``int`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = int.__hash__


class _ExplodingDict(dict):
    """A ``dict`` SUBCLASS whose own accessors raise: must refuse closed, never propagate."""

    def get(self, key, default=None):
        raise RuntimeError("exploding dict .get")

    def __contains__(self, key):
        raise RuntimeError("exploding dict __contains__")

    def __getitem__(self, key):
        raise RuntimeError("exploding dict __getitem__")


# ============================================================================================
# Honest producers
# ============================================================================================
def _write_cfr(directory, *, name="source.mp4", deltas=(40, 40, 40, 40)) -> pathlib.Path:
    path = pathlib.Path(directory) / name
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=deltas))
    return path


def _honest_refinement(container, *, attempt_id=ATTEMPT_ID, revision="rev-tf3-comp-1",
                       start=None, end=None, time_domain="source_pts",
                       precision="source-pts", container_path=None):
    """``(measurement, record)`` from the real refinement producer over real synthetic bytes."""
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(pts))
    record = refine(
        table,
        (pts[0] if start is None else start, pts[-1] if end is None else end),
        attempt_id=attempt_id,
        tool_identity=TOOL_IDENTITY,
        time_domain=time_domain,
        precision=precision,
        source_revision_id=revision,
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"],
        container_path=str(container_path or container),
    )
    assert is_binding_eligible(record) is True, record
    return measured, record


def _build_synthetic_root(root: pathlib.Path, module_path: pathlib.Path) -> None:
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "src/gate3/tf3_comp_module.py").write_text("# synthetic gate-3 module\n")
    (root / "schemas/gate3/tf3_comp_schema.json").write_text("{}\n")
    (root / "scripts/tf3-comp-run.sh").write_text("#!/bin/sh\n")
    module_path.write_text("# synthetic gate-3 module executed by the FR-07 evidence scaffold\n")


@pytest.fixture
def ap(tmp_path, monkeypatch):
    """One FULLY HONEST, claimable receipt environment (real bytes/refinement/verifier/quota)."""
    work = tmp_path / "work"
    work.mkdir()
    container = _write_cfr(work)
    measurement, record = _honest_refinement(container)

    # (1) the REAL verifier producer, run in the real repository root (cwd-relative source scan and
    # canonical-contract blob self-check).
    monkeypatch.chdir(REPO_ROOT)
    report = run_verification(evidence_dir=str(work / "verification"), subjects=[record],
                              container_path=str(container), attempt_id=ATTEMPT_ID)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE"
    assert attestation["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT, record)

    # (2) the synthetic repository root the FR-07/FR-08 cross-checks resolve against.
    root = tmp_path / "repo-root"
    module_path = root / "tests/gate3/test_tf3_comp_synthetic.py"
    _build_synthetic_root(root, module_path)
    monkeypatch.chdir(root)

    evidence_dir = root / "evidence"
    evidence_dir.mkdir()
    report_path = evidence_dir / "verification-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    measurement_path = evidence_dir / "container-measurement.json"
    measurement_path.write_text(json.dumps(measurement_record(measurement), indent=2, sort_keys=True))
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

    completed = subprocess.run([sys.executable, str(module_path)], capture_output=True, text=True,
                               check=False)
    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[{"module": module_path.stem, "phase": "tf3-comp", "executed": True,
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
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-tf3-comp-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(lease_path))
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return {
        "tmp": tmp_path,
        "root": root,
        "container": container,
        "fixture_vfr": fixture_vfr,
        "measurement": measurement,
        "record": record,
        "report": report,
        "attestation": attestation,
        "evidence_dir": evidence_dir,
        "report_path": report_path,
        "measurement_path": measurement_path,
        "lease_path": lease_path,
        "discriminating_path": axis_dir / "discriminating-vfr-report.json",
        "manifest_path": manifest_path,
        "collection_path": collection_path,
        "totals": totals,
    }


# ============================================================================================
# Receipt / QC call helpers
# ============================================================================================
def _receipt_kwargs(ap, **overrides) -> dict:
    kwargs = {
        "candidate_sha": CANDIDATE_SHA,
        "suite_command": "pytest tests/gate3 -q (TF-3 composition falsification lock)",
        "passed": ap["totals"]["modules_passed"],
        "verifier_report_path": str(ap["report_path"]),
        "container_measurement_path": str(ap["measurement_path"]),
        "resource_evidence_path": str(ap["lease_path"]),
        "subject_ref": ap["record"]["refinement_id"],
        "expected_verifier_attempt_id": ATTEMPT_ID,
        "discriminating_report_path": str(ap["discriminating_path"]),
        "control_container_path": str(ap["container"]),
        "fixture_container_path": str(ap["fixture_vfr"]),
        "run_manifest_path": str(ap["manifest_path"]),
        "module_execution_path": str(ap["collection_path"]),
    }
    kwargs.update(overrides)
    return kwargs


def _build(ap, *, subject_authority=_ABSENT, report=_ABSENT, out_dir=None, name="mutated-report",
           **overrides):
    """Build a receipt; ``subject_authority`` / ``report`` are sentinels so ``None`` is expressible."""
    kwargs = _receipt_kwargs(ap)
    kwargs.update(overrides)
    if report is not _ABSENT:
        if report is None:
            kwargs["verifier_report_path"] = None
        else:
            path = pathlib.Path(ap["evidence_dir"]) / f"{name}.json"
            path.write_text(json.dumps(report, indent=2, sort_keys=True))
            kwargs["verifier_report_path"] = str(path)
    if out_dir is not None:
        kwargs["out_dir"] = str(out_dir)
    if subject_authority is not _ABSENT:
        kwargs["authoritative_subject_record"] = subject_authority
    return build_receipt(**kwargs)


def _evidence_errors(receipt) -> list:
    return list(receipt.get("evidence_errors") or [])


def _authority_gating(receipt) -> list:
    return list(receipt.get("subject_authority_errors") or [])


def _authority_advisory(receipt) -> list:
    return list(receipt.get("subject_authority_advisory_errors") or [])


def _has(errors, axis) -> bool:
    return any(axis == str(error) or axis in str(error) for error in errors or [])


def _assert_honest_claimable(ap, *, advisory=False):
    """The guard-satisfying POSITIVE CONTROL every negative lock in this module measures against."""
    kwargs = {"subject_authority_advisory": True} if advisory else {}
    receipt = _build(ap, subject_authority=ap["record"], **kwargs)
    assert receipt["m3_blocked_by"] is None, receipt["m3_blocked_by"]
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert _authority_gating(receipt) == [], _authority_gating(receipt)
    assert receipt["evidence_errors"] == [], receipt["evidence_errors"]
    assert _qc_status(ap) == "PASS"
    return receipt


def _bare_report(ap, attestation) -> dict:
    report = dict(ap["report"])
    report["attestation"] = attestation
    return report


def _verify(ap, attestation):
    return verify_verifier_report(
        _bare_report(ap, attestation),
        subject_ref=ap["record"]["refinement_id"],
        source_content_digest=ap["measurement"]["source_bytes_sha256"],
        stream_index=ap["measurement"]["stream_index"],
        expected_verifier_attempt_id=ATTEMPT_ID)


def _mutate_first_observation(attestation, mutate) -> dict:
    observations = []
    for index, item in enumerate(attestation.get("observations") or []):
        rewritten = dict(item)
        if index == 0:
            mutate(rewritten)
        observations.append(rewritten)
    return dict(attestation, observations=observations, observed_result=list(observations))


def _rehash(attestation) -> dict:
    rewritten = dict(attestation)
    rewritten["evidence_digest"] = authority.evidence_digest(ATTESTATION, rewritten)
    return rewritten


def _qc_status(ap, *, attestation=None, record=None, digest=None, checks=None, refs=None,
               support=None):
    att = ap["attestation"] if attestation is None else attestation
    rec = ap["record"] if record is None else record
    dg = ap["measurement"]["source_bytes_sha256"] if digest is None else digest
    ref = rec.get("refinement_id")
    return QCReport(
        report_id="qc-tf3-comp",
        artifact_id="artifact-tf3-comp",
        qc_scope="technical",
        checks=[dict(checks or PASS_CHECK)],
        supporting_evidence_refs=[ref] if refs is None else refs,
        verifier_attestation=att,
        support_records={ref: rec} if support is None else support,
        source_content_digest=dg,
    ).status


def _two_subject_env(ap, monkeypatch, *, revision_b="rev-tf3-comp-b"):
    """A second honest subject over the SAME bytes + one real producer attestation covering both."""
    measurement = ap["measurement"]
    pts = list(measurement["pts_ticks"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(pts))
    record_b = refine(
        table, (pts[0], pts[-2] if len(pts) > 1 else pts[0]),
        attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY, time_domain="source_pts",
        precision="source-pts", source_revision_id=revision_b,
        source_content_digest=measurement["source_bytes_sha256"],
        stream_index=measurement["stream_index"], container_path=str(ap["container"]))
    assert is_binding_eligible(record_b) is True, record_b
    assert record_b["refinement_id"] != ap["record"]["refinement_id"]

    monkeypatch.chdir(REPO_ROOT)
    report = run_verification(evidence_dir=str(ap["tmp"] / "two-subject"),
                              subjects=[ap["record"], record_b],
                              container_path=str(ap["container"]), attempt_id=ATTEMPT_ID)
    monkeypatch.chdir(ap["root"])
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    assert len(report["attestation"]["observations"]) == 2
    return record_b, report


def _json_file(ap, name, payload) -> str:
    path = pathlib.Path(ap["evidence_dir"]) / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return str(path)


# ============================================================================================
# 6/7 -- PRE-EXISTING BLOCKER CONSTRUCTIONS (the precedence matrix)
# ============================================================================================
def _preexisting_break(ap, axis):
    """Return ``(overrides, expected_blocked_by)`` for exactly one pre-existing blocker.

    Each row is constructed so that every EARLIER gate in ``build_receipt`` passes and the named
    gate is the first failing one -- that is what makes ``m3_blocked_by`` comparable.
    """
    if axis == GATE_NO_VERIFIER_REPORT:
        return {"verifier_report_path": None}, GATE_NO_VERIFIER_REPORT
    if axis == GATE_NO_CONTAINER_MEASUREMENT:
        return {"container_measurement_path": None}, GATE_NO_CONTAINER_MEASUREMENT
    if axis == GATE_NO_RESOURCE_EVIDENCE:
        return {"resource_evidence_path": None}, GATE_NO_RESOURCE_EVIDENCE
    if axis == GATE_RESOURCE_FAILURE:
        payload = json.loads(pathlib.Path(ap["lease_path"]).read_text())
        payload["resource_failure"] = "SYNTHETIC_LEASE_FAULT"
        path = _json_file(ap, "lease-resource-failure.json", payload)
        return {"resource_evidence_path": path}, GATE_RESOURCE_FAILURE
    if axis == GATE_RESOURCE_NOT_SUBSTANTIVE:
        path = _json_file(ap, "lease-not-substantive.json", {"resource_failure": None})
        return {"resource_evidence_path": path}, GATE_RESOURCE_NOT_SUBSTANTIVE
    if axis == GATE_SUITE:
        return {"module_execution_path": None}, GATE_SUITE
    if axis == GATE_CANDIDATE:
        return {"candidate_sha": "b" * 40}, GATE_CANDIDATE
    if axis == GATE_NO_TESTS_PASSED:
        # `True` is not an exact non-bool integer, and the honest suite derivation accepts it
        # (True == 1 == the honest modules_passed), so this isolates the NO_TESTS_PASSED gate.
        return {"passed": True}, GATE_NO_TESTS_PASSED
    if axis == GATE_VERIFIER_REPORT_INVALID:
        att = _rehash(dict(ap["attestation"], agreement="DISAGREE"))
        report = _bare_report(ap, att)
        path = _json_file(ap, "report-agreement-disagree.json", report)
        return {"verifier_report_path": path}, GATE_VERIFIER_REPORT_INVALID
    if axis == GATE_NO_DISCRIMINATING:
        return {"discriminating_report_path": None}, GATE_NO_DISCRIMINATING
    raise AssertionError(f"unknown pre-existing axis: {axis!r}")


PREEXISTING_AXES = (
    GATE_NO_VERIFIER_REPORT,
    GATE_NO_CONTAINER_MEASUREMENT,
    GATE_NO_RESOURCE_EVIDENCE,
    GATE_RESOURCE_FAILURE,
    GATE_RESOURCE_NOT_SUBSTANTIVE,
    GATE_SUITE,
    GATE_CANDIDATE,
    GATE_NO_TESTS_PASSED,
    GATE_VERIFIER_REPORT_INVALID,
    GATE_NO_DISCRIMINATING,
)


# ============================================================================================
# 1 -- M3-R1 attestation evidence digest: own axis + QC BLOCKED (receipt seam)
# ============================================================================================
#: JSON-surviving mutations: ``(label, mutate(att) -> att, expected axis)``.
DIGEST_JSON_MUTATIONS = (
    ("absent", lambda att: {k: v for k, v in att.items() if k != "evidence_digest"}, AXIS_DIGEST_ABSENT),
    ("none", lambda att: dict(att, evidence_digest=None), AXIS_DIGEST_ABSENT),
    ("int", lambda att: dict(att, evidence_digest=7), AXIS_DIGEST_MALFORMED),
    ("list", lambda att: dict(att, evidence_digest=[1, 2]), AXIS_DIGEST_MALFORMED),
    ("len63", lambda att: dict(att, evidence_digest="a" * 63), AXIS_DIGEST_MALFORMED),
    ("len65", lambda att: dict(att, evidence_digest="a" * 65), AXIS_DIGEST_MALFORMED),
    ("nonhex", lambda att: dict(att, evidence_digest="z" * 64), AXIS_DIGEST_MALFORMED),
    ("uppercase", lambda att: dict(att, evidence_digest="A" * 64), AXIS_DIGEST_MALFORMED),
    ("all_zero", lambda att: dict(att, evidence_digest="0" * 64), AXIS_DIGEST_MISMATCH),
    ("other_hex", lambda att: dict(att, evidence_digest="f" * 64), AXIS_DIGEST_MISMATCH),
)


@pytest.mark.parametrize("label,mutate,axis", DIGEST_JSON_MUTATIONS,
                         ids=[row[0] for row in DIGEST_JSON_MUTATIONS])
def test_m3r1_digest_declaration_refused_with_its_own_axis_and_qc_blocked(ap, label, mutate, axis):
    """M3-R1 (receipt + QC): a forged declaration refuses on its OWN axis, never as a stand-in."""
    _assert_honest_claimable(ap)
    # The honest verifier seam accepts the untouched producer attestation with no errors.
    accepted, errors = _verify(ap, ap["attestation"])
    assert accepted is not None and errors == [], errors

    forged = mutate(copy.deepcopy(ap["attestation"]))
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name=f"report-digest-{label}")
    assert _has(_evidence_errors(receipt), axis), (label, _evidence_errors(receipt))
    assert receipt["m3_would_be_claimable"] is False, label
    # The authority axis did NOT fire: the digest declaration is the only broken variable, so the
    # subject-authority gate is demonstrably not what refused this receipt.
    assert _authority_gating(receipt) == [], (label, _authority_gating(receipt))

    # QC: BLOCKED, and the rest of the QC consumption path still resolves the identity -- so the
    # M3-R1 digest gate is the variable, not a vacuous always-BLOCKED status.
    assert _qc_status(ap, attestation=forged) == "BLOCKED", label
    origin = may_consume_for_binding_origin(ap["record"], forged,
                                           source_content_digest=ap["measurement"]["source_bytes_sha256"])
    assert origin == authority.evidence_digest(REFINEMENT, ap["record"]), label


#: Exact-type attacks that CANNOT survive a JSON round trip, so they are applied at the seam.
DIGEST_DIRECT_MUTATIONS = (
    ("bytes", lambda att: dict(att, evidence_digest=b"0" * 64), AXIS_DIGEST_MALFORMED),
    ("lying_str_zeros", lambda att: dict(att, evidence_digest=_LyingStr("0" * 64)),
     AXIS_DIGEST_MALFORMED),
    ("lying_str_correct", lambda att: dict(att, evidence_digest=_LyingStr(
        authority.evidence_digest(ATTESTATION, att))), AXIS_DIGEST_MALFORMED),
    ("lying_len_str", lambda att: dict(att, evidence_digest=_LyingLenStr("a")),
     AXIS_DIGEST_MALFORMED),
)


@pytest.mark.parametrize("label,mutate,axis", DIGEST_DIRECT_MUTATIONS,
                         ids=[row[0] for row in DIGEST_DIRECT_MUTATIONS])
def test_m3r1_digest_exact_type_attacks_are_refused_at_both_seams(ap, label, mutate, axis):
    """A lying ``str`` subclass / non-string is never admitted as the declared identity."""
    _assert_honest_claimable(ap)
    forged = mutate(copy.deepcopy(ap["attestation"]))
    accepted, errors = _verify(ap, forged)
    assert accepted is None, label
    assert _has(errors, axis), (label, errors)
    assert _qc_status(ap, attestation=forged) == "BLOCKED", label


def test_m3r1_honest_producer_digest_is_accepted_and_pass(ap):
    """POSITIVE CONTROL: the only in-repo producer's own declaration is accepted at both seams."""
    receipt = _assert_honest_claimable(ap)
    accepted, errors = _verify(ap, ap["attestation"])
    assert accepted is ap["attestation"] and errors == [], errors
    verdict = authority.assert_evidence_digest(ATTESTATION, ap["attestation"])
    assert authority.is_refusal(verdict) is False
    assert authority.evidence_digest(ATTESTATION, ap["attestation"]) == \
        ap["attestation"]["evidence_digest"]
    assert _has(_evidence_errors(receipt), AXIS_DIGEST_ABSENT) is False


# ============================================================================================
# 2 -- M3-R2 observed-evidence-ref equality (QC seam + A-prime receipt seam)
# ============================================================================================
def _set_first_observation_ref(att, value):
    if value is _ABSENT:
        return _rehash(_mutate_first_observation(
            att, lambda o: o.__delitem__("observed_evidence_ref")))
    return _rehash(_mutate_first_observation(
        att, lambda o: o.__setitem__("observed_evidence_ref", value)))


def test_m3r2_arbitrary_hex_ref_is_blocked_and_exact_identity_passes(ap):
    """M3-R2: shape is not identity -- the ref must BE the recomputed consumed-support identity."""
    receipt = _assert_honest_claimable(ap)
    assert _has(_evidence_errors(receipt), AXIS_SA_EVIDENCE_REF) is False
    record = ap["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    arbitrary = hashlib.sha256(b"tf3-never-recomputed-from-any-record").hexdigest()
    assert arbitrary != identity and is_evidence_ref(arbitrary) is True

    forged = _set_first_observation_ref(copy.deepcopy(ap["attestation"]), arbitrary)
    # The forgery is self-consistently rehashed and passes every PRE-EXISTING observation check.
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    assert _qc_status(ap, attestation=forged) == "BLOCKED"
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=ap["measurement"]["source_bytes_sha256"]) is None
    # The A-prime receipt seam independently refuses it on its own evidence-ref axis.
    refused = _build(ap, subject_authority=record, report=_bare_report(ap, forged),
                     name="report-arbitrary-ref")
    assert _has(_authority_gating(refused), AXIS_SA_EVIDENCE_REF), _authority_gating(refused)
    assert refused["m3_blocked_by"] == AXIS_SA_INVALID
    assert refused["m3_would_be_claimable"] is False

    # POSITIVE CONTROL: the exact recomputed identity passes BOTH seams.
    pinned = _set_first_observation_ref(copy.deepcopy(ap["attestation"]), identity)
    assert _qc_status(ap, attestation=pinned) == "PASS"
    assert may_consume_for_binding_origin(
        record, pinned, source_content_digest=ap["measurement"]["source_bytes_sha256"]) == identity
    accepted = _build(ap, subject_authority=record, report=_bare_report(ap, pinned),
                      name="report-pinned-ref")
    assert accepted["m3_would_be_claimable"] is True, accepted["evidence_errors"]


M3R2_MALFORMED_REFS = (
    ("absent", _ABSENT),
    ("none", None),
    ("nonhex64", "z" * 64),
    ("uppercase64", "A" * 64),
    ("hex63", "a" * 63),
    ("hex65", "a" * 65),
    ("lying_str", _LyingStr("z" * 64)),
    ("lying_len_str", _LyingLenStr("a")),
    ("int", 7),
)


@pytest.mark.parametrize("label,value", M3R2_MALFORMED_REFS,
                         ids=[row[0] for row in M3R2_MALFORMED_REFS])
def test_m3r2_non_hex_and_lying_subclass_reference_is_blocked(ap, label, value):
    """A 64-char NON-hex value and a lying ``str`` subclass are not evidence identities."""
    _assert_honest_claimable(ap)
    forged = _set_first_observation_ref(copy.deepcopy(ap["attestation"]), value)
    if value is not _ABSENT:
        assert is_evidence_ref(value) is False, label
    assert _qc_status(ap, attestation=forged) == "BLOCKED", label
    assert may_consume_for_binding_origin(
        ap["record"], forged,
        source_content_digest=ap["measurement"]["source_bytes_sha256"]) is None, label
    refused = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name=f"report-ref-{label}")
    assert _has(_authority_gating(refused), AXIS_SA_EVIDENCE_REF), (label, _authority_gating(refused))
    assert refused["m3_would_be_claimable"] is False, label


# ============================================================================================
# 3 -- M-R1 named-byte/stream binding and M-R2 endpoint-membership rederivation
# ============================================================================================
def _mutate_stream_pair(stream):
    def mutate(observation):
        observation["claimed_stream_index"] = stream
        observation["measured_stream_index"] = stream
        observation["stream_identity_matches"] = True
        observation["observed_result"] = None
    return mutate


def test_mr1_stream_identity_forgery_is_refused_with_honest_positive(ap):
    """M-R1: the named bytes decide the stream; caller-authored scalars cannot agree it into being."""
    _assert_honest_claimable(ap)
    accepted, errors = _verify(ap, ap["attestation"])
    assert errors == [], errors

    # Representative forgery: the observation pair self-consistently claims stream 1 while the
    # named bytes measure stream 0, with the summary boolean left True.
    forged = _rehash(_mutate_first_observation(
        copy.deepcopy(ap["attestation"]), _mutate_stream_pair(1)))
    observations = forged["observations"]
    assert observations[0]["claimed_stream_index"] == observations[0]["measured_stream_index"] == 1
    assert observations[0]["stream_identity_matches"] is True
    assert ap["measurement"]["stream_index"] == 0
    accepted, errors = _verify(ap, forged)
    assert accepted is None
    assert _has(errors, AXIS_NAMED_BYTE_STREAM), errors
    assert _has(errors, AXIS_MEASUREMENT_STREAM), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-stream-forgery")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False


def test_mr1_alternate_named_bytes_is_refused_with_honest_positive(ap):
    """M-R1: a self-consistently rehashed attestation over DIFFERENT named bytes is refused."""
    _assert_honest_claimable(ap)
    alternate = pathlib.Path(ap["root"]) / "alternate.mp4"
    alternate.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 41)))
    alternate_digest = parse_iso_bmff_timing(alternate)["source_bytes_sha256"]
    assert alternate_digest != ap["measurement"]["source_bytes_sha256"]

    forged = dict(copy.deepcopy(ap["attestation"]),
                  named_inputs=[str(alternate)], named_input_digest=alternate_digest)
    forged = _rehash(forged)
    # The forger's declaration is internally consistent: re-hashing the alternate bytes matches.
    from gate3.evidence import is_verifier_produced
    assert is_verifier_produced(forged) is True
    accepted, errors = _verify(ap, forged)
    assert accepted is None, errors
    assert _has(errors, AXIS_NAMED_INPUT_DIGEST), errors
    # The forger's own declaration agrees with the alternate bytes, so the ATTESTATION-side axis
    # does not fire; the RECEIPT-side (caller-resolved) named-byte identity is what refuses it.
    assert _has(errors, AXIS_NAMED_BYTE_DIGEST_DECLARED), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-alternate-bytes")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False


M_R2_ENDPOINT_FORGERY = (
    ("non_member_end", lambda o: o.__setitem__("end_ticks", 7), AXIS_ENDPOINT_END),
    ("non_member_start", lambda o: o.__setitem__("start_ticks", 3),
     "ENDPOINT_MEMBERSHIP_START_NOT_A_PTS_MEMBER"),
    ("tail_not_rederived",
     lambda o: (o.__setitem__("end_is_stream_tail", True), o.__setitem__("end_ticks", 80)),
     AXIS_ENDPOINT_TAIL),
    ("domain_not_admitted", lambda o: o.__setitem__("time_domain", "source_frame"),
     "ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED"),
    ("domain_lying_subclass", lambda o: o.__setitem__("time_domain", _LyingStr("source_frame")),
     "ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED"),
)


@pytest.mark.parametrize("label,mutate,axis", M_R2_ENDPOINT_FORGERY,
                         ids=[row[0] for row in M_R2_ENDPOINT_FORGERY])
def test_mr2_endpoint_membership_forgery_is_refused_with_honest_positive(ap, label, mutate, axis):
    """M-R2: membership is REDERIVED from the measured named bytes, never read from a boolean."""
    _assert_honest_claimable(ap)
    measured_pts = tuple(ap["measurement"]["pts_ticks"])
    assert measured_pts == (0, 40, 80, 120), measured_pts

    forged = _rehash(_mutate_first_observation(copy.deepcopy(ap["attestation"]), mutate))
    observation = forged["observations"][0]
    # The producer's summary boolean is left True on purpose: it is a label, not evidence.
    observation["endpoints_are_pts_members"] = True
    accepted, errors = _verify(ap, forged)
    assert accepted is None, label
    assert _has(errors, axis), (label, errors)
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name=f"report-endpoint-{label}")
    assert receipt["m3_would_be_claimable"] is False, label
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID, (label, receipt["m3_blocked_by"])
    # A3 prime: the endpoint-identity forgery is ALSO refused against the authoritative record, so
    # the two independent predicates co-report rather than substituting for one another.
    if label in ("non_member_end", "tail_not_rederived"):
        assert _has(_authority_gating(receipt), AXIS_SA_INTERVAL), _authority_gating(receipt)


def _honest_tail_record(ap, *, revision="rev-tf3-tail"):
    """A real STREAM-TAIL refinement over the SAME named bytes: the producer's own tail branch.

    ``refine`` sets ``end_is_stream_tail`` when the requested end is NOT a boundary PTS member and
    the byte-bound ``tail_end`` primitive rederives it, so the end tick here is the derived tail
    (160 over the measured ``(0, 40, 80, 120)`` enumeration), not a presentation-PTS member.
    """
    measurement = ap["measurement"]
    pts = list(measurement["pts_ticks"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(pts))
    record = refine(
        table, (pts[0], pts[-1] + (pts[-1] - pts[-2])),
        attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY, time_domain="source_pts",
        precision="source-pts", source_revision_id=revision,
        source_content_digest=measurement["source_bytes_sha256"],
        stream_index=measurement["stream_index"], container_path=str(ap["container"]))
    assert is_binding_eligible(record) is True, record
    assert record.get("end_is_stream_tail") is True, record
    assert record["end_ticks"] not in tuple(pts)
    return record


def test_mr2_tail_end_rederivation_honest_positive(ap):
    """POSITIVE CONTROL for the tail branch, at BOTH the verifier/receipt seam and the authority."""
    _assert_honest_claimable(ap)
    assert ap["record"].get("end_is_stream_tail") is False
    tail_record = _honest_tail_record(ap)
    assert tail_record["refinement_id"] != ap["record"]["refinement_id"]

    from gate3.verify import build_verifier_attestation_from_re_derivation
    tail_att = build_verifier_attestation_from_re_derivation(
        subjects=[tail_record], container_path=str(ap["container"]), attempt_id=ATTEMPT_ID)
    assert tail_att["agreement"] == "AGREE", tail_att
    assert tail_att["observations"][0]["end_is_stream_tail"] is True
    assert tail_att["observations"][0]["tail_matches_measured_tail"] is True
    assert tail_att["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT, tail_record)

    # The verifier seam rederives the tail over the measured named bytes with no errors at all.
    accepted, errors = verify_verifier_report(
        _bare_report(ap, tail_att), subject_ref=tail_record["refinement_id"],
        source_content_digest=ap["measurement"]["source_bytes_sha256"],
        stream_index=ap["measurement"]["stream_index"], expected_verifier_attempt_id=ATTEMPT_ID)
    assert accepted is tail_att and errors == [], errors
    # ... and the FULL receipt reaches claimability through the tail authority.
    receipt = _build(ap, subject_authority=tail_record, report=_bare_report(ap, tail_att),
                     subject_ref=tail_record["refinement_id"], name="report-honest-tail")
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert _authority_gating(receipt) == []


# ============================================================================================
# 4 -- Subject-set equality (declared coverage must BE the observed subject set)
# ============================================================================================
def test_subject_set_equality_refuses_ghost_duplicate_and_omission(ap, monkeypatch):
    """W-C/A-prime: declared coverage must be exactly the observed subject set (order-insensitive)."""
    _assert_honest_claimable(ap)
    record_b, report = _two_subject_env(ap, monkeypatch)
    ids = [ap["record"]["refinement_id"], record_b["refinement_id"]]

    # POSITIVE CONTROL: the honest two-subject attestation claims both and reaches claimability.
    honest = _build(ap, subject_authority=ap["record"], report=report, name="report-two-subject")
    assert honest["m3_would_be_claimable"] is True, honest["evidence_errors"]
    assert _has(_evidence_errors(honest), AXIS_SUBJECT_SET) is False

    # SHUFFLED ORDER: a set claim is order-insensitive, so reordering is accepted.
    shuffled_att = _rehash(dict(report["attestation"], subject_assertion_refs=[ids[1], ids[0]]))
    shuffled = _build(ap, subject_authority=ap["record"],
                      report=_bare_report(ap, shuffled_att), name="report-two-subject-shuffled")
    assert shuffled["m3_would_be_claimable"] is True, shuffled["evidence_errors"]

    # GHOST APPEND: an extra declared cover with no observation is refused.
    ghost_att = _rehash(dict(report["attestation"],
                             subject_assertion_refs=[ids[0], ids[1], "ref_" + "0" * 16]))
    accepted, errors = _verify(ap, ghost_att)
    assert accepted is None and _has(errors, AXIS_SUBJECT_SET), errors
    ghost = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, ghost_att),
                   name="report-two-subject-ghost")
    assert ghost["m3_would_be_claimable"] is False

    # DUPLICATE DECLARED ENTRY: an inflated coverage list adds no subject and is refused.
    duplicate_att = _rehash(dict(report["attestation"],
                                 subject_assertion_refs=[ids[0], ids[0], ids[1]]))
    accepted, errors = _verify(ap, duplicate_att)
    assert accepted is None and _has(errors, AXIS_SUBJECT_SET), errors
    duplicate = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, duplicate_att),
                       name="report-two-subject-duplicate")
    assert duplicate["m3_would_be_claimable"] is False

    # OMITTED OBSERVED SUBJECT: dropping a real observed subject is refused (the ghost's converse).
    omitted_att = _rehash(dict(report["attestation"], subject_assertion_refs=[ids[0]]))
    accepted, errors = _verify(ap, omitted_att)
    assert accepted is None and _has(errors, AXIS_SUBJECT_SET), errors
    omitted = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, omitted_att),
                     name="report-two-subject-omitted")
    assert omitted["m3_would_be_claimable"] is False


# ============================================================================================
# 5 -- verifier attempt / named-input digest / disjointness / agreement re-locks
# ============================================================================================
def test_verifier_attempt_binding_is_relocked(ap):
    _assert_honest_claimable(ap)
    accepted, errors = _verify(ap, ap["attestation"])
    assert accepted is not None and errors == []

    forged = dict(copy.deepcopy(ap["attestation"]), verifier_attempt_id="attempt-someone-else")
    accepted, errors = _verify(ap, forged)
    assert accepted is None and _has(errors, AXIS_VERIFIER_ATTEMPT), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-attempt-mismatch")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False


def test_named_input_digest_binding_is_relocked(ap):
    _assert_honest_claimable(ap)
    # (a) a forged declaration is rejected by the named-input byte re-hash.
    forged = dict(copy.deepcopy(ap["attestation"]), named_input_digest="0" * 64)
    accepted, errors = _verify(ap, forged)
    assert accepted is None and _has(errors, AXIS_ATTESTATION_INVALID), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-named-input-digest")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False

    # (b) a SELF-CONSISTENTLY rehashed retarget to another byte source is still refused.
    alternate = pathlib.Path(ap["root"]) / "other-source.mp4"
    alternate.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40, 40)))
    retargeted = _rehash(dict(copy.deepcopy(ap["attestation"]),
                              named_inputs=[str(alternate)],
                              named_input_digest=parse_iso_bmff_timing(alternate)["source_bytes_sha256"]))
    accepted, errors = _verify(ap, retargeted)
    assert accepted is None and _has(errors, AXIS_NAMED_INPUT_DIGEST), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, retargeted),
                     name="report-named-input-retarget")
    assert receipt["m3_would_be_claimable"] is False


def test_verifier_producer_disjointness_is_relocked(ap):
    _assert_honest_claimable(ap)
    forged = dict(copy.deepcopy(ap["attestation"]),
                  producing_entry_point_ids=list(ap["attestation"]["producing_entry_point_ids"])
                  + [VERIFIER_ID])
    assert VERIFIER_ID in forged["producing_entry_point_ids"]
    accepted, errors = _verify(ap, forged)
    assert accepted is None and _has(errors, AXIS_ATTESTATION_INVALID), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-disjointness")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False


def test_agreement_is_relocked(ap):
    _assert_honest_claimable(ap)
    forged = _rehash(dict(copy.deepcopy(ap["attestation"]), agreement="DISAGREE"))
    accepted, errors = _verify(ap, forged)
    assert accepted is None and _has(errors, AXIS_VERIFIER_DID_NOT_AGREE), errors
    receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                     name="report-agreement")
    assert receipt["m3_blocked_by"] == GATE_VERIFIER_REPORT_INVALID
    assert receipt["m3_would_be_claimable"] is False


# ============================================================================================
# 6 -- PRECEDENCE: absent authority + a broken pre-existing axis -> the pre-existing blocker wins
# ============================================================================================
@pytest.mark.parametrize("axis", PREEXISTING_AXES)
def test_preexisting_blocker_wins_over_absent_authority(ap, axis):
    """The A-prime gate is APPENDED LAST: it co-reports but never reorders ``m3_blocked_by``."""
    control = _assert_honest_claimable(ap)
    assert control["m3_blocked_by"] is None

    # Control for the row itself: authority ABSENT with everything else honest names the NEW gate.
    absent_only = _build(ap, subject_authority=None, name=f"report-absent-{axis}")
    assert absent_only["m3_blocked_by"] == AXIS_SA_NOT_BOUND, absent_only["m3_blocked_by"]
    assert absent_only["m3_would_be_claimable"] is False
    assert _authority_gating(absent_only) == [AXIS_SA_NOT_BOUND]

    overrides, expected = _preexisting_break(ap, axis)
    receipt = _build(ap, subject_authority=None, name=f"report-absent-plus-{axis}", **overrides)
    assert receipt["m3_blocked_by"] == expected, (axis, receipt["m3_blocked_by"])
    assert receipt["m3_would_be_claimable"] is False, axis
    # BOTH gates genuinely fired: the pre-existing one is named first, the new one co-reports.
    assert _has(_authority_gating(receipt), AXIS_SA_NOT_BOUND), (axis, _authority_gating(receipt))
    assert _has(_evidence_errors(receipt), AXIS_SA_NOT_BOUND), axis
    assert receipt["subject_authority_advisory_errors"] == [], axis


@pytest.mark.parametrize("axis", PREEXISTING_AXES)
def test_preexisting_blocker_wins_over_valid_authority(ap, axis):
    """With a VALID authority supplied the pre-existing blocker still owns ``m3_blocked_by``."""
    _assert_honest_claimable(ap)
    overrides, expected = _preexisting_break(ap, axis)
    receipt = _build(ap, subject_authority=ap["record"],
                     name=f"report-valid-plus-{axis}", **overrides)
    assert receipt["m3_blocked_by"] == expected, (axis, receipt["m3_blocked_by"])
    assert receipt["m3_would_be_claimable"] is False, axis
    # A present record can never name the absence axis, whatever else is broken.
    assert _has(_authority_gating(receipt), AXIS_SA_NOT_BOUND) is False, axis


def test_claimability_requires_valid_authority_and_all_preexisting_axes(ap):
    """The full INVARIANT matrix: each single broken term is nonclaimable, the honest row is claimable."""
    honest = _assert_honest_claimable(ap)
    assert honest["m3_blocked_by"] is None and honest["m3_would_be_claimable"] is True

    # (a) the authority term alone: absent / present-but-invalid / valid.
    absent = _build(ap, subject_authority=None, name="invariant-absent")
    assert (absent["m3_blocked_by"], absent["m3_would_be_claimable"]) == (AXIS_SA_NOT_BOUND, False)
    invalid = _build(ap, subject_authority={"evidence_class": "MATCHED"}, name="invariant-invalid")
    assert (invalid["m3_blocked_by"], invalid["m3_would_be_claimable"]) == (AXIS_SA_INVALID, False)
    assert _has(_authority_gating(invalid), AXIS_SA_KIND), _authority_gating(invalid)

    # (b) each pre-existing term alone, with the authority VALID -> nonclaimable, and the authority
    # gate itself reports NO error (so the pre-existing term is the only broken variable).
    clean_rows = []
    for axis in PREEXISTING_AXES:
        overrides, expected = _preexisting_break(ap, axis)
        receipt = _build(ap, subject_authority=ap["record"], name=f"invariant-{axis}", **overrides)
        assert receipt["m3_blocked_by"] == expected, (axis, receipt["m3_blocked_by"])
        assert receipt["m3_would_be_claimable"] is False, axis
        if _authority_gating(receipt) == []:
            clean_rows.append(axis)
        else:
            # Only the rows that withhold the PRESENTED attestation may diagnose subject authority:
            # there is nothing for the record to bind to when the report/measurement is missing.
            assert axis in (GATE_NO_VERIFIER_REPORT, GATE_NO_CONTAINER_MEASUREMENT), (
                axis, _authority_gating(receipt))
    assert len(clean_rows) == len(PREEXISTING_AXES) - 2, clean_rows

    # (c) the authority term is not claimable-by-itself either: authority valid but a pre-existing
    # axis broken is still False (already asserted above), and authority valid alone is not enough
    # without the pre-existing checks -- both directions are therefore exercised.
    assert honest["subject_authority_errors"] == []


# ============================================================================================
# 8 -- ADVISORY MODE
# ============================================================================================
def test_advisory_default_gates_per_cause_axes(ap):
    """The DEFAULT (``False``) is NOT advisory: a non-frozen per-cause axis gates claimability."""
    _assert_honest_claimable(ap)
    receipt = _build(ap, subject_authority={"evidence_class": "MATCHED"}, name="advisory-default")
    assert receipt["subject_authority_advisory_errors"] == []
    gating = _authority_gating(receipt)
    assert AXIS_SA_INVALID in gating and AXIS_SA_KIND in gating, gating
    assert receipt["m3_blocked_by"] == AXIS_SA_INVALID
    assert receipt["m3_would_be_claimable"] is False


def test_advisory_demotes_only_non_frozen_per_cause_axes(ap):
    """``subject_authority_advisory=True`` demotes the per-cause axes into the advisory list."""
    _assert_honest_claimable(ap, advisory=True)
    receipt = _build(ap, subject_authority={"evidence_class": "MATCHED"},
                     subject_authority_advisory=True, name="advisory-on")
    assert _authority_gating(receipt) == [], _authority_gating(receipt)
    advisory = _authority_advisory(receipt)
    assert AXIS_SA_INVALID in advisory and AXIS_SA_KIND in advisory, advisory
    # Demotion is exactly that: the receipt becomes claimable again once the only broken axis is a
    # demoted non-frozen one, which is the specified advisory semantics.
    assert receipt["m3_blocked_by"] is None, receipt["m3_blocked_by"]
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]


def test_advisory_frozen_interval_axis_always_gates(ap):
    """FROZEN: an interval mismatch gates in advisory mode exactly as it does by default."""
    _assert_honest_claimable(ap)
    forged = _rehash(_mutate_first_observation(
        copy.deepcopy(ap["attestation"]), lambda o: o.__setitem__("end_ticks", 40)))
    # `40` IS a valid presentation-PTS member, so M-R2 endpoint membership is satisfied and the
    # verifier seam accepts: only the interval-identity binding can refuse this observation.
    assert 40 in tuple(ap["measurement"]["pts_ticks"])
    accepted, errors = _verify(ap, forged)
    assert accepted is not None and errors == [], errors

    for advisory in (False, True):
        receipt = _build(ap, subject_authority=ap["record"], report=_bare_report(ap, forged),
                         subject_authority_advisory=advisory,
                         name=f"report-frozen-interval-{advisory}")
        gating = _authority_gating(receipt)
        assert AXIS_SA_INTERVAL in gating, (advisory, gating)
        assert AXIS_SA_INVALID in gating, (advisory, gating)
        assert AXIS_SA_INTERVAL not in _authority_advisory(receipt), advisory
        assert receipt["m3_blocked_by"] == AXIS_SA_INVALID, (advisory, receipt["m3_blocked_by"])
        assert receipt["m3_would_be_claimable"] is False, advisory


def test_advisory_frozen_absence_axis_always_gates(ap):
    """FROZEN: a MISSING authority is nonclaimable in advisory mode too."""
    _assert_honest_claimable(ap)
    for advisory in (False, True):
        receipt = _build(ap, subject_authority=None, subject_authority_advisory=advisory,
                         name=f"report-frozen-absent-{advisory}")
        assert _authority_gating(receipt) == [AXIS_SA_NOT_BOUND], (advisory, _authority_gating(receipt))
        assert receipt["m3_blocked_by"] == AXIS_SA_NOT_BOUND, (advisory, receipt["m3_blocked_by"])
        assert receipt["m3_would_be_claimable"] is False, advisory
        assert _authority_advisory(receipt) == [], advisory


def test_advisory_frozen_and_non_frozen_axes_coexist(ap):
    """A frozen axis gates while a coexisting non-frozen axis is demoted -- in ONE receipt."""
    _assert_honest_claimable(ap)
    record = copy.deepcopy(ap["record"])
    record["source_content_digest"] = "d" * 64
    forged = _rehash(_mutate_first_observation(
        copy.deepcopy(ap["attestation"]), lambda o: o.__setitem__("end_ticks", 40)))
    receipt = _build(ap, subject_authority=record, report=_bare_report(ap, forged),
                     subject_authority_advisory=True, name="report-frozen-plus-nonfrozen")
    gating = _authority_gating(receipt)
    advisory = _authority_advisory(receipt)
    assert AXIS_SA_INTERVAL in gating and AXIS_SA_INVALID in gating, gating
    assert _has(advisory, AXIS_SA_SOURCE) or _has(advisory, AXIS_SA_NOT_BYTE_BOUND), advisory
    for axis in advisory:
        assert axis not in AXIS_SA_FROZEN, advisory
    assert receipt["m3_blocked_by"] == AXIS_SA_INVALID
    assert receipt["m3_would_be_claimable"] is False


def test_advisory_cannot_demote_an_undiagnosed_primitive_refusal(ap):
    """Advisory mode never turns an UNEXPLAINED primitive refusal into a claim."""
    from gate3.receipt import authoritative_subject_errors

    _assert_honest_claimable(ap, advisory=True)
    record = ap["record"]
    exploding = _ExplodingDict()
    for advisory in (False, True):
        gating = authoritative_subject_errors(
            exploding, copy.deepcopy(ap["attestation"]), subject_ref=record["refinement_id"],
            source_content_digest=ap["measurement"]["source_bytes_sha256"],
            measured_stream_index=ap["measurement"]["stream_index"],
            authoritative_subject_ref=record["refinement_id"], advisory=advisory)
        assert gating == [AXIS_SA_INVALID], (advisory, gating)


# ============================================================================================
# 9 -- DETERMINISM / repeat / persisted-JSON round trip
# ============================================================================================
def _fingerprint(receipt) -> str:
    return json.dumps(receipt, sort_keys=True)


def test_receipt_is_byte_identical_across_repeated_calls(ap):
    _assert_honest_claimable(ap)
    first = _build(ap, subject_authority=ap["record"])
    second = _build(ap, subject_authority=ap["record"])
    # The identical call shape expressed directly through the public kwargs: same inputs, no
    # `out_dir`, no persisted mutation -> the SAME path/digest fields and the same verdicts.
    third = build_receipt(**_receipt_kwargs(ap, authoritative_subject_record=ap["record"]))
    assert _fingerprint(first) == _fingerprint(second)
    assert _fingerprint(first) == _fingerprint(third)

    # The absent-authority diagnostic receipt is equally deterministic.
    absent_a = _build(ap, subject_authority=None)
    absent_b = _build(ap, subject_authority=None)
    assert _fingerprint(absent_a) == _fingerprint(absent_b)
    assert absent_a["m3_would_be_claimable"] is False

    # A refused authority is deterministic too.
    invalid_a = _build(ap, subject_authority={"evidence_class": "MATCHED"})
    invalid_b = _build(ap, subject_authority={"evidence_class": "MATCHED"})
    assert _fingerprint(invalid_a) == _fingerprint(invalid_b)


def test_receipt_persisted_json_round_trip_is_byte_identical(ap):
    _assert_honest_claimable(ap)
    out_dir = pathlib.Path(ap["tmp"]) / "receipt-out"
    persisted = _build(ap, subject_authority=ap["record"], out_dir=out_dir)
    assert persisted["m3_would_be_claimable"] is True
    text = (out_dir / "receipt.json").read_text()
    reread = json.loads(text)
    assert reread == persisted
    assert text == json.dumps(persisted, indent=2, sort_keys=True)
    assert _fingerprint(reread) == _fingerprint(persisted)

    # A second persisted build over the SAME inputs is byte-identical to the first on disk.
    second_dir = pathlib.Path(ap["tmp"]) / "receipt-out-2"
    second = _build(ap, subject_authority=ap["record"], out_dir=second_dir)
    assert (second_dir / "receipt.json").read_text() == text
    assert _fingerprint(second) == _fingerprint(reread)

    # The absent-authority receipt also survives its persisted round trip byte-identically.
    absent_dir = pathlib.Path(ap["tmp"]) / "receipt-absent"
    absent = _build(ap, subject_authority=None, out_dir=absent_dir)
    absent_text = (absent_dir / "receipt.json").read_text()
    assert json.loads(absent_text) == absent
    assert absent_text == json.dumps(absent, indent=2, sort_keys=True)


# ============================================================================================
# 10 -- NEVER-RAISE fuzz
# ============================================================================================
def _fuzzed_authority_records(ap):
    """``(label, record, must_refuse)`` fuzz corpus for the authority input.

    ``must_refuse=False`` marks the HONEST-PARITY row: an irrelevant extra key on an otherwise valid
    record carries no refinement evidence, so it neither widens authority nor creates a spurious
    refusal.
    """
    honest = copy.deepcopy(ap["record"])
    rows = [
        ("none", None), ("int", 0), ("float", 1.5), ("bool", True), ("empty_str", ""),
        ("bytes", b""), ("empty_list", []), ("empty_dict", {}), ("tuple", ()), ("object", object()),
        ("measured_only", {"evidence_class": "MEASURED"}),
        ("matched_only", {"evidence_class": "MATCHED"}),
        ("lowercase_class", {"evidence_class": "measured"}),
        ("lying_class", {"evidence_class": _LyingStr("MEASURED")}),
        ("int_class", {"evidence_class": 1}),
        ("honest_lying_class", dict(honest, evidence_class=_LyingStr("MEASURED"))),
        ("attempt_bytes", dict(honest, attempt_id=b"attempt")),
        ("attempt_none", dict(honest, attempt_id=None)),
        ("revision_float", dict(honest, source_revision_id=1.0)),
        ("stream_lying_int", dict(honest, stream_index=_LyingInt(0))),
        ("stream_float", dict(honest, stream_index=0.0)),
        ("start_lying_int", dict(honest, start_ticks=_LyingInt(0))),
        ("start_nan", dict(honest, start_ticks=float("nan"))),
        ("end_inf", dict(honest, end_ticks=float("inf"))),
        ("domain_lying_str", dict(honest, time_domain=_LyingStr("source_pts"))),
        ("domain_bytes", dict(honest, time_domain=b"source_pts")),
        ("refid_lying_str", dict(honest, refinement_id=_LyingStr("ref_deadbeefdeadbeef"))),
        ("refid_none", dict(honest, refinement_id=None)),
        ("source_nan", dict(honest, source_content_digest=float("nan"))),
        ("source_bytes", dict(honest, source_content_digest=b"x")),
        ("source_short", dict(honest, source_content_digest="x")),
        ("declared_lying", dict(honest, evidence_digest=_LyingStr("0" * 64))),
        ("declared_bytes", dict(honest, evidence_digest=b"0" * 64)),
        ("irrelevant_extra_key", dict(honest, observations=b"bytes")),
        ("validation_bytes", dict(honest, validation_results=b"bytes")),
        ("validation_nan",
         dict(honest, validation_results=[{"check": "C2_named_byte_binding", "x": float("nan")}])),
        ("validation_thin",
         dict(honest, validation_results=[{"check": "C2_named_byte_binding"}])),
        ("exploding_dict", _ExplodingDict()),
    ]
    return [(label, record, label != "irrelevant_extra_key") for label, record in rows]


def test_never_raise_on_fuzzed_authority_records(ap):
    """ZERO uncaught exceptions: every fuzzed authority record returns a well-formed verdict."""
    _assert_honest_claimable(ap)
    for index, (label, record, must_refuse) in enumerate(_fuzzed_authority_records(ap)):
        receipt = _build(ap, subject_authority=record, name=f"fuzz-authority-{index}-{label}")
        assert isinstance(receipt, dict), label
        assert type(receipt["m3_would_be_claimable"]) is bool, label
        assert receipt["m3_blocked_by"] is None or isinstance(receipt["m3_blocked_by"], str), label
        gating = _authority_gating(receipt)
        assert all(isinstance(axis, str) for axis in gating), label
        if must_refuse:
            assert receipt["m3_would_be_claimable"] is False, label
            assert receipt["m3_blocked_by"] is not None, label
        else:
            # HONEST PARITY: an irrelevant extra key on a valid record is not authority-widening and
            # is not a spurious refusal either.
            assert gating == [], (label, gating)
            assert receipt["m3_would_be_claimable"] is True, (label, receipt["evidence_errors"])


FUZZED_RECEIPT_INPUTS = (
    ("report_is_dir", lambda ap: {"verifier_report_path": str(ap["evidence_dir"])}),
    ("measurement_is_media", lambda ap: {"container_measurement_path": str(ap["container"])}),
    ("resource_is_dir", lambda ap: {"resource_evidence_path": str(ap["evidence_dir"])}),
    ("manifest_is_dir", lambda ap: {"run_manifest_path": str(ap["evidence_dir"])}),
    ("collection_is_dir", lambda ap: {"module_execution_path": str(ap["evidence_dir"])}),
    ("discriminating_is_dir", lambda ap: {"discriminating_report_path": str(ap["evidence_dir"])}),
    ("passed_none", lambda ap: {"passed": None}),
    ("passed_float_nan", lambda ap: {"passed": float("nan")}),
    ("passed_object", lambda ap: {"passed": object()}),
    ("passed_negative", lambda ap: {"passed": -1}),
    ("candidate_bytes", lambda ap: {"candidate_sha": b"x"}),
    ("candidate_none", lambda ap: {"candidate_sha": None}),
    ("subject_int", lambda ap: {"subject_ref": 0}),
    ("subject_none", lambda ap: {"subject_ref": None}),
    ("subject_bytes", lambda ap: {"subject_ref": b"x"}),
    ("attempt_int", lambda ap: {"expected_verifier_attempt_id": 0}),
    ("no_axis_paths", lambda ap: {"control_container_path": None, "fixture_container_path": None}),
    ("authority_bytes", lambda ap: {"authoritative_subject_record": b"authority"}),
    ("authority_lying_str", lambda ap: {"authoritative_subject_record": _LyingStr("authority")}),
    ("advisory_object", lambda ap: {"subject_authority_advisory": object()}),
)


@pytest.mark.parametrize("label,overrides", FUZZED_RECEIPT_INPUTS,
                         ids=[row[0] for row in FUZZED_RECEIPT_INPUTS])
def test_never_raise_on_fuzzed_receipt_inputs(ap, label, overrides):
    """ZERO uncaught exceptions: fuzzed receipt inputs still return a nonclaimable receipt object."""
    _assert_honest_claimable(ap)
    receipt = build_receipt(**_receipt_kwargs(ap, **overrides(ap)))
    assert isinstance(receipt, dict), label
    assert receipt["m3_would_be_claimable"] is False, label


FUZZED_ATTESTATIONS = (
    ("none", None),
    ("empty", {}),
    ("not_object", 0),
    ("observations_none", {"observations": None}),
    ("observations_garbage", {"observations": [None, 1, "x", [], {}]}),
    ("observations_nonlist", {"observations": "x"}),
    ("subject_refs_none", {"subject_assertion_refs": None, "observations": []}),
    ("subject_refs_bytes", {"subject_assertion_refs": b"x", "observations": []}),
    ("lying_subclass_refids", {"observations": [{"refinement_id": _LyingStr("ref_x")}]}),
)


@pytest.mark.parametrize("label,attestation", FUZZED_ATTESTATIONS,
                         ids=[row[0] for row in FUZZED_ATTESTATIONS])
def test_never_raise_on_fuzzed_authority_attestation_pairs(ap, label, attestation):
    """The A-prime primitive, the verifier seam and the receipt verdict never raise on garbage."""
    from gate3.receipt import authoritative_subject_errors

    _assert_honest_claimable(ap)
    record = ap["record"]
    digest = ap["measurement"]["source_bytes_sha256"]
    try:
        binding = authoritative_observation_binding(
            record, attestation, source_content_digest=digest,
            expected_subject_ref=record["refinement_id"])
    except Exception as exc:  # pragma: no cover - the lock is that this never happens
        pytest.fail(f"authoritative_observation_binding raised on {label}: {exc!r}")
    assert binding is None, label

    try:
        accepted, errors = _verify(ap, attestation)
    except Exception as exc:  # pragma: no cover - the lock is that this never happens
        pytest.fail(f"verify_verifier_report raised on {label}: {exc!r}")
    assert accepted is None, label
    assert errors, label

    try:
        gating = authoritative_subject_errors(
            record, attestation, subject_ref=record["refinement_id"],
            source_content_digest=digest, measured_stream_index=ap["measurement"]["stream_index"],
            authoritative_subject_ref=record["refinement_id"])
    except Exception as exc:  # pragma: no cover - the lock is that this never happens
        pytest.fail(f"authoritative_subject_errors raised on {label}: {exc!r}")
    assert isinstance(gating, list) and gating, label
    assert all(isinstance(axis, str) for axis in gating), label
    assert AXIS_SA_PREFIX in " ".join(gating), label

    # Receipt level wherever the attestation can be persisted (the fuzz must also be robust to the
    # diagnostic path: a malformed presented attestation still returns a nonclaimable receipt).
    if label not in ("observations_garbage", "subject_refs_bytes"):
        receipt = _build(ap, subject_authority=record, report=_bare_report(ap, attestation),
                         name=f"fuzz-attestation-{label}")
        assert receipt["m3_would_be_claimable"] is False, label
        assert isinstance(_authority_gating(receipt), list), label


def test_never_raise_on_adversarial_mapping_subclasses(ap):
    """A ``dict`` SUBCLASS whose accessors raise must still refuse CLOSED at the receipt verdict.

    FINDING F-TF3-01 (recorded, not locked): the NEUTRAL primitive
    ``gate3.evidence.authoritative_observation_binding`` calls ``attestation.get(...)`` without its
    own guard, so the same adversarial Mapping DOES raise there.  The receipt's own
    ``_subject_authority_diagnosis`` wraps the primitive and therefore stays total; this test locks
    only the behaviour that actually holds, and the primitive gap is recorded as a finding.
    """
    from gate3.receipt import authoritative_subject_errors

    _assert_honest_claimable(ap)
    record = ap["record"]
    digest = ap["measurement"]["source_bytes_sha256"]
    exploding = _ExplodingDict()

    gating = authoritative_subject_errors(
        record, exploding, subject_ref=record["refinement_id"], source_content_digest=digest,
        measured_stream_index=ap["measurement"]["stream_index"],
        authoritative_subject_ref=record["refinement_id"])
    assert gating == [AXIS_SA_INVALID], gating

    exploding_record = _ExplodingDict()
    gating = authoritative_subject_errors(
        exploding_record, copy.deepcopy(ap["attestation"]), subject_ref=record["refinement_id"],
        source_content_digest=digest, measured_stream_index=ap["measurement"]["stream_index"],
        authoritative_subject_ref=record["refinement_id"])
    assert gating == [AXIS_SA_INVALID], gating
