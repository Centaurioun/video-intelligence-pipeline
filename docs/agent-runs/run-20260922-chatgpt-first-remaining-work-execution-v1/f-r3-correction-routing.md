# ChatGPT F — R3 Bounded Correction Routing

**Status:** F NEEDS BOUNDED CORRECTION BEFORE OWNER REVIEW  
**Frozen F head:** `73a65c5f3390ea39d8e0ce069f81f04d6a5d3978`  
**Frozen R3 review head:** `215556ae550272707243ea2f6954240a3d7858d8`  
**Canonical main observed:** `12e3b199591511f46c9e885008ad69237f462fb7`

This coordinator record freezes the correction routing only. It does not amend Gate authority, authorize execution, or mutate canonical main.

## Blocking findings to close

- `R3-B01` — Gate-0 plan approval does not itself authorize implementation. Add an explicit owner implementation-authorization edge before Gate-0 implementation/build-sign work.
- `R3-B02` — split safe/static Mac preflight from actual App-Sandbox/runtime-denial evidence. Runtime denial observation must remain post-runtime-policy and post-live-execution authorization.
- `R3-B03` — do not preassign a future Gate-1 provider arm to ChatGPT portable execution. Add a post-authorization capability/routing check and fail-closed arm-completeness closure before deterministic comparison verification.
- `R3-B04` — add a fail-closed Gate-2 real-admission closure before real measurements. Assessment alone is insufficient when repair/widening is required.

## Non-blocking finding to incorporate

- `R3-N01` — Gate-2 real measurement truth depends on the exact frozen runtime/workload/sandbox identity. `CODEX_MAC_LOCAL_REQUIRED` is appropriate only if the frozen study actually selects the owner Mac/local environment; otherwise routing must be reconsidered without weakening identity requirements.

## Preserved R3 rulings

No correction is requested for:
- CTR-02 substantive DEP-4 semantics;
- Gate-scoped FVS interpretation;
- historical B/E supersession;
- Gate-3 container.py provenance nuance;
- stale-workspace-verifier diagnosis;
- Linux/macOS FFmpeg evidence separation;
- Gate-1 terminal Gate-0 receipt requirement;
- `NW-G0-PLAN`;
- `NW-X-PORTABILITY`;
- Gate-3 one-reopening strategy;
- path-selective evidence integration followed by state reconciliation.

## Correction ownership

Return to the existing ChatGPT F instance and its owned branch:

`chatgpt/portfolio-synthesis-v1`

The original F head must remain in history. The correction is one bounded synthesis-only generation.

After correction, return to the same R3 reviewer for a targeted re-review of the corrected F head only.

No A–E lane is reopened.
