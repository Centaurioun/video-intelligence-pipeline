# VIP-ANTIGRAVITY-BOOST-01: Independent Concurrency, Process Lifecycle, and Ownership Architecture Research

- **Assignment ID:** `VIP-ANTIGRAVITY-BOOST-01`
- **Role:** Independent Principal Software Architect (Swift Concurrency, macOS Application Architecture, Subprocess Supervision, IPC, Linearizable State Machines, Concurrent Resource Ownership, Deterministic Concurrency Verification)
- **Repository:** `https://github.com/Centaurioun/video-intelligence-pipeline`
- **Target Branch:** `codex/vip-uni-c03-impl-033-20261213`
- **Immutable Research Baseline (Rejected Gen-3 Candidate):** `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`
- **Candidate Tree SHA:** `40926d236c09ec751d6f327bc38078c7ce319cb1`
- **Research Mode:** Strictly read-only source and historical investigation with authorized documentation-only Draft PR publication. No product source or tests were modified; no VIP processes, Python children, operational tests, media accesses, or model/provider calls were executed; no other investigators' branches or PRs were inspected prior to freezing these conclusions.

---

## Epistemological Legend

Throughout this report, claims are explicitly classified into six categories:

| Tag | Meaning |
| :--- | :--- |
| **[VERIFIED-SOURCE]** | Directly observed by reading exact source code, git commits, trees, or manifests at `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (or named ancestor commits). |
| **[DOC-GUARANTEE]** | Officially documented API, language, OS, or Swift Evolution specification guarantee. |
| **[RESEARCH]** | Published peer-reviewed concurrency/systems literature. |
| **[INFERENCE]** | Logical deduction from verified source code and documented runtime semantics (e.g., source-level interleaving counterexamples — **not** claimed as observed runtime incidents). |
| **[ASSUMPTION]** | Unverified runtime, OS-environment, or child-process behavior noted as a boundary condition. |
| **[PROPOSED]** | Architectural design, state machine, or verification requirement proposed by this investigation. |

---

## 1. Executive Summary

An independent, adversarial architectural investigation of the Video Intelligence Pipeline (VIP) macOS desktop Swift–Python bridge at rejected candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`) **confirms the primary generation-custody race counterexample** and identifies **14 verified source-level defects (V1–V14)** plus **2 hypothetical/platform-dependent hazards (H1–H2)** in `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`.

### Key Findings

1. **Primary Generation-Custody Race Confirmed (V1) and Escalated (V2, V3) [VERIFIED-SOURCE / INFERENCE]:**
   - In `PythonBridge.recoverAfterDrainTimeout()` (`VIPDesktopApp.swift:1037–1048`) and `PythonBridge.quarantineIfCorrupt()` (`VIPDesktopApp.swift:1061–1081`), there is no exclusive per-generation recovery owner and no generation check on `clearActiveConfiguration()` (`1104–1109`) or `operationOwnership.reconcileChildExit()` (`1371–1383`).
   - Worse, `ProcessBridgeChildController.interruptAndWait(timeout:generation:)` (`81–95`) returns `true` when `expectedGeneration != currentGeneration` (`85`). A delayed recovery caller for Generation A therefore observes `exited == true`, skips `cleanupAfterExit(generation: A)` (leaving replacement Child B alive), and unconditionally wipes bridge-level configuration, response-buffer state, and ownership state — reporting `.stopped` while Child B remains alive in the OS and controller (**V1**).
   - Two additional escalations occur on the same paths: (a) if the delayed caller reads `currentChildGeneration()` (`1038`) after the first caller cleared it, it passes `generation: nil` into `interruptAndWait(generation: nil)`, bypassing `if let expectedGeneration` (`85`) and **actively killing healthy replacement Child B** (**V2**); and (b) in `quarantineIfCorrupt` (`1066`), `guard generation == currentGeneration else { return }` evaluates `nil == nil` as `true`, and line `988` passes unlocked `currentChildGeneration()` instead of the bound local `generation` (**V3**).
2. **Two Additional Critical/High Production Defects Discovered Beyond Prior Remediation Scope [VERIFIED-SOURCE]:**
   - **V13 (CRITICAL — Legacy Playback Unconditionally Kills Healthy Bridge):** `src/vip_fvs/bridge.py:484–489` explicitly supports both legacy `{"occurrence_id"}` and aggregate `{"occurrence_id", "source_revision_id"}` for `source_identity_playback`. However, `exchangeOnController` (`VIPDesktopApp.swift:1026–1033`) unconditionally demands `source_revision_id` for *every* `"source_identity_playback"` call. Both `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`898–900`) and live production UI `DiscoveryModel` library playback (`2211–2213`) omit `source_revision_id`, causing `BridgeError.invalidPayload` -> `isBridgeCorruption == true` (`1085`) -> `quarantineIfCorrupt` -> **termination of a completely healthy Python child**.
   - **V14 (HIGH — Presentation Invalidation Permanently Closes Admission on Healthy Child):** Calling `bridge.invalidatePresentation()` (`1577, 1584`) while `withConfigurationBoundExchange` (`955–1002`) is executing causes `finishExchange` (`978`) to throw `BridgeError.staleOperation`. Because `.staleOperation` is absent from `isNonCorruptOperationError` (`1094–1102`), line `996` executes `finishTransition(..., configuration: nil, childRunning: true, success: false)`, setting `admissionOpen = false` and `shutdownState = .unresolved` on a healthy running child (`1282–1287`).
3. **Structural Root Cause Across Three Remediation Generations [VERIFIED-SOURCE]:**
   - Removing the serial `DispatchQueue` in Generation 2 (`46c43274`) without introducing a single authoritative state machine split bridge lifecycle authority across **three independent, uncoordinated locks** (`ProcessBridgeChildController.lock`, `PythonBridge.stateLock`, `BridgeOperationOwnership.condition`) holding **three copies of `activeConfiguration`**, **three copies of `generation`**, and **two copies of `childRunning`**. Avoiding AB-BA deadlocks by dropping each lock before acquiring the next destroyed linearizability and created multi-step TOCTOU windows that three incremental patch generations could not close.
4. **Recommended Architecture — Option F (Hybrid B + D) [PROPOSED]:**
   - Consolidate all lifecycle custody into **one pure-value `BridgeLifecycleStateMachine`** protected by a **single `NSCondition`** with non-optional monotonic `GenerationID`, exclusive per-generation `RecoveryOwner`, sticky `pendingStop`, and explicit separation of `(childExited, activeExchange)` and `presentationEpoch`.
   - Encapsulate each spawned OS child inside an **immutable per-generation `ChildSession`** owning its `Process`, `Pipe`s, `responseBuffer`, `requestCounter`, and a single pre-launch `terminationHandler` feeding a multi-waiter `ExitLatch`.
   - Isolate all blocking pipe I/O and waits onto a **dedicated non-cooperative I/O worker** (eliminating Swift cooperative thread-pool starvation V7), replace legacy `FileHandle.availableData` with throwing `FileHandle.read(upToCount:)` (eliminating uncatchable `NSFileHandleOperationException` crashes V5), suppress `SIGPIPE`, and defer pipe `close()` until `.stopped`.
   - Decouple **operation-specific payload validation** above **protocol framing/transport** (eliminating V13 and V14). Zero external dependencies; full macOS 14 / Swift 6.0 compatibility; preserves all legacy and aggregate operations without replay or duplicate lease debits.

---

## 2. Repository and Evidence Verification

All repository metadata, commit SHAs, tree SHAs, ancestry, and target branch refs were independently verified in a clean, isolated research checkout via read-only `git` commands (`git rev-parse`, `git cat-file`, `git show`, `git diff --stat`, `git fetch --prune origin`).

### 2.1 Immutable Baseline & Ancestry Verification [VERIFIED-SOURCE]

| Milestone / Role | Expected Commit SHA | Observed Commit SHA | Observed Tree SHA | Observed Parent SHA | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Rejected Candidate (Gen 3)** | `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` | `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` | `40926d236c09ec751d6f327bc38078c7ce319cb1` | `46c43274a01526a862cd77721b0e4daae13135e2` | **EXACT MATCH** |
| **Immediate Predecessor (Gen 2)** | `46c43274a01526a862cd77721b0e4daae13135e2` | `46c43274a01526a862cd77721b0e4daae13135e2` | `c0d0c640ac5d4852234ca62a6857830fdab74b3d` | `4e3a21543f158d992fc753a06d672075444eaab7` | **EXACT MATCH** |
| **Generation-1 Candidate** | `4e3a21543f158d992fc753a06d672075444eaab7` | `4e3a21543f158d992fc753a06d672075444eaab7` | `295895653962af22527fe6f81a8be7bb29984661` | `0b05a9447904116b407142be100eb3bec0abfb23` | **EXACT MATCH** |
| **Original C03 Checkpoint** | `0b05a9447904116b407142be100eb3bec0abfb23` | `0b05a9447904116b407142be100eb3bec0abfb23` | `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5` | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | **EXACT MATCH** |
| **Accepted Unified Portfolio Baseline** | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca` | `a9ec4107642e70f7caa020fc7fb009af870a1377` | **EXACT MATCH** |
| **Accepted Governance Checkpoint** | `00e3bd739760930a7342639f94c6fa014de3cb61` | `00e3bd739760930a7342639f94c6fa014de3cb61` | `742d5bb71961919bb1a727ad131db6e78fd07145` | `9465c1cc5e92441810660e1d8d7c10f1ab62c176` | **EXACT MATCH** |

