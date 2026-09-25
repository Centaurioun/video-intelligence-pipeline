"""FRESH FALSIFICATION — lane F3, Root-M THIRD NARROW PROVENANCE REMEDIATION CONTINUATION.

Lane identity: ``agent/root-m/F3-third-falsify``; base (integrated head)
``a1a1b007ad58d2939eb77c03a547fc4dda0b4241``.  This lane did **not** author the repair.  It attacks
the frozen fix at

* ``src/gate3/receipt.py`` — ``_is_exact_lowercase_hex64`` /
  ``attestation_evidence_digest_errors`` appended inside ``verify_verifier_report`` (M3-R1);
* ``src/gate3/qc.py`` — ``_is_evidence_ref``, the M3-R2 equality inside
  ``may_consume_for_binding_origin`` and the M3-R1 PASS-path gate in ``QCReport.status``.

Authority attacked: owner/coordinator adjudication ``ROOT_M_ADJ3.md`` §"M3-R1" (lines 34-67),
§"Additional structural hole exposed by review" (68-78), §"Required closure" (81-89) and the
continuation's §5 self-rehash/external-binding discipline (case A versus case B).

Scope discipline: every fixture is locally generated synthetic ISO-BMFF produced by
``gate3.fixturegen`` under ``tmp_path``; the honest direction always comes from the only in-repo
producer (``gate3.verify.build_verifier_attestation_from_re_derivation`` / ``run_verification``).
No protected/archive media, provider, model, network or production-render path is touched.  Every
negative lock below carries a guard-satisfying POSITIVE CONTROL in the same test, so no lock can
rot into a vacuous "the whole surface refuses everything" assertion.

Locks that HOLD are committed here.  Attacks that SUCCEED are **not** locked as refusals (that
would be a red test) and are **not** locked as acceptances (that would enshrine the defect); they
are recorded as findings below and in
``.orchestration/software-architecture-completion-20260925-v1/goals/root-m/lanes/F3.json``.

======================================================================================
FINDING F3-F1 (severity MEDIUM-HIGH, load-bearing provenance fail-open)
======================================================================================
The observation's declared ENDPOINT INTERVAL is never bound to the consumed support record's
endpoint interval, at either seam.

* ``receipt.endpoint_membership_errors`` (``src/gate3/receipt.py:204-250``) rederives only
  *membership* of ``start_ticks``/``end_ticks`` in the named bytes' presentation PTS.
* ``qc._consumed_subject_identity_ok`` (``src/gate3/qc.py:23-41``) holds the subject record and
  compares ``measured_source_digest`` and the stream indices — but never ``start_ticks`` /
  ``end_ticks`` / ``end_is_stream_tail``.

``gate3.verify._re_derive`` records those four fields VERBATIM from the subject refinement, so in
the honest producer the observation interval IS the record interval.  Nothing re-checks that
equality after persistence, so the decisive §5 case-B attack (mutate AND recompute
``authority.evidence_digest(RECORD_KIND_ATTESTATION, att)``) survives every independent binding:

    record (support, consumed):   start_ticks=0,   end_ticks=120   # PTS (0,40,80,120)
    attestation observation:      start_ticks=40,  end_ticks=80    # a DIFFERENT valid PTS member
    att["evidence_digest"] recomputed by the forger

    verify_verifier_report(...) -> (att, [])                         # errors == []
    QCReport(...).status        -> "PASS"
    build_receipt(...)          -> m3_would_be_claimable True, m3_blocked_by None, evidence_errors []

Expected (per ADJ-3 §5: a rehashed mutation that breaks endpoint identity must still fail) versus
observed (claimable receipt whose verifier attestation records an interval the consumed evidence
does not assert).  Reproduction is byte-exact at
``/tmp/f3probe/probe2.py`` (seam) and ``/tmp/f3probe/probe4.py`` (full claimable receipt); the
mutation is the same one parametrized as ``end_ticks`` in the case-B matrix below, with the value
chosen from the measured PTS instead of outside it.  Proposed action: in
``qc._consumed_subject_identity_ok`` require ``observation.start_ticks == record.start_ticks`` and
(``end_is_stream_tail`` equal on both sides, and when not a tail) ``observation.end_ticks ==
record.end_ticks``, typed exactly; and on the receipt seam require the caller to supply the
subject's endpoint identity (or record the seam explicitly as interval-agnostic and route the
residual to N/O).  Do NOT lock this behaviour.

======================================================================================
FINDING F3-F2 (severity LOW, claim inflation reachable on the receipt seam)
======================================================================================
``subject_assertion_refs`` is only ever consumed as "the expected subject IS a member of this
list" (``src/gate3/receipt.py:321``, ``gate3.verify.mandatory_checks_passed``); the converse — every
declared subject must have an observation — is never checked.  A case-B forgery that *appends* a
ghost subject and rehashes is therefore accepted with ``errors == []`` and the receipt persists the
inflated set as ``verifier_subject_refs`` (``src/gate3/receipt.py:583``):

    att["subject_assertion_refs"].append("ghost-subject"); rehash
    verify_verifier_report(...) -> (att, [])

The appended ref is inert for CONSUMPTION (``may_consume_for_binding_origin`` still needs exactly
one observation for a subject, and the M3-R2 equality then needs that subject's own evidence
identity), so no support item is admitted on it; the defect is that the receipt's declared
verification coverage can name a subject the verifier never observed.  Dropping/replacing the
consumed subject IS refused (``SUBJECT_NOT_COVERED``), which is why only the append direction is a
finding.  Proposed action: require the declared subject set to equal the observed subject set, or
state the residual explicitly.  Do NOT lock this behaviour.

======================================================================================
CASE-B MATRIX SUMMARY (mutate AND recompute the attestation digest)
======================================================================================
Refused by an INDEPENDENT binding (locked in ``test_f3_case_b_refused_by_an_independent_binding``):

    verifier_attempt_id                      -> VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT
    named_inputs -> other existing bytes     -> ATTESTATION_INVALID (named-input byte re-hash)
    named_input_digest                       -> ATTESTATION_INVALID (named-input byte re-hash)
    claimed_stream_index                     -> NAMED_BYTE_STREAM_IDENTITY_MISMATCH
    measured_stream_index                    -> NAMED_BYTE_STREAM_IDENTITY_MISMATCH
    end_ticks to a NON-member                -> ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER
    start_ticks to a NON-member              -> ENDPOINT_MEMBERSHIP_START_NOT_A_PTS_MEMBER
    time_domain -> non-admitted domain       -> ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED
    subject_assertion_refs with the subject DROPPED -> SUBJECT_NOT_COVERED
    verifier id in producing_entry_point_ids -> ATTESTATION_INVALID (+ mandatory-check axis)

NOT refused, and NOT a defect (recorded in F3.json ``case_b_matrix``): ``method``,
``configuration_digest``, ``tool_and_runtime_identity`` and ``observed_result`` are not consumed by
any Gate-3 consumer (only presence/truthiness is read), so a rehashed mutation of one is
functionally inert — the same documented residual the writer lane records in
``tests/gate3/test_receipt_attestation_digest_binding.py``.  ``observed_evidence_ref`` is not
consumed at the receipt seam at all; its binding owner is the QC seam (ADJ-3 §M3-R2), where it IS
refused.

NOT refused and a DEFECT: ``start_ticks``/``end_ticks`` to a DIFFERENT VALID PTS MEMBER (F3-F1);
``subject_assertion_refs`` APPEND (F3-F2).
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib

import pytest

from gate3 import authority
from gate3 import qc as qc_module
from gate3 import receipt as receipt_module
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.evidence import is_verifier_produced
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport, _is_evidence_ref, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    MANDATORY_VERIFIER_CHECKS,
    VERIFIER_ID,
    build_verifier_attestation_from_re_derivation,
    observation_identity_errors,
    run_verification,
)

ATTEMPT_ID = "attempt-f3-third-1"
RUN_ID = "run-f3-third-1"
IDEMPOTENCY_KEY = "f3-third-logical-run"
CANDIDATE_SHA = "a" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-f3", "version": "synthetic"}
ATTESTATION = authority.RECORD_KIND_ATTESTATION
REFINEMENT = authority.RECORD_KIND_REFINEMENT
MATCHED = authority.RECORD_KIND_MATCHED

AXIS_ABSENT = "ATTESTATION_EVIDENCE_DIGEST_ABSENT"
AXIS_MALFORMED = "ATTESTATION_EVIDENCE_DIGEST_MALFORMED"
AXIS_MISMATCH = "ATTESTATION_EVIDENCE_DIGEST_MISMATCH"
M3R1_AXES = (AXIS_ABSENT, AXIS_MALFORMED, AXIS_MISMATCH)

PASS_CHECK = {"name": "artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}
FAIL_CHECK = {"name": "artifact-readable", "result": "FAIL", "evidence_class": "MEASURED"}

#: An identity sentinel, never a ``==`` against a value that a lying subclass could intercept.
_REMOVED = object()


# --------------------------------------------------------------------------- adversarial types
class _LyingEq(str):
    """A ``str`` subclass whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = str.__hash__


