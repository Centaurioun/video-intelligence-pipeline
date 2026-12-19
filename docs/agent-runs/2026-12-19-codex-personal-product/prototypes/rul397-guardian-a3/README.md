# VIP-RUL-397 Guardian A3 model-free prototype evidence

## Scope and environment

This evidence addresses G01–G10 using generated subprocesses and a generated native fixture only. It does not implement the product service and does not qualify EG2, MPS, a persistent service, or real Desktop/MCP processes. No model, source media, protected archive, package download, privileged setup, or persistent launch agent was used.

- Interpreter: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python`
- Python: 3.13.18, arm64, macOS 27.0.1; build reports Clang 23.1.3
- Native fixture compiler: `/opt/homebrew/opt/llvm/bin/clang` 23.1.4, target `arm64-apple-darwin27.0.0`
- Fixture compile command (also recorded in `wave_a.py`): `/opt/homebrew/opt/llvm/bin/clang -dynamiclib -undefined dynamic_lookup -I<interpreter include path> nativeblock.c -o nativeblock<interpreter EXT_SUFFIX>`
- All Guardian experiment files use disposable unique `/tmp/vip-gate-*` roots with mode `0700`; compiled `.so` is excluded.

## Handshake under test

The generated Controller takes admission ownership, starts the Guardian and waits for `GUARDIAN_READY`; Guardian starts the worker; worker takes the resource lock and waits before construction; Guardian checks the actual `Popen` child PID/token and reports `WORKER_READY`; Controller validates process identity and sends `CONFIRM_WORKER`; Guardian checks the presented identity and reports `IDENTITY_CONFIRMED`/`monitor_ready`; only then does Controller send `CONSTRUCT`. A mismatch makes Guardian terminate/reap its own child and reject the identity; it never signals the presented PID. During Guardian loss, the live Controller validates the exact generated command/token and isolated process group before takeover. The worker lock remains owned by the worker through actual exit.

This handshake is a prototype. Its PID/token/`ps` checks are not a production-grade process identity contract and still require a supported macOS identity mechanism decision.

## G01–G10 smoke matrix

`guardian-gates-confirm.json` is the corrected full raw run; every case has an individual event/result. The first full run that exposed G09's sampling race is preserved as `guardian-gates-result.json` (G09 sampled after cleanup and reported `lock_held_before_cleanup: false`; that result was inconclusive, not a pass). Later iterations retain their harness errors separately.

| Case | Observed result | Qualification limit |
|---|---|---|
| G01 Guardian dies before worker launch | Controller sees Guardian EOF; no worker state; resource lock free | Generated only |
| G02 Guardian dies during native startup-like block | Controller takeover verified target, worker independently observed absent, lock free | One smoke case; repeated coverage is G03 inference-like below |
| G03 Guardian dies during native inference-like block | Same: verified target, worker absent, lock free | 20 repeated cases separately |
| G04 Guardian dies while worker idle | Same: verified target, worker absent, lock free | One smoke case |
| G05a Controller dies before Guardian readiness | Guardian observes EOF, starts no worker, exits; no lock held | One smoke case |
| G05b Controller dies after worker lock/readiness but before construction permission | Guardian aborts and `waitpid` confirms exit; lock free; construction state not entered | 20 repeated cases separately |
| G06 Controller and Guardian both terminate | Worker survives both; its lock remains busy and denies replacement. Harness later kills it and confirms lock free | Explicit combined-failure orphan boundary; no universal orphan prevention claim |
| G07 Guardian receives unrelated/stale PID with worker token | Guardian rejects identity, reaps its actual worker, unrelated `/bin/sleep` remains alive, lock free | PID/token fixture; production identity contract remains open |
| G08 Controller STOP races with loss while Guardian is handling teardown | One Guardian termination recorded; worker absent and lock free | Exercises idempotent EOF/STOP path; not a broad concurrent-signal stress test |
| G09 replacement races Guardian cleanup | SIGTERM-ignoring worker remains alive with lock busy in cleanup window; lock available after Guardian wait/reap | 20 repeated handoffs separately |
| G10 normal shutdown | Controller returns 0; Guardian and worker independently observed absent; lock free | One smoke case |

## Repetition results

`guardian-repeat-result.json` holds every iteration and its summary statistics. Controller-to-observation timings use `time.monotonic_ns()` in the harness. These are small generated fixture timings, not production latency guarantees.

| Repeated path | n | Failures | Median | Maximum | Pass condition |
|---|---:|---:|---:|---:|---|
| G03 Guardian loss during native inference-like blocking | 20 | 0 | 9.976 ms | 14.897 ms | Worker independently absent and lock free after Controller takeover |
| G05b Controller death before construction | 20 | 0 | 3.214 ms | 3.241 ms | Worker reaped before construction and lock free after wait |
| G09 replacement/Guardian cleanup handoff | 20 | 0 | 86.187 ms | 91.149 ms | Old worker alive with lock busy during cleanup; lock free only after Guardian wait |

These repetitions establish only that the recorded model-free cases passed at this sample size on this host. They do not establish statistical reliability, actual native model behavior, production process identity, or the behavior under simultaneous Controller+Guardian death. G06 demonstrates the latter can leave an orphan that remains safe only because the worker-held lock excludes a replacement.

## Failed and inconclusive harness iterations

All corrected/failed source and raw outputs are retained. `guardian-gates-initial-failure.json` plus its empty stderr record the original G01 hang: the generated Controller busy-looped in pre-start and never consumed Guardian EOF. This was fixed by monitoring the channel before worker start. `guardian-gates-stage-mismatch.stderr` records the runner expecting `NATIVE` while the fixture published `NATIVE-STARTUP`; the state match was corrected. `guardian-gates-controller-probe-failure.stderr` records a test-only integer-vs-string `ps` argument error at G05a. `guardian-gates-race-failure.stderr` records the G09 stage-name mismatch before the deterministic SIGTERM-ignoring cleanup fixture was observed. `guardian-gates-confirm.stderr` in the final successful run is empty. The preceding G07 parser error was observed in the terminal traceback but its original stderr was overwritten before archival; `harness-iteration-disposition.md` records it as transcript-reconstructed rather than raw stderr.

These are harness/fixture failures or insufficient timing observations, not evidence that the architecture passed those particular attempts. No corrected result overwrites the preserved failure artifacts.

## Disposition

G01–G10 corrected smoke matrix passes its stated generated observations; G03, G05b and G09 repetition sets each pass 20/20. Candidate B's standalone worker Python watchdog remains rejected. The independent Guardian prototype is promising under single-supervisor loss and preserves exclusion during the demonstrated combined-failure orphan. Production topology remains unselected: combined Controller+Guardian loss can leave a resident worker and requires a documented recovery/acceptable failure model; process identity, native/model teardown, real multi-process Desktop/MCP integration, P09/P14/P15/P17, and integrated Wave E remain open. Continue the already authorized prototype waves only; do not begin production implementation.

The terminal session surfaced additional harness-only issues before the successful repetition set. Their provenance and whether raw output was retained are stated explicitly in `harness-iteration-disposition.md`; that note is not represented as captured stderr.
