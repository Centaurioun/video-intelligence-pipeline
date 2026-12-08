# R182 Ordinary MCP VIDEO_REFERENCE Startup Implementation Plan

> **For agentic workers:** This is a proposed plan only. Do not execute it until the Architect adjudicates it and grants the bounded implementation task. If released, use `superpowers:executing-plans`; do not use the stock reviewer-after-every-task loop.

**Goal:** Make the already implemented synthetic `VIDEO_REFERENCE` search route available through ordinary MCP stdio startup when an operator explicitly supplies the existing trusted startup configuration.

**Architecture:** Reuse the existing CLI environment loader and its independently supplied registry commitment, then pass its `VideoReferenceServingContext` into the existing MCP handler builder. Keep an absent commitment disabled by default and preserve the existing route identity checks; do not add a trust subsystem, schema, dependency, or public response field.

**Tech Stack:** Python, existing VIP MCP stdio server, existing `video_reference_context` loader and MCP handler registry.

**Spec:** R164 completion-first policy at canonical `main@988d89d8ba31d5cc87e393b1a13d04699c51bc81`, `docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md`, §5.B and §7; task authority R182, `VIP07-R182-TRUSTED-VIDEO-REFERENCE-STARTUP-PLAN`.

## Global Constraints

- Change only the ordinary MCP startup binding for the existing `VIDEO_REFERENCE` to `VIDEO_WINDOW` route.
- Use `VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON` and `VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256` through the existing `_load_cli_video_reference_context()` helper; these are explicit local process-startup inputs, never request arguments.
- When either startup input is absent, remain disabled without opening the reference config or media. When configured authority, schema, runtime identity, profile, generation, or registry commitment is incompatible, fail closed using the existing loader and handler guards.
- Keep the accepted runtime boundary `SYNTHETIC_ONLY`; this plan can qualify ordinary synthetic startup only. It does not implement or qualify real-media/production provisioning.
- Preserve source immutability, source-native PTS/rational timebase, existing public MCP schemas, existing search results, and accepted A/B1 contracts.
- Do not add dependencies, models, providers, network access, features, trust registries, or product/test files outside the task's exact paths.
- Do not run real/protected media, alter local databases, promote a Gate, activate P6-T4/P7, or repeat the 923-execution campaign.

## Review Focus

1. **No startup authority:** with only the config-path environment value set to a nonexistent sentinel and the expected commitment absent, `search_by_video` remains unregistered and startup succeeds; this pins the existing loader's early return before opening configuration.
2. **Commitment mismatch:** with an explicit config and a different independently supplied registry commitment, startup fails closed and the route is unavailable. Pin this against the existing loader through MCP startup construction.
3. **Invalid config or filesystem object:** malformed, unsupported, oversized, linked, or non-regular config input continues to be refused by the existing no-follow loader. Reuse its existing focused loader tests; add no parallel parser.
4. **Injected-context precedence:** the test-only bootstrap's explicit context injection continues to work and is not replaced by environment fallback. Keep the existing stdio path as a regression.
5. **Wrong runtime or identity:** non-synthetic runtime, mismatched generation/profile/space, inactive reference, or non-`SYNTHETIC_LOCAL_TEST_CLIENT` scope cannot register the route. Reuse existing context/handler guard coverage; do not weaken it.

---

### Task 1: Bind the existing trusted loader to ordinary MCP startup

**Files:**

- Modify: `src/vip_fvs/mcp_server.py`
- Test: `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`

**Interfaces:**

- Consume: existing `vip_fvs.cli._load_cli_video_reference_context() -> VideoReferenceServingContext | None`.
- Consume: existing `_build_server(args, *, video_reference_context=None)` injection seam and `mcp_tools.build_product_handlers(video_reference_context=..., video_reference_session_history=...)` registration path.
- Produce: no new interface. `_build_server` resolves one context in this order: explicit keyword argument, existing `args.video_reference_context`, then the existing environment loader only if no context was injected. The resolved context is passed once to the existing handler builder.

- [ ] **Step 1: Pin the missing-authority early return.** In the existing ordinary-startup case, set `VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON` to a nonexistent sentinel path, leave `VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256` unset, and assert startup succeeds without advertising `search_by_video`. This proves disabled startup does not open the config.

