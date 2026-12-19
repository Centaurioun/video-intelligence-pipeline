# RUL-396 Wave A generated lifecycle probes

Disposable, model-free experiments authorized by VIP-RUL-396. These are evidence fixtures, not product code. No EG2/MPS, protected archive, external package, persistent service, privileged configuration, or source media was used. The generated native fixture holds the GIL for bounded calls to test whether Python watchdog threads can progress while native execution blocks Python scheduling.

## Environment

- Interpreter: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python`
- Python 3.13.18 arm64 (Clang 23.1.3 build)
- Compiler: `/opt/homebrew/opt/llvm/bin/clang`
- Execution directory: `/tmp/vip-cp04-rul396-waveA/`

## Candidate B: controller + worker-held lock + worker EOF watchdog

`wave_a.py` and `result.json` record one cooperative case, one Python-loop case, native startup and inference-like cases (2.0 s each), and orderly worker shutdown. Cooperative and Python-loop controller-death paths exited and released the worker's `flock`. In both GIL-held native cases, the worker watchdog could not progress until native execution returned; controller-kill-to-final observation was 1.9932 s and 2.0016 s. The worker retained its lock until it exited. This fails the RUL-396 topology gate for a worker-side Python watchdog as sole orphan defense. These generated timings do not establish real EG2/MPS behavior.

The first launcher invocation failed before any experiment because it indexed `sys.argv[1]` with no subcommand. Its traceback is retained in `launcher-initial-failure.stderr`; the generated dispatcher was fixed and the corrected experiment rerun. The initial sibling-guardian exploratory run is retained (`guardian_probe.py`, `run_guardian.py`, `guardian-result.json`) with its limitations described below.

## Candidate external guardian: Guardian is worker parent

`guardian_parent.py` makes the independent Guardian the generated model worker's direct parent and sole ordinary termination executor. The worker alone opens and holds the resource `flock`. The worker is placed in its own process group so the still-live controller can take over termination if the Guardian unexpectedly dies; clients have no kill authority.

`run_parent.py` and `parent-result.json` include 20 repeated controller-death runs, separate lock reacquisition after confirmed child `waitpid`, native startup/inference-like blocking, Python-loop scheduling, pre-lock/pre-readiness controller death, and orderly P18 shutdown. Results: 20/20 repeated controller-death cases held the lock during the deliberate guardian grace interval, Guardian `waitpid` confirmed child exit, lock was free afterward, and a replacement process acquired the lock; zero failures. Median Guardian EOF-to-child-exit latency 70.94 ms, maximum 71.72 ms. P10-A died before lock acquisition; the lock correctly remained free and replacement admission succeeded only after Guardian had confirmed the child exited. Native startup and inference-like processes exited under the Guardian path while the native fixture held the GIL. P18 orderly shutdown received STOPPED only after child termination and separate lock-free observation.

A secondary Guardian-loss fallback was tested in `run_guardian_loss.py` and `guardian-loss-result.json`: the controller detected Guardian EOF and killed the worker's isolated process group during cooperative and native-blocked cases. Both runs independently observed the worker absent and lock free; observed fallback latencies were 3.26 ms and 2.51 ms. This two-case smoke check is not a qualified reliability rate.

`parent-initial-failure.stderr` retains an earlier harness error: the lock-probe subprocess command passed the script path twice, so JSON parsing failed before a result was recorded. It was corrected, then the full 25-case parent-guardian run above completed. The expected pre-lock state was not classified as a lock failure; the orderly-stop state was separately accepted.

## Limits and disposition

The external guardian is a promising model-free alternative, not a selected production topology. The fixture has not yet exercised Guardian startup races (P01), multi-client request admission/scheduling/cancellation, real bounded IPC, release mismatch, stale-socket recovery, malformed or stalled frames, generated RSS threshold enforcement, stop-marker races, or integrated P01–P18 stress. It tested Guardian loss only twice and has no OS-level persistence. No user service or launchd job was installed. P01–P18 and RUL-396 additional cases remain individually NOT_RUN unless explicitly enumerated above. See `summary.json` for exact per-run results and preserve every failed harness invocation above.

## Wave B and C supplementary model-free protocol/scheduler fixtures

`admission.py`, `run_admission.py`, and `admission-result.json` cover 20 barrier-synchronized two-owner startup races. Each iteration produced exactly one lock-owning AF_UNIX owner; two clients observed its same owner ID; a second owner received BUSY without changing the live socket inode; a pinned release mismatch received INCOMPATIBLE_RELEASE; and after owner death, the next owner acquired the admission lock, safely detected/refreshed the stale socket, and ignored a stale PID record. The generated runtime directory/socket were observed at `0700`/`0600`. Zero race failures were recorded.

`client_semantics.py` models bounded length-prefixed Unix-domain request framing and an in-process asynchronous single-worker scheduler. P03 reused one generated worker identity across five requests. P04 passed the intended round-robin order `a1,b1,a2,b2,a3`. P05 removed a queued request before dispatch; P06 suppressed an active result without replacing/killing the shared worker; P07 continued after an idle client disconnected; P08 continued another client's work after the active client disconnected. Zero corrected-run failures were recorded. This is explicitly a scheduler/protocol semantics fixture in one Python process: it does not qualify the Guardian-backed process topology, actual separate Desktop/MCP processes, peer-credential checks, P17 malformed-frame handling, or production latency.

The first client harness run is retained in `client-semantics-initial-failure.stderr` and `client-semantics-initial-output.txt`: P03's driver read RUNNING as terminal and indexed a missing worker_id; cleanup then timed out. The first fairness run is retained in `client-semantics-initial-fairness-failure.json`; it observed `a1,a2,b1,a3,b2`, because the test's scheduler did not rotate away from the last served client. The fixture was corrected to wait for request-specific terminal frames and rotate after the last served client. Corrected results are `client-semantics-result.json` with `failures: 0`.

The complete artifact directory includes script/results hashes in `SHA256SUMS.txt`. The compiler fixture source is retained; compiled `.so` binaries and unrelated temporary lock files are excluded. P09, P14, P15, P17 and Guardian A3 G01–G10 remain open.
