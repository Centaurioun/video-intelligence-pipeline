# CP04 generated topology packet — evidence and decision request

**Authority:** VIP-RUL-400, VIP-RUL-401 and VIP-RUL-402. This packet requests the next Architect disposition; it does not grant production implementation or claim product qualification.

## Candidate and scope

The coherent generated composition is a Controller-side owner and fair AF_UNIX request scheduler, one Guardian child, and one serialized worker child holding the exclusive resource lock. Desktop/MCP-role clients use AF_UNIX. Two actual client OS processes were exercised, but the Controller-side owner remains in the same harness process; the actual VIP Desktop and MCP binaries were not launched.

Conditional topology recommendation: continue evaluating Controller → Guardian → one worker as the candidate. Retain VIP-RUL-400 Option B: simultaneous Controller+Guardian loss may fail closed as a documented rare limitation; no unsafe orphan PID signaling and no replacement while ownership is uncertain. Individual Controller loss and worker crash recovered in the generated fixture after process exit was independently established. Guardian loss while Controller remained alive produced explicit `FAILED_OWNER_UNAVAILABLE`, refused queued work and left the worker lock owned; the fixture signaled only its own generated worker for cleanup after recording this condition.

This recommendation is based on one successful synthetic run for each added E case. It does not freeze the production topology. Runtime Native model calls, macOS application integration, launchd/persistent supervision, hardware MPS behavior, and real application RSS remain NOT_OBSERVED.

## E01–E12 integrated evidence disposition

Evidence log and reproduction: `prototypes/rul400-integrated/README.md`, `integrated.py`, `result.stdout.txt`, `interpreter.txt`, and `SHA256SUMS.txt`.

| Case | Generated integrated observation | Disposition |
|---|---|---|
| E01 startup race | Concurrent Guardian startups: one owner lease admitted, one `OWNER_EXISTS` | Single-run synthetic pass |
| E02 client independence | Separate Desktop/MCP-role OS client processes completed through one worker PID | Single-run synthetic pass; actual VIP clients absent |
| E03 fairness | 60 requests, 30 per client; alternating dispatch, maximum same-client run 1 | Single-run synthetic pass; limited load |
| E04 cancel with queue | Active result suppressed; queued other-client request completed on same worker | Single-run synthetic pass; synthetic work was not terminated |
| E05 disconnect while blocked | Client disconnected during generated GIL-held C native spin; active work continued, queued other-client work completed | Single-run generated native-block pass; no VIP model call |
| E06 Controller death | Controller killed during generated GIL-held C native spin; Guardian ended worker, lock became available | Single-run generated native-block pass; no VIP model call |
| E07 Guardian death | Guardian killed during generated C native spin; Controller failed closed with non-retryable diagnostics, no replay; worker remained alive holding lock | Single-run fail-closed observation; no automatic recovery claim |
| E08 worker crash | Guardian `wait()` confirmed crash, active request failed without replay, queued request ran on distinct replacement worker | Single-run synthetic pass |
| E09 emergency stop | Generated construction-like, inference-like GIL-held C native spins and idle all confirmed worker exit; active calls returned `FAILED_SHUTDOWN` | Single-run generated native-block pass; no VIP model call |
| E10 memory action | Independent `/bin/ps` crossed 32 MiB threshold at 63,045,632 bytes RSS for touched 32 MiB payload; threshold triggered owner shutdown and worker wait confirmed exit | Single-run generated action pass; not a hard limit or MPS measurement |
| E11 release mismatch | Stale worker release rejected; active failure, queued work refused without replay, worker exit confirmed | Single-run synthetic pass |
| E12 active+queued shutdown | Active and queued calls returned `FAILED_SHUTDOWN`; worker wait confirmed exit | Single-run synthetic pass |

The existing P03–P08 driver reported zero assertions failed in the latest complete run. All evidence is generated-only and one run per case. The tests do not use VIP model weights, real video, source indexes, providers, or actual application binaries. Generated C-native blocking is not a VIP model call. No full product reliability or production acceptance claim is made.

