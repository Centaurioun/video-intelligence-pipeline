"""Attack 1: forge a claimable receipt whose evidence describes bytes/stream/attempt that
is NOT the selected candidate's.

Run manifest is caller-authored with a matching idempotency_key + failures:[] +
tool_runtime_observations.modules_executed, then the evidence is varied to be internally
consistent but wrong.
"""
import json, pathlib, tempfile
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.runmanifest import build_run_manifest
from gate3.verify import run_verification, mandatory_checks_passed

SELECTED_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"  # the run's selected candidate scalar
ATTEMPT = "certb-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

work = pathlib.Path(tempfile.mkdtemp(prefix="certb-p1-"))
def wj(name, payload): (work / name).write_text(json.dumps(payload, indent=2, sort_keys=True))
def resource():
    return {"observed_wall_clock_seconds": 1.0, "observed_peak_disk_mib": 1.0,
            "observed_max_heavy_children": MAX_CONCURRENCY, "configured_concurrency": MAX_CONCURRENCY,
            "ceilings": {"wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
                         "disk_mib": DISK_CEILING_MIB, "concurrency": MAX_CONCURRENCY},
            "resource_failure": None}

def chain(tag, container):
    """Internally consistent evidence (verifier report + measurement + B2) for `container`."""
    m = parse_iso_bmff_timing(container["path"])
    t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    r = refine(t, (m["pts_ticks"][0], m["pts_ticks"][-1]), attempt_id=ATTEMPT, tool_identity=TOOL,
               time_domain="source_pts", precision="source-pts", source_revision_id=tag,
               source_content_digest=container["sha256"], stream_index=m["stream_index"],
               container_path=container["path"])
    ev = work / f"ev-{tag}"; ev.mkdir(exist_ok=True)
    run_verification(evidence_dir=str(ev), subjects=[r], container_path=container["path"])
    wj(f"measurement-{tag}.json", measurement_record(m))
    vfr = generate_fixture("vfr_nonuniform", work, out_name=f"vfr-{tag}.mp4")
    build_discriminating_report(control_path=container["path"], fixture_path=vfr["path"],
                                verifier_attempt_id=ATTEMPT, out_dir=str(ev))
    return {"measurement": m, "refinement": r, "vfr": vfr,
            "verifier_report": str(ev / "verification-report.json"),
            "measurement_path": str(work / f"measurement-{tag}.json"),
            "disc_report": str(ev / REPORT_NAME)}

def manifest():
    m = build_run_manifest(run_id="certb-run", attempt_id=ATTEMPT, idempotency_key=SELECTED_SHA,
                           input_revision_refs=[SELECTED_SHA], policy_decision_refs=[],
                           profile_config_digests=[],
                           tool_runtime_observations={"modules_executed": ["gate3.verify"]},
                           output_artifact_digests=[], failures=[],
                           resource_evidence_ref="resource-evidence.json", out_dir=str(work))
    return str(work / "run-manifest.json"), m

def receipt(**over):
    base = {"candidate_sha": SELECTED_SHA, "suite_command": "bash scripts/run-gate3-suite.sh",
            "passed": 1, "resource_evidence_path": str(work / "resource-evidence.json"),
            "subject_ref": over.pop("subject_ref"), "expected_verifier_attempt_id": ATTEMPT,
            "run_manifest_path": over.pop("run_manifest_path")}
    base.update(over)
    return build_receipt(**base)

wj("resource-evidence.json", resource())
selected = generate_fixture("cfr_4s_shape", work, out_name="selected.mp4")
other = generate_fixture("revision_reencode", work, out_name="other-candidate.mp4")
S, X = chain("selected", selected), chain("other", other)
mfp, _ = manifest()
results = {}

# Sanity: honest chain over the selected container.
base = receipt(verifier_report_path=S["verifier_report"], container_measurement_path=S["measurement_path"],
               discriminating_report_path=S["disc_report"],
               control_container_path=selected["path"], fixture_container_path=S["vfr"]["path"],
               subject_ref=S["refinement"]["refinement_id"], run_manifest_path=mfp)
results["sanity_honest_selected"] = {"m3_would_be_claimable": base["m3_would_be_claimable"],
                                     "container_source_sha256": base["container_source_sha256"],
                                     "selected_sha256": selected["sha256"]}

