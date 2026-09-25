"""M3-R1 locks: the receipt must CONSUME the attestation's own declared evidence identity.

Owner/coordinator third narrow remediation (M-OPEN-12, ``ROOT_M_ADJ3.md`` lines 34-91).  The
Gate-3 verifier PRODUCER writes::

    att["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, att)

over ``authority.verifier_attestation_evidence_projection`` -- ``subject_assertion_refs``,
``named_inputs``/``named_input_digest``, ``method``, ``configuration_digest``,
``observed_result``, ``agreement``, ``independent_of_producer``,
``tool_and_runtime_identity`` and every observation (each projected over its sorted keys).

At the unmodified head the receipt CONSUMPTION path never recomputed it, so a missing, malformed
or forged declaration -- and an attestation whose evidence-bearing projection was mutated after
persistence without a rehash -- was still accepted (``accepted == att`` and, through
``build_receipt``, claimable).  Every lock below is a NEGATIVE (must be refused) with a
guard-satisfying POSITIVE CONTROL in the SAME test: the honest producer attestation for the same
container must stay ``accepted is not None`` with ``errors == []``.  Nothing here hand-authors an
"honest" attestation: the positive controls come from the only in-repo producer,
``gate3.verify.build_verifier_attestation_from_re_derivation``, over locally generated synthetic
ISO-BMFF from ``gate3.fixturegen`` under ``tmp_path``.  No protected/archive media, provider,
model, network or production render path is touched.

WHY A SELF-HASH IS NOT AUTHORITY (case A versus case B)
=======================================================
``evidence_digest`` is a *deterministic evidence identity/check*, not a signature and not
tamper-proof authenticity -- it cannot be, because the same record that carries the declaration
also carries the material the declaration is computed over.  A mutator that can rewrite the
attestation can also rewrite the declaration, so:

* **Case A (mutate, do NOT rehash).**  The declared identity no longer equals the recomputation,
  so the dedicated digest axis refuses.  This closes the *post-persistence drift* seam where a
  stored attestation and its stored declaration disagree.
* **Case B (mutate AND recompute the digest).**  The digest is, by construction, correct again.
  The record is therefore still refused ONLY if the mutation breaks some OTHER, independently
  bound fact -- the named-byte digest, the measured stream identity, the presentation-PTS endpoint
  membership, subject coverage, the run/verifier attempt binding, producer/verifier disjointness,
  or the mandatory self-check.  ``test_m3r1_case_b_*`` proves that composition for every mutation
  that IS independently bound, and asserts the digest axis does NOT fire there (so the digest axis
  is demonstrably not the only defence).

  Residual, recorded and deliberately NOT locked (locking it would enshrine the behaviour): the
  projection-only fields ``method``, ``configuration_digest`` and ``tool_and_runtime_identity``
  have no independent binding elsewhere in this seam.  A rehashed mutation of those three is
  therefore NOT refused at ``verify_verifier_report``; the declared digest is the only check that
  covers them, which is exactly why consuming it is load-bearing -- and exactly why it must not be
  over-claimed as authenticity.  See ``CASE_B_NOT_INDEPENDENTLY_BOUND`` below.

An EXACT-type rule mirrors the hardening already applied in this module and in
``render_adapter.py``: ``type(value) is str``.  A ``str`` SUBCLASS whose ``__eq__``/``__ne__`` lie
must not be admitted as a declared identity, even when it carries the correct 64-hex characters.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib

import pytest

from gate3 import authority, runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    MANDATORY_VERIFIER_CHECKS,
    VERIFIER_ID,
    build_verifier_attestation_from_re_derivation,
)

ATTEMPT_ID = "attempt-wa-m3r1-1"
RUN_ID = "run-wa-m3r1-1"
IDEMPOTENCY_KEY = "wa-m3r1-logical-run"
CANDIDATE_SHA = "a" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-wa", "version": "synthetic"}

# The three M3-R1 axes.  Distinct strings per cause, so absence, shape and identity mismatch are
# diagnosable apart from one another and apart from every pre-existing axis.
AXIS_ABSENT = "ATTESTATION_EVIDENCE_DIGEST_ABSENT"
AXIS_MALFORMED = "ATTESTATION_EVIDENCE_DIGEST_MALFORMED"
AXIS_MISMATCH = "ATTESTATION_EVIDENCE_DIGEST_MISMATCH"
M3R1_AXES = (AXIS_ABSENT, AXIS_MALFORMED, AXIS_MISMATCH)

# Recorded residual (NOT locked): projection-only attestation fields with no independent binding
# on the receipt seam, so a case-B (rehashed) mutation of one of them is not refused here.
CASE_B_NOT_INDEPENDENTLY_BOUND = ("method", "configuration_digest", "tool_and_runtime_identity")


# --------------------------------------------------------------------------- shared helpers
def _sha256(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _report(attestation: dict) -> dict:
    """The verifier report wrapper ``mandatory_checks_passed`` requires."""
    return {
        "verifier_entry_point_id": VERIFIER_ID,
        "checks": [{"check": name, "result": "PASS"} for name in MANDATORY_VERIFIER_CHECKS],
        "attestation": attestation,
    }


def _producer_attestation(tmp_path, *, name="honest.mp4", deltas=(40, 40, 40, 40), request=None):
    """The ONLY in-repo producer's attestation over real, locally generated named bytes.

    Returns ``(path, measurement, refinement_record, attestation)``.  The producer computes
    ``att["evidence_digest"]`` itself (``gate3/verify.py``), so this is the honest positive control
    for every lock below.
    """
    path = tmp_path / name
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=deltas))
    measurement = parse_iso_bmff_timing(path)
    pts = list(measurement["pts_ticks"])
    requested = (pts[0], pts[-1]) if request is None else request
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(pts))
    record = refine(table, requested, attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="wa-m3r1-rev-1",
                    source_content_digest=measurement["source_bytes_sha256"],
                    stream_index=measurement["stream_index"], container_path=str(path))
    assert is_binding_eligible(record) is True, record
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(path), attempt_id=ATTEMPT_ID)
    assert attestation["agreement"] == "AGREE", attestation
    return path, measurement, record, attestation


def _verify(measurement, record, attestation):
    """Drive the receipt's own consumption seam over one attestation (no caller mutation)."""
    return verify_verifier_report(
        _report(attestation), subject_ref=record["refinement_id"],
        source_content_digest=measurement["source_bytes_sha256"],
        stream_index=measurement["stream_index"],
        expected_verifier_attempt_id=ATTEMPT_ID)


