# VIP Synthetic MCP Video-reference Closure Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans after separate synthetic-process execution release. This plan is not execution authority.

**Goal:** Verify that trusted startup, MCP stdio search and inspection work together for the already implemented synthetic VIDEO_REFERENCE capability.

**Architecture:** Reuse `_build_server`, `build_product_handlers`, trusted video startup and the existing P5 inspection pipeline. Extend the existing subprocess/stdio test pattern; do not add another adapter or startup mechanism.

**Tech Stack:** Python `vip_fvs`, existing MCP SDK, subprocess stdio tests, existing pytest environment.

**Spec:** R164 completion decision at canonical main `988d89d8ba31d5cc87e393b1a13d04699c51bc81`; synthetic VIDEO_REFERENCE contracts at engineering anchor `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`.

## Global Constraints

- Synthetic-only registry, artifacts, configuration and runtime; no real media, model/provider execution or network.
- Use explicit temporary fixture roots and prove trusted startup binds them before tool use.
- Session history may resolve candidate references but never independently authorizes image/artifact disclosure.
- Distinguish metadata digest propagation from digest verification over actual returned bytes.
- Preserve redaction, response budgets, source occurrence, PTS/timebase and refusal behavior.

## Review Focus

- Stdio process starts with unintended default roots: assert subprocess configuration uses only explicit temporary roots.
- `tools/list` advertises disabled video capability: assert capability appears only for trusted synthetic startup.
- Search succeeds but inspection is unbound: assert actual same-process/session result identity and candidate binding.
- Metadata digest is mistaken for byte verification: assert independently recomputed digest from actual permitted fixture bytes.
- History alone grants image disclosure: assert missing or mismatched source/artifact authority refuses disclosure.

## R166 startup-contract amendment (planning constraint)

The ordinary `mcp_server.main()` calls `_build_server(args)` without `video_reference_context`; it does not load or inject the trusted VIDEO_REFERENCE context. Therefore ordinary `python -m vip_fvs.mcp_server` arguments do not qualify enabled video-reference startup. Keep that product behavior unchanged.

Use two startup cases in the released verification:

1. **Ordinary entrypoint:** run the existing module with explicit synthetic manifest/index/profile roots and no trusted VIDEO_REFERENCE context; assert default-disabled behavior (`search_by_video` is absent from `tools/list`, or the ordinary startup contract reports it disabled). This is not an enabled VIDEO_REFERENCE test.
2. **Test-owned injected subprocess:** add one checked-in, test-only bootstrap module with static imports of the accepted synthetic context loader/fixture and `_build_server`. It receives only explicit test temporary roots and the independently frozen registry commitment, constructs the context through the existing trusted loader/code-bound synthetic encoder, injects that context through `_build_server(..., video_reference_context=context)`, and runs the returned real MCP `Server` via the actual stdio transport. The MCP client then uses `tools/list`, `search_by_video`, and `inspect_visual_evidence` in that subprocess. This qualifies trusted synthetic injection through an existing Python seam only; it does not qualify ordinary product provisioning.

Do not add public CLI provisioning flags, request-controlled encoder selection, dynamic imports, or another startup trust path. The test bootstrap is test-owned only and is not packaged or exposed as product startup.

For artifact verification, freeze the expected fixture artifact digest independently when constructing the synthetic fixture, before the MCP call. Hash the decoded bytes actually returned in the MCP image content block and compare against that frozen commitment. A digest copied from the returned metadata/bundle alone is propagation evidence, not byte verification. Retain a separate metadata-only inspection assertion.

---

### Task 1: Add actual synthetic stdio composition regression

**Files:**
- Create: `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`
- Create test-only subprocess bootstrap: `tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py`
- Reference: `tests/vip_fvs/integration/test_mcp_server.py`
- Reference: `tests/vip_fvs/integration/test_video_reference_compatibility.py`
- Reference: `tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py`
- Source under test: `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/visual_rag_evidence.py`

**Interfaces:**
- Consumes exact synthetic video registry/admission fixture, checked synthetic runtime and explicit temp config/index roots.
- Produces an MCP stdio client trace. The checked-in test bootstrap constructs `_build_server` with the trusted synthetic context and calls its actual stdio server; the ordinary CLI `main()` remains a separate default-disabled case.

- [ ] Launch the ordinary `vip_fvs.mcp_server` entrypoint with explicit temp manifest/index/profile roots and no trusted video-reference context; assert `search_by_video` is not advertised and do not treat it as enabled VIDEO_REFERENCE qualification.
- [ ] Launch only the checked-in test bootstrap as a subprocess with explicit temp config/index/artifact roots and independently anchored registry commitment. Static bootstrap imports the trusted synthetic loader/encoder and `_build_server`, injects through the existing Python seam, and serves using actual MCP stdio; assert resolved roots before requests.
- [ ] Call `tools/list`; assert `search_by_video` appears in the injected synthetic subprocess only when trusted startup constructs its handler.
- [ ] Call `search_by_video`, then inspect a returned candidate; assert matched source/revision/occurrence/generation/window identity, rank, stream, integer PTS and rational timebase survive the wire envelopes.
- [ ] Exercise metadata-only inspection and permitted synthetic image bytes; recompute SHA-256 over the actual returned decoded bytes and compare to the fixture's independently frozen artifact digest (not to the returned metadata digest).
- [ ] Exercise unknown reference, wrong modality, disabled capability, mismatched digest, over-budget response, unsupported history transport and unauthorized image request; assert refusal with no image bytes disclosed.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` and the owner-focused existing commands `pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py`.

### Task 2: Write an evidence receipt

**Files:**
- Create: `docs/agent-runs/<authorized-run-id>/RECEIPT.md`

**Interfaces:** records run SHA; default-disabled ordinary startup; test-owned injected bootstrap and explicit temp-root configuration; exact subprocess/client commands; wire-level assertions; the independent expected artifact commitment and hash of actual returned bytes; and test output. State that ordinary product provisioning remains unqualified.

- [ ] State whether actual artifact bytes were inspected and hashed; list metadata-only checks separately.
- [ ] Record that evidence is synthetic and does not establish real-media, host-default isolation, product readiness, P6 or Gate qualification.
- [ ] Stop at synthetic acceptance; ask for separate GUI/native-readiness and implementation adjudication.

**Dependencies:** separate execution release for synthetic MCP subprocess and fixture-byte validation; no W06 GUI work required if roots are explicit and process-local. No dependency acquisition allowed.

**Acceptance:** real MCP stdio process performs trusted synthetic video search and bound inspection, permitted fixture bytes match an independently anchored digest, disallowed disclosure fails closed, and all commands pass.

**Stop condition:** any default host collection path, unexpected persistence, unverifiable fixture bytes or history-only disclosure authorization.
