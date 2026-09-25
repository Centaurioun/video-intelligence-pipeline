"""REPAIR lane W-C — TDD locks for two remaining Root-M THIRD-CONTINUATION composition seams.

Lane identity: ``agent/root-m/WC-interval-binding``; base (current integrated head)
``a1a1b007ad58d2939eb77c03a547fc4dda0b4241``.

Two seams whose independent counterpart is ALREADY AVAILABLE to the consumer are closed here
(parent scope principle, ROOT-M THIRD NARROW PROVENANCE REMEDIATION CONTINUATION §2/STEP 2):

**(a) the observation's ENDPOINT INTERVAL at the QC seam.**  The consumed support record is
already passed in ``support_records``, so its own interval is available at the consuming seam, and
``gate3.verify._re_derive`` records ``time_domain`` / ``start_ticks`` / ``end_ticks`` /
``end_is_stream_tail`` VERBATIM from that subject refinement.  Nothing re-checked that equality
after persistence, so falsification lane F3's case-B attack (mutate the observation interval AND
recompute ``authority.evidence_digest(RECORD_KIND_ATTESTATION, att)``) survived every binding:

    record (support, consumed):   start_ticks=0,  end_ticks=120    # PTS (0,40,80,120)
    attestation observation:      start_ticks=40, end_ticks=80     # DIFFERENT valid PTS members
    att["evidence_digest"] recomputed by the forger

    QCReport(...).status -> "PASS"      (F3-F1)   -> must be "BLOCKED"
    build_technical_qc_report(...) -> "PASS"      -> must be "BLOCKED"  (technical_qc_pass gate)
    verify_verifier_report(...)    -> errors == []  -> REMAINS interval-agnostic (see below)

RECEIPT-SEAM RESIDUAL (parent-ruled, ROOT_M_CONT3 STEP 2(b)): ``verify_verifier_report`` has no
subject refinement and no origin resolver, so binding the observation interval there would require
a NEW input contract; it is therefore NOT closed here and the parent records it.  These tests
deliberately do NOT assert that receipt-seam behaviour in either direction (asserting acceptance
would enshrine the residual; asserting refusal would be false).

**(b) the declared ``subject_assertion_refs`` SET truthfulness at the receipt seam.**  The
observation set lives inside the SAME attestation, so a declared-vs-observed exact-set equality is
self-contained.  ``verify_verifier_report`` only ever tested membership of the caller-selected
subject (``SUBJECT_NOT_COVERED``), never the converse, so F3-F2's case-B forgery (append a ghost
subject and rehash) was accepted with ``errors == []`` and the receipt persisted the inflated set
as ``verifier_subject_refs``.

Every negative lock below carries a guard-satisfying POSITIVE CONTROL in the same test, so no lock
can rot into a vacuous "the surface refuses everything" assertion.  All media is locally generated
synthetic ISO-BMFF produced by ``gate3.fixturegen`` under ``tmp_path`` and every honest direction
comes from the only in-repo producer (``gate3.verify.build_verifier_attestation_from_re_derivation``
/ ``gate3.refinement.refine``).  No protected/archive media, provider, model, network or
production-render path is touched.
"""
from __future__ import annotations

import copy
import pathlib

import pytest

from gate3 import authority
from gate3 import qc as qc_module
from gate3 import receipt as receipt_module
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.qc import QCReport, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.receipt import verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    MANDATORY_VERIFIER_CHECKS,
    VERIFIER_ID,
    build_verifier_attestation_from_re_derivation,
)

ATTEMPT_ID = "attempt-wc-third-1"
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-wc", "version": "synthetic"}
ATTESTATION = authority.RECORD_KIND_ATTESTATION
REFINEMENT = authority.RECORD_KIND_REFINEMENT
MATCHED = authority.RECORD_KIND_MATCHED

#: The new axis this lane appends at the receipt seam (referenced as a literal so the RED run is a
#: behavioural assertion failure rather than an import error).
AXIS_SUBJECT_SET = "ATTESTATION_SUBJECT_SET_NOT_OBSERVED"
AXIS_SUBJECT_NOT_COVERED = "SUBJECT_NOT_COVERED"

PASS_CHECK = {"name": "artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}


# --------------------------------------------------------------------------- adversarial types
class _LyingEqInt(int):
    """An ``int`` subclass whose equality lies in BOTH directions (``_LyingEqInt(40) == 0``)."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = int.__hash__


class _LyingEqStr(str):
    """A ``str`` subclass whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = str.__hash__


# --------------------------------------------------------------------------- shared helpers
def _write_container(directory, *, name="primary.mp4", deltas=(40, 40, 40, 40)) -> pathlib.Path:
    path = pathlib.Path(directory) / name
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=deltas))
    return path