- **Remote Origin:** `https://github.com/Centaurioun/video-intelligence-pipeline.git`
- **Target Branch Verification:** Both local `codex/vip-uni-c03-impl-033-20261213` and `origin/codex/vip-uni-c03-impl-033-20261213` resolve identically to `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`. The target branch has not moved.
- **Changed Surface (`a25fca9b..5efbfefa`):** Exclusively two files:
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (+1192 / -117 lines)
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` (+953 lines; 49 `func test` methods)
- **Package Manifest (`apps/macos/VIPDesktop/Package.swift`):** `swift-tools-version: 6.0`, `platforms: [.macOS(.v14)]`, zero external package dependencies.
- **Python Bridge (`src/vip_fvs/bridge.py`):**
  - Single-threaded sequential NDJSON stdio loop (`run_stdio`, lines `793–818`): reads one line, dispatches synchronously, writes one JSON response line, flushes.
  - `_search_personal_local_library` (`703–753`) calls `session.execute_authorized_query` (`718`), consuming a **non-refundable durable aggregate lease debit** per C02 design (`docs/superpowers/specs/2026-12-13-vip-r279-multi-source-personal-local-library-design.md`). Therefore, automatic query replay after uncertain execution or bridge error is strictly prohibited.
  - `_source_identity_playback` (`484–489`) accepts both legacy `{"occurrence_id"}` and aggregate `{"occurrence_id", "source_revision_id"}`.

---

## 3. Current Architecture and Ownership Diagrams

At `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`, the desktop bridge coordinates across four Swift-side authorities and one Python child process without a unified lock or state machine [VERIFIED-SOURCE]:

```mermaid
flowchart TB
    subgraph UI["@MainActor DiscoveryModel (VIPDesktopApp.swift:1387-2321)"]
        DM["startupContextID, activePersonalLocalSearchID,\nisWorking, personalLocalLibrarySearchCapability"]
        PBC["PythonBridgePersonalLocalDiscoveryClient (514-575)"]
    end

    subgraph CoopPool["Swift Cooperative Thread Pool (Task.detached — Blocking Hazard V7)"]
        C1["Caller 1: run / searchPersonalLocalLibrary / stop"]
        C2["Caller 2: competing stop / start / run"]
    end

    subgraph Bridge["PythonBridge (@unchecked Sendable, 757-1152)"]
        SL["Authority 2: stateLock (NSLock)\n- activeConfiguration (Copy #2)\n- activeChildGeneration (Copy #2)\n- responseBuffer + responseBufferGeneration (Copy #3)\n- requestCounter (UNPROTECTED)"]
        BOO["Authority 3: BridgeOperationOwnership (1206-1384)\ncondition (NSCondition)\n- activeExchange, activeTransition\n- presentationGeneration, admissionOpen\n- childRunning (Copy #2), unresolved, terminalChildExited\n- activeConfiguration (Copy #3), shutdownState"]
        CTRL["Authority 1: ProcessBridgeChildController (18-105)\nlock (NSLock)\n- process, input, output, stderrPipe\n- launchConfiguration (Copy #1)\n- generation (Copy #1)"]
    end

    subgraph Child["Child OS Process (src/vip_fvs/bridge.py)"]
        PY["Single-threaded sequential NDJSON stdio loop\n(1 request -> 1 response; durable lease debit)"]
    end

    DM --> PBC --> C1
    DM --> C1
    C1 --> SL
    C1 --> BOO
    C1 --> CTRL
    C2 --> SL
    C2 --> BOO
    C2 --> CTRL
    CTRL -- "stdin/stdout pipes\n(blocking write / availableData)" --> PY
```

### Split Ownership & Non-Atomic Recovery Flow [VERIFIED-SOURCE]

```mermaid
sequenceDiagram
    participant T1 as Caller 1 (stop / start)
    participant T2 as Caller 2 (competing recovery)
    participant T3 as Caller 3 (start Config B)
    participant SL as PythonBridge.stateLock
    participant BOO as BridgeOperationOwnership
    participant CTRL as ProcessBridgeChildController

    Note over T1,CTRL: Generation A running; Exchange E1 blocked in readChunk(A)
    T1->>BOO: beginTransition(5s) -> nil (drain timeout)
    T2->>BOO: beginTransition(5s) -> nil (drain timeout)
    T1->>SL: currentChildGeneration() -> A
    T2->>SL: currentChildGeneration() -> A
    Note over T2: T2 descheduled before interruptAndWait(A)
    T1->>CTRL: interruptAndWait(generation: A) -> kills A, returns true
    T1->>CTRL: cleanupAfterExit(generation: A)
    T1->>SL: clearActiveConfiguration() -> nil
    T1->>BOO: reconcileChildExit() -> E1 unwinds -> .stopped
    T3->>CTRL: start(Config B) -> spawns Child B (gen = B)
    T3->>SL: activeChildGeneration = B, activeConfiguration = B
    T3->>BOO: finishTransition -> .running, admissionOpen = true
    Note over T2: T2 resumes (stale generation A)
    T2->>CTRL: interruptAndWait(generation: A) -> A != B -> returns TRUE!
    T2->>CTRL: cleanupAfterExit(generation: A) -> A != B -> NO-OP (Child B stays ALIVE)
    T2->>SL: clearActiveConfiguration() -> WIPES B config & buffer!
    T2->>BOO: reconcileChildExit() -> SETS .stopped while Child B is ALIVE!