class _LyingLen(str):
    """A ``str`` subclass that reports a length of 64 for any content."""

    def __len__(self):  # pragma: no cover - the lock is that this is never consulted
        return 64


class _LyingEqLen(str):
    """A ``str`` subclass whose length AND equality both lie."""

    def __len__(self):  # pragma: no cover
        return 64

    def __eq__(self, other):  # pragma: no cover
        return True

    def __ne__(self, other):  # pragma: no cover
        return False

    __hash__ = str.__hash__


class _Unserializable:
    """An object instance with no JSON representation."""

    def __repr__(self) -> str:  # pragma: no cover - presentation only
        return "<f3-unserializable>"


# --------------------------------------------------------------------------- shared helpers
def _report(attestation: dict) -> dict:
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "checks": [{"check": name, "result": "PASS"} for name in MANDATORY_VERIFIER_CHECKS],
        "attestation": attestation,
    }


def _write_container(directory, *, name, deltas=(40, 40, 40, 40), recipe=None) -> pathlib.Path:
    path = pathlib.Path(directory) / name
    path.write_bytes(build_recipe(recipe) if recipe else
                     build_mp4(media_timescale=1000, sample_deltas=deltas))
    return path


def _bound_record(container, measurement, *, request=None) -> dict:
    pts = list(measurement["pts_ticks"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(pts))
    record = refine(table, (pts[0], pts[-1]) if request is None else request,
                    attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="rev-f3-third-1",
                    source_content_digest=measurement["source_bytes_sha256"],
                    stream_index=measurement["stream_index"], container_path=str(container))
    assert is_binding_eligible(record) is True, record
    return record


@pytest.fixture
def bundle(tmp_path):
    """Honest producer evidence over two locally generated synthetic containers.

    ``alt`` is a second container with DIFFERENT bytes, used to attack the named-input byte
    binding.  The honest attestation for the primary container is the positive control every
    negative lock below is measured against.
    """
    primary = _write_container(tmp_path, name="primary.mp4")
    measurement = parse_iso_bmff_timing(primary)
    record = _bound_record(primary, measurement)
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(primary), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation

    alt = _write_container(tmp_path, name="alt.mp4", deltas=(20, 20, 20, 20))
    alt_measurement = parse_iso_bmff_timing(alt)
    assert alt_measurement["source_bytes_sha256"] != measurement["source_bytes_sha256"]

    return {"container": primary, "measurement": measurement, "record": record,
            "attestation": attestation, "digest": measurement["source_bytes_sha256"],
            "alt_container": alt, "alt_measurement": alt_measurement}


def _verify(bundle, attestation, *, stream=None, digest=None, attempt=ATTEMPT_ID):
    return verify_verifier_report(
        _report(attestation),
        subject_ref=bundle["record"]["refinement_id"],
        source_content_digest=bundle["digest"] if digest is None else digest,
        stream_index=bundle["measurement"]["stream_index"] if stream is None else stream,
        expected_verifier_attempt_id=attempt,
    )


def _qc(bundle, attestation, **overrides):
    ref = bundle["record"]["refinement_id"]
    kwargs = {"report_id": "qc-f3-1", "artifact_id": "artifact-f3-1", "qc_scope": "technical",
              "checks": [dict(PASS_CHECK)], "supporting_evidence_refs": [ref],
              "verifier_attestation": attestation,
              "support_records": {ref: bundle["record"]},
              "source_content_digest": bundle["digest"]}
    kwargs.update(overrides)
    return QCReport(**kwargs)


def _positive_control_receipt(bundle, attestation=None):
    """The guard every receipt-seam negative lock must satisfy."""
    attestation = bundle["attestation"] if attestation is None else attestation
    accepted, errors = _verify(bundle, attestation)
    assert errors == [], errors
    assert accepted is not None
    assert accepted["evidence_digest"] == authority.evidence_digest(ATTESTATION, accepted)
    return accepted


def _positive_control_qc(bundle):
    """The guard every QC-seam negative lock must satisfy."""
    report = _qc(bundle, bundle["attestation"])
    assert report.status == "PASS", (report.status, report.checks)
    return report


def _rehash(attestation: dict) -> dict:
    """Case B: recompute the declared identity so it agrees with the (mutated) projection."""
    attestation["evidence_digest"] = authority.evidence_digest(ATTESTATION, attestation)
    return attestation


def _mutate_observation(attestation: dict, mutate) -> dict:
    """Rewrite the first observation, keeping ``observed_result`` mirroring ``observations``."""
    forged = copy.deepcopy(attestation)
    observations = []
    for index, item in enumerate(forged.get("observations") or []):
        observation = dict(item)
        if index == 0:
            mutate(observation)
        observations.append(observation)
    forged["observations"] = observations
    forged["observed_result"] = [dict(o) for o in observations]
    return forged


def _has_axis(errors, axis) -> bool:
    return any(str(error).startswith(axis) for error in (errors or []))


def _case_b_refusal(attestation: dict) -> None:
    """The case-B precondition: the declaration is correct again, so the digest axis cannot fire."""
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, attestation)) is False


