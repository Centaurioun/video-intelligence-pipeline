# CP04 Detailed Architecture Decision — Working Draft

**Authority:** VIP-RUL-395 detailed design and model-free prototype authorization. This document is a design investigation, not a production approval. Prototype evidence will be appended without upgrading generated results to live-model claims.

## Six-cycle decision context

See the executable plan [CP04 model-owner architecture and prototype plan](../../superpowers/plans/2026-12-19-vip-cp04-model-owner-architecture-and-prototype.md) for the full six-cycle record. RUL-395 corrects the preliminary architecture: a single process that owns and executes native inference cannot be assumed to supervise its own blocked call. A separate controller improves termination, but a child may outlive it unless the worker itself has an independent parent-death path and owns the exclusion lock until actual death.

## Process topology candidates

| Topology | Orphan prevention | Blocked native termination | Cost | Decision |
|---|---|---|---|---|
| Threaded model inside socket owner | Owner death releases resources | Weak: owner thread can block | Low | Reject as insufficient |
| Existing client controller + model child | Child can be killed by live controller | Good while controller lives | Low | Reject alone: controller crash may orphan child after lock release |
| Per-user owner controller + separate model worker, worker-held resource lock and independent parent-death watchdog | Lock stays held until worker exits; watchdog can observe parent death | Controller can terminate blocked worker | Moderate; platform mechanism needs generated proof | Lead prototype hypothesis |
| OS user service/watchdog around owner+worker | Can provide an independent reaper | Stronger if OS supervision contract is verified | Highest; platform lifecycle/configuration complexity | Reserve if previous topology fails |

The lead hypothesis is not accepted until P11/P12 demonstrate owner death during generated blocked operations, and P18 verifies zero survivors plus lock release order. A user-level watchdog that is itself unsupervised just moves the orphan boundary; process ancestry and lock ownership must be explicit.

## Ownership and admission

A per-user owner serializes access to one model worker. The worker, not only the controller, holds the resource-exclusion lock for its whole model lifetime. Owner readiness is published only after worker identity, release ID and lock acquisition are verified. A client never becomes owner implicitly. Owner startup uses atomic lock acquisition and readiness response. Stale socket cleanup requires proving there is no live lock holder and no matching owner process identity; PID file age or PID alone is not proof. Any uncertainty returns a bounded actionable refusal and preserves the socket/lock.

When the owner dies, the worker watchdog must terminate the worker even while generated inference is blocked. Until the worker actually exits and the OS releases its lock, no replacement owner may load. If the owner is alive but unresponsive, an independent client-side lifecycle controller can request termination; authority and lock ownership must remain explicit. The prototype must compare a separate supervisor process with a worker-side parent-death watcher on the supported macOS target. Linux-only `prctl` behavior is not accepted as macOS evidence.

## Requests and cancellation

One bounded FIFO with per-client round robin; finite queue length and per-request deadlines. States: queued → dispatched → running → completed|failed; queued may transition to cancelled; running may transition to cancellation-requested and then completed-suppressed, cancelled, failed, or timed-out. Queue-full and version mismatch return typed refusal. No artificial user lifetime cap.

- Queued cancel removes before dispatch.
- Active cancel suppresses the reply. It signals cooperative cancellation when available; if the native call does not cooperate, a bounded watchdog may terminate the worker, fail that worker's active request and reinitialize once after confirmed teardown. Other clients' queued work is retained only if the contract can safely resume; otherwise fail it explicitly.
- Emergency stop prevents admission immediately and asks controller to terminate the worker for active, constructing or idle states. Claim no instantaneous stop until measured.

## Resource monitoring

Controller samples worker RSS on an independent timer during startup, inference and idle. Investigate supported macOS memory-pressure notifications and record their granularity. Worker-reported MPS allocation is a diagnostic after-operation signal, not independent continuous enforcement; exact externally measured MPS allocation remains NOT_OBSERVED unless supported API evidence exists. P14 generated allocation exercises RSS limit action. If sample interval and termination grace cannot bound total overshoot, report that as a design limit. Start with transparent resource controls, not fixed tuning values inferred from a synthetic fixture.

## IPC and release compatibility

Unix-domain socket under private per-user runtime directory; same-user peer validation; explicit versioned bounded frame format; request correlation, deadline and release identity; strict operation allowlist; no path/code/executable payloads; no TCP/cloud/database. Reject malformed/oversized messages before queue admission. Stale socket recovery is lock- and identity-based.

Every client and owner resolves one immutable CP02 release per process. Owner advertises its release identity and protocol. On mismatch, fail closed and require clients to reconnect to an owner compatible with their pinned release. Simplest update proposal: retain the current owner while pinned clients remain connected, reject new incompatible clients, drain after last disconnect, then launch one owner from the new selected release. If two release versions cannot coexist while sharing the same model path, never start parallel owners.

