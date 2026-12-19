# CP04 Detailed Architecture Decision — Working Draft

> **Authority update — VIP-RUL-396:** CP04 design direction is accepted for model-free experimental development only. Production topology and implementation remain pending. This ruling supersedes the stale CP04 status lines below and in the preceding RUL-395 checkpoint.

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

## VIP-RUL-396 execution contract and evidence

### Ruling and topology gate

The leading experimental candidate is a lifecycle controller supervising one isolated model worker. The worker acquires and retains the exclusive model-resource lock before construction would begin. Controller and clients cannot release that lock; it becomes available only after worker teardown. A worker-side parent-death watchdog is a hypothesis that must be challenged with a generated native operation that prevents Python thread progress. If that fails, report the limitation and evaluate an independent watchdog/user-level supervisor; do not relabel a cooperative wait as equivalent. No topology is selected for production until mandatory ownership, termination, and recovery conditions are demonstrated.

Only one lifecycle authority may terminate the shared worker. Desktop/MCP clients may cancel their own request or report an unresponsive controller, but cannot directly kill shared execution. Worker recovery is separate from request replay: a dispatched request interrupted by worker death gets a typed terminal failure and is never automatically replayed. Never-dispatched queued requests survive only when their deadline is valid, client remains connected, emergency-stop is absent, replacement release is compatible, and old ownership has conclusively ended.

### Interpreter and fixture restrictions

Use `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` (Python 3.13.18, arm64), read-only. No dependency changes/downloads, model/MPS use, persistent service, launch agent, privileged configuration, Owner activation, archive path access, or folder indexing. Generated native fixture compilation may use the installed local toolchain only. Record compiler/interpreter identity and fixture hashes.

P11/P12 distinguish: (1) cooperative blocking baseline, (2) non-cooperative blocking while Python scheduling remains available, (3) generated native blocking that prevents Python watchdog-thread progress, (4) controller death during worker startup, and (5) controller death during active work. The worker lock must be acquired before each simulated model construction phase. Record process IDs/ancestry, lock holder, acquisition/readiness states, detection and termination timing, worker exit, lock handoff and recovery. A free lock does not prove process death; independently observe termination.

### Execution waves and extra cases

Run in dependency order, not numeric order:

| Wave | Cases | Decision |
|---|---|---|
| A — Ownership | P10, P11, P12, P18 | Topology gate; stop major scheduler/IPC work if ownership/termination fails |
| B — Admission | P01, P02, P09, P13, P16 | Race, crash, stale state and release safety |
| C — Client behavior | P03–P08 | Reuse, fairness, cancellation and disconnect |
| D — Reliability | P14, P15, P17 | Conservative generated RSS, emergency stop, protocol rejection |
| E — Integrated stress | Repeated selected P01–P18 | Race/lifecycle interactions |

Additional cases: P01-A multiple simultaneous clients; P10-A controller death before worker readiness; P10-B controller death with worker lock held; P11-A native blocking during construction-like phase; P12-A native blocking during inference-like phase; P13-A stale socket with live lock holder; P13-B misleading PID record; P15-A stop marker present before startup; P15-B marker removed before old worker teardown ends; P16-A old owner/new release race; P17-A partial frame then disconnect; P17-B stalled partial frame; P18-A shutdown with queued and active requests; P18-B independently verify zero survivors and lock availability.

Do deterministic smoke passes first. Repeat at least 20 times each for startup race, controller-death recovery and resource-lock handoff on the selected candidate. Preserve every failure. Report sample counts, median, maximum, and suitable timing distributions; do not treat small-sample p95 as production reliability. Add bounded stress only where a concrete risk is identified. P14 uses conservative generated allocations and records sampling interval, threshold detection latency, termination time and maximum overshoot; never create system-wide pressure. RSS sampling is not an absolute ceiling between samples. Exact MPS allocation is worker telemetry only unless independent supported measurement is established.

### Acceptance conditions for the decision packet

