# Diagnostic synthesis — real-preview failure portfolio

## Identity and scope

- Run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- Synthesis branch: `diagnostic/real-preview/synthesis`
- Synthesis base: `74597e097eb41c0069fd5494df203e4d8f849609` (controller snapshot with all six lane reports)
- Common lane base: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- Controller/common evidence branch: `diagnostic/real-preview-failure-portfolio-v1`
- Real media, providers, network, models, cloud, and canonical `main`: not accessed
- Authoritative product fix: not applied

This is a diagnostic portfolio, not an implementation authorization or a production-readiness certification. `MEASURED` below refers to local synthetic fixtures unless explicitly marked as committed owner-run evidence. `MATCHED` means implementation/record consistency; `NOT_OBSERVED` means the protected production fact was not captured.

## Failure being explained

The owner-run v2 record reports `RENDER_FAILED: output_state=missing_or_invalid`, no preview/verifier/QC/receipt, and unchanged source SHA (`3834a376...fae139`). The older acceptance record reports the exact interval `[35110/600,35120/600)` and the prior stream-copy command. Its preserved FFmpeg diagnostic is `Invalid duration for option ss: 35110/600` (return code 234). These are two related but distinct failure events.

## Converged causal picture

### Confirmed root causes / blockers

1. **V2 implementation hazard: pre-created FFmpeg output path.** `LocalPreviewAdapter` calls `mkstemp`, closes but retains the existing empty pathname, then invokes FFmpeg with `-nostdin` and no `-y`. Lane 02 reproduced a sufficient synthetic refusal: FFmpeg rejected the existing path and emitted “File already exists. Exiting.” This is `MEASURED` synthetic evidence plus `MATCHED` control-flow evidence, but it is not established as the cause of the owner-run v2 status. The implementation maps a nonzero subprocess result to a return-code/stderr detail, whereas the committed v2 record says `output_state=missing_or_invalid`, which is the zero-code invalid-output branch. The production causal status of this hypothesis is therefore `NOT_OBSERVED`.

2. **V2 zero-code invalid-output hypothesis.** The committed stable detail is consistent with FFmpeg returning zero while the temporary output was absent, zero-byte, or over-limit, or with an unrecorded wrapper/normalization step. The exact subprocess return code, stderr, argv, temp state, and byte count were not preserved. This remains unresolved and must be tested alongside the temp-path hazard in any future authorized remediation.

3. **V1 literal-rational parser failure.** The earlier stream-copy argv passed `35110/600` and `35120/600` as FFmpeg duration-option text. Committed owner-run stderr and independent synthetic reproduction show FFmpeg 9.0.1 rejects this syntax before demux/mux (`Invalid duration for option ss`). This is `MEASURED` committed/synthetic evidence and explains v1, not the changed v2 argv.

4. **V1 stream-copy cannot guarantee arbitrary source-PTS membership.** Keyframe/packet-boundary controls show that syntactically valid decimal seek plus `-c copy` can be empty, out of window, or remuxed onto a different timescale. This is `MEASURED` synthetic evidence. It remains a blocker even if rational spelling is changed.

### Likely secondary blockers and contract hazards

- The v2 decode/filter shape can return exit code 0 with a header-only MP4 and zero streams when no decoded frame lies in the half-open interval. `trim=start_pts/end_pts` selects observed frames; it does not manufacture endpoint frames. This is `MEASURED` synthetic evidence; whether the real interval selected zero frames is `NOT_OBSERVED`.
- Exact `duration_ts == end-start` is not generally valid for non-frame-aligned or VFR intervals. Measured outputs follow retained frame timing and encoder/muxer behavior. A declared frame-boundary policy is required; silent padding/rounding is unauthorized. `MEASURED` synthetic, owner decision required.
- Current green tests bypass the real media-tool seam (direct FFmpeg test) or fake FFmpeg/FFprobe (adapter CLI chain). Adapter-bound real-media lifecycle, publication identity, cleanup, and decodability are therefore false-GREEN risks. `MEASURED` test audit.
- Downstream verifier/receipt contracts permit artifact digest substitution and self-consistent forged success envelopes unless separately revalidated. These are `MATCHED`/source-inspection findings and future-success blockers, not causes of the render refusal.

