# Diagnostic portfolio run ledger

## Run identity

- run_id: `run-20260921-real-preview-diagnostic-portfolio-v1`
- controller branch: `diagnostic/real-preview-failure-portfolio-v1`
- common base: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- canonical main observed: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- real media accessed: `NO`
- authoritative product fix applied: `NO`

## Start synchronization evidence

- Original admin checkout was a dirty, non-canonical planning branch; it was preserved and not used for controller edits.
- `git fetch --prune origin` completed successfully before lane dispatch.
- Remote verification: `origin/fix/real-preview-exact-interval-v1 = a4ca08817dc8c5df07d43166cf6248f746abd681`; `origin/main = aed09ca6404c20609d6d14bd11e46e8392254fb9`.
- Controller worktree: `/Users/yusuf/.codex/worktrees/diagnostic-real-preview-portfolio-v1/video-intelligence-pipeline`.

## Initial lanes

| lane | role | branch | worktree | write mode | status |
|---|---|---|---|---|---|
| lane-01-cold-systematic-debugger | independent root-cause investigation | `diagnostic/real-preview/lane-01` | `/Users/yusuf/.codex/worktrees/real-preview-lane-01/video-intelligence-pipeline` | review + lane memo / marked experiments | HANDOFF_READY; head `9c350b282cb68bb44164f6c780e7241f1ecaa411` |
| lane-02-filesystem-lifecycle | temp/output publication lifecycle | `diagnostic/real-preview/lane-02` | `/Users/yusuf/.codex/worktrees/real-preview-lane-02/video-intelligence-pipeline` | review + lane memo / marked experiments | HANDOFF_READY; head `7898ed91d581642fa7aeb7324f72c4cb3efe63d1` |
| lane-03-ffmpeg-pts | ffmpeg/PTS/muxer semantics | `diagnostic/real-preview/lane-03` | `/Users/yusuf/.codex/worktrees/real-preview-lane-03/video-intelligence-pipeline` | review + lane memo / marked experiments | HANDOFF_READY; head `bc9401adcce0eeea1e5df733e580f37e40204f13` |
| lane-04-test-gap-audit | production/test false-GREEN audit | `diagnostic/real-preview/lane-04` | `/Users/yusuf/.codex/worktrees/real-preview-lane-04/video-intelligence-pipeline` | review + lane memo / marked tests | HANDOFF_READY; head `1b0afc2d55b290cfa0ebeac21c798867fc7f8d61` |
| lane-05-verifier-contract | verifier/QC/authorization contract | `diagnostic/real-preview/lane-05` | `/Users/yusuf/.codex/worktrees/real-preview-lane-05/video-intelligence-pipeline` | review + lane memo / marked experiments | HANDOFF_READY; head `067ace8f665c3f9620c4cdfd2c24cc0691ca1d25` |
| lane-06-remediation-challenger | independent candidate design challenge | `diagnostic/real-preview/lane-06` | `/Users/yusuf/.codex/worktrees/real-preview-lane-06/video-intelligence-pipeline` | review + lane memo / marked experiments | HANDOFF_READY; head `89cc575a6c43c761b97a4e2dddff9e63d51d2938` |

All lanes were created from the exact common base and assigned `gpt-5.6-luna` with `medium` reasoning. Detailed findings remain file-backed in lane branches; no lane writes the controller branch.

## Synthesis and challenge

- Synthesis lane: `diagnostic/real-preview/synthesis`, base `74597e097eb41c0069fd5494df203e4d8f849609`, head `74a8c9671165f5bdfcd0a95a8d90beced4abc896`; its four artifacts were copied into the controller branch and reviewed.
- Cold synthesis challenger: `diagnostic/real-preview/cold-challenge`, base `d43161c330982dd5548e150cc921c6a500df4337`, head `17d013e459cf0031f9adda4605504bd828f159b3`; challenge report copied into `controller/cold-synthesis-challenge.md`.
- Challenger disposition: `INTEGRATED_AS_CAUSAL_WORDING_CORRECTION`. The temp-path result is retained as a measured synthetic hazard, not the selected explanation of the owner-run v2 event; the zero-code/invalid-output branch remains separately unresolved.

## Final verification evidence

- `git diff --check`: PASS.
- `bash -n scripts/verify-workspace.sh`: PASS.
- JSON manifest parse: PASS.
- Required portfolio artifact existence check: PASS (`PORTFOLIO_FILES_OK`).
- High-confidence tracked-secret scan: PASS (no matches).
- Repository workspace verifier: ran and reported four pre-existing/baseline failures unrelated to this docs-only portfolio: non-main branch, reference-pack source/map integrity, absent prototype `.env.local`, and pre-existing unauthorized `src/vip_fvs/real_receipt.py`. These were not changed or “fixed” in this diagnostic branch.
- Portfolio branch checkpoint before final ledger update: `731030bd94c838b4766ad309fc49565b6b70c7d7`; pushed to `origin/diagnostic/real-preview-failure-portfolio-v1`.

## Controller observations before synthesis

- Existing committed failure record reports `RENDER_FAILED: output_state=missing_or_invalid` with no downstream artifacts.
- Existing root-cause memo records literal rational `-ss/-to` parser rejection as confirmed and stream-copy exactness as a second blocker under syntactically valid controls; these remain prior evidence to challenge, not accepted final synthesis.
