import json,pathlib,sys,tempfile,hashlib,os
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
SC=pathlib.Path("schemas/gate3")
def S(n):return json.loads((SC/f"{n}.json").read_text())
d=tempfile.mkdtemp(prefix="probeI-")
fx=generate_fixture("cfr_4s_shape",d,out_name="a.mp4");m=parse_iso_bmff_timing(fx["path"])
tb=TimeBase(1,m["media_timescale"]);tab=PtsTable(tb,m["pts_ticks"])
def mkreq(dom,prec,iv):
    return refine(tab,iv,attempt_id="att",tool_identity={"name":"t"},time_domain=dom,precision=prec,
                  source_revision_id="rev",source_content_digest=fx["sha256"],stream_index=0,container_path=fx["path"])
r_pts=mkreq("source_pts","source-pts",(0,50))
r_tail=mkreq("source_pts","source-pts",(0,m["duration_ts"]))
r_fr=mkreq("source_frame","source-frame",(0,3))
dec_pts=EditorialDecision("d1","SYNTHETIC_HUMAN","fixture:e",r_pts["refinement_id"],1,"ACCEPT","w",["k"],fixture_scope="SYNTHETIC_FIXTURE")
dec_tail=EditorialDecision("d2","SYNTHETIC_HUMAN","fixture:e",r_tail["refinement_id"],1,"ACCEPT","w",["k"],fixture_scope="SYNTHETIC_FIXTURE")
pl=TimelinePlacement("p1","P",1,"int1","d1","V1",1,0,100,"map1",TimelineDomain("tl",TimeBase(1,1000)))

print("--- C1: tail refinement through FR-11 plan chain ---")
print("tail record schema errors:",v(r_tail,S("refinement")))
try:
    plan=EditPlanRevision("P",1,[pl.to_record()],{r_tail["refinement_id"]:r_tail},{r_tail["refinement_id"]:dec_tail},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
    print("PLAN accepted tail refinement: YES")
    print("plan.to_record() placements schema errors:",v(plan.to_record(),S("edit_plan_revision")))
    print("plan pinned_refinements tail schema errors:",v(plan.to_record()["pinned_refinements"][r_tail["refinement_id"]],S("refinement")))
except Exception as e:
    print("PLAN refused tail refinement:",type(e).__name__,e)

print()
print("--- source_frame refinement through plan ---")
try:
    plan2=EditPlanRevision("P",1,[pl.to_record()],{r_fr["refinement_id"]:r_fr},{r_fr["refinement_id"]:EditorialDecision("d3","SYNTHETIC_HUMAN","fixture:e",r_fr["refinement_id"],1,"ACCEPT","w",["k"],fixture_scope="SYNTHETIC_FIXTURE")},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
    print("PLAN accepted source_frame refinement: YES")
    print("refinement schema errors:",v(r_fr,S("refinement")))
except Exception as e:
    print("PLAN refused source_frame:",type(e).__name__,e)

print()
print("--- C2: plan placements element type ---")
s_plan=EditPlanRevision("P",1,["p1"],{r_pts["refinement_id"]:r_pts},{r_pts["refinement_id"]:dec_pts},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
print("string-placement plan schema errors:",v(s_plan.to_record(),S("edit_plan_revision")))
o_plan=EditPlanRevision("P",1,[pl.to_record()],{r_pts["refinement_id"]:r_pts},{r_pts["refinement_id"]:dec_pts},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
print("object-placement plan schema errors:",v(o_plan.to_record(),S("edit_plan_revision")))
from gate3.render_adapter import SyntheticRenderAdapter
a=SyntheticRenderAdapter()
try:
    a.render(json.loads(json.dumps(s_plan.to_record())))
    print("adapter accepts string-placement A.6 plan: YES")
except Exception as e:
    print("adapter REFUSES string-placement A.6 plan:",type(e).__name__,str(e)[:90])
try:
    a.render(json.loads(json.dumps({"plan_scope":"SYNTHETIC_FIXTURE","placements":[pl.to_record()]})))
    print("adapter accepts object-placement plan: YES")
except Exception as e:
    print("adapter refuses object-placement plan:",type(e).__name__,str(e)[:90])

print()
print("--- FR-13 construction no-overlap ---")
for lo,hi in ((0,100),(50,150)):
    pass
try:
    EditPlanRevision("P",1,[pl.to_record(),TimelinePlacement("p2","P",1,"i2","d1","V1",2,50,150,"map1",TimelineDomain("tl",TimeBase(1,1000))).to_record()],
                     {r_pts["refinement_id"]:r_pts},{r_pts["refinement_id"]:dec_pts},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
    print("OVERLAP accepted: YES (BAD)")
except ValueError as e:
    print("OVERLAP refused:",e)
try:
    EditPlanRevision("P",1,[pl.to_record(),TimelinePlacement("p2","P",1,"i2","d1","V1",2,100,150,"map1",TimelineDomain("tl",TimeBase(1,1000))).to_record()],
                     {r_pts["refinement_id"]:r_pts},{r_pts["refinement_id"]:dec_pts},source_revision_ids=["rev"],plan_scope="SYNTHETIC_FIXTURE")
    print("ADJACENT [0,100)/[100,150) accepted: YES")
except ValueError as e:
    print("ADJACENT refused (BAD):",e)

print()
print("--- fixture determinism ---")
d2=tempfile.mkdtemp(prefix="probeI2-")
a1=generate_fixture("ctts_reorder_signed",d2,out_name="x.mp4");b1=pathlib.Path(a1["path"]).read_bytes()
a2=generate_fixture("ctts_reorder_signed",d2,out_name="y.mp4");b2=pathlib.Path(a2["path"]).read_bytes()
print("ctts fixture identical bytes across builds:",b1==b2,"sha:",a1["sha256"][:16])
m1=parse_iso_bmff_timing(a1["path"]);print("ctts pts:",m1["pts_ticks"],"dts:",m1["dts_ticks"],"has_b_frames:",m1["has_b_frames"],"pts_equals_dts:",m1["pts_equals_dts"])
