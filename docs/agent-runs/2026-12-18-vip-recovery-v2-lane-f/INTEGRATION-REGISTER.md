# VIP Recovery V2 — Lane F Integration Register

**Purpose:** concise generated-verification run sheet and delivery readiness register. This is a coordinator record; it does not authorize protected runtime, model/provider activity, real-media operations, native app/Bridge execution, or canonical-main integration.

## Candidate and accepted evidence

- **Published product integration:** `origin/integration/vip-recovery-v2` at `33562cca690630fab84825ff5c48b71c64486b3d`, tree `d7b5bf55a28eade5b73143c4fd199249fb2ef6b6`. This is a manifest-only descendant of code candidate `243e8b2467ec948e7edf1d443ff6448875bd6e95`, tree `b10bdea4e132735091d8b83a9214eab8327fad97`.
- The published tip ancestry includes C helper `cb78562995d774d45fd8c966caf86863b28c1d66`, E signed-PTS `d688e7b879e34166c53a877cf0b8e56aee415cb5`, and E preview custody `a8090f9c18fb927fca615b91b40c6857f24502de`.
- **Accepted generated composition:** B records 76 passing tests in 9.45s on the combined code candidate. Scope covers MCP server/startup and consumers, Personal Local MCP, shared parity/desktop retrieval, C transport unit+integration, E signed-PTS composition, and E preview-cache custody. This result is accepted evidence and was not rerun for this register. Full standalone C and E suites were not repeated.
- The manifest records one external reference-source check as `SKIPPED / NOT_OBSERVED`. Do not upgrade that status or infer external-source verification.
- The accepted F23 composition anchor remains `78246b60a6dfa66eeadee02918872b866e5f2568` (tree `0ba27c95008c17f5250a130e946b0da582a9825d`); it does not establish operational readiness.

## Dependency and blocker register

| Gate | Minimum acceptance | Current state / blocker |
|---|---|---|
| **B12 (A1 mechanism)** | Reconcile exact source/test/artifact identities; complete independent review against the final source and test hashes; resolve remaining RUL-289 gates. Only then can a separately authorized bounded operational qualification be considered. | Corrected generated candidate passes 65 affected tests on Python 3.13.18 and `py_compile`. A prior post-edit invocation failed with `IndentationError` at line 605; correction and rerun succeeded. Source SHA-256 `935da129829c69e88958bb490614ae0e4003b16558b311ed85ffeacfbdc42758`; test SHA-256 `a842284732f837ce8728d8b67c59f280a9fe18859aaec7cb71f09ad34d26f7a2`. Final independent review at these exact hashes is **pending**; prior PASS reviewed older source hash `1d31df…` and does not transfer. Candidate now writes durable `BLOCKED_UNRESOLVED` and has a distinct execution-ID guard. Synchronous `fsync` and calls already in progress cannot be preempted. No protected runtime attempt; B12 operational acceptance remains open. |
| **A22 (real library indexing)** | Admitted library scope, accepted source identity/coverage, and an indexing receipt on the selected released route. | Not established. B12 is a prerequisite only if the selected route invokes its protected local model. E signed PTS is generated integration evidence, not real indexing. |
| **B23 (repeatable retrieval)** | On an admitted A22 generation, repeat direct retrieval with a negative control and source-native timing preserved; no reindexing during this check. | Depends on A22 and B22/search acceptance. C's exact B22 hit-keyset precision remains open. E12 MCP response/availability behavior is separate; it does not call C's B22 serializer. |
| **E21 (independent headless MCP)** | With E12 and B23 accepted, verify supported-client setup, direct/assisted/unavailable behavior, disclosure, and local fallback under the applicable release. | No live client session observed. Do not block E21 on native F12 absent a verified technical dependency. |
| **D24 (native desktop)** | With B23 and D23 accepted, verify startup and library/search, preview/playback, save, and reopen in the native route under its applicable release. | D implementation/integration remains separate. No native app or Bridge operation observed. F12 applies if the selected route uses native T10-B1; it does not gate headless MCP by default. |
| **Useful Pilot / Discovery v1** | Useful Pilot: declared supported scope and useful repeatable retrieval; Discovery v1 additionally needs measured supported size, restart/offline, installable candidate, and explicit Owner acceptance. | C11/C12 are closed. Frozen C12 judge authorization gates human utility scoring only; it does not gate ordinary engineering or separately authorized functional qualification. Do not claim positive utility without its required result. |

## Minimal path-triggered verification

Reuse the accepted 76-test result while its consumed paths/contracts are unchanged. Run only affected checks on a changed candidate; the following are planned checks, not commands executed by Lane F.

| Changed surface | Minimum relevant verification |
|---|---|
| MCP consumers or shared search transport | Focused MCP server/tools/Personal Local tests, C transport unit+integration, and direct shared-parity case. Preserve B22 versus E12 contract separation and ordered hit identity. |
| Signed PTS persistence/runtime/playback | Three signed-PTS suites for runtime, playback link, and persistence; add identity/index regression only if its consumed code changes. Confirm signed i64 round-trip, timebase, half-open range, and separation from player seek seconds. |
| Preview custody/cache | `test_preview_cache.py` custody cases and only the changed cache consumer case; verify symlink/root substitution refusal and bounded-file/digest checks. |
| D desktop Swift/UI or shared Bridge files | Run the affected `MediaWorkspaceIntegrationTests` cases for discovery/playback and saved seek/reopen; run the relevant desktop/shared-retrieval parity check if that boundary changes. Python-only edits do not trigger Swift reruns. |
| Assembled candidate after D integration | Validate exact consumed blobs against component receipts; run one cross-route direct-result parity check, one affected persistence/playback check if E paths changed, and Swift checks only when D/shared Bridge paths changed. This is generated regression, not native journey acceptance. |

## Technical readiness versus held authority

Generated verification and integration can proceed on the published candidate. Operational evidence remains separate: B12 protected qualification, A22 real-media indexing, B23 real-generation retrieval, E21 live-client use, D23/D24 native execution, and any provider/network operation require their applicable release and bounded evidence. No real media was accessed or indexed; no protected model/runtime or provider was invoked; no native app/Bridge was launched in this Lane F update. `SKIPPED / NOT_OBSERVED` remains the external-source state.

**Lane F action:** this update records accepted evidence and current blockers only. No tests or runtime/operational actions were performed.
