"""M3-R1 / M3-R2 provenance-identity locks for the Gate-3 QC consumption path.

Owner/coordinator third-narrow-remediation adjudication (M3-R2, "additional structural hole"):
``gate3.qc.may_consume_for_binding_origin`` located an observation for the subject, required
``observed_evidence_ref`` to *look like* a 64-character string, independently recomputed the
support record's evidence identity, and then never compared the two.  An attestation could
therefore claim it observed evidence A while QC consumed evidence B for the same subject and
``QCReport.status`` still returned ``PASS``.  M3-R2 requires

    observation.observed_evidence_ref == authority.evidence_digest(kind, consumed_record)

for every load-bearing support item consumed for a technical PASS.

M3-R1 (same adjudication, lines 34-67): ``QCReport.status`` consumes ``self.verifier_attestation``
as load-bearing evidence but never recomputes the attestation's own evidence identity, so a
verifier-shaped attestation with a missing or forged ``evidence_digest`` still reached ``PASS``.
M3-R1 requires the SANCTIONED primitive
``authority.assert_evidence_digest(RECORD_KIND_ATTESTATION, att)`` on the path to ``PASS`` only
(``DRAFT``/``REVISE``/``BLOCKED`` outcomes produced earlier are unchanged).

Scope discipline:

* every fixture is a locally generated synthetic ISO-BMFF built by ``gate3.fixturegen`` under
  ``tmp_path``; no protected/archive media, provider, model or network path is touched;
* every negative lock carries its guard-satisfying POSITIVE CONTROL in the same test, so a lock
  cannot rot into a vacuous "always BLOCKED" assertion;
* a self-rehashed forgery is explicitly shown NOT to be authority: the attestation digest may be
  recomputed by a forger, and the refusal then has to come from an INDEPENDENT binding.
"""
from __future__ import annotations

import hashlib
import pathlib

import pytest

from gate3 import authority
from gate3.container import parse_iso_bmff_timing
from gate3.evidence import is_verifier_produced
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport, _named_bytes_stream_index, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    build_verifier_attestation_from_re_derivation,
    observation_identity_errors,
    run_verification,
)

ATTEMPT_ID = "attempt-wb-m3r2-1"
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-wb", "version": "synthetic"}
PASS_CHECK = {"name": "artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}
FAIL_CHECK = {"name": "artifact-readable", "result": "FAIL", "evidence_class": "MEASURED"}
REFINEMENT = authority.RECORD_KIND_REFINEMENT
ATTESTATION = authority.RECORD_KIND_ATTESTATION
#: An identity sentinel, never a ``==`` comparison: one of the variants below is a ``str``
#: subclass whose ``__eq__`` lies, and comparing a value to a string sentinel would consult it.
_ABSENT = object()


class _LyingRef(str):
    """A ``str`` SUBCLASS whose equality is a lie.

    Type discipline is the point: ``type(ref) is str`` must reject it BEFORE any ``==`` that the
    subclass can override, otherwise a caller-supplied object can claim equality with the
    recomputed evidence identity without being that identity.
    """

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    def __hash__(self):  # pragma: no cover
        return super().__hash__()


class _LyingLenRef(str):
    """A ``str`` SUBCLASS whose ``__len__`` lies.

    Independent lane R-B proved this defeats an ``isinstance(value, str) and len(value) == 64``
    shape filter: the subclass reports 64 for a one-character string.  ``type(ref) is str`` reads
    the EXACT type's length, so the lie is never consulted.
    """

    def __len__(self):  # pragma: no cover - the lock is that this is never consulted
        return 64


# --------------------------------------------------------------------------- fixtures
def _measure(container: pathlib.Path) -> dict:
    return parse_iso_bmff_timing(container)


def _bound_refinement(container: pathlib.Path, measurement: dict, *, start: int, end: int) -> dict:
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    return refine(
        table,
        (start, end),
        attempt_id=ATTEMPT_ID,
        tool_identity=TOOL_IDENTITY,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="rev-wb-m3r2-1",
        source_content_digest=measurement["source_bytes_sha256"],
        stream_index=measurement["stream_index"],
        container_path=str(container),
    )


@pytest.fixture
def bound(tmp_path: pathlib.Path) -> dict:
    container = tmp_path / "source.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measurement = _measure(container)
    record = _bound_refinement(container, measurement, start=0, end=80)
    assert is_binding_eligible(record) is True, record
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID
    )
    # The producer's own honest record: the declared reference IS the recomputed identity.
    assert attestation["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT, record
    )
    return {
        "container": container,
        "measurement": measurement,
        "record": record,
        "digest": measurement["source_bytes_sha256"],
        "attestation": attestation,
    }