def _positive_control(measurement, record, attestation):
    """The guard every negative lock below must satisfy: the producer shape is still accepted."""
    accepted, errors = _verify(measurement, record, attestation)
    assert errors == [], errors
    assert accepted is not None
    assert accepted["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, accepted)
    return accepted


def _rehash(attestation: dict) -> dict:
    """Case B: recompute the declared identity so it matches the (mutated) projection."""
    attestation["evidence_digest"] = authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    return attestation


def _has_axis(errors, axis) -> bool:
    return any(str(error).startswith(axis) for error in (errors or []))


# --------------------------------------------------------------------------- case A mutators
def _mutate_end_ticks(att):
    att["observations"][0]["end_ticks"] = 12345


def _mutate_measured_stream_index(att):
    att["observations"][0]["measured_stream_index"] += 1


def _mutate_method(att):
    att["method"] = "forged-method-after-persistence"


def _mutate_configuration_digest(att):
    att["configuration_digest"] = "forged-configuration-digest"


def _mutate_tool_platform(att):
    att["tool_and_runtime_identity"]["platform"] = "forged-platform"


def _mutate_subject_assertion_refs(att):
    att["subject_assertion_refs"] = list(att["subject_assertion_refs"]) + ["forged-subject-ref"]


CASE_A_MUTATIONS = {
    "observation_end_ticks": _mutate_end_ticks,
    "observation_measured_stream_index": _mutate_measured_stream_index,
    "method": _mutate_method,
    "configuration_digest": _mutate_configuration_digest,
    "tool_and_runtime_identity_platform": _mutate_tool_platform,
    "subject_assertion_refs": _mutate_subject_assertion_refs,
}

# Case B: the subset of the same mutations that breaks a fact independently bound on this seam,
# with the pre-existing / M-R1 / M-R2 axis that must fire instead of the digest axis.
CASE_B_INDEPENDENT_BINDINGS = {
    "observation_end_ticks": "ENDPOINT_MEMBERSHIP",
    "observation_measured_stream_index": "NAMED_BYTE_STREAM_IDENTITY_MISMATCH",
    "subject_assertion_refs": "SUBJECT_NOT_COVERED",
    "verifier_attempt_id": "VERIFIER_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT",
    "agreement": "VERIFIER_DID_NOT_AGREE",
}


def _mutate_verifier_attempt_id(att):
    att["verifier_attempt_id"] = "forged-attempt-after-persistence"


def _mutate_agreement(att):
    att["agreement"] = "DISAGREE"


def _replace_subject_assertion_refs(att):
    """Case B: DROP the consumed subject, so the mutation breaks subject coverage itself.

    (Case A appends a ref instead: it must be the digest axis alone that catches the drift.)
    """
    att["subject_assertion_refs"] = ["forged-other-subject"]


CASE_B_MUTATIONS = {
    "observation_end_ticks": _mutate_end_ticks,
    "observation_measured_stream_index": _mutate_measured_stream_index,
    "subject_assertion_refs": _replace_subject_assertion_refs,
    "verifier_attempt_id": _mutate_verifier_attempt_id,
    "agreement": _mutate_agreement,
}


# ======================================================= 1-2. absence has its own named axis
@pytest.mark.parametrize("variation", ["key_deleted", "value_none"])
def test_m3r1_absent_declaration_is_refused_on_its_own_axis(tmp_path, variation):
    """(1)(2) a deleted key and a ``None`` value are ABSENCE, not a shape or identity mismatch."""
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    _positive_control(measurement, record, attestation)

    forged = copy.deepcopy(attestation)
    if variation == "key_deleted":
        del forged["evidence_digest"]
        assert "evidence_digest" not in forged
    else:
        forged["evidence_digest"] = None
        assert forged["evidence_digest"] is None

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_ABSENT), errors
    assert not _has_axis(errors, AXIS_MALFORMED), errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors


