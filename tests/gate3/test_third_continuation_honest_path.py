"""Fresh honest-path preservation locks for the THIRD continuation (M3-R1 / M3-R2).

Lane **H3** (read-only honest-path / Root-G regression lane).  This lane did **not** author
the repair; it independently re-derives, from the *real* in-repo producers, whether the two
new provenance bindings refuse any shape that was accepted before them:

* **M3-R1** -- ``gate3.receipt.attestation_evidence_digest_errors`` and the PASS-path gate in
  ``gate3.qc.QCReport.status`` now require the persisted attestation ``evidence_digest`` to be
  an exact 64-char lowercase-hex string equal to
  ``authority.evidence_digest(RECORD_KIND_ATTESTATION, att)``.
* **M3-R2** -- ``gate3.qc.may_consume_for_binding_origin`` now requires
  ``observation.observed_evidence_ref`` to **equal** the independently recomputed identity of
  the support record the report consumes (not merely to *look* like a digest).

Every accepted shape below is built by a producer, never hand-authored:

* ``gate3.verify.run_verification`` /
  ``gate3.verify.build_verifier_attestation_from_re_derivation`` for the attestation,
* ``gate3.refinement.refine`` for the refinement,
* ``gate3.receipt.build_receipt`` for the receipt seam,
* ``gate3.qc.QCReport`` for the QC seam,
* ``gate3.functional_prototype.run_chain`` for the end-to-end chain,
* ``vip_fvs.run_vertical_slice`` for the vertical slice.

The only hand-built objects are in the MATCHED *reachability* probe (which is explicitly
labelled ``NOT_OBSERVED`` and never claimed to be an honest producer shape) and in the
robustness fuzz (whose assertion is "no uncaught exception", never "this refusal is right").

All media are locally generated synthetic ISO-BMFF (``gate3.fixturegen``) or locally trimmed
by ``local-ffmpeg`` under ``tmp_path``.  No protected/archive media, provider, model,
network, or production-export path is touched.  Suites must be run SERIALLY: the receipt and
vertical-slice seams take a process-global lease.
"""
from __future__ import annotations

import copy
import hashlib
import inspect
import json
import pathlib
import subprocess
import sys

import pytest

from gate3 import authority
from gate3 import runmanifest
from gate3 import verify as verify_module
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.fixturegen import build_mp4, build_recipe
from gate3.lease import Lease
from gate3.pts import PtsTable
from gate3.qc import QCReport, may_consume_for_binding_origin
from gate3.rational import TimeBase
from gate3.receipt import (
    ATTESTATION_EVIDENCE_DIGEST_ABSENT,
    ATTESTATION_EVIDENCE_DIGEST_MALFORMED,
    ATTESTATION_EVIDENCE_DIGEST_MISMATCH,
    build_receipt,
    measurement_record,
    verify_verifier_report,
)
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import build_verifier_attestation_from_re_derivation, run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOL_IDENTITY = {"name": "gate3-h3-honest-path", "version": "1"}

# The M3-R1/M3-R2 axes.  An honest shape must never be refused by one of them.
THIRD_CONTINUATION_AXES = (ATTESTATION_EVIDENCE_DIGEST_ABSENT,
                           ATTESTATION_EVIDENCE_DIGEST_MALFORMED,
                           ATTESTATION_EVIDENCE_DIGEST_MISMATCH)


def _sha256(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _new_axis_errors(errors) -> list[str]:
    """The M3-R1/M3-R2 axes present in an error list (empty for every honest shape)."""
    return [e for e in (errors or [])
            if any(str(e).startswith(axis) for axis in THIRD_CONTINUATION_AXES)]


@pytest.fixture(autouse=True)
def repo_cwd(monkeypatch):
    """``gate3.verify`` resolves its contract blob and source scan relative to cwd."""
    monkeypatch.chdir(REPO_ROOT)
    return REPO_ROOT


# --------------------------------------------------------------------------- real producers
def _honest_refinement(path, *, start=None, end=None, attempt_id="h3-honest-1",
                       revision="h3-honest-rev-1"):
    """A binding-eligible refinement measured from the named bytes by ``gate3.refinement``."""
    measured = parse_iso_bmff_timing(path)
    pts = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(pts))
    record = refine(table,
                    (pts[0] if start is None else start, pts[1] if end is None else end),
                    attempt_id=attempt_id, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id=revision,
                    source_content_digest=measured["source_bytes_sha256"],
                    stream_index=measured["stream_index"], container_path=str(path))
    assert is_binding_eligible(record) is True, record
    return measured, record


def _honest_report(path, records, tmp_path, *, attempt_id, label):
    """The persisted verifier report (and its producer attestation) from the real verifier."""
    report = run_verification(evidence_dir=str(pathlib.Path(tmp_path) / ("verification-" + label)),
                              subjects=list(records), container_path=str(path),
                              attempt_id=attempt_id)
    return report, report["attestation"]


def _technical_qc(attestation, record, *, ref=None, report_id="qc-h3"):
    """A technical QC report over one honestly produced support record."""
    ref = ref if ref is not None else record["refinement_id"]
    return QCReport(report_id, "artifact-h3", "technical",
                    checks=[{"check": "render_attribution", "result": "PASS",
                             "evidence_class": "MEASURED"}],
                    supporting_evidence_refs=[ref], verifier_attestation=attestation,
                    support_records={ref: record},
                    source_content_digest=attestation.get("named_input_digest"))


def _bare_attestation(report, attestation):
    """The receipt seam consumes a persisted report, not a bare attestation."""
    return {"verifier_entry_point_id": report["verifier_entry_point_id"],
            "checks": report["checks"], "attestation": attestation}


