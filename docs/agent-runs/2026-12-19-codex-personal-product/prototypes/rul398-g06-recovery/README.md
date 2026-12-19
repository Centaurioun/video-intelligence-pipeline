# RUL-398 G06-R Generated Recovery Prototype

Scope: model-free generated processes on the local macOS host. This is evidence for the bounded experiment only; it is not a production recovery or process-identity design.

## Environment and fixtures

- Interpreter: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python`, Python 3.13.18 (see `interpreter.txt`).
- Compiler: `/opt/homebrew/opt/llvm/bin/clang`, version recorded in `compiler.txt`.
- `recovery_probe.py` creates a Controller, Guardian and worker. The worker acquires an exclusive `flock`, records generated owner identity, then enters a C extension holding the GIL. Controller and Guardian are killed to create the orphan state.
- `proc_identity.c` uses macOS `proc_pidinfo(PROC_PIDTBSDINFO)` to observe PID, parent, process group, UID, state and kernel start time. `proc_watch.c` is a generated kqueue exit-event probe. `nativeblock.c` provides only the bounded generated native blocking fixture.
- Result and progress JSON plus stdout/stderr are retained. SHA256SUMS covers the evidence files.

## Results (one generated run per case)

| Case | Observed result | Disposition |
|---|---|---|
| R1 | Reparented worker detected; old supervisors inactive; owner identity, start time and busy resource lock matched; replacement denied | Detection-only pass |
| R2 | Two recovery attempts: exactly one acquired the recovery lock | Pass |
| R3 | Stale creation-time record pointed at unrelated live `/bin/sleep`; mismatch refused; unrelated process survived; old resource lock remained busy | Fail-closed pass |
| R4 | Verified generated native-blocked worker received SIGKILL; process was observed absent; resource lock became available | Generated action pass; identity-bound signal atomicity NOT PROVIDED |
| R5 | Simulated missing termination confirmation; replacement denied while worker and lock remained | Fail-closed pass |
| R6 | Confirmed old-worker termination preceded two replacement contenders; exactly one acquired resource lock | Pass |
| R7 | Recovery process died while holding recovery lock; worker remained alive and resource lock busy; a later recovery terminated it | Recovery-process crash characterized |

The harness performs explicit cleanup at the end of each case; `harness_cleanup_lock_free` records that cleanup, not product recovery. R5 is a modeled “unconfirmed” branch, not an OS signal-delivery failure injection. R1–R7 have one run each and do not establish rates.

## Identity boundary

Kernel start-time observation distinguished the intentionally stale record in this fixture. The experiment then signals by PID after checking identity, so the check-to-signal race remains. No PID file, command line, token or stale socket is sufficient for production termination. Direct `waitpid` applies only to children of the waiting process. Kqueue `NOTE_EXIT` observes process exit; it does not supply atomic identity-bound signalling. A production identity/signal authority remains unresolved under CP04-R02.

The experiment contains generated process IDs and temporary paths in raw traces. It contains no source-media data, model assets, credentials or downloaded dependencies.