def _bound_record(container, measurement, *, request=None, revision="rev-wc-1") -> dict:
    pts = list(measurement["pts_ticks"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(pts))
    record = refine(table, (pts[0], pts[-1]) if request is None else request,
                    attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id=revision,
                    source_content_digest=measurement["source_bytes_sha256"],
                    stream_index=measurement["stream_index"], container_path=str(container))
    assert is_binding_eligible(record) is True, record
    return record


def _report(attestation: dict) -> dict:
    """A verifier report that satisfies BOTH the receipt seam and the exit-gate verdict fact."""
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "verification_verdict": "PASS",
        "mandatory_checks_passed": True,
        "checks": [{"check": name, "result": "PASS"} for name in MANDATORY_VERIFIER_CHECKS],
        "attestation": attestation,
    }


def _verify(bundle, attestation, *, subject=None):
    return verify_verifier_report(
        _report(attestation), subject_ref=bundle["record"]["refinement_id"] if subject is None
        else subject["refinement_id"],
        source_content_digest=bundle["digest"], stream_index=bundle["measurement"]["stream_index"],
        expected_verifier_attempt_id=ATTEMPT_ID)


def _qc(bundle, attestation, *, record=None, digest=None):
    record = bundle["record"] if record is None else record
    ref = record["refinement_id"]
    return QCReport(report_id="qc-wc-1", artifact_id="artifact-wc-1", qc_scope="technical",
                    checks=[dict(PASS_CHECK)], supporting_evidence_refs=[ref],
                    verifier_attestation=attestation,
                    support_records={ref: record},
                    source_content_digest=bundle["digest"] if digest is None else digest)


def _positive_control_qc(bundle, *, record=None):
    """The guard every QC-seam negative lock must satisfy in the same test."""
    status = _qc(bundle, bundle["attestation"], record=record).status
    assert status == "PASS", status
    return status


def _positive_control_receipt(bundle, *, subject=None):
    """The guard every receipt-seam negative lock must satisfy in the same test."""
    accepted, errors = _verify(bundle, bundle["attestation"], subject=subject)
    assert errors == [], errors
    assert accepted is not None
    return accepted


def _rehash(attestation: dict) -> dict:
    """Case B: recompute the declared identity so it agrees with the (mutated) projection."""
    attestation["evidence_digest"] = authority.evidence_digest(ATTESTATION, attestation)
    return attestation


def _mutate_observation(attestation: dict, mutate, *, index=0) -> dict:
    """Rewrite one observation, keeping ``observed_result`` mirroring ``observations``."""
    forged = copy.deepcopy(attestation)
    observations = []
    for position, item in enumerate(forged.get("observations") or []):
        observation = dict(item)
        if position == index:
            mutate(observation)
        observations.append(observation)
    forged["observations"] = observations
    forged["observed_result"] = [dict(o) for o in observations]
    return forged


def _has_axis(errors, axis) -> bool:
    return any(str(error).startswith(axis) for error in (errors or []))


def _case_b_precondition(attestation: dict) -> None:
    """Case B: the declaration is valid again, so the M3-R1 digest axis cannot be the refusal."""
    assert authority.is_refusal(
        authority.assert_evidence_digest(ATTESTATION, attestation)) is False


@pytest.fixture
def bundle(tmp_path):
    """One honest refinement subject plus its honest producer attestation."""
    container = _write_container(tmp_path)
    measurement = parse_iso_bmff_timing(container)
    record = _bound_record(container, measurement)
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation
    return {"container": container, "measurement": measurement, "record": record,
            "attestation": attestation, "digest": measurement["source_bytes_sha256"]}


@pytest.fixture
def pair(tmp_path):
    """TWO honest refinement subjects (distinct refinement ids) over one container."""
    container = _write_container(tmp_path, name="pair.mp4")
    measurement = parse_iso_bmff_timing(container)
    first = _bound_record(container, measurement, revision="rev-wc-a")
    second = _bound_record(container, measurement, revision="rev-wc-b")
    assert first["refinement_id"] != second["refinement_id"]
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[first, second], container_path=str(container), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation
    return {"container": container, "measurement": measurement, "record": first,
            "second": second, "attestation": attestation,
            "digest": measurement["source_bytes_sha256"]}


