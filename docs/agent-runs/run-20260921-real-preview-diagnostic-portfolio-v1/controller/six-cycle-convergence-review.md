# Controller six-cycle convergence review

Run: `run-20260921-real-preview-diagnostic-portfolio-v1`  
Controller branch: `diagnostic/real-preview-failure-portfolio-v1`  
Common base: `a4ca08817dc8c5df07d43166cf6248f746abd681`

This is one compact review after the six-lane discovery wave and synthesis. It
does not select or apply an authoritative remediation.

## Cycle 1 — factual / current accuracy

- Remote verification before dispatch matched the requested refs:
  `origin/fix/real-preview-exact-interval-v1 = a4ca08817dc8c5df07d43166cf6248f746abd681` and
  `origin/main = aed09ca6404c20609d6d14bd11e46e8392254fb9`.
- All six lane worktrees were created from the common base and each committed
  only its unique lane memo. The controller independently verified clean lane
  status and memo-only diffs.
- The synthesis correctly distinguishes the prior v1 parser failure from the
  changed v2 path and does not claim the real v2 stderr/return code was captured.
- Lane 03's exact head is `bc9401adcce0eeea1e5df733e580f37e40204f13` (the
  compact handoff omitted one `d`; the worktree/ref is authoritative).

## Cycle 2 — cross-evidence consistency

- Lane 02's `mkstemp` experiment and Lane 01's independent control-flow trace
  agree that a pre-created output is a sufficient synthetic implementation
  hazard, but the cold challenger correctly found that its nonzero FFmpeg
  refusal does not match the committed v2 `output_state=missing_or_invalid`
  branch. The synthesis now keeps `H_temp_path` and
  `H_v2_zero_code_invalid_output` separate; both production causal statuses are
  `NOT_OBSERVED`.
- Lanes 03 and 06 agree that parser-safe decode/trim still leaves zero-frame
  and non-frame-aligned duration policy hazards; no lane promotes these to the
  observed v2 cause.
- Lane 04's false-GREEN findings and Lane 05's downstream contract findings are
  secondary blockers, not retroactive explanations of the render refusal.

## Cycle 3 — contract integrity

- Sealed plan, placement, mapping, ReviewBundle, dependency, decision, source
  interval, stream selection, and non-production boundary remain unchanged.
- No lane accessed the real source, provider/cloud/model/network, canonical
  main, or production/export path. No interval widening, padding, or authority
  regeneration was proposed as an accepted action.
- Evidence classes remain assertion-level: synthetic command results are
  `MEASURED`; code/record agreement is `MATCHED`; unavailable real subprocess
  state is `NOT_OBSERVED`. No visual/audio claim was introduced.

## Cycle 4 — experimental validity / falsifiability

- The leading temp-path hypothesis was directly discriminated by equivalent
  generated renders with an existing versus non-existing output path; the
  pre-created path alone reproduced refusal.
- The v1 rational syntax hypothesis was independently reproduced with generated
  media and separated from the v2 command shape.
- Stream-copy, decode/filter, VFR passthrough, timescale, HEVC conversion, and
  zero-frame behavior were tested on generated media. Negative results remain
  in the lane reports.
- The real v2 subprocess details remain unresolved because re-execution against
  real media is outside this goal; this is an evidence boundary, not an
  experimental failure to hide.

## Cycle 5 — provenance / safety / audit honesty

- Six lane reports, exact branches, base/head SHAs, commands, measurements,
  rejected alternatives, and limitations are preserved under the run package.
- The synthesis labels tested versus untested candidates and records explicit
  lane conflicts. No experimental implementation was merged into the
  controller branch.
- No real media bytes were read, hashed, probed, decoded, rendered, or retried.
  No model/provider/network activity occurred. No destructive cleanup was run.

## Cycle 6 — handoff / convergence readiness

The evidence is converged enough for a fresh remediation controller to begin
with a bounded, owner-reviewed experiment matrix: capture the missing
subprocess state; test the pre-created-path hazard and the zero-code invalid-
output hypothesis separately; then add adapter-bound synthetic media tests.
Before any real retry, that controller must resolve the non-frame-aligned
timing policy, zero-frame refusal behavior, subprocess diagnostic retention,
and downstream verifier/receipt coupling. The portfolio does not choose among
those policy decisions and does not authorize a real operation.

## Review disposition

`CONVERGED_FOR_OWNER_REVIEW_AFTER_CAUSAL_WORDING_CORRECTION_WITH_EXPLICIT_UNRESOLVEDS`

No targeted follow-up lane is required: remaining unknowns either require the
owner's timing/authority decision or forbidden real-media runtime evidence.
