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
| lane-01-cold-systematic-debugger | independent root-cause investigation | `diagnostic/real-preview/lane-01` | `/Users/yusuf/.codex/worktrees/real-preview-lane-01/video-intelligence-pipeline` | review + lane memo / marked experiments | ACTIVE |
| lane-02-filesystem-lifecycle | temp/output publication lifecycle | `diagnostic/real-preview/lane-02` | `/Users/yusuf/.codex/worktrees/real-preview-lane-02/video-intelligence-pipeline` | review + lane memo / marked experiments | ACTIVE |
| lane-03-ffmpeg-pts | ffmpeg/PTS/muxer semantics | `diagnostic/real-preview/lane-03` | `/Users/yusuf/.codex/worktrees/real-preview-lane-03/video-intelligence-pipeline` | review + lane memo / marked experiments | ACTIVE |
| lane-04-test-gap-audit | production/test false-GREEN audit | `diagnostic/real-preview/lane-04` | `/Users/yusuf/.codex/worktrees/real-preview-lane-04/video-intelligence-pipeline` | review + lane memo / marked tests | ACTIVE |
| lane-05-verifier-contract | verifier/QC/authorization contract | `diagnostic/real-preview/lane-05` | `/Users/yusuf/.codex/worktrees/real-preview-lane-05/video-intelligence-pipeline` | review + lane memo / marked experiments | ACTIVE |
| lane-06-remediation-challenger | independent candidate design challenge | `diagnostic/real-preview/lane-06` | `/Users/yusuf/.codex/worktrees/real-preview-lane-06/video-intelligence-pipeline` | review + lane memo / marked experiments | ACTIVE |

All lanes were created from the exact common base and assigned `gpt-5.6-luna` with `medium` reasoning. Detailed findings remain file-backed in lane branches; no lane writes the controller branch.

## Controller observations before synthesis

- Existing committed failure record reports `RENDER_FAILED: output_state=missing_or_invalid` with no downstream artifacts.
- Existing root-cause memo records literal rational `-ss/-to` parser rejection as confirmed and stream-copy exactness as a second blocker under syntactically valid controls; these remain prior evidence to challenge, not accepted final synthesis.
