from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_left,bisect_right
from gate3.rational import TimeBase

@dataclass(frozen=True)
class PtsTable:
    time_base:TimeBase
    ticks:tuple[int,...]
    def __post_init__(self):
        if not self.ticks: raise ValueError("PTS table must not be empty")
        if any(not isinstance(t,int) or isinstance(t,bool) for t in self.ticks): raise ValueError("PTS ticks must be integers")
        if any(b<a for a,b in zip(self.ticks,self.ticks[1:])): raise ValueError("presentation PTS must be non-decreasing")
    def contains(self,tick): return tick in self.ticks
    def first_at_or_after(self,tick):
        i=bisect_left(self.ticks,tick); return self.ticks[i] if i<len(self.ticks) else None
    def first_strictly_after(self,tick):
        i=bisect_right(self.ticks,tick); return self.ticks[i] if i<len(self.ticks) else None
    def covering_tick(self,tick):
        i=bisect_right(self.ticks,tick); return self.ticks[i-1] if i>0 else None
    def ordinal_of(self,tick):
        i=bisect_left(self.ticks,tick); return i if i<len(self.ticks) and self.ticks[i]==tick else None
    def is_boundary_member(self,tick): return self.contains(tick)
