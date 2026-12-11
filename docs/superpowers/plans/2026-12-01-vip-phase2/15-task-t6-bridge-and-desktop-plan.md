# VIP T6 Persistent Bridge and Native Desktop Implementation Plan

> **Execution:** Root coordinator, in the isolated source snapshot, under Architect ADR-005.

**Goal:** Build a native macOS application that retains one shared Python discovery context over a bounded local JSON Lines subprocess bridge.

**Architecture:** SwiftUI owns UI and process lifecycle; Python remains authoritative for discovery, candidate identity and references. Use serialized UTF-8 JSON Lines over private stdin/stdout pipes, separate stderr, an operation allowlist, strict bounds and typed sanitized errors. No listening socket or new dependency.

**Tech Stack:** Existing Python 3.14.9 venv, Xcode 27.2 Swift 6.4.2, SwiftUI, Foundation `Process`/`Pipe`, AVKit/AVFoundation.

**Spec:** Architect ruling VIP-G02-ADR-005 and Goal 02 sections 14 and 15; canonical Python shared service in `src/vip_fvs/discovery_service.py`.

## Global Constraints

- Keep all changes in `the isolated candidate source snapshot`; this is not a Git worktree.
- Do not install dependencies, load/download a model, or access real/private media.
- Python owns retrieval, attribution, index identity and context-bound candidate refs; Swift owns presentation and playback only.
- Use private stdin/stdout pipes, serialized operations, bounded versioned JSONL, and stderr-only diagnostics.
- Refuse malformed, oversized, unsupported, unknown or expired requests; never expose source paths or raw internal IDs.
- Bridge restart invalidates all prior opaque candidate references.
- Playback and interval timing must remain honest where PTS-to-player mapping is not established.

## Review Focus

- Oversized or malformed UTF-8/JSON lines are refused without crashing the bridge.
- Duplicate or invalid request IDs cannot misassociate responses.
- Unsupported operations and unknown/expired refs fail closed without paths or internal exceptions.
- Search status agrees with whether candidates were returned and keeps refs resolvable in the same process.
- Process termination/restart disposes context; old refs cannot resolve in the successor.

## File map

- Create `src/vip_fvs/bridge.py`: JSONL protocol, strict validation, shared-service routing and bounded response serialization.
- Create `tests/vip_fvs/unit/test_bridge.py`: protocol validation and error contract.
- Create `tests/vip_fvs/integration/test_bridge_discovery.py`: actual generated synthetic index, shared discovery, same-process detail and restart invalidation.
- Create `apps/macos/VIPDesktop/Package.swift` and `Sources/VIPDesktopApp.swift`: native app target and `Process` client.
- Create Swift unit tests for framing, process failure and request correlation.

## Tasks

### Task 1 — Python bridge protocol

**Produces:** `BridgeServer(context).handle_line(bytes) -> bytes`, and `run_stdio(server)` for one-request/one-response JSONL. Protocol version is integer `1`; maximum input and output are each 65,536 UTF-8 bytes; supported operations are `search`, `candidate_detail`, `similarity` and the private `source_playback` locator handoff. The latter is original-source playback admission, not cached preview retrieval. Search accepts `query`, `top_k` and the typed `metadata_filter`; detail and private source playback accept only `candidate_ref`; similarity accepts only `candidate_ref`, `mode`, and `top_k`. Request IDs are nonempty ASCII strings, at most 64 bytes. Errors use stable public codes and contain no exception text.

- [ ] Write failing protocol validation tests for malformed JSON, missing fields, unknown fields/op, invalid IDs, overlong lines and bounded sanitized errors.
- [x] Implement framing/validation and dispatch to `discover`, `_resolve_candidate_reference` and `discover_similar` using one retained `DiscoveryExecutionContext`.
- [x] Verify invalid input never reaches the shared service and valid search produces path-free JSON with status consistent with candidates.

### Task 2 — Real synthetic bridge integration

- [x] Use existing generated-media and persistent-index helpers to create a synthetic generation for bridge integration.
- [x] Launch `python -m vip_fvs.bridge` as a subprocess with explicit manifest/index/runtime arguments; exercise search then candidate detail in one process.
- [x] Restart the bridge and verify prior candidate refs return `UNKNOWN_OR_EXPIRED_REFERENCE`.
- [x] Verify stderr is separate, the output contains one bounded response per input line, and process failure does not emit traceback text on stdout.

### Task 3 — Native Swift process client and app shell

- [x] Build a SwiftUI executable with no network package resolution and launch a window using installed Xcode/Swift toolchain.
- [x] Implement a serialized `Process`/`Pipe` client with asynchronous requests, request ID correlation, bounded line handling and controlled shutdown.
- [x] Build an accessible search form, candidate list and detail selection; display explicit unavailable states, and do not include raw source locators in search cards.
- [ ] Verify Python startup failure, bridge restart and stale reference state are visible and permit a fresh search.

### Task 4 — Media preview boundary

- [x] Add an explicit original-source playback admission request through the shared service before handing a source locator to AVKit; keep cached preview availability separate. The source-use decision is re-read and checked for each request, but only a synthetic local policy artifact is qualified.
- [x] Require a current Gate-0 `SOURCE_PLAYBACK` decision for every source locator handoff; synthetic bridge fixtures cover allow, deny, revocation, missing policy, changed source and stale references.
- [x] Restore and reuse checkpoint `preview_cache.py` identity/admission/safe-open contracts; the local catalog renders synthetic contact sheets and filmstrips, and the bridge and SwiftUI app display cached bytes without the original source.
- [x] Verify backend source-playback admission against generated synthetic media, including byte-change refusal and stale-reference expiry. Actual AVPlayer rendering and elapsed time were observed in the running synthetic app; playback time remains inspection-only and is not mapped to native PTS.
- [x] Observe AVKit refusal for a generated FFV1/MKV file with an explicit unsupported-format status, plus a missing-source refusal. No transcoder or nominal-FPS timing was added; source-native seeking remains unqualified.

## Qualification boundary

The T6 synthetic app milestone remains accepted with limitations under ADR-011. The local bridge+cache suite passed 16 tests, Swift envelope suite passed 3 tests, `compileall` passed, and Xcode Swift tests and release build passed. A generated H.264 source produced search/detail, cached contact sheet and filmstrip output; after moving the source aside, both cached layouts remained available while original playback was refused. FFV1/MKV refusal from the earlier visual milestone remains limited to generated media. Requested visual offsets are not source-native timing. The local source policy file and cache catalog have no independent authenticity provider; byte identity continuity remains unestablished. This work does not establish real-media compatibility, source-native seeking, distribution packaging, hosted CI, frame-accurate player seeking, MCP interoperability or full T6b–T6e completion.
