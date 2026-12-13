# VIP-ANTIGRAVITY-BOOST-03: Independent IPC Protocol Integrity, Error Classification, and Transport Quarantine Research

**Document Type:** Independent Architectural & Protocol Integrity Research Report (Read-Only Audit)  
**Target Repository:** `https://github.com/Centaurioun/video-intelligence-pipeline`  
**Immutable Research Baseline:** `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`)  
**Target PR Branch:** `codex/vip-uni-c03-impl-033-20261213` (reference PR #354)  
**Research Branch:** `research/vip-antigravity-boost-03`  
**Date:** 2026-12-13  

---

## 1. Executive Summary

This report presents an independent, source-backed protocol-integrity and reliability investigation of the Video Intelligence Pipeline (VIP) Swift-to-Python stdio NDJSON IPC layer at rejected C03 candidate commit `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`). All findings are grounded in static inspection of the repository at that exact commit and its verified ancestors; no product source files, tests, dependencies, or governance records were modified, and no builds, tests, or subprocesses were executed.

### Principal Conclusions

1. **Known Residual Defect Confirmed and Materially Broader (`D-01`):**
   A nominal-success outer envelope (`status: "OK"` or `"NO_MATCH"`) carrying an outer `error_code` is indeed misclassified as `BridgeError.transportFailure` in both `decodePersonalLocalSearchResponse` (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:442`) and `decodePersonalLocalPlaybackResponse` (`VIPDesktopApp.swift:488`). Because `isBridgeCorruption` returns `false` and `isNonCorruptOperationError` returns `true`, the corrupt transport **escapes quarantine and remains reusable**. The same flaw affects `status: "ERROR"` envelopes carrying both `error_code` and `result`, `status: "ERROR"`/`"UNAVAILABLE"` envelopes with malformed or mismatched `result` (`VIPDesktopApp.swift:443-451`), and playback `status: "OK"` envelopes missing `result` (`VIPDesktopApp.swift:489`). Crucially, on all ~18 legacy operations, `exchangeOnController` (`VIPDesktopApp.swift:1017-1021`) ignores `error_code` and `result` altogether, allowing contradictory `OK` + `error_code` responses to **both keep the transport reusable and publish untrusted payloads as valid successes** (`DiscoveryModel.applySearchResponse`, `VIPDesktopApp.swift:1637, 1686, 1701`).

2. **Legacy Library Playback Regression (`D-02`):**
   `DiscoveryModel.playLibrarySource` (`VIPDesktopApp.swift:2211-2213`) and `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`VIPDesktopApp.swift:898-900`) omit `source_revision_id`, which is explicitly valid in the Python backend (`src/vip_fvs/bridge.py:485`). However, `exchangeOnController` (`VIPDesktopApp.swift:1026-1028`) unconditionally requires `source_revision_id` *after* writing and reading the wire exchange, throwing `BridgeError.invalidPayload` and **killing and quarantining a healthy child on every legacy library playback**.

3. **Fail-Open Quarantine, Silent Broken-Child Reuse, and Wildcard Generation Kill (`D-03a`, `D-03b`, `D-03c`):**
   - `isBridgeCorruption` (`VIPDesktopApp.swift:1083-1092`) is a fail-open allowlist that omits `BridgeError.processExited` (EOF) and write `POSIXError` (partial write). On `exchangeWithRequestID` (`VIPDesktopApp.swift:947-952`), these leave `admissionOpen == true` and skip quarantine/buffer purge.
   - On `withConfigurationBoundExchange` (`VIPDesktopApp.swift:988-1000`), a write `POSIXError` while `controller.isRunning == true` skips quarantine and calls `finishTransition(..., success: false)`, which sets `shutdownState = .unresolved` **without setting `unresolved = true`** (`VIPDesktopApp.swift:1282-1290`). The next call's `beginTransition()` succeeds and `controller.start` (`VIPDesktopApp.swift:35`) **silently reuses the half-written, framing-corrupted child**.
   - `withConfigurationBoundExchange:988` passes `currentChildGeneration()` instead of the captured `generation` (`line 966`) into `quarantineIfCorrupt`. If concurrent `recoverAfterDrainTimeout()` cleared `activeChildGeneration` to `nil`, `guard generation == currentGeneration` (`VIPDesktopApp.swift:1066`) evaluates `nil == nil` (`true`) and calls `controller.interruptAndWait(..., generation: nil)` and `cleanupAfterExit(generation: nil)`—a **wildcard generation kill** (`VIPDesktopApp.swift:85, 99`) that can terminate a newly launched replacement child.

4. **Framing, Buffering, and Replay/Smuggling Defects (`D-04`):**
   `readResponse` (`VIPDesktopApp.swift:1122-1127`) preserves trailing coalesced or unsolicited lines in `responseBuffer` for future requests and silently skips blank `\n` lines (`line 1126`). `validateBufferedResponseLines` (`VIPDesktopApp.swift:1139-1151`) caps individual lines at 65,536 bytes but imposes **no bound on total `responseBuffer.count`** across coalesced lines. Combined with predictable, unsynchronized sequential request IDs (`"vip-1"`, `"vip-2"`, `VIPDesktopApp.swift:1009-1010`), a misbehaving child can smuggle pre-emitted responses across requests.

5. **Additional Structural & Parser Defects (`D-05`–`D-09`):**
   - Legacy `BridgeEnvelope` decoding happens in `DiscoveryModel` outside quarantine custody (`D-05`), and outbound argument validation occurs post-write (`VIPDesktopApp.swift:1012-1033`).
   - Subprocess pipe I/O lacks `F_SETNOSIGPIPE` suppression, relies on blocking/ObjC-throwing `FileHandle.availableData` (`VIPDesktopApp.swift:78`), checks `child?.isRunning` before reading (`line 77`, risking loss of buffered stdout on fast exit), and calls `JSONSerialization.data` without `isValidJSONObject` (`line 1158`) (`D-06`).
   - Unknown fields are silently ignored; integer PTS ordering (`end_pts_exclusive > start_pts`), positive rational timebase (`timebase_num > 0`, `timebase_den > 0`), approved `evidence_class`, `hits.count <= topK`, and contradictory denial payloads are not validated (`D-07`).
   - `BridgeJSONSpanScanner.stringToken()` (`VIPDesktopApp.swift:405-420`) skips arbitrary bytes after `\` without validating JSON escapes or UTF-8, allocates a new `JSONDecoder()` per key/literal (`lines 358, 398`), and each search response is scanned 3x and decoded 5x (`D-08`).
   - A 1-byte limit discrepancy exists between Swift wire framing (65,536 bytes *including* LF = 65,535 JSON bytes) and standalone decoders (65,536 non-LF bytes), codified in `BridgeEnvelopeTests.swift:909-944` (`D-09`).

### Recommended Architecture
Consolidate protocol integrity into a **4-stage validation pipeline inside physical operation ownership (`exchangeOnController`)** coupled to a **single exhaustive, fail-closed `BridgeFailureDisposition` classifier**:
- **Stage 0 (Pre-Write Gate):** Validate operation, arguments (supporting optional `source_revision_id` for legacy playback), JSON validity, and exact wire size `<= 65,536` incl. LF before touching `stdin`; generate unpredictable per-request IDs under `stateLock`.
- **Stage 1 (Bounded Lockstep Framing):** Enforce `F_SETNOSIGPIPE`, bounded throwing `FileHandle.read(upToCount:)`, total `responseBuffer <= 65,536`, zero tolerance for blank lines or trailing bytes after the first LF.
- **Stage 2 (Strict Shared Outer Envelope Validator):** Single-pass strict RFC 8259 / I-JSON validation enforcing mutually exclusive outer shapes (`{protocol_version, request_id, status, result}` vs. `{protocol_version, request_id, status: "ERROR", error_code}`), exact `request_id` match, and outer/nested status coherence.
- **Stage 3 (Typed Operation Validation Inside Custody):** Decode and validate both Personal Local and legacy payloads inside `exchangeOnController` before returning to `DiscoveryModel`, enforcing PTS, timebase, evidence-class, and strict denial invariants.
- **Fail-Closed Generation-Bound Quarantine:** Default all unexpected, I/O, framing, envelope, payload, and EOF failures to `.quarantineRequired`, closing admission (`unresolved = true`), purging `responseBuffer`, and terminating only the exact non-optional captured `UUID` generation.

---

## 2. Verified Repository Baseline

All baseline identities were verified directly via read-only `git rev-parse`, `git merge-base --is-ancestor`, and `git diff --stat`:

| Artifact / Role | Exact Commit SHA | Exact Tree SHA | Parent SHA | Ancestor of `5efbfefa`? | Commit Subject |
|---|---|---|---|---|---|
| **Rejected C03 candidate** (`origin/codex/vip-uni-c03-impl-033-20261213`) | `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` | `40926d236c09ec751d6f327bc38078c7ce319cb1` | `46c43274a01526a862cd77721b0e4daae13135e2` | HEAD | `fix: bind desktop bridge operations to session custody` |
| **Immediate predecessor** | `46c43274a01526a862cd77721b0e4daae13135e2` | `c0d0c640ac5d4852234ca62a6857830fdab74b3d` | `4e3a21543f158d992fc753a06d672075444eaab7` | YES | `fix: bind desktop bridge lifecycle and capability` |
| **Intermediate C03 commit** | `4e3a21543f158d992fc753a06d672075444eaab7` | — | `0b05a9447904116b407142be100eb3bec0abfb23` | YES | (intermediate C03 commit) |
| **Original C03 checkpoint** (`codex/vip-uni-c03-20261213`) | `0b05a9447904116b407142be100eb3bec0abfb23` | `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5` | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | YES | `feat(vip): bind personal local library search bridge` |
| **Accepted unified portfolio baseline** | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca` | `a9ec4107642e70f7caa020fc7fb009af870a1377` | YES | `feat: adopt accepted native presentation checkpoint` |
| **Accepted governance checkpoint** | `00e3bd739760930a7342639f94c6fa014de3cb61` | `742d5bb71961919bb1a727ad131db6e78fd07145` | `9465c1cc5e92441810660e1d8d7c10f1ab62c176` | NO (sibling) | `docs: finalize operative status under EX-043` |

