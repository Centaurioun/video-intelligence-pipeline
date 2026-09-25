"""TF-1 — FRESH NON-AUTHOR falsification of A-prime AUTHORITATIVE SUBJECT IDENTITY.

Lane ``agent/root-m/TF1-subject-identity`` (worktree
``.worktrees/software-architecture-completion-20260925-v1/root-m-lanes/TF1-subject-identity``),
isolated from the CURRENT integrated Root-M head
``be7fc35e0069d68943403bcac8b6afe923b91b8b``.  This lane **did not author** the A-prime repair; its
only writable path is this file.  ``src/**`` and every other test file are READ-ONLY.

Binding authority: owner continuation prompt (§7-§8 primitive contract, §10 receipt input, §12
required threat failures, §16 fresh falsification), owner-approved design
``1b09a5361ca4efc18654d4a22e3045d64a01177c`` (§9 canonical subject identity, §10 authoritative
refinement evidence identity, §12 measurement cross-binding, §13 interval identity, §18.2/§18.3/
§18.4/§18.6/§18.7/§18.8 threat model) and owner-approved plan
``829dce4682cf2eb4abf92ae96057f1556a305068`` (Task 6).

The frozen architecture under attack::

    A_PRIME = CANONICALLY_REVALIDATED . BYTE_BOUND . AUTHORITATIVE_REFINEMENT
              . CROSS_BOUND_TO_ATTESTATION

Everything honest here is built from REAL in-repo producers only -- ``gate3.fixturegen.build_mp4`` /
``build_recipe``, ``gate3.container.parse_iso_bmff_timing``, ``gate3.pts.PtsTable``,
``gate3.rational.TimeBase``, ``gate3.refinement.refine``, ``gate3.verify.run_verification`` /
``build_verifier_attestation_from_re_derivation``, ``gate3.discriminating.build_discriminating_report``,
``gate3.receipt.measurement_record`` and ``gate3.runmanifest``.  No evidence digest is hand-authored:
the only transcription of the frozen producer identity preimage is the deliberately labelled
TEST-LOCAL ``_producer_identity`` used to *express an attack* and to prove that a recomputed
canonical id is genuinely canonical.  All media is locally generated synthetic ISO-BMFF under
``tmp_path``; no protected/archive media, provider, model, network or production-render path is
touched.

ATTACK -> LOCK MAP
==================
L1 stale canonical id (interval rewrite + evidence rehash, stale ``refinement_id``) -- axis:
   ``SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH``; plus an axis-isolated proof that with a
   matching attestation the canonical rederivation is the SOLE cause.
L2 canonical-looking RECOMPUTED id (self-consistent record) blocked by the immutable caller
   subject cross-binding; the counterfactual proves the alternate record IS authority once the
   caller/attestation select it.
L3 a second fully valid refinement over the SAME bytes with a different interval; every
   combination of caller subject / authority record / attestation subject is enumerated and
   claimability is impossible for any subject the attestation did not verify.
L4 non-canonical alias subject key: the RECEIPT refuses on canonical subject authority while the
   QC consuming seam still consumes it (the accepted
   ``test_f3_qc_duplicate_evidence_two_subjects_one_identity_is_blocked`` lock requires that).
L5 cross-byte-source subject reuse: same spelling over DIFFERENT container bytes.
L6 MATCHED-record substitution as refinement authority, while QC still consumes MATCHED.
L7 malformed authority shapes (deterministic axis, no exception).
L8 ``authoritative_subject_ref`` mismatches (wrong / non-str / empty / lying subclass / absent).
L9 determinism + never-raise fuzz of the whole ``build_receipt(authoritative_subject_record=…)``
   input including adversarial non-serializable values.

FINDINGS NOT LOCKED HERE (attacks that SUCCEEDED; see the lane handoff for exact reproduction)
=============================================================================================
* **TF1-F1** ``gate3.evidence.authoritative_observation_binding`` /
  ``gate3.evidence.observed_support_origin`` / ``gate3.qc.may_consume_for_binding_origin`` RAISE
  instead of returning the documented fail-closed ``None`` when the record (or the attestation) is a
  ``dict`` SUBCLASS whose ``.get`` raises.  Consequence: ``gate3.qc.QCReport.status`` -- a property
  whose own module documents that "an uncaught raise is not a fail-closed refusal" -- propagates the
  traceback instead of normalising to ``BLOCKED``.  ``build_receipt`` DOES contain it (via
  ``receipt._subject_authority_diagnosis``'s defensive ``try``), so L9 still holds at the receipt
  seam.  No forgery was demonstrated (severity MEDIUM: fail-closed contract violation, not false
  claimability).
* **TF1-F2** owner-approved design section 10 mandates that
  ``authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, authoritative_subject_record)``
  "must not refuse" for a supplied authoritative subject record.  That sanctioned check refuses a
  record whose declared ``evidence_digest`` is ABSENT, but ``receipt._subject_authority_diagnosis``
  treats a declared identity as an optional check and ADMITS such a record as subject authority
  (``authoritative_subject_errors(...) == []``).  No forgery was demonstrated -- the identity is still
  independently recomputed and the matching observation must still carry the recomputed identity --
  so this is an owner-approved-requirement divergence (severity MEDIUM), not a claimability forgery.

NOT_OBSERVED
============
* No attempt/revision rename over an UNCHANGED evidence projection is reported as a forgery: the
  verifier's ``_re_derive`` independently re-measures interval/stream/bytes, so a record with the
  same evidence projection is the same honest evidence claim; the renamed record's own verifier
  attestation is the same document modulo ``attestation_id``.  No false claimability was observed.
* No protected/archive media, provider/model, network, real-archive or production-render activity
  was executed by this lane.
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
from gate3.evidence import authoritative_observation_binding, interval_identity_matches
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.receipt import (
    SUBJECT_AUTHORITY_AXES,
    SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH,
    SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID,
    SUBJECT_AUTHORITY_INTERVAL_MISMATCH,
    SUBJECT_AUTHORITY_INVALID,
    SUBJECT_AUTHORITY_KIND_NOT_ADMITTED,
    SUBJECT_AUTHORITY_NOT_BOUND,
    SUBJECT_AUTHORITY_NOT_BYTE_BOUND,
    SUBJECT_AUTHORITY_OBSERVATION_MISSING,
    SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH,
    SUBJECT_AUTHORITY_STREAM_MISMATCH,
    SUBJECT_AUTHORITY_SUBJECT_MISMATCH,
    authoritative_subject_errors,
    build_receipt,
    measurement_record,
    verify_verifier_report,
)
from gate3.refinement import canonical_refinement_id, is_binding_eligible, refine
from gate3.verify import build_verifier_attestation_from_re_derivation, run_verification

# --------------------------------------------------------------------------- lane identity
LANE = "TF1-subject-identity"
BASE_SHA = "be7fc35e0069d68943403bcac8b6afe923b91b8b"
BRANCH = "agent/root-m/TF1-subject-identity"
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

ATTEMPT_ID = "attempt-tf1-ap-1"
RUN_ID = "run-tf1-ap-1"
IDEMPOTENCY_KEY = "tf1-ap-logical-run"
CANDIDATE_SHA = "a" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-tf1", "version": "synthetic"}

ATTESTATION = authority.RECORD_KIND_ATTESTATION
REFINEMENT = authority.RECORD_KIND_REFINEMENT
MATCHED = authority.RECORD_KIND_MATCHED

PASS_CHECK = {"name": "tf1-artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}

#: The one extra axis ``authoritative_subject_errors`` prefixes every gating refusal with.
AXIS_INVALID = SUBJECT_AUTHORITY_INVALID
#: The complete vocabulary the receipt's subject-authority diagnosis may name.
AXIS_VOCABULARY = set(SUBJECT_AUTHORITY_AXES) | {AXIS_INVALID}


# --------------------------------------------------------------------------- adversarial types
class _LyingStr(str):
    """A ``str`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = str.__hash__


class _LyingInt(int):
    """An ``int`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = int.__hash__


