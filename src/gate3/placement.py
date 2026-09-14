from dataclasses import dataclass
from gate3.timeline import TimelineDomain
INITIAL_PLAYBACK_SPEED="1.0";INITIAL_TRANSITION="HARD_CUT"
@dataclass(frozen=True)
class TimelinePlacement:
    placement_id:str;plan_id:str;plan_revision:int;source_interval_ref:str|None;editorial_decision_ref:str|None;track:str;order_index:int|None;timeline_start_ticks:int;timeline_end_ticks:int;mapping_artifact_ref:str|None;timeline_domain:TimelineDomain;playback_speed:str=INITIAL_PLAYBACK_SPEED;transition:str=INITIAL_TRANSITION;endpoint_semantics:str="half_open"
    def __post_init__(self):
        if not self.source_interval_ref or not self.editorial_decision_ref or not self.mapping_artifact_ref:raise ValueError("required refs missing")
        if self.order_index is None:raise ValueError("order_index required")
        if self.timeline_end_ticks<=self.timeline_start_ticks:raise ValueError("invalid interval")
        if self.playback_speed!=INITIAL_PLAYBACK_SPEED or self.transition!=INITIAL_TRANSITION or self.endpoint_semantics!="half_open":raise ValueError("outside initial scope")
    def to_record(self):return {"placement_id":self.placement_id,"plan_id":self.plan_id,"plan_revision":self.plan_revision,"source_interval_ref":self.source_interval_ref,"editorial_decision_ref":self.editorial_decision_ref,"track":self.track,"order_index":self.order_index,"timeline_start_ticks":self.timeline_start_ticks,"timeline_end_ticks":self.timeline_end_ticks,"mapping_artifact_ref":self.mapping_artifact_ref,"timeline_domain":{"domain_id":self.timeline_domain.domain_id,"time_base":{"num":self.timeline_domain.time_base.num,"den":self.timeline_domain.time_base.den}},"playback_speed":self.playback_speed,"transition":self.transition,"endpoint_semantics":self.endpoint_semantics}
def check_no_overlap(ps):
    by={}
    for p in ps:by.setdefault(p.track,[]).append(p)
    for items in by.values():
        s=sorted(items,key=lambda x:x.timeline_start_ticks)
        for a,b in zip(s,s[1:]):
            if b.timeline_start_ticks<a.timeline_end_ticks:raise ValueError("overlap")