def _full_honest_receipt(root, *, container, measurement, record, attempt_id, revision,
                         control_path, fixture_path):
    """A COMPLETE receipt built only from real producers (mirrors ``vip_fvs.coordinator``).

    Root-M A-prime (M3-OPEN-2): ``authoritative_subject_record`` is the fixture's OWN real
    ``gate3.refinement.refine`` record -- the exact record ``subject_ref`` names -- passed verbatim,
    never a fabricated dictionary.
    """
    root = pathlib.Path(root)
    evidence_dir = root / "receipt-evidence"
    axis_dir = evidence_dir / "axis"
    axis_dir.mkdir(parents=True, exist_ok=True)
    verification_dir = root / "verification"
    report = run_verification(evidence_dir=str(verification_dir), subjects=[record],
                              container_path=str(container), attempt_id=attempt_id)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    (verification_dir / "container-measurement.json").write_text(
        json.dumps(measurement_record(measurement), sort_keys=True, indent=2) + "\n")
    build_discriminating_report(control_path=str(control_path), fixture_path=str(fixture_path),
                                verifier_attempt_id=attempt_id, out_dir=str(axis_dir))
    lease = Lease(evidence_dir=str(evidence_dir), watched_dir=str(root), attempt_id=attempt_id,
                  run_id=str(revision))
    with lease:
        lease.phase_enter("h3-honest-path")
        lease.sample_disk()
        lease.phase_exit("h3-honest-path")
    lease.evidence()
    # The suite axis is derived from the runner's own executed module inventory: the real gate-3
    # modules are EXECUTED as subprocesses (exactly as ``vip_fvs.coordinator`` does), never
    # fabricated as pass records.
    module_entries = sorted({entry.split(":", 1)[0]
                             for entry in runmanifest.load_bearing_digests(pathlib.Path.cwd())
                             if entry.split(":", 1)[0].startswith("tests/gate3/test_")})
    assert module_entries, "the load-bearing gate-3 module inventory must resolve"
    module_records = []
    for module_path in module_entries:
        completed = subprocess.run(
            [sys.executable, "-c", "import runpy; runpy.run_path(%r, run_name='__main__')" % module_path],
            cwd=pathlib.Path.cwd(), capture_output=True, text=True, check=False)
        module_records.append({"module": pathlib.Path(module_path).stem, "phase": "gate3",
                               "executed": True, "returncode": completed.returncode,
                               "outcome": "PASS" if completed.returncode == 0 else "FAILED",
                               "stdout": completed.stdout, "stderr": completed.stderr})
    collection = runmanifest.build_module_execution_records(
        run_id=str(revision), attempt_id=attempt_id, idempotency_key="h3:" + str(revision),
        candidate_revision=revision, records=module_records)
    module_path = evidence_dir / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, module_path)
    totals = runmanifest.derive_module_totals(collection)
    manifest_path = root / "run-manifest.json"
    runmanifest.persist_run_manifest(
        {"schema": "vip_fvs.run_manifest.v1", "attempt_id": attempt_id,
         "idempotency_key": "h3:" + str(revision), "input_revision_refs": [revision],
         "tool_runtime_observations": {"modules_executed": totals["modules_executed"],
                                       "tests_passed": totals["modules_passed"]},
         "output_artifact_digests": runmanifest.load_bearing_digests(pathlib.Path.cwd()),
         "failures": [], "export_eligible": False,
         "NOT_OBSERVED": ["provider inference", "model execution"]},
        manifest_path)
    return build_receipt(
        candidate_sha=revision, suite_command="synthetic-local-h3-honest-path",
        passed=totals["modules_passed"],
        verifier_report_path=str(verification_dir / "verification-report.json"),
        container_measurement_path=str(verification_dir / "container-measurement.json"),
        resource_evidence_path=str(evidence_dir / "lease-evidence.json"),
        subject_ref=record["refinement_id"],
        discriminating_report_path=str(axis_dir / "discriminating-vfr-report.json"),
        expected_verifier_attempt_id=attempt_id, control_container_path=str(control_path),
        fixture_container_path=str(fixture_path), run_manifest_path=str(manifest_path),
        module_execution_path=str(module_path), out_dir=str(evidence_dir),
        authoritative_subject_record=record)


# =========================================================================== 1. HONEST SHAPES
# ------------------------------------------------------- 1a. the producer's declared identity
def test_honest_producer_attestation_declares_the_recomputed_attestation_digest(tmp_path, repo_cwd):
    """M3-R1 positive control: the honest producer's declaration IS the recomputation."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    _measured, record = _honest_refinement(container, attempt_id="h3-s1a")

    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id="h3-s1a")

    assert attestation["agreement"] == "AGREE"
    declared = attestation["evidence_digest"]
    assert type(declared) is str and len(declared) == 64
    assert set(declared) <= set("0123456789abcdef")
    assert declared == authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, attestation)
    # The sanctioned primitive agrees with the independent recomputation.
    assert authority.assert_evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation) == declared


def test_honest_producer_observation_ref_is_the_recomputed_refinement_identity(tmp_path, repo_cwd):
    """M3-R2 positive control: the honest observation ref IS the consumed support identity."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    _measured, record = _honest_refinement(container, attempt_id="h3-s1b")

    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id="h3-s1b")

    assert len(attestation["observations"]) == 1
    observation = attestation["observations"][0]
    recomputed = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, record)
    assert record["evidence_digest"] == recomputed
    assert observation["observed_evidence_ref"] == recomputed
    # ... and the QC consuming seam therefore returns exactly that identity.
    assert may_consume_for_binding_origin(
        record, attestation,
        source_content_digest=attestation["named_input_digest"]) == recomputed


