# P4 Task 7 composed review — R158

**Goal/lane:** `VIP07-SUCCESSOR-20261208-R158` / `P4-T7-COMPOSED-REVIEW-R158`
**Reviewed candidate:** `302cd81daf73b6a4d97303180b4a6429c4884d32`
**Tree:** `4c1514141825e5ee3cf07906739f19d2e117a071`
**Review scope:** Task 7 compatibility and the R158 Task 6/Task 7 composed Bridge history issue. No Task 6 trust review, engineering integration, canonical-main integration, or real-media/provider/model/Gate/production qualification.

## Disposition

**READY FOR TASK 7 ACCEPTANCE within synthetic compatibility scope; no blocking findings.** The former successful Bridge-response history gap is repaired in this combined candidate. The actual Bridge JSONL operation now commits pending video-reference history only after its response has been serialized and checked against the returned envelope. The composed adapter tests exercise actual P3 retrieval and actual MCP/Bridge inspection paths; they do not substitute a mocked search or history implementation in the critical reproduction.

This is local synthetic evidence. It does not qualify real media, model inference, production behavior, broader MCP stdio process startup, or retrieval usefulness.

## Candidate and scope verification

- Exact checkout, HEAD and tree matched the assignment; worktree was clean at review start.
- Commit signature status was `G`; published assembly `96336badc3faa08ebcbf6c7c0138087ac6e12ede` is an ancestor.
- Changed paths from the assembly were the Task 6 and Task 7 receipts, successor controller ledger, `bridge.py`, `cli.py`, `mcp_tools.py`, and the two video-reference adapter/compatibility integration tests.
- No source or test files were modified by this review. This memo is the only review artifact.

## Findings

None within the assigned Task 7 compatibility and cross-lane scope.

## Evidence

### Actual CLI → loader → trusted encoder → R145/R147 → P3 and adapter parity

The Task 7 compatibility test constructs the existing synthetic P3 retrieval fixture, writes its serving configuration, invokes the real CLI `main` and closed config loader, then invokes the actual P3 `search_by_video_reference` operation through MCP `_build_server` tool dispatch and Bridge JSONL dispatch. No P3 search, context predicate, adapter handler, or history behavior is monkeypatched in this composition test.

Its normalized result comparison checks equal ordered hit projections across CLI/MCP/Bridge, sequential ranks, candidate identity and source attribution, occurrence bindings, stream index, integer half-open PTS intervals, rational timebases, query/candidate source separation, canonical processor-receipt SHA-256 values, query receipt SHA-256, and video manifest SHA-256. The P3 fixture's expected coverage is used to check every candidate's source digest, occurrence binding and native coordinates. CLI stateless provenance is explicitly `NOT_OBSERVED`.

The actual unregistered-reference refusal is compared across all three adapters by `(status, error_code)`. Disabled-route behavior is covered for CLI, MCP discovery/call and Bridge operation discovery/call. The test confirms that the existing query-video parser and POINT/text-video route names remain present.

### R158 Bridge history-gap reproduction on the combined candidate

I reran the actual Bridge scenario using the adapter fixture helpers, real synthetic P3 context, actual `BridgeServer`, and no search/history mock. After a successful `search_by_video` JSONL request:

- The actual `bridge._video_reference_session_history` contained one record.
- Resolving the candidate's full generation/revision/space/profile/window/source-revision/occurrence identity against that instance returned `MATCHED`.
- A subsequent actual `inspect_visual_evidence` JSONL request went through the configured visual evidence resolver and returned retrieval `evidence_class=MATCHED`, `query_modality=VIDEO_REFERENCE`, and the registered reference ID.
- The selected fixture artifact was `REDACTED`; its returned `binding_manifest_sha256` was `4d438d5c0fd52f092ebb31dcba6333fa0ba32d2e59f057f507712a52a244f4e8`, its expected artifact digest was 64 `f` characters as configured, and no image bytes were returned.

The test suite's Bridge integration test independently checks this actual inspection result, source-native PTS attribution, metadata-only disclosure, reconnect abstention, duplicate-search ambiguity and serialization-failure abstention. The combined candidate includes Task 6's `bridge.py` change that commits only after successful response serialization.

### Refusal, disabled behavior, and regression limits

The compatibility test covers an unknown/unregistered reference refusal across adapters and disabled route visibility. Its POINT/text-video regression assertions are route-presence/parser checks, not fresh successful POINT or text-video retrieval executions. Other focused suites in the executed command cover frozen P3 retrieval and session/context behavior.

The MCP test calls the real `_build_server` request handlers; it does not launch a subprocess over stdio. No live MCP client transport or desktop application was exercised.

### Remaining mocks and fixture bounds

- The critical three-adapter compatibility composition and actual Bridge/MCP history-inspection tests do not mock P3 search or history.
- Adapter unit tests elsewhere in `test_video_reference_adapters.py` deliberately mock `video_serving.search_by_video_reference` to verify narrow handler delegation, response projections and error handling; those are not the composition evidence.
- Serialization-failure tests patch `json.dumps` or `BridgeServer._encode` to force transport failure. Their searches use actual P3 retrieval and their follow-up actual inspection verifies that failed responses are not retained.
- Fixtures use temporary synthetic reference PNGs and an admitted synthetic index, a deterministic code-bound synthetic encoder, placeholder discovery manifest inputs, and metadata-only visual disclosure. The selected frame is intentionally withheld; digest propagation is checked, but image-byte retrieval/digest validation and visual observation are not claimed.

## Verification commands and results

1. Focused cached-environment suite:

   `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q`

   **Result: 39 passed in 1.68s.**

2. Focused direct R158 Bridge reproduction with the same cached Python and `PYTHONPATH` used the existing test fixture helpers and actual Bridge/P3/resolver. Assertions checked actual instance history resolution, one stored record, actual inspection `evidence_class=MATCHED`, selected manifest/artifact digests, redacted availability and empty image output. **Result: passed.**

3. `git diff --check 96336badc3faa08ebcbf6c7c0138087ac6e12ede..HEAD` — **passed; no output.**

No packages were installed and no network, provider, model, real-media, Gate, production, or main-branch operation was performed.
