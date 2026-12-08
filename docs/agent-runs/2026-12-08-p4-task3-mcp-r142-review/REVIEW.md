# Independent Review: P4 Task 3 Ruling 142

## Disposition

**READY within the assigned technical-review scope.** I found no blocking defect in the registry commitment repair. This is a source-level technical review of a synthetic-only candidate; it is not integration acceptance, runtime qualification, or Gate approval.

## Binding and evidence

- Review branch: `codex/vip07-p4-task3-mcp-r142-review-20261208`
- Candidate commit: `efc95e2f608eaf43fa55fdd27becffb712214ecd`
- Candidate tree: `9deef5232716f65c7722e27e9b15a40ff3059a1b`
- Candidate parent: `de61a7c860b18c6977661c3b26c555e68e7b3344`
- The candidate commit signature verified locally; the review checkout was clean before this memo.
- Candidate changed paths: `src/vip_fvs/mcp_tools.py`, `tests/vip_fvs/integration/test_video_reference_adapters.py`, and `docs/agent-runs/2026-12-08-p4-video-implementation/TASK3-R142-REMEDIATION-RECEIPT.md`.
- No tests were run during this independent review. The remediation receipt reports synthetic adapter/test results; those are reported evidence, not independently reproduced here.

## Findings

1. `is_video_reference_context_enabled` now calls `verify_registry_snapshot(registry, expected_snapshot_sha256=startup.expected_registry_snapshot_sha256)` before accepting registry entries. The expected digest is carried by `TrustedServerStartupContext`; it is not recalculated from the current registry in the guard. The loader constructs that context from the injected `SyntheticVideoReferenceBootstrapAuthority` digest after checking the configured digest and registry snapshot. This closes the replacement-registry path described by Ruling 142.
2. The regression constructs a structurally valid replacement `ServerReferenceRegistry` and changes `provenance_ref`, a field included in `compute_registry_snapshot_sha256`'s canonical projection. The existing `ServerReferenceRegistry` constructor accepts the replacement shape, so rejection depends on commitment verification rather than malformed-object handling. The mutated context is rejected by the capability guard.
3. With the tampered context, the test omits `search_by_video` from handlers, checks it is absent from tool discovery, directly calls it and expects `MCP_TOOL_UNKNOWN`, and asserts the patched P3 search function was never called. It first asserts the valid Task1-loaded context remains enabled.
4. Public MCP arguments remain unchanged: `search_by_video` still accepts only `reference_id` and optional `top_k`, with the existing exact input schema. The candidate does not alter public handler construction, server dispatch, or tool definitions.
5. F140-01 registration checks remain: capability validation still requires the exact typed serving/startup/registry/runtime/build-spec components, enabled synthetic scope, internally consistent runtime/profile/build bindings, and active synthetic authorized registry entries. Absent, disabled, incomplete, and incompatible contexts remain undiscoverable; the new digest check adds another fail-closed condition.
6. Existing F140 protections remain in the candidate source: unsupported/unspecified transport removes the video route and disables history refresh before use (F140-02); history commit remains after successful response serialization (F140-03). Existing adapter regressions cover hidden discovery/direct `MCP_TOOL_UNKNOWN`, zero handler calls under unsupported transport, and no history commit on serialization failure. The candidate's added branch only changes the context capability check, so these behaviors are not bypassed.

## Scope limits

- The added tamper regression covers `provenance_ref` in the current canonical registry projection. It does not cover fields omitted by that projection; the remediation receipt makes the same limitation explicit.
- No tests or runtime commands were executed in this review. No real media, model, provider, production runtime, or integration qualification was involved.
- No source/test edits, push, or integration were performed. Only this unique review memo was written.