- **Remote:** `origin` = `https://github.com/Centaurioun/video-intelligence-pipeline.git`.
- **Target branch ref parity:** `origin/codex/vip-uni-c03-impl-033-20261213` resolves to `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`.
- **Diffstat (`a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2..5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`):**
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`: `+1192 / -117`
  - `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`: `+953 / -0`
  - Total: 2 files changed, 2,028 insertions(+), 117 deletions(-).
  - All Python sources (`src/vip_fvs/bridge.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, etc.) and `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift` are unchanged since `a25fca9b`.

---

## 3. Actual Protocol and Framing Specification (Observed in Source)

### 3.1 Transport, Process Ownership, and Concurrency Model
- **Channel:** Local macOS subprocess pipes (`ProcessBridgeChildController`, `VIPDesktopApp.swift:18-105`) communicating with Python `BridgeServer.run_stdio` (`src/vip_fvs/bridge.py:793-818`) over `stdin` (requests) and `stdout` (responses). `stderr` is drained asynchronously and discarded (`VIPDesktopApp.swift:60-61`).
- **Concurrency:** Strictly synchronous, single-flight 1:1 lockstep request/response.
  - Swift enforces single-flight ownership via `BridgeOperationOwnership` (`VIPDesktopApp.swift:1206-1384`).
  - Python processes requests sequentially in a blocking `while True:` loop (`src/vip_fvs/bridge.py:797-817`), writing and flushing exactly one line per request.
  - For cross-surface parity, the Python MCP server (`src/vip_fvs/mcp_server.py:89-180`) similarly enforces single-flight serialization via `asyncio.Lock` and strict `additionalProperties: False` argument validation, and `build_personal_local_library_search_tool` (`src/vip_fvs/mcp_tools.py:565-645`) emits the exact same 7-key success / 3-key error payload schema as `bridge.py:703-753`.

### 3.2 Wire Framing and Byte Limits
- **Encoding:** UTF-8 Newline-Delimited JSON (NDJSON), LF (`0x0a`) terminated.
- **Swift outbound (`encodeBridgeRequest`, `VIPDesktopApp.swift:1154-1162`):**
  - Serializes `{"arguments": ..., "operation": ..., "protocol_version": 1, "request_id": "vip-<N>"}` with `JSONSerialization.data(..., options: [.sortedKeys])`, checks `bytes.count + 1 <= 65_536` (max 65,535 JSON bytes + 1 LF = 65,536 wire bytes), and appends `0x0a`.
- **Python inbound (`run_stdio`, `src/vip_fvs/bridge.py:798-816`; `handle_line`, `bridge.py:195`):**
  - Calls `stream_in.readline(65_538)`. Strips trailing `\n` and optional `\r`. Enforces `len(request) <= 65_536` (accepts up to 65,536 JSON bytes + `\n` = 65,537 wire bytes, or 65,538 with `\r\n`). Empty/whitespace-only lines are ignored (`if not line.strip(): continue`).
- **Python outbound (`BridgeServer._encode`, `src/vip_fvs/bridge.py:546-561`):**
  - Serializes with `json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")`.
  - Enforces `len(encoded) + 1 <= max_bytes` (default `65_536`, i.e., max 65,535 JSON bytes + 1 LF = 65,536 wire bytes). Exception: `inspect_visual_evidence` uses `_visual_rag_max_serialized_bytes` (`bridge.py:241-245`), which can exceed 65,536 bytes.
  - On size overflow, emits an outer transport-error envelope with `error_code: "BRIDGE_RESPONSE_TOO_LARGE"` (or `"VISUAL_RAG_BUDGET_EXCEEDED"`).
- **Swift inbound (`validateBufferedResponseLines`, `VIPDesktopApp.swift:1139-1151`; standalone decoders `432, 480, 1014`):**
  - Wire framing enforces per-line `lineBytes + 1 <= 65_536` and unterminated tail `< 65_536`.
  - Standalone decoders enforce `data.count <= 65_536` (65,536 non-LF bytes).

### 3.3 Request Envelope and Python Validation (`src/vip_fvs/bridge.py:197-210`)
- Exact top-level key set required: `{"protocol_version", "request_id", "operation", "arguments"}`.
- Duplicate keys at any depth rejected via `object_pairs_hook=_unique_object` (`bridge.py:52-58`).
- `protocol_version`: must be exact `int` (not `bool`) equal to `1`.
- `request_id`: must match `[A-Za-z0-9_-]{1,64}\Z`.
- `operation`: must be in the registered handler dispatch table.
- `arguments`: must be a JSON object (`dict`).

### 3.4 Mutually Exclusive Outer Response Envelopes Emitted by Python
The unchanged Python backend emits **only two** mutually exclusive outer response envelope shapes:

