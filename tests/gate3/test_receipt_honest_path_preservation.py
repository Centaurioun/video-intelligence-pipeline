"""Honest-path preservation locks for the M-R1/M-R2 named-byte receipt binding.

Lane H-M (read-only falsification: over-tightening).  The M-R1/M-R2 remediation made
``gate3.receipt`` independently measure ``att["named_inputs"][0]`` with
``parse_iso_bmff_timing`` (NO ``selected_stream_index``) and rederive presentation-PTS
endpoint membership from the four observation fields ``time_domain``/``start_ticks``/
``end_ticks``/``end_is_stream_tail``.

This module attacks the OPPOSITE direction from the forgery lane: every test below builds
an HONEST shape from the REAL producers --

* ``gate3.functional_prototype.run_chain`` (F1/F2/F3 x real/recipe),
* ``vip_fvs.run_vertical_slice`` (``cfr_4s_shape`` / ``vfr_nonuniform``),
* ``gate3.refinement.refine`` + ``gate3.verify.run_verification`` /
  ``build_verifier_attestation_from_re_derivation`` + ``gate3.receipt.build_receipt``,

-- and locks that it stays accepted / claimable.  Nothing here hand-authors an attestation
and calls it honest: every attestation is produced by ``gate3.verify`` and every
refinement by ``gate3.refinement``.  The only deliberately mutated objects are in the
robustness test, whose assertion is "no uncaught exception", never "the refusal is right".

All containers are locally generated synthetic ISO-BMFF (``gate3.fixturegen`` /
``local-ffmpeg``) written under ``tmp_path``; no protected/archive media, provider, model,
network or export path is touched.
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
from gate3.fixturegen import build_mp4, build_recipe
from gate3.lease import Lease
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import build_verifier_attestation_from_re_derivation, run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOL_IDENTITY = {"name": "gate3-honest-path-lock", "version": "1"}

# The two M-R1/M-R2 axis families.  An honest shape must never be refused by one of these;
# any pre-existing unrelated block (e.g. the harness not being the suite runner) may remain.
M_R1_M_R2_AXIS_PREFIXES = ("NAMED_BYTE_STREAM_BINDING_NOT_ESTABLISHED",
                           "NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY",
                           "NAMED_BYTE_DIGEST_NOT_THE_ATTESTATION_INPUT_IDENTITY",
                           "NAMED_BYTE_STREAM_IDENTITY_UNMEASURED",
                           "NAMED_BYTE_STREAM_IDENTITY_MISMATCH",
                           "MEASUREMENT_STREAM_INDEX_NOT_THE_NAMED_BYTE_STREAM",
                           "ENDPOINT_MEMBERSHIP")


def _sha256(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _new_m_axis_errors(errors) -> list[str]:
    """The M-R1/M-R2 axes present in an error list (empty for every honest shape)."""
    return [e for e in (errors or [])
            if any(str(e).startswith(prefix) for prefix in M_R1_M_R2_AXIS_PREFIXES)]


# --------------------------------------------------------------------------- real producers
def _honest_refinement(path, *, start=None, end=None, attempt_id="hm-honest-1"):
    """A binding-eligible refinement measured from the named bytes by ``gate3.refinement``."""
    measured = parse_iso_bmff_timing(path)
    pts = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(pts))
    record = refine(table,
                    (pts[0] if start is None else start, pts[1] if end is None else end),
                    attempt_id=attempt_id, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="hm-honest-rev-1",
                    source_content_digest=measured["source_bytes_sha256"],
                    stream_index=measured["stream_index"], container_path=str(path))
    assert is_binding_eligible(record) is True, record
    return measured, record


def _honest_report(path, records, *, attempt_id, tmp_path, label):
    """The persisted verifier report + consumed attestation from the real verifier."""
    report = run_verification(evidence_dir=str(pathlib.Path(tmp_path) / ("verification-" + label)),
                              subjects=list(records), container_path=str(path),
                              attempt_id=attempt_id)
    return report, report["attestation"]


def _seam(path, report, *, subject_ref, attempt_id, stream_index):
    """Run the receipt's own binding seam over a producer attestation (no mutation)."""
    return verify_verifier_report(report, subject_ref=subject_ref,
                                  source_content_digest=_sha256(path),
                                  stream_index=stream_index,
                                  expected_verifier_attempt_id=attempt_id)


