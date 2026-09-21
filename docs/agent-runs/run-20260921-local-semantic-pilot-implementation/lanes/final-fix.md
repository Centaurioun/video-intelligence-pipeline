# Final bounded remediation — local semantic integration

## Identity

- lane: `final-fix`
- base: `08fbc67a0b32a1d6841b70809b904f0395948836`
- effective model: `gpt-5.6-luna`, reasoning `medium`
- write scope: coordinator/CLI/local-model paths assigned by parent

## Changes

- `run_vertical_slice` now accepts an injected `CheckedLocalSemanticRuntime`
  directly and the built-in functional service accepts/retains the checked
  runtime in stage context. This removes the built-in service signature
  `TypeError` and prevents the coordinator from silently dropping the runtime.
- The persistent-index real CLI now requires explicit model identity and frozen
  revision, and opens sessions only through `open_local_model` with exact
  weights, processor-asset, revision, offline/device, and immediate post-open
  revalidation. The fake CLI path retains its existing explicit test seam.
- The FVS CLI real path now requires owner authorization plus explicit model
  root, identity, revision, and weights digest. Runtime construction is lazy so
  authorization precedes model open; the factory then uses the same validated
  local-model boundary and supplies checked image/text embedders and a semantic
  space to the coordinator.

## Verification

- `python3 -m compileall -q src/vip_fvs/coordinator.py src/vip_fvs/cli.py experiments/persistent_local_index/cli.py experiments/persistent_local_index/local_model.py` — PASS.
- `git diff --check` — PASS.
- Focused pytest command was attempted but is `NOT_OBSERVED`: this lane's
  Python environment has no `pytest` and importing the FVS package also lacks
  `PIL` (`ModuleNotFoundError`). No model, media, network, or provider runtime
  was executed.
- Gate-3 C1 `local_temporal_pass` / receipt-authority issue was not changed:
- Incremental C1 fix: VFR `local_temporal_pass` now additionally requires
  derived module evidence to be healthy (all executed modules pass, no module
  failure/error). The approved synthetic path may remain locally PASS while
  `gate3_receipt.m3_would_be_claimable` is false: M3 claimability is a
  non-claim boundary, not local slice success. C2/C3 remain deferred.
- A new adversarial test could not be added because the parent-assigned write
  scope excludes test paths; the condition is intentionally narrow and covered
  by static compilation. The parent should add/run the regression in its
  integration lane.
- Incremental real-service wiring: the built-in synthetic service now consumes
  an injected checked runtime by passing its image/text embedders and semantic
  space to retrieval with `fake_embedder=False`. The coordinator may
  default-configure this built-in service for the bounded synthetic source
  recipes when a checked real runtime exists; authorization remains the first
  real-mode gate. No model/media execution was performed in this lane.

## Verdict

`CANDIDATE_READY_WITH_ENVIRONMENT_NOT_OBSERVED`; parent must run the exact
focused suite in the dependency-complete runtime and adjudicate the remaining
Gate-3 C1 blocker separately.
