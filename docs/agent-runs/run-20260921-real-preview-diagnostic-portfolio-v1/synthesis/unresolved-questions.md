# Unresolved questions and evidence gaps

These questions remain deliberately open. None authorizes access to protected media or a production retry.

## Production subprocess facts missing from the v2 record

1. What were the exact FFmpeg return code, bounded stderr, argv digest, temp pathname state, and byte count?
2. Did FFmpeg refuse the already-existing temp path, or did another failure produce the same stable refusal code?
3. Was the temporary path removed by the adapter's `finally` block after the failure, or was it already absent/zero before cleanup?

The cold challenge makes the causal split explicit: `H_temp_path` is a
measured synthetic implementation hazard, while `H_v2_zero_code_invalid_output`
is the hypothesis most consistent with the recorded status string. Neither is
production-confirmed without the missing subprocess fields.

## Source timing and media facts not observed

4. Does the sealed real source contain any decoded presentation frame PTS in `[35110,35120)` at its measured timebase?
5. What are the source codec/container, timebase origin, edit lists, frame cadence/VFR behavior, B-frame composition offsets, discontinuities, rotation, and audio streams?
6. Would measured-PTS decode/filter yield a frame-containing output, a header-only zero-stream output, or another decoder/muxer refusal?
7. If frames exist, which explicit policy governs non-frame-aligned endpoints and expected output duration: exact representability refusal, observed-boundary rounding, or another owner-approved rule?

## Lifecycle and security/test gaps

8. What is the approved crash/SIGKILL/power-loss stale-temp policy, and can output-root permissions/symlink races be excluded at the intended boundary?
9. Which test runtime is authoritative for the repository, and should the bundled runtime be recorded as the reproducibility path for the 24 synthetic passes?
10. When should the adapter-bound generated-media test be added, and what exact final-path/receipt/cleanup assertions are required?
11. Should verifier artifact-to-plan digest binding be added directly to `verify_preview`, or should consumers be required to call a separate authoritative receipt verifier?
12. How should failed/refused receipts remain loadable while preventing a self-consistent forged `SUCCEEDED` envelope?
13. What independent evidence is required for tool version/identity compatibility between authorization, render, verification, and receipt generation?

## Evidence boundary

The only owner-source facts established here are the committed fail-closed status, interval/command history, authorization/plan identifiers, unchanged source SHA, and absence of downstream artifacts. No visual, audio, frame-accurate, provider, cloud, export, or production-readiness claim is established (`NOT_OBSERVED`).