def _full_honest_receipt(root, *, container, measurement, subject_ref, attempt_id, revision,
                         control_path, fixture_path):
    """A COMPLETE receipt built only from real producers (mirrors ``vip_fvs.coordinator``).

    Root-M A-prime (M3-OPEN-2): ``authoritative_subject_record`` is the fixture's OWN real
    ``gate3.refinement.refine`` record -- the exact record ``subject_ref`` names -- passed verbatim.
    """
    root = pathlib.Path(root)
    evidence_dir = root / "receipt-evidence"
    axis_dir = evidence_dir / "axis"
    axis_dir.mkdir(parents=True, exist_ok=True)
    verification_dir = root / "verification"
    report = run_verification(evidence_dir=str(verification_dir), subjects=[subject_ref["record"]],
                             container_path=str(container), attempt_id=attempt_id)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    (verification_dir / "container-measurement.json").write_text(
        json.dumps(measurement_record(measurement), sort_keys=True, indent=2) + "\n")
    build_discriminating_report(control_path=str(control_path), fixture_path=str(fixture_path),
                                verifier_attempt_id=attempt_id, out_dir=str(axis_dir))
    lease = Lease(evidence_dir=str(evidence_dir), watched_dir=str(root), attempt_id=attempt_id,
                  run_id=str(revision))
    with lease:
        lease.phase_enter("honest-path")
        lease.sample_disk()
        lease.phase_exit("honest-path")
    lease.evidence()
    # The authoritative runner's own inventory/module evidence: the real gate3 test modules are
    # EXECUTED (as the coordinator does), never fabricated as pass records.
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
        run_id=str(revision), attempt_id=attempt_id, idempotency_key="hm:" + str(revision),
        candidate_revision=revision, records=module_records)
    module_path = evidence_dir / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, module_path)
    totals = runmanifest.derive_module_totals(collection)
    manifest_path = root / "run-manifest.json"
    runmanifest.persist_run_manifest(
        {"schema": "vip_fvs.run_manifest.v1", "attempt_id": attempt_id,
         "idempotency_key": "hm:" + str(revision), "input_revision_refs": [revision],
         "tool_runtime_observations": {"modules_executed": totals["modules_executed"],
                                       "tests_passed": totals["modules_passed"]},
         "output_artifact_digests": runmanifest.load_bearing_digests(pathlib.Path.cwd()),
         "failures": [], "export_eligible": False,
         "NOT_OBSERVED": ["provider inference", "model execution"]},
        manifest_path)
    return build_receipt(
        candidate_sha=revision, suite_command="synthetic-local-honest-path-lock",
        passed=totals["modules_passed"],
        verifier_report_path=str(verification_dir / "verification-report.json"),
        container_measurement_path=str(verification_dir / "container-measurement.json"),
        resource_evidence_path=str(evidence_dir / "lease-evidence.json"),
        subject_ref=subject_ref["record"]["refinement_id"],
        discriminating_report_path=str(axis_dir / "discriminating-vfr-report.json"),
        expected_verifier_attempt_id=attempt_id, control_container_path=str(control_path),
        fixture_container_path=str(fixture_path), run_manifest_path=str(manifest_path),
        module_execution_path=str(module_path), out_dir=str(evidence_dir),
        authoritative_subject_record=subject_ref["record"])


@pytest.fixture
def repo_cwd(monkeypatch):
    """The verifier resolves its canonical-contract blob and gate source scan from cwd."""
    monkeypatch.chdir(REPO_ROOT)
    return REPO_ROOT


# ===================================================== 1. the honest chain, end to end
CHAIN_CASES = [("F1", "real"), ("F1", "recipe"), ("F2", "real"), ("F2", "recipe"),
               ("F3", "real"), ("F3", "recipe")]


@pytest.mark.parametrize("scenario,source_kind", CHAIN_CASES,
                         ids=[f"{s}-{k}" for s, k in CHAIN_CASES])
def test_honest_chain_scenarios_stay_accepted(tmp_path, repo_cwd, scenario, source_kind):
    """``gate3.functional_prototype.run_chain`` F1/F2/F3 x real/recipe is not refused.

    The chain's OWN exit verdict must stay ``True`` and the receipt must carry no M-R1/M-R2
    axis.  The receipt stays non-claimable on ``SUITE_COMPLETENESS_NOT_DERIVED`` -- that is
    the harness's pre-existing, fix-unrelated property (``run_chain`` records
    ``harness-local:*`` steps and is explicitly NOT the suite runner, so
    ``module_execution_errors`` refuses those names); it is reproduced unchanged at the
    pre-fix head ``ab113cb9`` and is therefore not caused by this binding.
    """
    from gate3 import functional_prototype as fp

    attempt = f"hm-honest-{scenario}-{source_kind}"
    summary = fp.run_chain(out_dir=str(tmp_path / "chain"), scenario=scenario,
                           source_kind=source_kind, attempt_id=attempt, run_id="hm-honest-run")

    assert summary["all_checks_passed"] is True, summary["failed_required_checks"]
    assert summary["verifier"]["agreement"] == "AGREE"
    assert summary["verifier"]["verdict"] == "PASS"
    assert summary["technical_qc"]["status"] == "PASS"
    receipt = summary["receipt"]
    assert _new_m_axis_errors(receipt["evidence_errors"]) == []
    assert receipt["m3_blocked_by"] == "SUITE_COMPLETENESS_NOT_DERIVED", receipt["evidence_errors"]