# ============================================================================
# 1-3 / 5. RECEIPT SEAM — the declared attestation evidence identity
# ============================================================================
@pytest.mark.parametrize("variation", ["key_deleted", "value_none"])
def test_f3_receipt_absent_declaration_axis(bundle, variation):
    """(1) absence has its own named axis, distinct from shape and from identity mismatch."""
    _positive_control_receipt(bundle)
    forged = copy.deepcopy(bundle["attestation"])
    if variation == "key_deleted":
        del forged["evidence_digest"]
    else:
        forged["evidence_digest"] = None

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_ABSENT), errors
    assert not _has_axis(errors, AXIS_MALFORMED), errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors
    assert _qc(bundle, forged).status == "BLOCKED"


@pytest.mark.parametrize("value", [7, True, [], {}, ("a",), b"a" * 64],
                         ids=["int", "bool", "list", "dict", "tuple", "bytes64"])
def test_f3_receipt_non_string_declaration_is_malformed(bundle, value):
    """(1) any non-string declaration is a shape fault, never a comparable identity."""
    _positive_control_receipt(bundle)
    forged = copy.deepcopy(bundle["attestation"])
    forged["evidence_digest"] = value

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_MALFORMED), errors
    assert not _has_axis(errors, AXIS_ABSENT), errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors
    assert _qc(bundle, forged).status == "BLOCKED"