def _report_kwargs(baseline: dict, **overrides) -> dict:
    ref = baseline["record"]["refinement_id"]
    kwargs = {
        "report_id": "qc-wb-1",
        "artifact_id": "artifact-wb-1",
        "qc_scope": "technical",
        "checks": [dict(PASS_CHECK)],
        "supporting_evidence_refs": [ref],
        "verifier_attestation": baseline["attestation"],
        "support_records": {ref: baseline["record"]},
        "source_content_digest": baseline["digest"],
    }
    kwargs.update(overrides)
    return kwargs


def _assert_honest_positive_control(baseline: dict) -> None:
    """The guard-satisfying positive control every negative lock in this module measures against."""
    report = QCReport(**_report_kwargs(baseline))
    assert report.status == "PASS", (report.status, report.checks)


def _mutate_first_observation(att: dict, mutate) -> dict:
    """Rewrite the first observation, keeping ``observed_result`` mirroring ``observations``.

    The producer emits ``observed_result`` as the same list as ``observations``; a forgery that
    updates only one of the two would be caught by the evidence projection for the wrong reason.
    """
    observations = []
    for index, item in enumerate(att.get("observations") or []):
        rewritten = dict(item)
        if index == 0:
            mutate(rewritten)
        observations.append(rewritten)
    return dict(att, observations=observations, observed_result=list(observations))


def _rehash(att: dict) -> dict:
    rewritten = dict(att)
    rewritten["evidence_digest"] = authority.evidence_digest(ATTESTATION, rewritten)
    return rewritten


def _arbitrary_ref() -> str:
    return hashlib.sha256(b"a-reference-that-was-never-recomputed-from-any-record").hexdigest()


# ============================================================================
# M3-R2 — observed_evidence_ref must BE the recomputed consumed-support identity
# ============================================================================
def test_m3r2_arbitrary_observed_evidence_ref_is_blocked(bound):
    """RED at the unmodified head: an arbitrary 64-hex reference still reached PASS."""
    _assert_honest_positive_control(bound)
    record = bound["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    arbitrary = _arbitrary_ref()
    assert arbitrary != identity

    forged = _rehash(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("observed_evidence_ref", arbitrary)))
    # The forgery is verifier-shaped, self-consistently rehashed, and passes every PRE-EXISTING
    # independent observation check: nothing but the ref-equality binding can refuse it.
    assert is_verifier_produced(forged) is True
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    assert observation_identity_errors(forged) == []

    origin = may_consume_for_binding_origin(record, forged, source_content_digest=bound["digest"])
    assert origin is None, (
        f"declared observed_evidence_ref={arbitrary!r} "
        f"recomputed support evidence identity={identity!r}")
    report = QCReport(**_report_kwargs(bound, verifier_attestation=forged))
    assert report.status == "BLOCKED", (
        f"declared observed_evidence_ref={arbitrary!r} "
        f"recomputed support evidence identity={identity!r}")


def test_m3r2_measured_exact_recomputed_identity_passes(bound):
    """POSITIVE CONTROL: the equality (not merely the shape) is the satisfiable guard."""
    record = bound["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    assert may_consume_for_binding_origin(
        record, bound["attestation"], source_content_digest=bound["digest"]) == identity
    _assert_honest_positive_control(bound)

    # Pinning the reference explicitly, and REMOVING the record's own declared digest so the only
    # source of the identity is the recomputation, still PASSes.
    pinned = _rehash(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("observed_evidence_ref", identity)))
    undeclared = {k: v for k, v in record.items() if k != "evidence_digest"}
    assert "evidence_digest" not in undeclared
    assert QCReport(**_report_kwargs(
        bound, verifier_attestation=pinned, support_records={record["refinement_id"]: undeclared}
    )).status == "PASS"