def test_vertical_slice_cfr_claimability_path_still_reaches_claimable(tmp_path, repo_cwd):
    """The CFR slice reaches claimability through the Root-N-wired coordinator.

    Root-N convergence: the K-owned coordinator now supplies the already-held authoritative
    refinement record at its existing receipt call
    (``add: authoritative_subject_record=authoritative``, ``no_new_resolver: true``), so the
    A-prime subject-authority gate is satisfied and the CFR slice becomes locally PASS and
    Gate-3 claimable for the intended cause rather than remaining diagnostic.

    The originally asserted receipt axes (verifier rederivation, QC, manifest) are asserted
    exactly as before; nothing is weakened.
    """
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("cfr_4s_shape", input_root)
    result = run_vertical_slice(source, "target phrase", tmp_path / "index", fake_embedder=True,
                                scenario="cfr_4s_shape", run_dir=tmp_path / "artifacts")

    assert result["all_checks_passed"] is True, result["failures"]
    receipt = result["receipt"]
    gate3_receipt = receipt["gate3_receipt"]
    assert gate3_receipt["m3_would_be_claimable"] is True, gate3_receipt["evidence_errors"]
    assert gate3_receipt["m3_blocked_by"] is None, gate3_receipt["evidence_errors"]
    assert gate3_receipt["evidence_errors"] == []
    assert gate3_receipt["subject_authority_errors"] == []
    assert gate3_receipt["subject_authority_advisory_errors"] == []
    assert receipt["gate3_claimability_status"] == "CLAIMABLE"
    assert receipt["gate3_non_claimability_reason"] is None
    assert receipt["local_slice_status"] == "PASS"
    assert receipt["receipt_status"] == "PASS"
    assert receipt["authoritative_rederivation"]["verifier_errors"] == []
    assert result["qc"]["status"] == "PASS"


def test_vertical_slice_vfr_stays_temporal_only_without_a_new_axis(tmp_path, repo_cwd):
    """The VFR slice stays locally PASS and Gate-3 non-claimable on its OWN documented axis.

    Root-N convergence: the coordinator now supplies ``authoritative_subject_record``, so the
    A-prime ``SUBJECT_AUTHORITY_NOT_BOUND`` error disappears from the accumulated list.
    ``m3_blocked_by`` is UNCHANGED at the pre-existing ``CANDIDATE_IDENTITY_UNBOUND`` (the
    A-prime gates are appended LAST), the M-R1/M-R2 axis family is still empty, and the slice
    still passes locally on its temporal path.  The purpose -- "VFR stays locally accepted and
    non-claimable only on its own pre-existing axis" -- is preserved.
    """
    from tests.vip_fvs.fixtures.materialize import materialize_fixture
    from vip_fvs import run_vertical_slice

    input_root = tmp_path / "input"
    input_root.mkdir(parents=True, exist_ok=True)
    source = materialize_fixture("vfr_nonuniform", input_root)
    result = run_vertical_slice(source, "target phrase", tmp_path / "index", fake_embedder=True,
                                scenario="vfr_nonuniform", run_dir=tmp_path / "artifacts")

    assert result["all_checks_passed"] is True, result["failures"]
    gate3_receipt = result["receipt"]["gate3_receipt"]
    assert gate3_receipt["m3_would_be_claimable"] is False
    assert gate3_receipt["m3_blocked_by"] == "CANDIDATE_IDENTITY_UNBOUND"
    assert _new_m_axis_errors(gate3_receipt["evidence_errors"]) == []
    assert gate3_receipt["evidence_errors"] == ["DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE"]
    assert gate3_receipt["subject_authority_errors"] == []
    assert result["receipt"]["gate3_claimability_status"] == "NOT_CLAIMABLE"
    assert (result["receipt"]["gate3_non_claimability_reason"]
            == "CANDIDATE_IDENTITY_UNBOUND")


# ============================================================ Lane-D diagnostic-only boundary
FUNCTIONAL_PROTOTYPE_PATH = REPO_ROOT / "src/gate3/functional_prototype.py"


