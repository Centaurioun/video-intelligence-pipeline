# Gate-1 synthetic fixtures

All Gate-1 fixtures are **synthetic** and are generated in-memory by
`gate1.synthetic` / `gate1.control.run_synthetic`. No fixture in this tree is
benchmark data, provider output, model output, or protected/archive media.

Nonclaims:

- Synthetic values cannot substantiate real capability, provider, runtime, corpus,
  archive, superiority, winner, or Gate-promotion claims.
- Runtime/provider/model observations remain `NOT_OBSERVED`; a provider-shaped arm
  identifier is opaque data and is never resolved.
- `NOT_OBSERVED` is an availability/status marker, not a sixth evidence class.
- The five canonical evidence classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
  `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`.

Run roots written by these fixtures are closed by `schemas/gate1/registry.v1.json`
(exactly fourteen artifacts) and are checked by `gate1.verify.verify_run`, which
recomputes ranking, metric, and outcome semantics with verifier-owned formulas.