def _matched_record(measurement: dict) -> dict:
    """A MATCHED support record whose match itself is attributable (Spec §10).

    The resolver/admitted-mapping inputs the match protocol requires are carried on the record
    exactly as ``may_consume_for_pass`` reads them (``_origin_resolver`` /
    ``_admitted_mapping_digests``).
    """
    mapping_digest = "c" * 64
    return {
        "refinement_id": "ref-wb-matched-1",
        "evidence_class": "MATCHED",
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "source_content_digest": measurement["source_bytes_sha256"],
        "stream_index": measurement["stream_index"],
        "match_relation_ref": "match:rel-wb-1",
        "mapping_artifact_ref": "mapping:wb-1",
        "mapping_evidence_digest": mapping_digest,
        "subjects": ["subject-wb-a", "subject-wb-b"],
        "relation": "same-source-interval",
        "coordinate_space_key": "source_pts",
        "subject_origins": [
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:bytes-wb-1"},
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:bytes-wb-2"},
        ],
        "origin": {"kind": authority.ORIGIN_MATCH_RELATION, "ref": "match:rel-wb-1"},
        "_origin_resolver": {
            (authority.ORIGIN_NAMED_BYTES, "named:bytes-wb-1"): "d" * 64,
            (authority.ORIGIN_NAMED_BYTES, "named:bytes-wb-2"): "e" * 64,
            (authority.ORIGIN_MATCH_RELATION, "match:rel-wb-1"): "f" * 64,
        },
        "_admitted_mapping_digests": {mapping_digest},
    }


def _matched_attestation(bound: dict, record: dict, *, observed_ref=_ABSENT) -> dict:
    """Re-target the honest observation at the MATCHED subject with its recomputed identity.

    ``subject_assertion_refs`` is set BEFORE the rehash, so the forged attestation's own evidence
    digest stays self-consistent and a refusal under test can never come from the M3-R1 gate.
    """
    identity = authority.evidence_digest(authority.RECORD_KIND_MATCHED, record)
    rewritten = _mutate_first_observation(bound["attestation"], lambda o: (
        o.__setitem__("refinement_id", record["refinement_id"]),
        o.__setitem__("observed_evidence_ref",
                      identity if observed_ref is _ABSENT else observed_ref),
    ))
    rewritten["subject_assertion_refs"] = [record["refinement_id"]]
    return _rehash(rewritten)


def test_m3r2_matched_exact_recomputed_identity_passes(bound):
    """POSITIVE CONTROL for the MATCHED / ``RECORD_KIND_MATCHED`` branch."""
    _assert_honest_positive_control(bound)
    record = _matched_record(bound["measurement"])
    identity = authority.evidence_digest(authority.RECORD_KIND_MATCHED, record)
    attestation = _matched_attestation(bound, record)
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, attestation)) is False

    assert may_consume_for_binding_origin(
        record, attestation, source_content_digest=bound["digest"]) == identity
    report = QCReport(**_report_kwargs(
        bound,
        verifier_attestation=attestation,
        supporting_evidence_refs=[record["refinement_id"]],
        support_records={record["refinement_id"]: record},
    ))
    assert report.status == "PASS", (report.status, report.checks)


def test_m3r2_matched_arbitrary_observed_evidence_ref_is_blocked(bound):
    _assert_honest_positive_control(bound)
    record = _matched_record(bound["measurement"])
    identity = authority.evidence_digest(authority.RECORD_KIND_MATCHED, record)
    arbitrary = _arbitrary_ref()
    assert arbitrary != identity
    attestation = _matched_attestation(bound, record, observed_ref=arbitrary)

    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, attestation)) is False
    assert may_consume_for_binding_origin(
        record, attestation, source_content_digest=bound["digest"]) is None, (
        f"declared observed_evidence_ref={arbitrary!r} "
        f"recomputed support evidence identity={identity!r}")
    assert QCReport(**_report_kwargs(
        bound,
        verifier_attestation=attestation,
        supporting_evidence_refs=[record["refinement_id"]],
        support_records={record["refinement_id"]: record},
    )).status == "BLOCKED", (
        f"declared observed_evidence_ref={arbitrary!r} "
        f"recomputed support evidence identity={identity!r}")