def test_functional_prototype_receipt_call_stays_diagnostic_only():
    """Lane-D ruling: the Gate-3 harness must NOT gain authoritative-subject wiring.

    ``src/gate3/functional_prototype.py`` is deliberately DIAGNOSTIC_ONLY_NONCLAIMABLE.  Passing
    ``authoritative_subject_record`` there would remove one fail-closed authority gate from a
    harness whose suite-completeness contract intentionally rejects its ``harness-local:*``
    execution records.  Evidence availability is not authority consumption.

    This is a static assertion over the real source: the harness's ``build_receipt`` call must
    not carry the keyword, and the module must mention it nowhere.
    """
    import ast

    source = FUNCTIONAL_PROTOTYPE_PATH.read_text()
    assert "authoritative_subject_record" not in source, (
        "Lane-D: the functional prototype must not consume subject authority in this epoch")
    calls = [node for node in ast.walk(ast.parse(source))
             if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "build_receipt"]
    assert calls, "the harness must still build a receipt"
    for call in calls:
        assert "authoritative_subject_record" not in {kw.arg for kw in call.keywords if kw.arg}


# ============================================================ 2. multi-subject attestations
def test_multi_subject_attestation_over_one_container_is_fully_satisfiable(tmp_path, repo_cwd):
    """Every observation of a multi-subject single-container attestation stays satisfiable."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    _, first = _honest_refinement(container, start=pts[0], end=pts[1], attempt_id="hm-ms-1")
    _, second = _honest_refinement(container, start=pts[1], end=pts[3], attempt_id="hm-ms-1")
    _, third = _honest_refinement(container, start=pts[0], end=pts[4], attempt_id="hm-ms-1")

    report, attestation = _honest_report(container, [first, second, third], attempt_id="hm-ms-1",
                                         tmp_path=tmp_path, label="multi")
    assert attestation["agreement"] == "AGREE"
    assert len(attestation["observations"]) == 3
    assert all(o["endpoints_are_pts_members"] is True for o in attestation["observations"])
    assert all(o["time_domain"] == "source_pts" for o in attestation["observations"])
    for record in (first, second, third):
        accepted, errors = _seam(container, report, subject_ref=record["refinement_id"],
                                 attempt_id="hm-ms-1", stream_index=measured["stream_index"])
        assert errors == []
        assert accepted is not None


def test_multi_subject_over_different_containers_is_not_an_honest_producer_shape(tmp_path, repo_cwd):
    """NOT_OBSERVED as an honest shape: the verifier producer takes exactly ONE container.

    ``gate3.verify.build_verifier_attestation_from_re_derivation`` (the ONLY in-repo
    attestation producer, ``verify.py:120``) re-derives every subject against a single
    ``container_path``.  Handing it subjects measured over a different container is
    therefore not an honest producer shape at all: the producer itself records
    ``source_bytes_match: False`` and refuses with DISAGREE.  This locks that the
    single-container API is the honest surface, so the fix's single ``named_inputs[0]``
    measurement cannot over-tighten a legitimate multi-container request.
    """
    first_container = tmp_path / "a.mp4"
    first_container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    other_container = tmp_path / "b.mp4"
    other_container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(50, 50, 50)))
    _, here = _honest_refinement(first_container, attempt_id="hm-x-1")
    _, elsewhere = _honest_refinement(other_container, attempt_id="hm-x-1")

    report = run_verification(evidence_dir=str(tmp_path / "verification-mixed"),
                              subjects=[here, elsewhere], container_path=str(first_container),
                              attempt_id="hm-x-1")

    assert report["attestation"]["agreement"] == "DISAGREE"
    assert report["verification_verdict"] == "FAIL"
    flags = [o["source_bytes_match"] for o in report["attestation"]["observations"]]
    assert flags == [True, False]


# ============================================================ 3. tail + half-open endpoints
ENDPOINT_CASES = ("cfr_half_open", "cfr_stream_tail", "vfr_half_open", "vfr_stream_tail",
                  "duplicate_pts_retained", "cfr_rational_30000_1001")


@pytest.mark.parametrize("case", ENDPOINT_CASES)
def test_stream_tail_and_half_open_endpoints_stay_accepted(tmp_path, repo_cwd, case):
    """Honest half-open and stream-tail endpoints are rederivable and stay accepted."""
    if case.startswith("cfr_rational"):
        container = tmp_path / "rational.mp4"
        container.write_bytes(build_recipe("cfr_30000_1001"))
    elif case == "duplicate_pts_retained":
        container = tmp_path / "duplicate.mp4"
        container.write_bytes(build_recipe("duplicate_pts_retained"))
    elif case.startswith("vfr"):
        container = tmp_path / "vfr.mp4"
        container.write_bytes(build_recipe("vfr_nonuniform"))
    else:
        container = tmp_path / "cfr.mp4"
        container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    tail = case.endswith("stream_tail")
    end = measured["duration_ts"] if tail else list(measured["pts_ticks"])[1]

    _, record = _honest_refinement(container, start=list(measured["pts_ticks"])[0], end=end,
                                   attempt_id="hm-ep-1")
    assert record["end_is_stream_tail"] is tail
    report, attestation = _honest_report(container, [record], attempt_id="hm-ep-1",
                                         tmp_path=tmp_path, label=case)

    assert attestation["agreement"] == "AGREE", attestation["observations"]
    observation = attestation["observations"][0]
    assert observation["time_domain"] == "source_pts"
    assert observation["start_ticks"] == list(measured["pts_ticks"])[0]
    assert observation["end_ticks"] == end
    assert observation["end_is_stream_tail"] is tail
    assert observation["endpoints_are_pts_members"] is True
    accepted, errors = _seam(container, report, subject_ref=record["refinement_id"],
                             attempt_id="hm-ep-1", stream_index=measured["stream_index"])
    assert errors == []
    assert accepted is not None


def test_mixed_tail_and_half_open_subjects_share_one_attestation(tmp_path, repo_cwd):
    """A tail subject and a half-open subject together stay fully satisfiable."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    _, half_open = _honest_refinement(container, start=pts[0], end=pts[1], attempt_id="hm-mix-1")
    _, tail = _honest_refinement(container, start=pts[1], end=measured["duration_ts"],
                                 attempt_id="hm-mix-1")

    report, attestation = _honest_report(container, [half_open, tail], attempt_id="hm-mix-1",
                                         tmp_path=tmp_path, label="mixed")
    assert attestation["agreement"] == "AGREE"
    assert [o["end_is_stream_tail"] for o in attestation["observations"]] == [False, True]
    for record in (half_open, tail):
        accepted, errors = _seam(container, report, subject_ref=record["refinement_id"],
                                 attempt_id="hm-mix-1", stream_index=measured["stream_index"])
        assert errors == []
        assert accepted is not None


