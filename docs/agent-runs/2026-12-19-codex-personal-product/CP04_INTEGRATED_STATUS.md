# CP04 integrated status after RUL-402

This is the consolidated E01–E12 evidence ledger for Architect disposition. It records what the coherent generated Controller–Guardian–worker slice does and does not establish.

## Current run

- Prototype and full stdout trace: `prototypes/rul400-integrated/`; repeated outcomes are in `prototypes/rul400-integrated/repetition-results.json`.
- Runtime: Python 3.13.18, arm64 Darwin; no VIP model, media, provider or source/index data.
- P03–P08 component assertions: zero failures, composed with one actual generated Guardian-owned worker and two AF_UNIX connections. The client harness remains one OS process.
- E04: active result suppression with competing queued work completed on the same worker.
- E05: client disconnect during a generated GIL-held C native spin was recorded; work was not killed, and another client's queued request completed on the same worker. No VIP model call.
- E03: 60 generated requests (30 per AF_UNIX client) completed through the same worker. Dispatch alternated clients throughout (maximum consecutive requests from one client: 1; paired-request separation: 1). One run; same-process client harness.
- E01: two concurrent generated Guardian startups contended on an owner lease; one was admitted, one rejected with `OWNER_EXISTS`. One run.
- E02: two independent client OS processes completed through the same serialized worker PID. Generated roles only, not actual Desktop/MCP binaries. One run.
- E06: generated Controller death during a generated GIL-held C native spin; Guardian terminated/reaped worker and the lock became available.
- E07: generated Guardian death during GIL-held C native spin while Controller lived; active and queued calls received `FAILED_OWNER_UNAVAILABLE`, queued work was not replayed, and worker remained alive holding the lock. No application PID signal was used. Fixture sent SIGTERM to its generated worker after recording orphan ownership.
- E08: a generated worker crash was confirmed by Guardian `wait()`. The active call failed without replay, then the queued call completed on a distinct replacement worker. One run.
- E10: independent `/bin/ps` crossed a 32 MiB RSS threshold at 63,045,632 bytes for a worker holding a touched 32 MiB generated payload; threshold crossing triggered owner shutdown and Guardian wait confirmed exit. One run; not a product memory bound.
- E09: emergency stop during generated construction-like and inference-like GIL-held C native spins, and while idle, confirmed worker exit in all three states; active calls received `FAILED_SHUTDOWN`. One run; phase names do not represent VIP model calls.
- E11: a generated stale release result was rejected during cleanup; active work received `FAILED_RELEASE_MISMATCH`, queued work received `FAILED_OWNER_UNAVAILABLE` without replay, and worker exit was confirmed. One run.
- E12: active and queued work both received `FAILED_SHUTDOWN`; Guardian wait confirmed generated worker exit.

The base integrated run is one synthetic observation per case. Repetition evidence: E01 20/20, E03 5/5, E05 5/5, E06 20/20, E07 20/20, E08 20/20, E09 5/5, E10 5/5, E11 20/20, E12 5/5. Existing component evidence is not upgraded to actual product integration. E07 is fail-closed only: recovery does not automatically restore service, and user-facing Desktop diagnostics remain NOT_OBSERVED.

## Qualification limits

No VIP model, real media/index, provider or actual Desktop/MCP binary was used. Generated C-native blocking is not a VIP model call. RSS enforcement used generated allocation and macOS `ps`; it is not MPS accounting or a hard product memory cap.

CP04 evidence is ready for Architect topology disposition. Production topology is not frozen and implementation remains pending. The submitted CP05 plan remains executable planning only; CP05 implementation is not authorized by this status record.