def test_m3r2_matched_refinement_kind_identity_is_not_accepted(bound):
    """MATCHED residual lock: the MATCHED-kind identity is the ONLY accepted one.

    ``gate3.verify._evidence_ref`` returns a record's DECLARED ``evidence_digest`` and otherwise
    falls back to the REFINEMENT-kind digest.  For a MATCHED support record that declares no digest
    the fallback is therefore the wrong kind, and the strict single-kind equality refuses it.  That
    is deliberate: accepting "either kind" would re-open the binding.  No in-repo producer emits
    MATCHED support into QC today, so this is an explicit residual routed to N/O.
    """
    _assert_honest_positive_control(bound)
    record = _matched_record(bound["measurement"])
    matched_identity = authority.evidence_digest(authority.RECORD_KIND_MATCHED, record)
    refinement_identity = authority.evidence_digest(REFINEMENT, record)
    assert matched_identity != refinement_identity, "the projections must diverge for this lock"
    assert "evidence_digest" not in record

    attestation = _matched_attestation(bound, record, observed_ref=refinement_identity)
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, attestation)) is False
    assert may_consume_for_binding_origin(
        record, attestation, source_content_digest=bound["digest"]) is None, (
        f"declared observed_evidence_ref={refinement_identity!r} "
        f"recomputed MATCHED evidence identity={matched_identity!r}")
    assert QCReport(**_report_kwargs(
        bound,
        verifier_attestation=attestation,
        supporting_evidence_refs=[record["refinement_id"]],
        support_records={record["refinement_id"]: record},
    )).status == "BLOCKED"


# ------------------------------------------------- malformed / absent reference
_MALFORMED_REFS = [
    pytest.param(_ABSENT, id="absent_key"),
    pytest.param(None, id="none"),
    pytest.param("0" * 63, id="short_63"),
    pytest.param("0" * 65, id="long_65"),
    pytest.param("z" * 64, id="non_hex_64"),
    pytest.param("A" * 64, id="uppercase_hex_64"),
    pytest.param(0, id="int"),
    pytest.param([], id="list"),
    pytest.param(True, id="bool"),
    pytest.param(_LyingRef("0" * 64), id="lying_str_subclass"),
    pytest.param(_LyingLenRef("0"), id="lying_len_str_subclass"),
]


@pytest.mark.parametrize("value", _MALFORMED_REFS)
def test_m3r2_malformed_or_absent_reference_is_blocked(bound, value):
    """Every variant must be REFUSED, and by the M3-R2 binding rather than by the digest gate.

    The forgery is self-consistently REHASHED so the M3-R1 attestation-digest gate cannot be the
    reason; the function-level assertion names the ref-equality/shape binding as the one that fires.
    """
    _assert_honest_positive_control(bound)
    record = bound["record"]

    def _mutate(o):
        if value is _ABSENT:
            o.pop("observed_evidence_ref", None)
        else:
            o["observed_evidence_ref"] = value

    forged = _rehash(_mutate_first_observation(bound["attestation"], _mutate))
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bound["digest"]) is None, value
    assert QCReport(**_report_kwargs(bound, verifier_attestation=forged)).status == "BLOCKED", value


