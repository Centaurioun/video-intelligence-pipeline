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
