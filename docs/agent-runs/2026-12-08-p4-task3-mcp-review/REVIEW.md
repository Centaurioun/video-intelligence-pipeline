# P4 Task 3 MCP Candidate Review

**Run/lane:** `VIP07-P4-TASK3-MCP-REVIEW-20261208`
**Candidate:** `6361696d66a629c6f45d771dd659d9a270ebf351`
**Tree:** `b57d99a1bb27855e5a36a7926542282b731344a7`
**Parent:** `1a811d5af12e92201435ab7d397fce33c860f982`
**Disposition:** `NOT_READY`

## Scope and evidence

Reviewed only `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, and `tests/vip_fvs/integration/test_video_reference_adapters.py` against the accepted P4 design and implementation plan, P3 serving contract, and WP-NT-3 retrieval-history resolver contract. Checkout identity, branch, parent, tree, and exact changed-path inventory were verified after controller binding. No implementation files were changed. No tests were run; this is a static contract review.

The candidate adds the `search_by_video` input schema with only `reference_id` and bounded `top_k`, rejects extra fields and boolean top-K values, returns `MCP_TOOL_UNKNOWN` for unregistered direct calls, delegates to `search_by_video_reference`, and uses a new per-server-instance `VideoReferenceSessionHistory`. The service result projection contains candidate and query provenance without filesystem paths. Existing `search_video` and POINT tool names and schemas are untouched in the reviewed diff. The supplied adapter tests cover discovery/direct-call behavior, argument rejection, two history objects, new-history behavior, invalid top-K error mapping, and search-to-inspection projection refresh, but these tests were not executed here.

## Findings

### P1 — MCP discovery treats any non-null object as an enabled capability

`build_product_handlers` installs `search_by_video` whenever `video_reference_context is not None` ([mcp_tools.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_tools.py:785)). The builder accepts `context: object` and does not check that it is a complete, enabled `VideoReferenceServingContext` ([mcp_tools.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_tools.py:482)). P3 rejects an invalid context or `startup_context.allow_video_reference == False` only after the tool is advertised and invoked ([video_serving.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/video_serving.py:63)).

This does not meet the plan’s conditional registration rule: the route must exist only when a validated complete context is enabled. It also means a disabled context can be discovered and its direct call can return `VIDEO_REFERENCE_DISABLED` instead of the specified unknown-tool behavior. The new test uses `object()` as context and verifies it is enough to enable the route, so it codifies presence-only gating. Validate the startup capability before handler construction and leave the handler absent when invalid or disabled; retain the generic unknown-tool response for direct calls in that state.

### P2 — No transport-level guard prevents shared history use without trusted peer identity

`_make_server` discards `_request_context` for both listing and dispatch ([mcp_server.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_server.py:128), [mcp_server.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_server.py:131)). The handler records and resolves retrieval evidence through one server-wide history/key ([mcp_server.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_server.py:260), [mcp_tools.py](/Users/yusuf/.codex/worktrees/2f07/video-intelligence-pipeline/src/vip_fvs/mcp_tools.py:519)). This is consistent with the plan’s supported single-peer stdio deployment, but there is no fail-closed check if the server is used by a multiplexed transport where calls lack a trusted session identity. In that case one peer’s candidate could resolve against another peer’s server-wide history.

The test for missing identity calls `VideoReferenceSessionHistory.resolve(None, ...)` directly; it does not exercise MCP dispatch with a missing trusted request identity. Enforce the single-peer transport assumption at the server boundary or abstain from retaining/resolving provenance when peer identity is unavailable. Add the planned simulated multiplexed-transport assertion before claiming this behavior.

## Limits

This review did not run the focused test suite or exercise an MCP client/transport. It does not qualify real media, model/runtime behavior, provider behavior, production readiness, or the Bridge and CLI adapters. The P2 finding is conditional on reuse through a multiplexed transport; the current `main()` serves stdio, which is the plan’s supported single-peer mode.