@pytest.mark.parametrize(
    "value",
    ["a" * 63, "a" * 65, "0" * 63 + "z", "", "A" * 64, " " * 64, " " + "a" * 64,
     "a" * 32 + "B" * 32, "0" * 64],
    ids=["63_hex", "65_hex", "64_one_non_hex", "empty", "64_upper", "64_spaces",
         "whitespace_padded", "mixed_case", "valid_shape_wrong_identity"],
)
def test_f3_receipt_malformed_and_wrong_identity_declarations(bundle, value):
    """(1)(2) malformed shapes get MALFORMED; a well-shaped WRONG value gets MISMATCH."""
    honest = _positive_control_receipt(bundle)
    assert value != honest["evidence_digest"]
    forged = copy.deepcopy(bundle["attestation"])
    forged["evidence_digest"] = value

    accepted, errors = _verify(bundle, forged)
    assert accepted is None, value
    expected = AXIS_MISMATCH if value == "0" * 64 else AXIS_MALFORMED
    assert _has_axis(errors, expected), (value, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (value, errors)
    if expected == AXIS_MISMATCH:
        assert honest["evidence_digest"] in " ".join(errors), errors
    else:
        assert not _has_axis(errors, AXIS_MISMATCH), (value, errors)
    assert _qc(bundle, forged).status == "BLOCKED"


@pytest.mark.parametrize("klass", [_LyingEq, _LyingLen, _LyingEqLen],
                         ids=["lying_eq", "lying_len", "lying_eq_len"])
@pytest.mark.parametrize("content", ["correct", "zeros", "short"],
                         ids=["carries_true_hex", "carries_zero_hex", "one_char"])
def test_f3_receipt_str_subclass_declaration_is_malformed(bundle, klass, content):
    """(3) exact-type discipline: a lying ``str`` subclass is never a declared identity.

    ``_LyingEq('0'*64)`` claims equality with anything; ``_LyingLen('0')`` reports length 64 for a
    one-character string.  Both are admitted by an ``isinstance``/``len`` shape filter and both must
    be refused before any value comparison can consult a caller-supplied dunder.
    """
    honest = _positive_control_receipt(bundle)
    payload = {"correct": honest["evidence_digest"], "zeros": "0" * 64, "short": "0"}[content]
    forged = copy.deepcopy(bundle["attestation"])
    forged["evidence_digest"] = klass(payload)
    assert type(forged["evidence_digest"]) is not str

    accepted, errors = _verify(bundle, forged)
    assert accepted is None, (klass, content, errors)
    assert _has_axis(errors, AXIS_MALFORMED), (klass, content, errors)
    assert not _has_axis(errors, AXIS_MISMATCH), (klass, content, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (klass, content, errors)
    assert _qc(bundle, forged).status == "BLOCKED"


@pytest.mark.parametrize("value", [_REMOVED, None, 0, True, [], {}, "a" * 63, "a" * 65,
                                   "z" * 64, "", "A" * 64, " " * 64, " " + "a" * 64, "0" * 64],
                         ids=["absent", "none", "int", "bool", "list", "dict", "63", "65",
                              "non_hex_64", "empty", "upper_64", "spaces_64", "padded",
                              "valid_shape_wrong"])
def test_f3_qc_absent_or_forged_declaration_is_blocked(bundle, value):
    """(1)(2) the QC PASS-path gate refuses every absent/malformed/wrong declaration."""
    _positive_control_qc(bundle)
    forged = copy.deepcopy(bundle["attestation"])
    if value is _REMOVED:
        del forged["evidence_digest"]
    else:
        forged["evidence_digest"] = value
    # the forgery is otherwise a fully verifier-shaped attestation
    assert is_verifier_produced(forged) is True
    assert observation_identity_errors(forged) == []
    assert _qc(bundle, forged).status == "BLOCKED", value


@pytest.mark.parametrize("klass", [_LyingEq, _LyingLen, _LyingEqLen],
                         ids=["lying_eq", "lying_len", "lying_eq_len"])
def test_f3_qc_str_subclass_declaration_is_blocked(bundle, klass):
    """(3) QC-side exact-type discipline, including a subclass carrying the CORRECT hex."""
    honest = _positive_control_qc(bundle)
    correct = honest.verifier_attestation["evidence_digest"]
    for payload in (correct, "0" * 64, "0"):
        forged = copy.deepcopy(bundle["attestation"])
        forged["evidence_digest"] = klass(payload)
        assert is_verifier_produced(forged) is True
        assert _qc(bundle, forged).status == "BLOCKED", (klass, payload)


# ============================================================================
# 4. NON-CANONICALIZABLE EVIDENCE — both seams fail CLOSED and never raise
# ============================================================================
def _observation_field(attestation, field, value):
    return _mutate_observation(attestation, lambda o: o.__setitem__(field, value))


_UNCOMPUTABLE = [
    ("configuration_digest_nan", lambda a: dict(a, configuration_digest=float("nan")), "ValueError"),
    ("configuration_digest_pos_inf", lambda a: dict(a, configuration_digest=float("inf")),
     "ValueError"),
    ("configuration_digest_neg_inf", lambda a: dict(a, configuration_digest=float("-inf")),
     "ValueError"),
    ("method_inf", lambda a: dict(a, method=float("inf")), "ValueError"),
    ("observation_tolerance_nan",
     lambda a: _observation_field(a, "tolerance", float("nan")), "ValueError"),
    ("observed_result_bytes", lambda a: dict(a, observed_result=b"raw"), "TypeError"),
    ("observed_result_set", lambda a: dict(a, observed_result={1, 2}), "TypeError"),
    ("observed_result_object", lambda a: dict(a, observed_result=_Unserializable()), "TypeError"),
    ("tool_and_runtime_identity_set",
     lambda a: dict(a, tool_and_runtime_identity={"probe": {1, 2}}), "TypeError"),
    ("tool_and_runtime_identity_object",
     lambda a: dict(a, tool_and_runtime_identity={"probe": _Unserializable()}), "TypeError"),
]
_UNCOMPUTABLE_PARAMS = [pytest.param(mutate, exc, id=case_id)
                        for case_id, mutate, exc in _UNCOMPUTABLE]


def test_f3_uncomputable_primitive_really_raises_guard(bundle):
    """Guard for the fail-closed wrapper: the SANCTIONED primitive is not total here.

    Pinned so a future change that makes ``authority.assert_evidence_digest`` total is noticed;
    the contract lock below stays about the CONTRACT (named refusal, never a traceback).
    """
    for _case_id, mutate, exc_name in _UNCOMPUTABLE:
        forged = mutate(copy.deepcopy(bundle["attestation"]))
        assert authority._is_hex64(forged["evidence_digest"]) is True
        with pytest.raises(Exception) as caught:
            authority.assert_evidence_digest(ATTESTATION, forged)
        assert type(caught.value).__name__ == exc_name, (exc_name, caught.value)


@pytest.mark.parametrize("mutate,exc_name", _UNCOMPUTABLE_PARAMS)
def test_f3_uncomputable_evidence_value_fails_closed_at_both_seams(bundle, mutate, exc_name):
    """(4) a value the projection cannot canonicalize must refuse CLOSED, never raise.

    ``authority.canonical_json`` refuses NaN/Infinity (``ValueError``) and ``json.dumps`` cannot
    serialize ``bytes``/``set``/arbitrary objects (``TypeError``), so the declared digest has a
    genuinely UNCOMPUTABLE identity.  The receipt names the fault on the MISMATCH axis and the QC
    gate returns ``BLOCKED``; neither may propagate an exception out of a consumer.
    """
    _positive_control_receipt(bundle)
    _positive_control_qc(bundle)
    forged = mutate(copy.deepcopy(bundle["attestation"]))
    assert authority._is_hex64(forged["evidence_digest"]) is True, "shape axis must not be the cause"
    assert is_verifier_produced(forged) is True

    errors = receipt_module.attestation_evidence_digest_errors(forged)
    assert errors == [f"{AXIS_MISMATCH}:UNCOMPUTABLE:{exc_name}"], errors

    accepted, verify_errors = _verify(bundle, forged)
    assert accepted is None
    assert _has_axis(verify_errors, f"{AXIS_MISMATCH}:UNCOMPUTABLE:{exc_name}"), verify_errors
    assert not _has_axis(verify_errors, AXIS_ABSENT), verify_errors
    assert not _has_axis(verify_errors, AXIS_MALFORMED), verify_errors

    status = _qc(bundle, forged).status  # must not raise
    assert status == "BLOCKED", status


# ============================================================================
# 5. CASE A — mutate WITHOUT rehashing: the digest axis reports the drift
# ============================================================================
_CASE_A = {
    "observation_end_ticks": lambda a: _mutate_observation(a, lambda o: o.__setitem__("end_ticks", 12345)),
    "observation_measured_stream_index": lambda a: _mutate_observation(
        a, lambda o: o.__setitem__("measured_stream_index", o["measured_stream_index"] + 1)),
    "observation_observed_evidence_ref": lambda a: _mutate_observation(
        a, lambda o: o.__setitem__("observed_evidence_ref", "f" * 64)),
    "method": lambda a: dict(a, method="forged-method-after-persistence"),
    "configuration_digest": lambda a: dict(a, configuration_digest="forged-configuration-digest"),
    "tool_and_runtime_identity": lambda a: dict(
        a, tool_and_runtime_identity={"verifier": "forged-tool-identity"}),
    "observed_result": lambda a: dict(a, observed_result="forged-observed-result"),
    "subject_assertion_refs": lambda a: dict(
        a, subject_assertion_refs=list(a["subject_assertion_refs"]) + ["forged-subject-ref"]),
}


@pytest.mark.parametrize("label", sorted(_CASE_A))
def test_f3_case_a_mutation_without_rehash_is_refused_by_the_digest_axis(bundle, label):
    """(5) post-persistence drift: mutation and declaration disagree, so the digest axis fires.

    Every other axis that also fires is reported in the assertion message; the digest axis must be
    present in all cases, including for the projection-only fields that have no other binding
    (``method``/``configuration_digest``/``tool_and_runtime_identity``/``observed_result``).
    """
    declared = _positive_control_receipt(bundle)["evidence_digest"]
    forged = _CASE_A[label](copy.deepcopy(bundle["attestation"]))
    assert forged["evidence_digest"] == declared, "case A must NOT rehash"

    accepted, errors = _verify(bundle, forged)
    assert accepted is None, (label, errors)
    assert _has_axis(errors, AXIS_MISMATCH), (label, errors)
    # recorded, not locked: every OTHER axis that also fires is named in the failure message above
    co_firing = sorted({e.split(":")[0] for e in errors if not e.startswith(AXIS_MISMATCH)})
    assert _qc(bundle, forged).status == "BLOCKED", (label, errors, co_firing)


# ============================================================================
# 6. CASE B — mutate AND rehash: only an INDEPENDENT binding can refuse
# ============================================================================
def _cb_subject_refs_replaced(bundle, a):
    return _rehash(dict(a, subject_assertion_refs=["forged-other-subject"]))


def _cb_verifier_attempt_id(bundle, a):
    return _rehash(dict(a, verifier_attempt_id="forged-attempt-after-persistence"))


def _cb_named_inputs_other_bytes(bundle, a):
    return _rehash(dict(a, named_inputs=[str(bundle["alt_container"])]))


def _cb_named_input_digest(bundle, a):
    return _rehash(dict(a, named_input_digest="0" * 64))


def _cb_claimed_stream_index(bundle, a):
    return _rehash(_mutate_observation(a, lambda o: o.__setitem__("claimed_stream_index", 1)))


def _cb_measured_stream_index(bundle, a):
    return _rehash(_mutate_observation(a, lambda o: o.__setitem__("measured_stream_index", 1)))


def _cb_end_ticks_non_member(bundle, a):
    return _rehash(_mutate_observation(a, lambda o: o.__setitem__("end_ticks", 12345)))


def _cb_start_ticks_non_member(bundle, a):
    return _rehash(_mutate_observation(a, lambda o: o.__setitem__("start_ticks", 7)))


def _cb_time_domain_non_admitted(bundle, a):
    return _rehash(_mutate_observation(
        a, lambda o: o.__setitem__("time_domain", "rendered_output")))


def _cb_verifier_in_producing_ids(bundle, a):
    return _rehash(dict(a, producing_entry_point_ids=list(a["producing_entry_point_ids"])
                        + [VERIFIER_ID]))


_CASE_B_REFUSED = [
    ("subject_assertion_refs_replaced", _cb_subject_refs_replaced, ("SUBJECT_NOT_COVERED",)),
    ("verifier_attempt_id", _cb_verifier_attempt_id,
     ("VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT",)),
    ("named_inputs_other_bytes", _cb_named_inputs_other_bytes, ("ATTESTATION_INVALID",)),
    ("named_input_digest", _cb_named_input_digest, ("ATTESTATION_INVALID",)),
    ("claimed_stream_index", _cb_claimed_stream_index,
     ("NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index",)),
    ("measured_stream_index", _cb_measured_stream_index,
     ("NAMED_BYTE_STREAM_IDENTITY_MISMATCH:measured_stream_index",)),
    ("end_ticks_non_member", _cb_end_ticks_non_member,
     ("ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER",)),
    ("start_ticks_non_member", _cb_start_ticks_non_member,
     ("ENDPOINT_MEMBERSHIP_START_NOT_A_PTS_MEMBER",)),
    ("time_domain_non_admitted", _cb_time_domain_non_admitted,
     ("ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED",)),
    ("verifier_in_producing_ids", _cb_verifier_in_producing_ids, ("ATTESTATION_INVALID",)),
]


@pytest.mark.parametrize("label,mutate,expected_axes", _CASE_B_REFUSED,
                         ids=[case[0] for case in _CASE_B_REFUSED])
def test_f3_case_b_refused_by_an_independent_binding(bundle, label, mutate, expected_axes):
    """(6) a self-rehashed forgery is still refused, and the DIGEST axis is not the one refusing.

    This is the decisive §5 measurement: the declared self-hash is correct by construction, so the
    refusal must come from a named binding that lives outside the mutated projection.
    """
    _positive_control_receipt(bundle)
    _positive_control_qc(bundle)
    forged = mutate(bundle, copy.deepcopy(bundle["attestation"]))
    _case_b_refusal(forged)

    accepted, errors = _verify(bundle, forged)
    assert accepted is None, (label, errors)
    assert not _has_axis(errors, AXIS_MISMATCH), (label, errors)
    assert not _has_axis(errors, AXIS_MALFORMED), (label, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (label, errors)
    for axis in expected_axes:
        assert _has_axis(errors, axis), (label, axis, errors)


# ============================================================================
# 7. verifier/producer disjointness survives a rehash
# ============================================================================
def test_f3_rehashed_non_disjoint_producers_is_refused(bundle):
    """(7) declaring the verifier as one of its own producers is refused at both seams."""
    _positive_control_receipt(bundle)
    _positive_control_qc(bundle)
    forged = _rehash(dict(bundle["attestation"],
                          producing_entry_point_ids=list(
                              bundle["attestation"]["producing_entry_point_ids"]) + [VERIFIER_ID]))
    _case_b_refusal(forged)
    assert is_verifier_produced(forged) is False

    accepted, errors = _verify(bundle, forged)
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors, errors
    assert any("NOT_DISJOINT_FROM_PRODUCING_ENTRY_POINTS" in e for e in errors), errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors
    assert _qc(bundle, forged).status == "BLOCKED"


# ============================================================================
# 8-13. QC SUPPORT IDENTITY
# ============================================================================
def _arbitrary_ref() -> str:
    return hashlib.sha256(b"f3-reference-never-recomputed-from-any-record").hexdigest()


def test_f3_qc_arbitrary_observed_evidence_ref_is_blocked(bundle):
    """(8) a well-shaped reference that is not the consumed support identity is not provenance."""
    _positive_control_qc(bundle)
    record = bundle["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    arbitrary = _arbitrary_ref()
    assert arbitrary != identity

    forged = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.__setitem__("observed_evidence_ref", arbitrary)))
    _case_b_refusal(forged)
    assert is_verifier_produced(forged) is True
    assert observation_identity_errors(forged) == []

    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bundle["digest"]) is None, (
        f"declared={arbitrary!r} recomputed={identity!r}")
    assert _qc(bundle, forged).status == "BLOCKED"


_MALFORMED_REFS = [
    pytest.param(_REMOVED, id="absent_key"),
    pytest.param(None, id="none"),
    pytest.param("0" * 63, id="short_63"),
    pytest.param("0" * 65, id="long_65"),
    pytest.param("z" * 64, id="non_hex_64"),
    pytest.param("A" * 64, id="uppercase_64"),
    pytest.param(" " * 64, id="spaces_64"),
    pytest.param(0, id="int"),
    pytest.param([], id="list"),
    pytest.param(True, id="bool"),
    pytest.param(_LyingEq("0" * 64), id="lying_eq_subclass"),
    pytest.param(_LyingLen("0"), id="lying_len_subclass"),
    pytest.param(_LyingEqLen("0" * 64), id="lying_eq_len_subclass"),
]


@pytest.mark.parametrize("value", _MALFORMED_REFS)
def test_f3_qc_malformed_or_absent_observed_evidence_ref_is_blocked(bundle, value):
    """(9) missing / malformed / non-string / lying-subclass references all fail closed.

    The forgery is rehashed, so the M3-R1 declaration gate cannot be the refusing axis; the
    function-level assertion names the M3-R2 shape/equality binding as the one that fires.
    """
    _positive_control_qc(bundle)
    record = bundle["record"]

    def _mutate(o):
        if value is _REMOVED:
            o.pop("observed_evidence_ref", None)
        else:
            o["observed_evidence_ref"] = value

    forged = _rehash(_mutate_observation(bundle["attestation"], _mutate))
    _case_b_refusal(forged)
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bundle["digest"]) is None, value
    assert _qc(bundle, forged).status == "BLOCKED", value