# ================================================== 4. non-zero video trak ordinal + ambiguity
def test_sole_non_zero_video_trak_ordinal_still_reaches_a_claimable_receipt(tmp_path, repo_cwd):
    """An audio-first container whose SOLE video trak is ordinal 1 stays fully claimable.

    The new measurement deliberately calls ``parse_iso_bmff_timing`` with NO
    ``selected_stream_index``, so this is the load-bearing over-tightening probe: the
    container's own selection rule must still resolve the single ``vide`` trak at trak
    ordinal 1, and every axis of a complete receipt must accept it.
    """
    container = tmp_path / "audio_then_video.mp4"
    container.write_bytes(build_recipe("audio_then_video"))
    measured = parse_iso_bmff_timing(container)
    assert measured["stream_index"] == 1, "the sole video timing trak is ordinal 1"
    assert measured["stream_handler"] == "vide"
    _, record = _honest_refinement(container, attempt_id="hm-trak-1")
    assert record["stream_index"] == 1

    fixture = tmp_path / "fixture-vfr.mp4"
    fixture.write_bytes(build_recipe("vfr_nonuniform"))
    receipt = _full_honest_receipt(
        tmp_path / "root-trak1", container=container, measurement=measured,
        subject_ref={"record": record}, attempt_id="hm-trak-1", revision="rev-hm-trak1",
        control_path=container, fixture_path=fixture)

    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert receipt["container_source_sha256"] == measured["source_bytes_sha256"]


def test_multitrack_ambiguity_is_unreachable_as_an_honest_receipt_subject(tmp_path, repo_cwd):
    """A two-video-trak container is not reachable as an honest receipt subject at all.

    ``multitrack_video_ambiguous`` is the committed fixture whose declared property is
    ``ambiguous-multiple-video-timing-traks``.  Selecting a specific non-sole video trak is
    supported by ``gate3.refinement`` (the refinement is binding-eligible), but no in-repo
    honest caller can turn it into a receipt subject: the ONLY attestation producer,
    ``gate3.verify.build_verifier_attestation_from_re_derivation``, refuses to re-derive an
    ambiguous container with a ValueError.  The receipt's own fail-closed
    ``NAMED_BYTES_UNMEASURABLE`` for that container is therefore never reached from an
    honest producer, and is not a false refusal of a reachable shape.
    """
    container = tmp_path / "ambiguous.mp4"
    container.write_bytes(build_recipe("multitrack_video_ambiguous"))
    with pytest.raises(ValueError, match="ambiguous container"):
        parse_iso_bmff_timing(container)

    measured = parse_iso_bmff_timing(container, selected_stream_index=1)
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
    record = refine(table, (measured["pts_ticks"][0], measured["pts_ticks"][1]),
                   attempt_id="hm-amb-1", tool_identity=TOOL_IDENTITY, time_domain="source_pts",
                   precision="source-pts", source_revision_id="hm-amb-rev",
                   source_content_digest=measured["source_bytes_sha256"], stream_index=1,
                   container_path=str(container), selected_stream_index=1)
    assert is_binding_eligible(record) is True, record

    with pytest.raises(ValueError, match="ambiguous container"):
        run_verification(evidence_dir=str(tmp_path / "verification-ambiguous"),
                         subjects=[record], container_path=str(container), attempt_id="hm-amb-1")