# ------------------------------------------------------------------- regression locks
def test_m3r2_duplicate_evidence_laundering_is_still_blocked(bound):
    """ADJ-1 is preserved: two refs over ONE recomputed evidence identity stay refused."""
    _assert_honest_positive_control(bound)
    record = bound["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    assert bound["attestation"]["observations"][0]["observed_evidence_ref"] == identity
    alias = "ref-wb-adj1-alias"

    # Each reference is individually admissible ...
    assert QCReport(**_report_kwargs(
        bound, supporting_evidence_refs=[alias], support_records={alias: record}
    )).status == "PASS"
    # ... but the SAME evidence identity presented twice is the laundering vector.
    report = QCReport(**_report_kwargs(
        bound,
        supporting_evidence_refs=[record["refinement_id"], alias],
        support_records={record["refinement_id"]: record, alias: record},
    ))
    assert report.status == "BLOCKED"


def test_m3r2_contradicted_declared_evidence_digest_is_still_blocked(bound):
    """The record's own declared digest remains a CHECK, never an assertion (§15.5/§15.6)."""
    _assert_honest_positive_control(bound)
    record = bound["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    forged = {**record, "evidence_digest": "0" * 64}
    assert identity != forged["evidence_digest"]

    assert may_consume_for_binding_origin(
        forged, bound["attestation"], source_content_digest=bound["digest"]) is None
    assert QCReport(**_report_kwargs(
        bound, support_records={record["refinement_id"]: forged}
    )).status == "BLOCKED"

    # A declaration that AGREES with the recomputation is still accepted.
    agreeing = {**record, "evidence_digest": identity}
    assert QCReport(**_report_kwargs(
        bound, support_records={record["refinement_id"]: agreeing}
    )).status == "PASS"


# ============================================================================
# M3-R1 — the QC path must recompute the attestation's own evidence identity
# ============================================================================
_MALFORMED_DIGESTS = [
    pytest.param(_ABSENT, id="absent_key"),
    pytest.param(None, id="none"),
    pytest.param(0, id="int"),
    pytest.param([], id="list"),
    pytest.param("0" * 63, id="short_63"),
    pytest.param("0" * 65, id="long_65"),
    pytest.param("z" * 64, id="non_hex_64"),
    pytest.param("A" * 64, id="uppercase_hex_64"),
    pytest.param("0" * 64, id="valid_shape_wrong"),
    pytest.param(_LyingRef("0" * 64), id="lying_str_subclass"),
]


@pytest.mark.parametrize("value", _MALFORMED_DIGESTS)
def test_m3r1_attestation_with_absent_or_forged_evidence_digest_is_blocked(bound, value):
    """RED at the unmodified head: a missing/forged attestation digest still reached PASS."""
    _assert_honest_positive_control(bound)
    honest = bound["attestation"]
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, honest)) is False

    forged = dict(honest)
    if value is _ABSENT:
        forged.pop("evidence_digest", None)
    else:
        forged["evidence_digest"] = value
    # The forgery is otherwise a fully valid verifier-shaped attestation: the ONLY perturbed axis
    # is the attestation's own declared evidence identity.
    assert is_verifier_produced(forged) is True
    assert observation_identity_errors(forged) == []

    assert QCReport(**_report_kwargs(bound, verifier_attestation=forged)).status == "BLOCKED", value


def test_m3r1_honest_producer_attestation_with_valid_recomputed_digest_passes(bound, tmp_path):
    """POSITIVE CONTROL: the honest ``gate3.verify.run_verification`` producer attestation."""
    _assert_honest_positive_control(bound)
    evidence_dir = tmp_path / "evidence"
    report = run_verification(
        evidence_dir=str(evidence_dir),
        subjects=[bound["record"]],
        container_path=str(bound["container"]),
        attempt_id=ATTEMPT_ID,
    )
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE"
    verdict = authority.assert_evidence_digest(ATTESTATION, attestation)
    assert authority.is_refusal(verdict) is False
    assert verdict == attestation["evidence_digest"]
    assert observation_identity_errors(attestation) == []

    assert QCReport(**_report_kwargs(
        bound, verifier_attestation=attestation
    )).status == "PASS"


# ============================================================================
# Composition: a self-rehash is not authority
# ============================================================================
def test_rehashed_wrong_observed_evidence_ref_is_refused_by_the_independent_binding(bound):
    """A forger who can rewrite AND rehash the record still meets an independent binding.

    Mutating the observation and recomputing ``authority.evidence_digest(RECORD_KIND_ATTESTATION,
    att)`` makes the M3-R1 digest gate pass by construction and leaves every pre-existing
    observation-identity check green, so the refusal asserted here MUST come from the independent
    M3-R2 equality between the declared ``observed_evidence_ref`` and the recomputed support
    evidence identity.  A self-hash is not authority; the property is the composition of bindings.
    """
    _assert_honest_positive_control(bound)
    record = bound["record"]
    identity = authority.evidence_digest(REFINEMENT, record)
    arbitrary = _arbitrary_ref()

    forged = _rehash(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("observed_evidence_ref", arbitrary)))
    # 1. the self-hash now passes ...
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    # 2. ... and the other independent observation checks still pass ...
    assert observation_identity_errors(forged) == []
    assert _named_bytes_stream_index(forged)[1] is None
    # 3. ... so the M3-R2 ref-equality binding is the one that fires.
    assert may_consume_for_binding_origin(
        record, forged, source_content_digest=bound["digest"]) is None, (
        f"declared observed_evidence_ref={arbitrary!r} "
        f"recomputed support evidence identity={identity!r}")
    assert QCReport(**_report_kwargs(bound, verifier_attestation=forged)).status == "BLOCKED"


