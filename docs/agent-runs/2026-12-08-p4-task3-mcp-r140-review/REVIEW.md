# Independent Review — P4 Task3 MCP Ruling140

## Scope and binding

- Candidate: `de61a7c860b18c6977661c3b26c555e68e7b3344`
- Candidate tree: `b721a9621ef03a5ef64ab62442b201b62a16002b`
- Parent/base: `6361696d66a629c6f45d771dd659d9a270ebf351`
- Candidate signature: verified (`G`); signer `86323645+Centaurioun@users.noreply.github.com`.
- Review checkout: `/Users/yusuf/.codex/worktrees/9611/video-intelligence-pipeline`, branch `codex/vip07-p4-task3-mcp-review-r140-20261208`, clean at review start.
- Review compared the candidate diff against the accepted P4 plan and D135 binding addendum. Ruling140 specifics were taken from the candidate's remediation receipt and the assigned review criteria; a standalone Ruling140 artifact was not present in this checkout.
- No tests were run. The receipt reports worker RED (3 failures, 5 passes) and controller GREEN reruns (8 and 26 passed), plus `py_compile` and `git diff --check`; these are reported evidence, not independently reproduced results.

## Findings

### F1 — Registry commitment mismatch can still enable MCP discovery (NEEDS WORK)

`is_video_reference_context_enabled` checks that `startup.expected_registry_snapshot_sha256` is a syntactically valid SHA-256 and checks entry modality, lifecycle, and synthetic scope, but it does not verify that the current registry hashes to that commitment. The authoritative comparison exists in `verify_registry_snapshot` (`src/vip_fvs/reference_admission.py`). Therefore a well-shaped `VideoReferenceServingContext` carrying a changed registry and a stale but valid commitment can pass the MCP registration guard. P3 should reject it at invocation, but MCP will have advertised the tool instead of treating the incompatible context as unavailable/unknown. That weakens F140-01's discovery guarantee and the plan's requirement to register only the complete Task1-validated capability.

Relevant locations: `src/vip_fvs/mcp_tools.py:838-843`, `:896-904`; comparison implementation: `src/vip_fvs/reference_admission.py:160-164`.

Suggested disposition: bind adapter enablement to the exact Task1-validated context/authority result, or verify the registry snapshot against the startup commitment before registration. Add a regression using a modified but structurally valid registry with the original commitment; discovery should omit the tool and direct invocation should remain `MCP_TOOL_UNKNOWN`, with zero P3 calls.

## Review checks

- **F140-01:** absent, disabled, incomplete, and internally inconsistent contexts tested in the candidate remain hidden; direct calls return `MCP_TOOL_UNKNOWN`; disabled-path tests assert no P3 call. Enabled synthetic context delegates with the expected `(context, reference_id, top_k)` signature. The remaining commitment mismatch gap is F1.
- **F140-02:** `_make_server` removes video search and disables inspector history refresh unless the transport is explicitly `single_peer_stdio`; the dispatch test confirms unknown-tool behavior and no handler/commit call for the unsupported case. `_build_server` declares this mode, and `_serve` currently uses stdio. Per-instance history remains constructed inside `_build_server`; reconnect/new server therefore starts with a new store. This is synthetic adapter evidence, not transport interoperability qualification.
- **F140-03:** search history is staged in the handler and only committed after `_invoke_handler` returns a non-error response. `_invoke_handler` performs JSON serialization and returns an error on failure; the regression injects a non-serializable response field and checks the identity remains `NOT_OBSERVED`. No history is committed on that failure path.
- The adapter keeps public tool name `search_by_video`, arguments `reference_id` and `top_k`, and delegates to P3's `search_by_video_reference`; existing text and POINT MCP tool definitions are untouched in this diff.
- The enabled fixture is loaded through Task1's synthetic bootstrap loader. These results support synthetic wiring only; they do not establish composed production execution, real media/model/provider operation, MCP client interoperability, production enablement, or Gate qualification.
- The checks added for the three named failure classes exercise the intended conditions by inspection. No test suite was independently run in this review lane.

## Disposition

**NEEDS WORK** for F1. Technical review only; no integration, push, production qualification, or Gate promotion.