```

---

## 4. State Authority Inventory

Every mutable state authority discovered across the full call graph is inventoried below [VERIFIED-SOURCE]:

| # | State Authority | Synchronization Primitive | File & Line Range (`5efbfefa`) | Mutable State Fields | Duplication / Concurrency Hazard |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | `ProcessBridgeChildController` | `lock: NSLock` | `VIPDesktopApp.swift:18–105` | `process`, `input`, `output`, `stderrPipe`, `launchConfiguration`, `generation` | Holds Copy #1 of configuration, Copy #1 of `generation`, and live `process?.isRunning`. Lock is dropped before `start`, `writeRequest`, `readChunk`, `interruptAndWait`, and `cleanupAfterExit`. |
| **2** | `PythonBridge` | `stateLock: NSLock` | `VIPDesktopApp.swift:757–767` | `activeConfiguration`, `activeChildGeneration`, `responseBuffer`, `responseBufferGeneration`, `requestCounter` | Holds Copy #2 of configuration, Copy #2 of `generation`, Copy #3 of `generation` (`responseBufferGeneration`). `requestCounter` (`1009`) is **unprotected** (mutated outside `stateLock`). |
| **3** | `BridgeOperationOwnership` | `condition: NSCondition` | `VIPDesktopApp.swift:1206–1384` | `activeExchange`, `activeTransition`, `presentationGeneration`, `admissionOpen`, `childRunning`, `unresolved`, `terminalChildExited`, `activeConfiguration`, `shutdownState` | Holds Copy #3 of configuration and Copy #2 of `childRunning`. `unresolved` and `terminalChildExited` are global booleans with **no generation binding**. |
| **4** | `DiscoveryModel` | `@MainActor` | `VIPDesktopApp.swift:1387–2321` | `startupContextID`, `activePersonalLocalSearchID`, `activeDiscoveryOperationID`, `activeLibraryRequestID`, `isWorking`, `personalLocalLibrarySearchCapability` | Calls `bridge.invalidatePresentation()` (`1577, 1584`) during active transitions; dispatches blocking bridge calls onto `Task.detached` (`545, 565, 1845–2285`); `deinit` calls blocking `bridge.stop()` (`2320`). |
| **5** | Python `BridgeServer` | Single-threaded process | `src/vip_fvs/bridge.py:61–818` | `PersonalLocalLibrarySearchSession` (durable lease debit), `search_by_video` history, SQLite `collections_db`, OS stdio pipe buffers | Stateful side effects; non-idempotent aggregate query debit forbids replay after uncertain execution. |

**Lock Ordering Assessment [VERIFIED-SOURCE]:**
The three Swift locks (`controller.lock`, `bridge.stateLock`, `ownership.condition`) are never nested simultaneously, so classical AB-BA lock-order deadlocks do not occur among these three locks. However, achieving deadlock avoidance by releasing each lock before acquiring the next destroys multi-authority atomicity, creating TOCTOU races on every lifecycle transition, recovery, and quarantine path.

---

## 5. Root-Cause Analysis Across All Remediation Generations

Tracing the full commit chain from accepted baseline `a25fca9b` through rejected Gen-3 `5efbfefa` reveals how each generation repaired a localized symptom while compounding architectural fragmentation [VERIFIED-SOURCE]:

| Generation | Commit SHA | Key Architectural Change | Root Cause Left Open or Introduced |
| :--- | :--- | :--- | :--- |
| **Accepted Baseline** | `a25fca9b` | Single serial `DispatchQueue` (`queue.sync`) owned `Process` and pipes. | Safe for strictly sequential calls, but an unbounded blocking `readResponse` wedged the serial queue so `stop()`/`start()` could never preempt a hung child. |
| **Original C03** | `0b05a944` | Added Personal Local search, `BridgeJSONSpanScanner`, and initial `BridgeOperationOwnership` alongside the serial `DispatchQueue`. | Two coordination layers; hung pipe I/O still blocked the serial queue indefinitely. |
| **Gen 1** | `4e3a2154` | Added `BridgeShutdownDisposition`, `beginTransition`/`finishTransition`, and `ExchangeToken(presentationGeneration)`. | Kept `startOnQueue`/`exchangeOnQueue` on the serial `DispatchQueue`; bounded drain timeout still could not break out of a hung blocking read. |
| **Gen 2** | `46c43274` | Removed the serial `DispatchQueue`; split state across `ProcessBridgeChildController.lock`, `PythonBridge.stateLock`, and `BridgeOperationOwnership.condition`; introduced `recoverAfterDrainTimeout`, `quarantineIfCorrupt`, and `reconcileChildExit`. | **Introduced the 3-lock split-brain:** duplicated configuration, generation, and running status across three independent locks with no single state machine and no exclusive recovery owner. |
| **Gen 3 (Rejected)** | `5efbfefa` | Added `run(settings:operation:arguments:)`, `bindTransition`, `beginTransitionExchange`, `finishExchange(..., terminal:)`, `isBridgeCorruption`, `isNonCorruptOperationError`, and `alreadyTerminal`. | Patched individual race symptoms without unifying state authority: left `recoverAfterDrainTimeout` and `quarantineIfCorrupt` generation-unguarded (V1–V3), kept `availableData` + `terminationHandler` races (V4–V5), and introduced V13 (`source_identity_playback` validation break) and V14 (`.staleOperation` admission lockout). |

**Core Diagnosis [INFERENCE]:**
Three consecutive remediation generations failed not from carelessness, but because **three independent locks holding duplicated lifecycle state cannot be made linearizable by adding more guards around individual call sites**. Every new boolean (`unresolved`, `terminalChildExited`, `alreadyTerminal`) multiplies the reachable cross-lock state space without eliminating the inter-lock TOCTOU gap.

---

## 6. Verified and Hypothetical Failure Modes (Separately Classified)

### 6.1 Verified Source-Level Defects (14 Confirmed) [VERIFIED-SOURCE / INFERENCE]

| ID | Severity | Defect Summary | Exact Source Locations (`5efbfefa`) | Violated Invariants |
| :--- | :--- | :--- | :--- | :--- |
| **V1** | **CRITICAL** | **Primary Defect — Generation-Custody Race in `recoverAfterDrainTimeout()`:** Competing recovery caller for Gen A calls `interruptAndWait(generation: A)` after Gen B starts -> hits `expectedGeneration != currentGeneration` (`85`) and returns `true` -> `cleanupAfterExit(A)` (`99`) is a no-op (Child B stays alive) -> caller unconditionally calls `clearActiveConfiguration()` (`1045`) and `reconcileChildExit()` (`1046`), wiping Gen B's config/buffer and reporting `.stopped` while Child B remains alive. | `VIPDesktopApp.swift:81–95, 97–104, 1037–1048, 1104–1109, 1344–1351, 1371–1383` | Single generation owner; single cleanup owner; no stale cleanup modifying replacement |
| **V2** | **CRITICAL** | **Wildcard `nil`-Generation Kill of Healthy Replacement Child B:** Delayed recovery caller reads `currentChildGeneration()` (`1038`) *after* peer caller executed `clearActiveConfiguration()` (`1045`), obtaining `nil`. Replacement Child B starts. Delayed caller invokes `interruptAndWait(generation: nil)` (`1039`), bypassing `if let expectedGeneration` (`85`), and **terminates healthy Child B** (potentially mid-inference after a non-refundable lease debit). Same wildcard bypass exists in `cleanupAfterExit(generation: nil)` (`99`). | `VIPDesktopApp.swift:85, 99, 1038–1039` | No stale cleanup modifying replacement; no interrupted/duplicated debit |
| **V3** | **CRITICAL** | **Generation-Custody Race + `nil == nil` Bypass in `quarantineIfCorrupt()`:** Drops `stateLock` after line `1066`, then unconditionally calls `clearActiveConfiguration()` (`1076`) and `reconcileChildExit()` (`1077`) even if `interruptAndWait` returned `true` on mismatch against Gen B. Additionally, `generation == currentGeneration` (`1066`) evaluates `nil == nil` as `true` (permitting wildcard kill), and line `988` passes unlocked `currentChildGeneration()` instead of the bound local `generation` from line `966`. | `VIPDesktopApp.swift:966, 988, 1061–1081` | Single cleanup owner; no stale cleanup modifying replacement |
| **V13** | **CRITICAL** | **Legacy `source_identity_playback` Unconditionally Quarantines & Kills Healthy Bridge Child:** `src/vip_fvs/bridge.py:484–489` supports both `{"occurrence_id"}` (legacy) and `{"occurrence_id", "source_revision_id"}` (aggregate). `exchangeOnController` (`1026–1033`) unconditionally requires `source_revision_id` for all `"source_identity_playback"` calls. Both `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`898–900`) and live UI `DiscoveryModel` library playback (`2211–2213`) omit `source_revision_id` -> throw `.invalidPayload` -> classified as corruption (`1085`) -> `quarantineIfCorrupt` kills the healthy Python child. | `VIPDesktopApp.swift:898–900, 1026–1033, 1085, 2211–2213`; `src/vip_fvs/bridge.py:484–489` | Compatibility with all legacy and aggregate operations; failure containment |
| **V4** | **HIGH** | **Competing `Process.terminationHandler` Overwrite & Signal Loss:** Unsynchronized `child.terminationHandler = { _ in exited.signal() }` (`89`) is a data race on `Process` and overwrites a peer caller's handler, stranding the first caller for the full 5s `childExitTimeout`. Also lacks any `SIGKILL` escalation path if a wedged child ignores `SIGTERM`. | `VIPDesktopApp.swift:88–91` | Single cleanup owner; bounded shutdown observation |
| **V5** | **HIGH** | **Uncaught Objective-C `NSFileHandleOperationException` Crash on Concurrent `close()`:** `readChunk` (`78`) and stderr drain (`61`) use legacy `FileHandle.availableData` while `cleanupAfterExit` (`103`) closes those handles concurrently. On Darwin, concurrent `close(fd)` produces `EBADF`, causing `availableData` to raise an Objective-C `NSFileHandleOperationException` that Swift `do/catch` cannot catch (`SIGABRT`), plus POSIX file-descriptor reuse races. | `VIPDesktopApp.swift:61, 78, 103` | Physical I/O vs child exit separation; crash safety |
| **V6** | **HIGH** | **Unexpected Child Exit (`.processExited`) & Partial Write Errors Unreconciled:** `isBridgeCorruption` (`1083–1092`) returns `false` for `.processExited` and OS write errors (`NSError`/`EPIPE`). In `exchangeWithRequestID` (`948–951`), `admissionOpen` and `childRunning` remain `true` with leaked pipes. In `withConfigurationBoundExchange` (`985–999`), `cleanupAfterExit` and `clearActiveConfiguration` are skipped, leaving `shutdownState = .unresolved` while `unresolved == false`. | `VIPDesktopApp.swift:948–951, 985–999, 1083–1092` | Correct handling of child exit during operation; atomic terminal admission closure |
| **V7** | **HIGH** | **Blocking Swift Cooperative Thread Pool (`Task.detached`):** 17+ UI call sites run blocking `NSCondition.wait` (5s), `DispatchSemaphore.wait` (5s), and unbounded `FileHandle.availableData` inside `Task.detached`, violating Swift Concurrency's forward-progress contract and risking cooperative pool starvation/deadlock. | `VIPDesktopApp.swift:545, 565, 1845–2285` | Blocking I/O isolation; liveness |
| **V14** | **HIGH** | **Presentation Invalidation During `withConfigurationBoundExchange` Permanently Closes Admission on Healthy Child:** `DiscoveryModel.handleRetrievalModeChange()` (`1577`) or `handleStartupSettingsChange()` (`1584`) calls `bridge.invalidatePresentation()` while `bridge.run(...)` or `searchPersonalLocalLibrary(...)` is active. `finishExchange` (`978`) returns `false` and throws `.staleOperation`. Because `.staleOperation` is missing from `isNonCorruptOperationError` (`1094–1102`), line `996` calls `finishTransition(..., configuration: nil, childRunning: true, success: false)`, setting `admissionOpen = false` and `shutdownState = .unresolved` on a healthy running child (`1282–1287`). | `VIPDesktopApp.swift:978, 991–999, 1094–1102, 1282–1287, 1577, 1584` | No stale response publication without corrupting healthy bridge custody |
| **V8** | **MEDIUM** | **Split `start()` Failure State & `shutdownState` vs `unresolved` Divergence:** When `controller.start` throws after terminating the prior child (`40`), `PythonBridge.start()` (`799–806`) never calls `clearActiveConfiguration()`, leaving stale config/generation in `stateLock`, and `finishTransition(..., childRunning: false, success: false)` sets `shutdownState = .unresolved` while `unresolved == false` (`1286`). | `VIPDesktopApp.swift:40, 790–806, 1282–1287` | Linearizable state; closed admission consistency |
| **V9** | **MEDIUM** | **Silent Loss of `stop()` During Slow Startup:** If `stop()` arrives while `start()` is in progress (`activeTransition != nil`, `activeExchange == nil`, `blockedDisposition == nil`), `stop()` returns `.drainTimedOut` (`921`) without latching a pending stop; when `start()` completes, it sets `admissionOpen = true` and leaves the child running. | `VIPDesktopApp.swift:916–922, 1251–1264` | Correct competing-transition behavior |
| **V10** | **MEDIUM** | **Premature Presentation Invalidation & Admission Closure on Same-Config / Competing Transition:** `beginTransition` (`1254–1255`) unconditionally increments `presentationGeneration` and sets `admissionOpen = false` *before* checking whether the target configuration matches the already-running child or whether the transition even succeeds. | `VIPDesktopApp.swift:1251–1264` | Correct competing-transition behavior |
| **V11** | **MEDIUM** | **Main-Thread Blocking `deinit`:** `@MainActor DiscoveryModel.deinit` invokes synchronous `bridge.stop()` (`2320`), blocking the main thread for up to `operationTimeout + childExitTimeout` (10s). | `VIPDesktopApp.swift:2320` | Blocking I/O isolation; macOS UI responsiveness |
| **V12** | **LOW/MED** | **Unprotected `requestCounter` & Generation-Agnostic `terminalChildExited`:** `requestCounter` (`764, 1009`) is mutated without `stateLock`. `terminalChildExited` (`1219`) has no generation binding, so a delayed Gen A `reconcileChildExit()` can arm `terminalChildExited = true` against Gen B's active exchange E2 (`1344–1351`). | `VIPDesktopApp.swift:764, 1009, 1219, 1344–1351, 1371–1383` | Thread safety; generation-bound reconciliation |