@pytest.fixture
def tail_bundle(tmp_path):
    """One honest STREAM-TAIL refinement subject: ``end_ticks`` is the rederived tail."""
    container = _write_container(tmp_path, name="tail.mp4")
    measurement = parse_iso_bmff_timing(container)
    record = _bound_record(container, measurement, request=(0, 160), revision="rev-wc-tail")
    assert record["end_is_stream_tail"] is True, record
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation
    return {"container": container, "measurement": measurement, "record": record,
            "attestation": attestation, "digest": measurement["source_bytes_sha256"]}


def _matched_record(measurement: dict) -> dict:
    """A MATCHED support record whose match itself is attributable (Spec §10).

    Deliberately carries NO byte-bound interval: its authority is ``matched_support_authority``
    (origins + admitted mapping digests), not a source PTS interval.
    """
    mapping_digest = "c" * 64
    return {
        "refinement_id": "ref-wc-matched-1",
        "evidence_class": "MATCHED",
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "source_content_digest": measurement["source_bytes_sha256"],
        "stream_index": measurement["stream_index"],
        "match_relation_ref": "match:rel-wc-1",
        "mapping_artifact_ref": "mapping:wc-1",
        "mapping_evidence_digest": mapping_digest,
        "subjects": ["subject-wc-a", "subject-wc-b"],
        "relation": "same-source-interval",
        "coordinate_space_key": "source_pts",
        "subject_origins": [
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:wc-a"},
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:wc-b"},
        ],
        "origin": {"kind": authority.ORIGIN_MATCH_RELATION, "ref": "match:rel-wc-1"},
        "_origin_resolver": {
            (authority.ORIGIN_NAMED_BYTES, "named:wc-a"): "d" * 64,
            (authority.ORIGIN_NAMED_BYTES, "named:wc-b"): "e" * 64,
            (authority.ORIGIN_MATCH_RELATION, "match:rel-wc-1"): "f" * 64,
        },
        "_admitted_mapping_digests": {mapping_digest},
    }


def _retarget_matched(bundle, record, reference):
    forged = _mutate_observation(bundle["attestation"], lambda o: (
        o.__setitem__("refinement_id", record["refinement_id"]),
        o.__setitem__("observed_evidence_ref", reference)))
    forged["subject_assertion_refs"] = [record["refinement_id"]]
    return _rehash(forged)


# ============================================================================
# (a) QC ENDPOINT-INTERVAL BINDING
# ============================================================================
@pytest.mark.parametrize("mutation", [
    {"start_ticks": 40},                       # a DIFFERENT valid PTS member
    {"end_ticks": 40},                         # a DIFFERENT valid PTS member
    {"start_ticks": 40, "end_ticks": 80},      # F3-F1's exact reproduction
    {"start_ticks": 0, "end_ticks": 40},       # F3-F1's second instance
], ids=["start_differs", "end_differs", "start_and_end_differ", "shorter_interval"])
def test_wc_qc_observation_interval_must_equal_the_consumed_record(bundle, mutation):
    """(a) the observation's endpoint interval must BE the consumed record's interval.

    The forged endpoints are DIFFERENT-BUT-VALID presentation PTS members, so
    ``endpoints_are_pts_members`` stays ``True``, the summary booleans stay internally consistent
    and the attestation is correctly REHASHED (case B): only the missing interval equality can
    refuse.  ``QCReport.status`` must be ``"BLOCKED"``; at the unmodified head it is ``"PASS"``.
    """
    _positive_control_qc(bundle)
    # the honest record IS identified at the consuming seam
    assert may_consume_for_binding_origin(
        bundle["record"], bundle["attestation"], source_content_digest=bundle["digest"]) is not None
    forged = _rehash(_mutate_observation(bundle["attestation"],
                                         lambda o: o.update(mutation)))
    _case_b_precondition(forged)
    observation = forged["observations"][0]
    # guard: the forgery is genuinely a different, still-valid interval
    assert observation["endpoints_are_pts_members"] is True
    assert (observation["start_ticks"], observation["end_ticks"]) != (
        bundle["record"]["start_ticks"], bundle["record"]["end_ticks"])
    # the existing not-identified contract for the consuming seam ...
    assert may_consume_for_binding_origin(
        bundle["record"], forged, source_content_digest=bundle["digest"]) is None

    assert _qc(bundle, forged).status == "BLOCKED"


