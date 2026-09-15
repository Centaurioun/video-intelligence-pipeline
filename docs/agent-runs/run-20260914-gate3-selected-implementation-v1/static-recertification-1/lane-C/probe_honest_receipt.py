import json,pathlib,sys,tempfile
sys.path.insert(0,"src")
from gate3.fixturegen import generate_fixture
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.receipt import build_receipt, measurement_record
from gate3.discriminating import build_discriminating_report, REPORT_NAME
ATT="fr07-attempt";SHA="1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
TOOL={"name":"gate3-deterministic","version":"0.1.0"}
d=tempfile.mkdtemp(prefix="probeH-");w=pathlib.Path(d)
sel=generate_fixture("cfr_4s_shape",d,out_name="sel.mp4");m=parse_iso_bmff_timing(sel["path"])
t=PtsTable(TimeBase(1,m["media_timescale"]),m["pts_ticks"])
r=refine(t,(0,50),attempt_id=ATT,tool_identity=TOOL,time_domain="source_pts",precision="source-pts",
         source_revision_id="rev",source_content_digest=sel["sha256"],stream_index=0,container_path=sel["path"])
rep=run_verification(evidence_dir=d,subjects=[r],container_path=sel["path"],attempt_id=ATT)
(w/"container-measurement.json").write_text(json.dumps(measurement_record(m)))
(w/"resource-evidence.json").write_text(json.dumps({"observed_wall_clock_seconds":1.0,"observed_peak_disk_mib":1.0,"observed_max_heavy_children":1,"configured_concurrency":1,"ceilings":{"wall_clock_seconds":300,"disk_mib":256,"concurrency":1},"resource_failure":None}))
(w/"run-manifest.json").write_text(json.dumps({"run_id":"run","idempotency_key":SHA,"attempt_id":ATT,"input_revision_refs":[SHA],"failures":[],"tool_runtime_observations":{"modules_executed":65,"tests_passed":1}}))
fx=generate_fixture("vfr_nonuniform",d,out_name="fx.mp4")
build_discriminating_report(control_path=sel["path"],fixture_path=fx["path"],verifier_attempt_id=ATT,out_dir=d)
rc=build_receipt(candidate_sha=SHA,suite_command="cmd",passed=1,
    verifier_report_path=str(w/"verification-report.json"),container_measurement_path=str(w/"container-measurement.json"),
    resource_evidence_path=str(w/"resource-evidence.json"),subject_ref=r["refinement_id"],
    discriminating_report_path=str(w/REPORT_NAME),expected_verifier_attempt_id=ATT,
    control_container_path=sel["path"],fixture_container_path=fx["path"],run_manifest_path=str(w/"run-manifest.json"))
print("claimable:",rc["m3_would_be_claimable"],"blocked_by:",rc["m3_blocked_by"])
print("evidence_errors:",rc["evidence_errors"])
print("attestation_id:",rc["verifier_attestation_id"])
print("verifier_entry_point_id:",rc["verifier_entry_point_id"])
print("named_input_digest==container_source:",rc["named_input_digest"]==rc["container_source_sha256"])
print("claimed_subject_ref==refinement_id:",rc["claimed_subject_ref"]==r["refinement_id"])
print("verifier_subject_refs:",rc["verifier_subject_refs"])
print("discriminating_vfr_verified:",rc["discriminating_vfr_verified"])
