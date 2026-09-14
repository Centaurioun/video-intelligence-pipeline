from dataclasses import dataclass,field
class ModelToolPrincipalError(TypeError):pass
@dataclass(frozen=True)
class EditorialDecision:
    decision_id:str; principal_kind:str; principal_ref:str; decided_on_refinement:str; decided_on_revision:int; decision_class:str; rationale:str; options_considered:list=field(default_factory=list); presentation_manifest_ref:str|None=None; accepted_sub_interval_ref:str|None=None; requested_modification:str|None=None; fixture_scope:str|None=None
    def __post_init__(self):
        if self.principal_kind not in ("human","SYNTHETIC_HUMAN"):raise ModelToolPrincipalError("model/tool principal cannot decide")
        if not self.rationale:raise ValueError("rationale mandatory")
        if self.decision_class not in ("ACCEPT","REJECT","MODIFY"):raise ValueError("invalid decision_class")
    @property
    def requested_modification_is_measurement(self):return False
    @property
    def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None
    def to_record(self):
        r={"decision_id":self.decision_id,"principal_kind":self.principal_kind,"principal_ref":self.principal_ref,"decided_on_refinement":self.decided_on_refinement,"decided_on_revision":self.decided_on_revision,"decision_class":self.decision_class,"rationale":self.rationale,"options_considered":list(self.options_considered)}
        for k in ("presentation_manifest_ref","accepted_sub_interval_ref","requested_modification","fixture_scope"):
            v=getattr(self,k)
            if v is not None:r[k]=v
        return r
