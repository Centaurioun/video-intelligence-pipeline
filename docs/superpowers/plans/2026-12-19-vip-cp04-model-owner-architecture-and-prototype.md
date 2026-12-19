# CP04 Shared Model Owner Architecture and Prototype Plan

**Authority:** VIP-RUL-395. **Scope:** detailed architecture, generated model-free lifecycle prototype P01–P18, and read-only CP05 source investigation. No persistent product service, real EG2/MPS, package retrieval, protected archive, Owner activation, RC01/client configuration mutation, or privileged launchd.

## Goal and contract

Keep Desktop and MCP independently usable as clients of at most one resident model resource. Only text embedding crosses the model-owner boundary initially; index authentication, scoring, provenance and result projection stay in the existing retrieval core. Bounded queueing is an operational reliability control; it does not create lifetime quotas or recurring authorization.

The architecture must make process death, worker death, admission-lock ownership and blocked-native termination agree. No second model may be admitted while the prior worker's ownership is uncertain. The prototype uses generated workers and unique `0700` temp roots only.

## Six-cycle refinement

1. **Live facts:** two launch surfaces currently create independent sessions; session lock serializes personal model use; a per-session non-daemon worker can survive abrupt client death; CP04 preliminary one-owner hypothesis omitted independent termination during blocked native work.
2. **Authority/dependency audit:** user-level local IPC and disposable generated processes authorized. Persistent service and launchd, real models, downloads, user runtime, RC01 and main prohibited. CP02 release identity is immutable per process; one lock version prevents two incompatible releases from owning the model simultaneously.
3. **Alternatives:** (A) one owner process with worker thread: rejected because blocked native call defeats reliable supervision; (B) one controller+worker with controller-held lock: rejected because controller death may release lock while worker survives; (C) one owner process with model worker, worker-held resource lock and parent-death watchdog: leading minimal prototype; owner supervises blocked worker and worker watchdog kills orphan if owner dies; (D) persistent OS service/launchd: defer unless process-local mechanism cannot satisfy lifecycle; higher platform complexity.
4. **Executable plan:** run P01–P18 against only generated workers; record PIDs, lock state, bounded queue/request transitions, cancellation outcomes, RSS samples, failure timing and survivors. Preserve every limitation; no model load.
5. **Adversarial pass:** race startup, kill clients/owner/controller during blocked operations, stale socket, malformed/oversized frames, version mismatch, emergency stop, resource-ceiling and shutdown. In particular test worker parent-death watchdog and resource-lock release order; no PID file alone authorizes stale socket unlink.
6. **Decision evidence:** compare topology against the binding acceptance matrix; state exactly which platform behaviors are observed vs inferred; recommend one smallest topology or report unresolved blocker. Production implementation requires a later Architect ruling.

## Candidate runtime contract

- Per-user private runtime directory (`0700`), Unix-domain socket (`0600`), same-user peer validation, bounded length-prefixed JSON frames and protocol version.
- Requests have UUID, client ID, pinned release ID, deadline, operation and bounded text payload. Responses correlate IDs and carry typed success/refusal/error; no paths, executable names, code, or arbitrary filesystem operations accepted.
- Admission lock and worker resource lock are separate concepts. The model worker owns the resource lock for its entire lifetime, including idle residency. Lifecycle owner controls queue and may terminate worker. Worker startup confirms exact parent process identity before model initialization; generated prototype tests parent-death notification. Do not unlink socket or grant new ownership until lock/process identity proves prior ownership ended.
- One bounded FIFO with round-robin client fairness; queued cancel removes work, active cancel suppresses its result and interrupts only when supported, emergency stop revokes worker and admission. If active native execution is non-interruptible, report that fact and enforce bounded process termination; do not claim instant cancellation.
- Owner samples worker RSS independently during blocked construction/inference and reads supported macOS memory-pressure signals. MPS exact external allocation remains worker-reported only unless supported APIs prove otherwise. Threshold action: stop new admission, terminate after bounded grace, verify death and lock release, then report. No model-specific thresholds until measured later.
- Runtime mismatch fails closed. The first compatible owner holds its pinned release through clients and drains before restart; clients from another release receive incompatibility. Never allow two owners of the same model, even across version mismatch.

## Prototype experiments and acceptance map