1. **Handler-Result Envelope (`src/vip_fvs/bridge.py:222-227`):**
   ```json
   {"protocol_version":1,"request_id":"<id>","status":"OK|NO_MATCH|ERROR|UNAVAILABLE","result":{...}}
   ```
   - **Never** contains outer `error_code`; **always** contains a JSON object `result`.
   - Outer-to-nested `status` mapping (`bridge.py:213-221`):
     - Nested `"HYBRID" | "DENSE_ONLY" | "SPARSE_ONLY"` -> outer `"OK"` (legacy search operations).
     - Nested `"ABSTAIN"` -> outer `"NO_MATCH"` (legacy operations).
     - Nested `"OK" | "NO_MATCH" | "ERROR" | "UNAVAILABLE"` -> outer equals nested.
   - **`search_personal_local_library` (`bridge.py:425-434, 703-753`):**
     - Success / No-Match (7 keys): `status` (`"OK"` iff `hits` non-empty; `"NO_MATCH"` iff `hits` empty), `operation: "personal-local-library-search"`, `query_id`, `snapshot_sha256`, `query_sha256`, `compatibility_sha256`, `hits`.
     - Denial / Unavailable / Error (3 keys): `status` (`"ERROR"` or `"UNAVAILABLE"`), `error_code` (`PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED` | `PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE` | `DISCOVERY_FAILED`), `hits: []`.
   - **`source_identity_playback` (`bridge.py:484-492, 755-779`):**
     - Success: `status: "OK"`, `availability: "AVAILABLE"`, `source_locator: "/..."`, `occurrence_id`, `occurrence_identity_state: "VERIFIED"`, `custody_state: "PRESERVED"`, `source_revision_id`, `playback_identity_continuity: "NOT_ESTABLISHED"`.
     - Unavailable / Denial: `status: "UNAVAILABLE"`, `availability: "UNAVAILABLE"`, `source_locator: null`, `playback_identity_continuity: "NOT_ESTABLISHED"`, `error_code: "SOURCE_PLAYBACK_UNAVAILABLE"`.

2. **Outer Transport-Error Envelope (`BridgeServer._error`, `src/vip_fvs/bridge.py:537-543`):**
   ```json
   {"protocol_version":1,"request_id":"<id>|null","status":"ERROR","error_code":"<CODE>"}
   ```
   - **Always** `status == "ERROR"`, non-empty string `error_code`; **never** contains `result`.
   - `request_id` is `null` only when the request line could not be parsed or had an invalid `request_id`.

---

## 4. Source-Backed Defect Inventory