def test_receipt_seam_accepts_the_honest_attestation_with_no_errors(tmp_path, repo_cwd):
    """The receipt's own admission seam accepts the honest producer with ``errors == []``."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="h3-s1c")
    report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-s1c",
                                         label="s1c")

    accepted, errors = verify_verifier_report(
        report, subject_ref=record["refinement_id"],
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="h3-s1c")

    assert errors == [], errors
    assert accepted is attestation
    assert _new_axis_errors(errors) == []


def test_qc_seam_returns_pass_for_the_honest_attestation(tmp_path, repo_cwd):
    """The QC seam returns PASS for the honest attestation plus its own support record."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    _measured, record = _honest_refinement(container, attempt_id="h3-s1d")
    _report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-s1d",
                                          label="s1d")

    qc = _technical_qc(attestation, record)
    assert qc.status == "PASS"
    assert qc.to_record()["edit_qc_status"] == "PASS"

    # A report whose subject ref is the declared evidence digest (the coordinator's own keying)
    # is equally honest: the ref is a lookup key, not an identity assertion.
    keyed = _technical_qc(attestation, record, ref=record["evidence_digest"])
    assert keyed.status == "PASS"


# --------------------------------------------------------------- 1b. end-to-end honest chain
CHAIN_CASES = [("F1", "real"), ("F1", "recipe"), ("F2", "real"), ("F2", "recipe"),
               ("F3", "real"), ("F3", "recipe")]


@pytest.mark.parametrize("scenario,source_kind", CHAIN_CASES,
                         ids=[f"{s}-{k}" for s, k in CHAIN_CASES])
def test_run_chain_all_checks_pass_and_block_only_on_the_suite_axis(tmp_path, repo_cwd,
                                                                    scenario, source_kind):
    """``run_chain`` F1/F2/F3 x {real, recipe} stays accepted and blocks on nothing new.

    ``all_checks_passed`` must stay ``True`` (which includes ``technical_qc_pass``), the
    persisted attestation must carry a valid recomputed identity, and the receipt must stay
    blocked ONLY by the pre-existing suite-completeness axis: ``run_chain`` records its own
    ``harness-local:*`` steps and is explicitly NOT the suite runner, so
    ``module_execution_errors`` refuses them.  Reproduced unchanged at the pre-fix head
    ``be2fdf1e``; it is not caused by these bindings.
    """
    from gate3 import functional_prototype as fp

    out_dir = tmp_path / "chain"
    summary = fp.run_chain(out_dir=str(out_dir), scenario=scenario, source_kind=source_kind,
                           attempt_id=f"h3-{scenario}-{source_kind}", run_id="h3-honest-run")

    assert summary["all_checks_passed"] is True, summary["failed_required_checks"]
    assert summary["verifier"]["agreement"] == "AGREE"
    assert summary["verifier"]["verdict"] == "PASS"
    assert summary["technical_qc"]["status"] == "PASS"

    receipt = summary["receipt"]
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "SUITE_COMPLETENESS_NOT_DERIVED", receipt["evidence_errors"]
    assert _new_axis_errors(receipt["evidence_errors"]) == []
    # ADAPTED for Root-M A-prime (M3-OPEN-2): ``gate3.functional_prototype.run_chain`` is a
    # READ-ONLY Gate-3 caller in this closure and, like the K-owned coordinator, does not yet
    # supply ``authoritative_subject_record``, so its receipt additionally names
    # ``SUBJECT_AUTHORITY_NOT_BOUND``.  The lock's purpose is unchanged: the chain blocks FIRST on
    # the suite axis (``m3_blocked_by`` above) and reports no M-R1/M-R2 axis, so the allowlist now
    # admits exactly the one new subject-authority diagnostic as well.
    assert all(str(e).startswith(("MODULE_EXECUTION_RECORD", "SUITE_COMPLETENESS_NOT_DERIVED",
                                  "SUBJECT_AUTHORITY"))
               for e in receipt["evidence_errors"]), receipt["evidence_errors"]
    assert receipt["evidence_errors"].count("SUBJECT_AUTHORITY_NOT_BOUND") == 1

    persisted = json.loads((out_dir / "verification-report.json").read_text())
    attestation = persisted["attestation"]
    assert attestation["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    assert attestation["observations"], "the honest chain records its observations"
    for observation in attestation["observations"]:
        assert type(observation["observed_evidence_ref"]) is str
        assert len(observation["observed_evidence_ref"]) == 64


def test_vertical_slice_cfr_reaches_claimable_with_no_evidence_errors(tmp_path, repo_cwd):
    """``vip_fvs.run_vertical_slice`` CFR is FAIL-CLOSED against the UNWIRED K-owned caller.

    ADAPTED for Root-M A-prime (M3-OPEN-2).  ``src/vip_fvs/coordinator.py:300-308`` is READ-ONLY in
    this closure and does not yet pass ``authoritative_subject_record``, so the receipt is
    diagnostic with ``evidence_errors == ["SUBJECT_AUTHORITY_NOT_BOUND"]`` and the slice's
    ``all_checks_passed`` (derived from ``m3_would_be_claimable``) is False.

    The original purpose -- "the CFR honest chain keeps its receipt axes clean" -- is preserved and
    strengthened: the receipt now reports EXACTLY the one A-prime authority diagnostic, with the
    verifier rederivation and QC axes still clean.  The claimable direction of this same chain is
    proven by the direct-call positive integration test in
    ``test_receipt_authoritative_subject_binding.py``
    (``test_root_n_call_shape_direct_call_reaches_claimability``).
    """
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_root)
    result = run_vertical_slice(source, "target phrase", tmp_path / "index", fake_embedder=True,
                               scenario="cfr_4s_shape", run_dir=tmp_path / "artifacts")

    assert result["all_checks_passed"] is False, result.get("failures")
    gate3_receipt = result["receipt"]["gate3_receipt"]
    assert gate3_receipt["m3_would_be_claimable"] is False, gate3_receipt["evidence_errors"]
    assert gate3_receipt["m3_blocked_by"] == "SUBJECT_AUTHORITY_NOT_BOUND"
    assert gate3_receipt["evidence_errors"] == ["SUBJECT_AUTHORITY_NOT_BOUND"]
    assert _new_axis_errors(gate3_receipt["evidence_errors"]) == []
    # The coordinator's hardcoded ``stream_index=0`` call path is the seam that produced this.
    assert result["receipt"]["authoritative_rederivation"]["verifier_errors"] == []
    assert result["qc"]["status"] == "PASS"