def test_rehashed_observation_stream_cannot_contradict_the_named_bytes(tmp_path):
    """The second independent binding: the NAMED BYTES, not the rehashed claim, decide the stream.

    ``build_recipe("audio_then_video")`` selects video trak ordinal 1 while the forgery declares
    stream 0 everywhere and rehashes.  ``observation_identity_errors`` stays green (the claim is
    internally consistent), so the refusal is the named-byte stream binding.
    """
    container = tmp_path / "multi_trak.mp4"
    container.write_bytes(build_recipe("audio_then_video"))
    measurement = _measure(container)
    assert measurement["stream_index"] == 1
    record = _bound_refinement(container, measurement, start=0, end=100)
    assert is_binding_eligible(record) is True, record
    honest = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID
    )
    baseline = {"record": record, "attestation": honest, "digest": measurement["source_bytes_sha256"]}
    assert QCReport(**_report_kwargs(baseline)).status == "PASS"

    forged = _rehash(_mutate_first_observation(honest, lambda o: (
        o.__setitem__("claimed_stream_index", 0), o.__setitem__("measured_stream_index", 0))))
    forged_record = {**record, "stream_index": 0}
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    assert observation_identity_errors(forged) == []
    assert _named_bytes_stream_index(forged) == (1, None)
    assert QCReport(**_report_kwargs(
        {**baseline, "record": forged_record}, verifier_attestation=forged
    )).status == "BLOCKED"


def test_m3r1_digest_gate_is_reachable_only_on_the_pass_path(bound):
    """ORDERING LOCK: a non-PASS check set stays REVISE even with a missing attestation digest."""
    _assert_honest_positive_control(bound)
    stripped = {k: v for k, v in bound["attestation"].items() if k != "evidence_digest"}

    # On the PASS path the digest gate IS reachable and refuses.
    assert QCReport(**_report_kwargs(bound, verifier_attestation=stripped)).status == "BLOCKED"

    # A failing check set is decided EARLIER (REVISE), never promoted to BLOCKED by the digest gate.
    report = QCReport(**_report_kwargs(
        bound, verifier_attestation=stripped, checks=[dict(FAIL_CHECK)]))
    assert report.status == "REVISE"
    assert report.to_record()["edit_qc_status"] == "REVISE"


# ============================================================================
# M3-R1 exception safety — an UNCOMPUTABLE evidence identity is refused closed
# ============================================================================
class _Unserializable:
    """An object instance with no JSON representation, for the nested-identity lock.

    ``repr`` is pinned so a test failure message stays deterministic; the object is deliberately
    NOT a ``dict``/``list``/``str``/number, so it reaches ``json.dumps`` rather than a projection
    accessor.
    """

    def __repr__(self) -> str:  # pragma: no cover - presentation only
        return "<wb2-unserializable>"


def _forge_evidence(att: dict, mutate) -> dict:
    """Rewrite the attestation's evidence-bearing projection, LEAVING ``evidence_digest`` intact.

    ``bound["attestation"]`` is the honest producer record, so its declared digest is an exact
    64-lowercase-hex value that still passes the shape test.  The adversarial value is placed in an
    evidence-bearing field or inside the first observation, so the recomputation over the projection
    is what meets the non-canonical value -- not the digest shape check.
    """
    forged = dict(att)
    if mutate is not None:
        forged = mutate(forged)
    assert forged is not att
    assert authority._is_hex64(forged["evidence_digest"]) is True
    return forged


