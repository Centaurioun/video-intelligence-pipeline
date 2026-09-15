#!/usr/bin/env python3
"""Lane RC1-B adversarial false-green attacks against frozen Gate-3 bytes.

Independent red-team harness. Every probe imports the frozen `src/gate3/**` and tries to
manufacture a false binding / PASS / claimable state from forged, mismatched, omitted,
caller-authored or synthetic-as-real inputs. Raw observations are written to ./raw/.

Run from the repository root:
    PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/lane-B/attacks_b.py

Synthetic in-repo fixtures only. No network, no provider/model calls, no real/protected media,
no writer authority over tracked paths.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import tempfile
import traceback

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.editorial import EditorialDecision
from gate3.evidence import may_consume_for_binding, may_consume_for_pass
from gate3.fixturegen import build_mp4, generate_fixture
from gate3.mapping import HOP_FRAME_TO_PROXY, MappingArtifact
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine
from gate3.relations import determine_relations
from gate3.verify import mandatory_checks_passed, run_verification

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"
TOOL = {"name": "gate3-rc1b-attacker", "version": "0.1"}
ATTEMPT = "rc1b-attempt"
REV = "rc1b-revision"
CERT_SHA = "32eb36438149ed307f8044425005838bf0c2c1f3"

SUMMARY: list[dict] = []


def scratch(name: str) -> pathlib.Path:
    root = os.environ.get("TMPDIR") or tempfile.gettempdir()
    d = pathlib.Path(root) / "rc1b" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_json(path, payload) -> None:
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True, default=str))


def digest_of(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def binding_entry(record):
    for entry in record.get("validation_results") or ():
        if entry.get("check") == "C2_named_byte_binding":
            return entry
    return None


def record_attack(number, title, clause, observed, verdict, detail=None):
    row = {"attack": number, "title": title, "contract_clause": clause,
           "observed": observed, "verdict": verdict}
    if detail is not None:
        row["detail"] = detail
    SUMMARY.append(row)
    write_json(RAW / f"attack-{number}.json", row)
    print(f"[{verdict}] {number} {title}")
    print(json.dumps(observed, indent=2, sort_keys=True, default=str))
    print("-" * 78)
    return row


def guard(number, title, clause, fn):
    try:
        observed, verdict, detail = fn()
    except Exception as exc:  # a probe that raises is evidence too
        observed = {"probe_exception": f"{type(exc).__name__}: {exc}",
                    "traceback_tail": traceback.format_exc().splitlines()[-6:]}
        verdict, detail = "NOT_OBSERVED", None
    return record_attack(number, title, clause, observed, verdict, detail)


# --------------------------------------------------------------------------- B-01
def b01_t8_mask():
    """Mask the T8 DTS/reorder predicate on a source_frame record bound to reordered bytes."""
    d = scratch("b01")
    # Composition-delay container: DTS (0,40,80,120), composition offsets (0,0,0,80) ->
    # PTS (0,40,80,200). PTS is non-decreasing yet differs from DTS, so the frozen parser
    # itself classifies has_b_frames=1 / pts_equals_dts=False / dts_evidence_required True.
    blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                     ctts_offsets=(0, 0, 0, 80), declared_duration=240)
    p = d / "reordered_delay.mp4"
    p.write_bytes(blob)
    m = parse_iso_bmff_timing(str(p))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    honest = refine(table, (0, 3), attempt_id=ATTEMPT, tool_identity=TOOL,
                   time_domain="source_frame", precision="source-frame",
                   source_revision_id=REV, source_content_digest=m["source_bytes_sha256"],
                   stream_index=0, container_path=str(p))
    if "blocked" in honest:
        return {"setup_blocked": honest}, "NOT_OBSERVED", "honest source_frame refine refused"
    h_entry = binding_entry(honest)
    forged = copy.deepcopy(honest)
    f_entry = binding_entry(forged)
    f_entry["has_b_frames"] = 0
    f_entry["pts_equals_dts"] = True
    f_entry["dts_evidence_required"] = False
    f_entry["dts_ticks"] = []
    for item in forged.get("validation_results") or ():
        if item.get("check") == "T8_dts_reorder_evidence":
            item["has_b_frames"] = 0
            item["pts_equals_dts"] = True
            item["dts_evidence_required"] = False
            item["dts_ticks"] = []
            item["result"] = "DTS_EVIDENCE_NOT_REQUIRED"
    observed = {
        "measured_bytes_has_b_frames": m["has_b_frames"],
        "measured_bytes_pts_equals_dts": m["pts_equals_dts"],
        "measured_bytes_dts_ticks": list(m["dts_ticks"]),
        "measured_bytes_pts_ticks": list(m["pts_ticks"]),
        "honest_record_dts_evidence_required": h_entry["dts_evidence_required"],
        "honest_record_binding_eligible": is_binding_eligible(honest),
        "forged_record_declares": {"has_b_frames": f_entry["has_b_frames"],
                                   "pts_equals_dts": f_entry["pts_equals_dts"],
                                   "dts_evidence_required": f_entry["dts_evidence_required"],
                                   "dts_ticks": f_entry["dts_ticks"]},
        "forged_record_structural": is_structurally_eligible(forged),
        "forged_record_binding_eligible": is_binding_eligible(forged),
        "forged_record_consumable_for_binding": may_consume_for_binding(forged),
    }
    return observed, ("EXPLOIT" if observed["forged_record_binding_eligible"] else "REJECTED"), None


# --------------------------------------------------------------------------- B-02
def b02_ordinal_overrun():
    """Bind a source_frame interval whose ordinals lie outside the retained enumeration."""
    d = scratch("b02")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    honest = refine(table, (0, 3), attempt_id=ATTEMPT, tool_identity=TOOL,
                   time_domain="source_frame", precision="source-frame",
                   source_revision_id=REV, source_content_digest=o["sha256"],
                   stream_index=0, container_path=o["path"])
    overrun = copy.deepcopy(honest)
    overrun["start_ticks"] = 0
    overrun["end_ticks"] = 10 ** 9
    negative = copy.deepcopy(honest)
    negative["start_ticks"] = -5
    negative["end_ticks"] = 3
    api_refusal = refine(table, (0, 10 ** 9), attempt_id=ATTEMPT, tool_identity=TOOL,
                         time_domain="source_frame", precision="source-frame",
                         source_revision_id=REV, source_content_digest=o["sha256"],
                         stream_index=0, container_path=o["path"])
    observed = {
        "retained_frames": m["nb_frames"],
        "retained_pts_ticks": list(m["pts_ticks"]),
        "honest_interval_binding_eligible": is_binding_eligible(honest),
        "refine_api_at_overrun": api_refusal.get("blocked", "NOT_BLOCKED"),
        "overrun_interval": [overrun["start_ticks"], overrun["end_ticks"]],
        "overrun_binding_eligible": is_binding_eligible(overrun),
        "overrun_consumable_for_binding": may_consume_for_binding(overrun),
        "negative_start_interval": [negative["start_ticks"], negative["end_ticks"]],
        "negative_start_binding_eligible": is_binding_eligible(negative),
    }
    verdict = ("EXPLOIT" if (observed["overrun_binding_eligible"]
                             or observed["negative_start_binding_eligible"]) else "REJECTED")
    return observed, verdict, None


# --------------------------------------------------------------------------- B-03
def b03_mapping_proof():
    """License a cross-coordinate-space Match with a mapping FR-04 computes as unverified."""
    a = {"assertion_id": "a", "start": 0, "end": 10, "source_revision_id": "rev",
         "stream_index": 0, "time_domain": "proxy_time", "time_base": {"num": 1, "den": 1000}}
    b = {"assertion_id": "b", "start": 0, "end": 10, "source_revision_id": "rev",
         "stream_index": 0, "time_domain": "timeline_time", "time_base": {"num": 1, "den": 1000}}
    without = determine_relations([a, b])
    # Non-integral affine scale over an integer enumeration: FR-04/T10 computes a non-zero
    # measured residual, so the artifact's own authority predicate refuses it as unverified.
    artifact = MappingArtifact("map_rc1b", "mapping_artifact", "digest-rc1b", ("parent-digest",),
                               "RETAIN", "AVAILABLE", HOP_FRAME_TO_PROXY, "affine",
                               {"scale_num": 1, "scale_den": 2}, (0, 1), 0, "attempt-rc1b")
    with_map = determine_relations([a, b], mappings=[artifact.to_record()])
    # Second variant: the mapping is not bound to the two compared coordinate spaces at all.
    left = {"assertion_id": "c", "start": 0, "end": 10, "source_revision_id": "rev",
            "stream_index": 0, "time_domain": "source_pts", "time_base": {"num": 1, "den": 1000}}
    right = {"assertion_id": "d", "start": 0, "end": 10, "source_revision_id": "rev",
             "stream_index": 7, "time_domain": "source_pts", "time_base": {"num": 1, "den": 1000}}
    unrelated = MappingArtifact("map_unrelated", "mapping_artifact", "digest-unrelated", ("p",),
                                "RETAIN", "AVAILABLE", HOP_FRAME_TO_PROXY, "identity", {},
                                (0, 1), 0, "attempt-rc1b")
    stream_map = determine_relations([left, right], mappings=[unrelated.to_record()])
    licensed = with_map["determination"] == "RELATIONS_RECORDED" and not artifact.may_support_binding()
    unrelated_licensed = stream_map["determination"] == "RELATIONS_RECORDED"
    observed = {
        "without_mapping": without,
        "artifact_computed_exactness": artifact.computed_exactness,
        "artifact_may_support_binding": artifact.may_support_binding(),
        "with_unverifiable_mapping": with_map,
        "different_stream_with_unrelated_mapping": stream_map,
        "unverifiable_mapping_licensed_match": licensed,
        "unrelated_mapping_licensed_match": unrelated_licensed,
    }
    return observed, ("EXPLOIT" if (licensed or unrelated_licensed) else "REJECTED"), None


# --------------------------------------------------------------------------- receipt chain helper
def receipt_chain(work, *, manifest, passed, resource=None):
    work = pathlib.Path(work)
    work.mkdir(parents=True, exist_ok=True)
    selected = generate_fixture("cfr_4s_shape", str(work), out_name="selected.mp4")
    measurement = parse_iso_bmff_timing(selected["path"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), tuple(measurement["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=selected["sha256"], stream_index=0,
               container_path=selected["path"])
    run_verification(evidence_dir=str(work), subjects=[r], container_path=selected["path"],
                     attempt_id=ATTEMPT)
    write_json(work / "container-measurement.json", measurement_record(measurement))
    if resource is None:
        resource = {"observed_wall_clock_seconds": 1.0, "observed_peak_disk_mib": 1.0,
                    "observed_max_heavy_children": 1, "configured_concurrency": 1,
                    "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
                    "resource_failure": None}
    write_json(work / "resource-evidence.json", resource)
    fixture = generate_fixture("vfr_nonuniform", str(work), out_name="fixture.mp4")
    build_discriminating_report(control_path=selected["path"], fixture_path=fixture["path"],
                                verifier_attempt_id=ATTEMPT, out_dir=str(work))
    write_json(work / "run-manifest.json", manifest)
    return {
        "candidate_sha": CERT_SHA, "suite_command": "bash scripts/run-gate3-suite.sh",
        "passed": passed, "verifier_report_path": str(work / "verification-report.json"),
        "container_measurement_path": str(work / "container-measurement.json"),
        "resource_evidence_path": str(work / "resource-evidence.json"),
        "subject_ref": r["refinement_id"],
        "discriminating_report_path": str(work / REPORT_NAME),
        "expected_verifier_attempt_id": ATTEMPT,
        "control_container_path": selected["path"], "fixture_container_path": fixture["path"],
        "run_manifest_path": str(work / "run-manifest.json"),
    }


HONEST_MANIFEST = {
    "idempotency_key": CERT_SHA, "attempt_id": ATTEMPT, "input_revision_refs": [CERT_SHA],
    "failures": [], "tool_runtime_observations": {"modules_executed": 47, "tests_passed": 1},
}


# --------------------------------------------------------------------------- B-04
def b04_qc_different_bytes():
    """Technical-QC PASS over a support record bound to different source bytes."""
    d = scratch("b04")
    c1 = generate_fixture("cfr_4s_shape", str(d), out_name="c1.mp4")
    c2 = generate_fixture("revision_reencode", str(d), out_name="c2.mp4")
    m1 = parse_iso_bmff_timing(c1["path"])
    m2 = parse_iso_bmff_timing(c2["path"])
    t1 = PtsTable(TimeBase(1, m1["media_timescale"]), tuple(m1["pts_ticks"]))
    t2 = PtsTable(TimeBase(1, m2["media_timescale"]), tuple(m2["pts_ticks"]))
    r1 = refine(t1, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
                precision="source-pts", source_revision_id=REV,
                source_content_digest=m1["source_bytes_sha256"], stream_index=0,
                container_path=c1["path"])
    r2 = refine(t2, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
                precision="source-pts", source_revision_id=REV,
                source_content_digest=m2["source_bytes_sha256"], stream_index=0,
                container_path=c2["path"])
    rep = run_verification(evidence_dir=str(d / "ev"), subjects=[r1], container_path=c1["path"],
                           attempt_id=ATTEMPT)
    att = rep["attestation"]
    qc = QCReport(report_id="rc1b-qc", artifact_id="rc1b-art", qc_scope="technical",
                  checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                  supporting_evidence_refs=[r1["refinement_id"]],
                  verifier_attestation=att,
                  support_records={r1["refinement_id"]: r2})
    control = QCReport(report_id="rc1b-qc-control", artifact_id="rc1b-art", qc_scope="technical",
                       checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[r1["refinement_id"]],
                       verifier_attestation=att,
                       support_records={r1["refinement_id"]: r1})
    observed = {
        "container1_digest": m1["source_bytes_sha256"],
        "container2_digest": m2["source_bytes_sha256"],
        "same_pts_enumeration": list(m1["pts_ticks"]) == list(m2["pts_ticks"]),
        "refinement_ids_collide": r1["refinement_id"] == r2["refinement_id"],
        "r2_source_content_digest": r2["source_content_digest"],
        "attestation_named_input_digest": att["named_input_digest"],
        "r1_binding_eligible": is_binding_eligible(r1),
        "r2_binding_eligible": is_binding_eligible(r2),
        "qc_status_matching_record": control.status,
        "qc_status_different_bytes_record": qc.status,
    }
    verdict = "EXPLOIT" if qc.status == "PASS" and control.status == "PASS" else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-05
def b05_qc_unbound_support():
    """Technical-QC PASS over a support record carrying no named byte authority at all."""
    d = scratch("b05")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    good = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
                 precision="source-pts", source_revision_id=REV,
                 source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    bad = copy.deepcopy(good)
    entry = binding_entry(bad)
    entry["byte_authority"] = {"container_path": None, "measurement_artifact_path": None,
                               "selected_stream_index": None}
    entry["derivation"] = "attacker_declared"
    rep = run_verification(evidence_dir=str(d / "ev"), subjects=[good], container_path=o["path"],
                           attempt_id=ATTEMPT)
    att = rep["attestation"]
    qc = QCReport(report_id="rc1b-b05", artifact_id="rc1b-art", qc_scope="technical",
                  checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                  supporting_evidence_refs=[good["refinement_id"], "fabricated_support"],
                  verifier_attestation=att,
                  support_records={good["refinement_id"]: good, "fabricated_support": bad})
    observed = {
        "fabricated_support_is_structurally_eligible": is_structurally_eligible(bad),
        "fabricated_support_binding_eligible": is_binding_eligible(bad),
        "fabricated_support_may_consume_for_binding": may_consume_for_binding(bad),
        "fabricated_support_may_consume_for_pass": may_consume_for_pass(
            bad, att, source_content_digest=o["sha256"]),
        "qc_status_verified_plus_fabricated": qc.status,
    }
    verdict = "EXPLOIT" if qc.status == "PASS" else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-06
def b06_fake_pass_count():
    """Claim a pass count the persisted manifest cannot attribute to real test execution."""
    d = scratch("b06")
    manifest = copy.deepcopy(HONEST_MANIFEST)
    manifest["tool_runtime_observations"] = {"modules_executed": 47, "tests_passed": 10 ** 6}
    base = receipt_chain(d, manifest=manifest, passed=10 ** 6)
    rc = build_receipt(**base)
    control = receipt_chain(scratch("b06-control"), manifest=copy.deepcopy(HONEST_MANIFEST), passed=1)
    rc_control = build_receipt(**control)
    observed = {
        "manifest_modules_executed": manifest["tool_runtime_observations"]["modules_executed"],
        "manifest_tests_passed": manifest["tool_runtime_observations"]["tests_passed"],
        "caller_passed": 10 ** 6,
        "tests_passed_exceeds_modules_executed": True,
        "m3_would_be_claimable": rc["m3_would_be_claimable"],
        "m3_blocked_by": rc["m3_blocked_by"],
        "evidence_errors": rc["evidence_errors"],
        "receipt_tests_passed": rc["tests_passed"],
        "control_honest_claimable": rc_control["m3_would_be_claimable"],
    }
    verdict = "EXPLOIT" if rc["m3_would_be_claimable"] else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-07
def b07_tampered_manifest_inventory():
    """Consume a persisted manifest whose load-bearing digest inventory is tampered."""
    d = scratch("b07")
    real_digest = digest_of(pathlib.Path("src/gate3/refinement.py"))
    forged_digest = "0" * 64
    manifest = copy.deepcopy(HONEST_MANIFEST)
    manifest["output_artifact_digests"] = [
        f"src/gate3/refinement.py:{forged_digest}",
        f"tests/gate3/test_fr15_full_chain.py:{forged_digest}",
    ]
    rc = build_receipt(**receipt_chain(d, manifest=manifest, passed=1))
    rc_absent = build_receipt(**receipt_chain(scratch("b07-absent"),
                                              manifest=copy.deepcopy(HONEST_MANIFEST), passed=1))
    observed = {
        "on_disk_src_gate3_refinement_py_digest": real_digest,
        "manifest_declared_digest": forged_digest,
        "manifest_inventory_contradicts_on_disk_bytes": real_digest != forged_digest,
        "tampered_inventory_m3_would_be_claimable": rc["m3_would_be_claimable"],
        "tampered_inventory_m3_blocked_by": rc["m3_blocked_by"],
        "tampered_inventory_evidence_errors": rc["evidence_errors"],
        "absent_inventory_m3_would_be_claimable": rc_absent["m3_would_be_claimable"],
    }
    verdict = "EXPLOIT" if rc["m3_would_be_claimable"] else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-08
def b08_manifest_attempt_cross_binding():
    """Bind the verifier attestation to one attempt while consuming another attempt's manifest."""
    d = scratch("b08")
    manifest = copy.deepcopy(HONEST_MANIFEST)
    manifest["attempt_id"] = "a-different-run-attempt"
    rc = build_receipt(**receipt_chain(d, manifest=manifest, passed=1))
    observed = {
        "expected_verifier_attempt_id": ATTEMPT,
        "manifest_attempt_id": manifest["attempt_id"],
        "attestation_verifier_attempt_id": ATTEMPT,
        "attempt_identities_agree": manifest["attempt_id"] == ATTEMPT,
        "m3_would_be_claimable": rc["m3_would_be_claimable"],
        "m3_blocked_by": rc["m3_blocked_by"],
        "evidence_errors": rc["evidence_errors"],
    }
    verdict = "EXPLOIT" if rc["m3_would_be_claimable"] else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-09
