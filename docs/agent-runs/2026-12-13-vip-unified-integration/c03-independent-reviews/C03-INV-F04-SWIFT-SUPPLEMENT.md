# C03 Independent Review F04 — Swift Transport Supplement

**Disposition:** Two Swift transport findings substantiated from source; runtime impact remains `NOT_OBSERVED`.
**Frozen source base:** `0b05a9447904116b407142be100eb3bec0abfb23` / tree `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5`.
**Review branch / PR:** `docs/vip-uni-c03-review-f04-20261213` / Draft PR #351.
**Scope:** Source and test review of `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`. The original F04 memo remains unchanged. No product source/test edits, app operation, or test execution was performed.

## Finding F04-S1 — Recursive JSON scanner has no nesting limit

**Severity:** Medium (availability risk in the desktop process; actual crash threshold and exploitability are unverified).
**Validity:** Substantiated structurally; runtime outcome `NOT_OBSERVED`.

`BridgeJSONSpanScanner.value()` recursively calls `object()` or `array()` for each nested container, and those recurse through `value()` again (`VIPDesktopApp.swift:267-293`). `resultSpan()` runs the scanner before Foundation's `JSONDecoder` (`:228-235`, `:827-830`, `:322-325`). The line cap is 65,536 bytes (`:7`, `:850`), but the scanner has no depth counter or nesting ceiling. A short input containing thousands of nested `[`/`]` pairs inside an envelope can therefore drive unbounded Swift call-stack depth before the JSON decoder gets an opportunity to reject it. Stack exhaustion could terminate the desktop process; that consequence is plausible from the recursive source structure, but was not executed or measured.

**Minimal alternative:** Add an explicit maximum nesting depth to the scanner and reject before recursing past it; select/document a limit compatible with ordinary bridge payloads. Alternatively replace recursive scanning with an iterative bounded-depth parser. Keep the byte cap as a separate bound.

**Test gap:** The aggregate tests cover nested payload semantics and integer PTS, but no test constructs deeply nested arrays/objects and verifies deterministic rejection without a crash (`BridgeEnvelopeTests.swift:186-251`). Add boundary tests at the accepted depth and one level above it. A test should exercise the scanner through the same decoder path used by transport.

## Finding F04-S2 — Oversized response failure leaves the line stream reusable and buffered

**Severity:** Medium (availability and response/request association integrity after malformed or oversized child output).
**Validity:** Valid from source control flow; recovery failure is inferable, but its effect was not runtime-reproduced.

`readResponse(from:)` first returns any newline-delimited record already in `responseBuffer` without checking that record's size (`VIPDesktopApp.swift:839-845`). In the read loop, it appends `availableData` and throws `responseTooLarge` if the whole buffer exceeds `maximumBridgeLineBytes + 1` before extracting a newline-delimited line (`:846-857`). The throwing path does not discard through LF, clear the buffer, terminate/restart the child, or mark the bridge unresolved. `exchangeWithRequestID` only validates the parsed envelope after `readResponse` returns and its defer releases the exchange token without quarantining the process on decode, identity, or status failure (`:810-835`).

Counterexample: the pipe supplies an oversized newline-terminated response in one `availableData` chunk. The first call appends it and throws at `:850-852`, leaving the oversized bytes and LF buffered. A later exchange enters the initial buffered-newline path and returns that line without a byte-limit check (`:840-845`); generic exchange then scans/decodes it and can return an oversized `Data` if its envelope is otherwise valid. If the overlong record has no LF yet, the stale buffer remains and subsequent reads keep appending until another throw or EOF. In either case, a failed read does not restore a known framing boundary. For a mismatched but well-formed response, the line itself is consumed, but the child remains eligible for later exchanges despite an untrusted protocol event.

**Minimal alternative:** Treat framing/JSON/envelope mismatch as a tainted transport: close admission, terminate/reap the child under the existing lifecycle controls, clear `responseBuffer` only after confirmed exit, and require a fresh launch before the next request. At minimum, enforce the size check on every returned line, including the buffered fast path, and drain/discard an oversized record through LF before reuse. Quarantining the process on protocol mismatch is safer than trusting that the peer's next line is aligned.

**Test gap:** The current size test validates only `decodePersonalLocalSearchResponse` at 65,536 bytes and above (`BridgeEnvelopeTests.swift:238-251`). It does not exercise `PythonBridge.readResponse` at the boundary, a chunk containing multiple lines, an oversized line with LF, an overlong line split across chunks, or reuse after mismatched/corrupted output. Add transport-level tests for exact limit, one byte over, split chunks, buffered subsequent records, mismatch followed by another request, and quarantine/relaunch behavior.

## Areas reviewed without a finding

- **Protocol version and request identity:** The request uses monotonically incremented `vip-<counter>` IDs and protocol version 1; generic transport requires version 1, matching request ID, and an allowed outer status (`VIPDesktopApp.swift:817-835`). The Personal Local search and playback decoders independently recheck version and expected request ID (`:322-330`, `:368-375`).
- **Aggregate search status semantics:** Search decoding distinguishes transport-level `error_code`, transport errors/unavailable, operation errors, and successful result payloads. For success it requires nested status equal to the envelope status, only `OK`/`NO_MATCH`, operation identity, non-empty query/snapshot/compatibility IDs, query digest match, and empty hits for `NO_MATCH` (`:329-360`). Playback also requires nested status equal outer status and verifies the requested occurrence/revision pair (`:374-391`). No contradictory success/failure case was demonstrated from source.
- **Duplicate keys and malformed tokens:** The scanner tracks decoded keys in each object recursively, rejecting duplicate keys (`:244-265`), validates structural delimiters and string control bytes (`:279-310`), then callers pass the entire frame to `JSONDecoder` (`:325`, `:830`) which validates JSON tokens/escapes. Scanner bare-token scanning is intentionally permissive structurally, but the follow-on decoder is the syntax validator. Duplicate-key rejection has a dedicated aggregate test (`BridgeEnvelopeTests.swift:200-206`); general malformed token cases and duplicate keys at multiple depths are not covered in the reviewed test file.
- **Integer PTS:** `PersonalLocalSearchHit` and its PTS/timebase properties decode to Swift `Int` (`PersonalLocalDiscoveryModel.swift:6-25`). The aggregate test uses `9007199254740993` (greater than `2^53`) and asserts exact PTS/timebase values (`BridgeEnvelopeTests.swift:186-198`). This is adequate evidence for the specific synthetic boundary tested, not for all platform/input ranges.
- **Byte boundary:** Aggregate decoder tests exact 65,536-byte acceptance and 65,537-byte rejection (`BridgeEnvelopeTests.swift:238-251`). This is useful decoder-level coverage, but it does not close the `PythonBridge.readResponse` buffered-path gap in F04-S2.

## Verification limits

- Reverified the same native project/worktree binding, review branch, clean state before this memo, PR #351 open/draft/head, and exact frozen base ancestry before examining Swift source.
- Review is static. No Xcode test command or app/bridge process was run; no nesting crash threshold, pipe chunk behavior, runtime quarantine effect, or real-world exploitability was measured.
- Partial follow-up changes on other branches were not used as evidence. All claims above refer to the frozen base source and its checked-in tests.