P01–P02 first-start race and shared owner identity; P03 repeated requests reuse worker; P04 fair bounded queue; P05 queued cancellation; P06 active cancellation semantics; P07/P08 idle/active client disconnect; P09 worker crash; P10 controller crash; P11/P12 abrupt parent death during blocked construction/inference; P13 stale socket recovery without duplicate ownership; P14 generated RSS ceiling; P15 emergency stop during construct/inference/idle; P16 release mismatch; P17 malformed/oversized frames; P18 bounded shutdown and zero surviving workers.

Each experiment records exact state transitions, owner/worker PIDs, lock holder, detection/termination latency, outcome and limitation. Prototype result does not certify production or actual MPS behavior.

## Implementation gate

After architecture acceptance only: write the implementation plan and protocol schema; TDD through a generated lifecycle harness; implement transport/supervision behind one adapter; independently review local IPC, lock ownership, race handling, cancellation and release pinning; then integrate Desktop/MCP clients. CP06 supplies exact runtime install and GUI verification. CP08 supplies authorized real model qualification. No implementation starts before Architect design approval.

## VIP-RUL-396 amendment — authorized prototype execution (2026-12-19)

This amendment supersedes the stale authorization/status above. RUL-396 accepts the design hypothesis for experimental development and authorizes model-free P01–P18 plus the adversarial additions listed in the CP04 decision packet. Production implementation is still pending. Use the existing Python 3.13.18 arm64 interpreter at `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` without modifying its environment. Generated native fixtures may be compiled with the existing local toolchain. No third-party downloads.

Execute waves A ownership (P10–P12, P18) first; B admission (P01, P02, P09, P13, P16); C clients (P03–P08); D reliability (P14, P15, P17); E bounded integrated repetitions. Expand P11/P12 to cooperative blocking, non-cooperative blocking with Python scheduling, native blocking preventing Python watchdog progress, controller death during startup, and controller death during active work. Candidate B fails its topology gate if its watchdog cannot progress in the adversarial native case while worker lock/resource ownership remains held. If so, assess a minimal independent watchdog or user-level supervisor, with explicit identity, lifetime and termination authority.

The resource-lock invariant is strict: worker acquires before construction, unrelated children do not inherit the descriptor, controller cannot release it, it persists through controller death and worker teardown, and no replacement acquires it until the old worker's termination is independently confirmed. Lock availability and process death are separate observations. There is one authoritative worker-termination path; clients cannot kill shared execution. Recovery may recreate a worker but must never replay an interrupted dispatched request. Keep only eligible never-dispatched queue entries as specified in RUL-396.

Repeat startup race, controller-death recovery and lock handoff at least 20 times each on the selected candidate. Keep all failed runs; report sample counts, median, max and suitable distributions without reliability overclaim. Use conservative generated allocations for P14 and no system-wide pressure. RSS provides sampled enforcement only; exact MPS remains unobservable externally unless supported evidence establishes otherwise. No persistent service, launchd, actual model/MPS, Owner activation, archive access, or indexing.

The next architecture return must include the complete experiment matrix, interpreter identity, topology/lock/process observations, native-block watchdog result, repetition data and failures, production-protocol proposal and acceptance matrix, rejected options, executable CP04 plan, expanded read-only CP05 mapping, and exact Git commit/tree.

## VIP-RUL-397 prototype amendment — independent Guardian

RUL-397 rejects the worker-side Python watchdog as sole orphan defense after generated native-block evidence delayed termination. The worker-held resource lock remains mandatory. A generated Guardian that is direct worker parent/reaper is the revised model-free candidate; Controller takeover after Guardian failure must verify an isolated process-group identity. Before Waves B–E continue, run and document G01–G10: Guardian before worker startup, Guardian loss during native construction/inference and idle, Controller death before Guardian readiness, combined Controller+Guardian death, stale/incorrect worker identity, concurrent stop requests, replacement-vs-cleanup and zero-survivor shutdown. G06 must preserve exclusive worker ownership if the processes both die; document any orphan and safe recovery boundary without falsely claiming universal prevention. No automatic construction before the Guardian's monitoring relationship is established.

Wave B admission and Wave C scheduler semantics have initial generated results in `docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul396-wave-a/`. P03–P08 fixture is single-process semantics only. Continue P09/P14/P15/P17 and integrated repetitions only after G01–G10 are satisfactory. Production implementation remains unauthorized.

## VIP-RUL-397 A3 lifecycle amendment (2026-12-19)