# ============================================================= 5. time_domain reachability
def test_source_pts_is_the_only_domain_the_honest_receipt_producer_reaches(tmp_path, repo_cwd):
    """Reachability lock for the receipt's ``time_domain`` admission.

    ``gate3.refinement.BINDING_DOMAINS`` admits only ``source_pts`` and ``source_frame``;
    every other domain is refused by ``refine`` itself (``UNSUPPORTED_BINDING_DOMAIN``) and
    so cannot be a refinement at all.  ``source_frame`` yields a binding-eligible refinement,
    but it is still not reachable as an accepted receipt subject: the honest verifier
    producer already records ``endpoints_are_pts_members: False`` (its membership test is a
    tick test and an ordinal is not a tick), so its agreement is DISAGREE *before* the
    receipt seam is consulted.  Reproduced identically at the pre-fix head ``ab113cb9``.

    Every in-repo receipt caller passes ``time_domain="source_pts"``:
    ``gate3/functional_prototype.py:685`` and ``:808``,
    ``vip_fvs/refinement_adapter.py:160`` (consumed by ``vip_fvs/coordinator.py:190-215``).
    """
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured = parse_iso_bmff_timing(container)
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))

    for domain, precision in (("semantic_seconds", "semantic-window"),
                              ("rendered_output", "rendered-output"),
                              ("timeline_time", "timeline-rational")):
        refused = refine(table, (0, 40), attempt_id="hm-dom-1", tool_identity=TOOL_IDENTITY,
                         time_domain=domain, precision=precision, source_revision_id="hm-dom-rev",
                         source_content_digest=measured["source_bytes_sha256"],
                         stream_index=measured["stream_index"], container_path=str(container))
        assert refused == {"blocked": "UNSUPPORTED_BINDING_DOMAIN", "time_domain": domain}

    # source_frame: binding-eligible refinement, but the honest producer never reaches AGREE.
    ordinal = refine(table, (0, 2), attempt_id="hm-dom-sf", tool_identity=TOOL_IDENTITY,
                     time_domain="source_frame", precision="source-frame",
                     source_revision_id="hm-dom-sf-rev",
                     source_content_digest=measured["source_bytes_sha256"],
                     stream_index=measured["stream_index"], container_path=str(container))
    assert is_binding_eligible(ordinal) is True
    report, attestation = _honest_report(container, [ordinal], attempt_id="hm-dom-sf",
                                         tmp_path=tmp_path, label="source-frame")
    assert attestation["agreement"] == "DISAGREE"
    assert attestation["observations"][0]["endpoints_are_pts_members"] is False
    assert report["verification_verdict"] == "FAIL"

    # The reachable source_pts direction is the accepted control.
    _, source_pts = _honest_refinement(container, attempt_id="hm-dom-ok")
    ok_report, _ = _honest_report(container, [source_pts], attempt_id="hm-dom-ok",
                                  tmp_path=tmp_path, label="source-pts")
    accepted, errors = _seam(container, ok_report, subject_ref=source_pts["refinement_id"],
                             attempt_id="hm-dom-ok", stream_index=measured["stream_index"])
    assert errors == []
    assert accepted is not None