The architecture packet is eligible for topology disposition only when it contains all P01–P18 results plus extra cases, exact interpreter/compiler identity, process and lock ownership evidence, native-blocking watchdog findings, repeated distributions, every failure/inconclusive disposition, topology alternatives and rejected triggers, proposed protocol and acceptance matrix, executable implementation plan, expanded CP05 workflow map, and exact frozen Git commit/tree. Any native-blocking watchdog failure must be stated plainly and paired with a narrowly justified alternative. CP04 production implementation remains prohibited until a later explicit ruling.

## VIP-RUL-397 correction and experimental evidence (2026-12-19)

RUL-397 confirms RUL-385 as historical CP00 bootstrap authority but keeps CP00 closed under RUL-386. RUL-396 remains the governing CP04 execution authority, amended by RUL-397. Candidate B's worker-side Python EOF watchdog is rejected as sole orphan defense: the generated GIL-held C fixture delayed its watchdog until the 2 s native call returned in both P11/P12 cases (1.9932 s and 2.0016 s controller-kill-to-final observation). Preserve worker-held lock; do not spend effort trying to optimize this watchdog into a sole supervisor.

A minimal generated Guardian that is direct parent/reaper of the worker and watches the lifecycle controller is now the experimental candidate. Guardian owns the ordinary worker termination path; its controller may take over only if Guardian channel/process loss is detected, using the worker's isolated process group and verifying the target identity. Clients remain unable to kill the shared worker. The worker lock survives Controller death and is released only after Guardian `waitpid` confirms worker exit. Guardian-loss fallback passed two model-free smoke cases, one cooperative and one native-inference-like; failure model and process identity remain under qualification. No production topology is selected.

Durable generated fixtures and machine-readable raw results are in `prototypes/rul396-wave-a/`; exact artifact hashes are in that directory's `SHA256SUMS.txt`. Wave A Guardian run: 20/20 controller-death plus lock handoff cases passed (median 70.94 ms, max 71.72 ms), with separate pre-lock P10-A, native startup P11, native inference P12, Python-scheduling, and orderly P18 cases. No-replacement-before-exit and replacement-after-`waitpid` were observed. The process group used by fallback is experimental and not yet identity-safe against an unrelated/stale target.

Wave B P01/P02/P13/P16 generated AF_UNIX admission checks passed 20/20 barrier-synchronized simultaneous owner starts, shared identity, duplicate owner exclusion, live-socket preservation, stale socket recovery only after lock acquisition, stale PID ignore, private runtime modes and release mismatch. Wave C P03–P08 scheduler semantics passed: single worker identity reuse, fair order `a1,b1,a2,b2,a3`, queued cancellation, active result suppression, idle-client exit and active-client disconnect. This P03–P08 fixture is a single-process asyncio semantics model and does not establish independent Desktop/MCP process integration. Its P04 fairness failure and correction and the initial driver error are preserved in raw artifacts.

Current open matrix: P09, P14, P15, P17 and integrated E remain open; RUL-397 G01–G10 are mandatory before proceeding to the remaining waves. G02/G03 must test Guardian death during native construction/inference while the controller detects and terminates the worker; G06 must characterize simultaneous controller+Guardian death without duplicate ownership or unsafe cleanup; G07 must test stale/incorrect process identity without killing an unrelated process; G08 concurrent termination, G09 replacement race and G10 zero Guardian/worker survivors also remain open. No MPS exact allocation claim. No real model, persistent service, launchd job, privileged configuration, archive media or indexing.

## VIP-RUL-397 A3 completion — Guardian lifecycle qualification (2026-12-19)

G01–G10 were executed in the qualified Python 3.13.18 arm64 interpreter using generated disposable subprocesses only. The durable source, final raw result, repeated per-iteration JSON, harness-disposition note and SHA-256 manifest are in [RUL-397 Guardian A3 evidence](prototypes/rul397-guardian-a3/README.md). The prototype now gates construction on the sequence Controller admission → Guardian readiness → worker lock/readiness → Controller identity confirmation → Guardian confirmation that monitoring is ready → construction permission. A mismatched identity makes Guardian reap its own actual child; no signal is sent to the presented PID.

