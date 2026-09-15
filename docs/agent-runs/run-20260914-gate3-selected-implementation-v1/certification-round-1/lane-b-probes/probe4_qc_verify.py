"""Attack 4: technical-QC PASS with unverified / wrong-stream / unrelated support, and
mandatory_checks_passed(report) == (True, []) for contradictory attestations.
"""
import json, pathlib, tempfile
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification, VERIFIER_ID, mandatory_checks_passed

TOOL = {"name": "g3-certb", "version": "0.1"}
CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
work = pathlib.Path(tempfile.mkdtemp(prefix="certb-p4-"))
o = generate_fixture("cfr_4s_shape", work, out_name="a.mp4")
m = parse_iso_bmff_timing(o["path"])
t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
r = refine(t, (0, 50), attempt_id="att", tool_identity=TOOL, time_domain="source_pts",
           precision="source-pts", source_revision_id="rev", source_content_digest=o["sha256"],
           stream_index=0, container_path=o["path"])
rep = run_verification(evidence_dir=str(work), subjects=[r], container_path=o["path"])
att = rep["attestation"]
ref = r["refinement_id"]
results = {}

def qc(**over):
    kw = dict(report_id="q", artifact_id="a1", qc_scope="technical", checks=CHECK_PASS,
              supporting_evidence_refs=[over.pop("ref", ref)],
              verifier_attestation=over.pop("att"), support_records=over.pop("records"),
              source_content_digest=over.pop("digest", o["sha256"]))
    kw.update(over)
    return QCReport(**kw)

# Sanity: honest fully-verified support PASSes.
results["sanity_honest_qc"] = qc(att=att, records={ref: r}).status

# --- 4.i mandatory_checks_passed is blind to observational contradictions -----------
honest_ok, honest_fail = mandatory_checks_passed(rep)
results["i_honest_mandatory_checks"] = [honest_ok, honest_fail]

import copy
bad = copy.deepcopy(rep)
for ob in bad["attestation"]["observations"]:
    ob.update({"endpoints_are_pts_members": False, "source_bytes_match": False,
               "stream_identity_matches": False, "tail_matches_measured_tail": False})
ok2, f2 = mandatory_checks_passed(bad)
results["ii_observations_record_failure_but_agreement_AGREE"] = {
    "observation_source_bytes_match": bad["attestation"]["observations"][0]["source_bytes_match"],
    "agreement": bad["attestation"]["agreement"], "mandatory_checks_passed": [ok2, f2]}

bad2 = copy.deepcopy(rep)
bad2["attestation"]["producing_entry_point_ids"] = [VERIFIER_ID]
ok3, f3 = mandatory_checks_passed(bad2)
results["iii_producing_and_verifying_entry_points_not_disjoint"] = {
    "producing_entry_point_ids": bad2["attestation"]["producing_entry_point_ids"],
    "verifier_entry_point_id": bad2["attestation"]["verifier_entry_point_id"],
    "mandatory_checks_passed": [ok3, f3]}

missing = {k: v for k, v in rep.items() if k != "attestation"}
results["iv_attestation_missing"] = list(mandatory_checks_passed(missing))
results["v_attestation_empty"] = list(mandatory_checks_passed({**rep, "attestation": {}}))
producer_named = {**rep, "verifier_entry_point_id": "gate3.refinement.refine",
                  "attestation": {**att, "verifier_entry_point_id": "gate3.refinement.refine"}}
results["vi_verifier_names_a_producer"] = list(mandatory_checks_passed(producer_named))

# --- 4.ii QC PASS over a support item the named bytes contradict --------------------
# (a) wrong stream: real bytes have stream 0; attestation + support both say 1.
att_s = copy.deepcopy(att)
for ob in att_s["observations"]:
    ob["measured_stream_index"] = 1
rec_s = dict(r); rec_s["stream_index"] = 1
results["vii_qc_PASS_wrong_stream"] = {
    "real_stream_index": m["stream_index"], "declared_stream": 1,
    "status": qc(att=att_s, records={ref: rec_s}).status}

# (b) unverified support: the attestation's own observation records the re-derivation failed.
att_f = copy.deepcopy(att)
for ob in att_f["observations"]:
    ob.update({"source_bytes_match": False, "stream_identity_matches": False,
               "endpoints_are_pts_members": False})
results["viii_qc_PASS_unverified_support"] = {
    "observation_source_bytes_match": att_f["observations"][0]["source_bytes_match"],
    "status": qc(att=att_f, records={ref: r}).status}

# (c) unrelated/nameless subject: empty-string subject id satisfies coverage.
att_e = copy.deepcopy(att)
att_e["subject_assertion_refs"] = [""]
att_e["observations"] = [{"refinement_id": "", "measured_stream_index": 0}]
rec_e = dict(r); rec_e["refinement_id"] = ""
results["ix_qc_PASS_empty_subject_id"] = {"status": qc(att=att_e, records={"": rec_e}, ref="").status}

# (d) control: genuinely inadmissible support (model-scored / not replayable) is blocked.
rec_bad = dict(r); rec_bad["method_kind"] = "model_scored"
results["x_control_model_scored_blocked"] = qc(att=att, records={ref: rec_bad}).status
print(json.dumps(results, indent=2))
