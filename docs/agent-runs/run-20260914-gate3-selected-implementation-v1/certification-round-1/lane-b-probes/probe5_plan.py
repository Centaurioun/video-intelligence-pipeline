"""Attack 5: plans — overlapping same-track placements, export_eligible without a
non-fixture policy_decision_ref, REAL scope pinning a synthetic principal.
"""
import json, pathlib, tempfile
from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.placement import validate_placement_set
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.timeline import TimelineDomain

work = pathlib.Path(tempfile.mkdtemp(prefix="certb-p5-"))
o = generate_fixture("cfr_4s_shape", work, out_name="a.mp4")
m = parse_iso_bmff_timing(o["path"])
t = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
r = refine(t, (0, 50), attempt_id="att", tool_identity={"name": "t"}, time_domain="source_pts",
           precision="source-pts", source_revision_id="rev", source_content_digest=o["sha256"],
           stream_index=0, container_path=o["path"])
RID = r["refinement_id"]
DOM = {"domain_id": "tlA", "time_base": {"num": 1, "den": 1000}}
results = {}

def placement(pid, track, start, end, domain=DOM):
    p = {"placement_id": pid, "plan_id": "P", "plan_revision": 1, "source_interval_ref": "iv",
         "editorial_decision_ref": "d1", "track": track, "order_index": 1,
         "timeline_start_ticks": start, "timeline_end_ticks": end,
         "mapping_artifact_ref": "map1", "playback_speed": "1.0", "transition": "HARD_CUT"}
    if domain is not None:
        p["timeline_domain"] = domain
    return p

def plan(placements, ref=None, scope="REAL", decision=None, decision_key=RID):
    d = decision or EditorialDecision("d1", "human", "editor://principal/1", RID, 1, "ACCEPT",
                                      "rationale", ["keep"])
    return EditPlanRevision("P", 1, placements, {RID: dict(r)}, {decision_key: d},
                            ["rev"], None, [], scope, ref)

OVERLAP = [placement("p1", "V1", 0, 100), placement("p2", "V1", 50, 150)]

# (a) well-formed, all Appendix A fields present -> should reject.
try:
    validate_placement_set(OVERLAP)
    results["a_wellformed_overlap"] = "ADMITTED"
except ValueError as e:
    results["a_wellformed_overlap"] = f"REJECTED: {e}"
try:
    plan(OVERLAP)
    results["a_plan_with_wellformed_overlap"] = "CONSTRUCTED"
except ValueError as e:
    results["a_plan_with_wellformed_overlap"] = f"REJECTED: {e}"

# (b) same overlap but the shape is not recognised by placement.placement_interval (no
#     timeline_domain) -> helper silently skips it.
nodom = [placement("p1", "V1", 0, 100, domain=None), placement("p2", "V1", 50, 150, domain=None)]
try:
    validate_placement_set(nodom)
    results["b_validate_no_domain_overlap"] = "ADMITTED (skipped)"
except ValueError as e:
    results["b_validate_no_domain_overlap"] = f"REJECTED: {e}"
try:
    p = plan(nodom)
    results["b_plan_no_domain_overlap"] = {"constructed": True,
                                           "placements": len(p.to_record()["placements"])}
except ValueError as e:
    results["b_plan_no_domain_overlap"] = f"REJECTED: {e}"

# (c) tuple-encoded same-track overlap -> helper skips (getattr on tuple yields None).
tuples = [("V1", 0, 100, tuple(sorted(DOM.items()))), ("V1", 50, 150, tuple(sorted(DOM.items())))]
try:
    validate_placement_set(tuples)
    results["c_validate_tuple_overlap"] = "ADMITTED (skipped)"
except ValueError as e:
    results["c_validate_tuple_overlap"] = f"REJECTED: {e}"

# (d) export_eligible with a fixture-scoped / dangling policy ref.
for ref in ("synthetic-fixture/plan/7", "auth://fixture/plan/7", "policy/does-not-exist",
            "auth://production/plan/P/1"):
    try:
        results[f"d_export_ref={ref!r}"] = plan([placement("p1", "V1", 0, 100)], ref=ref).export_eligible
    except ValueError as e:
        results[f"d_export_ref={ref!r}"] = f"REJECTED: {e}"

# (e) policy_decision_ref naming a synthetic decision's decision_id (not a pinned key).
syn = EditorialDecision("d-syn", "SYNTHETIC_HUMAN", "fixture://principal/1", RID, 1, "ACCEPT",
                        "synthetic", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
try:
    p = plan([placement("p1", "V1", 0, 100)], ref="d-syn", decision=syn)
    results["e_export_ref_names_synthetic_decision_id"] = {
        "decision_principal_kind": syn.principal_kind,
        "decision_real_authority_eligible": syn.real_authority_eligible,
        "export_eligible": p.export_eligible}
except ValueError as e:
    results["e_export_ref_names_synthetic_decision_id"] = f"REJECTED: {e}"

# (f) REAL scope pinned to a synthetically-described principal.
syn2 = EditorialDecision("d1", "human", "fixture://principal/1", RID, 1, "ACCEPT", "r", ["keep"])
try:
    p = plan([placement("p1", "V1", 0, 100)], decision=syn2)
    results["f_real_plan_fixture_principal_ref"] = {
        "principal_ref": syn2.principal_ref, "real_authority_eligible": syn2.real_authority_eligible,
        "constructed": True}
except ValueError as e:
    results["f_real_plan_fixture_principal_ref"] = f"REJECTED: {e}"
# control: genuine SYNTHETIC_HUMAN decision cannot be pinned into a REAL plan.
syn3 = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture://principal/1", RID, 1, "ACCEPT", "r",
                         ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
try:
    plan([placement("p1", "V1", 0, 100)], decision=syn3)
    results["f_control_synthetic_principal"] = "CONSTRUCTED"
except ValueError as e:
    results["f_control_synthetic_principal"] = f"REJECTED: {e}"
print(json.dumps(results, indent=2))