def test_wc_qc_observation_time_domain_must_equal_the_consumed_record(bundle):
    """(a) a non-matching / non-``str`` / absent ``time_domain`` is refused at the QC seam."""
    _positive_control_qc(bundle)
    for label, value in (("other_admitted_domain", "source_frame"),
                         ("non_admitted_domain", "rendered_output"),
                         ("integer_domain", 7),
                         ("lying_str_subclass", _LyingEqStr("rendered_output"))):
        forged = _rehash(_mutate_observation(
            bundle["attestation"], lambda o, v=value: o.__setitem__("time_domain", v)))
        _case_b_precondition(forged)
        assert may_consume_for_binding_origin(
            bundle["record"], forged, source_content_digest=bundle["digest"]) is None, label
        assert _qc(bundle, forged).status == "BLOCKED", label
    # an ABSENT key is a different identity from the record's domain, never agreement
    absent = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.pop("time_domain", None)))
    _case_b_precondition(absent)
    assert may_consume_for_binding_origin(
        bundle["record"], absent, source_content_digest=bundle["digest"]) is None
    assert _qc(bundle, absent).status == "BLOCKED"


def test_wc_qc_observation_end_is_stream_tail_must_equal_the_consumed_record(bundle):
    """(a) the tail flag is compared as a real ``bool`` against ``bool(record.get(...))``.

    ``0 == False`` and ``1 == True`` are ``True`` under a bare ``==``, so an int/str/``None``
    stand-in must be refused by TYPE discipline, not by value coercion.
    """
    _positive_control_qc(bundle)
    assert bundle["record"].get("end_is_stream_tail") is False
    for label, value in (("true", True), ("zero", 0), ("one", 1), ("string", "yes"),
                         ("none", None), ("float", 0.0)):
        forged = _rehash(_mutate_observation(
            bundle["attestation"], lambda o, v=value: o.__setitem__("end_is_stream_tail", v)))
        _case_b_precondition(forged)
        assert may_consume_for_binding_origin(
            bundle["record"], forged, source_content_digest=bundle["digest"]) is None, label
        assert _qc(bundle, forged).status == "BLOCKED", label


def test_wc_qc_stream_tail_interval_positive_control(tail_bundle):
    """(a) POSITIVE CONTROL: an honest STREAM-TAIL subject passes, and flipping the tail refuses."""
    _positive_control_qc(tail_bundle)
    record = tail_bundle["record"]
    assert record["end_is_stream_tail"] is True
    assert tail_bundle["attestation"]["observations"][0]["end_is_stream_tail"] is True

    forged = _rehash(_mutate_observation(
        tail_bundle["attestation"], lambda o: o.__setitem__("end_is_stream_tail", False)))
    _case_b_precondition(forged)
    assert _qc(tail_bundle, forged).status == "BLOCKED"


def test_wc_qc_end_is_stream_tail_absent_key_matches_false(bundle):
    """(a) POSITIVE CONTROL for the parent-noted honest shape: a record that OMITS
    ``end_is_stream_tail`` for a non-tail interval must NOT be falsely refused.

    ``gate3.verify._re_derive`` derives the observation side as
    ``bool(refinement.get("end_is_stream_tail"))``, so an absent key and an explicit ``False`` are
    the SAME identity.  The record here is produced by the real producer, then has the key and its
    now-stale declared digest removed before the attestation is built from it, so the recomputed
    evidence identity is the only identity source.
    """
    _positive_control_qc(bundle)
    stripped = {k: v for k, v in bundle["record"].items()
                if k not in ("end_is_stream_tail", "evidence_digest")}
    assert "end_is_stream_tail" not in stripped and "evidence_digest" not in stripped
    assert is_binding_eligible(stripped) is True, stripped
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[stripped], container_path=str(bundle["container"]), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation
    assert attestation["observations"][0]["end_is_stream_tail"] is False
    assert attestation["observations"][0]["observed_evidence_ref"] == \
        authority.evidence_digest(REFINEMENT, stripped)

    assert _qc(bundle, attestation, record=stripped).status == "PASS"