| ID | Severity | Defect Summary | Exact Source Locations | Impact |
|---|---|---|---|---|
| **D-01** | **CRITICAL** | **Contradictory & malformed outer envelopes misclassified as non-corrupt `transportFailure` (and published as success on legacy ops).** `decodePersonalLocalSearchResponse:442` and `decodePersonalLocalPlaybackResponse:488` check `if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }` *before* verifying `envelope.status == "ERROR"` and `envelope.result == nil`. Search `443-451` falls through to `transportFailure(envelope.status)` when `ERROR`/`UNAVAILABLE` carries a malformed or status-mismatched `result`. Playback `489` throws `transportFailure("OK")` when `status == "OK"` omits `result`. Legacy operations (`1017-1021`) never inspect `error_code` or `result`, allowing contradictory `OK` + `error_code` responses to pass validation and be published as valid successes in `DiscoveryModel.applySearchResponse:1637, 1686, 1701`. | `VIPDesktopApp.swift:442-451, 488-490, 948-950, 991-994, 1017-1021, 1067-1071, 1083-1102, 1637, 1686, 1701` | Corrupt transport escapes quarantine and remains reusable; legacy UI publishes untrusted results as valid successes. |
| **D-02** | **CRITICAL** | **Legacy `source_identity_playback` unconditionally fails and kills healthy bridge child.** `DiscoveryModel.playLibrarySource:2211-2213` and `PythonBridge.sourceIdentityPlayback(occurrenceID:):898-900` omit `source_revision_id` (explicitly optional in `bridge.py:485`). `exchangeOnController:1026-1028` requires `source_revision_id` *after* writing and reading the exchange, throwing `invalidPayload` and quarantining a healthy child. | `VIPDesktopApp.swift:898-900, 1026-1033, 2211-2213`; `src/vip_fvs/bridge.py:485` | Breaks existing legacy library playback and terminates healthy child processes. |
| **D-03a** | **CRITICAL** | **Fail-open quarantine predicate & unhandled post-write EOF / write `POSIXError` in `exchangeWithRequestID`.** `isBridgeCorruption` (`1083-1092`) is an allowlist omitting `BridgeError.processExited` and write `POSIXError`. In `exchangeWithRequestID:947-952`, `corrupt` is `false`, `finishExchange(..., terminal: false)` leaves `admissionOpen == true`, `quarantineIfCorrupt` is skipped, and `responseBuffer` is not purged. | `VIPDesktopApp.swift:947-952, 1083-1102` | Transport fails open on EOF and partial writes; stale buffered bytes and open admission persist. |
| **D-03b** | **CRITICAL** | **Wildcard generation kill via `nil == nil` in `quarantineIfCorrupt`.** `withConfigurationBoundExchange:988` passes `currentChildGeneration()` instead of the captured `generation` (`line 966`). If concurrent `recoverAfterDrainTimeout()` cleared `activeChildGeneration` to `nil`, `guard generation == currentGeneration` (`line 1066`) evaluates `nil == nil` (`true`), invoking `controller.interruptAndWait(..., generation: nil)` and `cleanupAfterExit(generation: nil)`. In `ProcessBridgeChildController:85, 99`, `expectedGeneration == nil` is a wildcard that terminates *any* running child. | `VIPDesktopApp.swift:85, 99, 966, 988, 1065-1076` | Stale failure can asynchronously kill a healthy, newly launched replacement child generation. |
| **D-03c** | **CRITICAL** | **Silent reuse of half-written broken child in `withConfigurationBoundExchange`.** If `writeRequest` throws a `POSIXError` (partial write) while `controller.isRunning == true`, `corrupt == false` and `isNonCorruptOperationError == false`. `quarantineIfCorrupt` is skipped, `responseBuffer` is unpurged, and `finishTransition(..., success: false)` (`line 1289`) sets `shutdownState = .unresolved` *without* setting `unresolved = true`. Because `unresolved` stays `false`, `blockedDisposition` returns `nil`, the next `beginTransition()` succeeds, and `controller.start:35` reuses the framing-corrupted child. | `VIPDesktopApp.swift:35, 988-1000, 1238, 1282-1290` | Subsequent requests are written into a desynchronized stdin stream on a corrupted child. |
| **D-04** | **HIGH** | **Coalesced/unsolicited records buffered, blank lines skipped, unbounded total buffer, predictable `requestCounter`.** `readResponse:1122-1127` keeps trailing lines in `responseBuffer` for future requests and skips empty `\n` lines (`line 1126`). `validateBufferedResponseLines:1139-1151` bounds per-line length but not total `responseBuffer.count`. `requestCounter` (`1009-1010`, unsynchronized) generates predictable sequential IDs (`vip-1`, `vip-2`). | `VIPDesktopApp.swift:1009-1010, 1116-1151` | Enables response smuggling across requests, memory amplification via many short coalesced lines, and silent framing drift. |
| **D-05** | **HIGH** | **Legacy payload decoding outside quarantine custody & post-write argument validation.** ~18 legacy operations decode `BridgeEnvelope` inside `DiscoveryModel` (after `exchangeWithRequestID` returns), so `DecodingError` never triggers quarantine. Meanwhile, `exchangeOnController:1022-1033` validates outbound `query`, `occurrence_id`, and `source_revision_id` *after* `writeRequest` (`1012`) and `readResponse` (`1013`). | `VIPDesktopApp.swift:1012-1034, 1860, 2215` (and legacy `DiscoveryModel` callers) | Legacy payload corruption leaves corrupt transport alive; client-side argument bugs execute on backend (potentially debiting leases) and kill healthy children. |
| **D-06** | **HIGH** | **Subprocess pipe safety & Objective-C exception risks.** No `SIGPIPE` suppression (`F_SETNOSIGPIPE` / `SIG_IGN`) on `stdin` fd; `reader.availableData` (`line 78`) is unbounded, blocking, and raises uncatchable ObjC `NSFileHandleOperationException` on pipe failure; pre-read `child?.isRunning` check (`line 77`) drops buffered stdout if child writes and exits quickly; `JSONSerialization.data` (`line 1158`) lacks `isValidJSONObject` guard (uncatchable ObjC `NSInvalidArgumentException`). | `VIPDesktopApp.swift:65-79, 1158` | Risk of abrupt app crash (`SIGPIPE` or uncatchable ObjC exception) and lost final responses on fast exit. |
| **D-07** | **MEDIUM** | **Unknown keys silently ignored & incomplete semantic/PTS/timebase/denial validation.** Synthesized `Decodable` ignores unexpected outer and nested keys. `PersonalLocalSearchHit` lacks checks for `timebase_num > 0`, `timebase_den > 0`, `end_pts_exclusive > start_pts`, `stream_index >= 0`, `rank >= 1`, `row_id >= 0`, `expected_ordinal >= 0`, approved `evidence_class`, and `hits.count <= topK`. Denial paths accept contradictory fields (`ERROR` with non-empty `hits`; playback `UNAVAILABLE` with `availability: "AVAILABLE"` or non-nil `source_locator`). | `VIPDesktopApp.swift:312-318, 443-474, 493-506`; `PersonalLocalDiscoveryModel.swift:6-86` | Malformed timebases/PTS intervals or contradictory denials can enter UI state without quarantining the transport. |
| **D-08** | **MEDIUM** | **Scanner escape/UTF-8 gaps, `PersonalLocalJSONValue` precision fallback, and parse redundancy.** `BridgeJSONSpanScanner.stringToken()` (`405-420`) skips any single byte after `\` without validating JSON escape grammar, UTF-8, or surrogate pairs. Allocates a new `JSONDecoder()` per object key and primitive literal (`358, 398`). A single search response is scanned 3x and decoded 5x (`548-550, 1015-1025`). `PersonalLocalJSONValue:52-53` falls back from `Int` to `Double` for integers `> Int.max`, silently losing precision. `PersonalLocalSearchResponse:68` declares unused `query: String?` and omits `operation`. | `VIPDesktopApp.swift:358, 390, 398, 405-420, 548-550, 1015-1025`; `PersonalLocalDiscoveryModel.swift:52-53, 68` | Unnecessary CPU/allocator amplification and inconsistent lexical validation vs. Foundation `JSONDecoder`. |
| **D-09** | **LOW/MED** | **1-byte wire vs. standalone limit discrepancy & separate Python-side observations.** Swift wire framing enforces `<= 65,536` bytes *including* LF (`65,535` JSON bytes), while standalone decoders accept `65,536` JSON bytes without LF (codified in `BridgeEnvelopeTests.swift:909-944`). Separate Python-side observations (out of Swift C03 scope unless explicitly widened): `run_stdio:798-816` accepts `65,536` JSON + `\n` (`65,537` wire); `handle_line:197` lacks `parse_constant` guard against inbound `NaN`/`Infinity`; `inspect_visual_evidence` can exceed `65,536` bytes (`241-245`); `_search_personal_local_library` debits a lease before `_encode` checks response size (`555-560`). | `VIPDesktopApp.swift:432, 480, 1014, 1143, 1159`; `BridgeEnvelopeTests.swift:909-944`; `src/vip_fvs/bridge.py:195-197, 241-245, 555-560, 798-816` | Subtle 1-byte boundary mismatch and separate backend hardening items to track independently. |

---

## 5. Concrete Counterexamples

### Counterexample 1 — Contradictory Search `OK` + Outer `error_code` Escapes Quarantine (`D-01`)
```json
{"protocol_version":1,"request_id":"vip-1","status":"OK","error_code":"FAKE_ERR","result":{"status":"OK","operation":"personal-local-library-search","query_id":"q1","snapshot_sha256":"...","query_sha256":"...","compatibility_sha256":"...","hits":[...]}}
```
- **Observed code path:** `decodePersonalLocalSearchResponse:442` sees `envelope.error_code != nil` and throws `BridgeError.transportFailure("FAKE_ERR")` *before* checking `envelope.status == "ERROR"` or `envelope.result == nil`.
- **Result:** `isBridgeCorruption` returns `false`; `isNonCorruptOperationError` returns `true`; `withConfigurationBoundExchange:991-994` calls `finishTransition(..., childRunning: true, success: true)`. **The corrupt transport escapes quarantine and remains reusable.**

### Counterexample 2 — Playback `OK` With Missing `result` Escapes Quarantine (`D-01`)
```json
{"protocol_version":1,"request_id":"vip-1","status":"OK"}
```
- **Observed code path:** `decodePersonalLocalPlaybackResponse:489` executes `guard let resultSpan else { throw BridgeError.transportFailure(envelope.status) }`, throwing `transportFailure("OK")`.
- **Result:** Classified as non-corrupt; **transport remains reusable** despite a structurally invalid `OK` envelope.

### Counterexample 3 — Legacy Search `OK` + Outer `error_code` + Nested `ERROR` Published as Success (`D-01`)
```json
{"protocol_version":1,"request_id":"vip-1","status":"OK","error_code":"BRIDGE_INTERNAL_ERROR","result":{"status":"ERROR","candidates":[{"asset_id":"a1"}]}}
```
- **Observed code path:** `exchangeOnController:1017-1021` checks only `protocol_version == 1`, `request_id == requestID`, and `status` in the 4-value set. It ignores `error_code` and nested `result.status`. `DiscoveryModel.applySearchResponse:1686` checks `response.status == "OK"`.
- **Result:** **Untrusted candidates are published to the UI as a valid search success AND the corrupt transport remains reusable.**

### Counterexample 4 — Legacy `playLibrarySource` Kills Healthy Child (`D-02`)
- **Observed code path:** `DiscoveryModel.playLibrarySource:2211-2213` calls `bridge.sourceIdentityPlayback(occurrenceID: "occ-1")` (`line 898-900`), sending `{"occurrence_id":"occ-1"}`. Python (`bridge.py:485`) accepts the omitted `source_revision_id` and returns a valid `OK` response. Back in Swift, `exchangeOnController:1026-1028` executes `guard let occurrenceID = arguments["occurrence_id"] as? String, let sourceRevisionID = arguments["source_revision_id"] as? String else { throw BridgeError.invalidPayload }`.
- **Result:** `invalidPayload` is classified as `isBridgeCorruption == true`, **terminating and quarantining a healthy child process**.

### Counterexample 5 — Coalesced Pre-Emitted Response Smuggling (`D-04`)
- **Wire input during request `vip-1`:**
  ```text
  {"protocol_version":1,"request_id":"vip-1","status":"OK","result":{...}}\n{"protocol_version":1,"request_id":"vip-2","status":"OK","result":{...}}\n
  ```
- **Observed code path:** `readResponse:1122-1127` extracts line 1 and leaves line 2 in `responseBuffer`. Because `requestCounter` deterministically increments to `"vip-2"`, the next request reads the pre-emitted line 2 directly from `responseBuffer` without reading from the pipe.

### Counterexample 6 — Partial Write in `withConfigurationBoundExchange` Silently Reuses Broken Child (`D-03c`)
- **Observed code path:** `writeRequest` writes partial bytes into `stdin` and throws `POSIXError(.EPIPE)` or short-write error while `controller.isRunning == true`. In `withConfigurationBoundExchange:985-999`: `corrupt == false` (`isBridgeCorruption` omits `POSIXError`), `quarantineIfCorrupt` is skipped, `isNonCorruptOperationError` is `false`, and `finishTransition(..., configuration: nil, childRunning: true, success: false)` sets `shutdownState = .unresolved` **without** setting `unresolved = true` (`line 1289`).
- **Result:** Next call's `beginTransition()` sees `blockedDisposition == nil` and succeeds; `controller.start:35` sees matching configuration and running child and **reuses the half-written, framing-corrupted child**.

### Counterexample 7 — `nil == nil` Wildcard Generation Kill (`D-03b`)
- **Observed code path:** Exchange A on generation `G1` fails with a corrupt error inside `withConfigurationBoundExchange:988`. Concurrently, `recoverAfterDrainTimeout()` cleared `activeChildGeneration = nil`, and Exchange B starts generation `G2`. At `line 988`, `currentChildGeneration()` returns `nil` (or before `G2` sets it), `quarantineIfCorrupt:1066` evaluates `guard generation == currentGeneration` as `nil == nil` (`true`), and calls `controller.interruptAndWait(..., generation: nil)` (`line 1073`). In `ProcessBridgeChildController:85`, `expectedGeneration == nil` bypasses generation matching.
- **Result:** **Stale error from `G1` can terminate replacement generation `G2`.**

---

## 6. Complete Error-Classification Matrix

Every IPC outcome MUST map to one of the 16 canonical categories below:

| # | Outcome Category | Required Validation | Evidence Pub Eligible? | Op Execution Known? | Admission Remains Open? | Quarantine Required? | Cleanup Required? | Transport Reuse Permissible? | User-Visible Error Appropriate? | Recovery Can Proceed? | Prohibit Additional Auth / Debit? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | **Valid success** | Wire `<= 65,536` incl. LF, no trailing bytes, valid UTF-8/JSON, no dup keys, depth `<= 64`, exact outer keys `{protocol_version, request_id, status, result}`, `version == 1`, `request_id` match, valid outer/nested status pair, valid typed payload & domain invariants | **Yes** (if generation & presentation context current) | **Yes** (executed) | **Yes** | No | No | **Yes** | No | N/A | No |
| **2** | **Valid `NO_MATCH`** | Same as #1 + `hits.isEmpty`, non-empty digests (`query_id`, `snapshot_sha256`, `query_sha256`, `compatibility_sha256`), `query_sha256` match, no `error_code` | **Yes** (empty search result / capability evidence) | **Yes** (executed) | **Yes** | No | No | **Yes** | No (empty-results UI) | N/A | No |
| **3** | **Valid abstention** | Same as #1 + legacy op allowlists outer `NO_MATCH` <-> nested `ABSTAIN` (disallowed on Personal Local library search) | **Yes** (as abstention only; never positive match) | **Yes** (executed) | **Yes** | No | No | **Yes** | Yes (abstention notice) | N/A | No |
| **4** | **Valid operation denial** | Exact outer keys `{protocol_version, request_id, status, result}` (NO outer `error_code`), outer `status` in `{"ERROR","UNAVAILABLE"}`, nested `status == outer.status`, non-empty string nested `error_code`, empty `hits` (search) or `availability == "UNAVAILABLE"` & `source_locator == nil` (playback) | **No** (surface denial/unavailable; never promote capability) | **Yes** (cleanly denied/failed by backend) | **Yes** | No | No | **Yes** | Yes (typed denial message) | N/A (transport healthy) | **Yes** (no auto-retry or re-debit) |
| **5** | **Valid transport error** | Exact outer keys `{protocol_version, request_id, status, error_code}` (NO `result`), `status == "ERROR"`, `request_id == expectedRequestID` (`null` is corrupt for a well-formed request), non-empty allowlisted `error_code` | **No** | **Known-not-executed** for `BRIDGE_REQUEST_*`/`PROTOCOL_*`/`OPERATION_*`/`ARGUMENTS_*`; **Uncertain** for `BRIDGE_INTERNAL_ERROR` / `BRIDGE_RESPONSE_TOO_LARGE` | **Yes** for deterministic pre-dispatch codes; **No** for `BRIDGE_INTERNAL_ERROR` or `request_id == null` | **No** for deterministic pre-dispatch codes; **Yes** for `BRIDGE_INTERNAL_ERROR` or `request_id == null` | Only if quarantined | Only for deterministic pre-dispatch codes | Yes | Yes (if quarantined, after confirmed exit) | **Yes** (mandatory for `BRIDGE_RESPONSE_TOO_LARGE` / `BRIDGE_INTERNAL_ERROR` where lease may be debited) |
| **6** | **Invalid outer envelope** | Missing required fields, unknown outer keys, `protocol_version != 1`, invalid `status`, wrong field types | **No** | **Uncertain** | **No** (close atomically) | **Yes** | **Yes** | **No** | Yes (generic protocol integrity error) | Yes, only after confirmed child exit + cleanup | **Yes** |
| **7** | **Contradictory success/error envelope** | Outer `OK`/`NO_MATCH`/`UNAVAILABLE` with outer `error_code`; outer `ERROR` with *both* `error_code` and `result`, or *neither*; outer `OK`/`NO_MATCH` without `result`; nested `error_code` on `OK`/`NO_MATCH`; outer/nested `status` mismatch | **No** | **Uncertain** | **No** | **Yes** | **Yes** | **No** | Yes (protocol integrity error) | Yes, after confirmed exit + cleanup | **Yes** |
| **8** | **Invalid nested operation payload** | Missing/wrong `operation`, `query_sha256` mismatch, zero-hit `OK`, non-empty-hit `NO_MATCH`, invalid PTS/timebase/evidence_class, wrong `occurrence_id`/`source_revision_id`, malformed denial payload, `DecodingError` on legacy or aggregate payload | **No** | **Uncertain** (backend likely executed) | **No** | **Yes** | **Yes** | **No** | Yes | Yes, after confirmed exit + cleanup | **Yes** |
| **9** | **Stale response** | Generation mismatch or superseded `presentationGeneration`/`startupContextID` | **No** (discard) | **Yes** (for old gen) or **Uncertain** | **No** for old gen; unaffected for new gen | **No** (MUST NOT kill replacement gen) | Only for old gen if still alive | **No** for old gen | No (silent discard) | N/A | **Yes** |
| **10** | **Mismatched request identity** | `envelope.request_id != expectedRequestID` (including `null` or prior/future ID) | **No** | **Uncertain** (stream desynchronized) | **No** | **Yes** | **Yes** | **No** | Yes | Yes, after confirmed exit + cleanup | **Yes** |
| **11** | **Transport termination** | Stdout EOF (`processExited`), unexpected child crash/exit | **No** | **Uncertain** (if post-write) | **No** | **Yes** (reconcile/terminate & purge buffer) | **Yes** | **No** | Yes (bridge stopped) | Yes, after confirmed exit + cleanup | **Yes** |
| **12** | **Pre-write request rejection** | Pre-write validation fails (`requestTooLarge`, invalid client arguments, non-JSON arguments, `notRunning` before write) | **No** | **Yes** (known NOT executed) | **Yes** (if child was healthy) | **No** | **No** | **Yes** (wire untouched) | Yes | N/A | No (nothing debited) |
| **13** | **Partial write** | `writeRequest` throws `EPIPE`/short-write/`POSIXError` after 1+ bytes may have entered pipe | **No** | **Uncertain** (stdin framing corrupted) | **No** (`unresolved = true`) | **Yes** | **Yes** | **No** | Yes | Yes, after confirmed exit + cleanup | **Yes** |
| **14** | **Post-write uncertain execution** | Drain timeout, read timeout, cancellation, or I/O error after `writeRequest` began | **No** | **Uncertain** | **No** (`unresolved = true` until confirmed exit) | **Yes** | **Yes** | **No** | Yes | Only after confirmed child exit (`interruptAndWait` succeeds) | **Yes** |
| **15** | **Oversized or malformed record** | Wire line `> 65,536` incl. LF, unterminated tail `>= 65,536`, total buffer `> 65,536`, blank `\n` line, invalid UTF-8, malformed JSON, duplicate key, depth `> 64`, non-finite float | **No** | **Uncertain** | **No** | **Yes** | **Yes** | **No** | Yes | Yes, after confirmed exit + cleanup | **Yes** |
| **16** | **Unexpected extra response** | Any trailing bytes remaining in `responseBuffer` after extracting the single expected LF-delimited response (coalesced/unsolicited record) | **No** (reject even if line 1 looked valid) | **Uncertain** (stream integrity violated) | **No** | **Yes** | **Yes** | **No** | Yes | Yes, after confirmed exit + cleanup | **Yes** |

---

## 7. Parser, Edge-Case, and Resource-Limit Assessment

### 7.1 Mandatory Edge-Case Classification Table

| Edge Case | Classification | Source Evidence & Notes |
|---|---|---|
| Contradictory success/error envelopes | **Confirmed current defect** | `D-01`: `VIPDesktopApp.swift:442, 450, 488, 1017-1021`. |
| Missing fields | **Confirmed current defect** | `D-01`: Playback `OK` without `result` -> `transportFailure("OK")` (`489`); search `ERROR` without `result` -> `transportFailure` (`450`). |
| Unexpected fields | **Confirmed current defect** | `D-07`: Synthesized `Decodable` silently drops unknown outer and nested keys. |
| Duplicate keys at arbitrary nesting depths | **Previously addressed defect** | `BridgeJSONSpanScanner:348-370` tracks per-object key sets up to depth 64 including Unicode-escaped keys. |
| Invalid UTF-8 | **Correct existing behavior** *(partial scanner gap)* | Rejected by `JSONDecoder` / Swift `String` decoding, though `BridgeJSONSpanScanner.stringToken():405-420` does not validate UTF-8 during scanning. |
| Malformed JSON | **Previously addressed defect** | Rejected by `BridgeJSONSpanScanner` + `JSONDecoder`; quarantined as corrupt. |
| Excessive JSON nesting | **Previously addressed defect** | `maximumNestingDepth = 64` in `BridgeJSONSpanScanner:331` rejects the 66th nested container. |
| Non-finite numeric values (`NaN`/`Infinity`) | **Correct existing behavior** (Swift & Python outbound) / **Hypothetical risk** (Python inbound) | Swift `JSONDecoder` defaults to `.throw`; Python `_encode` sets `allow_nan=False`. Separate Python inbound gap: `bridge.py:197` omits `parse_constant`. |
| Extreme numeric exponents (`1e400`, `1e-400`) | **Correct existing behavior** (`1e400`) / **Hypothetical risk** (`1e-400`) | `1e400` rejected by Swift `JSONDecoder`; `1e-400` underflows to `0.0` per IEEE 754 `strtod`. |
| Exact integer values above `2^53` | **Previously addressed defect** (PTS `Int64`) / **Confirmed current defect** (`PersonalLocalJSONValue`) | `PersonalLocalSearchHit` uses `Int64` (`9007199254740993` tested); `PersonalLocalJSONValue:52-53` falls back from `Int` to `Double` for integers `> Int.max`. |
| Native PTS preservation | **Confirmed current defect** | `Int64` preserved, but `end_pts_exclusive > start_pts` and non-negative bounds are not enforced (`D-07`). |
| Rational timebase preservation | **Confirmed current defect** | `timebase_num` and `timebase_den` decoded as `Int64`, but `> 0` invariant is not enforced (`D-07`). |
| Request ID mismatches | **Previously addressed defect** | Verified and quarantined (`VIPDesktopApp.swift:436, 484, 1018`). |
| Replay | **Confirmed current defect** | `D-04`: Predictable `requestCounter` (`vip-1`, `vip-2`) + retained coalesced lines in `responseBuffer`. |
| Incorrect nested operation identifiers | **Previously addressed defect** | Verified for `search_personal_local_library` (`VIPDesktopApp.swift:455-456`). |
| Inconsistent outer and nested status | **Confirmed current defect** | `D-01`: Search `ERROR`/`UNAVAILABLE` mismatch falls through to non-corrupt `transportFailure` (`443-451`); legacy ops ignore nested status (`1017-1021`). |
| Partial records | **Correct existing behavior** | Buffered across chunks until LF (`VIPDesktopApp.swift:1116-1137`). |
| Split records | **Correct existing behavior** | Reassembled cleanly across `readChunk` calls (`BridgeEnvelopeTests.swift`). |
| Coalesced records | **Confirmed current defect** | `D-04`: Trailing lines silently retained in `responseBuffer` and served to subsequent requests (`1122-1127`). |
| Unsolicited extra records | **Confirmed current defect** | `D-04`: Trailing unsolicited records and blank `\n` lines (`1126`) are not rejected. |
| EOF | **Confirmed current defect** | `D-03a`, `D-06`: `processExited` omitted from `isBridgeCorruption`; pre-read `child?.isRunning` race (`77`). |
| Partial writes | **Confirmed current defect** | `D-03a`, `D-03c`, `D-06`: Write `POSIXError` omitted from `isBridgeCorruption`, silently reuses broken child in `withConfigurationBoundExchange`, no `F_SETNOSIGPIPE`. |
| Oversized records | **Previously addressed defect** | Per-line `> 65,536` incl. LF rejected and quarantined (`1143`). |
| Buffer growth | **Confirmed current defect** | `D-04`: `validateBufferedResponseLines:1139-1151` checks per-line size, not total `responseBuffer.count`. |
| Exact 65,536-byte wire maximum incl. LF | **Previously addressed defect** | Enforced on Swift wire (`1143, 1159`) and Python `_encode` (`bridge.py:555`). |
| Difference between wire and standalone decoder limits | **Confirmed current defect** | `D-09`: Wire allows 65,535 JSON + 1 LF = 65,536; standalone decoders accept 65,536 non-LF bytes (`BridgeEnvelopeTests.swift:909-944`). |
| Valid authorization denial | **Previously addressed defect** | `PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED` classified as non-corrupt `operationFailure` (`447`). |
| Invalid or contradictory denial | **Confirmed current defect** | `D-01`, `D-07`: `ERROR`/`UNAVAILABLE` with non-empty `hits`, playback `UNAVAILABLE` with `availability: "AVAILABLE"` or non-nil `source_locator`, or outer `error_code` + `result`. |
| Transport termination | **Confirmed current defect** | `D-03a`, `D-03c`: `processExited` not in `isBridgeCorruption`; admission not closed on `exchangeWithRequestID`. |
| Uncertain post-write execution | **Confirmed current defect** | `D-03a`, `D-03c`: Write errors and EOF do not close admission / set `unresolved = true`. |
| Stale generation responses | **Confirmed current defect** | `D-03b`: `nil == nil` wildcard kill in `quarantineIfCorrupt:1066` when `currentChildGeneration()` returns `nil`. |
| Live runtime macOS pipe/process behavior | **Operational behavior not observed** | Read-only research constraint (Section 10): no builds, tests, or subprocesses executed. |

### 7.2 Parser Interoperability & Resource-Limit Critique
- **RFC 8259 / RFC 7493 (I-JSON) Interoperability:** RFC 8259 §4 warns that duplicate member names produce unpredictable parser behavior, and RFC 7493 §2.2 forbids them outright. Apple's `JSONSerialization` silently applies last-writer-wins; VIP's choice to pre-scan for duplicate keys before `JSONDecoder` is architecturally sound, but the current `BridgeJSONSpanScanner` has two flaws:
  1. **Lexical divergence:** `stringToken()` (`VIPDesktopApp.swift:405-420`) skips any single byte after `\` without validating JSON escape sequences (`\"`, `\\`, `\/`, `\b`, `\f`, `\n`, `\r`, `\t`, `\uXXXX`), UTF-8 sequences, or lone UTF-16 surrogates (RFC 7493 §2.3).
  2. **Allocator & parse amplification:** `BridgeJSONSpanScanner` instantiates a new `JSONDecoder()` per object key and per primitive literal (`lines 358, 398`), and a single `search_personal_local_library` exchange runs `BridgeJSONSpanScanner` **3 times** and `JSONDecoder` **5 times** (`lines 548-550, 1015-1025`). Replacing this with a single-pass strict RFC 8259/I-JSON byte-level validator + **one** typed `JSONDecoder` pass eliminates both lexical gaps and O(N) allocator churn.
