from gate3.pts import PtsTable
RETENTION="RETENTION"
class FrameOrdinalBasis:
    def __init__(self,table:PtsTable,*,dedupe_policy:str,ordering:str="presentation"):
        if dedupe_policy!=RETENTION: raise ValueError("only RETENTION is the normative basis")
        if ordering!="presentation": raise ValueError("a decode-order ordinal may never populate source_frame")
        self.table=table; self.dedupe_policy=dedupe_policy; self.ordering=ordering
    def ordinal_to_tick(self,ordinal): return self.table.ticks[ordinal]
    def count(self): return len(self.table.ticks)
def dts_evidence_required(*,has_b_frames:int,pts_equals_dts:bool): return has_b_frames>0 or not pts_equals_dts