def test_f3_qc_exact_recomputed_identity_passes_for_refinement(bundle):
    """(10) POSITIVE CONTROL: the equality (not merely the shape) is satisfiable."""
    record = bundle["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    assert bundle["attestation"]["observations"][0]["observed_evidence_ref"] == identity
    assert may_consume_for_binding_origin(
        record, bundle["attestation"], source_content_digest=bundle["digest"]) == identity
    _positive_control_qc(bundle)

    # Pinning the reference explicitly and REMOVING the record's own declared digest leaves the
    # recomputation as the only source of identity, and still PASSes.
    undeclared = {k: v for k, v in record.items() if k != "evidence_digest"}
    assert "evidence_digest" not in undeclared
    pinned = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.__setitem__("observed_evidence_ref", identity)))
    report = _qc(bundle, pinned, support_records={record["refinement_id"]: undeclared})
    assert report.status == "PASS", report.status


def _matched_record(measurement: dict) -> dict:
    """A MATCHED support record whose match itself is attributable (Spec §10)."""
    mapping_digest = "c" * 64
    return {
        "refinement_id": "ref-f3-matched-1",
        "evidence_class": "MATCHED",
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "source_content_digest": measurement["source_bytes_sha256"],
        "stream_index": measurement["stream_index"],
        "match_relation_ref": "match:rel-f3-1",
        "mapping_artifact_ref": "mapping:f3-1",
        "mapping_evidence_digest": mapping_digest,
        "subjects": ["subject-f3-a", "subject-f3-b"],
        "relation": "same-source-interval",
        "coordinate_space_key": "source_pts",
        "subject_origins": [
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:f3-a"},
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:f3-b"},
        ],
        "origin": {"kind": authority.ORIGIN_MATCH_RELATION, "ref": "match:rel-f3-1"},
        "_origin_resolver": {
            (authority.ORIGIN_NAMED_BYTES, "named:f3-a"): "d" * 64,
            (authority.ORIGIN_NAMED_BYTES, "named:f3-b"): "e" * 64,
            (authority.ORIGIN_MATCH_RELATION, "match:rel-f3-1"): "f" * 64,
        },
        "_admitted_mapping_digests": {mapping_digest},
    }


