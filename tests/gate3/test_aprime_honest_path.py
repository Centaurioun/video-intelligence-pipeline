"""Root-M FINAL A-prime continuation, Task 6 / threat family 4: HONEST-PATH PRESERVATION.

Lane ``agent/root-m/TF4-honest-path`` (FRESH read-only lane; it did not author the A-prime repair).
Base = current integrated Root-M head ``be7fc35e0069d68943403bc8a6afe923b91b8b`` (A-prime
continuation start ``32a587a0``).  Owner-approved design blob
``1b09a5361ca4efc18654d4a22e3045d64a01177c``; owner-approved plan blob
``829dce4682cf2eb4abf92ae96057f1556a305068``.

The A-prime architecture this lane attacks from the OVER-TIGHTENING direction is::

    A_PRIME = CANONICALLY_REVALIDATED . BYTE_BOUND . AUTHORITATIVE_REFINEMENT
              . CROSS_BOUND_TO_ATTESTATION

Every honest shape below is built from the REAL in-repo producers -- ``gate3.refinement.refine``,
``gate3.verify.run_verification`` / ``build_verifier_attestation_from_re_derivation``,
``gate3.container.parse_iso_bmff_timing``, ``gate3.receipt.measurement_record``,
``gate3.runmanifest.*``, ``gate3.functional_prototype.run_chain`` -- and NO evidence identity is
hand-authored anywhere.  The single non-producer ingredient is the synthetic repository root the
accepted full-receipt scaffolds already use (the FR-07/FR-08 manifest + module-execution
cross-checks resolve against ``pathlib.Path.cwd()``); the verifier report itself is produced by the
REAL ``gate3.verify.run_verification`` in the real repository root first.  All media is locally
generated synthetic ISO-BMFF under ``tmp_path``; no protected/archive media, provider, model,
network or production-render path is touched.  This module writes nothing outside ``tmp_path``.

Structural review of ``src/gate3/functional_prototype.py`` is a ``read`` only: the harness caller is
frozen in this closure (it is byte-identical to the A-prime base) and the module is NOT a write
target of this lane.

The cross-root delta (the three ``tests/vip_fvs`` failures caused by the READ-ONLY K-owned caller
``src/vip_fvs/coordinator.py:300-308`` not yet supplying ``authoritative_subject_record``) is
re-proven independently in this lane and recorded in the lane handoff
(``.orchestration/.../goals/root-m/lanes/TF4.json``); the committed locks here only assert the
FAIL-CLOSED receipt-side contract that delta depends on.

ROOT-N CONVERGENCE NOTE (added by Root N, 2026-09-26).  The paragraph above describes the Root-M
epoch, in which the K-owned coordinator was unwired.  Root N's owner-authorized convergence repair
adds exactly one keyword at that caller (``authoritative_subject_record=authoritative``), so the
coordinator now supplies the record it already held.  The single premise that the repair makes false
-- the "coordinator lacks the new input" assertion in
``test_frozen_root_n_call_shape_reaches_claimability`` -- is corrected in place; every other lock in
this module, including the harness-side frozen-second-unwired-caller lock, is unchanged.
"""
from __future__ import annotations

import ast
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
from gate3.evidence import authoritative_observation_binding
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import canonical_refinement_id, is_binding_eligible, refine
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
COORDINATOR_PATH = REPO_ROOT / "src/vip_fvs/coordinator.py"
HARNESS_PATH = REPO_ROOT / "src/gate3/functional_prototype.py"

CANDIDATE_SHA = "f" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-tf4", "version": "synthetic"}

#: The frozen A-prime receipt authority axes (prompt §10/§11, plan Task 4 Step 3).
NOT_BOUND = "SUBJECT_AUTHORITY_NOT_BOUND"
INVALID = "SUBJECT_AUTHORITY_INVALID"
AUTHORITY_PREFIX = "SUBJECT_AUTHORITY"

#: ``sha256(src/gate3/functional_prototype.py)`` at the A-prime continuation base ``32a587a0``.
#: The M-owned harness caller is NOT part of the A-prime repair; the frozen Root-N convergence
#: delta names exactly two unwired callers (``src/vip_fvs/coordinator.py:300`` and
#: ``src/gate3/functional_prototype.py:867``), so the harness caller must stay byte-identical.
HARNESS_BASE_SHA256 = "44f09386a55931f1df896a43b852a3d6a786bfb052ecb34f76766f5a9f82f85f"

#: A sentinel that is never ``==`` anything a lying subclass could intercept.
_ABSENT = object()


# ============================================================================================
# Real producers
# ============================================================================================
def _container(directory, name, *, recipe=None, deltas=(40, 40, 40, 40)) -> pathlib.Path:
    """Locally generated synthetic ISO-BMFF bytes (recipe or explicit uniform deltas)."""
    path = pathlib.Path(directory) / name
    blob = build_recipe(recipe) if recipe else build_mp4(media_timescale=1000,
                                                         sample_deltas=deltas)
    path.write_bytes(blob)
    return path


def _refine_subject(container, measured, *, start, end, attempt_id, revision,
                    stream_index=None) -> dict:
    """A binding-eligible refinement measured from the named bytes by ``gate3.refinement``."""
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
    record = refine(table, (start, end), attempt_id=attempt_id, tool_identity=TOOL_IDENTITY,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id=revision,
                    source_content_digest=measured["source_bytes_sha256"],
                    stream_index=(measured["stream_index"] if stream_index is None
                                  else stream_index),
                    container_path=str(container))
    assert is_binding_eligible(record) is True, record
    return record


def _synthetic_root(root: pathlib.Path, module_path: pathlib.Path) -> None:
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "src/gate3/tf4_ap_module.py").write_text("# synthetic gate-3 module\n")
    (root / "schemas/gate3/tf4_ap_schema.json").write_text("{}\n")
    (root / "scripts/tf4-ap-run.sh").write_text("#!/bin/sh\n")
    module_path.write_text("# synthetic gate-3 module executed by the FR-07 evidence scaffold\n")