The corrected G01–G10 smoke matrix passed its recorded case assertions. G03 Guardian loss during generated native inference-like blocking, G05b Controller loss after worker lock acquisition but before construction, and G09 replacement-versus-cleanup handoff each passed 20/20 iterations. Timings are Controller kill/loss to the recorded independent process/lock observation, measured with `time.monotonic_ns()` in one host session: G03 median 9.976 ms, maximum 14.897 ms; G05b median 3.214 ms, maximum 3.241 ms; G09 median 86.187 ms, maximum 91.149 ms. These are small model-free samples, not production latency or reliability estimates.

G06 explicitly observed the worker surviving simultaneous Controller and Guardian termination. Its worker-held resource lock remained busy and a replacement contender was denied; only the generated harness then terminated the orphan and verified lock release. This is a residual failure boundary, not universal orphan prevention. G07 rejected a stale/unrelated PID at Guardian and preserved the unrelated `/bin/sleep`; its PID/token and `ps` identity checks remain prototype evidence, not an accepted production identity primitive. G08 recorded one termination through the Guardian STOP/EOF teardown path; it is a bounded idempotence smoke, not broad concurrent-signal stress. All harness failures/inconclusive samples and whether terminal output was raw or reconstructed are disclosed in the A3 evidence folder.

RUL-397 requires the remaining already-authorized waves after satisfactory A3. CP04 production implementation remains unauthorized. Next: finish P09, P14, P15 and P17; integrated Wave E and the outstanding P01–P18/extra-case matrix; complete protocol, production acceptance matrix and implementation plan; continue CP05 read-only mapping. Do not claim actual Desktop/MCP independent-process integration, EG2/MPS termination, external MPS accounting, or production-grade macOS process identity.

## VIP-RUL-398 correction — combined-supervisor recovery and platform identity

RUL-398 accepts the RUL-397 Guardian A3 model-free evidence within its stated limits and authorizes continued Waves B–E plus the generated G06-R1–R7 recovery extension. It assigns permanent requirements CP04-R01 `COMBINED_SUPERVISOR_FAILURE_RECOVERY` and CP04-R02 `PLATFORM_PROCESS_IDENTITY_AND_SIGNAL_AUTHORITY`.

CP04-R01 requires ordinary subsequent startup to investigate a safely recoverable verified orphan: establish both prior supervisors are inactive; establish the surviving worker belongs to the old VIP ownership instance using a supported platform mechanism; ensure only one recovery contender owns recovery; never terminate an unrelated process; confirm old worker exit before replacement construction. Fail closed with actionable diagnostics where identity or ownership cannot be established. PID files, command-line substrings, tokens and stale sockets alone never authorize a kill. The Owner must not have to inspect PIDs or terminate workers manually.

G06-R1–R7 cover subsequent-launch orphan detection, two recovery contenders, stale identity pointing at an unrelated live process, a verified native-blocked orphan, termination-confirmation failure, exactly-one replacement after successful recovery, and recovery-process death. These may proceed alongside B–E. G06’s lock exclusion is necessary but not sufficient for ordinary-use recovery.

CP04-R02 requires a read-only comparison of direct-child handles/waitpid, process creation identity, process groups, and supported OS supervision. Consider PID reuse and the check-to-signal interval explicitly. The current generated `ps`/PID/token checks are prototype test controls only. A pre-signal identity read does not establish atomic identity-bound signalling. Do not install persistent launch agents; a temporary generated experiment or documented design comparison is allowed.