- **Bounded Framing & Subprocess Pipes:** POSIX pipes do not preserve message boundaries; `read()` may split a single line or coalesce multiple lines, and writing to a closed pipe delivers `SIGPIPE` (default action: process termination) unless `F_SETNOSIGPIPE` is set via `fcntl(2)`. Foundation's legacy `FileHandle.availableData` blocks without a size cap and raises uncatchable Objective-C `NSFileHandleOperationException` on pipe errors; Swift callers should use throwing `FileHandle.read(upToCount:)` bounded to the remaining budget of the 65,536-byte single-record cap, and remove the pre-read `child?.isRunning` gate (`VIPDesktopApp.swift:77`) so final flushed stdout bytes are never dropped if the child exits immediately after writing.

---

## 8. Recommended Validation Architecture

Validation MUST be enforced inside physical operation ownership (`exchangeOnController`) through four sequential, non-bypassable stages:

```text
[Caller]
   │
   ▼
Stage 0: Pre-Write Request Gate (non-corrupt on failure; wire untouched)
   ├─ Validate operation allowlist & client arguments (support optional source_revision_id for legacy playback)
   ├─ Validate JSONSerialization.isValidJSONObject(arguments)
   ├─ Generate unpredictable request_id ("vip-<counter>-<randomHex8>") under stateLock (<= 64 ASCII chars)
   └─ Serialize & enforce exact wire length <= 65,536 bytes incl. LF
   │
   ▼
Stage 1: Bounded Lockstep Wire Framing (corrupt/quarantine on any failure)
   ├─ Write full request with F_SETNOSIGPIPE; any partial/short write or POSIXError -> Quarantine
   ├─ Read with bounded throwing FileHandle.read(upToCount:) without pre-read isRunning gate
   ├─ Enforce total responseBuffer.count <= 65,536 bytes at all times
   ├─ Reject blank LF-only lines (0 JSON bytes)
   └─ Reject ANY trailing bytes after first LF (zero tolerance for coalesced/unsolicited records)
   │
   ▼
Stage 2: Strict Shared Outer Envelope Validator (single source of truth)
   ├─ Single-pass strict RFC 8259 / I-JSON scan (UTF-8, escapes, surrogates, no dup keys, depth <= 64, finite numbers)
   ├─ Enforce exact mutually exclusive outer key sets:
   │    • Shape A (Handler Result): {"protocol_version","request_id","status","result"}
   │      - error_code MUST be absent; result MUST be JSON object; status in {"OK","NO_MATCH","ERROR","UNAVAILABLE"}
   │    • Shape B (Transport Error): {"protocol_version","request_id","status","error_code"}
   │      - result MUST be absent; status MUST be "ERROR"; error_code MUST be non-empty allowlisted string
   ├─ Verify exact integer protocol_version == 1 and request_id == expectedRequestID
   └─ Verify outer-vs-nested status coherence (preserving legacy HYBRID/DENSE_ONLY/SPARSE_ONLY -> OK and ABSTAIN -> NO_MATCH)
   │
   ▼
Stage 3: Operation-Specific Typed Validation Inside Quarantine Custody
   ├─ Personal Local Search: exact operation, query_sha256 == submittedDigest, non-empty hits on OK,
   │    empty hits on NO_MATCH/ERROR/UNAVAILABLE, hits.count <= topK, end_pts_exclusive > start_pts,
   │    timebase_num > 0, timebase_den > 0, stream_index >= 0, rank >= 1, row_id >= 0,
   │    expected_ordinal >= 0, approved evidence_class, strict denial shape
   ├─ Source Identity Playback: occurrence_id match, VERIFIED/PRESERVED states, absolute source_locator on OK,
   │    exact source_revision_id match WHEN requested (non-empty string on legacy occurrence-only calls),
   │    strict denial shape (availability == "UNAVAILABLE", source_locator == nil, non-empty error_code)
   └─ Legacy Operations (~18 ops): decode & validate BridgeEnvelope inside exchangeOnController so any
        DecodingError or outer/nested contradiction quarantines the transport before returning to DiscoveryModel
```