def _honest_case(tmp_path, monkeypatch, *, container, records, attempt_id, revision,
                 control=None, fixture=None) -> dict:
    """A COMPLETE receipt fixture whose only variables are the container/subject under test.

    Mirrors the accepted full-receipt scaffold (``test_receipt_authoritative_subject_binding.ap``):
    real bytes, real ``gate3.refinement`` records, real ``gate3.verify.run_verification`` report,
    real ``gate3.discriminating`` report, real FR-07 module-execution/manifest derivation, real
    ``gate3.receipt.measurement_record``.  The lease evidence is the accepted shape
    (``lease.Lease.evidence()`` without the process-global lock a concurrent sibling root may hold).
    """
    work = pathlib.Path(tmp_path) / "work"
    work.mkdir(parents=True, exist_ok=True)

    # (1) The REAL verifier producer, run in the real repository root: `scan_gate_sources("src/gate3")`
    # and the canonical-contract blob self-check are cwd-relative.
    monkeypatch.chdir(REPO_ROOT)
    verification_dir = work / "verification"
    report = run_verification(evidence_dir=str(verification_dir), subjects=list(records),
                              container_path=str(container), attempt_id=attempt_id)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE", attestation["observations"]
    assert attestation["independent_of_producer"] is True

    # (2) The synthetic repository root the FR-07/FR-08 cross-checks resolve against.
    measured = parse_iso_bmff_timing(container)
    control_path = pathlib.Path(control) if control is not None else pathlib.Path(container)
    fixture_path = pathlib.Path(fixture) if fixture is not None else _container(
        work, "fixture-vfr.mp4", recipe="vfr_nonuniform")

    root = pathlib.Path(tmp_path) / "repo-root"
    module_path = root / "tests/gate3/test_tf4_ap_synthetic.py"
    _synthetic_root(root, module_path)
    monkeypatch.chdir(root)

    evidence_dir = root / "evidence"
    evidence_dir.mkdir()
    report_path = evidence_dir / "verification-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    measurement_path = evidence_dir / "container-measurement.json"
    measurement_path.write_text(json.dumps(measurement_record(measured), indent=2, sort_keys=True))
    lease_path = evidence_dir / "lease-evidence.json"
    lease_path.write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": 1,
        "attempt_id": attempt_id,
        "run_id": revision,
        "suite_completed": True,
    }, indent=2, sort_keys=True))

    axis_dir = evidence_dir / "axis"
    axis_dir.mkdir()
    build_discriminating_report(control_path=str(control_path), fixture_path=str(fixture_path),
                                verifier_attempt_id=attempt_id, out_dir=str(axis_dir))

    completed = subprocess.run([sys.executable, str(module_path)], capture_output=True, text=True,
                               check=False)
    collection = runmanifest.build_module_execution_records(
        run_id=revision, attempt_id=attempt_id, idempotency_key="tf4:" + revision,
        candidate_revision=CANDIDATE_SHA,
        records=[{"module": module_path.stem, "phase": "tf4-ap", "executed": True,
                  "returncode": completed.returncode,
                  "outcome": "PASS" if completed.returncode == 0 else "FAILED",
                  "stdout": completed.stdout, "stderr": completed.stderr}])
    totals = runmanifest.derive_module_totals(collection)
    assert totals["modules_passed"] == 1, totals
    collection_path = evidence_dir / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)

    manifest_path = evidence_dir / "run-manifest.json"
    manifest = runmanifest.build_run_manifest(
        run_id=revision, attempt_id=attempt_id, idempotency_key="tf4:" + revision,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-tf4-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[], resource_evidence_ref=str(lease_path))
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return {
        "tmp": pathlib.Path(tmp_path),
        "root": root,
        "container": pathlib.Path(container),
        "control_path": control_path,
        "fixture_path": fixture_path,
        "measurement": measured,
        "records": list(records),
        "attestation": attestation,
        "evidence_dir": evidence_dir,
        "report_path": report_path,
        "measurement_path": measurement_path,
        "lease_path": lease_path,
        "discriminating_path": axis_dir / "discriminating-vfr-report.json",
        "manifest_path": manifest_path,
        "collection_path": collection_path,
        "totals": totals,
        "attempt_id": attempt_id,
        "revision": revision,
    }


def _receipt(case, *, subject_ref, authority_record=_ABSENT, out_name="receipt-out") -> dict:
    """``build_receipt`` with the EXACT caller keyword shape of ``src/vip_fvs/coordinator.py``.

    The keyword set/order mirrors the READ-ONLY K-owned caller plus the frozen Root-N convergence
    delta (``add: authoritative_subject_record=authoritative``, ``no_new_resolver: true``).
    ``authority_record=_ABSENT`` reproduces the CURRENT unwired caller call verbatim.
    """
    kwargs = {
        "candidate_sha": CANDIDATE_SHA,
        "suite_command": "pytest tests/gate3 (TF-4 A-prime honest-path lock)",
        "passed": case["totals"]["modules_passed"],
        "verifier_report_path": str(case["report_path"]),
        "container_measurement_path": str(case["measurement_path"]),
        "resource_evidence_path": str(case["lease_path"]),
        "subject_ref": subject_ref,
        "discriminating_report_path": str(case["discriminating_path"]),
        "expected_verifier_attempt_id": case["attempt_id"],
        "control_container_path": str(case["control_path"]),
        "fixture_container_path": str(case["fixture_path"]),
        "run_manifest_path": str(case["manifest_path"]),
        "module_execution_path": str(case["collection_path"]),
        "out_dir": str(case["tmp"] / out_name),
    }
    if authority_record is not _ABSENT:
        kwargs["authoritative_subject_record"] = authority_record
    return build_receipt(**kwargs)