## Rejected alternatives and reconsideration triggers

- Desktop- or MCP-hosted owner rejected: one interface's presence/configuration would become a prerequisite for the other.
- Thread-only ownership rejected pending blocked native termination evidence.
- Existing single global lock without broker rejected: it prevents concurrent model loads but does not provide two independent clients fair access to one resident worker.
- Redis, databases, TCP and container orchestration rejected: no demonstrated need and they enlarge the local product runtime.
- launchd user service deferred: reconsider only if owner/watchdog parent-death, stale-socket or crash recovery cannot be made reliable with temporary per-user processes, or if supported platform resource monitoring requires OS supervision.
- Separate Python environments deferred: CP02-F01 accepted current combined environment as qualified local candidate; no actual incompatibility established.

## Preliminary CP05 source findings (read-only)

- Desktop already has a `Video Library` catalog, paging/filtering, preview and play surfaces ([LibraryWorkspaceViews.swift](../../../apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift), `WorkspacePresentation.swift`); this is not evidence of folder selection or indexing UI. Targeted search for `fileImporter`, `NSOpenPanel`, security-scoped bookmarks and folder indexing found no matching flow in `apps/macos` sources.
- `personal_local_library_snapshot.py` defines closed immutable manifests bounded by member count and artifact/window/vector sizes. `cli_personal_local_library.py` composes snapshot publish/inspect/preview/query and batch operations from preexisting member artifacts and authorization records; it does not scan a user-selected video folder or create those video generations itself.
- `personal_local_library_search.py`, `personal_local_library_session.py` and `personal_local_library_artifacts.py` operate on the published snapshot and authorized search session. They preserve source revisions, digests, compatibility identity, and authorization. This is reusable multi-source snapshot/search infrastructure, but not the requested folder-to-index acquisition workflow.
- `experiments/persistent_local_index` is generation-oriented: immutable `GenerationSpec` and manifest/provenance, SQLite/vector artifacts, writer locks, and generation reuse/search. Its tested indexed-generation contract is separate from building a general user-library lifecycle around arbitrary selected folders.
- Existing admitted C11 sample data, ordinary personal libraries, and historical pilot/scientific benchmark artifacts are distinct. RUL-395 explicitly removes scientific pilot admission ceremonies as a prerequisite for ordinary user-created libraries while retaining deterministic source identity, integrity, provenance and immutable sources.
- No source-folder picker, security-scoped bookmark lifecycle, multiple-library UI or new-folder indexing was observed in this targeted source review. It is not an exhaustive negative proof. No folder was opened or indexed.

## Pending prototype evidence

### First model-free lifecycle probe

An ephemeral Python 3.14.9/macOS probe (`/tmp/vip_cp04_lifecycle_probe.py`) used generated multiprocessing workers, a socketpair control channel, a separate watchdog thread and an OS `flock` held by the worker for its full lifetime. Each scenario ran under a unique `TemporaryDirectory`; no persistent socket/service or repository product code was created.

| Experiment | Observation | Evidence limit |
|---|---|---|
| P11/P12 combined: generated worker blocked during fake construction/inference while controller is killed | Resource lock was held during blocked work. Live-controller bounded termination exited the worker (`SIGTERM`, exit -15) and lock became acquirable. In abrupt-controller test, controller was `SIGKILL`ed (exit -9); worker's separate watchdog observed control-socket EOF, used `os._exit(70)`, and lock became acquirable within the 3 s bound (observed ~0.02 s). No surviving generated worker was observed. | One fake blocked phase represents both construction and inference. It does not model native calls, MPS, a production Unix listener, owner discovery, controller takeover, or macOS memory-pressure APIs. Single run per path; no reliability rate claim. |
| P18 narrow shutdown/lock-order check | The same observations show lock release followed confirmed worker exit in the exercised paths. | Not a full bounded service shutdown, multi-client drain, or repeated stress qualification. |

This supports the lead topology for further generated experiments: keep the model worker as lock holder; controller supervises and can terminate it while alive; a separate worker watchdog exits the worker if the controller's control channel closes. The watchdog must not release the lock on mere controller death; the OS releases the worker-held lock only when the worker actually exits. On the supported macOS build, validate signal/pipe behavior and process identity under the exact production interpreter before adopting this mechanism. If Python finalization or native code can prevent the watchdog thread from running, prefer a lower-level independent mechanism or reject the topology; do not assume this prototype covers that case.

P01–P10, P13–P17 and full P18 remain `NOT_RUN`. No production IPC server or app service exists. CP05 implementation and actual indexing remain unauthorized.
