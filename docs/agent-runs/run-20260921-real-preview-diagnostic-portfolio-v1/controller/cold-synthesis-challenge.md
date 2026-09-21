# Cold synthesis challenge — real-preview diagnostic portfolio

## Identity and boundary

- Run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- Role: fresh, read-only synthesis challenger
- Frozen base inspected: `d43161c330982dd5548e150cc921c6a500df4337`
- Scope: synthesis package, controller review, all six lane reports, committed
  failure records, and checked-in implementation/tests only
- Real media, provider/network/model/cloud activity: **not accessed**
- Product code, sealed plan/authorization, canonical `main`, and other
  worktrees: **not modified**

## Challenge verdict

`SYNTHESIS_NEEDS_CORRECTION_BEFORE_OWNER_HANDOFF`

The portfolio is generally evidence-disciplined and preserves the important
unknowns, but one material causal overstatement remains. The v2 event's exact
subprocess cause is not merely an unrecorded variant of the synthetic
pre-created-path refusal: the observed synthetic refusal has a different
control-flow signature from the committed v2 refusal record. The synthesis
should downgrade the temp-path item to a plausible implementation hazard and
synthetic sufficient cause, not a leading explanation of the owner-run v2
event, unless a wrapper/runtime explanation is independently evidenced.

## Material finding: v2 causal signature is internally inconsistent

The synthesis says Lane 02 reproduced “the same failure” and that the adapter
maps it to `RENDER_FAILED: output_state=missing_or_invalid`, while also saying
the production return code/stderr are `NOT_OBSERVED`. The checked-in adapter
does not support that mapping for the observed FFmpeg refusal:

1. `LocalPreviewAdapter` calls FFmpeg with an existing `mkstemp` pathname,
   `-nostdin`, and no `-y`.
2. Lane 02's E1 experiment shows FFmpeg refusing that existing pathname with
   `File already exists. Exiting.` and a nonzero process result.
3. The implementation maps a nonzero result to
   `RENDER_FAILED: returncode=...; stderr_sha256=...; stderr_excerpt=...`.
   `output_state=missing_or_invalid` is emitted only when the result code is
   zero and the temp path is absent, zero-byte, or oversized.

Therefore the pre-created path is a **confirmed synthetic sufficient cause of
an FFmpeg refusal**, and a real implementation defect worth fixing, but it is
not established as the cause of the committed v2 status string. The v2 status
string instead strongly constrains the missing observation toward a zero-code
invalid-output branch (or an unrecorded wrapper/normalization step). The
portfolio's own Lane 01 correctly makes this control-flow point, but the
synthesis and `contradictions.md` partially undo it by calling the Lane 02
result the “same failure” and the “leading explanation.” This is a material
inference upgrade that should be corrected explicitly.

Required wording correction: retain both findings as separate hypotheses:

- `H_temp_path`: measured synthetic FFmpeg refusal; implementation-level
  hazard; production causal status `NOT_OBSERVED`.
- `H_v2_zero_code_invalid_output`: consistent with the committed v2 stable
  detail; exact cause `NOT_OBSERVED`.

Do not claim that eliminating the pre-created pathname is sufficient to explain
or remediate the v2 event until bounded production return code, stderr, temp
existence/size, and argv identity are captured under a newly authorized run.

## Candidate-status challenge

Candidate C2 (“pre-created temp plus `-y`”) is labelled “synthetically viable”
in the candidate matrix, but the lane evidence describes it as a proposed
alternative and does not show an executed `-y` experiment or adapter-bound
test. This is not a production recommendation, but the status should be
`UNTESTED / plausibility only` (or be backed by a clearly recorded synthetic
command result). The same distinction should be applied consistently to any
candidate whose evidence is only code reasoning.

The preferred private non-existent temp pathname candidate also has no
adapter-bound generated-media test; its current evidence is a direct FFmpeg
filesystem experiment plus source inspection. That is adequate to establish a
testable hypothesis, not to mark the future adapter lifecycle as validated.

## False-GREEN and runtime caveats

The synthesis correctly retains the central false-GREEN seam: direct
generated-media coverage bypasses `LocalPreviewAdapter`, while the adapter CLI
chain doubles FFmpeg/FFprobe. The following lane-04 findings are present in
the lane report but are only compressed or absent from the synthesis-level
diagnosis and should remain visible as secondary test gaps:

- receipt/output-path binding and load of emitted verifier/QC/receipt artifacts;
- rerun/idempotency and `OUTPUT_EXISTS` behavior;
- temporary-file cleanup assertions on failure/probe/publication collision;
- executable replacement/tool-version lifecycle checks; and
- the fact that the 24-pass result used an available Python 3.14 runtime,
  while the authoritative repository test runtime was not established.

These omissions do not change the primary causal challenge, but they prevent
“green suite” from being read as a complete adapter lifecycle certification.

## Authority-boundary review

No direct authority boundary was formally weakened in the synthesis: real
media, retry, interval widening/padding, and production/export claims remain
prohibited, and candidate changes are repeatedly marked owner-authorized.
However, the closing language that a remediation controller should begin by
eliminating the temp-path issue is solution-leading despite the causal-signature
gap above. It should be framed as a bounded hypothesis to test, alongside the
zero-code/invalid-output hypothesis, not as the selected explanation or fix.

## Preserved disagreements

- Lane 02: pre-created output is a confirmed primary root cause in its
  synthetic reproduction.
- Lane 01: exact v2 subprocess state is unresolved; the stable detail points
  away from a normal nonzero FFmpeg refusal.
- Lane 03/06: decode/filter is conditionally viable on synthetic media but
  timing/empty-selection policy remains owner-dependent.
- Lane 04: current tests exercise Python lifecycle but do not exercise the
  real media-tool seam.
- Lane 05: verifier/receipt digest and authoritative revalidation weaknesses
  are future-success blockers, not explanations of the failed render.

## Final disposition

`CHALLENGE_COMPLETE; MATERIAL_CAUSAL_WORDING_CORRECTION_REQUIRED; NO_PRODUCT_FIX`

This memo is a challenge record, not an authorization, remediation, or
production-readiness certification.