def _authority_axes(receipt: dict) -> list[str]:
    return [str(e) for e in (receipt.get("evidence_errors") or [])
            if str(e).startswith(AUTHORITY_PREFIX)]


def _non_authority_errors(receipt: dict) -> list[str]:
    return [str(e) for e in (receipt.get("evidence_errors") or [])
            if not str(e).startswith(AUTHORITY_PREFIX)]


# ============================================================================================
# 1. direct-call authority: claimable with the honest refinement, diagnostic without it
# ============================================================================================
@pytest.fixture
def cfr_case(tmp_path, monkeypatch):
    """One ordinary-CFR honest case: real bytes, one real refinement, real attestation."""
    container = _container(tmp_path, "cfr.mp4", deltas=(40, 40, 40, 40))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    record = _refine_subject(container, measured, start=pts[0], end=pts[-1],
                             attempt_id="tf4-cfr-1", revision="rev-tf4-cfr-1")
    case = _honest_case(tmp_path, monkeypatch, container=container, records=[record],
                        attempt_id="tf4-cfr-1", revision="rev-tf4-cfr-1")
    case["record"] = record
    return case


def test_direct_call_honest_authority_is_claimable(cfr_case):
    """The exact honest refinement for the same bytes the attestation names IS claimable.

    ``m3_would_be_claimable is True``, ``m3_blocked_by is None`` and ``evidence_errors == []``:
    no honest axis is refused by the new A-prime subject-authority gate.
    """
    receipt = _receipt(cfr_case, subject_ref=cfr_case["record"]["refinement_id"],
                       authority_record=cfr_case["record"], out_name="claimable")

    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert receipt["subject_authority_errors"] == []
    assert receipt["subject_authority_advisory_errors"] == []
    assert receipt["container_source_sha256"] == cfr_case["measurement"]["source_bytes_sha256"]
    assert receipt["claimed_subject_ref"] == cfr_case["record"]["refinement_id"]


def test_omitting_the_authority_is_diagnostic_nonclaimable_and_never_raises(cfr_case):
    """The SAME call with the authority omitted stays a complete diagnostic receipt.

    Frozen prompt §10 contract: absence -> ``SUBJECT_AUTHORITY_NOT_BOUND``,
    ``m3_would_be_claimable=False``, a fully populated receipt dict, and NO exception merely
    because an older caller omitted the new semantic input.  Every pre-existing axis of this
    honest shape is still PASS (``m3_blocked_by`` names the authority gate itself).
    """
    receipt = _receipt(cfr_case, subject_ref=cfr_case["record"]["refinement_id"],
                       out_name="unwired")

    assert isinstance(receipt, dict)
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == NOT_BOUND
    assert receipt["evidence_errors"] == [NOT_BOUND]
    assert receipt["subject_authority_errors"] == [NOT_BOUND]
    # No other axis of this honest shape was disturbed.
    assert _non_authority_errors(receipt) == []
    assert receipt["claimed_subject_ref"] == cfr_case["record"]["refinement_id"]


# ============================================================================================
# 2. the frozen Root-N call shape
# ============================================================================================
def _coordinator_call_keywords() -> tuple[set, bool, bool]:
    """Static facts about the READ-ONLY K-owned caller, parsed from the real source.

    Returns ``(keyword_names, subject_ref_is_authoritative_refinement_id,
    support_records_uses_authoritative)``.  Parsed, never copied, so this module cannot drift from
    the caller the frozen Root-N patch is written against.
    """
    source = COORDINATOR_PATH.read_text()
    keywords: dict = {}
    support_records_uses_authoritative = False
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "build_receipt":
            keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        if isinstance(node, ast.keyword) and node.arg == "support_records":
            support_records_uses_authoritative = any(
                isinstance(child, ast.Name) and child.id == "authoritative"
                for child in ast.walk(node.value))
    assert keywords, f"no build_receipt call found in {COORDINATOR_PATH}"
    subject_ref = keywords.get("subject_ref")
    subject_ref_is_id = (isinstance(subject_ref, ast.Subscript)
                         and isinstance(subject_ref.value, ast.Name)
                         and subject_ref.value.id == "authoritative"
                         and isinstance(subject_ref.slice, ast.Constant)
                         and subject_ref.slice.value == "refinement_id")
    return set(keywords), subject_ref_is_id, support_records_uses_authoritative


def test_frozen_root_n_call_shape_reaches_claimability(cfr_case):
    """REPLICATION of exactly what the coordinator will do (prompt §14 / plan Task 5).

    The coordinator already holds the intended record as its local variable ``authoritative``
    (the measured refinement whose ``refinement_id`` it passes as ``subject_ref`` and which it
    already supplies to ``QCReport.support_records``), so the frozen delta is ONE added keyword and
    NO new resolver.  The canonical subject identity is independently REDERIVED here and must equal
    the stored ``refinement_id`` the caller selects -- so the coordinator's own record satisfies the
    canonical-identity cross-binding without any lookup.
    """
    import inspect

    authoritative = cfr_case["record"]
    keyword_names, subject_ref_is_id, support_records_uses = _coordinator_call_keywords()

    # (a) The caller really is the frozen one, and after the Root-N convergence epoch it supplies
    # the already-held record through the single added keyword.  The value must be the caller's own
    # bare local name ``authoritative`` (locked in
    # ``test_receipt_authoritative_subject_binding._coordinator_call_facts``), so the delta is ONE
    # keyword and NO new resolver.  Before Root N this assertion read "not in", which was the
    # then-true description of the unwired caller; Root N's authorized coordinator repair makes that
    # description false, so the premise is corrected here without weakening any other assertion.
    assert "authoritative_subject_record" in keyword_names
    assert keyword_names <= set(inspect.signature(build_receipt).parameters), (
        keyword_names - set(inspect.signature(build_receipt).parameters))
    assert subject_ref_is_id is True
    assert support_records_uses is True

    # (b) The frozen Root-N canonical rederivation equals the stored identity the caller selects.
    stored = authoritative["refinement_id"]
    canonical = canonical_refinement_id(
        attempt_id=authoritative["attempt_id"],
        source_revision_id=authoritative["source_revision_id"],
        stream_index=authoritative["stream_index"],
        start_ticks=authoritative["start_ticks"],
        end_ticks=authoritative["end_ticks"],
        time_domain=authoritative["time_domain"],
        source_content_digest=authoritative["source_content_digest"])
    assert canonical == stored

    # (c) POSITIVE: the exact Root-N call shape reaches claimability ...
    receipt = _receipt(cfr_case, subject_ref=stored,
                       authority_record=authoritative, out_name="root-n")
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []

    # ... and the attestation observation's own recomputed evidence identity is the record's.
    observation = cfr_case["attestation"]["observations"][0]
    assert observation["refinement_id"] == stored
    assert observation["observed_evidence_ref"] == authority.evidence_digest(
        authority.RECORD_KIND_REFINEMENT, authoritative)
    assert authoritative_observation_binding(
        authoritative, cfr_case["attestation"],
        source_content_digest=cfr_case["measurement"]["source_bytes_sha256"],
        expected_subject_ref=stored) == authority.evidence_digest(
        authority.RECORD_KIND_REFINEMENT, authoritative)