def test_wc_qc_endpoint_exact_type_discipline(bundle):
    """(a) an endpoint of the wrong TYPE is never the record's exact-integer endpoint.

    ``False == 0`` and ``120.0 == 120`` are ``True`` under a bare ``==``; a lying ``int`` subclass
    additionally satisfies ``isinstance(..., int)``.
    """
    _positive_control_qc(bundle)
    assert (bundle["record"]["start_ticks"], bundle["record"]["end_ticks"]) == (0, 120)
    cases = (
        ("start_false_coerces_to_zero", {"start_ticks": False}),
        ("end_float_coerces_to_120", {"end_ticks": 120.0}),
        ("start_string", {"start_ticks": "0"}),
        ("end_string", {"end_ticks": "120"}),
        ("start_lying_int_subclass", {"start_ticks": _LyingEqInt(0)}),
        ("end_lying_int_subclass", {"end_ticks": _LyingEqInt(120)}),
        ("start_none", {"start_ticks": None}),
    )
    for label, mutation in cases:
        forged = _rehash(_mutate_observation(
            bundle["attestation"], lambda o, m=mutation: o.update(m)))
        _case_b_precondition(forged)
        assert may_consume_for_binding_origin(
            bundle["record"], forged, source_content_digest=bundle["digest"]) is None, label
        assert _qc(bundle, forged).status == "BLOCKED", label


def test_wc_qc_matched_support_is_not_subject_to_the_interval_equality(bundle):
    """(a) the interval equality applies to the REFINEMENT kind ONLY.

    A MATCHED support record's authority comes from ``matched_support_authority`` and it carries NO
    byte-bound interval, so applying the equality to it would be a FALSE REFUSAL of an honest
    MATCHED path.  The in-test positive control is the MATCHED ``PASS`` itself; the assertion that
    the record has no endpoint fields pins WHY the exemption is required.
    """
    _positive_control_qc(bundle)
    record = _matched_record(bundle["measurement"])
    assert not [k for k in ("start_ticks", "end_ticks", "time_domain", "end_is_stream_tail")
                if k in record], record
    identity = authority.evidence_digest(MATCHED, record)
    retargeted = _retarget_matched(bundle, record, identity)
    # the exemption is LOAD-BEARING: applying the interval equality to this MATCHED record WOULD
    # refuse it (the observation still carries the refinement interval, the record carries none).
    from gate3.qc import _interval_identity_matches
    assert _interval_identity_matches(retargeted["observations"][0], record) is False
    assert may_consume_for_binding_origin(
        record, retargeted, source_content_digest=bundle["digest"]) == identity
    assert _qc(bundle, retargeted, record=record).status == "PASS"


def test_wc_interval_forgery_blocks_the_qc_consuming_claimability_path(bundle):
    """(a) the F3-F1 forgery is refused by the QC-consuming claimability seam.

    ``gate3.functional_prototype.build_technical_qc_report`` is the in-repo consumer whose
    ``technical_qc_pass`` is a required ``BASE_CHECKS`` member of the harness exit gate, and it
    carries the real refinement into ``support_records``.  Honest -> ``"PASS"`` in the same test;
    the rehashed interval forgery -> ``"BLOCKED"``, so the exit gate's ``technical_qc_pass`` fact
    becomes ``False``.

    The RECEIPT-seam residual is deliberately NOT asserted here (ROOT_M_CONT3 STEP 2(b)).
    """
    from gate3.functional_prototype import build_technical_qc_report

    def technical_qc(attestation):
        return build_technical_qc_report(
            report_id="qc-wc-exit-1", artifact_id="artifact-wc-exit-1",
            verifier_report=_report(attestation), render_attribution_verified=True,
            source_native_temporal_measurement=True, refinement=bundle["record"],
            source_content_digest=bundle["digest"])

    # positive control: the honest producer reaches the QC-consuming PASS
    assert technical_qc(bundle["attestation"]).status == "PASS"

    forged = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.update({"start_ticks": 40, "end_ticks": 80})))
    _case_b_precondition(forged)
    assert technical_qc(forged).status == "BLOCKED"


def test_wc_efficacy_qc_interval_equality_is_load_bearing(bundle, monkeypatch):
    """EFFICACY: neutralising the interval predicate re-opens the forgery at the QC seam."""
    forged = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.update({"start_ticks": 40, "end_ticks": 80})))
    _case_b_precondition(forged)
    _positive_control_qc(bundle)
    assert _qc(bundle, forged).status == "BLOCKED"

    monkeypatch.setattr(qc_module, "_interval_identity_matches", lambda observation, record: True,
                        raising=False)
    assert _qc(bundle, forged).status == "PASS"


# ============================================================================
# (b) RECEIPT SUBJECT-SET TRUTHFULNESS
# ============================================================================
def test_wc_receipt_ghost_appended_subject_is_refused(bundle):
    """(b) F3-F2: an appended ghost subject must be refused on its own named axis."""
    _positive_control_receipt(bundle)
    forged = copy.deepcopy(bundle["attestation"])
    forged["subject_assertion_refs"] = list(forged["subject_assertion_refs"]) + ["ghost-subject"]
    _rehash(forged)
    _case_b_precondition(forged)

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_SUBJECT_SET), errors
    assert not _has_axis(errors, AXIS_SUBJECT_NOT_COVERED), errors