def _retarget_matched(bundle, record, ref):
    forged = _mutate_observation(bundle["attestation"], lambda o: (
        o.__setitem__("refinement_id", record["refinement_id"]),
        o.__setitem__("observed_evidence_ref", ref)))
    forged["subject_assertion_refs"] = [record["refinement_id"]]
    return _rehash(forged)


def test_f3_qc_matched_exact_identity_passes_and_arbitrary_is_blocked(bundle):
    """(8)(10) kind-specific equality on the MATCHED branch, with its positive control."""
    _positive_control_qc(bundle)
    record = _matched_record(bundle["measurement"])
    identity = authority.evidence_digest(MATCHED, record)
    refinement_identity = authority.evidence_digest(REFINEMENT, record)
    assert identity != refinement_identity, "the projections must diverge for this lock"

    exact = _retarget_matched(bundle, record, identity)
    _case_b_refusal(exact)
    assert may_consume_for_binding_origin(
        record, exact, source_content_digest=bundle["digest"]) == identity
    assert _qc(bundle, exact, supporting_evidence_refs=[record["refinement_id"]],
               support_records={record["refinement_id"]: record}).status == "PASS"

    arbitrary = _arbitrary_ref()
    forged = _retarget_matched(bundle, record, arbitrary)
    _case_b_refusal(forged)
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bundle["digest"]) is None, (
        f"declared={arbitrary!r} recomputed={identity!r}")
    assert _qc(bundle, forged, supporting_evidence_refs=[record["refinement_id"]],
               support_records={record["refinement_id"]: record}).status == "BLOCKED"

    # (13) kind-specific: the REFINEMENT-kind identity is NOT accepted for a MATCHED record.
    assert "evidence_digest" not in record
    wrong_kind = _retarget_matched(bundle, record, refinement_identity)
    _case_b_refusal(wrong_kind)
    assert may_consume_for_binding_origin(
        record, wrong_kind, source_content_digest=bundle["digest"]) is None, (
        f"declared={refinement_identity!r} recomputed={identity!r}")
    assert _qc(bundle, wrong_kind, supporting_evidence_refs=[record["refinement_id"]],
               support_records={record["refinement_id"]: record}).status == "BLOCKED"


