# RUL-400 integrated generated Controller–Guardian–worker slice

This disposable model-free experiment composes the existing AF_UNIX `client_semantics.py` scheduler with a generated process hierarchy in `integrated.py`: the Controller-side Owner serves a Unix socket, the Guardian is its direct worker parent, and one worker holds the global `flock` for its life. The base P03–P08 and E03/E04/E05/E12 clients run in the harness process; E02 explicitly launches two independent generated client processes. None are actual VIP Desktop/MCP binaries. Python 3.13.18 arm64 / Darwin; exact interpreter and native-block build identity are in `interpreter.txt`. The full stdout trace is `result.stdout.txt`.

## Observed in this run

- E01: two concurrent Guardian startups contended on an owner lease; one was admitted and one rejected with `OWNER_EXISTS`. One run.
- E02: two independent client OS processes (Desktop/MCP roles) completed requests through one serialized worker PID. These are generated client processes, not the actual application binaries. One run.
- E03: 60 requests (30 per client) completed, alternating clients throughout with maximum consecutive same-client dispatch of 1. Same-process client harness. One run.
- P03: five sequential requests reused one actual generated worker PID.
- P04: two clients produced `a1,b1,a2,b2,a3` on one actual worker; this is a five-request interleaving, not the 60-request integrated fairness requirement.
- P05/P06/P07/P08: queued cancel, active result suppression, idle disconnect and active disconnect retained the prior component semantics while sharing the Guardian-owned worker. The cancellation operation suppresses result; it does not stop synthetic in-flight work.
- E04: active cancellation while another client's request was queued; the active result was suppressed and the queued client completed on the same serialized worker. One run.
- E12: shutdown with active and queued requests returned `FAILED_SHUTDOWN` to both; Guardian terminated and `wait()` confirmed worker exit. One run.
- E06: abrupt Controller death during a 30-second generated GIL-held C native spin was observed by Guardian; the worker exited and the global lock became available. One run; no VIP model call.
- E07: abrupt Guardian death during generated GIL-held C native spin while Controller remained alive returned `FAILED_OWNER_UNAVAILABLE` to active and queued clients, did not replay queued work, and did not signal the worker from application code. The worker was observed alive holding the lock after Guardian death; the fixture then sent SIGTERM to that generated worker solely for cleanup. One run.
- E08: a generated worker crash was confirmed by the Guardian's `wait()`. The failed active request was not replayed; a queued request completed on a distinct replacement worker after the old process exit was confirmed. One run.
- E10: independent `/bin/ps` sampling crossed the 32 MiB RSS threshold (observed 63,045,632 bytes) for a worker holding a touched 32 MiB generated payload; that crossing triggered owner shutdown and Guardian wait confirmed exit. One run; not a product memory bound.
- E09: integrated emergency stop during generated construction-like and inference-like GIL-held C native spins, and while idle, confirmed worker exit in all three states. Active calls received `FAILED_SHUTDOWN`. One run; phase names do not represent VIP model calls.
- E05: client disconnect during a generated GIL-held C native spin was recorded; the work was not killed, and another client's queued request completed on the same worker. No VIP model call.
- E11: a generated stale release result was rejected during cleanup; active work received `FAILED_RELEASE_MISMATCH`, queued work received `FAILED_OWNER_UNAVAILABLE` without replay, and worker exit was confirmed. One run.
- All assertions in retained P03–P08 driver reported zero failures.

## Repetition matrix

`repetition-results.json` records repeated existing E-cases: E01 20/20; E03 5/5; E05 5/5; E06 20/20; E07 20/20; E08 20/20; E09 5/5; E10 5/5; E11 20/20; E12 5/5. Every row satisfied its recorded assertion. These are repeated synthetic runs in one host session, not independent-host reliability estimates.

## Limits / matrix impact

This is generated process composition for the Controller/Guardian/worker with AF_UNIX transport. E02 client processes are separate, but the integrated scheduling owner itself remains inside the harness process; this does not establish actual Desktop/MCP binary integration. C-native spins are bounded test fixtures, not VIP model calls. Existing component results must not be upgraded. No native model, media, provider, or source/index data was used.

Reproduction from repository root:

Compile the already-reviewed generated C blocking fixture to a temporary directory, then run the integrated and repetition matrices:

```sh
mkdir -p /tmp/vip-rul402-nativeblock
/opt/homebrew/opt/llvm/bin/clang -dynamiclib -fPIC -undefined dynamic_lookup -I/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/include/python3.13 docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul398-g06-recovery/nativeblock.c -o /tmp/vip-rul402-nativeblock/nativeblock.cpython-313-darwin.so
VIP_RUL402_NATIVEBLOCK_DIR=/tmp/vip-rul402-nativeblock /Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul400-integrated/integrated.py
VIP_RUL402_NATIVEBLOCK_DIR=/tmp/vip-rul402-nativeblock /Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul400-integrated/integrated.py repeat
```

The native extension is built in `/tmp`, not committed. Its input source, SHA and compiler are identified in `interpreter.txt` and the workspace's prior G06 evidence.
