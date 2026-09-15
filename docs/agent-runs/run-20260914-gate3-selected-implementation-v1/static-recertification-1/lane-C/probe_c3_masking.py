import sys,tempfile,pathlib
sys.path.insert(0,"src")
from gate3.refinement import is_binding_eligible,is_structurally_eligible
from gate3.plan import EditPlanRevision
from gate3.editorial import EditorialDecision
# exactly the refinement shape FR-15 test_c3 uses
ref={"refinement_id":"r1","produced_by_gate3_refinement_attempt":True,"evidence_class":"MEASURED",
     "time_domain":"source_pts","method":{"retained_enumeration":True}}
dec=EditorialDecision("d1","SYNTHETIC_HUMAN","fixture:editor","r1",1,"ACCEPT","structural",[],fixture_scope="SYNTHETIC_FIXTURE")
print("structurally eligible:",is_structurally_eligible(ref))
print("binding eligible:",is_binding_eligible(ref))
try:
    EditPlanRevision("PLAN_R",1,placements=["p1"],pinned_refinements={"r1":ref},pinned_decisions={"r1":dec},plan_scope="REAL")
    print("NO RAISE (unexpected)")
except ValueError as e:
    print("raised:",e)
