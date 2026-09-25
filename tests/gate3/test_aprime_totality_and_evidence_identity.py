"""Root-M FINAL A-prime continuation -- REPAIR lane ``W3-aprime-repair``.

Two bounded, parent-adjudicated findings from the fresh falsification cycle
(``lanes/TF1.json`` TF1-F1 / TF1-F2, corroborated by ``lanes/TF3.json`` F-TF3-01):

**FINDING 1 (TF1-F1 / F-TF3-01) -- the A-prime binding surfaces must be TOTAL.**
The owner-approved continuation prompt section 8 requires the authoritative observation binding to
*not raise* on malformed adversarial input ("Any refusal returns ``None``.  Malformed adversarial
inputs must not raise."), and the primitive's own docstring states the same contract.  Measured on
the unmodified integrated head: ``gate3.evidence.authoritative_observation_binding`` and
``gate3.evidence.observed_support_origin`` (hence the thin QC wrapper
``gate3.qc.may_consume_for_binding_origin``) propagate an arbitrary traceback when the ``record`` or
the ``attestation`` is a ``dict`` SUBCLASS whose ``.get`` raises.  ``build_receipt`` already
contained that through ``receipt._subject_authority_diagnosis``'s defensive ``try``; the SINGLE
shared implementation ``gate3.evidence._observation_binding_identity`` must be total so both public
entry points inherit totality.

**FINDING 2 (TF1-F2) -- the RECEIPT authority proof must enforce the declared refinement evidence
identity.**  Owner-approved design section 10 requires the authoritative subject record to
independently pass ``authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, record)``
("must not refuse").  Measured: a record with a MISSING / ``None`` / malformed declared
``evidence_digest`` was admitted as subject authority and reached ``m3_would_be_claimable=True``,
while the sanctioned front door refused it.  The honest producer ALWAYS declares it
(``src/gate3/refinement.py`` ``record["evidence_digest"]=authority.evidence_digest(...)``), so
requiring presence breaks no honest path.

**HARD SCOPE CONSTRAINT (does not regress).**  The new presence requirement is the RECEIPT AUTHORITY
proof ONLY.  ``gate3.evidence.authoritative_observation_binding``, ``observed_support_origin``,
``gate3.qc.may_consume_for_binding_origin`` and ``QCReport.status`` must keep tolerating an ABSENT
declared digest on a support/consumed record: for those seams a self-declared digest is a CHECK when
present, never a required assertion (the accepted M3-R2 semantics and the MATCHED residual lock).

The honest fixture is the parent-ratified full-receipt scaffold already committed by the read-only
TF-1 lane (``tests/gate3/test_aprime_subject_identity_falsification.py``), IMPORTED -- never edited.
Every honest shape is produced by the real in-repo producers; no evidence identity is hand-authored.
This module writes nothing outside ``tmp_path`` and touches no protected media, provider, model or
network path.
"""
from __future__ import annotations

import copy
import pathlib
import sys

import pytest

from gate3 import authority
from gate3.evidence import (authoritative_observation_binding, interval_identity_matches,
                            is_evidence_ref, observed_support_origin)
from gate3.qc import may_consume_for_binding_origin
from gate3.receipt import SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID

_TESTS_DIR = pathlib.Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:  # pytest's prepend import mode usually does this already
    sys.path.insert(0, str(_TESTS_DIR))

from test_aprime_subject_identity_falsification import (  # noqa: E402
    REFINEMENT, _LyingStr, _authority_errors, _errors, _positive_control_receipt, _qc,
    _with_authority, ap)

#: The frozen per-cause axis the receipt authority proof must name for a declared refinement
#: evidence identity that is absent / malformed / not an exact 64-lowercase-hex ``str`` / wrong.
AXIS_EVIDENCE_IDENTITY_INVALID = SUBJECT_AUTHORITY_EVIDENCE_IDENTITY_INVALID
_LOWER_HEX = frozenset("0123456789abcdef")


# ============================================================================================
# Adversarial protocol objects (FINDING 1).  Each one is a ``dict`` SUBCLASS (so ``isinstance``
# admits it) or a plain object whose dunder protocol raises; none is a legal identity.
# ============================================================================================
class _RaisingGetDict(dict):
    """A ``dict`` SUBCLASS whose own ``.get`` raises (TF1-F1's exact reproducer)."""

    def get(self, *_args, **_kwargs):
        raise RuntimeError("w3: raising dict.get")


class _RaisingGetitemDict(dict):
    """A ``dict`` SUBCLASS whose ``__getitem__`` raises (reached by the evidence projection)."""

    def __getitem__(self, _key):
        raise RuntimeError("w3: raising dict.__getitem__")