### 6.2 Hypothetical / Platform-Dependent Hazards (2 Identified) [ASSUMPTION / DOC-GUARANTEE]

| ID | Classification | Hazard | Conditions & Evidence |
| :--- | :--- | :--- | :--- |
| **H1** | **Hypothetical (OS / Launch-Context Dependent)** | **`SIGPIPE` Host Termination on Broken Pipe Write:** `git grep SIGPIPE` confirms no `signal(SIGPIPE, SIG_IGN)` or `F_SETNOSIGPIPE` exists in `VIPDesktop`. Writing to a dead child's stdin (`VIPDesktopApp.swift:71`) can terminate the host process with `SIGPIPE` depending on inherited signal disposition (e.g., CLI/XCTest vs AppKit launch). | Verified absent in source; runtime crash depends on process signal mask. |
| **H2** | **Hypothetical (Child-Specific)** | **Grandchild Pipe Inheritance Preventing EOF:** If a Python child spawns a helper subprocess inheriting stdout/stderr file descriptors, terminating only the Python child will not deliver EOF to `read`, leaving a blocking read wedged even after confirmed child exit unless process-group signaling or `poll`/`kqueue`/self-pipe cancellation is used. | Not observed in `src/vip_fvs/bridge.py` directly; relevant when real model runtimes or ffmpeg helpers spawn child processes. |

---

## 7. Concrete Source-Level Counterexamples

> **Important Epistemological Notice:** Every schedule below is a **verified source-level counterexample** derived from exact control flow and lock boundaries at `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` **[INFERENCE]**. None of these schedules is claimed as an observed runtime incident.

### Counterexample 1 — Primary Defect (V1): Delayed Recovery Wipes Replacement Generation B While Child B Stays Alive

- **Preconditions:** Child Generation `A` is running with `activeExchange = E1` blocked inside `readChunk(generation: A)` (`VIPDesktopApp.swift:78`).
- **Interleaving Schedule:**
  1. Thread `T1` (`stop()`) and Thread `T2` (`start(configB)`) both call `operationOwnership.beginTransition(seconds: 5)` (`916, 1051`) and both time out returning `nil`.
  2. Both `T1` and `T2` observe `hasActiveExchange == true` (`917, 1052`) and enter `recoverAfterDrainTimeout()` (`1037`).
  3. Both `T1` and `T2` execute `let generation = currentChildGeneration()` (`1038`) and capture `generation = A`. `T2` is preempted before line `1039`.
  4. `T1` executes `controller.interruptAndWait(timeout: 5, generation: A)` (`1039`) -> terminates Child `A`, confirms exit, calls `cleanupAfterExit(generation: A)`, returns `true`.
  5. `T1` executes `cleanupAfterExit(generation: A)` (`1044`), `clearActiveConfiguration()` (`1045`), and `operationOwnership.reconcileChildExit()` (`1046`). `E1` receives EOF and unwinds through `finishExchange` (`1344–1351`), transitioning `shutdownState` to `.stopped`.
  6. Thread `T3` calls `start(configB)` -> spawns healthy replacement **Child `B`** (`controller.generation = B`, `stateLock.activeChildGeneration = B`, `stateLock.activeConfiguration = configB`, `operationOwnership.shutdownState = .running`, `admissionOpen = true`).
  7. `T2` resumes at line `1039`: calls `controller.interruptAndWait(timeout: 5, generation: A)`. At line `85`, `A != B`, so `interruptAndWait` **returns `true` without touching Child `B`**.
  8. `T2` calls `controller.cleanupAfterExit(generation: A)` (`1044`) -> line `99` sees `A != B` and returns (no-op; **Child `B` remains alive**).
  9. `T2` executes `clearActiveConfiguration()` (`1045`) and `operationOwnership.reconcileChildExit()` (`1046`), neither of which checks `generation`.
- **Result:** `stateLock` has `activeConfiguration = nil`, `activeChildGeneration = nil`, and cleared `responseBuffer`; `operationOwnership` reports `shutdownState = .stopped`, `childRunning = false`, `admissionOpen = false` — while **Child `B` remains alive** in the OS and in `ProcessBridgeChildController`.
- **Likelihood:** Moderate under rapid user stop/mode-switch/restart cycles during a slow inference query (the exact scenario C03 targets).

### Counterexample 2 — Escalation (V2): Wildcard `nil` Kills Healthy Replacement Child B

- **Preconditions:** Same as Counterexample 1, except `T2` is preempted *before* line `1038` (`currentChildGeneration()`).
- **Interleaving Schedule:**
  1. `T1` completes steps 4–5 above, setting `stateLock.activeChildGeneration = nil` (`1106`).
  2. `T2` executes `let generation = currentChildGeneration()` (`1038`) -> captures **`nil`**, then is preempted before line `1039`.
  3. `T3` starts healthy replacement **Child `B`** (which begins executing a Personal Local search with a debited aggregate lease).
  4. `T2` resumes at line `1039`: calls `controller.interruptAndWait(timeout: 5, generation: nil)`.
  5. At line `85`, `if let expectedGeneration` is **`false`** (`nil` skips the guard!). `T2` sends `SIGTERM` to Child `B` (`90`) and cleans up its pipes (`93`).
- **Result:** Healthy replacement Child `B` is killed mid-operation by a stale recovery caller from Generation `A`.