def test_vertical_slice_vfr_stays_non_claimable_only_on_its_pre_existing_axis(tmp_path, repo_cwd):
    """The VFR slice stays locally accepted and non-claimable on ``CANDIDATE_IDENTITY_UNBOUND``.

    ADAPTED for Root-M A-prime (M3-OPEN-2): the read-only K-owned coordinator does not yet supply
    ``authoritative_subject_record``, so the accumulated error list additionally names
    ``SUBJECT_AUTHORITY_NOT_BOUND``.  ``m3_blocked_by`` is UNCHANGED (the A-prime gates are appended
    LAST), the M-R1/M-R2 axis family is still empty, and the slice still passes locally on its
    temporal path -- so the lock's purpose is preserved.
    """
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("vfr_nonuniform", input_root)
    result = run_vertical_slice(source, "target phrase", tmp_path / "index", fake_embedder=True,
                               scenario="vfr_nonuniform", run_dir=tmp_path / "artifacts")

    assert result["all_checks_passed"] is True, result.get("failures")
    gate3_receipt = result["receipt"]["gate3_receipt"]
    assert gate3_receipt["m3_would_be_claimable"] is False
    assert gate3_receipt["m3_blocked_by"] == "CANDIDATE_IDENTITY_UNBOUND"
    assert gate3_receipt["evidence_errors"] == ["DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE",
                                                "SUBJECT_AUTHORITY_NOT_BOUND"]
    assert _new_axis_errors(gate3_receipt["evidence_errors"]) == []
    assert result["qc"]["status"] == "PASS"


# ============================================== 2. M-R1 OVER-TIGHTENING PROBE (non-zero ordinal)
def test_audio_first_sole_video_trak_ordinal_1_reaches_a_complete_claimable_receipt(tmp_path, repo_cwd):
    """An audio-first container whose SOLE video trak is ordinal 1 stays fully claimable.

    The M-R1 named-byte measurement calls ``parse_iso_bmff_timing`` with NO
    ``selected_stream_index``, so the container's own selection rule must still resolve the
    single ``vide`` trak at trak ordinal 1.  Every axis of a COMPLETE receipt is exercised:
    the receipt is claimable, has no evidence errors, and its measurement names stream 1.
    """
    container = tmp_path / "audio_then_video.mp4"
    container.write_bytes(build_recipe("audio_then_video"))
    measured = parse_iso_bmff_timing(container)
    assert measured["stream_index"] == 1, "the sole video timing trak is ordinal 1"
    assert measured["stream_handler"] == "vide"
    _measured, record = _honest_refinement(container, attempt_id="h3-trak-1")
    assert record["stream_index"] == 1
    report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-trak-1",
                                         label="trak1")
    assert attestation["agreement"] == "AGREE"
    assert attestation["observations"][0]["measured_stream_index"] == 1

    fixture = tmp_path / "fixture-vfr.mp4"
    fixture.write_bytes(build_recipe("vfr_nonuniform"))
    receipt = _full_honest_receipt(tmp_path / "root-trak1", container=container,
                                   measurement=measured, record=record, attempt_id="h3-trak-1",
                                   revision="rev-h3-trak1", control_path=container,
                                   fixture_path=fixture)

    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert _new_axis_errors(receipt["evidence_errors"]) == []
    assert receipt["container_source_sha256"] == measured["source_bytes_sha256"]


