# R3 Bounded Synthesis Correction

**Scope:** one bounded synthesis-only correction generation on `chatgpt/portfolio-synthesis-v1`.

## Frozen authorities

- Original F head: `73a65c5f3390ea39d8e0ce069f81f04d6a5d3978`
- R3 frozen review head: `215556ae550272707243ea2f6954240a3d7858d8`
- Coordinator correction-routing ref: `planning/chatgpt-first-remaining-work-v1@b0effe7b0535d22e6236a1998dd4f2d7ed53cb41`
- Planning authority remains: `c79452810718f114e3b21beed01756c602e41f27`
- Synthesis input freeze remains: `9d2de15951c10522263f831ed75fb0bb51d95d84`
- Canonical main verified unchanged before correction: `12e3b199591511f46c9e885008ad69237f462fb7`

No A–E lane or R1/R2 review was reopened. No product/runtime code or Gate execution occurred.

## R3-B01 — CLOSED in corrected representation

Added `G0-O01B-IMPLEMENTATION-AUTH` as a distinct `OWNER_REQUIRED` node after exact plan approval. `G0-P01` and implementation-turn Mac build/sign preflight now require that explicit implementation authorization. Plan approval no longer implies implementation authority. Runtime policy, live-probe authorization, environment exceptions and promotion remain separate.

## R3-B02 — CLOSED in corrected representation

`G0-M01-MAC-PREFLIGHT` now contains only safe pre-runtime Mac facts plus signed-build/codesign identity inside the separately authorized implementation/build-sign envelope. It explicitly excludes governed Stage-B/App-Sandbox denial attempts.

Actual attributable App-Sandbox filesystem/socket/network denial observations and governed Stage-B attempt behavior now live in `G0-M02-LIVE-PROBE`, which depends directly on `G0-M01`, `G0-O02-RUNTIME-POLICY`, and `G0-O03-LIVE-PROBE-AUTH`.

## R3-B03 — CLOSED in corrected representation

Removed the premature `G1-P01-PROVIDER-ARM = CHATGPT_PORTABLE_EXECUTABLE` assignment.

Added:
- `G1-N02A-PROVIDER-ROUTING = CHATGPT_NATIVE`: no-call capability/routing after exact preregistration plus owner execution/provider authority;
- `G1-N02B-ARM-CLOSURE = CHATGPT_NATIVE`: fail-closed machine-readable all-preregistered-arms terminal closure.

`G1-P02` depends on arm closure and `G1-N03` consumes the same closure. A local-only preregistration may validly require no provider execution. A required provider arm with no authorized executor leaves closure blocked; it does not default to Codex.

## R3-B04 — CLOSED in corrected representation

Added `G2-N03B-ADMISSION-CLOSURE` with machine-readable modes:

- `NO_FIX_REQUIRED` — completion eligible with exact assessed protocol/candidate evidence;
- `BOUNDED_FIX_REQUIRED_AND_VERIFIED` — completion eligible only with `G2-P01` plus exact authorization, TDD and independent review evidence;
- `ARCHITECTURE_WIDENING_REQUIRED` — explicitly **not completion eligible**; it remains blocking through architecture approval, implementation planning, explicit implementation authorization, implementation, verification/review and reassessment.

`G2-M01` now depends on `G2-N03B`, not assessment alone.

## R3-N01 — INCORPORATED

Gate-2's scientific truth condition is now stated as the exact frozen runtime/workload/sandbox environment. `CODEX_MAC_LOCAL_REQUIRED` is qualified as active only if the frozen executable study selects the owner's Mac/local environment. A different exact accepted environment triggers routing reconsideration using the existing executor classes without weakening identity, workload binding, measurement units, sandbox identity or provenance.

## Additional convergence correction

The original R3 review is represented as COMPLETE at its frozen head. Added `PF-N01B-R3-TARGETED-REREVIEW` as the current READY review frontier, and moved `PF-O01-GRAPH-APPROVAL` behind that targeted re-review. The corrected package is therefore not self-approved.

## Machine validation over corrected bytes

- JSON parse: PASS
- node count: 60
- duplicate IDs: 0
- unresolved dependency IDs: 0
- dependency cycles: 0
- executor classes limited to approved four: PASS
- status vocabulary coherent: PASS
- READY nodes with unmet dependencies: 0
- COMPLETE runtime-observation nodes: 0
- Gate-0 implementation requires explicit implementation authorization: PASS
- Gate-0 runtime observation requires runtime policy + live authorization: PASS
- Gate-1 deterministic comparison requires arm closure: PASS
- Gate-1 evidence package consumes same arm closure: PASS
- Gate-2 real measurement requires admission closure: PASS
- Gate-2 architecture-widening mode is non-completing/blocking: PASS
- Gate-2 Mac routing is conditional on frozen owner-Mac environment selection: PASS
- owner graph approval remains blocked behind targeted R3 re-review: PASS

## Six-cycle correction disposition

1. factual/current accuracy — PASS;
2. cross-evidence consistency — PASS;
3. contract integrity — PASS at synthesis-graph level;
4. experimental validity — PASS at routing/closure level;
5. provenance/safety — PASS; runtime facts remain unexecuted/NOT_OBSERVED;
6. handoff readiness — **READY_FOR_TARGETED_REREVIEW**, not owner approval.

This memo records no product success, Gate promotion, provider execution, real measurement, or runtime authorization.