# ============================================================================================
# 3. multi-subject attestations over ONE container
# ============================================================================================
@pytest.fixture
def multi_case(tmp_path, monkeypatch):
    """Three subjects over ONE container, all covered by ONE honest attestation."""
    container = _container(tmp_path, "multi.mp4", deltas=(40, 40, 40, 40, 40))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    records = [
        _refine_subject(container, measured, start=pts[0], end=pts[1],
                        attempt_id="tf4-ms-1", revision="rev-tf4-ms-1"),
        _refine_subject(container, measured, start=pts[1], end=pts[3],
                        attempt_id="tf4-ms-1", revision="rev-tf4-ms-1"),
        _refine_subject(container, measured, start=pts[2], end=pts[4],
                        attempt_id="tf4-ms-1", revision="rev-tf4-ms-1"),
    ]
    assert len({r["refinement_id"] for r in records}) == 3
    case = _honest_case(tmp_path, monkeypatch, container=container, records=records,
                        attempt_id="tf4-ms-1", revision="rev-tf4-ms-1")
    case["records"] = records
    assert len(case["attestation"]["subject_assertion_refs"]) == 3
    return case


@pytest.mark.parametrize("index", [0, 1, 2])
def test_each_subject_of_a_multi_subject_attestation_is_claimable_in_turn(multi_case, index):
    """Passing EACH subject's own refinement in turn is claimable for that subject."""
    record = multi_case["records"][index]
    receipt = _receipt(multi_case, subject_ref=record["refinement_id"],
                       authority_record=record, out_name=f"multi-{index}")
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert receipt["claimed_subject_ref"] == record["refinement_id"]


@pytest.mark.parametrize("selected,other", [(0, 1), (1, 2), (2, 0)])
def test_a_different_subjects_record_does_not_satisfy_the_selected_subject(multi_case,
                                                                          selected, other):
    """Subject laundering is refused: another covered subject's record is NOT the authority.

    Every axis of the OTHER record is honest (real producer, byte-bound, canonically revalidated,
    covered by the same attestation), so the ONLY reason it can refuse is the subject
    cross-binding -- which is exactly what makes the selected subject's own record necessary.
    """
    chosen = multi_case["records"][selected]
    decoy = multi_case["records"][other]
    assert decoy["refinement_id"] != chosen["refinement_id"]

    receipt = _receipt(multi_case, subject_ref=chosen["refinement_id"],
                       authority_record=decoy, out_name=f"decoy-{selected}-{other}")

    assert receipt["m3_would_be_claimable"] is False
    assert "SUBJECT_AUTHORITY_SUBJECT_MISMATCH" in receipt["evidence_errors"]
    assert INVALID in receipt["evidence_errors"]
    # The neutral primitive refuses the substituted record outright as well.
    assert authoritative_observation_binding(
        decoy, multi_case["attestation"],
        source_content_digest=multi_case["measurement"]["source_bytes_sha256"],
        expected_subject_ref=chosen["refinement_id"]) is None
    # ... and the decoy IS honest on its own, which is what makes the refusal non-trivial.
    assert is_binding_eligible(decoy) is True
    assert decoy["refinement_id"] in multi_case["attestation"]["subject_assertion_refs"]


# ============================================================================================
# 4. interval / timing shapes from the REAL recipes
# ============================================================================================
def test_mixed_tail_and_half_open_subjects_share_one_claimable_receipt(tmp_path, monkeypatch):
    """A stream-tail subject and a half-open subject in ONE attestation are both claimable.

    The two subjects carry DIFFERENT ``end_is_stream_tail`` values under one byte source, so the
    exact interval identity of each must be established from its OWN observation; a single shared
    tail assumption (in either direction) would falsely refuse one of them.
    """
    container = _container(tmp_path, "mixed.mp4", deltas=(40, 40, 40, 40))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    half_open = _refine_subject(container, measured, start=pts[0], end=pts[1],
                                attempt_id="tf4-mix-1", revision="rev-tf4-mix-1")
    tail = _refine_subject(container, measured, start=pts[1], end=measured["duration_ts"],
                           attempt_id="tf4-mix-1", revision="rev-tf4-mix-1")
    assert (half_open["end_is_stream_tail"], tail["end_is_stream_tail"]) == (False, True)
    case = _honest_case(tmp_path, monkeypatch, container=container, records=[half_open, tail],
                        attempt_id="tf4-mix-1", revision="rev-tf4-mix-1")
    assert [o["end_is_stream_tail"] for o in case["attestation"]["observations"]] == [False, True]

    for index, record in enumerate((half_open, tail)):
        receipt = _receipt(case, subject_ref=record["refinement_id"], authority_record=record,
                           out_name=f"mixed-{index}")
        assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
        assert receipt["m3_blocked_by"] is None
        assert receipt["evidence_errors"] == []
        # The sibling's record must NOT satisfy this subject (the tail flag differs).
        sibling = tail if index == 0 else half_open
        refused = _receipt(case, subject_ref=record["refinement_id"], authority_record=sibling,
                           out_name=f"mixed-sibling-{index}")
        assert refused["m3_would_be_claimable"] is False
        assert INVALID in refused["evidence_errors"]


