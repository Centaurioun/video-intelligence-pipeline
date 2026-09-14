from __future__ import annotations
from dataclasses import dataclass,field
HOP_SOURCE_PTS_TO_FRAME="source_pts_to_frame"; HOP_FRAME_TO_PROXY="frame_to_proxy"; HOP_PROXY_TO_TIMELINE="proxy_to_timeline"; HOP_TIMELINE_TO_RENDERED="timeline_to_rendered"
HOPS=(HOP_SOURCE_PTS_TO_FRAME,HOP_FRAME_TO_PROXY,HOP_PROXY_TO_TIMELINE,HOP_TIMELINE_TO_RENDERED)
METHOD_TOKENS=("identity","affine","frame_list","piecewise"); EXACTNESS_TOKENS=("exact","quantized","unverified")
@dataclass(frozen=True)
class MappingArtifact:
    mapping_id:str; artifact_type:str; digest:str; parents:tuple[str,...]; retention:str; availability:str; hop:str; method:str; params:dict; validated_sample:tuple[int,...]; residual:int|None; producer_attempt_id:str|None=None; reconstruction:bool=False; digest_algorithm:str="sha256"; parent_artifact_digest:str|None=None; derivations:tuple[str,...]=field(default_factory=tuple); exactness:str|None=None
    def __post_init__(self):
        if self.hop not in HOPS: raise ValueError("unknown hop")
        if self.artifact_type!="mapping_artifact": raise ValueError("artifact_type must be mapping_artifact")
        if not self.digest or not self.parents or not self.retention or not self.availability or not self.producer_attempt_id: raise ValueError("mapping provenance incomplete")
        if self.method not in METHOD_TOKENS: raise ValueError("invalid method")
        if self.exactness is not None and self.exactness not in EXACTNESS_TOKENS: raise ValueError("invalid exactness")
        if not all(isinstance(x,int) and not isinstance(x,bool) for x in self.validated_sample): raise ValueError("validated_sample must be integers")
        if self.residual is not None and (not isinstance(self.residual,int) or isinstance(self.residual,bool)): raise ValueError("residual must be int or None")
    @property
    def mapping_form(self): return "affine" if self.method in ("identity","affine") else "piecewise_segments"
    def to_record(self): return {"mapping_id":self.mapping_id,"artifact_type":self.artifact_type,"digest":self.digest,"parents":list(self.parents),"producer_attempt_id":self.producer_attempt_id,"retention":self.retention,"availability":self.availability,"hop":self.hop,"method":self.method,"mapping_form":self.mapping_form,"exactness":self.exactness or validate_hop(self),"validated_sample":list(self.validated_sample),"residual":self.residual,"reconstruction":self.reconstruction}
    def may_support_binding(self): return not self.reconstruction and self.residual is not None and bool(self.validated_sample)
def validate_hop(m):
    if m.residual is None or not m.validated_sample: return "unverified"
    if m.residual==0: return "exact"
    return "quantized"