class _RaisingContainsDict(dict):
    """A ``dict`` SUBCLASS whose ``__contains__`` raises (reached by the projection's ``_pick``)."""

    def __contains__(self, _key):
        raise RuntimeError("w3: raising dict.__contains__")


class _RaisingEqLenDict(dict):
    """A ``dict`` SUBCLASS whose ``__eq__``/``__ne__``/``__len__`` raise."""

    def __eq__(self, _other):
        raise RuntimeError("w3: raising dict.__eq__")

    def __ne__(self, _other):
        raise RuntimeError("w3: raising dict.__ne__")

    def __len__(self):
        raise RuntimeError("w3: raising dict.__len__")

    __hash__ = dict.__hash__


class _RaisingEqLen:
    """A non-mapping object whose ``__eq__``/``__ne__``/``__len__`` raise."""

    def __eq__(self, _other):
        raise RuntimeError("w3: raising __eq__")

    def __ne__(self, _other):
        raise RuntimeError("w3: raising __ne__")

    def __len__(self):
        raise RuntimeError("w3: raising __len__")

    __hash__ = object.__hash__


class _RaisingLenStr(str):
    """A ``str`` SUBCLASS wrapping a legal digest whose ``__len__`` raises."""

    def __len__(self):
        raise RuntimeError("w3: raising str.__len__")


#: The three binding surfaces that must ALL be total.  ``qc.may_consume_for_binding_origin`` is the
#: thin delegation over ``evidence.observed_support_origin``; it is listed explicitly because the
#: finding names it (and ``QCReport.status``'s crash path is a PRE-EXISTING, separately recorded
#: residual that this lane does NOT bundle).
SEAMS = (
    ("authoritative_observation_binding", authoritative_observation_binding),
    ("observed_support_origin", observed_support_origin),
    ("qc.may_consume_for_binding_origin", may_consume_for_binding_origin),
)
SEAM_IDS = tuple(name for name, _ in SEAMS)
#: The only surface that declares the optional ``expected_subject_ref`` keyword (the A-prime
#: SUBJECT-AUTHORITY entry point); the QC consuming seams deliberately do not take it.
SUBJECT_AUTHORITY_SEAM = "authoritative_observation_binding"


def _seam(name):
    return dict(SEAMS)[name]


def _invoke(seam, record, attestation, digest, *, expected_subject_ref=None):
    kwargs = {"source_content_digest": digest}
    if expected_subject_ref is not None:
        kwargs["expected_subject_ref"] = expected_subject_ref
    return seam(record, attestation, **kwargs)


# ============================================================================================
# FINDING 1 -- totality of the A-prime binding surfaces
# ============================================================================================
@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_hostile_record_is_total_at_every_seam(ap, seam_name):
    """A hostile ``dict`` SUBCLASS in the RECORD position refuses closed, never raises."""
    seam = _seam(seam_name)
    digest = ap["measurement"]["source_bytes_sha256"]
    hostile = (
        ("record_dict_subclass_raising_get", _RaisingGetDict(ap["record"])),
        ("record_dict_subclass_raising_getitem", _RaisingGetitemDict(ap["record"])),
        ("record_dict_subclass_raising_contains", _RaisingContainsDict(ap["record"])),
    )
    for label, record in hostile:
        result = _invoke(seam, record, ap["attestation"], digest)
        assert result is None, (seam_name, label, result)

    # A ``dict`` SUBCLASS whose ``__eq__``/``__len__`` raise but whose CONTENT is the honest
    # authority: none of those dunders is consulted by this implementation, so the honest binding
    # legitimately succeeds.  An exact-``dict`` purge would be a NEW refusal condition (forbidden by
    # this repair's scope, and a QC-seam behaviour change); the totality lock is therefore
    # "no raise, and never anything other than the independently recomputed honest identity".
    identity = authority.evidence_digest(REFINEMENT, ap["record"])
    dunder = _RaisingEqLenDict(ap["record"])
    result = _invoke(seam, dunder, ap["attestation"], digest)
    assert result in (None, identity), (seam_name, result)


@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_hostile_attestation_is_total_at_every_seam(ap, seam_name):
    """A hostile ``dict`` SUBCLASS in the ATTESTATION position refuses closed, never raises.

    The record is the EXACT honest authority, so the ONLY reason for a refusal is the hostile
    protocol object: without totality the accessor raise escapes as a traceback.
    """
    seam = _seam(seam_name)
    digest = ap["measurement"]["source_bytes_sha256"]
    result = _invoke(seam, ap["record"], _RaisingGetDict(ap["attestation"]), digest)
    assert result is None, (seam_name, result)

    identity = authority.evidence_digest(REFINEMENT, ap["record"])
    dunder = _RaisingEqLenDict(ap["attestation"])
    result = _invoke(seam, ap["record"], dunder, digest)
    assert result in (None, identity), (seam_name, result)