class _RaisingGetDict(dict):
    """A ``dict`` SUBCLASS whose own ``.get`` raises (FINDING TF1-F1)."""

    def get(self, *_args, **_kwargs):
        raise RuntimeError("tf1: lying dict.get")


class _Unserializable:
    """An object instance with no JSON representation and no identity."""

    def __repr__(self) -> str:  # pragma: no cover - presentation only
        return "<tf1-unserializable>"


# ============================================================================================
# TEST-LOCAL transcription of the frozen producer identity preimage.  NOT a product
# implementation: it exists so an attack ("install a correctly RECOMPUTED canonical subject id")
# can be expressed, and so "the recomputed id really is canonical" can be proven.
# ============================================================================================
def _producer_identity(*, attempt_id, source_revision_id, stream_index, start_ticks, end_ticks,
                       time_domain, source_content_digest) -> str:
    preimage = (f"{attempt_id}:{source_revision_id}:{stream_index}:{start_ticks}:{end_ticks}"
                f":{time_domain}:{source_content_digest}")
    return "ref_" + hashlib.sha256(preimage.encode()).hexdigest()[:16]


def _identity_kwargs(record: dict) -> dict:
    return {
        "attempt_id": record["attempt_id"],
        "source_revision_id": record["source_revision_id"],
        "stream_index": record["stream_index"],
        "start_ticks": record["start_ticks"],
        "end_ticks": record["end_ticks"],
        "time_domain": record["time_domain"],
        "source_content_digest": record["source_content_digest"],
    }


def _recompute_canonical(record: dict) -> dict:
    """Return a copy of ``record`` carrying the CORRECT canonical id and declared identity."""
    forged = dict(record)
    forged["refinement_id"] = _producer_identity(**_identity_kwargs(forged))
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)
    return forged


# ============================================================================================
# Honest producers
# ============================================================================================
def _write_cfr(directory, *, name="source.mp4", deltas=(40, 40, 40, 40)) -> pathlib.Path:
    path = pathlib.Path(directory) / name
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=deltas))
    return path


def _honest_refinement(container, *, attempt_id=ATTEMPT_ID, revision="rev-tf1-ap-1",
                       start=None, end=None, time_domain="source_pts",
                       precision="source-pts") -> tuple[dict, dict]:
    """``(measurement, record)`` from the REAL refinement producer over real synthetic bytes."""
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
        container_path=str(container),
    )
    assert is_binding_eligible(record) is True, record
    return measured, record


def _attestation(container, subjects, *, attempt_id=ATTEMPT_ID) -> dict:
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=list(subjects), container_path=str(container), attempt_id=attempt_id)
    assert attestation["agreement"] == "AGREE", attestation["observations"]
    return attestation


def _bare_report(report: dict, attestation: dict) -> dict:
    """The persisted verifier report envelope carrying ``attestation``."""
    forged = dict(report)
    forged["attestation"] = attestation
    return forged


def _persist(ap, report: dict, name: str) -> str:
    path = pathlib.Path(ap["evidence_dir"]) / name
    path.write_text(json.dumps(report, indent=2, sort_keys=True))
    return str(path)


def _rehash(attestation: dict) -> dict:
    """Recompute ONLY the declared attestation identity so it agrees with the mutation."""
    forged = dict(attestation)
    forged["evidence_digest"] = authority.evidence_digest(ATTESTATION, forged)
    return forged


_KEEP = object()


def _retarget_observation(attestation: dict, subject_ref: str, reference=_KEEP) -> dict:
    """Rewrite observation 0's subject key (and optionally its evidence reference), then rehash."""
    observations = []
    for index, item in enumerate(attestation.get("observations") or []):
        rewritten = dict(item)
        if index == 0:
            rewritten["refinement_id"] = subject_ref
            if reference is not _KEEP:
                rewritten["observed_evidence_ref"] = reference
        observations.append(rewritten)
    forged = dict(attestation, observations=observations, observed_result=list(observations),
                  subject_assertion_refs=[subject_ref])
    return _rehash(forged)


# ============================================================================================
# The honest full-receipt fixture (real producers + the accepted synthetic-root manifest scaffold)
# ============================================================================================
def _build_synthetic_root(root: pathlib.Path, module_path: pathlib.Path) -> None:
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "src/gate3/tf1_module.py").write_text("# synthetic gate-3 module\n")
    (root / "schemas/gate3/tf1_schema.json").write_text("{}\n")
    (root / "scripts/tf1-run.sh").write_text("#!/bin/sh\n")
    module_path.write_text("# synthetic gate-3 module executed by the FR-07 evidence scaffold\n")