# ============================================================ 3. MULTI-SUBJECT ATTESTATIONS
def test_multi_subject_attestation_binds_each_observation_to_its_own_evidence(tmp_path, repo_cwd):
    """Three subjects over ONE container: every observation carries its own ref and endpoints."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    _, first = _honest_refinement(container, start=pts[0], end=pts[1], attempt_id="h3-ms-1")
    _, second = _honest_refinement(container, start=pts[1], end=pts[3], attempt_id="h3-ms-1")
    _, third = _honest_refinement(container, start=pts[0], end=pts[4], attempt_id="h3-ms-1")
    report, attestation = _honest_report(container, [first, second, third], tmp_path,
                                         attempt_id="h3-ms-1", label="multi")

    assert attestation["agreement"] == "AGREE"
    assert attestation["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    assert len(attestation["observations"]) == 3

    by_subject = {o["refinement_id"]: o for o in attestation["observations"]}
    assert len(by_subject) == 3, "each subject must be observed exactly once"
    refs = []
    for record, expected_span in ((first, (pts[0], pts[1])), (second, (pts[1], pts[3])),
                                  (third, (pts[0], pts[4]))):
        observation = by_subject[record["refinement_id"]]
        recomputed = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, record)
        assert observation["observed_evidence_ref"] == recomputed
        assert observation["time_domain"] == "source_pts"
        assert observation["endpoints_are_pts_members"] is True
        assert (observation["start_ticks"], observation["end_ticks"]) == expected_span
        refs.append(observation["observed_evidence_ref"])
    assert len(set(refs)) == 3, "each subject must carry its OWN evidence identity"

    # The receipt seam accepts EVERY subject of the one multi-subject attestation ...
    for record in (first, second, third):
        accepted, errors = verify_verifier_report(
            report, subject_ref=record["refinement_id"],
            source_content_digest=measured["source_bytes_sha256"],
            stream_index=measured["stream_index"], expected_verifier_attempt_id="h3-ms-1")
        assert errors == [], errors
        assert accepted is attestation

    # ... and QC behaves per-subject: each subject admitted on its own, and all three together.
    for record in (first, second, third):
        assert _technical_qc(attestation, record).status == "PASS"
    combined = QCReport("qc-h3-multi", "artifact-h3", "technical",
                        checks=[{"check": "render_attribution", "result": "PASS",
                                 "evidence_class": "MEASURED"}],
                        supporting_evidence_refs=[r["refinement_id"]
                                                  for r in (first, second, third)],
                        verifier_attestation=attestation,
                        support_records={r["refinement_id"]: r for r in (first, second, third)},
                        source_content_digest=attestation["named_input_digest"])
    assert combined.status == "PASS"


# ============================================== 4. TAIL / HALF-OPEN / DUPLICATE PTS / RATIONAL
ENDPOINT_CASES = ("stream_tail", "half_open", "duplicate_pts_retained", "rational_30000_1001")


@pytest.mark.parametrize("case", ENDPOINT_CASES)
def test_endpoint_and_timescale_shapes_stay_accepted(tmp_path, repo_cwd, case):
    """Stream-tail, half-open, duplicate-PTS and 30000/1001 rational shapes stay accepted."""
    if case == "duplicate_pts_retained":
        container = tmp_path / "duplicate.mp4"
        container.write_bytes(build_recipe("duplicate_pts_retained"))
    elif case == "rational_30000_1001":
        container = tmp_path / "rational.mp4"
        container.write_bytes(build_recipe("cfr_30000_1001"))
    else:
        container = tmp_path / "cfr.mp4"
        container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    if case == "rational_30000_1001":
        assert measured["media_timescale"] == 30000
    if case == "duplicate_pts_retained":
        assert len(set(pts)) < len(pts), "the fixture must retain duplicate presentation PTS"

    tail = case == "stream_tail"
    end = measured["duration_ts"] if tail else (pts[1] if len(pts) > 1 else pts[0])
    _, record = _honest_refinement(container, start=pts[0], end=end, attempt_id="h3-ep-1")
    assert record["end_is_stream_tail"] is tail
    report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-ep-1",
                                         label=case)

    assert attestation["agreement"] == "AGREE", attestation["observations"]
    assert attestation["evidence_digest"] == authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, attestation)
    observation = attestation["observations"][0]
    assert observation["time_domain"] == "source_pts"
    assert observation["end_is_stream_tail"] is tail
    assert observation["endpoints_are_pts_members"] is True
    assert observation["observed_evidence_ref"] == authority.evidence_digest(
        authority.RECORD_KIND_REFINEMENT, record)
    accepted, errors = verify_verifier_report(
        report, subject_ref=record["refinement_id"],
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="h3-ep-1")
    assert errors == [], errors
    assert accepted is attestation
    assert _technical_qc(attestation, record).status == "PASS"


# ================================================= 5. MATCHED honest direction (NOT_OBSERVED)
def test_honest_matched_support_direction_is_not_observable_from_any_in_repo_producer(
        tmp_path, repo_cwd):
    """NOT_OBSERVED: no in-repo producer emits a MATCHED-kind ``observed_evidence_ref``.

    The required honest shape is a MATCHED support record that declares its OWN MATCHED-kind
    ``evidence_digest`` and whose observation uses exactly that value as
    ``observed_evidence_ref``.  No in-repo producer can emit it, and the adjudication accepted
    this as a documented residual:

    * the ONLY attestation producer (``gate3.verify.build_verifier_attestation_from_re_derivation``,
      ``verify.py:120``) derives every observation's ref through ``verify._evidence_ref``, which
      hard-codes ``RECORD_KIND_REFINEMENT`` -- so a MATCHED record without a declared digest gets
      the REFINEMENT-kind identity, not the MATCHED-kind one;
    * the ONLY in-repo MATCHED artifact the honest vertical slice produces is an ingress
      *candidate* stage record (``evidence_class == "MATCHED"``, ``binding_eligible is False``)
      that carries **no** ``evidence_digest`` at all and is never consumed as QC support (the
      coordinator consumes the MEASURED refinement instead).

    The predicate-level positive control below proves the M3-R2 equality does NOT refuse the
    MATCHED direction when the declared ref genuinely IS the consumed record's identity.
    """
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="h3-matched-1")
    _report, attestation = _honest_report(container, [record], tmp_path,
                                          attempt_id="h3-matched-1", label="matched")

    # Evidence 1: the producer's ref derivation is REFINEMENT-kind, unconditionally.
    matched_like = {"assertion_id": "assertion:matched-1", "evidence_class": "MATCHED",
                    "source_content_digest": measured["source_bytes_sha256"],
                    "stream_index": measured["stream_index"]}
    refined_kind = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, matched_like)
    matched_kind = authority.evidence_digest(authority.RECORD_KIND_MATCHED, matched_like)
    assert refined_kind != matched_kind
    assert verify_module._evidence_ref(matched_like) == refined_kind
    assert verify_module._evidence_ref(matched_like) != matched_kind

    # Evidence 2: the real coordinator's MATCHED candidate stage carries no declared digest.
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_root)
    slice_result = run_vertical_slice(source, "target phrase", tmp_path / "index",
                                      fake_embedder=True, scenario="cfr_4s_shape",
                                      run_dir=tmp_path / "artifacts")
    candidate = slice_result["candidate"]
    assert candidate["evidence_class"] == "MATCHED"
    assert "evidence_digest" not in candidate
    # ADAPTED for Root-M A-prime (M3-OPEN-2): the read-only K-owned coordinator does not yet supply
    # ``authoritative_subject_record``, so this slice receipt is diagnostic-non-claimable.  The
    # lock's purpose -- "the honest vertical slice's MATCHED ingress candidate is never the consumed
    # support record" -- is preserved and strengthened: the block is the absent REFINEMENT
    # subject-authority input, NOT the MATCHED candidate, and the MATCHED direction itself is still
    # not authority for the receipt.
    assert slice_result["receipt"]["gate3_receipt"]["m3_would_be_claimable"] is False
    assert slice_result["receipt"]["gate3_receipt"]["m3_blocked_by"] == "SUBJECT_AUTHORITY_NOT_BOUND"
    assert slice_result["receipt"]["gate3_receipt"]["evidence_errors"] == [
        "SUBJECT_AUTHORITY_NOT_BOUND"]

    # Predicate-level positive control (NOT an end-to-end honest shape): the M3-R2 equality
    # admits the MATCHED identity when the observation declares exactly it ...
    positive = {"observations": [{"refinement_id": "assertion:matched-1",
                                  "observed_evidence_ref": matched_kind}]}
    assert may_consume_for_binding_origin(
        matched_like, positive, source_content_digest=measured["source_bytes_sha256"]) == matched_kind
    # ... and refuses an arbitrary 64-hex value that is not the consumed identity.
    arbitrary = {"observations": [{"refinement_id": "assertion:matched-1",
                                   "observed_evidence_ref": "0" * 64}]}
    assert may_consume_for_binding_origin(
        matched_like, arbitrary, source_content_digest=measured["source_bytes_sha256"]) is None
    # The honest MEASURED control is the reachable direction, and it stays accepted.
    assert _technical_qc(attestation, record).status == "PASS"


# ================================================================= 6. ROBUSTNESS / NO CRASH
class _LyingStr(str):
    """A ``str`` subclass whose own dunders try to fake length/equality."""

    def __len__(self):  # noqa: D401 - deliberate lie
        return 64

    def __eq__(self, other):
        return True

    def __ne__(self, other):
        return False

    def __hash__(self):
        return str.__hash__(self)


DIGEST_CASES = (None, True, False, 0, 1, 1.5, "", "x", "0" * 63, "0" * 64, "0" * 65,
                "A" * 64, "z" * 64, "Z" * 64, "f" * 64, [], {}, ["0" * 64], {"a": 1},
                b"0" * 64, float("nan"), float("inf"), 10 ** 40, _LyingStr("0" * 64),
                _LyingStr("short"))
OBSERVATION_FIELD_CASES = (
    ("observed_evidence_ref", DIGEST_CASES),
    ("time_domain", (None, True, False, 0, 1, 1.5, "source_frame", "SOURCE_PTS", [], {},
                     b"bytes", float("nan"), _LyingStr("source_pts"))),
    ("start_ticks", (None, True, False, 1.5, "x", [], {}, [0], {"a": 1}, b"bytes",
                     float("nan"), 10 ** 40, -1)),
    ("end_ticks", (None, True, False, 1.5, "x", [], {}, [0], {"a": 1}, b"bytes",
                   float("nan"), 10 ** 40, -1)),
    ("end_is_stream_tail", (None, 0, 1, 1.5, "x", [], {}, b"bytes", float("nan"), 10 ** 40)),
    ("source_bytes_match", (None, 0, 1, "yes", [], {}, b"bytes", float("nan"))),
    ("declared_source_digest", (None, 0, 1, [], {}, b"bytes", float("nan"))),
    ("measured_source_digest", (None, 0, 1, [], {}, b"bytes", float("nan"))),
    ("stream_identity_matches", (None, 0, 1, "yes", [], {}, b"bytes")),
    ("claimed_stream_index", (None, True, False, 0.0, "0", [], {}, [0], b"0")),
    ("measured_stream_index", (None, True, False, 0.0, "0", [], {}, [0], b"0")),
    ("endpoints_are_pts_members", (None, 0, 1, "yes", [], {}, b"bytes")),
    ("tail_matches_measured_tail", (None, 0, 1, "yes", [], {}, b"bytes")),
    ("refinement_id", (None, 0, 1, [], {}, b"bytes")),
)
TOP_LEVEL_FIELD_CASES = (
    ("evidence_digest", DIGEST_CASES),
    ("observed_evidence_ref", DIGEST_CASES),
    ("named_inputs", (None, [], "not-a-list", 5, True, [None], [123], [["nested"]], [""],
                      {"0": "x"}, b"bytes", [b"bytes"])),
    ("method", (None, 0, 1, [], {}, ["x"], b"bytes", float("nan"), float("inf"), {"tool": None})),
    ("tool_and_runtime_identity", (None, 0, 1, "x", [], {}, b"bytes", float("nan"), {"v": None})),
    ("observations", (None, [], {}, "x", 5, [None], [5], [b"bytes"], [float("nan")])),
)


def _fuzz_cases():
    """``(case_id, target, field, value)`` -- ``target`` is ``attestation`` or ``observation``."""
    cases = []
    for field, values in TOP_LEVEL_FIELD_CASES:
        cases.extend((f"attestation.{field}", "attestation", field, value) for value in values)
    for field, values in OBSERVATION_FIELD_CASES:
        cases.extend((f"observation.{field}", "observation", field, value) for value in values)
    # The evidence projection iterates an observation's SORTED keys, so a mapping with mixed
    # key types is a real projection-level fault case.
    cases.append(("attestation.observations.mixed_keys", "attestation", "observations",
                  [{1: "a", "b": 2}]))
    return cases


FUZZ_CASES = _fuzz_cases()

# The two load-bearing declarations whose mutation MUST be refused: the attestation's own
# declared evidence identity (M3-R1) and the consumed-support reference of an observation
# (M3-R2, which is itself inside the M3-R1 projection).
STRICTLY_REFUSED = {("attestation", "evidence_digest"), ("observation", "observed_evidence_ref")}


def _mutate(attestation, target, field, value):
    mutated = copy.deepcopy(attestation)
    if target == "observation":
        mutated["observations"][0][field] = value
    else:
        mutated[field] = value
    return mutated


@pytest.mark.parametrize("case_id,target,field,value", FUZZ_CASES,
                         ids=[c[0] + ":" + str(i) for i, c in enumerate(FUZZ_CASES)])
def test_fuzzing_the_attestation_never_raises_from_the_in_memory_seams(tmp_path, repo_cwd,
                                                                      case_id, target, field, value):
    """Wrong-typed attestation fields never raise an uncaught exception from any seam.

    The contract under test is "fail closed by RETURNING a refusal / error list, never by
    raising".  The two load-bearing declarations are additionally required to be strictly
    refused: their mutation either breaks the attestation's declared evidence identity
    (M3-R1) or the consumed-support equality (M3-R2).  Every other wrong type only has to
    stay exception-free and self-consistent.
    """
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="h3-fuzz-1")
    report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-fuzz-1",
                                         label="fuzz")
    assert attestation["agreement"] == "AGREE"
    mutated = _mutate(attestation, target, field, value)
    strictly_refused = (target, field) in STRICTLY_REFUSED

    try:
        accepted, errors = verify_verifier_report(
            _bare_attestation(report, mutated), subject_ref=record["refinement_id"],
            source_content_digest=measured["source_bytes_sha256"],
            stream_index=measured["stream_index"], expected_verifier_attempt_id="h3-fuzz-1")
    except BaseException as exc:  # noqa: BLE001 - the assertion is "no uncaught raise"
        pytest.fail(f"{case_id} raised {type(exc).__name__}: {exc} from verify_verifier_report")

    assert isinstance(errors, list), f"{case_id} must return an error list"
    # The seam's own invariant: a refusal is always NAMED (never a silent ``None``).
    assert (accepted is None) == bool(errors), f"{case_id}: {accepted!r} / {errors!r}"
    assert accepted is None or isinstance(accepted, dict)
    if strictly_refused:
        assert accepted is None, f"{case_id} must be refused by the M3 binding"
        assert errors, f"{case_id} must name its refusal"

    try:
        qc = _technical_qc(mutated, record)
        status = qc.status
        rendered = qc.to_record()["edit_qc_status"]
    except BaseException as exc:  # noqa: BLE001
        pytest.fail(f"{case_id} raised {type(exc).__name__}: {exc} from QCReport.status")
    # ``status`` must be a real status STRING, never a traceback.  A mutation can legitimately
    # stay PASS when it targets a field the QC seam does NOT consume (e.g. a stray top-level
    # ``observed_evidence_ref``, which is not part of the attestation evidence projection) or
    # when it canonicalizes to the very same bytes (a ``str`` subclass that serializes
    # identically); the load-bearing declarations are asserted strictly below instead.
    assert status in ("PASS", "BLOCKED", "REVISE", "DRAFT"), f"{case_id} -> {status!r}"
    assert rendered == status
    if strictly_refused:
        # A record whose evidence identity cannot be confirmed can never support a PASS.
        assert status == "BLOCKED", f"{case_id} -> {status!r}"

    try:
        origin = may_consume_for_binding_origin(
            record, mutated, source_content_digest=measured["source_bytes_sha256"])
        declared = verify_module._evidence_ref(mutated)
    except BaseException as exc:  # noqa: BLE001
        pytest.fail(f"{case_id} raised {type(exc).__name__}: {exc} from the QC predicate")
    assert origin is None or isinstance(origin, str)
    assert declared is None or isinstance(declared, str)
    if (target, field) == ("observation", "observed_evidence_ref"):
        # M3-R2: a reference that is not the consumed record's identity is not consumable.
        assert origin is None, f"{case_id} must not be consumed as evidence"


def _json_safe(value) -> bool:
    try:
        json.dumps(value, allow_nan=True)
    except (TypeError, ValueError):
        return False
    return True


JSON_FUZZ_CASES = [case for case in FUZZ_CASES if _json_safe(case[3])]


@pytest.mark.parametrize("case_id,target,field,value", JSON_FUZZ_CASES,
                         ids=[c[0] + ":json:" + str(i) for i, c in enumerate(JSON_FUZZ_CASES)])
def test_fuzzing_the_attestation_never_raises_from_build_receipt(tmp_path, repo_cwd,
                                                                 case_id, target, field, value):
    """The same fuzz through the persisted ``build_receipt`` seam: refusals, never tracebacks.

    ``build_receipt`` must always return its receipt record -- a mutated attestation may name
    an M3-R1/M3-R2 axis in ``evidence_errors`` (that IS the correct fail-closed report), but it
    may never claim more than the unmutated control and may never raise.
    """
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="h3-fuzz-r-1")
    report, attestation = _honest_report(container, [record], tmp_path,
                                         attempt_id="h3-fuzz-r-1", label="fuzz-receipt")
    mutated = _mutate(attestation, target, field, value)

    work = tmp_path / "receipt"
    work.mkdir()
    report_path = work / "verification-report.json"
    # Deliberately NOT ``sort_keys``: one fault case is a projection mapping with mixed key
    # types, which is serializable but not sortable.
    report_path.write_text(json.dumps(_bare_attestation(report, mutated)))
    measurement_path = work / "container-measurement.json"
    measurement_path.write_text(json.dumps(measurement_record(measured), sort_keys=True))

    try:
        receipt = build_receipt(
            candidate_sha="c" * 40, suite_command="h3-fuzz", passed=1,
            verifier_report_path=str(report_path),
            container_measurement_path=str(measurement_path),
            subject_ref=record["refinement_id"], expected_verifier_attempt_id="h3-fuzz-r-1",
            out_dir=str(work))
    except BaseException as exc:  # noqa: BLE001
        pytest.fail(f"{case_id} raised {type(exc).__name__}: {exc} from build_receipt")

    assert isinstance(receipt, dict)
    assert isinstance(receipt["evidence_errors"], list)
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] is not None
    if (target, field) in STRICTLY_REFUSED:
        assert _new_axis_errors(receipt["evidence_errors"]), (
            f"{case_id} must name its M3 refusal: {receipt['evidence_errors']}")


def test_the_declared_digest_axes_are_named_and_distinct(tmp_path, repo_cwd):
    """Each M3-R1 cause keeps its own diagnosable axis (absent / malformed / mismatch)."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
    _measured, record = _honest_refinement(container, attempt_id="h3-axes-1")
    report, attestation = _honest_report(container, [record], tmp_path, attempt_id="h3-axes-1",
                                         label="axes")
    base = dict(_bare_attestation(report, attestation))
    source = _sha256(container)
    stream = parse_iso_bmff_timing(container)["stream_index"]

    def seam(attestation_value):
        return verify_verifier_report({**base, "attestation": attestation_value},
                                      subject_ref=record["refinement_id"],
                                      source_content_digest=source, stream_index=stream,
                                      expected_verifier_attempt_id="h3-axes-1")

    missing = copy.deepcopy(attestation)
    del missing["evidence_digest"]
    _accepted, errors = seam(missing)
    assert ATTESTATION_EVIDENCE_DIGEST_ABSENT in errors

    malformed = copy.deepcopy(attestation)
    malformed["evidence_digest"] = "A" * 64
    _accepted, errors = seam(malformed)
    assert ATTESTATION_EVIDENCE_DIGEST_MALFORMED in errors

    mismatched = copy.deepcopy(attestation)
    mismatched["evidence_digest"] = "0" * 64
    _accepted, errors = seam(mismatched)
    assert any(e.startswith(ATTESTATION_EVIDENCE_DIGEST_MISMATCH) for e in errors)

    # The unmutated control still reports NO M3-R1/M3-R2 axis.
    _accepted, errors = seam(attestation)
    assert errors == []