@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_raising_dunder_objects_are_total_at_every_seam(ap, seam_name):
    """A NON-mapping object whose ``__eq__``/``__len__`` raise is refused closed at every seam.

    ``isinstance(record, dict)`` / ``isinstance(attestation, dict)`` admit no such object, and the
    exact-``str`` type discipline rejects it in the resolved-digest position; the totality contract
    is that NONE of these probes escapes as a traceback.
    """
    seam = _seam(seam_name)
    digest = ap["measurement"]["source_bytes_sha256"]
    hostile = _RaisingEqLen()
    assert _invoke(seam, hostile, ap["attestation"], digest) is None
    assert _invoke(seam, ap["record"], hostile, digest) is None
    assert _invoke(seam, ap["record"], ap["attestation"], hostile) is None
    # the same object smuggled into an observation identity field IS consulted via ``__eq__``
    smuggled = copy.deepcopy(ap["attestation"])
    smuggled["observations"][0]["refinement_id"] = hostile
    assert _invoke(seam, ap["record"], smuggled, digest) is None


@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_hostile_observation_identity_is_total_at_every_seam(ap, seam_name):
    """A raising ``__eq__``/``__len__`` object inside the attestation refuses closed, never raises."""
    seam = _seam(seam_name)
    digest = ap["measurement"]["source_bytes_sha256"]

    raising_eq = copy.deepcopy(ap["attestation"])
    raising_eq["observations"][0]["refinement_id"] = _RaisingEqLen()
    assert _invoke(seam, ap["record"], raising_eq, digest) is None

    hostile_refs = copy.deepcopy(ap["attestation"])
    hostile_refs["observations"][0]["observed_evidence_ref"] = _RaisingEqLen()
    assert _invoke(seam, ap["record"], hostile_refs, digest) is None


@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_hostile_resolved_digest_is_total_at_every_seam(ap, seam_name):
    """A hostile object in the RESOLVED-digest position refuses closed at every seam."""
    seam = _seam(seam_name)
    assert _invoke(seam, ap["record"], ap["attestation"], _RaisingEqLen()) is None


def test_f1_hostile_expected_subject_ref_is_total_on_the_authority_seam(ap):
    """A hostile object in the OPTIONAL ``expected_subject_ref`` position refuses closed.

    Only ``authoritative_observation_binding`` declares that keyword (the QC consuming seams
    deliberately do not take an expected subject).
    """
    seam = _seam(SUBJECT_AUTHORITY_SEAM)
    digest = ap["measurement"]["source_bytes_sha256"]
    assert _invoke(seam, ap["record"], ap["attestation"], digest,
                   expected_subject_ref=_RaisingEqLen()) is None


@pytest.mark.parametrize("seam_name", SEAM_IDS, ids=SEAM_IDS)
def test_f1_honest_positive_control_at_every_seam(ap, seam_name):
    """The SAME seam returns the independently recomputed identity for the honest producer.

    Without this control every refusal lock above would be vacuous.
    """
    seam = _seam(seam_name)
    digest = ap["measurement"]["source_bytes_sha256"]
    identity = authority.evidence_digest(REFINEMENT, ap["record"])
    assert ap["record"]["evidence_digest"] == identity

    assert _invoke(seam, ap["record"], ap["attestation"], digest) == identity
    if seam_name == SUBJECT_AUTHORITY_SEAM:
        # the A-prime SUBJECT-AUTHORITY shape additionally pins the expected subject
        assert _invoke(seam, ap["record"], ap["attestation"], digest,
                       expected_subject_ref=ap["record"]["refinement_id"]) == identity