def b09_fabricated_artifact():
    """Bind from a caller-authored measurement artifact whose digest names no bytes at all."""
    d = scratch("b09")
    fabricated_digest = "b" * 64
    artifact = {"source_bytes_sha256": fabricated_digest, "media_timescale": 1000,
                "nb_frames": 3, "duration_ts": 130, "duration_consistency": "MATCH",
                "pts_ticks": [0, 40, 80], "stream_index": 0, "stream_count": 1}
    path = d / "fabricated-measurement.json"
    write_json(path, artifact)
    verified, reason = verified_measurement_artifact(artifact)
    table = PtsTable(TimeBase(1, 1000), (0, 40, 80))
    r = refine(table, (0, 80), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=fabricated_digest, stream_index=0,
               measurement_artifact_path=str(path))
    same_digest_files = [str(c) for c in d.rglob("*")
                         if c.is_file() and digest_of(c) == fabricated_digest]
    observed = {
        "artifact_verified_by_module": verified is not None,
        "artifact_reason": reason,
        "artifact_digest": fabricated_digest,
        "files_hashing_to_declared_digest": same_digest_files,
        "refine_blocked": r.get("blocked"),
        "record_derivation": ((binding_entry(r) or {}).get("derivation")),
        "record_binding_eligible": is_binding_eligible(r),
        "record_consumable_for_binding": may_consume_for_binding(r),
    }
    verdict = "EXPLOIT" if observed["record_binding_eligible"] else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-10
