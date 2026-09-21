# Real-source FVS autonomous remediation ledger

run_id=run-20260921-real-preview-autonomous-remediation-v1
execution_branch=remediation/real-preview-autonomous-v1
start_base_sha=5565e14e091d7937a3cf46137586390c3b1c4ca9
diagnostic_portfolio_head=be773e75fb6f2257a63b0cd049d066b3b4fce332
canonical_main_expected=aed09ca6404c20609d6d14bd11e46e8392254fb9
standing_authority=owner-approved local-real bounded envelope from pasted goal
real_media_accessed_by_controller=NO
real_preview_attempts_used=0
remediation_generations_used=0
process_policy_commit=5565e14e091d7937a3cf46137586390c3b1c4ca9

## Start synchronization

canonical_main_local=aed09ca6404c20609d6d14bd11e46e8392254fb9
canonical_main_remote=aed09ca6404c20609d6d14bd11e46e8392254fb9
execution_branch_remote=NOT_OBSERVED_YET
preexisting_dirty_state=preserved in original planning worktree; execution worktree clean at start

## Lane registry

| lane | scope | branch/worktree | status | disposition |
|---|---|---|---|---|
| auth-diagnostics | v2 subprocess observability | agent/.../auth-diagnostics | COMPLETE | INTEGRATED memo c5916c4 |
| temp-lifecycle | temp path and cleanup | agent/.../temp-lifecycle | COMPLETE | INTEGRATED memo 6526cac |
| pts-representability | source PTS policy | agent/.../pts-representability | COMPLETE | INTEGRATED memo 24f03fc |
| adapter-generated-media | real tool lifecycle test gap | agent/.../adapter-generated-media | COMPLETE | INTEGRATED memo f6f7180 |
| verifier-binding | artifact authority binding | agent/.../verifier-binding | COMPLETE | INTEGRATED memo 0e58a6e |
| receipt-revalidation | receipt/QC/artifact coupling | agent/.../receipt-revalidation | COMPLETE | INTEGRATED memo 9944d35 |
| publication-concurrency | publication race safety | agent/.../publication-concurrency | COMPLETE | INTEGRATED memo e253c10 |
| challenger | independent boundary challenge | agent/.../challenger | COMPLETE | INTEGRATED memo 35ac627 |
| verifier-fix | canonical digest binding implementation | agent/.../verifier-fix | COMPLETE | INTEGRATED candidate d1fbf2a |
| receipt-fix | success receipt attestation implementation | agent/.../receipt-fix | COMPLETE | INTEGRATED candidate 3df871a |

## Authority invariants

- source=/Users/yusuf/Movies/kolaj-1-uzun.mp4
- source_sha256=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
- stream=0
- interval=[35110,35120) @ 1/600
- exact_policy=EXACT_REPRESENTABILITY
- production_eligible=false
- export_eligible=false
- provider_network_model_activity=prohibited

## Discovery union and first remediation generation

- confirmed synthetic root cause: FFmpeg rejects pre-created staging pathname
  without `-y`; production v2 causal status remains `NOT_OBSERVED`.
- confirmed fix: private staging directory with non-existent child output path.
- diagnostics now retain return code, bounded stderr digest/excerpt, temp
  existence/bytes, and ffmpeg argv digest before cleanup.
- verifier binds canonical PreviewArtifact digests when present and rejects
  forged 64-hex substitutions against sealed plan/placement/mapping/auth.
- successful receipts require verifier PASS, TechnicalQC PASS, matching
  attempt identity, and byte/digest-valid referenced artifacts.
- source read-only probe observed stream 0 `hevc`, timebase `1/600`; compact
  frame probe observed PTS 35110 and 35120 with 10-tick cadence around the
  sealed interval. This is measured source evidence, not visual/audio evidence.
- focused post-remediation suite: 37 passed under the bundled Python 3.14
  runtime with `PYTHONPATH=.:src:experiments`.
