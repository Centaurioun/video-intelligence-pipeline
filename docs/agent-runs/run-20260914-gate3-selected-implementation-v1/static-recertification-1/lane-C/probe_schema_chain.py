import json,pathlib,sys,tempfile
sys.path.insert(0,"src")
from gate3.schema_subset import validate as v
from gate3.fixturegen import generate_fixture
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.plan import EditPlanRevision
from gate3.editorial import EditorialDecision
from gate3.placement import TimelinePlacement
from gate3.timeline import TimelineDomain
SCHEMAS=pathlib.Path("schemas/gate3")
def S(n):return json.loads((SCHEMAS/f"{n}.json").read_text())
d=tempfile.mkdtemp(prefix="probeC-")
fx=generate_fixture("cfr_4s_shape",d,out_name="a.mp4")
m=parse_iso_bmff_timing(fx["path"])
tb=TimeBase(1,m["media_timescale"]);table=PtsTable(tb,m["pts_ticks"])
print("pts_ticks:",m["pts_ticks"],"nb_frames:",m["nb_frames"],"duration_ts:",m["duration_ts"])
# non-tail source_pts
r=refine(table,(0,50),attempt_id="att",tool_identity={"name":"t"},time_domain="source_pts",precision="source-pts",
         source_revision_id="rev1",source_content_digest=fx["sha256"],stream_index=0,container_path=fx["path"])
print("NONTAIL refine keys:",sorted(r.keys()))
print("NONTAIL blocked?:",r.get("blocked"))
print("NONTAIL schema errors:",v(r,S("refinement")))
# tail source_pts: end not a PTS member -> end_tail
last=m["pts_ticks"][-1];tail_end=m["duration_ts"]
print("last pts tick:",last,"duration_ts:",tail_end)
rt=refine(table,(0,tail_end),attempt_id="att",tool_identity={"name":"t"},time_domain="source_pts",precision="source-pts",
          source_revision_id="rev1",source_content_digest=fx["sha256"],stream_index=0,container_path=fx["path"])
print("TAIL refine blocked?:",rt.get("blocked"))
print("TAIL refine keys:",sorted(rt.keys()) if isinstance(rt,dict) else None)
print("TAIL schema errors:",v(rt,S("refinement")))
# source_frame
rf=refine(table,(0,3),attempt_id="att",tool_identity={"name":"t"},time_domain="source_frame",precision="source-frame",
          source_revision_id="rev1",source_content_digest=fx["sha256"],stream_index=0,container_path=fx["path"])
print("FRAME blocked?:",rf.get("blocked"))
print("FRAME schema errors:",v(rf,S("refinement")))
# plan with dict placements (real chain shape) vs string placements
dec=EditorialDecision("d1","SYNTHETIC_HUMAN","fixture:editor",r["refinement_id"],1,"ACCEPT","why",["keep"],fixture_scope="SYNTHETIC_FIXTURE")
place=TimelinePlacement("p1","PLAN_1",1,source_interval_ref="int1",editorial_decision_ref="d1",track="V1",order_index=1,
                        timeline_start_ticks=0,timeline_end_ticks=100,mapping_artifact_ref="map1",
                        timeline_domain=TimelineDomain("tl",TimeBase(1,1000)))
plan_dict=EditPlanRevision("PLAN_1",1,placements=[place.to_record()],pinned_refinements={r["refinement_id"]:r},
                           pinned_decisions={r["refinement_id"]:dec},source_revision_ids=["rev1"],plan_scope="SYNTHETIC_FIXTURE")
print("PLAN(dict placements) schema errors:",v(plan_dict.to_record(),S("edit_plan_revision")))
plan_str=EditPlanRevision("PLAN_1",1,placements=["p1"],pinned_refinements={r["refinement_id"]:r},
                          pinned_decisions={r["refinement_id"]:dec},source_revision_ids=["rev1"],plan_scope="SYNTHETIC_FIXTURE")
print("PLAN(str placements) schema errors:",v(plan_str.to_record(),S("edit_plan_revision")))
print("PLACEMENT schema errors:",v(place.to_record(),S("timeline_placement")))