# ================================================== 6. B-frames / reordered / non-uniform VFR
def test_reordered_and_non_uniform_vfr_endpoints_use_presentation_order(tmp_path, repo_cwd):
    """Reordered (ctts) and non-uniform-delta sources keep honest endpoints accepted.

    The rederivation must use the measured PRESENTATION enumeration.  For
    ``ctts_reorder_signed`` the presentation PTS are a reordering of the decode DTS
    (``pts_equals_dts`` is False), so a decode-order-only endpoint would be an invalid
    answer; the honest endpoints are presentation members and stay accepted.
    """
    reordered = tmp_path / "reordered.mp4"
    reordered.write_bytes(build_recipe("ctts_reorder_signed"))
    measured = parse_iso_bmff_timing(reordered)
    assert measured["pts_equals_dts"] is False
    assert measured["has_b_frames"] == 1
    assert len(measured["dts_ticks"]) == len(measured["pts_ticks"])
    # The decode-order enumeration is retained as separate evidence, never fed to the
    # presentation-time table the endpoint rederivation consumes.
    assert set(measured["pts_ticks"]) == set(measured["dts_ticks"])

    _, record = _honest_refinement(reordered, start=0, end=80, attempt_id="hm-bf-1")
    report, attestation = _honest_report(reordered, [record], attempt_id="hm-bf-1",
                                         tmp_path=tmp_path, label="reordered")
    assert attestation["agreement"] == "AGREE"
    observation = attestation["observations"][0]
    assert observation["start_ticks"] in measured["pts_ticks"]
    assert observation["end_ticks"] in measured["pts_ticks"]
    accepted, errors = _seam(reordered, report, subject_ref=record["refinement_id"],
                             attempt_id="hm-bf-1", stream_index=measured["stream_index"])
    assert errors == []
    assert accepted is not None

    vfr = tmp_path / "vfr.mp4"
    vfr.write_bytes(build_recipe("vfr_nonuniform"))
    vfr_measured = parse_iso_bmff_timing(vfr)
    deltas = [b - a for a, b in zip(vfr_measured["pts_ticks"], vfr_measured["pts_ticks"][1:])]
    assert len(set(deltas)) > 1, "the VFR fixture must carry non-uniform deltas"
    _, vfr_record = _honest_refinement(vfr, attempt_id="hm-bf-vfr")
    vfr_report, _ = _honest_report(vfr, [vfr_record], attempt_id="hm-bf-vfr",
                                   tmp_path=tmp_path, label="vfr-nonuniform")
    accepted, errors = _seam(vfr, vfr_report, subject_ref=vfr_record["refinement_id"],
                             attempt_id="hm-bf-vfr", stream_index=vfr_measured["stream_index"])
    assert errors == []
    assert accepted is not None


# ================================================ 7. named_inputs arity and faithfulness
def test_named_inputs_arity_and_byte_identity_make_the_first_input_faithful(tmp_path, repo_cwd):
    """``named_inputs[0]`` is faithful: the honest producer emits exactly one input.

    ``build_verifier_attestation_from_re_derivation`` always sets
    ``named_inputs=[container_path]`` (``verify.py:145``) from its single ``container_path``
    argument, so a multi-input attestation is not reachable from an honest producer.  Even
    for a caller-built multi-input list, the fix's first-input-only measurement stays
    faithful: ``gate3.evidence._named_inputs_digest_ok`` requires EVERY named input to hash
    to ``named_input_digest``, so any attestation the receipt will accept names
    byte-identical inputs and measuring the first one measures them all.
    """
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="hm-ni-1")

    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id="hm-ni-1")
    assert attestation["named_inputs"] == [str(container)]

    report, produced = _honest_report(container, [record], attempt_id="hm-ni-1",
                                      tmp_path=tmp_path, label="named-inputs")
    # Byte-identical second name (a copy of the same bytes) stays acceptable ...
    identical = tmp_path / "cfr-copy.mp4"
    identical.write_bytes(container.read_bytes())
    same_bytes = copy.deepcopy(produced)
    same_bytes["named_inputs"] = [str(container), str(identical)]
    # M3-R1 (WA-B2): ``named_inputs`` IS inside the attestation evidence projection, so reshaping
    # it without re-declaring the identity is literal case-A drift and MUST be refused.  The
    # rehash keeps this lock proving exactly what it was written to prove -- that the M-R1
    # first-input named-byte measurement is FAITHFUL for an arity-1-equivalent ``named_inputs``
    # (both names carry byte-identical content) -- instead of accidentally passing as unrehashed
    # drift.  The negative case below stays deliberately unrehashed.
    same_bytes["evidence_digest"] = authority.evidence_digest(
        authority.RECORD_KIND_ATTESTATION, same_bytes)
    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": report["verifier_entry_point_id"],
         "checks": report["checks"], "attestation": same_bytes},
        subject_ref=record["refinement_id"], source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="hm-ni-1")
    assert errors == []
    assert accepted is not None

    # ... while a name holding DIFFERENT bytes is refused by the digest binding itself.
    different = tmp_path / "other.mp4"
    different.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(50, 50, 50)))
    other_bytes = copy.deepcopy(produced)
    other_bytes["named_inputs"] = [str(container), str(different)]
    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": report["verifier_entry_point_id"],
         "checks": report["checks"], "attestation": other_bytes},
        subject_ref=record["refinement_id"], source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="hm-ni-1")
    assert accepted is None
    assert "ATTESTATION_INVALID" in errors