- [ ] **Step 2: Add enabled-startup and mismatch regressions.** Add `test_ordinary_startup_registers_and_executes_video_reference_from_trusted_env` to set both environment values from the existing fixture and assert `search_by_video` is listed, the call returns `status == "OK"`, and query provenance is `VIDEO_REFERENCE`. Add `test_ordinary_startup_refuses_registry_commitment_mismatch` and assert `_build_server` fails with the loader's `REFERENCE_REGISTRY_COMMITMENT_MISMATCH` when the environment commitment is wrong. Keep the explicitly injected-bootstrap case as a control.

- [ ] **Step 3: Prove RED on the frozen pre-change candidate.** Run the two new cases. Expected: enabled ordinary startup does not list the route, and mismatched configuration is ignored rather than refused; the assertions fail. The missing-authority and injected-bootstrap controls remain green.

- [ ] **Step 4: Make the minimal startup binding.** In `_build_server`, preserve an explicitly supplied context; otherwise use `args.video_reference_context`; only when neither exists, resolve the existing CLI loader. Pass that resolved object into `build_product_handlers`. Do not change the loader, the config contract, the route handler, or the public tool schema.

- [ ] **Step 5: Verify focused behavior.** Run:

  `PYTHONPATH=src:experiments <cached-python> -m pytest -q tests/vip_fvs/integration/test_mcp_video_reference_stdio.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/integration/test_video_reference_compatibility.py`

  Expected: all selected tests pass, including default-disabled startup, explicitly configured ordinary stdio retrieval, commitment refusal, the injected-bootstrap control, and loader/compatibility guards. Do not run the broad 923-execution campaign.

- [ ] **Step 6: Verify the candidate and stop.** Run the scoped workspace verifier, `git diff --check`, and a secret scan over the two changed paths. Report exact candidate SHA/tree and tests. Stop at synthetic MCP startup qualification; production provisioning, visual-artifact disclosure, desktop startup, source playback and real-video usefulness remain separate evidence/authority boundaries.

## Brainstorming Alternatives and Six-Cycle Refinement

| Approach | Disposition |
| --- | --- |
| Keep only the test-owned bootstrap | Rejected for this specific gap: the normal independently runnable MCP product entry cannot use the existing route even when the operator has a trusted synthetic startup configuration. It leaves an existing product surface incomplete. |
| Add a new general or production VIDEO_REFERENCE trust/configuration subsystem | Rejected: it expands architecture and authority, duplicates the existing loader, and is outside this bounded synthetic startup closure. |
| Wire the existing synthetic loader into ordinary MCP startup | Selected: one small binding in the existing server entry point; preserves environment-based independent commitment, default-disabled behavior, existing identity guards, and the handler implementation. |

| Refinement cycle | Result |
| --- | --- |
| 1 — Outcome and evidence | The product requirement is an independently runnable MCP surface. B1 proves the route through explicit test bootstrap, while ordinary startup currently omits it. |
| 2 — Alternatives | Retain the bootstrap, wire the loader, or create a new subsystem. The middle option closes the observed gap with the least code. |
| 3 — Trust and identity | Configuration and commitment come from local process startup, not a tool request; the loader verifies the registry and runtime/target identities. The available loader is synthetic-only. |
| 4 — User-visible acceptance | Ordinary stdio must list and successfully invoke the existing route only when explicitly configured. No search-contract or response change is required. |
| 5 — Adversarial cases | Missing authority stays disabled; mismatch, invalid config and identity mismatch refuse; explicit injected context remains supported. |
| 6 — Freeze and limits | One source file and its existing focused integration test are sufficient. Synthetic qualification is not production provisioning, inspection/playback acceptance, or usefulness evidence. |

## Dependencies and Stop Conditions

- Dependency: the existing `load_synthetic_video_reference_context`, `SyntheticVideoReferenceBootstrapAuthority`, `_load_cli_video_reference_context`, `VideoReferenceServingContext`, and handler checks remain available on the implementation base.
- Required acceptance: the enabled ordinary MCP stdio path advertises and invokes `search_by_video` for the fixed synthetic fixture; absent authority remains disabled; mismatched authority is refused; injected startup continues to pass; the focused command above passes.
- Stop if the closure requires changing a shared/public contract, relaxing synthetic-only runtime checks, accepting untrusted request-supplied authority, or adding production/real-media support. Return the exact evidence for Architect adjudication instead.
- The test-only B1 evidence still reports actual returned image bytes as `NOT_OBSERVED`; this plan does not close visual-artifact inspection, GUI/native isolation, playback, production custody, ranking usefulness, or archive-scale gaps.
- No implementation is authorized by this proposed plan itself. Await Architect adjudication and a specific implementation-task release.