# ============================================================================================
# FINDING 2 -- the RECEIPT authority proof requires the declared refinement evidence identity
# ============================================================================================
#: Every declared-``evidence_digest`` mutation of the HONEST authority record that the receipt
#: authority proof must refuse by cause.  Mutators (not values) keep the ids stable for the
#: handoff's evidence-identity matrix.
DECLARED_IDENTITY_MUTATIONS = (
    ("absent", lambda honest: {k: v for k, v in honest.items() if k != "evidence_digest"}),
    ("none", lambda honest: dict(honest, evidence_digest=None)),
    ("non_string_int", lambda honest: dict(honest, evidence_digest=12345)),
    ("non_string_bytes", lambda honest: dict(honest, evidence_digest=b"0" * 64)),
    ("non_string_object", lambda honest: dict(honest, evidence_digest=object())),
    ("hex_63", lambda honest: dict(honest, evidence_digest="a" * 63)),
    ("hex_65", lambda honest: dict(honest, evidence_digest="a" * 65)),
    ("non_hex_64", lambda honest: dict(honest, evidence_digest="z" * 64)),
    ("uppercase_hex_64", lambda honest: dict(honest, evidence_digest="A" * 64)),
    ("empty_string", lambda honest: dict(honest, evidence_digest="")),
    ("wrong_hex_64", lambda honest: dict(honest, evidence_digest="0" * 64)),
    ("other_hex_64", lambda honest: dict(honest, evidence_digest="f" * 64)),
    ("lying_str_correct",
     lambda honest: dict(honest, evidence_digest=_LyingStr(honest["evidence_digest"]))),
    ("lying_str_zeros", lambda honest: dict(honest, evidence_digest=_LyingStr("0" * 64))),
    ("raising_len_str_correct",
     lambda honest: dict(honest, evidence_digest=_RaisingLenStr(honest["evidence_digest"]))),
)
CASE_IDS = tuple(case_id for case_id, _ in DECLARED_IDENTITY_MUTATIONS)
CASE_FACTORIES = dict(DECLARED_IDENTITY_MUTATIONS)

#: The declared shapes the sanctioned front door ALONE cannot be trusted for (measured, see
#: ``test_f2_delegated_front_door_and_the_total_receipt_agree_per_case``): a ``str`` SUBCLASS whose
#: ``__ne__`` lies is ACCEPTED by ``assert_evidence_digest`` (so a naive ``verdict != identity``
#: check is lied past too), and a ``str`` SUBCLASS whose ``__len__`` raises makes it FAULT.  The
#: receipt's exact-``str`` discipline plus its ``try`` is the addition that closes both.
FRONT_DOOR_LIABLE = ("lying_str_correct", "lying_str_zeros", "raising_len_str_correct")
#: The one liable shape where the front door does not merely pass a wrong value but FAULTS.
FRONT_DOOR_RAISING = "raising_len_str_correct"


@pytest.mark.parametrize("case_id", CASE_IDS, ids=CASE_IDS)
def test_f2_receipt_authority_refuses_every_absent_or_malformed_declared_identity(ap, case_id):
    """Absent / ``None`` / malformed / wrong declared identity -> named axis, NON-claimable, no raise."""
    # The honest positive control is asserted in the SAME test, so the refusal cannot be vacuous.
    _positive_control_receipt(ap)
    record = CASE_FACTORIES[case_id](ap["record"])

    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False, (case_id, _errors(receipt))
    authority_errors = _authority_errors(receipt)
    assert AXIS_EVIDENCE_IDENTITY_INVALID in authority_errors, (case_id, authority_errors)
    assert receipt["m3_blocked_by"] is not None
    assert AXIS_EVIDENCE_IDENTITY_INVALID in _errors(receipt), (case_id, _errors(receipt))


def test_f2_honest_refine_record_still_reaches_claimability(ap):
    """The real ``refine(...)`` record declares the identity and STILL reaches claimability."""
    record = ap["record"]
    assert "evidence_digest" in record
    assert type(record["evidence_digest"]) is str
    assert len(record["evidence_digest"]) == 64
    assert set(record["evidence_digest"]) <= _LOWER_HEX
    assert record["evidence_digest"] == authority.evidence_digest(REFINEMENT, record)

    receipt = _positive_control_receipt(ap)
    assert receipt["subject_authority_errors"] == []
    assert AXIS_EVIDENCE_IDENTITY_INVALID not in _errors(receipt)
    assert receipt["m3_would_be_claimable"] is True


def test_f2_sanctioned_front_door_accepts_the_honest_record(ap):
    """(i) Front-door ``assert_evidence_digest`` equivalence on the honest record.

    The receipt's authority proof delegates to this exact sanctioned check, so the honest record
    must be ACCEPTED by it (design section 10: "must not refuse") and the accepted value must be
    the independently recomputed identity.
    """
    record = ap["record"]
    verdict = authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, record)
    assert authority.is_refusal(verdict) is False, verdict
    assert type(verdict) is str
    assert verdict == authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, record)
    assert verdict == record["evidence_digest"]