---

## 9. Recommended Quarantine and Reuse Policy

1. **Single Exhaustive Fail-Closed Classifier (`BridgeFailureDisposition`):**
   Replace the three divergent predicates (`isBridgeCorruption`, `isNonCorruptOperationError`, and inline checks in `quarantineIfCorrupt`) with one centralized classifier:
   - `.preWriteRejected`: Pre-write gate failed (`requestTooLarge`, invalid client arguments, `notRunning` before write). Transport was untouched -> admission stays open, transport remains reusable, no quarantine.
   - `.typedNonCorruptFailure`: Strictly verified Stage-2/Stage-3 operation denial (`operationFailure`) OR verified deterministic pre-dispatch Stage-2 transport error (`BRIDGE_REQUEST_*`, `PROTOCOL_*`, `OPERATION_*`, `ARGUMENTS_*`) with exact `request_id` match and clean framing -> admission stays open, transport remains reusable, no quarantine, **prohibit automatic retry or re-debit**.
   - `.staleSuperseded`: Generation or presentation context superseded -> discard silently, **never** touch or terminate the active replacement generation.
   - `.quarantineRequired` (**DEFAULT for ALL other errors**, including `processExited`, write/read `POSIXError`, `invalidEnvelope`, `invalidPayload`, `responseMismatch`, `responseTooLarge`, `DecodingError`, `BridgeJSONValidationError`, `BRIDGE_INTERNAL_ERROR`, `BRIDGE_RESPONSE_TOO_LARGE`, blank/coalesced trailing bytes, timeout) -> atomically close admission (`unresolved = true`), purge `responseBuffer`, terminate **only the exact captured `UUID` generation**, and permit restart only after confirmed child exit + cleanup.

