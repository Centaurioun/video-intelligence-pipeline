"""Independent Gate-3 verifier; re-derives source identity/timing from named bytes."""
from __future__ import annotations
import hashlib,json,pathlib
from gate3.gate_guard import find_forbidden_gate_imports,scan_gate_sources
VERIFIER_ID="gate3.verify.run_verification";PRODUCING_IDS=("gate3.refinement.refine","gate3.fixturegen.generate_fixture")
MANDATORY_VERIFIER_CHECKS=("gate3_does_not_import_other_gates","independent_re_derivation","source_stream_and_tail_identity")
def _re_derive(refinement,container_path):
    from gate3.container import parse_iso_bmff_timing
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.temporal import tail_end
    m=parse_iso_bmff_timing(container_path);pts=m["pts_ticks"];start=refinement["start_ticks"];end=refinement["end_ticks"]
    stream_ok=refinement.get("stream_index")==m.get("stream_index");digest_ok=refinement.get("source_content_digest")==m["source_bytes_sha256"]
    tail_match=None;derived_tail=None
    if refinement.get("end_is_stream_tail"):
        t=PtsTable(TimeBase(1,m["media_timescale"]),tuple(pts));facts={k:m.get(k) for k in ("nb_frames","duration_ts","duration_consistency")}
        try:te=tail_end(t,container_facts=facts);derived_tail=te.end_ticks if te.binding_eligible else None
        except ValueError:derived_tail=None
        tail_match=derived_tail==end and derived_tail is not None;endpoints=start in pts
    else:endpoints=start in pts and end in pts
    return {"endpoints_are_pts_members":endpoints,"source_bytes_match":digest_ok,"stream_identity_matches":stream_ok,"declared_source_digest":refinement.get("source_content_digest"),"measured_source_digest":m["source_bytes_sha256"],"claimed_stream_index":refinement.get("stream_index"),"measured_stream_index":m.get("stream_index"),"derived_tail_end_ticks":derived_tail,"tail_matches_measured_tail":tail_match}
def build_verifier_attestation_from_re_derivation(*,subjects,container_path,config_digest="gate3-default",expected_total_tests=None):
    obs=[];oks=[]
    for r in subjects:
        o=_re_derive(r,container_path);o["refinement_id"]=r["refinement_id"];obs.append(o)
        ok=o["endpoints_are_pts_members"] and o["source_bytes_match"] and o["stream_identity_matches"]
        if r.get("end_is_stream_tail"):ok=ok and bool(o["tail_matches_measured_tail"])
        oks.append(ok)
    measured=hashlib.sha256(pathlib.Path(container_path).read_bytes()).hexdigest();agreement="AGREE" if oks and all(oks) else "DISAGREE"
    return {"attestation_id":"att_"+hashlib.sha256('|'.join(r['refinement_id'] for r in subjects).encode()).hexdigest()[:16],"verifier_attempt_id":"vatt_"+hashlib.sha256((measured+VERIFIER_ID).encode()).hexdigest()[:16],"verifier_entry_point_id":VERIFIER_ID,"producing_entry_point_ids":list(PRODUCING_IDS),"named_inputs":[container_path],"named_input_digest":measured,"method":"re-derive-source-pts-stream-tail-from-container","configuration_digest":config_digest,"observations":obs,"observed_result":obs,"subject_assertion_refs":[r["refinement_id"] for r in subjects],"NOT_OBSERVED":["real-media execution","provider inference","model execution","protected-media processing","real editorial decisions"],"agreement":agreement,"independent_of_producer":VERIFIER_ID not in PRODUCING_IDS,"expected_total_tests":expected_total_tests}
def mandatory_checks_passed(report):
    checks=report.get("checks") if isinstance(report,dict) else None
    if not isinstance(checks,list):return False,["checks: MISSING"]
    by={c.get("check"):c.get("result") for c in checks if isinstance(c,dict)};fail=[]
    for name in MANDATORY_VERIFIER_CHECKS:
        if by.get(name)!="PASS":fail.append(f"{name}: {by.get(name,'MISSING')}")
    return not fail,fail
def run_verification(*,evidence_dir,subjects=None,container_path=None,config_digest="gate3-default"):
    subjects=list(subjects or []);files,problem=scan_gate_sources();ownership=(problem is None and not find_forbidden_gate_imports(files))
    if subjects and not container_path:att={"agreement":"DISAGREE"};rederived=False;identity=False
    elif subjects:
        att=build_verifier_attestation_from_re_derivation(subjects=subjects,container_path=container_path,config_digest=config_digest);rederived=att["agreement"]=="AGREE";identity=all(o["source_bytes_match"] and o["stream_identity_matches"] and (o["tail_matches_measured_tail"] is not False) for o in att["observations"])
    else:
        # Diagnostic no-subject run: not certification authority, but produces structurally explicit NOT_OBSERVED.
        att={"agreement":"DISAGREE"};rederived=False;identity=False
    checks=[{"check":"gate3_does_not_import_other_gates","result":"PASS" if ownership else "FAIL"},{"check":"independent_re_derivation","result":"PASS" if rederived else "FAIL"},{"check":"source_stream_and_tail_identity","result":"PASS" if identity else "FAIL"}]
    rep={"verifier_entry_point_id":VERIFIER_ID,"producing_entry_point_ids":list(PRODUCING_IDS),"checks":checks,"attestation":att,"NOT_OBSERVED":["protected-media processing","provider inference","model execution"]}
    d=pathlib.Path(evidence_dir);d.mkdir(parents=True,exist_ok=True);(d/"verification-report.json").write_text(json.dumps(rep,indent=2,sort_keys=True));return rep