def test_f3_qc_duplicate_evidence_two_refs_is_blocked(bundle):
    """(11) ADJ-1 laundering: two reference aliases over ONE recomputed identity stay refused."""
    _positive_control_qc(bundle)
    record = bundle["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    assert bundle["attestation"]["observations"][0]["observed_evidence_ref"] == identity
    alias = "ref-f3-adj1-alias"

    assert _qc(bundle, bundle["attestation"], supporting_evidence_refs=[alias],
               support_records={alias: record}).status == "PASS"
    blocked = _qc(bundle, bundle["attestation"],
                  supporting_evidence_refs=[record["refinement_id"], alias],
                  support_records={record["refinement_id"]: record, alias: record})
    assert blocked.status == "BLOCKED"


def test_f3_qc_duplicate_evidence_two_subjects_one_identity_is_blocked(bundle):
    """(11) the per-evidence coverage set is not a per-subject set: two SUBJECTS over one evidence
    identity (records differing only in a non-projected ``refinement_id``) stay refused, while
    either subject alone is admissible."""
    _positive_control_qc(bundle)
    record = bundle["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    alias_record = copy.deepcopy(record)
    alias_record["refinement_id"] = "ref-f3-alias-subject"
    assert authority.evidence_digest(REFINEMENT, alias_record) == identity

    alias_observation = dict(bundle["attestation"]["observations"][0])
    alias_observation["refinement_id"] = alias_record["refinement_id"]
    both = _rehash(dict(bundle["attestation"],
                        subject_assertion_refs=[record["refinement_id"],
                                                alias_record["refinement_id"]],
                        observations=[dict(bundle["attestation"]["observations"][0]),
                                      alias_observation],
                        observed_result=[dict(bundle["attestation"]["observations"][0]),
                                         dict(alias_observation)]))
    _case_b_refusal(both)

    # either subject alone is an admissible single-subject report ...
    assert _qc(bundle, both, supporting_evidence_refs=[alias_record["refinement_id"]],
               support_records={alias_record["refinement_id"]: alias_record}).status == "PASS"
    # ... but the shared evidence identity may be consumed exactly once.
    assert _qc(bundle, both,
               supporting_evidence_refs=[record["refinement_id"], alias_record["refinement_id"]],
               support_records={record["refinement_id"]: record,
                                alias_record["refinement_id"]: alias_record}).status == "BLOCKED"


def test_f3_qc_contradicted_declared_support_digest_is_blocked(bundle):
    """(12) the record's own declared evidence digest remains a CHECK on the recomputation."""
    _positive_control_qc(bundle)
    record = bundle["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    contradicted = {**record, "evidence_digest": "0" * 64}
    assert identity != contradicted["evidence_digest"]

    assert may_consume_for_binding_origin(
        contradicted, bundle["attestation"], source_content_digest=bundle["digest"]) is None
    assert _qc(bundle, bundle["attestation"],
               support_records={record["refinement_id"]: contradicted}).status == "BLOCKED"
    agreeing = {**record, "evidence_digest": identity}
    assert _qc(bundle, bundle["attestation"],
               support_records={record["refinement_id"]: agreeing}).status == "PASS"


# ============================================================================
# 14. the M3-R1 gate is reachable ONLY on the PASS path, in the documented order
# ============================================================================
def test_f3_qc_gate_is_reachable_only_on_the_pass_path(bundle):
    """(14) DRAFT / REVISE / editorial BLOCKED are decided BEFORE the digest gate."""
    _positive_control_qc(bundle)
    stripped = {k: v for k, v in bundle["attestation"].items() if k != "evidence_digest"}

    # on the PASS path the gate IS reachable and refuses
    assert _qc(bundle, stripped).status == "BLOCKED"
    # DRAFT (no checks) is decided earlier
    assert _qc(bundle, stripped, checks=[]).status == "DRAFT"
    assert _qc(bundle, bundle["attestation"], checks=[]).status == "DRAFT"
    # a FAIL check is REVISE, never promoted to BLOCKED by the digest gate
    assert _qc(bundle, stripped, checks=[dict(FAIL_CHECK)]).status == "REVISE"
    assert _qc(bundle, bundle["attestation"], checks=[dict(FAIL_CHECK)]).status == "REVISE"
    # editorial scope is decided first
    assert _qc(bundle, stripped, qc_scope="editorial").status == "BLOCKED"
    assert _qc(bundle, bundle["attestation"], qc_scope="editorial",
               checks=[dict(FAIL_CHECK)]).status == "BLOCKED"
    assert _qc(bundle, stripped, checks=[dict(FAIL_CHECK)]).to_record()["edit_qc_status"] == "REVISE"


# ============================================================================
# 15. REGRESSION — M-R1 stream forgeries and M-R2 endpoint forgeries
# ============================================================================
def test_f3_regression_mr1_stream_forgery_is_still_refused(tmp_path):
    """(15) the sole timing-bearing video trak is ordinal 1; a rehashed stream-0 forgery with ALL
    caller-authored scalars agreeing with it is still refused by the measured named bytes."""
    container = _write_container(tmp_path, name="audio_then_video.mp4",
                                 recipe="audio_then_video")
    measurement = parse_iso_bmff_timing(container)
    assert measurement["stream_index"] == 1
    record = _bound_record(container, measurement)
    bundle = {"container": container, "measurement": measurement, "record": record,
              "digest": measurement["source_bytes_sha256"]}
    honest = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID)
    honest_accepted, honest_errors = _verify(bundle, honest, stream=1)
    assert honest_errors == [], honest_errors
    assert honest_accepted is not None

    forged = _rehash(_mutate_observation(honest, lambda o: (
        o.__setitem__("claimed_stream_index", 0), o.__setitem__("measured_stream_index", 0))))
    _case_b_refusal(forged)
    accepted, errors = _verify(bundle, forged, stream=0)
    assert accepted is None, errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors
    assert "NAMED_BYTE_STREAM_IDENTITY_MISMATCH:claimed_stream_index" in " ".join(errors), errors
    assert "NAMED_BYTE_STREAM_IDENTITY_MISMATCH:measured_stream_index" in " ".join(errors), errors


@pytest.mark.parametrize("forged_value", [True, 1.0, "0", 0.0, False],
                         ids=["true", "float", "str", "float0", "false"])
def test_f3_regression_mr1_coercible_stream_identity_is_refused(bundle, forged_value):
    """(15) a bool/float/string stream identity is never the stream the named bytes carry."""
    _positive_control_receipt(bundle)
    forged = _mutate_observation(bundle["attestation"], lambda o: (
        o.__setitem__("claimed_stream_index", forged_value),
        o.__setitem__("measured_stream_index", forged_value)))
    accepted, errors = _verify(bundle, forged)
    assert accepted is None, errors
    assert "NAMED_BYTE_STREAM_IDENTITY_MISMATCH" in " ".join(errors), errors


def test_f3_regression_mr2_endpoint_forgeries_are_still_refused(bundle):
    """(15) named-bytes PTS membership is rederived, never trusted from the summary boolean."""
    _positive_control_receipt(bundle)
    pts = list(bundle["measurement"]["pts_ticks"])
    assert 12345 not in pts and 7 not in pts

    for label, mutate, axis in (
            ("end_non_member", lambda o: o.__setitem__("end_ticks", 12345),
             "ENDPOINT_MEMBERSHIP_END_NOT_A_PTS_MEMBER"),
            ("start_non_member", lambda o: o.__setitem__("start_ticks", 7),
             "ENDPOINT_MEMBERSHIP_START_NOT_A_PTS_MEMBER"),
            ("domain_not_admitted", lambda o: o.__setitem__("time_domain", "rendered_output"),
             "ENDPOINT_MEMBERSHIP_DOMAIN_NOT_ADMITTED")):
        # case A: no rehash, so the digest axis co-reports with the endpoint axis
        case_a = _mutate_observation(bundle["attestation"], mutate)
        assert case_a["observations"][0]["endpoints_are_pts_members"] is True
        accepted, errors = _verify(bundle, case_a)
        assert accepted is None and _has_axis(errors, axis), (label, errors)
        # case B: rehashed, so ONLY the endpoint axis can refuse
        case_b = _rehash(_mutate_observation(bundle["attestation"], mutate))
        _case_b_refusal(case_b)
        accepted_b, errors_b = _verify(bundle, case_b)
        assert accepted_b is None and _has_axis(errors_b, axis), (label, errors_b)
        assert not _has_axis(errors_b, AXIS_MISMATCH), (label, errors_b)


def test_f3_honest_producer_is_accepted_at_both_seams(bundle, tmp_path, monkeypatch):
    """POSITIVE CONTROL for the whole module: producer output plus a claimable receipt."""
    accepted = _positive_control_receipt(bundle)
    assert authority.assert_evidence_digest(ATTESTATION, accepted) == accepted["evidence_digest"]
    _positive_control_qc(bundle)

    report = run_verification(evidence_dir=str(tmp_path / "evidence"),
                              subjects=[bundle["record"]],
                              container_path=str(bundle["container"]), attempt_id=ATTEMPT_ID)
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE"
    assert authority.is_refusal(
        authority.assert_evidence_digest(ATTESTATION, attestation)) is False
    assert observation_identity_errors(attestation) == []
    assert _qc(bundle, attestation).status == "PASS"

    receipt = _full_receipt(tmp_path / "receipt", monkeypatch, bundle=bundle,
                            attestation=attestation)
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert not any(_has_axis(receipt["evidence_errors"], axis) for axis in M3R1_AXES)


def test_f3_receipt_refuses_a_missing_declaration_end_to_end(bundle, tmp_path, monkeypatch):
    """(1) the SAME complete scaffold is blocked when only the persisted declaration is absent."""
    deleted = copy.deepcopy(bundle["attestation"])
    del deleted["evidence_digest"]
    receipt = _full_receipt(tmp_path / "absent", monkeypatch, bundle=bundle, attestation=deleted)
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert _has_axis(receipt["evidence_errors"], AXIS_ABSENT), receipt["evidence_errors"]


# ============================================================================
# 16. TEST EFFICACY — three (four) locks are proven load-bearing by disabling the check
# ============================================================================
def test_f3_efficacy_receipt_digest_check_is_load_bearing(bundle, monkeypatch):
    """EFFICACY 1 / method: replace ``receipt.attestation_evidence_digest_errors`` with ``[]``.

    With the check disabled, an attestation whose declared identity is ABSENT is accepted again
    (``accepted is not None``); with the real check it is refused on its own axis.  That is the
    proof the appended axis, not some other gate, is what closes the drift seam.
    """
    deleted = copy.deepcopy(bundle["attestation"])
    del deleted["evidence_digest"]

    accepted, errors = _verify(bundle, deleted)
    assert accepted is None and _has_axis(errors, AXIS_ABSENT), errors

    monkeypatch.setattr(receipt_module, "attestation_evidence_digest_errors", lambda att: [])
    patched_accepted, patched_errors = _verify(bundle, deleted)
    assert patched_errors == [], patched_errors
    assert patched_accepted is not None


def test_f3_efficacy_qc_digest_gate_is_load_bearing(bundle, monkeypatch):
    """EFFICACY 2 / method: make ``authority.assert_evidence_digest`` a total accepting stub.

    With the recomputation neutralized, a missing declaration reaches ``PASS``; with the real
    primitive it is ``BLOCKED``.
    """
    deleted = copy.deepcopy(bundle["attestation"])
    del deleted["evidence_digest"]
    assert _qc(bundle, deleted).status == "BLOCKED"

    monkeypatch.setattr(authority, "assert_evidence_digest", lambda kind, record: "0" * 64)
    assert _qc(bundle, deleted).status == "PASS"


def test_f3_efficacy_qc_evidence_ref_exact_type_is_load_bearing(bundle, monkeypatch):
    """EFFICACY 3 / method: revert ``qc._is_evidence_ref`` to the pre-repair shape-only predicate
    (``isinstance(value, str) and len(value) == 64``).

    A ``str`` SUBCLASS whose ``__ne__`` lies then rides past the M3-R2 equality carrying a reference
    that is NOT the recomputed identity, and the report reaches ``PASS``; with the exact-type
    discipline in place it is ``BLOCKED``.
    """
    arbitrary = _arbitrary_ref()
    identity = authority.evidence_digest(REFINEMENT, bundle["record"])
    assert arbitrary != identity
    forged = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.__setitem__("observed_evidence_ref", _LyingEq(arbitrary))))
    assert _is_evidence_ref(forged["observations"][0]["observed_evidence_ref"]) is False
    assert _qc(bundle, forged).status == "BLOCKED"

    monkeypatch.setattr(
        qc_module, "_is_evidence_ref",
        lambda value: isinstance(value, str) and len(value) == 64)
    # NOTE: read the patched attribute through the MODULE (the module-level import above is bound
    # to the original function object and is deliberately not rebound by monkeypatch).
    assert qc_module._is_evidence_ref(
        forged["observations"][0]["observed_evidence_ref"]) is True
    assert _qc(bundle, forged).status == "PASS", (
        "with the exact-type check disabled the lying subclass must be admitted -- if this fails the "
        "lock is not load-bearing")