### Counterexample 3 — Legacy Playback Kills Healthy Bridge (V13)

- **Preconditions:** Healthy bridge running with Personal Local or single-source library loaded.
- **Schedule (Deterministic — 100% reproducible, no concurrency required):**
  1. User opens source playback in `DiscoveryModel` (`VIPDesktopApp.swift:2211–2213`), which calls `bridge.run(settings: settings, operation: "source_identity_playback", arguments: ["occurrence_id": occurrenceID])` (no `source_revision_id`).
  2. `src/vip_fvs/bridge.py:485` accepts `occurrence_id` alone and returns a valid `"OK"` JSON envelope.
  3. `exchangeOnController` (`VIPDesktopApp.swift:1026–1028`) checks `guard let sourceRevisionID = arguments["source_revision_id"] as? String else { throw BridgeError.invalidPayload }`.
  4. `withConfigurationBoundExchange` catches `.invalidPayload` (`984`), evaluates `isBridgeCorruption(.invalidPayload) == true` (`1085`), marks the exchange terminal (`987`), and calls `quarantineIfCorrupt` (`988`), terminating the healthy Python child.

### Counterexample 4 — Presentation Invalidation Locks Out Healthy Bridge (V14)

- **Preconditions:** `DiscoveryModel` starts any `bridge.run(...)` (`1848`) or `searchPersonalLocalLibrary(...)` (`545`).
- **Schedule:**
  1. While `exchangeOnController` is awaiting the Python response, the user changes retrieval mode or startup settings, invoking `DiscoveryModel.handleRetrievalModeChange()` (`1577`) or `handleStartupSettingsChange()` (`1584`), which calls `bridge.invalidatePresentation()`.
  2. `exchangeOnController` returns a valid response; line `978` (`guard operationOwnership.finishExchange(token)`) returns `false` because `token.presentationGeneration != presentationGeneration` (`1353`) and throws `BridgeError.staleOperation`.
  3. In the `catch` block (`991`), `isNonCorruptOperationError(.staleOperation)` returns `false` (`1094–1102`).
  4. Line `996` executes `finishTransition(transition, configuration: nil, childRunning: true, success: false)`, which sets `admissionOpen = false`, `childRunning = true`, `unresolved = false`, and `shutdownState = .unresolved` (`1282–1287`).
- **Result:** A healthy running child has admission permanently closed and reports `.unresolved`.

---

## 8. Formal Proposed Lifecycle State Machine [PROPOSED]

To eliminate the 3-lock split-brain and make illegal states unrepresentable, all lifecycle ownership is unified into a single pure-value `BridgeLifecycleStateMachine` (`struct`) guarded by a single `NSCondition`.

### 8.1 State Diagram

```mermaid
stateDiagram-v2
    [*] --> Stopped

    Stopped --> Starting : BeginStart(tID, cfg)
    Starting --> RunningIdle : StartSucceeded(gen, tID) [!pendingStop]
    Starting --> Terminating : StartSucceeded(gen, tID) [pendingStop]
    Starting --> Stopped : StartFailedClean(tID)

    RunningIdle --> RunningExchanging : BeginExchange(gen, exID, cfg, epoch)
    RunningIdle --> Terminating : BeginStopOrReplace(tID, gen, owner)
    RunningIdle --> Terminating : UnexpectedExitObserved(gen, owner)

    RunningExchanging --> RunningIdle : FinishExchangeOK_or_NonCorrupt(gen, exID)
    RunningExchanging --> Terminating : FinishExchangeCorrupt_or_Exit(gen, exID, owner)
    RunningExchanging --> Draining : RequestTransition(tID, intent)

    Draining --> RunningIdle : FinishExchange_ReuseSameConfig(gen, exID)
    Draining --> Terminating : FinishExchange_StopOrReplace(gen, exID, owner)
    Draining --> Terminating : DrainTimedOut(tID, gen, owner)

    Terminating --> Stopped : ChildExitConfirmed(gen, owner) [activeExchange == nil]
    Terminating --> Reconciling : ChildExitConfirmed(gen, owner) [activeExchange != nil]
    Terminating --> Unresolved : ChildExitTimedOut(gen, owner)

    Reconciling --> Stopped : FinishExchange(gen, exID)
    Unresolved --> Stopped : LateChildExitConfirmed(gen) [activeExchange == nil]
    Unresolved --> Reconciling : LateChildExitConfirmed(gen) [activeExchange != nil]
```

### 8.2 Algebraic State Representation

```swift
struct GenerationID: Hashable, Sendable {
    let sequence: UInt64 // strictly monotonic, never reused, never nil
    let uuid: UUID
}

struct ExchangeCustody: Equatable, Sendable {
    let id: UUID
    let presentationEpoch: UInt64
}

struct GenerationCustody: Equatable, Sendable {
    let id: GenerationID
    let configuration: BridgeLaunchConfiguration
}

enum TransitionIntent: Equatable, Sendable {
    case stop
    case ensure(BridgeLaunchConfiguration)
}

enum BridgePhase: Equatable, Sendable {
    case stopped
    case starting(transitionID: UUID, targetConfig: BridgeLaunchConfiguration, pendingStop: Bool)
    case runningIdle(GenerationCustody)
    case runningExchanging(GenerationCustody, exchange: ExchangeCustody)
    case draining(GenerationCustody, exchange: ExchangeCustody, transitionID: UUID, intent: TransitionIntent, pendingStop: Bool)
    case terminating(
        GenerationCustody,
        activeExchange: ExchangeCustody?,
        recoveryOwner: UUID,
        disposition: BridgeShutdownDisposition,
        nextStart: BridgeLaunchConfiguration?
    )
    case reconciling(GenerationCustody, activeExchange: ExchangeCustody) // childExited == true; waiting for physical I/O unwind
    case unresolved(GenerationCustody, activeExchange: ExchangeCustody?, disposition: BridgeShutdownDisposition)
}
```

### 8.3 Formal Safety and Liveness Properties

- **Safety S1 (Single Authoritative Generation Owner):** At most one `GenerationID` is referenced by `phase` at any point in time.
- **Safety S2 (Exclusive Cleanup Owner):** While in `terminating`, exactly one `recoveryOwner: UUID` is authorized to signal/reap `custody.id` and commit exit/timeout results. Any competing caller is denied ownership and cannot mutate `phase`.
- **Safety S3 (Strict Admission Gate):** Exchange admission succeeds **if and only if** `phase == .runningIdle(c)` AND `c.configuration == expectedConfig`. Admission is closed in `stopped`, `starting`, `runningExchanging`, `draining`, `terminating`, `reconciling`, and `unresolved`.
- **Safety S4 (Stale-Generation Immunity):** Every generation-scoped event carries a non-optional `GenerationID`. If `event.gen != currentCustody.id`, the transition function is a pure no-op.
- **Safety S5 (Physical I/O vs. Child Exit Separation):** Transition to `.stopped` (and pipe descriptor closure) occurs **only** when **both** OS process exit is confirmed for `gen` **and** `activeExchange == nil`.
- **Safety S6 (Presentation vs. Lifecycle Decoupling):** `invalidatePresentation()` increments `presentationEpoch` only; it never mutates `phase` or closes admission on a healthy child.
- **Liveness L1 (Bounded Shutdown Without Inference Deadline):** `runningExchanging` imposes **no** timeout on inference. Bounded `operationTimeout` applies only in `draining`; bounded `childExitTimeout` applies only in `terminating`.
- **Liveness L2 (No Silent Stop Loss):** `requestStop` arriving during `starting` or `draining` latches `pendingStop = true`, guaranteeing convergence to `terminating -> stopped` (or `unresolved` on OS exit timeout).

---

## 9. Transition Table [PROPOSED]