## Integrated repetition disposition

The repeated run artifact reports E01 20/20, E03 5/5, E05 5/5, E06 20/20, E07 20/20, E08 20/20, E09 5/5, E10 5/5, E11 20/20 and E12 5/5. All recorded per-case assertions passed. These repetitions are one host session using disposable generated fixtures and are not independent-host or production reliability rates.

## Failure and recovery observations

- E08's first attempt forwarded an EOF sentinel as an extra protocol frame after worker crash; the next operation consumed stale framing and timed out. The fix skips the remainder of that selector iteration. The failure and successful full-suite retry are recorded in `prototypes/rul400-integrated/e08-initial-failure.md`.
- E10 initially awaited server closure while a client remained connected. Client-first shutdown fixed the wait. A subsequent timeout was due to the fixture asking its RSS worker to sleep for 30 seconds; it now requests 0.2 seconds while the sampler measures. Both failures and fixes are recorded under `prototypes/rul400-integrated/`.
- E07 cleanup sent SIGTERM only to the known generated fixture worker after orphan ownership and lock retention were recorded. Product code never signals an uncertain PID.

## CP05 plan handoff

The amended, reviewed planning-only plan is `../../superpowers/plans/2026-12-19-vip-cp05-library-implementation-plan.md`. Independent foundation work that can be released without CP04 production integration is limited to CP05-A registry schema/identity contracts and synthetic transactional tests. CP05-B inventory requires filesystem-scope implementation decisions and should follow A; CP05-C must not claim live ownership/recovery until CP04's IPC/lock contract is frozen. CP05-E/F/G/H remain dependent on CP04 and shared contracts. CP05-I stays generated files/fake processing only. No CP05 implementation has begun.

## Proposed CP04 production implementation sequence (authorization pending)

The executable proposed plan is `../../superpowers/plans/2026-12-19-vip-cp04-production-implementation-plan.md`. This sequencing proposal is for the Architect's release ruling; it is not an implementation grant.

1. **CP04-I1 Worker protocol/control plane:** freeze versioned AF_UNIX framing, startup identity/readiness, deadlines, bounded queues, cancellation/result suppression, release negotiation and typed fail-closed states. TDD malformed/partial/oversized/stalled frames and owner startup races.
2. **CP04-I2 Guardian lifecycle:** one direct-child serialized model worker, global resource lease independent of release runtime directories, confirmed wait/reap, worker crash replacement after confirmed exit, Controller EOF handling, bounded queue recovery. TDD all E-cases using fake adapters first.
3. **CP04-I3 Resource controls:** independent RSS monitoring, threshold-triggered termination, cancellation, emergency stop and shutdown sequencing; prohibit PID signaling when ownership is uncertain. Require explicit user-visible diagnostics for fail-closed states.
4. **CP04-I4 Desktop/MCP clients:** adapt current Desktop bridge lifecycle and MCP handlers to one shared client contract; exercise two actual independent clients against a generated Guardian worker and confirm same-generation behavior.
5. **CP04-I5 qualification/integration:** run E01–E12 from one entrypoint, required repetition matrix, process/lock identity assertions, failure-injection receipts and independent feature-level code review. Native VIP model activation is a later separately authorized environment gate.

Current candidate files include `apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift`, `BridgeTransport.swift`, `BridgeContracts.swift`, `src/vip_fvs/mcp_server.py`, and `src/vip_fvs/personal_local_model_worker.py`. Candidate ownership boundaries must be revalidated against contracts and worktree policy before any source assignment.

## Requested Architect disposition

1. Decide whether this generated E01–E12 evidence is sufficient to release a bounded CP04 production implementation package, with native model and actual app integration still separate future gates, or specify remaining generated-only gaps.
2. Review the candidate topology and fail-closed Guardian-loss behavior against VIP-RUL-400/402.
3. Review the amended CP05 implementation plan and release CP05-A (and any other truly independent foundation task) if appropriate.

Until that ruling, CP04 production implementation and all CP05 source implementation remain pending. No canonical main or backup branch was modified.