# ======================================================= 3. non-string declarations are MALFORMED
@pytest.mark.parametrize("value", [7, True, [], {}], ids=["int", "bool", "list", "dict"])
def test_m3r1_non_string_declaration_is_refused_as_malformed(tmp_path, value):
    """(3) any non-string declaration is a shape fault, never an identity that can be compared."""
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    _positive_control(measurement, record, attestation)

    forged = copy.deepcopy(attestation)
    forged["evidence_digest"] = value

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_MALFORMED), errors
    assert not _has_axis(errors, AXIS_ABSENT), errors
    assert not _has_axis(errors, AXIS_MISMATCH), errors


# ======================================================= 4. malformed 64-hex SHAPES
@pytest.mark.parametrize(
    "value",
    ["a" * 63, "a" * 65, "0" * 63 + "z", "", "A" * 64, " " * 64],
    ids=["63_hex_chars", "65_hex_chars", "64_chars_one_non_hex", "empty_string",
         "64_uppercase_not_lowercase_hex", "64_spaces"])
def test_m3r1_malformed_declaration_shapes_are_refused_as_malformed(tmp_path, value):
    label = "shape"
    """(4) an exact 64-character LOWERCASE-hex string is the only admissible declared shape."""
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    _positive_control(measurement, record, attestation)
    assert value != attestation["evidence_digest"]

    forged = copy.deepcopy(attestation)
    forged["evidence_digest"] = value

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None, label
    assert _has_axis(errors, AXIS_MALFORMED), (label, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (label, errors)
    assert not _has_axis(errors, AXIS_MISMATCH), (label, errors)


# ======================================================= 5. valid shape, WRONG identity
def test_m3r1_valid_shape_wrong_identity_is_refused_as_mismatch(tmp_path):
    """(5) ``'0'*64`` is well shaped and is still not this attestation's evidence identity."""
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    honest = _positive_control(measurement, record, attestation)
    assert "0" * 64 != honest["evidence_digest"]

    forged = copy.deepcopy(attestation)
    forged["evidence_digest"] = "0" * 64

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None
    assert _has_axis(errors, AXIS_MISMATCH), errors
    assert not _has_axis(errors, AXIS_ABSENT), errors
    assert not _has_axis(errors, AXIS_MALFORMED), errors
    # the computed identity is carried in the detail, so the refusal is diagnosable
    assert honest["evidence_digest"] in " ".join(errors), errors


# ======================================================= 6. case A: mutate, do NOT rehash
@pytest.mark.parametrize("label", sorted(CASE_A_MUTATIONS))
def test_m3r1_case_a_mutation_without_rehash_is_refused_by_the_digest_axis(tmp_path, label):
    """(6) post-persistence drift: the mutation and the declared identity no longer agree.

    The declared ``evidence_digest`` is left EXACTLY as the producer wrote it, so the dedicated
    digest axis must be the one that reports the drift -- including for the projection-only fields
    (``method``/``configuration_digest``/``tool_and_runtime_identity``) that have no other binding.
    """
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    declared = _positive_control(measurement, record, attestation)["evidence_digest"]

    forged = copy.deepcopy(attestation)
    CASE_A_MUTATIONS[label](forged)
    assert forged["evidence_digest"] == declared, "case A must NOT rehash"

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None, (label, errors)
    assert _has_axis(errors, AXIS_MISMATCH), (label, errors)


# ======================================================= 7. case B: mutate AND rehash
@pytest.mark.parametrize("label", sorted(CASE_B_MUTATIONS))
def test_m3r1_case_b_mutation_with_rehash_is_still_refused_by_an_independent_binding(
        tmp_path, label):
    """(7) a self-rehashed attestation is not authoritative: independent bindings still decide.

    The digest axis must NOT fire (the declaration is correct again by construction), yet the
    attestation is still refused by the named non-digest axis that the mutation actually breaks.
    That is the composition proof that digest correctness is a check, never the only defence.
    """
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    _positive_control(measurement, record, attestation)

    forged = copy.deepcopy(attestation)
    CASE_B_MUTATIONS[label](forged)
    _rehash(forged)
    assert forged["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, forged)

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None, (label, errors)
    assert not _has_axis(errors, AXIS_MISMATCH), (label, errors)
    assert not _has_axis(errors, AXIS_MALFORMED), (label, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (label, errors)
    expected = CASE_B_INDEPENDENT_BINDINGS[label]
    assert _has_axis(errors, expected), (label, expected, errors)


# ======================================================= 8. honest positive controls
def test_m3r1_honest_producer_attestation_is_accepted_with_no_errors(tmp_path):
    """(8a) the producer's own attestation must stay accepted with ``errors == []``."""
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    assert authority.assert_evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation) == attestation["evidence_digest"]

    accepted, errors = _verify(measurement, record, attestation)
    assert errors == []
    assert accepted is not None
    assert not any(_has_axis(errors, axis) for axis in M3R1_AXES)


def test_m3r1_full_honest_build_receipt_is_unaffected(tmp_path, monkeypatch):
    """(8b) a COMPLETE honest receipt (real producer, real scaffold) stays claimable.

    The new axis is confined to the verifier-report seam: everything else in ``build_receipt``
    (attempt binding, resource substance, discriminating VFR, module records, artifact inventory)
    must be untouched by the M3-R1 binding.
    """
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    assert attestation["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)

    receipt = _full_receipt(tmp_path, monkeypatch, container=path, attestation=attestation,
                            measurement=measurement, subject_ref=record["refinement_id"],
                            authoritative_subject_record=record)
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert not any(_has_axis(receipt["evidence_errors"], axis) for axis in M3R1_AXES)
    assert receipt["verifier_attestation_id"] == attestation["attestation_id"]


def test_m3r1_full_build_receipt_refuses_an_absent_and_a_forged_declaration(tmp_path, monkeypatch):
    """(8c) the SAME complete scaffold is blocked when only the declaration is absent/forged.

    ``build_receipt`` consumes a PERSISTED verifier report; both the honest and the tampered cases
    run through the identical scaffold, so the refusal is attributable to the declaration alone.
    """
    path, measurement, record, attestation = _producer_attestation(tmp_path)

    honest = _full_receipt(tmp_path / "honest", monkeypatch, container=path,
                           attestation=attestation, measurement=measurement,
                           subject_ref=record["refinement_id"],
                           authoritative_subject_record=record)
    assert honest["m3_would_be_claimable"] is True, honest["evidence_errors"]

    deleted = copy.deepcopy(attestation)
    del deleted["evidence_digest"]
    absent_receipt = _full_receipt(tmp_path / "absent", monkeypatch, container=path,
                                   attestation=deleted, measurement=measurement,
                                   subject_ref=record["refinement_id"],
                                   authoritative_subject_record=record)
    assert absent_receipt["m3_would_be_claimable"] is False
    assert absent_receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert _has_axis(absent_receipt["evidence_errors"], AXIS_ABSENT), absent_receipt["evidence_errors"]

    forged = copy.deepcopy(attestation)
    forged["evidence_digest"] = "0" * 64
    forged_receipt = _full_receipt(tmp_path / "forged", monkeypatch, container=path,
                                   attestation=forged, measurement=measurement,
                                   subject_ref=record["refinement_id"],
                                   authoritative_subject_record=record)
    assert forged_receipt["m3_would_be_claimable"] is False
    assert forged_receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert _has_axis(forged_receipt["evidence_errors"], AXIS_MISMATCH), forged_receipt["evidence_errors"]


# ======================================================= 9. exact type: str subclasses are refused
class _LyingDigest(str):
    """A ``str`` whose comparisons always claim equality -- shape-only admission bait."""

    def __eq__(self, other):  # noqa: D105
        return True

    def __ne__(self, other):  # noqa: D105
        return False

    __hash__ = str.__hash__


@pytest.mark.parametrize("value", ["correct", "zero"], ids=["carries_true_hex", "carries_zero_hex"])
def test_m3r1_str_subclass_declaration_is_not_admitted(tmp_path, value):
    """(9) only an EXACT ``str`` may carry a declared identity: a lying subclass is MALFORMED.

    The subclass ``_LyingDigest`` overrides ``__eq__``/``__ne__`` to always agree, so any
    value-based comparison would admit it.  ``type(value) is str`` refuses it before the
    authority primitive is consulted -- mirroring the exact-type hardening already applied in this
    module (``_exact_int``, ``type(domain) is str``) and in ``render_adapter.py``.
    """
    path, measurement, record, attestation = _producer_attestation(tmp_path)
    honest = _positive_control(measurement, record, attestation)

    forged = copy.deepcopy(attestation)
    forged["evidence_digest"] = _LyingDigest(
        honest["evidence_digest"] if value == "correct" else "0" * 64)
    assert forged["evidence_digest"] == "0" * 64  # the lie: it "equals" anything
    assert type(forged["evidence_digest"]) is not str

    accepted, errors = _verify(measurement, record, forged)
    assert accepted is None, (value, errors)
    assert _has_axis(errors, AXIS_MALFORMED), (value, errors)
    assert not _has_axis(errors, AXIS_MISMATCH), (value, errors)
    assert not _has_axis(errors, AXIS_ABSENT), (value, errors)


# --------------------------------------------------------------------------- full receipt scaffold
def _full_receipt(tmp_path, monkeypatch, *, container, attestation, measurement, subject_ref,
                  authoritative_subject_record=None):
    """A COMPLETE otherwise-honest receipt whose only variable is the persisted verifier report.

    The scaffold is a synthetic repository root (so the load-bearing inventory and module-execution
    cross-checks resolve deterministically) plus real synthetic ISO-BMFF bytes.  Mirrors the
    authoritative consumer wiring in ``vip_fvs.coordinator``; nothing is hand-attested.

    ``authoritative_subject_record`` is the Root-M A-prime (M3-OPEN-2) receipt input: the REAL
    ``gate3.refinement.refine`` record the fixture produced.  It is passed verbatim -- never a
    fabricated dictionary and never a digest literal.
    """
    root = tmp_path / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "tests/gate3/test_wa_synthetic.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/wa_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/wa_schema.json").write_text("{}\n")
    (root / "scripts/wa-run.sh").write_text("#!/bin/sh\n")
    monkeypatch.chdir(root)

    evidence = root / "evidence"
    axis = evidence / "axis"
    axis.mkdir(parents=True, exist_ok=True)
    (evidence / "verification-report.json").write_text(
        json.dumps(_report(attestation), sort_keys=True))
    (evidence / "container-measurement.json").write_text(
        json.dumps(measurement_record(measurement), sort_keys=True))
    (evidence / "lease-evidence.json").write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": __import__("os").getpid(),
        "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID,
        "suite_completed": True,
    }, sort_keys=True))

    vfr = root / "fixture-vfr.mp4"
    vfr.write_bytes(build_recipe("vfr_nonuniform"))
    control = axis / pathlib.Path(container).name
    control.write_bytes(pathlib.Path(container).read_bytes())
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
        records=[dict(module="test_wa_synthetic", phase="A", executed=True, returncode=0,
                      outcome="PASS", stdout="", stderr="")])
    totals = runmanifest.derive_module_totals(collection)
    collection_path = evidence / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-wa-m3r1-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(evidence / "lease-evidence.json"))
    manifest_path = evidence / "run-manifest.json"
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return build_receipt(
        candidate_sha=CANDIDATE_SHA,
        suite_command="pytest tests/gate3 -q (WA attestation digest binding)",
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
