# Lane Q7 — frozen real-pilot query analysis

## Identity and preflight

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `Q7-analysis`
- Task: evaluate the frozen query `a poster showing a male ballet dancer leaping through the air` against anchor `220.0 s`, using the frozen A10 rubric and the A7 historical baseline.
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- Write mode: `REVIEW_ONLY` (this memo only)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-real-pilot-lanes/Q7-analysis
branch=agent/run-20260921-local-semantic-real-pilot/Q7-analysis
base_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
head_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/Q7-analysis.md
```

## Evidence inspected

- `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A10-rubric-freeze.md` — frozen query, anchor, source-native distance calculation, and label precedence.
- `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A7-historical-baseline.md` — historical persistent-index Q7 result and classification.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md` — preserved historical Q7 result context.
- Frozen Q7 Top-5 supplied in the lane task packet: `(1,49,132330/600,0.07290955),(2,25,67520/600,0.04495867),(3,28,75620/600,0.04312513),(4,20,54020/600,0.04237997),(5,53,143130/600,0.04070630)`.

## Frozen result analysis

The source-native timebase is `1/600`; distances below use measured integer PTS divided by 600, not nominal FPS arithmetic.

| Rank | Candidate | Time (s) | Distance from 220.0 s | Score |
|---:|---|---:|---:|---:|
| 1 | row 49 | 220.550000 | +0.550000 s | 0.07290955 |
| 2 | row 25 | 112.533333 | −107.466667 s | 0.04495867 |
| 3 | row 28 | 126.033333 | −93.966667 s | 0.04312513 |
| 4 | row 20 | 90.033333 | −129.966667 s | 0.04237997 |
| 5 | row 53 | 238.550000 | +18.550000 s | 0.04070630 |

Rank 1 is within the frozen `±2.25 s` Top-3 window. Therefore Q7 is **`STRONG`**. No visual inspection was performed in this lane, so this is only the frozen anchor-rubric outcome; it is not a `VISUALLY_OBSERVED` claim.

## Historical comparison and interpretation

The A7 persistent-index baseline recorded Q7 at `00:03:40.550`, Top-1, and `STRONG`. The frozen result's row-49 timestamp (`132330/600 = 220.550000 s`) and rank-1 identity agree exactly with that historical timestamp/result position. The frozen score is recorded as `0.07290955`; the historical baseline did not provide a score for Q7, so no score comparison is asserted.

The lower-ranked candidates are not used to make an edit-boundary, frame-accuracy, visual-relevance, model-improvement, or generalization claim. Semantic retrieval timestamps remain candidate evidence only. No exact cut point is inferred from nominal 60 fps; no visual-review evidence is available in this lane.

## Checks and blockers

- Arithmetic check: `132330 / 600 = 220.55`; `abs(220.55 - 220.0) = 0.55`, satisfying `±2.25 s`.
- Result availability: observed from the frozen task packet; label is not `NOT_OBSERVED`.
- Historical consistency check: A7 records Q7 `00:03:40.550`, Top-1; this equals the frozen row-49 measured timestamp.
- No real-media re-execution, model loading, source opening, network access, or thumbnail inspection was performed by this lane.
- No edit-boundary claim, frame-accurate claim, or new semantic-model improvement claim.

## Verdict

`PASS_Q7_STRONG__HISTORICAL_TOP1_REPRODUCED__NO_EDIT_BOUNDARY_CLAIM`

Candidate head and memo commit are recorded after committing this file.
