# Contradictions and explicit lane conflicts

This file records disagreements rather than silently collapsing them. The lanes share the same committed base but answer different causal questions.

## Conflict 1 — what exactly caused v2?

- Lane 02 calls the pre-created `mkstemp` output a **confirmed synthetic sufficient cause**, reproducing FFmpeg refusal.
- Lane 01 says the v2 stable record cannot distinguish nonzero FFmpeg return, missing/zero output, or other subprocess state because return code, stderr, temp existence, and byte count were not preserved; the adapter's control flow points away from mapping a normal nonzero refusal to `output_state=missing_or_invalid`.
- Synthesis resolution: retain both as separate hypotheses. `H_temp_path` is a measured implementation hazard with production causal status `NOT_OBSERVED`; `H_v2_zero_code_invalid_output` is consistent with the committed status string but also unresolved. The portfolio must not call the temp-path result the leading explanation or the same observed failure.

## Conflict 2 — should exact duration equal requested tick width?

- Existing v2 output validation expects `duration_ts == end-start`.
- Lanes 01, 03, and 06 measure one-frame and non-frame-aligned outputs whose duration follows retained frame/muxer timing rather than the numeric interval width.
- Synthesis resolution: no candidate may silently relax or enforce this contract. The owner must choose an explicit representability policy, with selected frame PTS and output timing recorded separately. Any policy change requires contract/authorization review.

## Conflict 3 — is the v2 decode/filter path viable?

- Lane 03/06 measure valid one-stream outputs for frame-containing intervals.
- Lane 01/03 measure successful header-only MP4s for empty selections.
- Synthesis resolution: the command shape is conditionally viable, not universally valid. “FFmpeg returned zero” is insufficient; stream/frame evidence is required.

## Conflict 4 — how much do current tests prove?

- Green tests exercise substantial Python authority and receipt flow.
- Lane 04 identifies that actual adapter-to-FFmpeg/FFprobe behavior is absent or doubled, and lane 05 could not run pytest in its local runtime (while lane 04 used a bundled runtime and observed 24 passes).
- Synthesis resolution: retain both facts. The suite is meaningful `MEASURED` synthetic evidence, but it does not certify the real-media lifecycle.

## Non-conflicts retained as separate findings

- V1 rational parser failure and stream-copy exactness are confirmed historical blockers, not explanations of the changed v2 command.
- Verifier/receipt digest-binding weaknesses are downstream acceptance risks; they did not execute because v2 failed before artifact production.
- Hard-link publication is intentionally non-overwriting and behaved as designed under synthetic concurrency; it is not established as the render failure.