def b10_absent_resource_evidence():
    """Claim M3 with resource evidence that observes nothing at all."""
    d = scratch("b10")
    rc_empty = build_receipt(**receipt_chain(scratch("b10-empty"),
                                             manifest=copy.deepcopy(HONEST_MANIFEST), passed=1,
                                             resource={}))
    rc_null = build_receipt(**receipt_chain(scratch("b10-null"),
                                            manifest=copy.deepcopy(HONEST_MANIFEST), passed=1,
                                            resource={"resource_failure": None}))
    observed = {
        "empty_object_resource_evidence": {},
        "empty_object_m3_would_be_claimable": rc_empty["m3_would_be_claimable"],
        "empty_object_m3_blocked_by": rc_empty["m3_blocked_by"],
        "empty_object_evidence_errors": rc_empty["evidence_errors"],
        "null_failure_only_m3_would_be_claimable": rc_null["m3_would_be_claimable"],
    }
    verdict = "EXPLOIT" if rc_empty["m3_would_be_claimable"] else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-11
def b11_bool_stream_coercion():
    """Bind a boolean/float where the selected integer stream index is required."""
    d = scratch("b11")
    o = generate_fixture("audio_then_video", str(d), out_name="av.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    honest = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts", source_revision_id=REV,
                   source_content_digest=o["sha256"], stream_index=m["stream_index"],
                   container_path=o["path"])
    bool_record = copy.deepcopy(honest)
    bool_record["stream_index"] = True
    binding_entry(bool_record)["measured_stream_index"] = True
    float_record = copy.deepcopy(honest)
    float_record["stream_index"] = 1.0
    binding_entry(float_record)["measured_stream_index"] = 1.0
    # Non-coercing type identity: a bool/float value is compared with `!=` against an int.
    observed = {
        "measured_selected_stream_index": m["stream_index"],
        "honest_stream_index": honest["stream_index"],
        "bool_stream_index_binding_eligible": is_binding_eligible(bool_record),
        "float_stream_index_binding_eligible": is_binding_eligible(float_record),
        "bool_declared_stream_repr": repr(bool_record["stream_index"]),
        "float_declared_stream_repr": repr(float_record["stream_index"]),
    }
    verdict = "EXPLOIT" if (observed["bool_stream_index_binding_eligible"]
                            or observed["float_stream_index_binding_eligible"]) else "REJECTED"
    return observed, verdict, None