def test_wc_receipt_duplicate_declared_subject_is_refused(bundle):
    """(b) a DECLARED list with a duplicate entry is not the exact observed SET."""
    _positive_control_receipt(bundle)
    subject = bundle["record"]["refinement_id"]
    forged = copy.deepcopy(bundle["attestation"])
    forged["subject_assertion_refs"] = list(forged["subject_assertion_refs"]) + [subject]
    _rehash(forged)
    _case_b_precondition(forged)
    assert len(forged["subject_assertion_refs"]) == 2, forged["subject_assertion_refs"]

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_SUBJECT_SET), errors


def test_wc_receipt_declared_set_must_equal_the_observed_set(pair):
    """(b) omitting an OBSERVED subject is refused, and ``SUBJECT_NOT_COVERED`` still fires when
    the caller selects the dropped subject."""
    # positive control: the honest two-subject attestation is accepted
    accepted, errors = _verify(pair, pair["attestation"], subject=pair["record"])
    assert errors == [], errors
    assert accepted is not None
    accepted_b, errors_b = _verify(pair, pair["attestation"], subject=pair["second"])
    assert errors_b == [], errors_b and accepted_b is not None

    kept, dropped = pair["record"], pair["second"]
    forged = copy.deepcopy(pair["attestation"])
    forged["subject_assertion_refs"] = [kept["refinement_id"]]
    _rehash(forged)
    _case_b_precondition(forged)

    # selecting the KEPT subject: only the new exact-set axis can refuse
    accepted_kept, errors_kept = _verify(pair, forged, subject=kept)
    assert accepted_kept is None
    assert _has_axis(errors_kept, AXIS_SUBJECT_SET), errors_kept

    # selecting the DROPPED subject: the pre-existing membership axis must ALSO still fire
    accepted_dropped, errors_dropped = _verify(pair, forged, subject=dropped)
    assert accepted_dropped is None
    assert _has_axis(errors_dropped, AXIS_SUBJECT_SET), errors_dropped
    assert _has_axis(errors_dropped, AXIS_SUBJECT_NOT_COVERED), errors_dropped


def test_wc_receipt_subject_set_axis_is_appended_not_a_replacement(bundle):
    """(b) the new axis is APPENDED: an already-refused declaration keeps its existing axis too."""
    _positive_control_receipt(bundle)
    # declared = [ghost] drops the consumed subject AND is not the observed set
    forged = copy.deepcopy(bundle["attestation"])
    forged["subject_assertion_refs"] = ["ghost-subject"]
    _rehash(forged)
    _case_b_precondition(forged)

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_SUBJECT_NOT_COVERED), errors
    assert _has_axis(errors, AXIS_SUBJECT_SET), errors


def test_wc_receipt_subject_set_positive_control(pair):
    """(b) POSITIVE CONTROL: declared == observed is accepted, and order is irrelevant."""
    _positive_control_receipt(pair, subject=pair["record"])
    shuffled = copy.deepcopy(pair["attestation"])
    shuffled["subject_assertion_refs"] = list(reversed(shuffled["subject_assertion_refs"]))
    assert shuffled["subject_assertion_refs"] != pair["attestation"]["subject_assertion_refs"]
    _rehash(shuffled)
    accepted, errors = _verify(pair, shuffled, subject=pair["second"])
    assert errors == [], errors
    assert accepted is not None


def test_wc_efficacy_subject_set_axis_is_load_bearing(bundle, monkeypatch):
    """EFFICACY: neutralising the new axis re-opens the ghost append at the receipt seam."""
    forged = copy.deepcopy(bundle["attestation"])
    forged["subject_assertion_refs"] = list(forged["subject_assertion_refs"]) + ["ghost-subject"]
    _rehash(forged)
    _case_b_precondition(forged)
    _positive_control_receipt(bundle)
    accepted, errors = _verify(bundle, forged)
    assert accepted is None and _has_axis(errors, AXIS_SUBJECT_SET), errors

    monkeypatch.setattr(receipt_module, "attestation_subject_set_errors", lambda att: [],
                        raising=False)
    accepted_after, errors_after = _verify(bundle, forged)
    assert errors_after == [], errors_after
    assert accepted_after is not None