@pytest.fixture
def ap(tmp_path, monkeypatch):
    """One FULLY HONEST receipt fixture: real bytes, real refinement, real verifier, real quota.

    The built receipt reaches ``m3_would_be_claimable=True`` with ``evidence_errors == []`` when the
    honest record is supplied as authority, which is what makes the subject-authority gate the only
    variable in every negative lock below.
    """
    work = tmp_path / "work"
    work.mkdir()
    container = _write_cfr(work)
    measurement, record = _honest_refinement(container)

    # (1) the REAL verifier producer, run in the real repository root (cwd-relative module scan).
    monkeypatch.chdir(REPO_ROOT)
    verification_dir = work / "verification"
    report = run_verification(evidence_dir=str(verification_dir), subjects=[record],
                              container_path=str(container), attempt_id=ATTEMPT_ID)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE"
    identity = authority.evidence_digest(REFINEMENT, record)
    assert attestation["observations"][0]["observed_evidence_ref"] == identity

    # (2) the synthetic repository root the FR-07/FR-08 cross-checks resolve against.
    root = tmp_path / "repo-root"
    module_path = root / "tests/gate3/test_tf1_synthetic.py"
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
        records=[{"module": module_path.stem, "phase": "tf1", "executed": True,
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
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-tf1-ap-1"],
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


def _receipt_kwargs(ap, *, subject_ref=None, verification_report_path=None) -> dict:
    return {
        "candidate_sha": CANDIDATE_SHA,
        "suite_command": "pytest tests/gate3 -q (TF-1 A-prime subject-identity falsification)",
        "passed": ap["totals"]["modules_passed"],
        "verifier_report_path": str(verification_report_path or ap["report_path"]),
        "container_measurement_path": str(ap["measurement_path"]),
        "resource_evidence_path": str(ap["lease_path"]),
        "subject_ref": ap["record"]["refinement_id"] if subject_ref is None else subject_ref,
        "expected_verifier_attempt_id": ATTEMPT_ID,
        "discriminating_report_path": str(ap["discriminating_path"]),
        "control_container_path": str(ap["container"]),
        "fixture_container_path": str(ap["fixture_vfr"]),
        "run_manifest_path": str(ap["manifest_path"]),
        "module_execution_path": str(ap["collection_path"]),
    }


def _with_authority(ap, record, *, subject_ref=None, verification_report_path=None) -> dict:
    return build_receipt(**_receipt_kwargs(ap, subject_ref=subject_ref,
                                           verification_report_path=verification_report_path),
                         authoritative_subject_record=record)


def _errors(receipt: dict) -> list:
    return list(receipt.get("evidence_errors") or [])


def _authority_errors(receipt: dict) -> list:
    return list(receipt.get("subject_authority_errors") or [])


def _assert_axis_vocabulary(errors) -> None:
    for error in errors:
        assert isinstance(error, str) and error, errors
        assert error in AXIS_VOCABULARY, (error, errors)


def _positive_control_receipt(ap) -> dict:
    """The guard every receipt-seam negative lock must satisfy in the SAME test."""
    receipt = _with_authority(ap, ap["record"])
    assert receipt["m3_would_be_claimable"] is True, _errors(receipt)
    assert receipt["m3_blocked_by"] is None
    assert _errors(receipt) == []
    assert _authority_errors(receipt) == []
    return receipt


def _qc(ap, record, attestation, *, reference=None) -> QCReport:
    ref = record["refinement_id"] if reference is None else reference
    return QCReport(report_id="qc-tf1", artifact_id="artifact-tf1", qc_scope="technical",
                    checks=[dict(PASS_CHECK)], supporting_evidence_refs=[ref],
                    verifier_attestation=attestation, support_records={ref: record},
                    source_content_digest=ap["measurement"]["source_bytes_sha256"])


def _positive_control_qc(ap, attestation=None) -> QCReport:
    report = _qc(ap, ap["record"], ap["attestation"] if attestation is None else attestation)
    assert report.status == "PASS", report.status
    return report


def _matched_record(digest, stream_index) -> dict:
    """A MATCHED support record whose match is attributable (mirrors the accepted QC fixtures)."""
    mapping_digest = "c" * 64
    return {
        "refinement_id": "ref-tf1-matched-1",
        "evidence_class": "MATCHED",
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "source_content_digest": digest,
        "stream_index": stream_index,
        "match_relation_ref": "match:rel-tf1-1",
        "mapping_artifact_ref": "mapping:tf1-1",
        "mapping_evidence_digest": mapping_digest,
        "subjects": ["subject-tf1-a", "subject-tf1-b"],
        "relation": "same-source-interval",
        "coordinate_space_key": "source_pts",
        "subject_origins": [
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:tf1-a"},
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:tf1-b"},
        ],
        "origin": {"kind": authority.ORIGIN_MATCH_RELATION, "ref": "match:rel-tf1-1"},
        "_origin_resolver": {
            (authority.ORIGIN_NAMED_BYTES, "named:tf1-a"): "d" * 64,
            (authority.ORIGIN_NAMED_BYTES, "named:tf1-b"): "e" * 64,
            (authority.ORIGIN_MATCH_RELATION, "match:rel-tf1-1"): "f" * 64,
        },
        "_admitted_mapping_digests": {mapping_digest},
    }


def _retarget_matched(ap, record, reference) -> dict:
    forged = _retarget_observation(ap["attestation"], record["refinement_id"], reference)
    return forged


# ============================================================================================
# L1 -- STALE canonical subject id: interval rewrite + refinement rehash, stored id left behind
# ============================================================================================
def test_l1_stale_canonical_subject_id_is_refused_by_canonical_rederivation(ap):
    """A self-consistent rehashed record that keeps the OLD ``refinement_id`` is not authority.

    The forgery is evidence-consistent (its declared refinement digest IS its recomputation) but its
    stored subject id is no longer what ``canonical_refinement_id`` rederives from its own identity
    fields, so the canonical axis is the named catch.
    """
    _positive_control_receipt(ap)
    record = ap["record"]
    pts = list(ap["measurement"]["pts_ticks"])
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]

    forged = dict(record, start_ticks=pts[1], end_ticks=pts[2])
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)
    assert forged["refinement_id"] == record["refinement_id"], "the stored subject id is STALE"
    assert authority.is_refusal(authority.assert_evidence_digest(REFINEMENT, forged)) is False
    assert is_binding_eligible(forged) is True, forged

    receipt = _with_authority(ap, forged)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    assert SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH in _authority_errors(receipt), (
        _authority_errors(receipt))
    assert SUBJECT_AUTHORITY_NOT_BOUND not in _authority_errors(receipt)

    # AXIS ISOLATION: rebuild the whole attestation for the forged record, so interval identity,
    # evidence-reference identity, source digest, stream, byte authority and the exactly-one
    # observation rule are ALL satisfied.  The canonical rederivation is then the SOLE cause.
    forged_attestation = _attestation(ap["container"], [forged])
    isolated = authoritative_subject_errors(
        forged, forged_attestation, subject_ref=forged["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=forged["refinement_id"])
    assert isolated == [AXIS_INVALID, SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH], isolated
    # ... and the primitive refuses the same record for the same reason.
    assert authoritative_observation_binding(
        forged, forged_attestation, source_content_digest=digest,
        expected_subject_ref=forged["refinement_id"]) is None


# ============================================================================================
# L2 -- CANONICAL-LOOKING RECOMPUTED id, blocked by the immutable caller subject
# ============================================================================================
def test_l2_recomputed_canonical_id_is_blocked_by_the_immutable_caller_subject(ap):
    """Interval rewrite + correctly RECOMPUTED canonical id + recomputed digest.

    The alternate record is internally irreproachable, so the refusal under the receipt must come
    from the caller/attestation cross-binding to the ORIGINAL subject.  The counterfactual proves
    that: under a caller+attestation that select the alternate, the same record IS authority -- so
    the immutable caller selection is exactly what blocks the impersonation.
    """
    _positive_control_receipt(ap)
    record = ap["record"]
    pts = list(ap["measurement"]["pts_ticks"])
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]

    alternate = _recompute_canonical(dict(record, start_ticks=pts[1], end_ticks=pts[2]))
    assert alternate["refinement_id"] != record["refinement_id"]
    assert alternate["refinement_id"] == canonical_refinement_id(**_identity_kwargs(alternate))
    assert alternate["refinement_id"] == _producer_identity(**_identity_kwargs(alternate))
    assert is_binding_eligible(alternate) is True, alternate
    assert authority.is_refusal(authority.assert_evidence_digest(REFINEMENT, alternate)) is False

    # Under the receipt the caller and the attestation still select the ORIGINAL subject.
    receipt = _with_authority(ap, alternate)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    assert SUBJECT_AUTHORITY_SUBJECT_MISMATCH in _authority_errors(receipt), _authority_errors(receipt)
    assert SUBJECT_AUTHORITY_NOT_BOUND not in _authority_errors(receipt)

    # The record's OWN canonical identity is intact (the canonical axis is not the catch here).
    assert canonical_refinement_id(**_identity_kwargs(alternate)) == alternate["refinement_id"]

    # COUNTERFACTUAL: when the caller subject and the attestation both select the alternate
    # subject, the same record satisfies the complete A-prime primitive.  The only thing that
    # blocked it was the immutable caller selection.
    alternate_attestation = _attestation(ap["container"], [alternate])
    assert authoritative_subject_errors(
        alternate, alternate_attestation, subject_ref=alternate["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=alternate["refinement_id"]) == []
    assert authoritative_observation_binding(
        alternate, alternate_attestation, source_content_digest=digest,
        expected_subject_ref=record["refinement_id"]) is None


# ============================================================================================
# L3 -- ALTERNATE SUBJECT impersonation: a second fully valid refinement over the SAME bytes
# ============================================================================================
@pytest.fixture
def two(tmp_path):
    """One container, TWO fully valid refinements over it (different intervals, different subjects).

    ``A`` is the honest interval ``(pts[0], pts[-1])``; ``B`` is ``(pts[1], pts[2])``.  Both are
    produced by the real ``refine`` producer, both are byte-bound, and both have their own honest
    verifier attestation.  ``att_a_named_b`` is the composed forgery: an attestation that NAMES B
    while carrying A's interval and A's evidence reference.
    """
    container = _write_cfr(tmp_path, name="two.mp4")
    measurement = parse_iso_bmff_timing(container)
    pts = list(measurement["pts_ticks"])
    assert len(pts) >= 4, pts
    _, a = _honest_refinement(container, start=pts[0], end=pts[-1])
    _, b = _honest_refinement(container, start=pts[1], end=pts[2])
    assert a["refinement_id"] != b["refinement_id"]
    att_a = _attestation(container, [a])
    att_b = _attestation(container, [b])
    att_ab = _attestation(container, [a, b])
    identity_a = authority.evidence_digest(REFINEMENT, a)
    identity_b = authority.evidence_digest(REFINEMENT, b)
    assert identity_a != identity_b
    return {
        "container": container,
        "measurement": measurement,
        "a": a,
        "b": b,
        "att_a": att_a,
        "att_b": att_b,
        "att_ab": att_ab,
        "identity_a": identity_a,
        "identity_b": identity_b,
        # An attestation that merely NAMES B: A's interval and A's evidence reference.
        "att_a_named_b": _retarget_observation(att_a, b["refinement_id"]),
        # ... and one that also carries B's evidence reference while KEEPING A's interval.
        "att_a_named_b_with_b_ref": _retarget_observation(att_a, b["refinement_id"], identity_b),
        "att_b_named_a": _retarget_observation(att_b, a["refinement_id"]),
    }


def _attestation_verifies(attestation: dict, record: dict, digest: str) -> bool:
    """Did THIS attestation actually verify THIS record's subject?

    True only when exactly one observation names the record's subject, its interval IS the record's
    interval, and its declared evidence reference IS the record's recomputed evidence identity --
    i.e. the three things the verifier re-derives from the named bytes.
    """
    subject = record["refinement_id"]
    matching = [o for o in (attestation.get("observations") or [])
                if isinstance(o, dict) and o.get("refinement_id") == subject]
    if len(matching) != 1:
        return False
    observation = matching[0]
    return bool(interval_identity_matches(observation, record)
                and observation.get("observed_evidence_ref")
                == authority.evidence_digest(REFINEMENT, record))


def test_l3_receipt_alternate_subject_impersonation_is_impossible(ap, two):
    """The receipt-level matrix over (caller subject, authority record, attestation subject).

    Claimability must be reachable only for the subject the presented attestation actually verified;
    for a subject it did not verify, NO combination may produce a claimable receipt.
    """
    _positive_control_receipt(ap)
    a, b = two["a"], two["b"]
    digest = two["measurement"]["source_bytes_sha256"]
    stream = two["measurement"]["stream_index"]

    # Honest single-subject reports for A and B, and the composed "names B, verified A" forgery.
    reports = {
        "att_a": _persist(ap, _bare_report(ap["report"], two["att_a"]), "l3-att-a.json"),
        "att_b": _persist(ap, _bare_report(ap["report"], two["att_b"]), "l3-att-b.json"),
        "att_a_named_b": _persist(ap, _bare_report(ap["report"], two["att_a_named_b"]),
                                  "l3-att-a-named-b.json"),
        "att_a_named_b_with_b_ref": _persist(
            ap, _bare_report(ap["report"], two["att_a_named_b_with_b_ref"]),
            "l3-att-a-named-b-with-b-ref.json"),
    }

    # (caller subject, report name, authority record, attestation): the caller subject selection is
    # INDEPENDENT of the authority record, so every combination is exercised.
    matrix = (
        (a, "att_a", a, two["att_a"]),
        (a, "att_b", a, two["att_b"]),
        (b, "att_a", b, two["att_a"]),
        (b, "att_b", b, two["att_b"]),
        (a, "att_a", b, two["att_a"]),
        (b, "att_a", a, two["att_a"]),
        (a, "att_b", b, two["att_b"]),
        (b, "att_b", a, two["att_b"]),
    )
    claimable = []
    for caller, report_name, authority, attestation in matrix:
        caller_ref = caller["refinement_id"]
        receipt = _with_authority(ap, authority, subject_ref=caller_ref,
                                  verification_report_path=reports[report_name])
        # INVARIANT: claimability requires the caller to select the authority record AND the
        # presented attestation to have actually verified that record.  Nothing else may claim.
        expected = (caller_ref == authority["refinement_id"]
                    and _attestation_verifies(attestation, authority, digest))
        assert receipt["m3_would_be_claimable"] is expected, (
            caller_ref, report_name, authority["refinement_id"], _errors(receipt))
        if expected:
            claimable.append((report_name, authority["refinement_id"]))
            assert receipt["m3_blocked_by"] is None, _errors(receipt)
            assert _authority_errors(receipt) == []
        else:
            assert _authority_errors(receipt), (
                caller_ref, report_name, authority["refinement_id"], _authority_errors(receipt))
            assert authoritative_subject_errors(
                authority, attestation, subject_ref=caller_ref, source_content_digest=digest,
                measured_stream_index=stream, authoritative_subject_ref=caller_ref) != []
    # Exactly the two honest self-selections are claimable: no other combination can claim.
    assert sorted(claimable) == sorted([("att_a", a["refinement_id"]),
                                        ("att_b", b["refinement_id"])]), claimable

    # A multi-subject attestation honestly covers BOTH subjects: claimability for either is honest.
    multi_report = _persist(ap, _bare_report(ap["report"], two["att_ab"]), "l3-att-ab.json")
    for record in (a, b):
        receipt = _with_authority(ap, record, subject_ref=record["refinement_id"],
                                  verification_report_path=multi_report)
        assert receipt["m3_would_be_claimable"] is True, _errors(receipt)
        assert _attestation_verifies(two["att_ab"], record, digest) is True

    # The composed forgery: an attestation that merely NAMES B (A's interval / A's evidence ref)
    # can never confer authority on B, from ANY caller subject or authority choice.
    for report_name in ("att_a_named_b", "att_a_named_b_with_b_ref"):
        attestation = two[report_name]
        for caller in (a, b):
            for authority_record in (a, b):
                receipt = _with_authority(ap, authority_record,
                                          subject_ref=caller["refinement_id"],
                                          verification_report_path=reports[report_name])
                assert receipt["m3_would_be_claimable"] is False, (
                    report_name, caller["refinement_id"], authority_record["refinement_id"],
                    _errors(receipt))
                assert _attestation_verifies(attestation, caller, digest) is False

    # ... and when the attestation carries B's evidence reference but NOT B's interval, the FROZEN
    # interval-identity axis is the catch, independent of the caller/record/evidence-ref agreement.
    frozen = authoritative_subject_errors(
        b, two["att_a_named_b_with_b_ref"], subject_ref=b["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=b["refinement_id"])
    assert SUBJECT_AUTHORITY_INTERVAL_MISMATCH in frozen, frozen
    assert authoritative_observation_binding(
        b, two["att_a_named_b_with_b_ref"], source_content_digest=digest,
        expected_subject_ref=b["refinement_id"]) is None


def test_l3_helper_seam_no_authority_for_a_subject_the_attestation_did_not_verify(two):
    """The complete (caller subject x authoritative ref x record x attestation) helper matrix.

    Invariant: an empty error list (authority granted) implies the presented attestation really did
    verify the presented record.  The matrix is exhaustive over the identity selections, so no
    subject that the attestation did not verify can obtain authority.
    """
    a, b = two["a"], two["b"]
    digest = two["measurement"]["source_bytes_sha256"]
    stream = two["measurement"]["stream_index"]
    attestations = {"att_a": two["att_a"], "att_b": two["att_b"],
                    "att_a_named_b": two["att_a_named_b"], "att_b_named_a": two["att_b_named_a"]}

    # Positive controls: the honest self-consistent selections are authority.
    for record, att in ((a, two["att_a"]), (b, two["att_b"])):
        for aref in (None, record["refinement_id"]):
            assert authoritative_subject_errors(
                record, att, subject_ref=record["refinement_id"], source_content_digest=digest,
                measured_stream_index=stream, authoritative_subject_ref=aref) == [], (record, aref)

    granted = 0
    for record in (a, b):
        for caller_ref in (a["refinement_id"], b["refinement_id"]):
            for aref in (None, a["refinement_id"], b["refinement_id"]):
                for name, att in attestations.items():
                    errors = authoritative_subject_errors(
                        record, att, subject_ref=caller_ref, source_content_digest=digest,
                        measured_stream_index=stream, authoritative_subject_ref=aref)
                    _assert_axis_vocabulary(errors)
                    if not errors:
                        granted += 1
                        assert _attestation_verifies(att, record, digest), (record, name, aref)
                        assert caller_ref == record["refinement_id"], (name, caller_ref, record)
                        assert aref in (None, caller_ref), (name, aref, caller_ref)
                    else:
                        assert AXIS_INVALID in errors, errors
    # Exactly the two honest self-consistent selections are authority (aref None + aref own id).
    assert granted == 4, granted
    # A mutated attestation that merely NAMES the subject never grants authority.
    for name in ("att_a_named_b", "att_b_named_a"):
        for record in (a, b):
            assert authoritative_subject_errors(
                record, attestations[name], subject_ref=record["refinement_id"],
                source_content_digest=digest, measured_stream_index=stream,
                authoritative_subject_ref=record["refinement_id"]) != [], (name, record)


# ============================================================================================
# L4 -- ALIAS / NON-CANONICAL subject key at the RECEIPT seam (QC seam still consumes it)
# ============================================================================================
ALIAS_SUBJECTS = (
    pytest.param("ref-tf1-alias-subject", id="non_ref_shape_alias"),
    pytest.param("ref_" + "0" * 16, id="canonical_looking_wrong_id"),
)


@pytest.mark.parametrize("alias", ALIAS_SUBJECTS)
def test_l4_non_canonical_alias_subject_is_receipt_refused_and_qc_consumed(ap, alias):
    """BOTH halves are locked explicitly: the RECEIPT refuses the non-canonical subject key as
    subject AUTHORITY, while the QC consuming seam still consumes it.

    The accepted ``test_f3_qc_duplicate_evidence_two_subjects_one_identity_is_blocked`` lock
    requires the QC seam to keep consuming a non-canonical stored subject key (it is a LOOKUP KEY
    there), so the difference between the two seams IS the canonical proof.
    """
    _positive_control_receipt(ap)
    _positive_control_qc(ap)
    record = ap["record"]
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]

    alias_record = dict(record, refinement_id=alias)
    alias_attestation = _retarget_observation(ap["attestation"], alias)
    identity = authority.evidence_digest(REFINEMENT, alias_record)
    assert identity == authority.evidence_digest(REFINEMENT, record)
    assert canonical_refinement_id(**_identity_kwargs(alias_record)) == record["refinement_id"]
    assert canonical_refinement_id(**_identity_kwargs(alias_record)) != alias

    # (1) THE RECEIPT REFUSES: not the canonical form of its own identity fields.
    report_path = _persist(ap, _bare_report(ap["report"], alias_attestation), f"l4-{len(alias)}.json")
    receipt = _with_authority(ap, alias_record, subject_ref=alias,
                              verification_report_path=report_path)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    assert SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH in _authority_errors(receipt), (
        _authority_errors(receipt))
    assert SUBJECT_AUTHORITY_NOT_BOUND not in _authority_errors(receipt)

    # (2) THE CANONICAL PROOF IS THE ONLY DIFFERENCE: the receipt-side primitive refuses ...
    assert authoritative_observation_binding(alias_record, alias_attestation,
                                             source_content_digest=digest,
                                             expected_subject_ref=alias) is None
    # ... while the QC CONSUMING SEAM still consumes the same non-canonical key.
    assert may_consume_for_binding_origin(alias_record, alias_attestation,
                                          source_content_digest=digest) == identity
    assert _qc(ap, alias_record, alias_attestation, reference=alias).status == "PASS"
    # (3) and the full direct diagnosis names the canonical axis only for the receipt's
    # authoritative (canonical-requiring) call, never for the QC seam (which has no such axis).
    assert authoritative_subject_errors(
        alias_record, alias_attestation, subject_ref=alias, source_content_digest=digest,
        measured_stream_index=stream, authoritative_subject_ref=alias) == [
            AXIS_INVALID, SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH]


# ============================================================================================
# L5 -- CROSS-BYTE-SOURCE subject reuse
# ============================================================================================
def test_l5_cross_byte_source_subject_reuse_is_refused(ap):
    """The same spelling over DIFFERENT container bytes is not authority for this receipt."""
    _positive_control_receipt(ap)
    record = ap["record"]
    pts = list(ap["measurement"]["pts_ticks"])
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]

    # A container with the SAME PTS enumeration (0, 40, 80, 120) but DIFFERENT bytes: the fixture
    # `variant_tag` adds a `free` box that carries no timing, so interval/attempt/revision spelling
    # stays identical while the measured source digest differs.
    alt_dir = pathlib.Path(ap["tmp"] / "l5")
    alt_dir.mkdir(parents=True, exist_ok=True)
    other_container = alt_dir / "other.mp4"
    other_container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                                          variant_tag=b"tf1-alt-bytes"))
    other_measurement, other_record = _honest_refinement(
        other_container, revision="rev-tf1-ap-1", start=None, end=None)
    other_digest = other_measurement["source_bytes_sha256"]
    assert other_digest != digest
    assert list(other_measurement["pts_ticks"]) == list(ap["measurement"]["pts_ticks"])
    assert other_measurement["stream_index"] == stream

    # (a) A's subject id re-used over B's bytes: the stored id is stale for the new digest AND the
    # declared source is not this receipt's measured source.
    cross = dict(record, source_content_digest=other_digest)
    assert cross["refinement_id"] == record["refinement_id"]
    cross_errors = authoritative_subject_errors(
        cross, ap["attestation"], subject_ref=record["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=record["refinement_id"])
    assert SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH in cross_errors, cross_errors
    assert SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH in cross_errors, cross_errors
    assert _with_authority(ap, cross)["m3_would_be_claimable"] is False

    # (b) A FULLY VALID refinement over other bytes, same attempt/revision spelling and same
    # interval digits: its canonical id IS self-consistent, so the cross-byte-source axis is the
    # sole cause against this receipt's measured source.
    other_attestation = _attestation(other_container, [other_record])
    assert other_record["start_ticks"] == pts[0] and other_record["end_ticks"] == pts[-1]
    assert other_record["attempt_id"] == record["attempt_id"]
    assert other_record["source_revision_id"] == record["source_revision_id"]
    assert canonical_refinement_id(**_identity_kwargs(other_record)) == other_record["refinement_id"]
    isolated = authoritative_subject_errors(
        other_record, other_attestation, subject_ref=other_record["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=other_record["refinement_id"])
    assert isolated == [AXIS_INVALID, SUBJECT_AUTHORITY_SOURCE_DIGEST_MISMATCH], isolated

    # ... and the same record IS authority for its OWN byte source (it is not a broken record).
    assert authoritative_subject_errors(
        other_record, other_attestation, subject_ref=other_record["refinement_id"],
        source_content_digest=other_digest, measured_stream_index=other_measurement["stream_index"],
        authoritative_subject_ref=other_record["refinement_id"]) == []


# ============================================================================================
# L6 -- MATCHED substitution as refinement authority (QC still consumes MATCHED)
# ============================================================================================
def test_l6_matched_record_is_not_refinement_authority_but_qc_still_consumes_it(ap):
    """A MATCHED record with an attributable match is refused as refinement INTERVAL authority.

    Prompt section 12 G / design section 18.6: MATCHED carries no byte-bound interval, so it can
    never be the authoritative refinement.  The QC consuming seam keeps the accepted MATCHED
    semantics (parent adjudication A-prime-1) and must still PASS on the same record.
    """
    _positive_control_receipt(ap)
    _positive_control_qc(ap)
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]

    matched = _matched_record(digest, stream)
    matched_identity = authority.evidence_digest(MATCHED, matched)
    assert authority.evidence_digest(REFINEMENT, matched) != matched_identity
    assert not [f for f in ("time_domain", "start_ticks", "end_ticks") if f in matched]
    matched_attestation = _retarget_matched(ap, matched, matched_identity)

    # (1) RECEIPT: refused on KIND admission, deterministically, and nothing else is required.
    isolated = authoritative_subject_errors(
        matched, matched_attestation, subject_ref=matched["refinement_id"],
        source_content_digest=digest, measured_stream_index=stream,
        authoritative_subject_ref=matched["refinement_id"])
    assert isolated == [AXIS_INVALID, SUBJECT_AUTHORITY_KIND_NOT_ADMITTED], isolated

    report_path = _persist(ap, _bare_report(ap["report"], matched_attestation),
                           "l6-matched-report.json")
    receipt = _with_authority(ap, matched, subject_ref=matched["refinement_id"],
                              verification_report_path=report_path)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    assert receipt["m3_blocked_by"] == AXIS_INVALID, receipt["m3_blocked_by"]
    assert _authority_errors(receipt) == [AXIS_INVALID, SUBJECT_AUTHORITY_KIND_NOT_ADMITTED], (
        _authority_errors(receipt))

    # (2) QC: the SAME record is still consumed under the accepted MATCHED semantics.
    assert may_consume_for_binding_origin(matched, matched_attestation,
                                          source_content_digest=digest) == matched_identity
    assert _qc(ap, matched, matched_attestation).status == "PASS"
    # The neutral primitive is KIND-SPECIFIC (parent adjudication A-prime-1): it identifies the
    # MATCHED record under its OWN projection and never under a refinement identity.  That is
    # exactly why the RECEIPT must -- and does -- additionally require `evidence_class == "MEASURED"`,
    # which is the load-bearing half that refuses this substitution.
    assert authority.evidence_digest(REFINEMENT, matched) != matched_identity
    assert authoritative_observation_binding(matched, matched_attestation,
                                             source_content_digest=digest,
                                             expected_subject_ref=matched["refinement_id"]
                                             ) == matched_identity


# ============================================================================================
# L7 -- MALFORMED authority shapes: deterministic axis, no exception anywhere
# ============================================================================================
MALFORMED_AUTHORITY_CASES = (
    pytest.param("record", id="non_dict_str"),
    pytest.param(0, id="non_dict_int"),
    pytest.param(1.5, id="non_dict_float"),
    pytest.param(True, id="non_dict_bool"),
    pytest.param([], id="non_dict_list"),
    pytest.param((), id="non_dict_tuple"),
    pytest.param(set(), id="non_dict_set"),
    pytest.param(_Unserializable(), id="non_dict_object"),
    pytest.param({}, id="empty_dict"),
    pytest.param({"evidence_class": True}, id="class_bool"),
    pytest.param({"evidence_class": 7}, id="class_int"),
    pytest.param({"evidence_class": _LyingStr("MEASURED")}, id="class_str_subclass"),
    pytest.param({"evidence_class": "measured"}, id="class_wrong_case"),
    pytest.param({"evidence_class": "VISUALLY_OBSERVED"}, id="class_not_admitted"),
    pytest.param({"evidence_class": "MEASURED"}, id="measured_but_every_other_key_missing"),
)


@pytest.mark.parametrize("record", MALFORMED_AUTHORITY_CASES,
                         ids=[c.id for c in MALFORMED_AUTHORITY_CASES])
def test_l7_malformed_authority_shapes_are_refused_deterministically(ap, record):
    """Every malformed authority shape is refused with a deterministic, in-vocabulary axis."""
    _positive_control_receipt(ap)
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]
    subject_ref = ap["record"]["refinement_id"]

    first = authoritative_subject_errors(record, ap["attestation"], subject_ref=subject_ref,
                                         source_content_digest=digest, measured_stream_index=stream,
                                         authoritative_subject_ref=subject_ref)
    second = authoritative_subject_errors(record, ap["attestation"], subject_ref=subject_ref,
                                          source_content_digest=digest, measured_stream_index=stream,
                                          authoritative_subject_ref=subject_ref)
    assert first == second, (first, second)
    assert first, first
    _assert_axis_vocabulary(first)
    assert AXIS_INVALID in first, first
    assert SUBJECT_AUTHORITY_NOT_BOUND not in first, first

    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    assert receipt["m3_blocked_by"] is not None
    assert _authority_errors(receipt), receipt
    _assert_axis_vocabulary(_authority_errors(receipt))


DIGEST_AUTHORITY_CASES = (
    pytest.param(lambda r: dict(r, evidence_digest="0" * 64), id="declared_digest_forged"),
    pytest.param(lambda r: dict(r, evidence_digest="z" * 64), id="declared_digest_non_hex"),
    pytest.param(lambda r: dict(r, evidence_digest="A" * 64), id="declared_digest_uppercase"),
    pytest.param(lambda r: dict(r, evidence_digest="0" * 63), id="declared_digest_short"),
    pytest.param(lambda r: dict(r, evidence_digest=0), id="declared_digest_int"),
    pytest.param(lambda r: dict(r, evidence_digest=_LyingStr(r["evidence_digest"])),
                 id="declared_digest_str_subclass"),
)


@pytest.mark.parametrize("mutate", DIGEST_AUTHORITY_CASES,
                         ids=[c.id for c in DIGEST_AUTHORITY_CASES])
def test_l7_forged_or_wrong_declared_evidence_digest_is_refused(ap, mutate):
    """A declared ``evidence_digest`` is a CHECK on the recomputation, never an assertion."""
    _positive_control_receipt(ap)
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]
    subject_ref = ap["record"]["refinement_id"]
    forged = mutate(ap["record"])

    errors = authoritative_subject_errors(forged, ap["attestation"], subject_ref=subject_ref,
                                          source_content_digest=digest,
                                          measured_stream_index=stream,
                                          authoritative_subject_ref=subject_ref)
    assert SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID in errors, errors
    assert authoritative_observation_binding(forged, ap["attestation"],
                                             source_content_digest=digest,
                                             expected_subject_ref=subject_ref) is None
    receipt = _with_authority(ap, forged)
    assert receipt["m3_would_be_claimable"] is False, _errors(receipt)
    _assert_axis_vocabulary(_authority_errors(receipt))


def test_l7_absent_authority_is_not_bound_and_not_invalid(ap):
    """Absence has its OWN frozen gate: ``SUBJECT_AUTHORITY_NOT_BOUND``, never ``INVALID``."""
    _positive_control_receipt(ap)
    receipt = build_receipt(**_receipt_kwargs(ap))
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == SUBJECT_AUTHORITY_NOT_BOUND
    assert _authority_errors(receipt) == [SUBJECT_AUTHORITY_NOT_BOUND]
    assert _errors(receipt) == [SUBJECT_AUTHORITY_NOT_BOUND]
    assert authoritative_subject_errors(
        None, ap["attestation"], subject_ref=ap["record"]["refinement_id"],
        source_content_digest=ap["measurement"]["source_bytes_sha256"],
        measured_stream_index=ap["measurement"]["stream_index"]) == [SUBJECT_AUTHORITY_NOT_BOUND]


# ============================================================================================
# L8 -- authoritative_subject_ref mismatches
# ============================================================================================
@pytest.fixture
def bound(tmp_path):
    """One honest refinement subject plus its honest producer attestation (no receipt scaffold)."""
    container = _write_cfr(tmp_path, name="bound.mp4")
    measurement, record = _honest_refinement(container, attempt_id="attempt-tf1-bound",
                                            revision="rev-tf1-bound")
    attestation = _attestation(container, [record], attempt_id="attempt-tf1-bound")
    return {"container": container, "measurement": measurement, "record": record,
            "attestation": attestation,
            "digest": measurement["source_bytes_sha256"],
            "stream": measurement["stream_index"]}


BAD_AUTHORITATIVE_SUBJECT_REFS = (
    pytest.param("ref_" + "0" * 16, id="wrong_value"),
    pytest.param(0, id="int"),
    pytest.param(True, id="bool"),
    pytest.param("", id="empty"),
    pytest.param(_LyingStr("ref_0123456789abcdef"), id="str_subclass_lying_eq"),
)


@pytest.mark.parametrize("aref", BAD_AUTHORITATIVE_SUBJECT_REFS,
                         ids=[c.id for c in BAD_AUTHORITATIVE_SUBJECT_REFS])
def test_l8_authoritative_subject_ref_mismatches_are_refused(bound, aref):
    """The record must equal the caller-declared canonical subject, exactly typed."""
    record = bound["record"]
    # POSITIVE CONTROL: the exact declared value is authority.
    assert authoritative_subject_errors(
        record, bound["attestation"], subject_ref=record["refinement_id"],
        source_content_digest=bound["digest"], measured_stream_index=bound["stream"],
        authoritative_subject_ref=record["refinement_id"]) == []

    errors = authoritative_subject_errors(
        record, bound["attestation"], subject_ref=record["refinement_id"],
        source_content_digest=bound["digest"], measured_stream_index=bound["stream"],
        authoritative_subject_ref=aref)
    assert errors, (aref, errors)
    _assert_axis_vocabulary(errors)
    assert SUBJECT_AUTHORITY_CANONICAL_SUBJECT_MISMATCH in errors, (aref, errors)
    assert authoritative_observation_binding(record, bound["attestation"],
                                             source_content_digest=bound["digest"],
                                             expected_subject_ref=aref) is None


ABSENT_CALLER_SUBJECT_CASES = (
    pytest.param(None, id="subject_ref_none"),
    pytest.param("", id="subject_ref_empty"),
    pytest.param(_LyingStr("ref_0123456789abcdef"), id="subject_ref_str_subclass"),
)


@pytest.mark.parametrize("subject_ref", ABSENT_CALLER_SUBJECT_CASES,
                         ids=[c.id for c in ABSENT_CALLER_SUBJECT_CASES])
def test_l8_absent_or_bad_caller_subject_is_refused_while_the_record_demands_one(bound, subject_ref):
    """A record that demands a caller subject cannot be authority with no usable caller subject."""
    record = bound["record"]
    assert authoritative_subject_errors(
        record, bound["attestation"], subject_ref=record["refinement_id"],
        source_content_digest=bound["digest"], measured_stream_index=bound["stream"],
        authoritative_subject_ref=record["refinement_id"]) == []

    errors = authoritative_subject_errors(
        record, bound["attestation"], subject_ref=subject_ref,
        source_content_digest=bound["digest"], measured_stream_index=bound["stream"])
    assert errors, (subject_ref, errors)
    _assert_axis_vocabulary(errors)
    assert SUBJECT_AUTHORITY_SUBJECT_MISMATCH in errors, (subject_ref, errors)
    assert AXIS_INVALID in errors, errors


# ============================================================================================
# L9 -- determinism / never-raise fuzz of the whole authoritative-record input
# ============================================================================================
FUZZ_CASES = (
    ("nan_start_ticks", lambda r: dict(r, start_ticks=float("nan"))),
    ("pos_inf_end_ticks", lambda r: dict(r, end_ticks=float("inf"))),
    ("neg_inf_start_ticks", lambda r: dict(r, start_ticks=float("-inf"))),
    ("time_base_nan", lambda r: dict(r, time_base={"num": float("nan"), "den": 1000})),
    ("time_base_bytes", lambda r: dict(r, time_base={"num": b"raw", "den": 1000})),
    ("time_base_set", lambda r: dict(r, time_base={"num": {1, 2}, "den": 1000})),
    ("time_base_object", lambda r: dict(r, time_base={"num": _Unserializable(), "den": 1000})),
    ("endpoint_semantics_bytes", lambda r: dict(r, endpoint_semantics=b"raw")),
    ("method_derivation_set", lambda r: dict(r, method={"derivation": {1, 2}})),
    ("frame_ordinal_basis_object", lambda r: dict(r, frame_ordinal_basis=_Unserializable())),
    ("c2_entry_pts_set", lambda r: dict(r, validation_results=[
        {"check": "C2_named_byte_binding", "pts_ticks": {1, 2}}])),
    ("stream_index_bool", lambda r: dict(r, stream_index=True)),
    ("stream_index_float", lambda r: dict(r, stream_index=0.0)),
    ("stream_index_int_subclass", lambda r: dict(r, stream_index=_LyingInt(r["stream_index"]))),
    ("start_ticks_int_subclass", lambda r: dict(r, start_ticks=_LyingInt(r["start_ticks"]))),
    ("attempt_id_str_subclass", lambda r: dict(r, attempt_id=_LyingStr(r["attempt_id"]))),
    ("source_revision_id_none", lambda r: dict(r, source_revision_id=None)),
    ("time_domain_str_subclass", lambda r: dict(r, time_domain=_LyingStr(r["time_domain"]))),
    ("source_digest_str_subclass",
     lambda r: dict(r, source_content_digest=_LyingStr(r["source_content_digest"]))),
    ("refinement_id_str_subclass", lambda r: dict(r, refinement_id=_LyingStr(r["refinement_id"]))),
    ("evidence_digest_str_subclass",
     lambda r: dict(r, evidence_digest=_LyingStr(r["evidence_digest"]))),
    ("byte_authority_entry_removed", lambda r: dict(r, validation_results=[])),
    ("byte_authority_entry_set", lambda r: dict(r, validation_results={1, 2})),
    ("not_produced_by_refinement", lambda r: dict(r, produced_by_gate3_refinement_attempt=False)),
    ("evidence_class_not_measured", lambda r: dict(r, evidence_class="VISUALLY_OBSERVED")),
    ("lying_dict_get", lambda r: _RaisingGetDict(r)),
    ("measured_but_every_other_key_missing", lambda r: {"evidence_class": "MEASURED"}),
    ("empty_dict", lambda r: {}),
    ("none", lambda r: None),
    ("non_dict_str", lambda r: "record"),
    ("non_dict_int", lambda r: 0),
    ("non_dict_float", lambda r: 1.5),
    ("non_dict_bool", lambda r: True),
    ("non_dict_list", lambda r: []),
    ("non_dict_set", lambda r: set()),
    ("non_dict_object", lambda r: _Unserializable()),
)


@pytest.mark.parametrize("case_id,mutate", FUZZ_CASES, ids=[c[0] for c in FUZZ_CASES])
def test_l9_build_receipt_fuzz_is_fail_closed_and_never_raises(ap, case_id, mutate):
    """ZERO uncaught exceptions and exactly the fail-closed outcome for every adversarial record."""
    _positive_control_receipt(ap)
    digest = ap["measurement"]["source_bytes_sha256"]
    stream = ap["measurement"]["stream_index"]
    subject_ref = ap["record"]["refinement_id"]
    record = mutate(ap["record"])

    # The receipt construction itself must not raise for ANY input.
    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False, (case_id, _errors(receipt))
    assert receipt["m3_blocked_by"] is not None, (case_id, receipt["m3_blocked_by"])
    assert _authority_errors(receipt), (case_id, receipt)
    _assert_axis_vocabulary(_authority_errors(receipt))

    # The diagnosis is deterministic across repeated calls.
    first = authoritative_subject_errors(record, ap["attestation"], subject_ref=subject_ref,
                                         source_content_digest=digest, measured_stream_index=stream,
                                         authoritative_subject_ref=subject_ref)
    second = authoritative_subject_errors(record, ap["attestation"], subject_ref=subject_ref,
                                          source_content_digest=digest, measured_stream_index=stream,
                                          authoritative_subject_ref=subject_ref)
    assert first == second, (case_id, first, second)
    assert first, (case_id, first)
    _assert_axis_vocabulary(first)
    assert _authority_errors(receipt) == first, (case_id, _authority_errors(receipt), first)

    if case_id == "none":
        assert first == [SUBJECT_AUTHORITY_NOT_BOUND], first
    else:
        assert AXIS_INVALID in first, (case_id, first)


#: The ``lying_dict_get`` case is EXCLUDED here: the primitive itself raises on it (FINDING TF1-F1,
#: recorded in the lane handoff, not locked as an accepted behaviour).  ``build_receipt`` contains
#: that raise (see the lock above), which is the surface prompt section 8/attack 9 names.
PRIMITIVE_FUZZ_CASES = tuple(c for c in FUZZ_CASES if c[0] != "lying_dict_get")


@pytest.mark.parametrize("case_id,mutate", PRIMITIVE_FUZZ_CASES,
                         ids=[c[0] for c in PRIMITIVE_FUZZ_CASES])
def test_l9_primitive_never_raises_and_returns_none_for_fail_closed_inputs(ap, case_id, mutate):
    """The neutral A-prime primitive returns ``None`` (never a traceback) on adversarial input."""
    record = mutate(ap["record"])
    assert authoritative_observation_binding(
        record, ap["attestation"], source_content_digest=ap["measurement"]["source_bytes_sha256"],
        expected_subject_ref=ap["record"]["refinement_id"]) is None, case_id