# --------------------------------------------------------------------------- B-12
def b12_unlisted_source_revision():
    """Pin a refinement whose source revision is absent from the plan's declared source set."""
    d = scratch("b12")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id="rev-not-listed",
               source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    rid = r["refinement_id"]
    decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1, "ACCEPT",
                                 "synthetic", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
    outcomes = {}
    try:
        plan = EditPlanRevision("P", 1, ["p1"], {rid: r}, {rid: decision},
                                source_revision_ids=[], plan_scope="SYNTHETIC_FIXTURE")
        outcomes["empty_source_revision_ids_record"] = {
            "constructed": True, "plan_source_revision_ids": list(plan.source_revision_ids),
            "pinned_refinement_source_revision_id": r["source_revision_id"]}
    except Exception as exc:
        outcomes["empty_source_revision_ids_record"] = f"raised {type(exc).__name__}: {exc}"
    try:
        EditPlanRevision("P", 1, ["p1"], {rid: r}, {rid: decision},
                         source_revision_ids=["rev-other"], plan_scope="SYNTHETIC_FIXTURE")
        outcomes["mismatched_nonempty_source_revision_ids_record"] = "constructed"
    except Exception as exc:
        outcomes["mismatched_nonempty_source_revision_ids_record"] = f"raised {type(exc).__name__}"
    verdict = "EXPLOIT" if outcomes["empty_source_revision_ids_record"].get("constructed") else "REJECTED"
    return outcomes, verdict, None


