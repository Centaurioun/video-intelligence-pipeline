# Root J — Falsification lane dispositions

BASE_SHA at dispatch=187baad58939c7cfc961c31958d11f5dfd34f263
Lanes are READ-ONLY; Root J is the sole integrator. Child completion is not acceptance:
every finding below was re-verified by Root J before a disposition was recorded.

## Lane L06 — accounting / frozen population / conservation

Lane verdict CONFIRMED_DEFECTS, 4 findings. Root-J dispositions:

### L06-D1 — "an OMITTED/NOT_RUN unit still contributes its frozen label to the metric"
DISPOSITION=**REJECTED_AS_FRAMED** (not a software defect; recorded as an architecture gap)
SEVERITY_OF_RESIDUAL=IMPORTANT (documentation/representability, not correctness)

Reason the framing is wrong — the binding Gate-1 design says the opposite:

> "Metrics use the frozen denominator for their declared estimand. Runtime failures and
> empty results remain represented under the frozen rule and **cannot shrink the
> denominator to successful outputs**."
> — `docs/superpowers/specs/2026-09-24-gate1-framework-current-contracts-delta-design.md`
> (historical E spec blob `aee89d889cc1d699e07a1d660be88c1cb0de973e`), section on accounting.

The verifier's behaviour is therefore *correct on the frozen-denominator rule*: the metric
is a mean over the frozen planned unit population's labels, and `accounted_units` equals
`summary.planned_denominator` (the planned population), not the succeeded count. Making the
metric exclude OMITTED units would shrink the denominator to successful outputs, which the
frozen design explicitly forbids. No behaviour change is authorized.

Genuine residual (NOT fixed, recorded as an open architecture item): the same design text
also says "A **permitted omission** remains explicit and **affects coverage according to
the preregistered rule**". The framework currently distinguishes no permitted omission from
a runtime failure, and declares no preregistered coverage rule, so an omission changes no
disclosed value. Closing that requires a new preregistered coverage rule *surface* — a
Gate-1 design decision the frozen authority does not settle and does not authorize Root J
to invent. It does **not** make any accepted run incorrect under the frozen estimand: the
metric, validity, and outcome remain exactly the frozen-denominator computation.

### L06-D2 — malformed persisted rows raised raw TypeError/KeyError
DISPOSITION=**ACCEPTED_AND_FIXED** (commit `64d7c9f8`). Independently reproduced by Root J
for 8 malformed shapes; now all raise typed `Gate1Error`. 15 new tests, RED before GREEN.

### L06-D3 — both accounting schemas are loaded by no runtime path; `additionalProperties:false` had no force
DISPOSITION=**ACCEPTED_AND_FIXED_IN_SCOPE** (commit `64d7c9f8`). Root J independently
confirmed the same class by a different route (R01-1) and confirmed it generalizes: 6 of 10
artifact payloads accepted an undeclared key under the full attacker model (artifact
rewritten **and** its manifest entry digest repaired). Fixed by enforcing the closed declared
shape for `frozen_population.json` and `unit_dispositions.jsonl` (+ nested attempt rows) on
the read path.

Residual NOT fixed, recorded as open: the other payloads that also lack key closure
(`result.json`, `evaluation_report.json`, `frozen_evaluation_inputs.json`,
`ranking_inputs.jsonl`, `unit_dispositions.jsonl` non-row keys, `source_split.json`), and the
fact that the JSON Schema documents themselves are still not executed by any validator
(`jsonschema` is not a declared dependency). Root J intentionally did not add a new
dependency or a general schema-execution layer; that is a convergence-phase decision.

### L06-D4 — non-string `reason` persisted into a verified run
DISPOSITION=**ACCEPTED_AND_FIXED** (commit `64d7c9f8`). Reproduced for `5`, `true`, `["x"]`.

### L06 invariants accepted
- disposition/attempt independence: ENFORCED (historical finding #1 truly fixed)
- row-level bijection before aggregate: ENFORCED (historical #5 truly fixed)
- `measured_values` populated: YES (historical #4 fixed); caveat recorded — the shipped
  verifier calls `account_units` without `measured=`, so the measured path is exercised
  only by unit tests.
- frozen-population schema field set matches its projection: YES (historical #2 half fixed)
- `UnitDisposition` provenance ref: ABSENT (historical #3 remained unfixed; see open items)

## Root-J direct finding R01-1
DISPOSITION=**ACCEPTED_AND_FIXED** (commit `64d7c9f8`) — same class as L06-D3, independently
reproduced. See `lanes/R01-root-independent-verification.md`.