### Falsified hypotheses

- Tool/authorization mismatch was not the render cause: validated authorization would refuse earlier with an identity/configuration error. `MATCHED` control-flow evidence.
- Source/output collision, hard-link publication, and final-path overwrite were not necessary to reproduce v2; the failure occurs before publication. `MEASURED` synthetic lifecycle evidence.
- The corrected v2 argv is not universally unable to render: frame-containing generated intervals produce valid one-stream H.264 output. `MEASURED` synthetic evidence.
- “The entire preview path is monkeypatched” is inaccurate: Python lifecycle code runs, but media tools and probe output are doubled in the main CLI integration. `MATCHED` test audit.

## Candidate disposition (diagnostic only)

| Candidate | Status | Evidence / boundary |
|---|---|---|
| Private non-existent temp output (private temp directory/name), retain probe/source recheck/hard-link publish | Direct filesystem hypothesis test only; adapter-bound behavior untested | Lane 02; minimal lifecycle candidate, but owner authorization required |
| Add `-y` to unique temp only | Untested plausibility alternative; not preferred | Lane 02 reasoning only; must never apply to final publication path |
| Decode/filter on measured source PTS, `setpts`, `fps_mode=passthrough`, explicit observed-frame policy | Tested synthetic and contract candidate | Lanes 03/06; requires owner decision for non-frame-aligned intervals |
| Rational-to-decimal conversion | Tested syntactically; unselected | Lane 06; rounding and seek authority weaken source-PTS exactness; new config/authorization needed |
| Keep stream copy with decimal `-ss/-to` | Rejected | Lanes 03/06; does not solve keyframe/PTS membership |
| Broaden/pad/regenerate the sealed interval | Untested and authority-violating | Explicitly prohibited by failure record/contract; not a candidate for this run |
| Change codec/container, hardware path, PyAV, or add dependencies | Untested and out of scope | Would change tool/configuration identity and authorization surface |
| Verifier artifact-to-plan digest binding and authoritative receipt revalidation | Candidate future hardening; not applied | Lane 05; required before trusting a future success, not a render fix |

## Verdict

`DIAGNOSTIC_PORTFOLIO_COMPLETE; V2_CAUSAL_SIGNATURE_UNRESOLVED_WITH_TESTABLE_TEMP_PATH_HAZARD; PRODUCTION_SUBPROCESS_DETAILS_UNRESOLVED; OWNER_DECISION_REQUIRED`

No claim of real-source renderability, successful preview, frame accuracy, visual/audio quality, export eligibility, or production readiness is supported.

## Lane references

| Lane | Branch | Base | Head recorded in controller ledger | Verdict |
|---|---|---|---|---|
| 01 cold systematic debugger | `diagnostic/real-preview/lane-01` | `a4ca0881` | `9c350b28` | v1 causes confirmed; v2 exact subprocess state unresolved |
| 02 filesystem lifecycle | `diagnostic/real-preview/lane-02` | `a4ca0881` | `7898ed91` | pre-created output sufficient cause |
| 03 FFmpeg/PTS | `diagnostic/real-preview/lane-03` | `a4ca0881` | `bc9401ad` | empty-selection/timing hazards measured |
| 04 test-gap audit | `diagnostic/real-preview/lane-04` | `a4ca0881` | `1b0afc2d` | adapter real-media seam uncovered |
| 05 verifier contract | `diagnostic/real-preview/lane-05` | `a4ca0881` | `067ace8f` | downstream digest/receipt blockers |
| 06 remediation challenger | `diagnostic/real-preview/lane-06` | `a4ca0881` | `89cc575a` | measured-PTS candidate; owner policy needed |