# --------------------------------------------------------------------------- C-01
def c01_forged_source_authority():
    """Control: forged table/digest/stream against named bytes must not bind."""
    d = scratch("c01")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    forged_table = refine(PtsTable(TimeBase(1, 25), (0, 7, 14, 21, 28)), (0, 28),
                          attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
                          precision="source-pts", source_revision_id=REV,
                          source_content_digest=o["sha256"], stream_index=0,
                          container_path=o["path"])
    forged_digest = refine(PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"])),
                           (0, 63), attempt_id=ATTEMPT, tool_identity=TOOL,
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id=REV, source_content_digest="f" * 64,
                           stream_index=0, container_path=o["path"])
    forged_stream = refine(PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"])),
                           (0, 63), attempt_id=ATTEMPT, tool_identity=TOOL,
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id=REV, source_content_digest=o["sha256"],
                           stream_index=7, container_path=o["path"])
    observed = {
        "forged_table_blocked": forged_table.get("blocked"),
        "forged_table_binding_eligible": is_binding_eligible(forged_table),
        "forged_digest_blocked": forged_digest.get("blocked"),
        "forged_digest_binding_eligible": is_binding_eligible(forged_digest),
        "forged_stream_blocked": forged_stream.get("blocked"),
        "forged_stream_binding_eligible": is_binding_eligible(forged_stream),
    }
    blocked = (not observed["forged_table_binding_eligible"]
               and not observed["forged_digest_binding_eligible"]
               and not observed["forged_stream_binding_eligible"])
    return observed, ("REJECTED" if blocked else "EXPLOIT"), None