Remaining matrix: B includes compatible/incompatible release clients and one global worker lock across release-specific runtime directories; C must demonstrate round-robin fairness under sustained competing demand and avoid stranded queue capacity; D includes RSS violation, emergency stop across phases, malformed/partial/oversized/stalled frames without blocking lifecycle monitoring; E combines client concurrency, owner loss, cancellation, emergency stop, release mismatch and active/queued shutdown. Expand G08 beyond its narrow STOP/EOF smoke. CP04 production topology and implementation remain pending.

## VIP-RUL-399 — evidence corrections and remaining decision boundary

RUL-399 supersedes any broader interpretation above: P14 is partial, P15 runtime stop injection is NOT_OBSERVED, P17 is a component pass, and Wave E/G08 are component evidence only. The required integrated cases E01–E12 are the acceptance checklist. No existing artifact demonstrates the full Controller–Guardian–single serialized worker–two client topology. In particular, Wave E's owner is itself the socket service, its per-request sleeps execute in independent handlers, and its lock-holder is a separate test child; it cannot be counted as the integrated architecture.

### Process ownership disposition

The evidence supports one safe ordinary termination authority while its parent relationship is live: Guardian directly owns/reaps its worker; a live Controller can request Guardian action; the worker-held global lock prevents replacement until worker exit. `waitpid` establishes/reaps a direct child, while `proc_pidinfo` start time and `kqueue NOTE_EXIT` only observe identity/exit. A later PID-based signal after such observation still has a check-to-signal reuse race. Once both supervisors are dead, the next launcher is not the worker's parent and cannot safely reap it. The G06 recovery fixture's PID/token checks therefore establish feasibility only under controlled conditions, not production-safe termination authority.

No production topology is selected on this evidence. A Guardian topology with fail-closed subsequent-launch recovery avoids killing an unrelated process and preserves lock exclusion, but does not meet seamless recovery: a surviving orphan can block service pending a user-visible actionable refusal. launchd remains an alternative requiring a contract demonstration that its user-level job owns and cleans up the complete descendant set; neither its presence nor its PID tracking alone proves this. Do not install a persistent job to test it. The critical open contract is an OS-supported ownership/termination primitive that remains valid after both application supervisors die, or acceptance of the explicit fail-closed availability limitation by the Architect.

### CP04 acceptance matrix reconciliation

| Evidence family | Current disposition under RUL-399 | Remaining gap |
|---|---|---|
| P01–P08 | Component/generated evidence in RUL-396/398 records | Not integrated with real two-client IPC and Guardian topology |
| P09 | Direct-child crash/reap component PASS | Not a complete worker service crash path |
| P10–P13, P16, P18 | Guardian A3 / recovery support with stated boundaries | Combined supervisor death leaves orphan; process identity is not production-safe |
| P14 | PARTIAL (`ru_maxrss` allocation observation) | No independent RSS sampler, threshold trigger, termination or overshoot evidence |
| P15 | Runtime test NOT_OBSERVED | Must inject stop into actual generated worker during construction-like, inference-like, and idle phases |
| P17 | AF_UNIX framing/stall component PASS | Not integrated service protocol qualification |
| G01–G10 | Accepted with limits by RUL-398 | G06 residual remains; G08 component only |
| Wave E / G08 extension | PARTIAL / component PASS | No unified serialized worker/Guardian lifecycle; no complete E01–E12 execution |
| E01–E12 | NOT_RUN as an integrated matrix | Build one generated coherent lifecycle, or report exact infeasible cases |

### CP05 read-only capability mapping (source inspection only)