| Current Phase | Event | Guard | Next Phase | Emitted Effect(s) |
| :--- | :--- | :--- | :--- | :--- |
| `stopped` | `beginStart(tID, cfg)` | — | `starting(tID, cfg, pendingStop: false)` | `spawnChild(nextGenID, cfg)` |
| `starting(tID, cfg, _)` | `requestStop` | — | `starting(tID, cfg, pendingStop: true)` | *(latches stop; awaits bounded settle)* |
| `starting(tID, cfg, false)` | `startSucceeded(gen, tID)` | `tID` matches | `runningIdle(Custody(gen, cfg))` | `broadcast` |
| `starting(tID, cfg, true)` | `startSucceeded(gen, tID)` | `tID` matches | `terminating(Custody(gen, cfg), ex: nil, owner: newOwner, .stopped, next: nil)` | `terminateChild(gen, newOwner)` |
| `starting(tID, _, _)` | `startFailedClean(tID)` | `tID` matches | `stopped` | `broadcast` |
| `runningIdle(c)` | `beginExchange(cfg, exID)` | `cfg == c.configuration` | `runningExchanging(c, ExchangeCustody(exID, presEpoch))` | `performIO(c.id, exID)` |
| `runningIdle(c)` | `beginTransition(tID, .ensure(cfg))` | `cfg == c.configuration` | `runningIdle(c)` *(same-config reuse; **no** `presEpoch` bump)* | *(reuse)* |
| `runningIdle(c)` | `beginTransition(tID, .ensure(cfg2))` | `cfg2 != c.configuration` | `terminating(c, ex: nil, owner: newOwner, .stopped, next: cfg2)` *(presEpoch++)* | `terminateChild(c.id, newOwner)` |
| `runningIdle(c)` | `beginTransition(tID, .stop)` | — | `terminating(c, ex: nil, owner: newOwner, .stopped, next: nil)` *(presEpoch++)* | `terminateChild(c.id, newOwner)` |
| `runningIdle(c)` | `unexpectedChildExit(gen)` | `gen == c.id` | `stopped` | `closePipes(gen)`, `broadcast` |
| `runningExchanging(c, ex)` | `finishExchange(gen, exID, .ok)` | `gen == c.id && exID == ex.id` | `runningIdle(c)` | `publish = (ex.epoch == presEpoch)`, `broadcast` |
| `runningExchanging(c, ex)` | `finishExchange(gen, exID, .nonCorruptError)` | `gen == c.id && exID == ex.id` | `runningIdle(c)` *(includes `.staleOperation`, `.requestTooLarge`, `.operationFailure`, `.transportFailure`, operation validation errors)* | `broadcast` |
| `runningExchanging(c, ex)` | `finishExchange(gen, exID, .corruptOrExited)` | `gen == c.id && exID == ex.id` | `terminating(c, ex: nil, owner: newOwner, .unresolved, next: nil)` *(atomic terminal closure)* | `terminateChild(c.id, newOwner)` |
| `runningExchanging(c, ex)` | `beginTransition(tID, intent)` | — | `draining(c, ex, tID, intent, pendingStop: intent == .stop)` *(presEpoch++ iff `intent != .ensure(c.cfg)`)* | `waitForDrain(tID, operationTimeout)` |
| `draining(c, ex, tID, intent, pStop)` | `requestStop` | — | `draining(c, ex, tID, .stop, pendingStop: true)` *(presEpoch++)* | *(latches stop; waits bounded)* |
| `draining(c, ex, tID, intent, pStop)` | `finishExchange(gen, exID, outcome)` | `gen == c.id && exID == ex.id` | If `outcome == .corruptOrExited` or `pStop` or `intent == .stop`: `terminating(..., next: nil)`; Else if `intent == .ensure(c.cfg)`: `runningIdle(c)`; Else (`intent == .ensure(cfg2)`): `terminating(..., next: cfg2)` | `terminateChild` or `broadcast` |
| `draining(c, ex, tID, _, _)` | `drainTimedOut(tID)` | `tID` matches | `terminating(c, ex: ex, owner: newOwner, .drainTimedOut, next: nil)` *(presEpoch++)* | `terminateChild(c.id, newOwner)` |
| `terminating(c, ex, owner, disp, next)` | `childExitConfirmed(gen, rOwner)` | `gen == c.id && rOwner == owner` | If `ex == nil`: (`next != nil ? starting(newTID, next, false) : stopped`); Else: `reconciling(c, ex)` | If `ex == nil`: `closePipes(gen)`, `broadcast` |
| `terminating(c, ex, owner, _, _)` | `finishExchange(gen, exID, _)` | `gen == c.id && ex?.id == exID` | `terminating(c, ex: nil, owner, disp, next)` | `broadcast` |
| `terminating(c, ex, owner, _, _)` | `childExitTimedOut(gen, rOwner)` | `gen == c.id && rOwner == owner` | `unresolved(c, ex, .childExitTimedOut)` | `broadcast` |
| `terminating(c, _, _, disp, _)` | `claimRecovery(gen)` | `gen == c.id` | **Unchanged** *(single recovery owner enforced)* | `awaitBoundedOrReturn(disp)` |
| `reconciling(c, ex)` | `finishExchange(gen, exID, _)` | `gen == c.id && exID == ex.id` | `stopped` | `closePipes(gen)`, `broadcast` |
| `unresolved(c, ex, _)` | `lateChildExitConfirmed(gen)` | `gen == c.id` | If `ex == nil`: `stopped`; Else: `reconciling(c, ex)` | If `ex == nil`: `closePipes(gen)`, `broadcast` |
| `unresolved(c, ex, disp)` | `finishExchange(gen, exID, _)` | `gen == c.id && ex?.id == exID` | `unresolved(c, ex: nil, disp)` | `broadcast` |
| **ANY phase** | **Any event with `gen != currentGen`** | `gen != currentGen` | **NO-OP (strictly ignored)** | *(none)* |

**Competing-Transition Rule:** While in `starting`, `draining`, or `terminating`, a second caller requesting `start(cfg)` waits on the single `NSCondition` up to `operationTimeout` for the phase to settle to `stopped`/`runningIdle` (returning `.drainTimedOut` or `.lifecycleUnresolved` if unresolved); a competing `stop()` additionally latches `pendingStop = true` so shutdown is never silently dropped.

---

## 10. Ownership and Generation-Token Model [PROPOSED]

1. **Non-Optional Monotonic `GenerationID(sequence: UInt64, uuid: UUID)`:**
   - Strictly monotonic `sequence` eliminates ABA reuse; non-optionality across every supervisor, transport, and state-machine API eliminates wildcard `nil` kills (V2, V3).
2. **Per-Generation Immutable `ChildSession`:**
   - Every spawn constructs a fresh `ChildSession` owning its `id: GenerationID`, immutable `configuration`, `process`, `stdin`, `stdout`, `stderr`, `responseBuffer: Data`, `requestCounter: UInt64`, and `exitLatch: ExitLatch`.
   - `process.terminationHandler` is assigned **once before `process.run()`**, signaling `exitLatch` (multi-waiter broadcast, eliminating V4) and posting `onChildExit(generation: id)` to `BridgeLifecycleStateMachine`.
   - `responseBuffer` and `requestCounter` live **inside `ChildSession`**, making cross-generation response-buffer bleed and unprotected counter mutation (V12) structurally impossible.
   - Pipe reads use throwing `FileHandle.read(upToCount:)` (eliminating uncatchable `NSFileHandleOperationException` crashes V5); `F_SETNOSIGPIPE` / `SIGPIPE` ignore protects writes (eliminating H1); pipe `close()` is invoked only when the state machine transitions to `.stopped` (after physical I/O unwinds).
3. **Exclusive Per-Generation `RecoveryOwner` (`UUID`):**
   - Minted atomically by `BridgeLifecycleStateMachine` upon entering `terminating`. Only the holder may signal/reap `ChildSession` and commit `childExitConfirmed` or `childExitTimedOut`.
4. **Presentation Epoch (`presentationEpoch: UInt64`):**
   - Captured in `ExchangeCustody` at admission; checked atomically at `finishExchange`. Stale presentation suppresses response publication (`.staleOperation`) without closing bridge admission or poisoning a healthy child (eliminating V14).

---

## 11. Linearization Points [PROPOSED]

Following Herlihy & Wing (1990) **[RESEARCH]**, every concurrent bridge operation linearizes instantaneously at a single atomic transition under `BridgeLifecycleStateMachine`'s sole `NSCondition`:

| Operation | Linearization Point (Single Lock Acquisition) | Post-Condition Guaranteed |
| :--- | :--- | :--- |
| **Start / Same-Config Reuse** | `stopped -> starting` (visible at `starting -> runningIdle`) or `runningIdle(sameCfg) -> runningIdle(sameCfg)` | Immutable configuration bound; no spurious presentation invalidation on reuse. |
| **Exchange Admission** | `runningIdle(cfg) -> runningExchanging(cfg, exID)` | Exclusive single-in-flight exchange bound to `GenerationID` and `configuration`. |
| **Response Publication / Non-Corrupt Error** | `runningExchanging -> runningIdle` returning `publish = (ex.epoch == presEpoch)` | Stale response suppressed; healthy bridge remains open for admission. |
| **Atomic Terminal Admission Closure** | `runningExchanging -> terminating(ex: nil, owner: newOwner)` | Zero window where admission is open after framing corruption or unexpected child exit. |
| **Drain Timeout -> Exclusive Recovery** | `draining -> terminating(ex: ex, owner: newOwner)` | Exactly one caller receives `newOwner`; all peer callers are denied recovery authority. |
| **Child Exit Reconciliation** | `terminating/unresolved -> stopped` (if `ex == nil`) or `reconciling` (if `ex != nil`), guarded by `gen == c.id` | Stale exits are pure no-ops; pipes never close while physical I/O is still active. |
| **Physical I/O Unwind Completion** | `reconciling -> stopped` guarded by `gen == c.id && exID == ex.id` | Safe deferred pipe closure after both OS exit and physical read unwind complete. |