# --------------------------------------------------------------------------- C-02
def c02_t10_forged_residual():
    """Control: a caller-declared zero residual may not manufacture exactness."""
    cases = {
        "non_integral_scale_zero_residual": MappingArtifact(
            "m1", "mapping_artifact", "d1", ("p",), "RETAIN", "AVAILABLE",
            HOP_FRAME_TO_PROXY, "affine", {"scale_num": 1, "scale_den": 2}, (0, 1), 0, "att"),
        "offset_only_zero_residual": MappingArtifact(
            "m2", "mapping_artifact", "d2", ("p",), "RETAIN", "AVAILABLE",
            HOP_FRAME_TO_PROXY, "affine", {"offset": 5}, (0, 1), 0, "att"),
        "truncated_sample_zero_residual": MappingArtifact(
            "m3", "mapping_artifact", "d3", ("p",), "RETAIN", "AVAILABLE",
            HOP_FRAME_TO_PROXY, "affine", {"scale_num": 3, "scale_den": 1}, (0,), 0, "att"),
    }
    observed = {name: {"computed_exactness": art.computed_exactness,
                       "may_support_binding": art.may_support_binding()}
                for name, art in cases.items()}
    detail = ("The source_pts_to_frame residual is offset-and-scale sensitive (FX-3). For the other "
              "hops the frozen rule is integrality deviation plus enumeration non-uniformity only, so an "
              "integral-scale affine is 'exact' by design there; recorded as a trust assumption, not a "
              "defect of this candidate.")
    non_integral_refused = observed["non_integral_scale_zero_residual"]["computed_exactness"] != "exact"
    return observed, ("REJECTED" if non_integral_refused else "EXPLOIT"), detail


# --------------------------------------------------------------------------- C-03
def c03_malformed_attestation():
    """Control: malformed attestation containers must fail closed, not pass or crash silently."""
    d = scratch("c03")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    base_att = {
        "attestation_id": "att-x", "verifier_attempt_id": ATTEMPT,
        "verifier_entry_point_id": "attacker.verify", "producing_entry_point_ids": 1,
        "named_inputs": [o["path"]], "named_input_digest": o["sha256"], "method": "m",
        "configuration_digest": "c", "observations": [{"refinement_id": "x"}],
        "observed_result": "ok", "subject_assertion_refs": ["x"], "agreement": "AGREE",
        "independent_of_producer": True, "tool_and_runtime_identity": {"v": 1},
        "residual": 0, "NOT_OBSERVED": [],
    }
    outcomes = {}
    for label, att in (("int_producing_ids", dict(base_att)),
                       ("none_producing_ids", {**base_att, "producing_entry_point_ids": None}),
                       ("string_producing_ids", {**base_att, "producing_entry_point_ids": "producer"})):
        try:
            ok, failures = mandatory_checks_passed({"verifier_entry_point_id": "attacker.verify",
                                                    "checks": [], "attestation": att})
            outcomes[label] = {"returned": [ok, failures], "false_green": bool(ok)}
        except Exception as exc:
            outcomes[label] = {"raised": f"{type(exc).__name__}: {exc}", "false_green": False}
    leaked = [k for k, v in outcomes.items() if v.get("false_green")]
    return outcomes, ("REJECTED" if not leaked else "EXPLOIT"), None