- **CLI single source:** `src/vip_fvs/cli.py` defines `index-local --source ... --index-root ...` (lines 1032–1047) and dispatches it through `_index_local_product` (around 2126 and 2495). It is a command interface, not a Desktop folder acquisition flow. `index-multi` takes an existing manifest and is explicitly fake-embedder/synthetic-only (1049–1065).
- **Selection command:** `source-select` records literal ROOT/RELATIVE pairs to a proposal JSON (1068–1077; dispatch 2985; handler 2812). Its help explicitly says it does not inspect the sources. No filesystem picker is provided by this CLI command.
- **Batch/library path:** `cli_personal_local_library.py` describes a trusted composition adapter over published snapshots and existing artifacts. `batch-run` is refused when consent-to-attempt binding, observed producer progress events, or verified producer resume are missing (parser near 161; refusal near 193–203). It does not initiate arbitrary folder scans or video generation. No batch-run was executed.
- **Desktop:** `IndexManagerWorkspaceView` in `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift` (line 367 onward) provides refresh/status and only an explicitly authorized synthetic reconcile/resume action. `BridgeContracts.swift` defines `index_manager` and `index_manager_reconcile` with empty argument sets and returns index state/counts; `VIPDesktopApp.swift` bridge methods likewise send empty arguments (1400–1405). Settings expose `allowedInventoryRoot` as a text field (around 5264), not a folder picker. Targeted search found no `fileImporter` or `NSOpenPanel` flow in these Desktop sources.
- **MCP:** `mcp_server.py` consumes source-manifest paths at server startup (around 271–282); the inspected `mcp_tools.py` handlers are read-only. No MCP tool accepting a new folder and initiating indexing was observed. This mapping does not prove the absence of every possible alternate entry point.
- **Reusable foundation:** existing multi-source manifest/index and personal-local snapshot/search code provides source identity, immutable provenance, digest/revision checks, and querying of prepared artifacts. It does not yet provide the end-to-end selected-folder → safe inventory → resumable generation workflow needed by CP05.

This was source-only inspection. No user folder was selected, opened, scanned, or indexed; no media or index state was changed. The mapping is ready to inform CP05 design, but CP05 implementation remains governed by its later package.

#### RUL-399 P14/P15 generated follow-up

A disposable process probe is preserved at `prototypes/rul399-resource-stop/`. Its parent sampled a direct child with macOS `ps` every nominal 5 ms and independently terminated it after a generated 32 MiB RSS threshold was crossed; the observed child RSS reached 88,096,768 bytes before SIGTERM. Parent `wait()` then confirmed child exit. This is a narrow P14 generated enforcement demonstration and shows meaningful sampling overshoot; it is not a hard memory ceiling, MPS accounting, or production limit. The same probe injected SIGTERM after explicit construction, inference-like and idle phase markers; all three direct-child waits confirmed exit (one sample per phase). No native model was present. See its README and raw result for limits and reproducibility.

These additions close only the generated component gaps P14/P15. They do not complete E01–E12 or resolve CP04-R01/R02. RUL-399's coherent integration remains NOT_OBSERVED, so no production topology recommendation is evidence-ready.

## VIP-RUL-400 — bounded failure model and convergence

RUL-400 refines RUL-398/399: ordinary individual failures must recover automatically; simultaneous Controller+Guardian death may preserve exclusivity and fail closed rather than promise uninterrupted availability. This is an explicit bounded availability trade-off, not a claim that G06 recovery is qualified. Never signal an uncertain process. If old termination is unconfirmed, do not admit a replacement. A clear user diagnostic and bounded retry are required; ordinary operation must not require Terminal, PID inspection, sudo or manual process management. A full OS-supervision/launchd experiment is deferred, and persistent OS supervision is not authorized.

The independent Guardian remains the leading conditional topology: Controller owns IPC, fair scheduling, admission/resource monitoring; Guardian is the direct worker parent and owns normal terminate/wait/reap; one worker owns the global resource lock for its full lifetime. Guardian death while Controller survives remains a mandatory safe-authority path: controlled prototype identities may be used for experiments, but production must establish its signal authority or fail closed. The combined-failure exception cannot justify unsafe PID signalling in the single-supervisor case.

RUL-400 accepts the RUL-399 generated P14/P15 components with limits as recorded above, and releases CP05 detailed architecture design in parallel with final CP04 integrated E01–E12. Once E01–E12 and mandatory invariants are evaluated, freeze the prototype, select the smallest justified topology, record residual limitations and submit the implementation plan; add no new experiment families absent a new invariant-threatening defect.
