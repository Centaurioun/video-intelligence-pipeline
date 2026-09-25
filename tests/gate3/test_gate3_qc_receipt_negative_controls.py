"""Durable in-repo negative controls for ``gate3.qc``, ``gate3.verify`` and ``gate3.receipt``.

Finding S4-F20 recorded that ``tests/gate3`` held a single synthetic container-timing
test, so the Gate-3 QC / verifier / receipt fail-closed guards were effectively
untested in this checkout.  This module locks the behaviour that is ALREADY correct:
every control below first shows the honest, byte-bound, support-backed report
direction and then perturbs exactly one axis and asserts the FAIL-CLOSED outcome.

Scope discipline:

* every fixture is a locally generated synthetic ISO-BMFF built by
  ``gate3.fixturegen`` and written under ``tmp_path``; no protected/archive media is
  read, no provider/model/network path is touched, and nothing is written outside the
  pytest temporary directory;
* no production behaviour is changed by this module: it is a regression lock, so a
  later weakening of ``QCReport.status``, ``run_verification`` or ``build_receipt``
  fails here instead of passing silently;
* negative results are asserted as the observed fail-closed outcome (``BLOCKED`` /
  ``FAIL`` / ``ValueError``), never as a fabricated runtime failure.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib

import pytest

from gate3 import authority
from gate3 import receipt as receipt_module
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.evidence import is_verifier_produced
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport, _named_bytes_stream_index
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    build_verifier_attestation_from_re_derivation,
    observation_identity_errors,
    run_verification,
)

ATTEMPT_ID = "attempt-w8-synthetic-1"
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-w8", "version": "synthetic"}
RUN_ID = "run-w8-synthetic-1"
IDEMPOTENCY_KEY = "w8-synthetic-logical-run"
CANDIDATE_SHA = "b" * 40
PASS_CHECK = {"name": "artifact-readable", "result": "PASS", "evidence_class": "MEASURED"}


# --------------------------------------------------------------------------- fixtures
def _measure(container: pathlib.Path) -> dict:
    return parse_iso_bmff_timing(container)


def _bound_refinement(container: pathlib.Path, measurement: dict, *, start: int, end: int) -> dict:
    """A GENUINE C2 binding record: the byte authority is re-measured from the named bytes."""
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    return refine(
        table,
        (start, end),
        attempt_id=ATTEMPT_ID,
        tool_identity=TOOL_IDENTITY,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="rev-w8-synthetic-1",
        source_content_digest=measurement["source_bytes_sha256"],
        stream_index=measurement["stream_index"],
        container_path=str(container),
    )


@pytest.fixture
def bound(tmp_path: pathlib.Path) -> dict:
    """Honest baseline: one measurable named byte source, one binding support record."""
    container = tmp_path / "source.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measurement = _measure(container)
    record = _bound_refinement(container, measurement, start=0, end=80)
    assert is_binding_eligible(record) is True, record
    return {
        "container": container,
        "measurement": measurement,
        "record": record,
        "digest": measurement["source_bytes_sha256"],
        "attestation": build_verifier_attestation_from_re_derivation(
            subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID
        ),
    }


def _report_kwargs(baseline: dict, **overrides) -> dict:
    ref = baseline["record"]["refinement_id"]
    kwargs = {
        "report_id": "qc-w8-1",
        "artifact_id": "artifact-w8-1",
        "qc_scope": "technical",
        "checks": [dict(PASS_CHECK)],
        "supporting_evidence_refs": [ref],
        "verifier_attestation": baseline["attestation"],
        "support_records": {ref: baseline["record"]},
        "source_content_digest": baseline["digest"],
    }
    kwargs.update(overrides)
    return kwargs


def _baseline_report(baseline: dict) -> QCReport:
    """The unperturbed report — the positive control every negative control is measured against."""
    report = QCReport(**_report_kwargs(baseline))
    assert report.status == "PASS", (report.status, report.checks)
    return report


# ------------------------------------------------------- 0. the honest direction exists
def test_qc_baseline_is_pass_only_with_measured_checks_and_bound_support(bound):
    report = _baseline_report(bound)
    record = report.to_record()
    assert record["edit_qc_status"] == "PASS"
    assert record["qc_scope"] == "technical"
    assert record["supporting_evidence_refs"] == [bound["record"]["refinement_id"]]
    # `to_record` must not persist the status-derivation inputs (A.9 / R-09.a).
    assert "support_records" not in record
    assert "source_content_digest" not in record


# ------------------------------------------------------------- 1. editorial scope
def test_qc_editorial_scope_is_blocked_never_pass(bound):
    assert _baseline_report(bound).status == "PASS"
    report = QCReport(**_report_kwargs(bound, qc_scope="editorial"))

    assert report.status == "BLOCKED"
    assert report.to_record()["edit_qc_status"] == "BLOCKED"


# --------------------------------------- 2. technical scope requires MEASURED checks
def test_qc_technical_scope_refuses_a_non_measured_check_at_construction(bound):
    for evidence_class in ("MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"):
        with pytest.raises(ValueError, match="technical qc must measured"):
            QCReport(**_report_kwargs(bound, checks=[
                {"name": "artifact-readable", "result": "PASS", "evidence_class": evidence_class}
            ]))
    # An unknown class is refused even before the scope rule.
    with pytest.raises(ValueError, match="bad evidence class"):
        QCReport(**_report_kwargs(bound, checks=[
            {"name": "artifact-readable", "result": "PASS", "evidence_class": "NOT_OBSERVED"}
        ]))


# ------------------------------------------------------- 3. no checks is DRAFT
def test_qc_without_checks_is_draft_and_never_pass(bound):
    report = QCReport(**_report_kwargs(bound, checks=[]))

    assert report.status == "DRAFT"
    assert report.status != "PASS"
    assert report.to_record()["edit_qc_status"] == "DRAFT"


# ------------------------------------------- 4. the attestation must be verifier-produced
def test_qc_without_a_verifier_produced_attestation_is_blocked(bound):
    absent = QCReport(**_report_kwargs(bound, verifier_attestation=None))
    assert is_verifier_produced(None) is False
    assert absent.status == "BLOCKED"

    stripped = {k: v for k, v in bound["attestation"].items() if k != "observed_result"}
    assert is_verifier_produced(stripped) is False
    assert QCReport(**_report_kwargs(bound, verifier_attestation=stripped)).status == "BLOCKED"

    self_produced = dict(bound["attestation"])
    self_produced["producing_entry_point_ids"] = list(self_produced["producing_entry_point_ids"]) + [
        self_produced["verifier_entry_point_id"]
    ]
    assert is_verifier_produced(self_produced) is False
    assert QCReport(**_report_kwargs(bound, verifier_attestation=self_produced)).status == "BLOCKED"


# ------------------------------- 5. agreement and producer independence are required
def test_qc_requires_agreement_and_independent_attestation(bound):
    disagreeing = dict(bound["attestation"], agreement="DISAGREE")
    assert is_verifier_produced(disagreeing) is True
    assert QCReport(**_report_kwargs(bound, verifier_attestation=disagreeing)).status == "BLOCKED"

    dependent = dict(bound["attestation"], independent_of_producer=False)
    assert is_verifier_produced(dependent) is True
    assert QCReport(**_report_kwargs(bound, verifier_attestation=dependent)).status == "BLOCKED"

    coerced = dict(bound["attestation"], independent_of_producer=1)
    assert QCReport(**_report_kwargs(bound, verifier_attestation=coerced)).status == "BLOCKED"


# --------------------------- 6. every consumed item is bound to the consumed digest
def test_qc_support_record_bound_to_another_source_digest_is_blocked(bound):
    ref = bound["record"]["refinement_id"]
    other = hashlib.sha256(b"some-other-byte-source").hexdigest()
    foreign = {**bound["record"], "source_content_digest": other}

    assert QCReport(**_report_kwargs(bound, support_records={ref: foreign})).status == "BLOCKED"


def test_qc_explicit_digest_contradicting_the_attestation_is_blocked(bound):
    other = hashlib.sha256(b"a-digest-the-attestation-never-named").hexdigest()
    report = QCReport(**_report_kwargs(bound, source_content_digest=other))

    assert report.status == "BLOCKED"


# ----------------- 7. a declared evidence_digest is a check, never an assertion
def test_qc_support_record_declaring_a_contradicted_evidence_digest_is_blocked(bound):
    ref = bound["record"]["refinement_id"]
    recomputed = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, bound["record"])
    forged = {**bound["record"], "evidence_digest": "0" * 64}
    assert recomputed != forged["evidence_digest"]

    assert QCReport(**_report_kwargs(bound, support_records={ref: forged})).status == "BLOCKED"

    # A declared digest that AGREES with the recomputation must still be accepted.
    agreeing = {**bound["record"], "evidence_digest": recomputed}
    assert QCReport(**_report_kwargs(bound, support_records={ref: agreeing})).status == "PASS"


# ------------------- 8. ADJ-1: two refs may not share one evidence identity
def test_qc_two_refs_sharing_one_evidence_identity_is_blocked(bound):
    ref = bound["record"]["refinement_id"]
    alias = "ref-w8-adj1-alias"

    # Each ref is individually admissible ...
    assert _baseline_report(bound).status == "PASS"
    assert QCReport(**_report_kwargs(
        bound, supporting_evidence_refs=[alias], support_records={alias: bound["record"]}
    )).status == "PASS"
    # ... but presenting the SAME evidence identity twice is the laundering vector.
    report = QCReport(**_report_kwargs(
        bound,
        supporting_evidence_refs=[ref, alias],
        support_records={ref: bound["record"], alias: bound["record"]},
    ))
    assert report.status == "BLOCKED"


def test_qc_two_subjects_sharing_one_evidence_identity_are_blocked(bound):
    """The strongest ADJ-1 form: DISTINCT subject keys over ONE recomputed evidence identity.

    The refinement evidence projection deliberately excludes ``refinement_id``, so two records
    that differ only in their subject key recompute to the SAME identity.  Per-subject coverage
    is therefore not per-evidence coverage, and the closed per-evidence set is what refuses it.
    """
    first = bound["record"]
    second = {**first, "refinement_id": "ref-w8-second-subject"}
    assert second["refinement_id"] != first["refinement_id"]
    kind = authority.RECORD_KIND_REFINEMENT
    assert authority.evidence_digest(kind, first) == authority.evidence_digest(kind, second)

    attestation = dict(bound["attestation"])
    attestation["observations"] = list(attestation["observations"]) + [
        {**attestation["observations"][0], "refinement_id": second["refinement_id"]}
    ]
    attestation["subject_assertion_refs"] = [first["refinement_id"], second["refinement_id"]]
    # M3-R1 re-seal (test_rewrite): a hand-mutated attestation must carry its OWN recomputed
    # evidence identity.  Without this the differential below is decided by a STALE declared
    # digest (which the QC path must now refuse) rather than by the per-evidence coverage this
    # test exists to measure.  Re-sealing keeps EVERY assertion below, so the ADJ-1 laundering
    # lock and its two individual positive controls are preserved unchanged.
    attestation["evidence_digest"] = authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    assert observation_identity_errors(attestation) == []

    def _report(refs, records):
        return QCReport(**_report_kwargs(
            bound, supporting_evidence_refs=refs, support_records=records,
            verifier_attestation=attestation))

    # Each subject is individually admissible ...
    assert _report([first["refinement_id"]], {first["refinement_id"]: first}).status == "PASS"
    assert _report([second["refinement_id"]], {second["refinement_id"]: second}).status == "PASS"

    # ... and together they are refused, even though every subject key is distinct.
    report = _report([first["refinement_id"], second["refinement_id"]],
                     {first["refinement_id"]: first, second["refinement_id"]: second})
    assert report.status == "BLOCKED"


def test_qc_coerced_stream_identity_is_not_accepted(bound):
    """MAJOR-B: ``False == 0`` must never be an accepted stream identity."""
    coerced = dict(bound["attestation"])
    coerced["observations"] = [
        {**o, "claimed_stream_index": 0, "measured_stream_index": False} for o in coerced["observations"]
    ]
    assert observation_identity_errors(coerced) != []
    assert QCReport(**_report_kwargs(bound, verifier_attestation=coerced)).status == "BLOCKED"

    record_with_bool_stream = {**bound["record"], "stream_index": False}
    assert QCReport(**_report_kwargs(
        bound, support_records={bound["record"]["refinement_id"]: record_with_bool_stream}
    )).status == "BLOCKED"


# ------------- 9. the named bytes, not the attestation's own claim, decide the stream
def test_qc_attestation_stream_claim_contradicting_the_named_bytes_is_blocked(tmp_path):
    # `audio_then_video` puts a non-video timing trak first, so the selected video stream
    # is trak ordinal 1: the named bytes measure stream 1.
    container = tmp_path / "multi_trak.mp4"
    container.write_bytes(build_recipe("audio_then_video"))
    measurement = _measure(container)
    assert measurement["stream_index"] == 1
    assert measurement["stream_handler"] == "vide"

    record = _bound_refinement(container, measurement, start=0, end=100)
    assert is_binding_eligible(record) is True, record
    honest = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT_ID
    )
    assert honest["observations"][0]["claimed_stream_index"] == 1
    assert QCReport(**_report_kwargs(
        {"record": record, "attestation": honest, "digest": measurement["source_bytes_sha256"]}
    )).status == "PASS"

    # Forge the pair so the observation and the support record AGREE WITH EACH OTHER on
    # stream 0 while the named bytes still measure stream 1 (probe4/FX-4 case vii).
    forged_attestation = dict(honest)
    forged_attestation["observations"] = [
        {**o, "claimed_stream_index": 0, "measured_stream_index": 0} for o in honest["observations"]
    ]
    forged_record = {**record, "stream_index": 0}
    report = QCReport(**_report_kwargs({
        "record": forged_record,
        "attestation": forged_attestation,
        "digest": measurement["source_bytes_sha256"],
    }))

    assert observation_identity_errors(forged_attestation) == []
    assert forged_attestation["observations"][0]["claimed_stream_index"] == forged_record["stream_index"] == 0
    assert _measure(pathlib.Path(forged_attestation["named_inputs"][0]))["stream_index"] == 1
    assert report.status == "BLOCKED"


# ------------------- 9b. an unmeasurable named input can never decide a stream
def test_qc_unmeasurable_named_bytes_are_blocked(bound, tmp_path, monkeypatch):
    # Real fixture case: an ambiguous multi-video container cannot name a single stream.
    ambiguous = tmp_path / "ambiguous_video.mp4"
    ambiguous.write_bytes(build_recipe("multitrack_video_ambiguous"))
    with pytest.raises(ValueError, match="ambiguous container"):
        _measure(ambiguous)
    assert _named_bytes_stream_index({
        "named_inputs": [str(ambiguous)],
        "named_input_digest": hashlib.sha256(ambiguous.read_bytes()).hexdigest(),
    }) == (None, "QC_NAMED_BYTES_UNMEASURABLE")

    # ... and the report-level differential: the SAME honest report is BLOCKED only
    # because its named bytes can no longer be re-measured.
    assert _baseline_report(bound).status == "PASS"

    def _unmeasurable(*_args, **_kwargs):
        raise ValueError("named bytes cannot be measured")

    monkeypatch.setattr("gate3.container.parse_iso_bmff_timing", _unmeasurable)
    assert _named_bytes_stream_index(bound["attestation"]) == (None, "QC_NAMED_BYTES_UNMEASURABLE")
    assert QCReport(**_report_kwargs(bound)).status == "BLOCKED"


# ---------------------------------------- 10. run_verification with no subjects
def test_run_verification_without_subjects_fails_closed(tmp_path):
    evidence_dir = tmp_path / "evidence"
    report = run_verification(evidence_dir=str(evidence_dir))

    assert report["verification_verdict"] == "FAIL"
    assert report["mandatory_checks_passed"] is False
    assert report["mandatory_check_failures"], "a FAIL verdict must name its failures"
    assert "NOT_OBSERVED" in report and report["NOT_OBSERVED"]
    assert report["attestation"]["agreement"] == "DISAGREE"
    assert (evidence_dir / "verification-report.json").is_file()
    assert json.loads((evidence_dir / "verification-report.json").read_text()) == report


# ------------------------- 12. a receipt built from a FAILED verifier report
def _synthetic_manifest_root(tmp_path: pathlib.Path, monkeypatch) -> pathlib.Path:
    """An isolated repository root so the FR-08 inventory is deterministic.

    ``build_run_manifest`` / ``manifest_inventory_errors`` both resolve against
    ``pathlib.Path.cwd()``, so the manifest and the receipt must be built with the SAME
    working directory.  A private synthetic root makes the expected executed-module
    inventory independent of whatever test modules the real repository happens to hold.
    """
    root = tmp_path / "repo"
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True)
    (root / "tests/gate3/test_w8_synthetic.py").write_text("# synthetic gate-3 module\n")
    (root / "src/gate3/w8_module.py").write_text("# synthetic module\n")
    (root / "schemas/gate3/w8_schema.json").write_text("{}\n")
    (root / "scripts/w8-run.sh").write_text("#!/bin/sh\n")
    monkeypatch.chdir(root)
    return root


def test_receipt_from_a_failed_verifier_report_is_blocked(tmp_path, monkeypatch):
    _synthetic_manifest_root(tmp_path, monkeypatch)
    evidence = tmp_path / "evidence"
    evidence.mkdir()

    container = tmp_path / "source.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measurement = _measure(container)

    # The verifier's own diagnostic no-subject run: structurally explicit NOT_OBSERVED, FAIL.
    verifier_report = run_verification(evidence_dir=str(evidence))
    assert verifier_report["verification_verdict"] == "FAIL"
    assert verifier_report["mandatory_checks_passed"] is False

    (evidence / "verification-report.json").write_text(
        json.dumps(verifier_report, indent=2, sort_keys=True))
    (evidence / "container-measurement.json").write_text(
        json.dumps(receipt_module.measurement_record(measurement), indent=2, sort_keys=True))
    # Mirrors `lease.Lease.evidence()`'s shape without acquiring the process-global lease lock.
    resource_evidence = {
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": os.getpid(),
        "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID,
        "suite_completed": True,
    }
    (evidence / "lease-evidence.json").write_text(
        json.dumps(resource_evidence, indent=2, sort_keys=True))

    # Everything else on the receipt is complete and attributable, so the ONLY blocking
    # axis may be the failed verifier report.
    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID,
        attempt_id=ATTEMPT_ID,
        idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[dict(module="test_w8_synthetic", phase="A", executed=True, returncode=0,
                      outcome="PASS", stdout="", stderr="")],
    )
    totals = runmanifest.derive_module_totals(collection)
    collection_path = evidence / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID,
        attempt_id=ATTEMPT_ID,
        idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA],
        policy_decision_refs=["decision-w8-synthetic-1"],
        profile_config_digests=[],
        tool_runtime_observations={
            "modules_executed": totals["modules_executed"],
            "tests_passed": totals["modules_passed"],
        },
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref=str(evidence / "lease-evidence.json"),
    )
    manifest_path = evidence / "run-manifest.json"
    runmanifest.persist_run_manifest(manifest, manifest_path)

    receipt = receipt_module.build_receipt(
        candidate_sha=CANDIDATE_SHA,
        suite_command="pytest tests/gate3 -q (synthetic negative control)",
        passed=totals["modules_passed"],
        verifier_report_path=str(evidence / "verification-report.json"),
        container_measurement_path=str(evidence / "container-measurement.json"),
        resource_evidence_path=str(evidence / "lease-evidence.json"),
        subject_ref="ref-w8-unverified-subject",
        expected_verifier_attempt_id=ATTEMPT_ID,
        run_manifest_path=str(manifest_path),
        module_execution_path=str(collection_path),
        out_dir=str(tmp_path / "out"),
    )

    assert not receipt["m3_would_be_claimable"]
    assert receipt["m3_blocked_by"] == "VERIFIER_REPORT_INVALID"
    assert "ATTESTATION_INVALID" in receipt["evidence_errors"]
    assert receipt["suite_completeness_evidence"]["suite_errors"] == []
    assert receipt["maturity_claimed"] == "M1_CONTRACTED"