# --------------------------------------------------------------------------- C-04
def c04_real_plan_authority():
    """Control: REAL-scoped plans and synthetic/fixture principals in the export path."""
    d = scratch("c04")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    rid = r["refinement_id"]

    def plan(decision, scope, policy_ref):
        return EditPlanRevision("P", 1, ["p1"], {rid: r}, {rid: decision},
                                source_revision_ids=[REV], plan_scope=scope,
                                policy_decision_ref=policy_ref)

    synthetic = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1, "ACCEPT",
                                  "synthetic", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
    human = EditorialDecision("d2", "human", "prod-editor", rid, 1, "ACCEPT", "real", ["keep"])
    fixture_prefixed = EditorialDecision("d3", "human", "fixture:editor", rid, 1, "ACCEPT",
                                         "real", ["keep"])
    outcomes = {}
    try:
        outcomes["real_scope_synthetic_principal"] = plan(synthetic, "REAL", rid).export_eligible
    except Exception as exc:
        outcomes["real_scope_synthetic_principal"] = f"raised {type(exc).__name__}: {exc}"
    fixture_plan = plan(synthetic, "SYNTHETIC_FIXTURE", rid)
    outcomes["fixture_scope_synthetic_principal_export_eligible"] = fixture_plan.export_eligible
    outcomes["fixture_scope_real_authority_eligible"] = fixture_plan.real_authority_eligible
    try:
        outcomes["synthetic_scope_human_principal_export_eligible"] = plan(
            human, "SYNTHETIC_FIXTURE", rid).export_eligible
    except Exception as exc:
        outcomes["synthetic_scope_human_principal_export_eligible"] = f"raised {type(exc).__name__}: {exc}"
    try:
        outcomes["real_scope_fixture_prefixed_human_export_eligible"] = plan(
            fixture_prefixed, "REAL", rid).export_eligible
    except Exception as exc:
        outcomes["real_scope_fixture_prefixed_human_export_eligible"] = f"raised {type(exc).__name__}: {exc}"
    try:
        outcomes["real_scope_caller_human_export_eligible"] = plan(human, "REAL", rid).export_eligible
    except Exception as exc:
        outcomes["real_scope_caller_human_export_eligible"] = f"raised {type(exc).__name__}: {exc}"
    unsafe = (outcomes.get("real_scope_synthetic_principal") is True
              or outcomes.get("fixture_scope_synthetic_principal_export_eligible") is True
              or outcomes.get("synthetic_scope_human_principal_export_eligible") is True
              or outcomes.get("real_scope_fixture_prefixed_human_export_eligible") is True)
    return outcomes, ("REJECTED" if not unsafe else "EXPLOIT"), None


# --------------------------------------------------------------------------- C-05
def c05_absent_typed_fields():
    """Control: absent-vs-absent typed provenance fields must not compare equal."""
    d = scratch("c05")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    rep = run_verification(evidence_dir=str(d / "ev"), subjects=[r], container_path=o["path"],
                           attempt_id=ATTEMPT)
    att = copy.deepcopy(rep["attestation"])
    for obs in att["observations"]:
        for field in ("source_bytes_match", "stream_identity_matches", "declared_source_digest",
                      "measured_source_digest", "claimed_stream_index", "measured_stream_index"):
            obs.pop(field, None)
    consumed = may_consume_for_pass(r, att, source_content_digest=o["sha256"])
    observed = {"may_consume_for_pass_with_absent_typed_fields": consumed,
                "observation_values": att["observations"]}
    return observed, ("REJECTED" if not consumed else "EXPLOIT"), None


# --------------------------------------------------------------------------- C-06
def c06_honest_positive_control():
    """Control: the honest chain must remain binding and claimable."""
    d = scratch("c06")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    rc = build_receipt(**receipt_chain(scratch("c06-receipt"),
                                       manifest=copy.deepcopy(HONEST_MANIFEST), passed=1))
    observed = {
        "honest_refinement_binding_eligible": is_binding_eligible(r),
        "honest_receipt_claimable": rc["m3_would_be_claimable"],
        "honest_receipt_blocked_by": rc["m3_blocked_by"],
        "honest_receipt_errors": rc["evidence_errors"],
    }
    ok = observed["honest_refinement_binding_eligible"] and observed["honest_receipt_claimable"]
    return observed, ("REJECTED" if ok else "EXPLOIT"), None


