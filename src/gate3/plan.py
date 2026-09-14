from dataclasses import dataclass,field
import hashlib,json
from gate3.editorial import EditorialDecision
def _decision_projection(v):
    f=getattr(v,"to_record",None);return f() if callable(f) else v
@dataclass(frozen=True)
class EditPlanRevision:
    plan_id:str; plan_revision:int; placements:list; pinned_refinements:dict; pinned_decisions:dict; source_revision_ids:list=field(default_factory=list); supersedes:str|None=None; derived_from_refs:list=field(default_factory=list); plan_scope:str="REAL"
    def __post_init__(self):
        object.__setattr__(self,"placements",tuple(self.placements));object.__setattr__(self,"source_revision_ids",tuple(self.source_revision_ids));object.__setattr__(self,"pinned_refinements",dict(self.pinned_refinements));object.__setattr__(self,"pinned_decisions",dict(self.pinned_decisions))
        if self.plan_scope not in ("REAL","SYNTHETIC_FIXTURE"):raise ValueError("invalid plan_scope")
        if not self.pinned_refinements:raise ValueError("must pin refinement")
        for rid,ref in self.pinned_refinements.items():
            if not ref.get("produced_by_gate3_refinement_attempt"):raise ValueError("not gate3 refinement")
            d=self.pinned_decisions.get(rid)
            if not isinstance(d,EditorialDecision):raise ValueError("must pin EditorialDecision")
            if self.plan_scope=="REAL" and not d.real_authority_eligible:raise ValueError("real plan requires real human")
            if self.plan_scope=="SYNTHETIC_FIXTURE" and not (d.principal_kind=="SYNTHETIC_HUMAN" and d.fixture_scope=="SYNTHETIC_FIXTURE"):raise ValueError("fixture plan requires synthetic fixture decision")
    @property
    def real_authority_eligible(self):return self.plan_scope=="REAL"
    @property
    def export_eligible(self):return self.real_authority_eligible
    @property
    def digest(self):
        p=json.dumps({"plan_id":self.plan_id,"plan_revision":self.plan_revision,"placements":list(self.placements),"refs":{k:v.get("refinement_id") for k,v in self.pinned_refinements.items()},"decisions":{k:getattr(v,"decision_id",v) for k,v in self.pinned_decisions.items()},"sources":list(self.source_revision_ids)},sort_keys=True,default=str)
        return hashlib.sha256(p.encode()).hexdigest()
    def to_record(self):
        r={"plan_id":self.plan_id,"plan_revision":self.plan_revision,"digest":self.digest,"plan_scope":self.plan_scope,"real_authority_eligible":self.real_authority_eligible,"export_eligible":self.export_eligible,"placements":list(self.placements),"pinned_refinements":dict(self.pinned_refinements),"pinned_decisions":{k:_decision_projection(v) for k,v in self.pinned_decisions.items()},"source_revision_ids":list(self.source_revision_ids),"derived_from_refs":list(self.derived_from_refs)}
        if self.supersedes:r["supersedes"]=self.supersedes
        return r
def new_revision(prev,*,placements,pinned_refinements,pinned_decisions,source_revision_ids=None):return EditPlanRevision(prev.plan_id,prev.plan_revision+1,placements,pinned_refinements,pinned_decisions,list(source_revision_ids if source_revision_ids is not None else prev.source_revision_ids),supersedes=prev.digest,derived_from_refs=[prev.digest],plan_scope=prev.plan_scope)