---

## 12. Comparative Architectural Evaluation

| Evaluation Criterion | A. Patch Existing (3 Locks + Recovery Owner) | B. Single Authoritative State Machine | C. Swift `actor` + Isolated Blocking I/O | D. Layered Supervision / Transport / Validation | E. Reconstruct from `a25fca9b` | **F. Hybrid B + D (Recommended)** |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Correctness** | Low–Med (3-lock split-brain persists; fragile) | High (linearizable lifecycle) | Med–High (SE-0306 actor reentrancy across `await` still requires an explicit state machine) | High (clean ownership boundaries) | Med (risks reintroducing head-of-line blocking) | **Highest (linearizable SM + per-gen `ChildSession` + decoupled validation)** |
| **Verifiability** | Low (cross-lock interleaving explosion) | Very High (pure-value SM unit/model-testable) | Med (async executor scheduling non-determinism) | High (independent layer verification) | Med | **Very High (pure SM + deterministic scripted `ChildSession` fake)** |
| **Complexity** | Low short-term, High long-term | Low–Med | Med–High (async/sync bridging + Swift 6 `Sendable` friction) | Med | High (re-porting ~2k lines of C03) | **Low–Med (deletes duplicated state & 2 locks)** |
| **Migration Risk** | Low | Low–Med | High (breaks synchronous `PythonBridge` API & 49 tests) | Low–Med | High (regression risk on C02/C03) | **Low–Med (preserves sync/async facade & all operations)** |
| **Runtime Overhead** | Minimal | Minimal (1 lock, O(1) transitions) | Low (actor hops + executor bridges) | Minimal | Minimal | **Minimal (1 lock + dedicated I/O worker)** |
| **Maintenance Cost** | High (every fix risks new TOCTOU) | Low | Med (reentrancy pitfalls on future edits) | Low | Med | **Lowest** |
| **Dependency Implications** | Zero | Zero | Zero (or `swift-subprocess` if adopted) | Zero | Zero | **Zero external dependencies** |
| **macOS 14 / Swift 6 Compat** | Yes | Yes (`NSCondition` / `OSAllocatedUnfairLock`; note `Synchronization.Mutex` requires macOS 15+) | Yes | Yes | Yes | **Full macOS 14 + Swift 6.0 compatibility** |
| **Failure Containment** | Poor (V1–V3, V5, V13, V14) | Good | Good | Very Good | Good | **Best (corruption, exit, and validation isolated per layer & generation)** |
| **Backward / VIP Capability Compat** | Broken on V13/V14 | Full | Breaking sync API changes | Full | High re-integration risk | **Full (legacy + aggregate operations cleanly supported)** |

---

## 13. Recommended Architecture: Option F (Hybrid B + D) [PROPOSED]

Option F is the **smallest reliable architecture** that satisfies all 15 mandatory invariants without adding external dependencies or breaking existing VIP capabilities:

1. **Layer 1 — `BridgeLifecycleStateMachine` (Pure Value + Single `NSCondition`):**
   - Sole authority for `BridgePhase`, `GenerationID`, `configuration`, `activeExchange`, `recoveryOwner`, `pendingStop`, and `presentationEpoch`.
   - Zero I/O performed while holding the lock; transitions return typed `Effect` values executed outside the lock.