#: CFR-class synthetic shapes: the control can be the candidate itself, so a COMPLETE claimable
#: receipt is reachable and the authority gate is the only new variable.
CFR_SHAPES = ("cfr_half_open", "cfr_stream_tail", "cfr_rational_30000_1001", "cfr_b_frame_reorder")


def _cfr_shape(tmp_path, monkeypatch, name):
    if name == "cfr_half_open":
        container = _container(tmp_path, "half-open.mp4", deltas=(40, 40, 40, 40))
        recipe = None
    elif name == "cfr_stream_tail":
        container = _container(tmp_path, "tail.mp4", deltas=(40, 40, 40, 40))
        recipe = None
    elif name == "cfr_rational_30000_1001":
        container = _container(tmp_path, "rational.mp4", recipe="cfr_30000_1001")
        recipe = "cfr_30000_1001"
    elif name == "cfr_b_frame_reorder":
        container = _container(tmp_path, "reorder.mp4", recipe="ctts_reorder_signed")
        recipe = "ctts_reorder_signed"
    else:  # pragma: no cover - guarded by the parametrization
        raise AssertionError(name)

    measured = parse_iso_bmff_timing(container)
    if recipe == "cfr_30000_1001":
        assert measured["media_timescale"] == 30000
        pts = list(measured["pts_ticks"])
        deltas = {b - a for a, b in zip(pts, pts[1:])}
        assert deltas == {1001}, "the rational 30000/1001 recipe must keep its 1001-tick cadence"
    if recipe == "ctts_reorder_signed":
        assert measured["has_b_frames"] == 1
        assert measured["pts_equals_dts"] is False

    pts = list(measured["pts_ticks"])
    # The tail shape uses the measured stream end (NOT a PTS member); every other shape uses two
    # real presentation-PTS members (a half-open interval).
    end = measured["duration_ts"] if name == "cfr_stream_tail" else pts[1]
    record = _refine_subject(container, measured, start=pts[0], end=end,
                             attempt_id=f"tf4-{name}", revision=f"rev-tf4-{name}")
    assert record["end_is_stream_tail"] is (name == "cfr_stream_tail")
    assert record["time_domain"] == "source_pts"

    case = _honest_case(tmp_path, monkeypatch, container=container, records=[record],
                        attempt_id=f"tf4-{name}", revision=f"rev-tf4-{name}")
    case["record"] = record
    return case


@pytest.mark.parametrize("name", CFR_SHAPES)
def test_cfr_interval_shapes_reach_claimability(tmp_path, monkeypatch, name):
    """Stream-tail, half-open, rational 30000/1001 and composition-offset (B-frame) subjects.

    Each is produced by the REAL refinement producer from its REAL recipe and must reach a
    complete claimable receipt with the honest authority; the measured observation interval must be
    the record's interval exactly.
    """
    case = _cfr_shape(tmp_path, monkeypatch, name)
    record = case["record"]
    observation = case["attestation"]["observations"][0]
    assert (observation["time_domain"], observation["start_ticks"], observation["end_ticks"],
            observation["end_is_stream_tail"]) == (
        record["time_domain"], record["start_ticks"], record["end_ticks"],
        record["end_is_stream_tail"])
    assert observation["endpoints_are_pts_members"] is True

    receipt = _receipt(case, subject_ref=record["refinement_id"], authority_record=record,
                       out_name="shape")
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []


#: VFR-class synthetic shapes.  ``build_discriminating_report`` REQUIRES the control to be measured
#: CFR, and the receipt requires the discriminating control to be the SELECTED candidate
#: (``DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`` / ``CANDIDATE_IDENTITY_UNBOUND``), so a
#: VFR candidate is non-claimable on that PRE-EXISTING axis by construction -- exactly as the
#: coordinator documents (VFR is a temporal path, not a claimability path).  The honest-shape lock
#: here is that the NEW authority axis is NOT the one refusing it: with the honest record supplied
#: there is NO ``SUBJECT_AUTHORITY_*`` error at all.
VFR_SHAPES = ("vfr_nonuniform", "duplicate_pts_retained")


@pytest.mark.parametrize("name", VFR_SHAPES)
def test_vfr_and_duplicate_pts_shapes_are_not_refused_by_the_authority_axis(tmp_path, monkeypatch,
                                                                          name):
    container = _container(tmp_path, f"{name}.mp4", recipe=name)
    control = _container(tmp_path, "cfr-control.mp4", deltas=(40, 40, 40, 40))
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    if name == "vfr_nonuniform":
        deltas = {b - a for a, b in zip(pts, pts[1:])}
        assert len(deltas) > 1, "the VFR recipe must carry non-uniform deltas"
    else:
        assert len(pts) != len(set(pts)), "the duplicate-PTS recipe must retain a repeated PTS"
    record = _refine_subject(container, measured, start=pts[0], end=pts[1],
                             attempt_id=f"tf4-{name}", revision=f"rev-tf4-{name}")
    case = _honest_case(tmp_path, monkeypatch, container=container, records=[record],
                        attempt_id=f"tf4-{name}", revision=f"rev-tf4-{name}",
                        control=control, fixture=container)

    claimable_with = _receipt(case, subject_ref=record["refinement_id"],
                              authority_record=record, out_name="with-authority")
    assert claimable_with["m3_would_be_claimable"] is False
    assert claimable_with["m3_blocked_by"] == "CANDIDATE_IDENTITY_UNBOUND", (
        claimable_with["evidence_errors"])
    assert _authority_axes(claimable_with) == []
    assert claimable_with["subject_authority_errors"] == []
    # The pre-existing axis is identical with and without the authority: the new gate added nothing
    # except the (now absent) absence error.
    without = _receipt(case, subject_ref=record["refinement_id"], out_name="without-authority")
    assert _non_authority_errors(without) == _non_authority_errors(claimable_with)
    assert _authority_axes(without) == [NOT_BOUND]


