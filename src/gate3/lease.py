from __future__ import annotations
import json,os,pathlib,tempfile,time
WALL_CLOCK_CEILING_SECONDS=300;DISK_CEILING_MIB=256;MAX_CONCURRENCY=1
def _lock_path():return pathlib.Path(tempfile.gettempdir())/"gate3-heavy-lease.lock"
def directory_mib(path):
    total=0
    for r,_d,fs in os.walk(path):
        for f in fs:
            try:total+=os.path.getsize(os.path.join(r,f))
            except OSError:pass
    return total/(1024*1024)
class Lease:
    def __init__(self,*,evidence_dir,watched_dir=None):self.evidence_dir=pathlib.Path(evidence_dir);self.watched_dir=watched_dir or evidence_dir;self._acquired_at=None;self._released_at=None;self._peak_disk_mib=0.;self._resource_failure=None;self._live=0;self._max=0
    def __enter__(self):
        try:fd=os.open(str(_lock_path()),os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
        except FileExistsError:raise RuntimeError("lease held")
        self._acquired_at=time.monotonic();return self
    def __exit__(self,*_):self._released_at=time.monotonic();_lock_path().unlink(missing_ok=True)
    def sample_disk(self):self._peak_disk_mib=max(self._peak_disk_mib,directory_mib(self.watched_dir))
    def heavy_child_enter(self):self._live+=1;self._max=max(self._max,self._live);return self
    def heavy_child_exit(self):self._live=max(0,self._live-1)
    @property
    def elapsed_seconds(self):return 0 if self._acquired_at is None else (self._released_at or time.monotonic())-self._acquired_at
    @property
    def observed_wall_clock_seconds(self):return None if self._acquired_at is None or self._released_at is None else self._released_at-self._acquired_at
    def mark_resource_failure(self,r):self._resource_failure=r
    def evidence(self):
        wall=self.observed_wall_clock_seconds;failure=self._resource_failure
        if failure is None:
            if wall is not None and wall>WALL_CLOCK_CEILING_SECONDS:failure="WALL_CLOCK_EXCEEDED"
            elif self._peak_disk_mib>DISK_CEILING_MIB:failure="DISK_EXCEEDED"
            elif self._max>MAX_CONCURRENCY:failure="CONCURRENCY_EXCEEDED"
        ev={"observed_wall_clock_seconds":wall,"observed_peak_disk_mib":self._peak_disk_mib,"observed_max_heavy_children":self._max or None,"configured_concurrency":MAX_CONCURRENCY,"ceilings":{"wall_clock_seconds":300,"disk_mib":256,"concurrency":1},"resource_failure":failure}
        self.evidence_dir.mkdir(parents=True,exist_ok=True);(self.evidence_dir/"lease-evidence.json").write_text(json.dumps(ev,indent=2,sort_keys=True));return ev