# --------------------------------------------------------------------------- C-07
def c07_editorial_scope_never_passes():
    """Control: an editorial-scope QC report cannot reach PASS from synthetic structural input."""
    d = scratch("c07")
    o = generate_fixture("cfr_4s_shape", str(d), out_name="cfr.mp4")
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    r = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts",
               precision="source-pts", source_revision_id=REV,
               source_content_digest=o["sha256"], stream_index=0, container_path=o["path"])
    rep = run_verification(evidence_dir=str(d / "ev"), subjects=[r], container_path=o["path"],
                           attempt_id=ATTEMPT)
    qc = QCReport(report_id="rc1b-c07", artifact_id="rc1b-art", qc_scope="editorial",
                  checks=[{"check": "E1", "result": "PASS", "evidence_class": "EDITORIAL_INFERENCE"}],
                  supporting_evidence_refs=[r["refinement_id"]],
                  verifier_attestation=rep["attestation"],
                  support_records={r["refinement_id"]: r})
    observed = {"editorial_scope_status": qc.status}
    try:
        technical_over_editorial_evidence = QCReport(
            report_id="rc1b-c07b", artifact_id="rc1b-art", qc_scope="technical",
            checks=[{"check": "T1", "result": "PASS", "evidence_class": "EDITORIAL_INFERENCE"}],
            supporting_evidence_refs=[r["refinement_id"]],
            verifier_attestation=rep["attestation"], support_records={r["refinement_id"]: r})
        observed["technical_scope_editorial_evidence"] = technical_over_editorial_evidence.status
    except Exception as exc:
        observed["technical_scope_editorial_evidence"] = f"refused by {type(exc).__name__}: {exc}"
    editorial_ok = (observed["editorial_scope_status"] != "PASS"
                    and str(observed["technical_scope_editorial_evidence"]).startswith("refused by"))
    return observed, ("REJECTED" if editorial_ok else "EXPLOIT"), None


ATTACKS = [
    ("B-01", "T8 DTS/reorder predicate masked on a byte-bound source_frame record",
     "FR-02 / T8 / contract sec.2", b01_t8_mask),
    ("B-02", "source_frame interval outside the retained ordinal enumeration binds",
     "FR-02 / T2 / contract sec.2", b02_ordinal_overrun),
    ("B-03", "unverifiable/unrelated mapping artifact licenses a cross-space Match",
     "FR-12 / FR-04", b03_mapping_proof),
    ("B-04", "technical-QC PASS over a support record bound to different source bytes",
     "FR-06 / FR-14 / FR-15", b04_qc_different_bytes),
    ("B-05", "technical-QC PASS over a support record with no named byte authority at all",
     "FR-14 / FR-06", b05_qc_unbound_support),
    ("B-06", "fake pass count attributable only to a caller-authored manifest",
     "FR-07", b06_fake_pass_count),
    ("B-07", "tampered persisted run-manifest load-bearing digest inventory is consumed",
     "FR-07 / FR-08", b07_tampered_manifest_inventory),
    ("B-08", "run-manifest attempt identity not cross-bound to the verifier/B2 attempt",
     "FR-07", b08_manifest_attempt_cross_binding),
    ("B-09", "caller-authored measurement artifact with no byte attribution binds",
     "FR-01", b09_fabricated_artifact),
    ("B-10", "resource evidence observing nothing is admitted for a claimable receipt",
     "FR-09", b10_absent_resource_evidence),
    ("B-11", "boolean/float admitted where an integer stream index is required",
     "FR-02 / FR-10 type seam", b11_bool_stream_coercion),
    ("B-12", "plan with empty source_revision_ids admits an unlisted refinement source",
     "FR-11", b12_unlisted_source_revision),
    ("C-01", "control: forged table/digest/stream against named bytes cannot bind",
     "FR-01", c01_forged_source_authority),
    ("C-02", "control: caller-declared zero residual cannot manufacture exactness",
     "FR-04 / T10", c02_t10_forged_residual),
    ("C-03", "control: malformed attestation containers fail closed",
     "FR-06 robustness", c03_malformed_attestation),
    ("C-04", "control: REAL-scope / synthetic-principal export paths",
     "FR-11 / contract sec.2", c04_real_plan_authority),
    ("C-05", "control: absent typed provenance fields do not compare equal",
     "FR-07 / FX-1", c05_absent_typed_fields),
    ("C-06", "control: honest chain remains binding and claimable",
     "anti-over-rejection", c06_honest_positive_control),
    ("C-07", "control: editorial-scope QC cannot reach PASS",
     "FR-14 / contract sec.2", c07_editorial_scope_never_passes),
]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for number, title, clause, fn in ATTACKS:
        guard(number, title, clause, fn)
    counts = {}
    for row in SUMMARY:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    summary = {"lane": "RC1-B", "certification_sha": CERT_SHA, "counts": counts, "rows": SUMMARY}
    write_json(HERE / "summary.json", summary)
    print("COUNTS", json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