# ============================================================================================
# 5. audio-first container whose SOLE video trak is ordinal 1
# ============================================================================================
def test_audio_first_sole_video_trak_ordinal_one_is_claimable_with_correct_authority(tmp_path,
                                                                                    monkeypatch):
    """An audio-first container (video trak ordinal 1) yields a complete claimable receipt.

    The measurement deliberately omits ``selected_stream_index``, so the container's own selection
    rule must resolve the single ``vide`` trak at ordinal 1 and the whole authority cross-binding
    (stream identity included) must accept it.
    """
    container = _container(tmp_path, "audio_then_video.mp4", recipe="audio_then_video")
    measured = parse_iso_bmff_timing(container)
    assert measured["stream_index"] == 1, "the sole video timing trak is ordinal 1"
    assert measured["stream_handler"] == "vide"
    pts = list(measured["pts_ticks"])
    record = _refine_subject(container, measured, start=pts[0], end=pts[-1],
                             attempt_id="tf4-trak1", revision="rev-tf4-trak1")
    assert record["stream_index"] == 1
    case = _honest_case(tmp_path, monkeypatch, container=container, records=[record],
                        attempt_id="tf4-trak1", revision="rev-tf4-trak1")

    receipt = _receipt(case, subject_ref=record["refinement_id"], authority_record=record,
                       out_name="trak1")
    assert receipt["m3_would_be_claimable"] is True, receipt["evidence_errors"]
    assert receipt["m3_blocked_by"] is None
    assert receipt["evidence_errors"] == []
    assert receipt["container_source_sha256"] == measured["source_bytes_sha256"]
    # The wrong stream index is still refused (the authority carries the exact measured stream).
    tampered = copy.deepcopy(record)
    tampered["stream_index"] = 0
    refused = _receipt(case, subject_ref=record["refinement_id"], authority_record=tampered,
                       out_name="trak0")
    assert refused["m3_would_be_claimable"] is False
    assert "SUBJECT_AUTHORITY_STREAM_MISMATCH" in refused["evidence_errors"]


# ============================================================================================
# 6. the M-owned harness caller (second unwired caller) + run_chain honest shapes
# ============================================================================================
CHAIN_CASES = [("F1", "real"), ("F1", "recipe"), ("F2", "real"), ("F2", "recipe"),
               ("F3", "real"), ("F3", "recipe")]


@pytest.mark.parametrize("scenario,source_kind", CHAIN_CASES,
                         ids=[f"{s}-{k}" for s, k in CHAIN_CASES])
def test_run_chain_harness_stays_blocked_only_on_suite_completeness(tmp_path, monkeypatch,
                                                                   scenario, source_kind):
    """``gate3.functional_prototype.run_chain`` F1/F2/F3 x {real, recipe} is unchanged.

    * the harness's OWN exit verdict ``all_checks_passed`` is still ``True`` (the exit gate is
      conjunctive over its named checks and the verifier report; it never consults receipt
      claimability);
    * the harness receipt is DIAGNOSTIC-NONCLAIMABLE with ``SUBJECT_AUTHORITY_NOT_BOUND`` because
      that M-owned caller at ``src/gate3/functional_prototype.py:867`` is NOT wired (frozen
      second unwired caller -- Root-M owns that file, so this is recorded, not repaired);
    * ``m3_blocked_by`` is the PRE-EXISTING ``SUITE_COMPLETENESS_NOT_DERIVED`` (the A-prime gates
      are appended LAST, so no pre-existing blocker changed);
    * no OTHER authority axis was added.
    """
    from gate3 import functional_prototype as fp

    monkeypatch.chdir(REPO_ROOT)
    summary = fp.run_chain(out_dir=str(tmp_path / "chain"), scenario=scenario,
                           source_kind=source_kind,
                           attempt_id=f"tf4-honest-{scenario}-{source_kind}",
                           run_id="tf4-honest-run")

    assert summary["all_checks_passed"] is True, summary["failed_required_checks"]
    assert summary["verifier"]["agreement"] == "AGREE"
    assert summary["verifier"]["verdict"] == "PASS"
    assert summary["technical_qc"]["status"] == "PASS"

    receipt = summary["receipt"]
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] == "SUITE_COMPLETENESS_NOT_DERIVED"
    assert _authority_axes(receipt) == [NOT_BOUND]
    assert receipt["subject_authority_errors"] == [NOT_BOUND]
    # Every non-authority error belongs to the harness's own PRE-EXISTING suite-completeness
    # DERIVATION family (the harness records ``harness-local:*`` steps and is explicitly not the
    # suite runner, so the expected module inventory is unsatisfied), so the A-prime change added no
    # other error axis to this honest shape.  The family is asserted rather than the exact list: the
    # expected inventory is derived from ``load_bearing_digests(Path.cwd())``, so the MEMBERSHIP of
    # ``MODULE_EXECUTION_RECORD_MISSING:*`` legitimately moves with the repository's test inventory
    # (adding this very test module adds one such name) while the axes and the blocked_by do not.
    allowed_families = ("SUITE_COMPLETENESS_NOT_DERIVED", "MODULE_EXECUTION_RECORD_MISSING",
                        "MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY")
    unexpected = [e for e in _non_authority_errors(receipt)
                  if e.split(":", 1)[0] not in allowed_families]
    assert unexpected == [], receipt["evidence_errors"]