The standalone Python worker EOF watchdog is rejected as sole orphan protection because a generated GIL-held native operation prevented Python watchdog progress until return. The revised model-free experiment is an independent Guardian as direct worker parent/reaper, worker-held resource lock, and a single construction gate requiring Guardian monitoring readiness. The Controller may take over after Guardian loss only after verifying the generated worker process identity and isolated process group; clients have no termination authority.

Mandatory G01–G10 smoke tests and repeated selected cases are recorded in `docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul397-guardian-a3/`. G01–G10 smoke assertions passed. G03 Guardian loss during native inference-like blocking, G05b Controller death after worker lock/readiness but before construction, and G09 replacement/cleanup handoff each passed 20/20; see raw iterations and medians/maxima in the evidence packet. G06 shows the accepted failure boundary: simultaneous Controller and Guardian termination leaves a worker orphan, but its resource lock stays held and denies a replacement. No universal orphan-prevention claim is allowed. G07 verifies refusal of an unrelated PID in generated PID/token conditions only; a production-supported identity primitive remains unresolved.

After satisfactory A3, proceed directly with already authorized Waves B–E. This does not authorize CP04 production code, persistent services, launchd, EG2/MPS, downloads, protected media, Owner activation, or indexing.

## VIP-RUL-398 permanent requirements and continuation

RUL-398 accepts Guardian A3 within its generated scope and authorizes Waves B–E plus G06-R1–R7. Add permanent requirements:

- **CP04-R01 `COMBINED_SUPERVISOR_FAILURE_RECOVERY`:** next ordinary startup should recover a verified orphan without requiring Owner PID inspection/termination. Establish prior Controller and Guardian are inactive, supported worker identity and ownership, exclusive recovery ownership, unrelated-process safety, and confirmed old-worker termination before replacement construction. If identity/ownership is uncertain, fail closed with an actionable diagnostic. Never authorize termination from PID file, token, command-line substring or stale socket alone.
- **CP04-R02 `PLATFORM_PROCESS_IDENTITY_AND_SIGNAL_AUTHORITY`:** evaluate direct-child wait/reap, PID plus kernel process-creation identity and its check-to-signal race, process groups, and supported OS supervision. PID/token/`ps` is generated-fixture evidence, not a production identity primitive. Do not claim atomic identity-bound signalling without an OS primitive that provides it. No persistent launch agent installation.

Run G06-R1 subsequent-start detection, R2 competing recovery, R3 unrelated live-process identity, R4 generated native-blocked orphan, R5 termination-confirmation failure, R6 exactly-one replacement after recovery, and R7 recovery-process death alongside independent B–E work. Continue B with compatible/incompatible release clients and a global lock; C with sustained fairness and queue cleanup; D with conservative RSS, all-phase emergency stop and malformed/partial/oversized/stalled framing while lifecycle monitoring remains live; E with integrated lifecycle/client/release interactions and broadened G08. CP04 topology selection and production implementation remain pending until combined failure and identity contracts are resolved.

### RUL-398 continuation checkpoint

The generated G06-R1–R7 result and Wave B/C/D observations are preserved under the campaign run's `prototypes/rul398-*` directories. Wave B demonstrated a shared lock across versioned runtime directories and a direct-child crash/reap fixture. C added a 60-request sustained fairness trace alongside the retained P03–P08 client fixture. D added bounded AF_UNIX malformed/partial/oversized/stalled input probes, an independent lifecycle tick, a small process-local allocation, and generated stop fixtures. These results do not close the integrated Wave E requirement: P14 does not establish a chosen product RSS ceiling, P15 remains a small process fixture, and the Wave B release negotiation is not end-to-end Desktop/MCP integration. Keep production process identity unresolved because a kernel start-time check followed by `kill(pid)` retains a check-to-signal race. Continue with Wave E and consolidate the full matrices before architecture disposition.

### Wave E initial trace

A first generated combined trace is preserved in `docs/agent-runs/2026-12-19-codex-personal-product/prototypes/rul398-wave-e/`. It combines concurrent clients, release mismatch, owner loss, transport interruption without replay, resource-lock exclusion and lock recovery. Both accepted requests lost their response stream on owner death; this accurately demonstrates an interrupted-request outcome, not successful recovery. The fixture does not implement one serialized worker or true Guardian integration, and it is one run. It does not satisfy final Wave E repetition or broad G08 stress.

The Wave E fixture now includes 20 concurrent generated stop-request races (two signalers, one direct-child worker), each ending with a terminal worker and released lock. It does not qualify full Controller/Guardian race behavior. Exact traces are retained in the Wave E packet.
