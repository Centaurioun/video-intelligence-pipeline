# Lane Q2 — frozen real-pilot query analysis

## Identity and preflight

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `Q2-analysis`
- Task: evaluate the frozen query `a line of ballet students standing in a dance studio` against anchor `57.0 s`, using the frozen A10 rubric and the A7 historical baseline.
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- Write mode: `REVIEW_ONLY` (this memo only)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-real-pilot-lanes/Q2-analysis
branch=agent/run-20260921-local-semantic-real-pilot/Q2-analysis
base_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
head_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/Q2-analysis.md
```

## Evidence inspected

- `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A10-rubric-freeze.md` — frozen query, anchor, distance calculation, and label precedence.
- `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A7-historical-baseline.md` — historical persistent-index Q2 result and baseline classification.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md` — preserved historical Q2 result context.
- Frozen Q2 Top-5 supplied in the lane task packet: `(1,13,35110/600,0.15959513),(2,18,48620/600,0.15234974),(3,14,37810/600,0.15101351),(4,31,83730/600,0.13515894),(5,29,78330/600,0.13404834)`.

## Frozen result analysis

The source-native timebase is `1/600`; distances below use measured PTS divided by 600, not nominal FPS arithmetic.

| Rank | Candidate | Time (s) | Distance from 57.0 s | Score |
|---:|---|---:|---:|---:|
| 1 | row 13 | 58.516667 | +1.516667 s | 0.15959513 |
| 2 | row 18 | 81.033333 | +24.033333 s | 0.15234974 |
| 3 | row 14 | 63.016667 | +6.016667 s | 0.15101351 |
| 4 | row 31 | 139.550000 | +82.550000 s | 0.13515894 |
| 5 | row 29 | 130.550000 | +73.550000 s | 0.13404834 |

Rank 1 is within the frozen `±2.25 s` Top-3 window. Therefore Q2 is **`STRONG`**. No visual inspection was performed in this lane, so this is only the frozen anchor-rubric outcome; it is not a `VISUALLY_OBSERVED` claim.

## Historical comparison and interpretation

The A7 persistent-index baseline recorded Q2 at `00:00:58.517`, Top-1, score approximately `0.1596`, and `STRONG`. The frozen result's row-13 timestamp (`35110/600 = 58.516667 s`) and score (`0.15959513`) agree with that baseline to the reported precision. The rank-1 identity and source-native time are therefore consistent with the historical Q2 result.

The remaining Top-5 ordering is not used to make an edit-boundary, frame-accuracy, visual-relevance, model-improvement, or generalization claim. Semantic retrieval timestamps remain candidate evidence only. No exact cut point is inferred from the nominal 60 fps; no visual-review evidence is available in this lane.

## Checks and blockers

- Arithmetic check: `35110 / 600 = 58.5166666667`; `abs(58.5166666667 - 57.0) = 1.5166666667`, satisfying `±2.25 s`.
- Result availability: observed from the frozen task packet; label is not `NOT_OBSERVED`.
- No real-media re-execution, model loading, source opening, network access, or thumbnail inspection was performed by this lane.
- No edit-boundary claim, frame-accurate claim, or new semantic-model improvement claim.

## Verdict

`PASS_Q2_STRONG__HISTORICAL_TOP1_REPRODUCED__NO_EDIT_BOUNDARY_CLAIM`

Candidate head and memo commit are recorded after committing this file.