def test_harness_caller_is_the_frozen_second_unwired_caller_and_is_byte_identical_to_base():
    """The M-owned harness caller is UNCHANGED vs the A-prime base and does not pass the authority.

    Two independent facts: (a) the module's ``build_receipt`` call site omits the new semantic input
    (so the harness receipt is non-claimable BY CONSTRUCTION, not by a weakened gate); (b) the file
    is byte-identical to the A-prime continuation base ``32a587a0`` -- the A-prime repair is
    confined to ``src/gate3/{evidence,qc,receipt,refinement}.py``.
    """
    import inspect

    assert hashlib.sha256(HARNESS_PATH.read_bytes()).hexdigest() == HARNESS_BASE_SHA256, (
        "src/gate3/functional_prototype.py must stay byte-identical to the A-prime base; a change "
        "here is a separate owned delta, not part of the A-prime honest-path lock")

    keywords: dict = {}
    for node in ast.walk(ast.parse(HARNESS_PATH.read_text())):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "build_receipt":
            keywords = {kw.arg for kw in node.keywords if kw.arg}
    assert keywords, "the harness receipt call site must resolve"
    assert "authoritative_subject_record" not in keywords
    assert keywords <= set(inspect.signature(build_receipt).parameters)


# ============================================================================================
# 7. fuzz: the whole authority input, and the three consumer surfaces
# ============================================================================================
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


class _ExplodingGet(dict):
    """A ``dict`` SUBCLASS whose own ``.get`` raises (record access must fail closed)."""

    def get(self, *args, **kwargs):
        raise RuntimeError("hostile get")


class _ExplodingEq:
    def __eq__(self, other):
        raise RuntimeError("hostile eq")

    def __ne__(self, other):
        raise RuntimeError("hostile ne")


class _NonSerializable:
    def __reduce__(self):
        raise TypeError("not serializable")


class _ExplodingMapping:
    """Not a ``dict``: an object exposing ``get`` must never be called as a resolver."""

    def get(self, *args, **kwargs):
        raise RuntimeError("hostile resolver")


#: (id, factory) -- factories so a mutable value can never leak between cases.
AUTHORITY_FUZZ = (
    ("none", lambda: None),
    ("zero", lambda: 0),
    ("one", lambda: 1),
    ("true", lambda: True),
    ("false", lambda: False),
    ("float", lambda: 1.5),
    ("nan", lambda: float("nan")),
    ("inf", lambda: float("inf")),
    ("str", lambda: "MEASURED"),
    ("lying-str", lambda: _LyingStr("MEASURED")),
    ("lying-int", lambda: _LyingInt(0)),
    ("bytes", lambda: b"{}"),
    ("bytearray", lambda: bytearray(b"{}")),
    ("empty-list", lambda: []),
    ("list", lambda: [{"evidence_class": "MEASURED"}]),
    ("empty-tuple", lambda: ()),
    ("set", lambda: {"evidence_class"}),
    ("empty-dict", lambda: {}),
    ("blocked-dict", lambda: {"blocked": "NAMED_BYTES_UNMEASURABLE"}),
    ("exploding-get", lambda: _ExplodingGet({"evidence_class": "MEASURED"})),
    ("exploding-eq", lambda: _ExplodingEq()),
    ("non-serializable", lambda: _NonSerializable()),
    ("exploding-mapping", lambda: _ExplodingMapping()),
    ("big-int", lambda: 10 ** 40),
    ("complex", lambda: complex(1, 1)),
    ("object", lambda: object()),
    ("type", lambda: dict),
    ("lambda", lambda: (lambda: None)),
)


@pytest.mark.parametrize("case_id,factory", AUTHORITY_FUZZ, ids=[c for c, _ in AUTHORITY_FUZZ])
def test_fuzzing_the_authority_input_never_raises_from_build_receipt(cfr_case, case_id, factory):
    """Adversarial / wrong-typed / non-serializable authority values refuse CLOSED, never raise."""
    value = factory()
    receipt = _receipt(cfr_case, subject_ref=cfr_case["record"]["refinement_id"],
                       authority_record=value, out_name=f"fuzz-{case_id}")
    assert isinstance(receipt, dict)
    assert receipt["m3_would_be_claimable"] is False
    assert receipt["m3_blocked_by"] in (NOT_BOUND, INVALID)
    assert receipt["subject_authority_errors"], case_id


#: Field-level mutations of the HONEST record (every identity-bearing field, plus structural ones).
#: The flag is ``True`` when the mutation destroys an identity the record itself must carry, so the
#: record can no longer be the authority and the receipt MUST refuse it.  Two mutations do NOT
#: destroy authority and are therefore totality-only: ``evidence_digest`` is a declared CHECK on an
#: independently RECOMPUTED identity (a missing declaration adds nothing and a wrong one is a
#: refusal), and an unknown extra key is not part of the evidence projection.
RECORD_FIELD_FUZZ = (
    ("attempt_id", None, True), ("attempt_id", "", True), ("attempt_id", 5, True),
    ("attempt_id", True, True),
    ("source_revision_id", None, True), ("source_revision_id", 5, True),
    ("stream_index", None, True), ("stream_index", "0", True), ("stream_index", 0.0, True),
    ("stream_index", False, True), ("stream_index", _LyingInt(0), True),
    ("start_ticks", None, True), ("start_ticks", 0.0, True), ("start_ticks", "0", True),
    ("start_ticks", True, True),
    ("end_ticks", None, True), ("end_ticks", 1.5, True), ("end_ticks", _LyingInt(80), True),
    ("time_domain", None, True), ("time_domain", "SOURCE_PTS", True),
    ("time_domain", _LyingStr("source_pts"), True),
    ("source_content_digest", None, True), ("source_content_digest", 0, True),
    ("source_content_digest", "0" * 64, True),
    ("refinement_id", None, True), ("refinement_id", "ref_deadbeefdeadbeef", True),
    ("evidence_digest", None, False), ("evidence_digest", "0" * 64, True),
    ("evidence_digest", 5, True),
    ("evidence_class", None, True), ("evidence_class", "MATCHED", True),
    ("evidence_class", _LyingStr("MEASURED"), True),
    ("end_is_stream_tail", "false", True),
    ("unknown_key", {"a": [1, 2]}, False),
)