2. **Strict Generation-Bound Quarantine Invariants:**
   - Capture `let generation: UUID` once at exchange start and pass that exact non-optional `UUID` to `quarantineIfCorrupt`.
   - In `quarantineIfCorrupt`: require `guard let generation, generation == currentGeneration else { return }` so `nil == nil` can never trigger a wildcard kill.
   - In `finishTransition(..., success: false)`: whenever `childRunning == true`, unconditionally set `unresolved = true` so a broken child can never be silently reused on the next call.
   - Never auto-retry or re-debit backend authorization after any post-write failure.

---

## 10. Compatibility Implications

- **Unchanged Python Backend:** All recommended Swift changes are 100% wire-compatible with the unchanged `src/vip_fvs/bridge.py`, `src/vip_fvs/mcp_server.py`, and `src/vip_fvs/mcp_tools.py`.
- **Legacy `source_identity_playback` Restored:** Allowing optional `source_revision_id` in Stage 0 / Stage 3 restores `DiscoveryModel.playLibrarySource` (`VIPDesktopApp.swift:2211-2213`) while preserving exact-pair `(occurrence_id, source_revision_id)` enforcement whenever `source_revision_id` is supplied (Personal Local playback).
- **Legacy Search & Abstention Preserved:** Retaining the explicit outer-to-nested mapping (`HYBRID|DENSE_ONLY|SPARSE_ONLY -> OK`, `ABSTAIN -> NO_MATCH`) from `bridge.py:213-221` preserves all legacy discovery and abstention flows.
- **Existing Unit Test Fixtures (`BridgeEnvelopeTests.swift`):**
  - `BridgeEnvelopeTests.swift:406, 910` uses non-64-hex placeholder digests (`"b"`, `"c"`, `"a"`).
  - `BridgeEnvelopeTests.swift:947` includes `"error_code": null` on a playback `OK` response.
  - `BridgeEnvelopeTests.swift:909-923` explicitly tests standalone `decodePersonalLocalSearchResponse` at 65,536 non-LF bytes, whereas `925-944` tests wire framing at 65,536 bytes *including* LF.
  - Tightening hex-digest length checks, rejecting explicit `"error_code": null`, or reducing standalone decoders to 65,535 bytes requires deliberate alignment with these existing test fixtures.

