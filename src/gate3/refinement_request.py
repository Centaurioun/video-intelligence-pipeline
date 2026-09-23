from dataclasses import dataclass
@dataclass(frozen=True)
class RefinementRequest:
    request_id:str; originator_kind:str; source_revision_id:str; requested_start_ticks:int; requested_end_ticks:int
    def __post_init__(self):
        if self.originator_kind not in ("human","policy"): raise ValueError("originator must be human or policy")
        if self.requested_end_ticks<=self.requested_start_ticks: raise ValueError("request must satisfy start < end")
    @property
    def is_candidate_assertion(self): return False
    @property
    def evidence_class(self): return None
@dataclass(frozen=True)
class ResolvedResult:
    request_id:str; resolved_start_ticks:int|None; resolved_end_ticks:int|None; policy:str