2. **Layer 2 — Per-Generation `ChildSession` & Dedicated Blocking-I/O Worker:**
   - Each spawn creates an immutable `ChildSession(id: GenerationID, configuration: ...)` owning `Process`, `Pipe`s, `responseBuffer`, `requestCounter`, and a single pre-launch `terminationHandler` -> `ExitLatch`.
   - All blocking pipe I/O and waits run on a **dedicated non-cooperative `DispatchQueue` / worker thread** (never on Swift's cooperative pool via `Task.detached`), eliminating V7.
   - Uses throwing `FileHandle.read(upToCount:)` (eliminating V5), `F_SETNOSIGPIPE` / `SIGPIPE` ignore (eliminating H1), and closes pipes only upon entering `.stopped`.
   - `SIGTERM` -> bounded grace -> `SIGKILL` escalation is supported structurally inside `ChildSession.terminate()`, subject to Owner/Principal Architect policy confirmation on whether `SIGKILL` is desired for unresponsive Python children.
3. **Layer 3 — Protocol Transport vs. Operation-Specific Validation:**
   - `BridgeTransport` validates NDJSON framing, `maximumBridgeLineBytes`, `protocol_version`, `request_id`, and envelope status (`OK`, `NO_MATCH`, `ERROR`, `UNAVAILABLE`). Only transport/framing/mismatch errors trigger `.corruptOrExited` quarantine.
   - Operation-specific validators (`PersonalLocalSearchValidator`, `PersonalLocalPlaybackValidator`, legacy decoders) execute at the typed operation boundary *above* transport. Legacy `source_identity_playback(occurrenceID:)` omits `source_revision_id` cleanly without triggering corruption quarantine (eliminating V13).
   - `DiscoveryModel.deinit` triggers non-blocking asynchronous shutdown (eliminating V11).
   - **No automatic replay:** Timeout, exit, or error during any exchange never replays the query or recreates authorization/lease debits.

### Mandatory Invariant Traceability Matrix

| # | Mandatory Invariant | Structural Guarantee in Option F |
| :--- | :--- | :--- |
| 1 | Exactly one authoritative child-generation owner | `BridgeLifecycleStateMachine` under single `NSCondition` (Safety S1). |
| 2 | Exactly one authorized cleanup owner per generation | `recoveryOwner: UUID` minted once on entry to `terminating` (Safety S2). |
| 3 | Immutable configuration binding for every operation | `GenerationCustody.configuration` is `let`; admission checks `cfg == c.configuration` (Safety S3). |
| 4 | No stale cleanup modifying a replacement generation | Non-optional `GenerationID` checked on every event; mismatches are no-ops (Safety S4). |
| 5 | No stale successful or failed response publication | `ExchangeCustody.presentationEpoch` checked atomically at `finishExchange` (Safety S6). |
| 6 | Explicit distinction between physical operation completion and confirmed child exit | Separate `reconciling` phase; `.stopped` requires both `childExitConfirmed` and `activeExchange == nil` (Safety S5). |
| 7 | Bounded shutdown observation without imposing an inference deadline | No timeout in `runningExchanging`; bounded `operationTimeout` in `draining` and `childExitTimeout` in `terminating` (Liveness L1). |
| 8 | Closed admission while ownership is unresolved | Admission allowed **iff** `phase == .runningIdle(c)` (Safety S3). |
| 9 | Correct competing-transition behavior | Serialized transitions, bounded waiters, sticky `pendingStop`, no `presEpoch` bump on same-config reuse (Liveness L2). |
| 10 | Atomic terminal admission closure | Single-lock transition `runningExchanging -> terminating(ex: nil, owner: newOwner)`. |
| 11 | Correct response-buffer ownership | `responseBuffer` and `requestCounter` live inside per-generation `ChildSession`. |
| 12 | Correct handling of child exit during an operation | `unexpectedChildExit` / `.corruptOrExited` transitions atomically to `terminating` / `reconciling` -> `stopped`. |
| 13 | No automatic query replay | Transport and facade propagate errors without retry loops. |
| 14 | No recreated authorization or duplicated debit | No replay; `PythonBridge` never synthesizes or retries `PersonalLocalLibrarySearchSession` debits. |
| 15 | Compatibility with all legacy and aggregate operations | Operation validation decoupled from `BridgeTransport` (fixes V13 & V14). |

---

## 14. Rejected Alternatives and Reconsideration Triggers

| Alternative | Reason for Rejection | Reconsideration Trigger |
| :--- | :--- | :--- |
| **Option A (Patch Existing 3-Lock Design)** | Three independent locks holding duplicated configuration, generation, and running state are structurally non-linearizable; three prior remediation generations failed to close all cross-lock TOCTOU windows. | None — structurally unsound. |
| **Option C (Pure Swift `actor` Coordinator)** | Swift actors are **reentrant across every `await`** (SE-0306 **[DOC-GUARANTEE]**), meaning an explicit state machine is *still* required to survive suspension points — while forcing an async API break across 49 synchronous tests and still needing a dedicated non-cooperative executor for blocking I/O. | If `VIPDesktop` migrates to a fully `async` bridge API and drops synchronous `PythonBridge` methods in a future major revision. |
| **Option E (Reconstruct from `a25fca9b`)** | High regression risk when re-porting ~2,000 lines of verified C02/C03 JSON span scanning, Personal Local search validation, and presentation logic. | Only if `VIPDesktopApp.swift` is decomposed into separate Swift modules in a post-C03 refactor. |
| **Adopting `swiftlang/swift-subprocess` Now** | `Package.swift` currently has zero external dependencies, and VIP policy prohibits speculative dependency additions during completion-first recovery. | When `swift-subprocess` reaches stable 1.0 and external SwiftPM dependencies are explicitly authorized by the Owner. |

---

## 15. Migration Implications

- **Contained Surface:** Changes remain strictly inside `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (or cleanly split internal files within the `VIPDesktop` target) and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`. Zero modifications to `src/vip_fvs/bridge.py`, `Package.swift`, or Python authorization/debit contracts.
- **API Compatibility:** Existing synchronous `PythonBridge` methods (`start`, `stop`, `run`, `searchPersonalLocalLibrary`, `sourceIdentityPlayback`, legacy `exchange` wrappers) remain signature-compatible while delegating to the dedicated I/O worker and single state machine. `DiscoveryModel` bridges asynchronously via `withCheckedThrowingContinuation` dispatched onto the dedicated I/O queue instead of blocking `Task.detached`.
- **Test Preservation:** All 49 existing test methods in `BridgeEnvelopeTests.swift` remain valid (with any test relying on internal `BridgeOperationOwnership` methods updated cleanly to target `BridgeLifecycleStateMachine`), supplemented by the deterministic verification suite in Section 16.

---

## 16. Deterministic Verification Requirements [PROPOSED]

Because timing-based `Thread.sleep` tests cannot reliably expose generation-custody interleavings, future implementation acceptance must require **deterministic, barrier-controlled concurrency verification**:

1. **Pure State-Machine Exhaustive / Property Tests (No Threads, No OS Processes):**
   - Exhaustively test every `(BridgePhase, Event)` pair in Section 9, verifying S1–S6 and L1–L2 across stale `GenerationID`s, competing `stop()`/`start()`/`ensure()` transitions, `pendingStop` latching during `starting` and `draining`, `invalidatePresentation()` during active exchange (V14), and late exit confirmation after `unresolved`.
2. **Scripted Barrier-Controlled `ChildSession` Fake Tests (Zero Sleeps, Deterministic Interleavings):**
   - **Test V1 (Primary Counterexample):** Two competing recovery callers paused at a barrier after `drainTimedOut`; Caller 1 completes exit + Gen B starts -> release Caller 2 -> assert Caller 2 is denied ownership, Gen B stays `.runningIdle`, and Child B is untouched.
   - **Test V2 (No Wildcard Kill):** Verify `GenerationID` is non-optional at compile time and stale generation termination requests are no-ops.
   - **Test V3 (Quarantine Race):** Corrupt response on Gen A paused before termination while Gen B starts -> assert Gen B is untouched.
   - **Test V4 (Multi-Waiter Exit Latch):** Two callers awaiting exit on the same `ChildSession` both wake immediately on a single `terminationHandler` signal without handler overwrite.
   - **Test V5 (Deferred Pipe Close):** Assert pipe handles are never closed while a fake `read` is still blocked; close occurs only after both `childExitConfirmed` and `finishExchange`.
   - **Test V6 (Unexpected Child Exit):** Child exits mid-exchange -> assert atomic admission closure, zero leaked descriptors, and clean transition to `.stopped` after read unwind.
   - **Test V13 (Legacy + Aggregate `source_identity_playback`):** Verify both `{"occurrence_id"}` (legacy) and `{"occurrence_id", "source_revision_id"}` (aggregate) succeed without corrupting or killing the bridge, and malformed operation payloads do not kill a healthy child.
   - **Test V14 (Presentation Invalidation During Exchange):** Call `invalidatePresentation()` mid-exchange -> assert `.staleOperation` is returned to caller while bridge transitions cleanly back to `.runningIdle` with admission open.
   - **Test No-Replay / Single-Debit Guarantee:** Inject timeout, unexpected exit, and corruption during `search_personal_local_library` -> assert `writeRequest` count is strictly `1` (zero automatic retries).
3. **Sanitizer & Static Verification:**
   - Run Swift 6 strict concurrency checking (`-strict-concurrency=complete`) with zero `@unchecked Sendable` leaks on mutable unsynchronized fields (e.g., `requestCounter`).
   - Run `swift test --sanitize=thread` (TSan) on the barrier-controlled suite to confirm zero data races.

---

## 17. Residual Risks and Evidence Limitations

1. **Static / Source-Level Evidence Only:** Per Section 9 safety boundaries, no Swift compilation, `swift test`, live `Process` launch, or TSan run was executed in this investigation. All 14 verified defects are established by direct source inspection and logical interleaving analysis; runtime frequency under production macOS scheduling is not empirically measured here.
2. **Grandchild Process Group Behavior (H2):** If future Python model runtimes spawn detached or inherited-fd helper processes (e.g., `ffmpeg`, worker pools), `SIGTERM` to the Python PID alone may not close stdout/stderr. Process-group management (`setpgid`/`killpg`) or `kqueue`/`poll` multiplexed reads should be evaluated if real-runtime testing exhibits post-exit pipe hangs.
3. **`SIGKILL` Escalation Policy:** Whether an unresponsive Python child that ignores `SIGTERM` after `childExitTimeout` should be escalated to `SIGKILL` (vs. remaining `.unresolved` to avoid corrupting in-flight SQLite/index writes) is a product/custody policy decision for the Principal Architect and Owner.
4. **macOS 14 Synchronization Primitive Constraint:** `Synchronization.Mutex` (SE-0433) requires macOS 15+. Because `Package.swift` targets `.macOS(.v14)`, the proposed design uses `NSCondition` (available on macOS 14 and supporting condition-variable waiting for bounded transitions) rather than `Synchronization.Mutex`.

---

## 18. External References

1. **Herlihy, M. P., & Wing, J. M. (1990).** *Linearizability: A Correctness Condition for Concurrent Objects.* ACM Transactions on Programming Languages and Systems (TOPLAS), 12(3), 463–492. (Defines linearizability, locality/compositionality, and linearization points.) **[RESEARCH]**
2. **Swift Evolution Proposal SE-0306 — Actors.** `https://github.com/swiftlang/swift-evolution/blob/main/proposals/0306-actors.md` (Documents Swift actor isolation and mandatory reentrancy across `await` suspension points.) **[DOC-GUARANTEE]**
3. **Swift Evolution Proposal SE-0304 — Structured Concurrency & Cooperative Thread Pool Forward-Progress Contract.** `https://github.com/swiftlang/swift-evolution/blob/main/proposals/0304-structured-concurrency.md` (Documents why blocking primitives such as semaphores, locks held across waits, and blocking pipe I/O must not run on Swift's cooperative thread pool.) **[DOC-GUARANTEE]**
4. **Swift Evolution Proposal SE-0433 — Synchronous Mutual Exclusion Lock (`Mutex`).** `https://github.com/swiftlang/swift-evolution/blob/main/proposals/0433-mutex.md` (Documents `Synchronization.Mutex` availability starting macOS 15+, explaining why macOS 14 targets require `NSCondition` / `OSAllocatedUnfairLock`.) **[DOC-GUARANTEE]**
5. **Apple Foundation Documentation — `FileHandle` (`availableData` vs. throwing `read(upToCount:)`).** `https://developer.apple.com/documentation/foundation/filehandle` (Documents legacy `availableData` raising Objective-C `NSFileHandleOperationException` vs. Swift-throwing `read(upToCount:)`, which returns `nil` on EOF and throws `Error` on I/O failure.) **[DOC-GUARANTEE]**
6. **Apple Foundation Documentation — `Process` (`terminationHandler`, `terminate()`, `run()`).** `https://developer.apple.com/documentation/foundation/process` (Documents single `terminationHandler` closure property and lifecycle rules.) **[DOC-GUARANTEE]**
7. **Swift Subprocess (`swiftlang/swift-subprocess`).** `https://github.com/swiftlang/swift-subprocess` (Reference modern Swift subprocess architecture isolating pipe I/O and structured lifecycle management; evaluated and deferred due to VIP's zero-external-dependency constraint.) **[DOC-GUARANTEE]**
8. **VIP Internal Governing Documents Inspected [VERIFIED-SOURCE]:**
   - `AGENTS.md`
   - `docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md`
   - `docs/superpowers/specs/2026-12-13-vip-r279-multi-source-personal-local-library-design.md`
   - `apps/macos/VIPDesktop/Package.swift`
   - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`)
   - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` (`5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`)
   - `src/vip_fvs/bridge.py` (`5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`)