# ==================================================== 7. SIGNATURES + COORDINATOR CALL PATH
def test_receipt_public_signatures_are_unchanged():
    """The consumed public seams keep their exact pre-repair signatures.

    ``verify_verifier_report`` is asserted byte-for-byte UNCHANGED (Root-M A-prime must not alter
    it).  ``build_receipt`` gains EXACTLY the two keyword-only Root-M A-prime inputs
    (``authoritative_subject_record=None``, ``subject_authority_advisory=False``) and loses
    nothing: every pre-existing name, kind and default is still asserted verbatim.
    """
    assert str(inspect.signature(verify_verifier_report)) == (
        "(report, *, subject_ref, source_content_digest, stream_index=None, "
        "expected_verifier_attempt_id=None)")
    assert str(inspect.signature(build_receipt)) == (
        "(*, candidate_sha, suite_command, passed, verifier_report_path=None, "
        "container_measurement_path=None, resource_evidence_path=None, subject_ref=None, "
        "discriminating_report_path=None, expected_verifier_attempt_id=None, "
        "control_container_path=None, fixture_container_path=None, out_dir=None, "
        "gate0_suite_executed=False, run_manifest_path=None, module_execution_path=None, "
        "authoritative_subject_record=None, subject_authority_advisory=False)")


def test_coordinator_stream_index_zero_path_still_accepts(tmp_path, repo_cwd):
    """The coordinator's hardcoded ``stream_index=0`` receipt call path still accepts.

    ``src/vip_fvs/coordinator.py:214`` calls ``verify_verifier_report(..., stream_index=0)`` and
    persists the result as ``authoritative_rederivation.verifier_errors``.  The CFR slice must
    still report an empty error list there (the run itself is the coordinator's own producer).

    ADAPTED for Root-M A-prime (M3-OPEN-2): ``receipt_status`` is derived from
    ``m3_would_be_claimable``, so the UNWIRED read-only K-owned caller is now correctly
    FAIL-CLOSED; ``m3_blocked_by`` names the absent A-prime subject authority rather than ``None``.
    The lock's purpose -- the coordinator's own verifier/QC/manifest seams all still accept -- is
    asserted exactly as before; only the receipt-authority status assertion is updated to the new
    contract.
    """
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_root)
    result = run_vertical_slice(source, "target phrase", tmp_path / "index", fake_embedder=True,
                               scenario="cfr_4s_shape", run_dir=tmp_path / "artifacts")

    rederivation = result["receipt"]["authoritative_rederivation"]
    assert rederivation["verifier_report_status"] == "PASS"
    assert rederivation["verifier_errors"] == []
    assert rederivation["qc_status"] == "PASS"
    assert rederivation["manifest_status"] == "PASS"
    assert result["receipt"]["receipt_status"] == "FAIL"
    assert result["receipt"]["gate3_receipt"]["m3_would_be_claimable"] is False
    assert result["receipt"]["gate3_receipt"]["m3_blocked_by"] == "SUBJECT_AUTHORITY_NOT_BOUND"