@pytest.mark.parametrize("case_id", CASE_IDS, ids=CASE_IDS)
def test_f2_delegated_front_door_and_the_total_receipt_agree_per_case(ap, case_id):
    """Per case: what the sanctioned front door does, and the receipt's total verdict.

    The front door's own ``_is_hex64`` calls ``len()``/``set()`` on an attacker-controlled value, so
    a ``str`` SUBCLASS can make the sanctioned check RAISE (``raising_len_str_correct``) and a lying
    ``__ne__`` can make it ACCEPT -- including a WRONG ``"0"*64`` value
    (``lying_str_zeros``).  Neither may reach the caller: the receipt's exact-``str`` discipline plus
    its ``try`` keep it total and NON-claimable in every case.  This lock records both facts instead
    of assuming equivalence.
    """
    record = CASE_FACTORIES[case_id](ap["record"])
    front_door_raised = False
    verdict = None
    try:
        verdict = authority.assert_evidence_digest(authority.RECORD_KIND_REFINEMENT, record)
        front_door_refused = authority.is_refusal(verdict)
    except Exception:  # noqa: BLE001 - the point of the lock is that the front door CAN fault
        front_door_raised = True
        front_door_refused = True
    if case_id in FRONT_DOOR_LIABLE:
        # The front door is measurably NOT sufficient by itself for these shapes.
        if case_id == FRONT_DOOR_RAISING:
            assert front_door_raised is True, (case_id, verdict)
        else:
            assert front_door_raised is False and front_door_refused is False, (case_id, verdict)
    else:
        assert front_door_refused is True, (case_id, front_door_raised, verdict)

    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False, case_id
    assert AXIS_EVIDENCE_IDENTITY_INVALID in _authority_errors(receipt), case_id


def test_f2_qc_consuming_seam_still_tolerates_an_absent_declared_digest(ap):
    """The RECEIPT authority proof is the ONLY place the declaration becomes an assertion.

    The accepted M3-R2 semantics stay byte-for-byte: on the consuming/support seams an ABSENT
    declared digest is not a refusal, because the identity is INDEPENDENTLY recomputed and the
    matching observation must carry that recomputed identity.
    """
    record = {k: v for k, v in ap["record"].items() if k != "evidence_digest"}
    digest = ap["measurement"]["source_bytes_sha256"]
    identity = authority.evidence_digest(REFINEMENT, record)
    assert identity == ap["record"]["evidence_digest"]

    # (a) both public evidence entry points still return the recomputed identity.
    assert authoritative_observation_binding(record, ap["attestation"],
                                             source_content_digest=digest,
                                             expected_subject_ref=record["refinement_id"]) == identity
    assert observed_support_origin(record, ap["attestation"],
                                   source_content_digest=digest) == identity
    # (b) the thin QC wrapper and the accepted QC PASS path are unchanged.
    assert may_consume_for_binding_origin(record, ap["attestation"],
                                          source_content_digest=digest) == identity
    assert _qc(ap, record, ap["attestation"]).status == "PASS"
    # (c) ... while the RECEIPT authority proof for the SAME record now refuses it by cause.
    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False
    assert AXIS_EVIDENCE_IDENTITY_INVALID in _authority_errors(receipt)


def test_f2_qc_seam_tolerates_none_declared_digest(ap):
    """An explicit ``None`` declaration is likewise tolerated on the consuming seam only."""
    record = dict(ap["record"], evidence_digest=None)
    digest = ap["measurement"]["source_bytes_sha256"]
    identity = authority.evidence_digest(REFINEMENT, record)

    assert observed_support_origin(record, ap["attestation"],
                                   source_content_digest=digest) == identity
    assert may_consume_for_binding_origin(record, ap["attestation"],
                                          source_content_digest=digest) == identity
    assert _qc(ap, record, ap["attestation"]).status == "PASS"

    receipt = _with_authority(ap, record)
    assert receipt["m3_would_be_claimable"] is False
    assert AXIS_EVIDENCE_IDENTITY_INVALID in _authority_errors(receipt)


# ============================================================================================
# Non-regression of the shared seam predicates themselves (the totality fix must not become an
# exact-type purge of the consuming seam).
# ============================================================================================
def test_shared_seam_predicates_keep_their_public_contract(ap):
    """``is_evidence_ref`` / ``interval_identity_matches`` are unchanged and still re-exported to QC."""
    import gate3.qc as qc_module

    assert is_evidence_ref("a" * 64) is True
    assert is_evidence_ref("A" * 64) is False
    assert is_evidence_ref(_LyingStr("a" * 64)) is False
    observation = ap["attestation"]["observations"][0]
    assert interval_identity_matches(observation, ap["record"]) is True
    assert qc_module._is_evidence_ref is is_evidence_ref
    assert qc_module._interval_identity_matches is interval_identity_matches
