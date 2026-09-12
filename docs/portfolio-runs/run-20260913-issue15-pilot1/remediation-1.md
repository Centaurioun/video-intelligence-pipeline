# Bounded remediation generation 1

The first certification wave found and corrected only the following bounded
issues:

1. Controller B's integrated receipt now binds `PILOT_BASE_SHA` to the frozen
   canonical main SHA `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`; the bootstrap
   commit `abb3af7928466ab434ecbedcf2bd12a93fa4d13e` is retained only as the
   controller worktree base.
2. The intake receipt now names the immutable integration candidate
   `db0f357dd2fff05018543094bf9719ffeb7fed57`, not the pre-receipt head.
3. Trailing whitespace and blank-line-at-EOF findings were removed.
4. The original sequential synthetic overlap fixture is superseded by the
   synchronized local-thread characterization below. No product code or shared
   contract changed.

## Concurrent characterization rerun

Command (Python standard library only; no network, media, model, or provider):

```text
python3 - <<'PY'
import json, threading, time
def run(n):
    barrier=threading.Barrier(n); starts=[]; ends=[]; lock=threading.Lock()
    def child(i):
        barrier.wait(); t=time.perf_counter()
        with lock: starts.append(t)
        time.sleep(0.02); t=time.perf_counter()
        with lock: ends.append(t)
    ts=[threading.Thread(target=child,args=(i,)) for i in range(n)]
    t0=time.perf_counter(); [t.start() for t in ts]; [t.join() for t in ts]
    return {'children':n,'wall_seconds':round(time.perf_counter()-t0,6),
            'start_span_seconds':round(max(starts)-min(starts),6),
            'end_span_seconds':round(max(ends)-min(ends),6),
            'overlap_observed':max(starts)<min(ends)}
print(json.dumps({'single':run(3),'two_controller_pair':run(6)},sort_keys=True))
PY
```

Observed output:

```json
{"single": {"children": 3, "end_span_seconds": 0.000931, "overlap_observed": true, "start_span_seconds": 0.000021, "wall_seconds": 0.025204}, "two_controller_pair": {"children": 6, "end_span_seconds": 0.00154, "overlap_observed": true, "start_span_seconds": 0.000074, "wall_seconds": 0.025227}}
```

This confirms actual overlap in the bounded synthetic fixture. It does not
measure heavy local-process contention or archive-scale performance.

**Remediation generation:** one of one permitted.
