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

---

### Task 1: Add actual synthetic stdio composition regression

**Files:**
- Create: `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`
- Reference: `tests/vip_fvs/integration/test_mcp_server.py`
- Reference: `tests/vip_fvs/integration/test_video_reference_compatibility.py`
- Reference: `tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py`
- Source under test: `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/visual_rag_evidence.py`

**Interfaces:**
- Consumes exact synthetic video registry/admission fixture, checked synthetic runtime and explicit temp config/index roots.
- Produces an MCP stdio client trace for `tools/list`, `search_by_video` and `inspect_visual_evidence` with `include_images` behavior governed by trusted artifact authority.

- [ ] Launch the real module entrypoint in a subprocess with explicit temp config/index/artifact roots; assert environment and loaded config resolve to those roots before MCP requests.
- [ ] Call `tools/list`; assert the expected synthetic video search and inspection tools are present only when trusted startup constructs handlers.
- [ ] Call `search_by_video`, then inspect a returned candidate; assert matched source/revision/occurrence/generation/window identity, rank, stream, integer PTS and rational timebase survive the wire envelopes.
- [ ] Exercise metadata-only inspection and permitted synthetic image bytes; recompute SHA-256 over returned decoded bytes and compare to the independently frozen artifact digest.
- [ ] Exercise unknown reference, wrong modality, disabled capability, mismatched digest, over-budget response, unsupported history transport and unauthorized image request; assert refusal with no image bytes disclosed.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` and the owner-focused existing commands `pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py`.

### Task 2: Write an evidence receipt

**Files:**
- Create: `docs/agent-runs/<authorized-run-id>/RECEIPT.md`

**Interfaces:** records run SHA, explicit temp-root configuration, exact subprocess/client commands, wire-level assertions, byte-digest method and test output.

- [ ] State whether actual artifact bytes were inspected and hashed; list metadata-only checks separately.
- [ ] Record that evidence is synthetic and does not establish real-media, host-default isolation, product readiness, P6 or Gate qualification.
- [ ] Stop at synthetic acceptance; ask for separate GUI/native-readiness and implementation adjudication.

**Dependencies:** separate execution release for synthetic MCP subprocess and fixture-byte validation; no W06 GUI work required if roots are explicit and process-local. No dependency acquisition allowed.

**Acceptance:** real MCP stdio process performs trusted synthetic video search and bound inspection, permitted fixture bytes match an independently anchored digest, disallowed disclosure fails closed, and all commands pass.

**Stop condition:** any default host collection path, unexpected persistence, unverifiable fixture bytes or history-only disclosure authorization.