@pytest.mark.parametrize("field,value,must_refuse", RECORD_FIELD_FUZZ,
                         ids=[f"{f}={v!r}" for f, v, _ in RECORD_FIELD_FUZZ])
def test_fuzzing_the_authority_record_fields_never_raises_from_build_receipt(cfr_case, field,
                                                                           value, must_refuse):
    """A corrupted authority RECORD never raises, and refuses whenever its identity is destroyed."""
    record = copy.deepcopy(cfr_case["record"])
    record[field] = value

    receipt = _receipt(cfr_case, subject_ref=cfr_case["record"]["refinement_id"],
                       authority_record=record, out_name="fuzz-field")
    assert isinstance(receipt, dict)
    if must_refuse:
        assert receipt["m3_would_be_claimable"] is False, (field, value)
        assert receipt["subject_authority_errors"], (field, value)
    else:
        # Totality lock: whether or not this mutation refuses, it is a receipt and never a raise.
        assert receipt["m3_blocked_by"] is None or isinstance(receipt["m3_blocked_by"], str)
        assert isinstance(receipt["evidence_errors"], list)

    # The other two consumer surfaces must not raise either.
    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": cfr_case["attestation"].get("verifier_entry_point_id"),
         "checks": [], "attestation": cfr_case["attestation"], "mandatory_checks_passed": False},
        subject_ref=record.get("refinement_id") if isinstance(record.get("refinement_id"), str)
        else cfr_case["record"]["refinement_id"],
        source_content_digest=cfr_case["measurement"]["source_bytes_sha256"],
        stream_index=cfr_case["measurement"]["stream_index"],
        expected_verifier_attempt_id=cfr_case["attempt_id"])
    assert isinstance(errors, list)

    qc = QCReport(report_id="tf4-qc", artifact_id="tf4-artifact", qc_scope="technical",
                  checks=[{"check": "tf4", "result": "PASS", "evidence_class": "MEASURED"}],
                  supporting_evidence_refs=[cfr_case["record"]["refinement_id"]],
                  verifier_attestation=cfr_case["attestation"],
                  source_content_digest=cfr_case["measurement"]["source_bytes_sha256"],
                  support_records={cfr_case["record"]["refinement_id"]: record})
    assert qc.status in ("PASS", "BLOCKED", "REVISE", "DRAFT")


#: The SEAM corpus: identical to :data:`AUTHORITY_FUZZ` EXCEPT the two hostile-PROTOCOL objects,
#: which are DELIBERATELY EXCLUDED here and recorded as lane findings instead of being asserted:
#:
#: * ``exploding-get`` -- a ``dict`` SUBCLASS whose own ``.get`` raises -- makes ``QCReport.status``
#:   raise ``RuntimeError`` out of the support-record access.  VERIFIED PRE-EXISTING and NOT
#:   introduced by the A-prime unification: the A-prime base ``32a587a0:src/gate3/qc.py``
#:   ``may_consume_for_binding_origin`` raises from its own first record access
#:   (``if record.get("source_content_digest")!=source_content_digest``) before any new primitive is
#:   reached.  Finding ``F-TF4-01``.
#: * ``exploding-eq`` -- an object whose ``__eq__`` raises -- makes ``verify_verifier_report`` raise
#:   from ``subject_ref not in att["subject_assertion_refs"]``.  That line is byte-identical at the
#:   A-prime base (``32a587a0:src/gate3/receipt.py:355``) and the value is a ``subject_ref`` input,
#:   not the A-prime authority input.  Finding ``F-TF4-02``.
#:
#: ``build_receipt`` -- the surface the A-prime authority input actually enters -- is TOTAL over the
#: FULL corpus including both (locked above).  A crashing refusal is not a fail-closed refusal, so
#: the exclusion is recorded, not silently absorbed.
SEAM_FUZZ = tuple((case_id, factory) for case_id, factory in AUTHORITY_FUZZ
                  if case_id not in ("exploding-get", "exploding-eq"))


@pytest.mark.parametrize("case_id,factory", SEAM_FUZZ, ids=[c for c, _ in SEAM_FUZZ])
def test_fuzzing_the_authority_input_never_raises_from_the_qc_and_verifier_seams(cfr_case, case_id,
                                                                                factory):
    """``QCReport.status`` and ``verify_verifier_report`` stay total over the fuzz corpus."""
    value = factory()
    ref = cfr_case["record"]["refinement_id"]

    accepted, errors = verify_verifier_report(
        {"verifier_entry_point_id": cfr_case["attestation"].get("verifier_entry_point_id"),
         "checks": [], "attestation": cfr_case["attestation"], "mandatory_checks_passed": False},
        subject_ref=value, source_content_digest=cfr_case["measurement"]["source_bytes_sha256"],
        stream_index=cfr_case["measurement"]["stream_index"],
        expected_verifier_attempt_id=cfr_case["attempt_id"])
    assert isinstance(errors, list)

    qc = QCReport(report_id="tf4-qc", artifact_id="tf4-artifact", qc_scope="technical",
                  checks=[{"check": "tf4", "result": "PASS", "evidence_class": "MEASURED"}],
                  supporting_evidence_refs=[ref],
                  verifier_attestation=cfr_case["attestation"],
                  source_content_digest=cfr_case["measurement"]["source_bytes_sha256"],
                  support_records={ref: value})
    assert qc.status in ("PASS", "BLOCKED", "REVISE", "DRAFT")