def test_f3_efficacy_qc_ref_equality_recomputation_is_load_bearing(bundle, monkeypatch):
    """EFFICACY 4 / method: make the support-identity recomputation depend on the DECLARATION.

    ``may_consume_for_binding_origin`` requires the declared reference to equal an INDEPENDENT
    recomputation.  Scoping ``authority.evidence_digest`` so that it returns the declared reference
    for the consumed REFINEMENT record (and delegating to the real function for everything else)
    removes exactly that independence: the arbitrary reference is then admitted and the report
    reaches ``PASS``; unpatched it is ``BLOCKED``.
    """
    record = {k: v for k, v in bundle["record"].items() if k != "evidence_digest"}
    assert "evidence_digest" not in record
    arbitrary = _arbitrary_ref()
    forged = _rehash(_mutate_observation(
        bundle["attestation"], lambda o: o.__setitem__("observed_evidence_ref", arbitrary)))
    report_kwargs = {"support_records": {record["refinement_id"]: record}}

    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bundle["digest"]) is None
    assert _qc(bundle, forged, **report_kwargs).status == "BLOCKED"

    real_evidence_digest = authority.evidence_digest

    def dependent(kind, value):
        if kind == authority.RECORD_KIND_REFINEMENT and value is record:
            return arbitrary
        return real_evidence_digest(kind, value)

    monkeypatch.setattr(authority, "evidence_digest", dependent)
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bundle["digest"]) == arbitrary
    assert _qc(bundle, forged, **report_kwargs).status == "PASS", (
        "with the independent recomputation disabled the arbitrary reference must be admitted -- "
        "if this fails the lock is not load-bearing")


# --------------------------------------------------------------------------- full receipt scaffold
def _full_receipt(tmp_path, monkeypatch, *, bundle, attestation, authoritative_subject_record=None):
    """A COMPLETE otherwise-honest receipt whose only variable is the persisted verifier report.

    The scaffold is a synthetic repository root (so the FR-08 inventory and FR-07 module-execution
    cross-checks resolve deterministically) plus the real synthetic ISO-BMFF bytes and the real
    discriminating-VFR report producer.  Nothing is hand-attested.

    ``authoritative_subject_record`` is the Root-M A-prime (M3-OPEN-2) receipt input.  It defaults
    to the fixture's OWN real ``gate3.refinement.refine`` record -- the exact record ``subject_ref``
    is already taken from -- so every call stays bound to real producer authority rather than to a
    fabricated dictionary.
    """
    authoritative_subject_record = (bundle["record"] if authoritative_subject_record is None
                                    else authoritative_subject_record)
    root = pathlib.Path(tmp_path) / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(root)
    (root / "tests/gate3/test_f3_synthetic.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/f3_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/f3_schema.json").write_text("{}\n")
    (root / "scripts/f3-run.sh").write_text("#!/bin/sh\n")

    evidence = root / "evidence"
    axis = evidence / "axis"
    axis.mkdir(parents=True, exist_ok=True)
    (evidence / "verification-report.json").write_text(json.dumps(_report(attestation), sort_keys=True))
    (evidence / "container-measurement.json").write_text(
        json.dumps(measurement_record(bundle["measurement"]), sort_keys=True))
    (evidence / "lease-evidence.json").write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5, "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None, "owner_pid": os.getpid(), "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID, "suite_completed": True}, sort_keys=True))

    vfr = root / "fixture-vfr.mp4"
    vfr.write_bytes(build_recipe("vfr_nonuniform"))
    control = axis / pathlib.Path(bundle["container"]).name
    control.write_bytes(pathlib.Path(bundle["container"]).read_bytes())
    fixture = axis / vfr.name
    fixture.write_bytes(vfr.read_bytes())
    discriminating = build_discriminating_report(
        control_path=str(control), fixture_path=str(fixture), verifier_attempt_id=ATTEMPT_ID)
    assert discriminating["discriminating_vfr_verified"] is True, discriminating
    (evidence / "discriminating-vfr-report.json").write_text(
        json.dumps(discriminating, sort_keys=True))

    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[dict(module="test_f3_synthetic", phase="A", executed=True, returncode=0,
                      outcome="PASS", stdout="", stderr="")])
    totals = runmanifest.derive_module_totals(collection)
    collection_path = evidence / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-f3-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(evidence / "lease-evidence.json"))
    manifest_path = evidence / "run-manifest.json"
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return build_receipt(
        candidate_sha=CANDIDATE_SHA,
        suite_command="pytest tests/gate3 -q (F3 third-continuation falsification)",
        passed=totals["modules_passed"],
        verifier_report_path=str(evidence / "verification-report.json"),
        container_measurement_path=str(evidence / "container-measurement.json"),
        resource_evidence_path=str(evidence / "lease-evidence.json"),
        subject_ref=bundle["record"]["refinement_id"],
        expected_verifier_attempt_id=ATTEMPT_ID,
        discriminating_report_path=str(evidence / "discriminating-vfr-report.json"),
        control_container_path=str(control), fixture_container_path=str(fixture),
        run_manifest_path=str(manifest_path), module_execution_path=str(collection_path),
        out_dir=str(root / "out"),
        authoritative_subject_record=authoritative_subject_record)