# Attack A: every piece of evidence describes a DIFFERENT container (other-candidate.mp4),
# while candidate_sha + manifest idempotency_key still name the selected candidate scalar.
a = receipt(verifier_report_path=X["verifier_report"], container_measurement_path=X["measurement_path"],
            discriminating_report_path=X["disc_report"],
            control_container_path=other["path"], fixture_container_path=X["vfr"]["path"],
            subject_ref=X["refinement"]["refinement_id"], run_manifest_path=mfp)
results["A_evidence_describes_other_bytes"] = {
    "m3_would_be_claimable": a["m3_would_be_claimable"],
    "container_source_sha256": a["container_source_sha256"],
    "selected_container_sha256": selected["sha256"],
    "wrong_bytes_accepted": a["m3_would_be_claimable"] and a["container_source_sha256"] != selected["sha256"]}

# Attack B: verifier attestation names an attempt that is NOT the run/selected attempt.
rep = json.loads(pathlib.Path(S["verifier_report"]).read_text())
rep["attestation"]["verifier_attempt_id"] = "NOT-THE-RUN-ATTEMPT"
wj("verifier-report-wrong-attempt.json", rep)
b = receipt(verifier_report_path=str(work / "verifier-report-wrong-attempt.json"),
            container_measurement_path=S["measurement_path"], discriminating_report_path=S["disc_report"],
            control_container_path=selected["path"], fixture_container_path=S["vfr"]["path"],
            subject_ref=S["refinement"]["refinement_id"], run_manifest_path=mfp)
results["B_verifier_attempt_not_the_run_attempt"] = {
    "attestation_verifier_attempt_id": rep["attestation"]["verifier_attempt_id"],
    "expected_verifier_attempt_id": ATTEMPT,
    "m3_would_be_claimable": b["m3_would_be_claimable"]}

# Attack C: attestation explicitly records that every re-derivation FAILED, yet says AGREE.
rep = json.loads(pathlib.Path(S["verifier_report"]).read_text())
for o in rep["attestation"]["observations"]:
    o.update({"endpoints_are_pts_members": False, "source_bytes_match": False,
              "stream_identity_matches": False, "tail_matches_measured_tail": False})
wj("verifier-report-failing-observations.json", rep)
c = receipt(verifier_report_path=str(work / "verifier-report-failing-observations.json"),
            container_measurement_path=S["measurement_path"], discriminating_report_path=S["disc_report"],
            control_container_path=selected["path"], fixture_container_path=S["vfr"]["path"],
            subject_ref=S["refinement"]["refinement_id"], run_manifest_path=mfp)
ok, fails = mandatory_checks_passed(rep)
results["C_attestation_records_total_verification_failure"] = {
    "observation_source_bytes_match": rep["attestation"]["observations"][0]["source_bytes_match"],
    "attestation_agreement": rep["attestation"]["agreement"],
    "mandatory_checks_passed": [ok, fails],
    "m3_would_be_claimable": c["m3_would_be_claimable"]}

# Attack D: an internally consistent measurement + observation over a stream index the named
# bytes do not have (real stream is 0; both declared as 1).
meas = json.loads(pathlib.Path(S["measurement_path"]).read_text())
meas["stream_index"] = 1
wj("measurement-stream1.json", meas)
rep = json.loads(pathlib.Path(S["verifier_report"]).read_text())
for o in rep["attestation"]["observations"]:
    o["measured_stream_index"] = 1
wj("verifier-report-stream1.json", rep)
d = receipt(verifier_report_path=str(work / "verifier-report-stream1.json"),
            container_measurement_path=str(work / "measurement-stream1.json"),
            discriminating_report_path=S["disc_report"],
            control_container_path=selected["path"], fixture_container_path=S["vfr"]["path"],
            subject_ref=S["refinement"]["refinement_id"], run_manifest_path=mfp)
results["D_declared_stream_not_in_named_bytes"] = {
    "real_stream_index": S["measurement"]["stream_index"],
    "declared_stream_index": 1,
    "m3_would_be_claimable": d["m3_would_be_claimable"],
    "m3_blocked_by": d["m3_blocked_by"]}

print(json.dumps(results, indent=2))