---

## 11. Deterministic Regression Requirements

All fixes should be verified by deterministic unit tests in `BridgeEnvelopeTests.swift` using `ControlledBridgeChild`:

1. **Contradictory outer envelopes:** `OK` + outer `error_code` (with and without `result`), `NO_MATCH` + outer `error_code`, `UNAVAILABLE` + outer `error_code`, `ERROR` + `error_code` + `result`, `ERROR` with neither, playback `OK` without `result` -> all must classify as `.quarantineRequired`, close admission, and terminate the child.
2. **Legacy operation custody:** Legacy `search` / `search_hybrid` receiving `OK` + outer `error_code`, nested `ERROR` under outer `OK`, or malformed `BridgeResult` -> must NOT publish candidates and MUST quarantine the child.
3. **Legacy vs. Personal Local playback:** `source_identity_playback` with `{"occurrence_id"}` only -> succeeds without quarantine; with `{"occurrence_id", "source_revision_id"}` and mismatched `source_revision_id` -> fails and quarantines.
4. **Post-write EOF & partial write:** `processExited` and write `POSIXError` in *both* `exchangeWithRequestID` and `withConfigurationBoundExchange` -> close admission, set `unresolved = true` if child is running, purge `responseBuffer`, and block reuse until confirmed exit.
5. **No wildcard generation kill:** `quarantineIfCorrupt` when `activeChildGeneration` is `nil` after concurrent recovery -> must NOT terminate a replacement child.
6. **Framing & buffer limits:** Coalesced two-line response (`vip-1\nvip-2\n`), unsolicited trailing bytes after LF, blank `\n` line, and total buffer `> 65,536` across multiple short lines -> reject and quarantine immediately on request 1.
7. **Pre-write argument rejection:** Invalid client arguments -> fail before `writeRequest` without quarantining a healthy child.
8. **Domain & denial invariants:** `end_pts_exclusive <= start_pts`, `timebase_num <= 0`, `timebase_den <= 0`, invalid `evidence_class`, `hits.count > topK`, `ERROR` with non-empty `hits`, and playback `UNAVAILABLE` with `availability: "AVAILABLE"` or non-nil `source_locator` -> classify as `.quarantineRequired` and quarantine.

---

## 12. Prioritized Recommendations

- **P0 — Immediate C03 Recovery Blockers:**
  1. Fix `D-01`: Enforce strict mutually exclusive outer envelope validation and outer/nested status coherence across both Personal Local and legacy operations.
  2. Fix `D-02`: Restore optional `source_revision_id` for legacy `source_identity_playback` and move outbound argument checks pre-write.
  3. Fix `D-03a/b/c`: Introduce centralized fail-closed `BridgeFailureDisposition`, quarantine on `processExited` and write errors, set `unresolved = true` in `finishTransition` on failure with running child, pass captured `generation` at `line 988`, and forbid `nil == nil` in `quarantineIfCorrupt`.
- **P1 — Framing & Transport Hardening:**
  4. Fix `D-04`: Reject coalesced/trailing bytes and blank lines, enforce total `responseBuffer <= 65,536`, and randomize request ID suffixes under `stateLock`.
  5. Fix `D-05`: Move legacy `BridgeEnvelope` decoding inside `exchangeOnController` quarantine custody.
  6. Fix `D-06`: Set `F_SETNOSIGPIPE`, switch to bounded throwing `FileHandle.read(upToCount:)`, remove pre-read `isRunning` gate, and guard `JSONSerialization` with `isValidJSONObject`.
- **P2 — Semantic & Parser Hardening:**
  7. Fix `D-07` & `D-08`: Enforce strict outer key allowlist, PTS/timebase/denial/`evidence_class` bounds, and replace multi-scan/multi-decode with a single-pass strict RFC 8259/I-JSON validator + one typed decode.
- **P3 — Separate Python-Side Follow-Up (Out of Swift C03 Scope):**
  8. Track `bridge.py` inbound `parse_constant` guard, 1-byte `run_stdio` alignment, and lease-debit vs. `_encode` size-overflow ordering as a separate backend task without widening C03 scope.

---

## 13. Rejected Alternatives and Reconsideration Triggers

| Rejected Alternative | Reason for Rejection | Reconsideration Trigger |
|---|---|---|
| Replacing NDJSON with length-prefixed framing, gRPC, or CBOR | Breaks compatibility with unchanged Python `BridgeServer` and widens C03 scope. | Product requires binary media payloads or multi-megabyte streaming responses. |
| Using `JSONSerialization` instead of duplicate-key pre-scan + `JSONDecoder` | Silently drops duplicate keys (last-writer-wins) and risks `NSNumber`/double integer coercion. | Never for duplicate-key-sensitive or `Int64` PTS protocols. |
| Auto-retrying failed post-write requests on a fresh child | Violates backend authorization custody and risks double-debiting Personal Local query leases (`bridge.py:718`). | Backend introduces idempotent client-token lease deduplication. |
| Allowing pipelined/coalesced multi-response buffering | Unnecessary for single-flight lockstep IPC and enables response smuggling/desynchronization. | Explicit protocol v2 adoption of multiplexed concurrent IPC. |

---

## 14. Evidence Limitations

- **Static Read-Only Audit:** All conclusions derive from static inspection of commit `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` and its verified ancestors.
- **Unobserved Runtime Behavior:** Live macOS `Process`/`Pipe` execution, `swift test`, `pytest`, actual `SIGPIPE` / `NSFileHandleOperationException` triggers, and exact macOS SDK `JSONDecoder` integer-from-float coercion (`"1.0"` / `"1e3"` into `Int64`) were **not observed** per Section 10 read-only constraints.
- **Legacy Handler Exhaustiveness:** `BridgeResult` (`VIPDesktopApp.swift:606-643`) is a flat union across ~18 legacy operations; while outer/nested status mapping in `bridge.py:213-227` was verified, an exhaustive field-by-field audit of all ~18 legacy Python handlers (`bridge.py:260-535`) was not performed and should precede tightening legacy Stage-3 schemas.
- **Independence Boundary:** GitHub PR #354 comments and any other Boost reports were not inspected prior to freezing these conclusions.

---

## 15. External References

1. **RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format** (T. Bray, Dec 2017): §4 (duplicate object member names), §6 (IEEE 754 numeric interoperability), §8.1 (UTF-8), §9 (parser limits & nesting).
2. **RFC 7493 — The I-JSON Message Format** (T. Bray, Mar 2015): §2.1 (numeric precision), §2.2 (prohibition of duplicate member names), §2.3 (UTF-8 / no lone surrogates).
3. **Apple Foundation Documentation — `JSONDecoder` & `FileHandle`:** `JSONDecoder.NonConformingFloatDecodingStrategy` (default `.throw`), throwing `FileHandle.read(upToCount:)` vs. legacy `availableData` ObjC `NSFileHandleOperationException`.
4. **macOS / BSD `fcntl(2)` & POSIX Pipes:** `F_SETNOSIGPIPE` on pipe descriptors to convert `SIGPIPE` termination into catchable `EPIPE`.
5. **Python 3 `json` Standard Library Documentation:** `json.loads(..., object_pairs_hook=..., parse_constant=...)` and `json.dumps(..., allow_nan=False)`.
6. **NDJSON Specification (`ndjson.org`):** Newline-delimited JSON framing semantics (`0x0a` record boundary, UTF-8 encoding).
