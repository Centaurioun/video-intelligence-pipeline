# Real-source FVS autonomous remediation ledger

run_id=run-20260921-real-preview-autonomous-remediation-v1
execution_branch=remediation/real-preview-autonomous-v1
start_base_sha=5565e14e091d7937a3cf46137586390c3b1c4ca9
diagnostic_portfolio_head=be773e75fb6f2257a63b0cd049d066b3b4fce332
canonical_main_expected=aed09ca6404c20609d6d14bd11e46e8392254fb9
standing_authority=owner-approved local-real bounded envelope from pasted goal
real_media_accessed_by_controller=NO
real_preview_attempts_used=2
remediation_generations_used=2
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
- full repository suite after integration: 608 passed, 10 skipped.

## Adapter-bound generated-media lifecycle closure

- Added `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`.
- The test uses the actual `LocalPreviewAdapter`, generated decodable media,
  `/opt/homebrew/bin/ffmpeg`, and `/opt/homebrew/bin/ffprobe`; it verifies exact
  PTS selection, one-stream output, output timebase/duration, source immutability,
  private staging cleanup, final publication, and `OUTPUT_EXISTS` rerun refusal.
- Adapter-bound real-tool integration test: 1 passed.

## Eligible real preview attempt v3

authorization_id=preview-auth-real-source-fvs-20260921-v3
authorization_digest=02203abb127ad07d098b8e6556eb6530dec036ed878754f8a93d26427e04253a
tool_configuration_digest=4bc2566601507a42c9261de173995d3b0914a5a5c20e1ffb235df17e732749f4
attempt_id=preview-attempt-real-source-fvs-20260921-v3
attempt_status=SUCCEEDED
preview_path=/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-autonomous-remediation-20260921-v3/output/preview-real-v3/real-source-fvs-acceptance-20260921-plan-002.preview.mp4
preview_sha256=7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce
preview_bytes=305047
source_sha256_before=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
source_sha256_after=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
source_pts_start=35110
source_pts_end=35120
source_timebase=1/600
selected_stream_index=0
output_video_streams=1
output_timebase=1/600
output_duration_ticks=10
output_duration_seconds=0.016667
verifier_status=PASS
technical_qc_status=PASS
authoritative_receipt_revalidation=PASS
preview_receipt_path=/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-autonomous-remediation-20260921-v3/output/preview-real-v3/preview-receipt.json
preview_receipt_sha256=c18cff45db062e266bb0fba140f7c619c60fabd0163733344e8607a412630e7d
preview_receipt_digest=669f086413b6c1ef49430b35b4afe2308af9aa6dead8237437d729e05b665926
production_eligible=NO
export_eligible=NO
production_executed=NO
export_executed=NO
provider_network_activity=NO_OBSERVED
model_download=NO

## Certification and repository verifier notes

- Certification B initially returned `NEEDS_WORK` for malformed authority
  digest bypass and success-receipt output/root revalidation. Remediation
  generation 2 closed both: authoritative CLI verification now fails closed on
  malformed digests, and SUCCEEDED receipt loading rechecks output bytes,
  digest, artifact existence, and common authorized artifact-root containment.
  Schema-incompatible `BLOCKED` attestation statuses are projected to `FAIL`.
- Post-fix focused adversarial/unit suite: 30 passed. Repository suite rerun:
  607 passed, 10 skipped, with 5 unrelated environment failures requiring
  unavailable `torch` in the embedding tests; no Gate-0 files are affected.
- Focused `tests/vip_fvs` after adapter-bound integration closure: 254 passed.

- `bash scripts/verify-workspace.sh` ran after integration. It reported four
  repository-baseline failures unrelated to this lane: non-main branch,
  reference-pack integrity, prototype `.env.local` policy, and the pre-existing
  `src/vip_fvs/real_receipt.py` workspace-verifier exception. Secret scan itself
  reported no tracked credential matches. No unrelated baseline was mutated.
- canonical main remained unchanged at `aed09ca6404c20609d6d14bd11e46e8392254fb9`.

- Final workspace verifier rerun at product head `ad9da15e` returned the same
  four pre-existing repository-baseline failures (non-main execution branch,
  reference-pack integrity, prototype `.env.local` policy, and the existing
  `src/vip_fvs/real_receipt.py` exception). Secret scanning passed with no
  tracked credential matches. These do not touch the authorized remediation
  paths; execution and canonical refs were re-fetched and equal after push.

## Eligible real preview attempt v4

authorization_id=preview-auth-real-source-fvs-20260921-v4
authorization_digest=da043998e47c5cdd69bd1392edd34f18b3981cdfa411f22b7d75fa03116d208e
tool_configuration_digest=4bc2566601507a42c9261de173995d3b0914a5a5c20e1ffb235df17e732749f4
attempt_id=preview-attempt-real-source-fvs-20260921-v4
attempt_status=SUCCEEDED
preview_path=/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-autonomous-remediation-20260921-v4/output/preview-real-v4/real-source-fvs-acceptance-20260921-plan-002.preview.mp4
preview_sha256=7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce
preview_bytes=305047
source_sha256_before=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
source_sha256_after=3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139
source_pts_start=35110
source_pts_end=35120
source_timebase=1/600
selected_stream_index=0
output_video_streams=1
output_timebase=1/600
output_duration_ticks=10
output_duration_seconds=0.016667
verifier_status=PASS
technical_qc_status=PASS
authoritative_receipt_revalidation=PASS
preview_receipt_path=/Users/yusuf/.codex/video-intelligence-pipeline/real-source-fvs-autonomous-remediation-20260921-v4/output/preview-real-v4/preview-receipt.json
preview_receipt_sha256=f357c69e6ac541470ec1306993293e610affdc18ac6eed9c88ef6111c15e6662
preview_receipt_digest=8437337226855fd442cf49ebb3454cbc4928b08eb7e3f8accc7622451947b34d
production_eligible=NO
export_eligible=NO
production_executed=NO
export_executed=NO
provider_network_activity=NO_OBSERVED
model_download=NO