# ============================================================= 8. receipt-side default shapes
def test_receipt_defaults_are_deliberate_refusals_not_crashes(tmp_path):
    """Absent receipt inputs refuse with a NAMED blocker; they never raise."""
    without_paths = build_receipt(candidate_sha="c" * 40, suite_command="hm", passed=1)
    assert isinstance(without_paths, dict)
    assert without_paths["m3_would_be_claimable"] is False
    assert without_paths["m3_blocked_by"] == "NO_VERIFIER_REPORT"
    assert "VERIFIER_REPORT_PATH_MISSING" in without_paths["evidence_errors"]
    assert "CONTAINER_MEASUREMENT_PATH_MISSING" in without_paths["evidence_errors"]
    assert _new_m_axis_errors(without_paths["evidence_errors"]) == []

    # A measurement name but no subject_ref: the verifier seam is reported invalid, not raised.
    without_subject = build_receipt(candidate_sha="c" * 40, suite_command="hm", passed=1,
                                    container_measurement_path=str(tmp_path / "absent.json"))
    assert isinstance(without_subject, dict)
    assert without_subject["m3_would_be_claimable"] is False
    assert without_subject["m3_blocked_by"] == "NO_VERIFIER_REPORT"
    assert _new_m_axis_errors(without_subject["evidence_errors"]) == []


def test_verify_verifier_report_with_no_stream_index_stays_accepted(tmp_path, repo_cwd):
    """``stream_index=None`` is an explicit opt-out, not an accidental crash or a refusal."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="hm-nsi-1")
    report, _ = _honest_report(container, [record], attempt_id="hm-nsi-1",
                               tmp_path=tmp_path, label="no-stream-index")

    accepted, errors = verify_verifier_report(
        report, subject_ref=record["refinement_id"],
        source_content_digest=measured["source_bytes_sha256"], stream_index=None,
        expected_verifier_attempt_id="hm-nsi-1")
    assert errors == []
    assert accepted is not None


# ==================================================================== 9. robustness / no crash
FOUR_NEW_FIELDS = ("time_domain", "start_ticks", "end_ticks", "end_is_stream_tail")
MALFORMED_END_OR_START = (None, True, False, 1.5, "x", [], {}, [0], {"a": 1}, b"bytes",
                          float("nan"), 10 ** 40, -1, 41)
MALFORMED_TAIL = (None, 0, 1, 1.5, "x", [], {}, [False], {"a": 1}, b"bytes", float("nan"), 10 ** 40)
MALFORMED_DOMAIN = (None, True, False, 0, 1, 1.5, "source_frame", "SOURCE_PTS", [], {},
                    b"bytes", float("nan"), 10 ** 40)
MALFORMED_NAMED_INPUTS = (None, [], ["/nonexistent/named.mp4"], "not-a-list", 5, True,
                          [None], [123], [[]], [""], {"0": "x"}, [["nested"]])


def _malformed_field_cases():
    return ([("time_domain", value) for value in MALFORMED_DOMAIN]
            + [("start_ticks", value) for value in MALFORMED_END_OR_START]
            + [("end_ticks", value) for value in MALFORMED_END_OR_START]
            + [("end_is_stream_tail", value) for value in MALFORMED_TAIL])


MALFORMED_FIELD_CASES = _malformed_field_cases()


@pytest.mark.parametrize("field,value", MALFORMED_FIELD_CASES,
                         ids=[f"{f}={v!r}" for f, v in MALFORMED_FIELD_CASES])
def test_fuzzing_the_four_new_endpoint_fields_never_raises(tmp_path, repo_cwd, field, value):
    """Wrong-typed endpoint fields are refused as errors -- never an uncaught exception."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="hm-fuzz-1")
    report, attestation = _honest_report(container, [record], attempt_id="hm-fuzz-1",
                                         tmp_path=tmp_path, label="fuzz")
    assert attestation["agreement"] == "AGREE"

    mutated = copy.deepcopy(attestation)
    mutated["observations"][0][field] = value
    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": report["verifier_entry_point_id"],
         "checks": report["checks"], "attestation": mutated},
        subject_ref=record["refinement_id"], source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="hm-fuzz-1")

    assert accepted is None
    assert errors, "a malformed endpoint field must be refused with a named error"


@pytest.mark.parametrize("value", MALFORMED_NAMED_INPUTS,
                         ids=[repr(v) for v in MALFORMED_NAMED_INPUTS])
def test_fuzzing_named_inputs_never_raises(tmp_path, repo_cwd, value):
    """Wrong-typed ``named_inputs`` is refused as errors -- never an uncaught exception."""
    container = tmp_path / "cfr.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    measured, record = _honest_refinement(container, attempt_id="hm-fuzz-ni-1")
    report, attestation = _honest_report(container, [record], attempt_id="hm-fuzz-ni-1",
                                         tmp_path=tmp_path, label="fuzz-ni")

    mutated = copy.deepcopy(attestation)
    mutated["named_inputs"] = value
    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": report["verifier_entry_point_id"],
         "checks": report["checks"], "attestation": mutated},
        subject_ref=record["refinement_id"], source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id="hm-fuzz-ni-1")

    assert accepted is None
    assert errors