#: Adversarial evidence values.  ``authority.canonical_json`` refuses non-finite numbers
#: (``ValueError``) and cannot serialize ``bytes``/``set``/arbitrary objects (``TypeError``), so a
#: naive recomputation raises out of ``QCReport.status`` instead of failing closed.
_UNCOMPUTABLE_CASES = [
    ("configuration_digest_nan", lambda a: dict(a, configuration_digest=float("nan")),
     "ValueError"),
    ("configuration_digest_pos_inf", lambda a: dict(a, configuration_digest=float("inf")),
     "ValueError"),
    ("method_pos_inf", lambda a: dict(a, method=float("inf")),
     "ValueError"),
    ("method_neg_inf", lambda a: dict(a, method=float("-inf")),
     "ValueError"),
    ("observation_tolerance_nan",
     lambda a: _mutate_first_observation(a, lambda o: o.__setitem__("tolerance", float("nan"))),
     "ValueError"),
    ("observed_result_bytes", lambda a: dict(a, observed_result=b"raw"),
     "TypeError"),
    ("tool_and_runtime_identity_set",
     lambda a: dict(a, tool_and_runtime_identity={"probe": {1, 2}}),
     "TypeError"),
    ("tool_and_runtime_identity_object",
     lambda a: dict(a, tool_and_runtime_identity={"probe": _Unserializable()}),
     "TypeError"),
]
_UNCOMPUTABLE_EVIDENCE = [
    pytest.param(mutate, exc_name, id=case_id)
    for case_id, mutate, exc_name in _UNCOMPUTABLE_CASES
]


def test_wb2_the_sanctioned_primitive_itself_raises_on_uncomputable_evidence(bound):
    """Guard-satisfying verification of the constraint: the NAIVE call really does raise.

    This is the condition the fail-closed wrapper exists for (RA M3-R1 open question R2 / FM-F1):
    ``authority.assert_evidence_digest`` is NOT exception-safe on adversarial-but-verifier-shaped
    input.  Pinning it here means a future change that makes the primitive total would be noticed
    (this test would fail), while the QC lock below stays about the CONTRACT, not about the cause.
    """
    for _case_id, mutate, exc_name in _UNCOMPUTABLE_CASES:
        forged = _forge_evidence(bound["attestation"], mutate)
        with pytest.raises(Exception) as caught:
            authority.assert_evidence_digest(ATTESTATION, forged)
        assert type(caught.value).__name__ == exc_name, (exc_name, caught.value)


@pytest.mark.parametrize("mutate,exc_name", _UNCOMPUTABLE_EVIDENCE)
def test_m3r1_uncomputable_evidence_identity_is_refused_closed_never_raises(bound, mutate,
                                                                           exc_name):
    """RED at the unmodified head: ``QCReport.status`` RAISES instead of returning a named refusal.

    A record whose evidence identity cannot be independently recomputed is not evidence.  The
    consumer must therefore refuse it closed (``BLOCKED``), exactly as the named-byte measurement
    path (FM-F1) already does, rather than propagating ``ValueError``/``TypeError`` out of a
    property whose contract is a status string.
    """
    _assert_honest_positive_control(bound)
    honest = bound["attestation"]
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, honest)) is False

    forged = _forge_evidence(honest, mutate)
    # The perturbation is in the evidence projection but the declared digest still has exact
    # 64-lowercase-hex shape, so ABSENT/MALFORMED cannot be the refusing axis.
    assert authority._is_hex64(forged["evidence_digest"]) is True
    with pytest.raises(Exception) as caught:
        authority.assert_evidence_digest(ATTESTATION, forged)
    assert type(caught.value).__name__ == exc_name, (exc_name, caught.value)
    # ... and it is otherwise a fully valid verifier-shaped attestation.
    assert is_verifier_produced(forged) is True

    status = QCReport(**_report_kwargs(bound, verifier_attestation=forged)).status
    assert status == "BLOCKED", (
        f"{exc_name} evidence value must be refused closed, got {status!r}")


def test_wb2_honest_producer_positive_control_still_passes(bound):
    """POSITIVE CONTROL for the exception-safe gate: no false refusal on honest evidence."""
    _assert_honest_positive_control(bound)
    ref = bound["record"]["refinement_id"]
    report = QCReport(**_report_kwargs(bound))
    assert report.status == "PASS"
    assert report.to_record()["edit_qc_status"] == "PASS"
    assert report.verifier_attestation_ref == bound["attestation"]["attestation_id"]
    assert ref in report.to_record()["supporting_evidence_refs"]
