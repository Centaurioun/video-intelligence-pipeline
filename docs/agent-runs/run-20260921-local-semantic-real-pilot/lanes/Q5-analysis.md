# Q5 analysis — frozen real-pilot retrieval result

## Identity and preflight

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `Q5-analysis`
- Task: evaluate the frozen Q5 result against the frozen anchor rubric and the A7 historical baseline.
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- Write mode: `REVIEW_ONLY`
- Allowed write path: `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/Q5-analysis.md`

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-real-pilot-lanes/Q5-analysis
branch=agent/run-20260921-local-semantic-real-pilot/Q5-analysis
base_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
head_sha=9758d681a70b12cfd751370481c1aeaf365c4a2e
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/Q5-analysis.md
```

## Frozen inputs

- Exact query: `three women taking a selfie outdoors in front of a historic castle and fountain`
- Rough editorial anchor: `174.0 s`
- Source-native timebase: `1/600`
- Evaluation rule: `STRONG` when any Top-3 hit is within ±2.25 s of the anchor; otherwise apply the frozen `USEFUL`/`WEAK`/`MISS` precedence.
- This is an anchor-retrieval evaluation. It makes no edit-boundary or frame-accurate-cut claim.

## Result and distance calculation

The supplied Top-5 results are preserved by rank, PTS, timebase, measured seconds, and score:

| Rank | PTS / timebase | Measured timestamp | Distance from 174.0 s | Score | Frozen membership |
|---:|---:|---:|---:|---:|---|
| 1 | `105330/600` | `175.550 s` | `1.550 s` | `0.04028185` | Top-3; within ±2.25 s |
| 2 | `102630/600` | `171.050 s` | `2.950 s` | `0.02810945` | Top-3; outside ±2.25 s, within ±4.5 s |
| 3 | `110730/600` | `184.550 s` | `10.550 s` | `0.02536987` | Top-3; outside ±9.0 s |
| 4 | `124230/600` | `207.050 s` | `33.050 s` | `0.02261636` | Top-5; outside ±9.0 s |
| 5 | `129630/600` | `216.050 s` | `42.050 s` | `0.00490567` | Top-5; outside ±9.0 s |

Calculation uses `abs(PTS / 600 - 174.0)`; no nominal-FPS conversion or semantic-timestamp substitution was used.

## Frozen-rubric classification

**Q5 = `STRONG`.** Rank 1 is a Top-3 hit at `175.550 s`, only `1.550 s` from the `174.0 s` anchor, satisfying the ±2.25 s STRONG threshold. The rank-2 hit is also close (`2.950 s`) but is not needed for the STRONG classification. No visual inspection was performed in this lane, so this memo makes no visual-relevance assertion.

## Historical A7 comparison

The A7 historical baseline records Q5 Top-1 at `175.550 s`, rank `Top-1`, classification `STRONG`, against the same rough anchor (`174 s`). The supplied result therefore reproduces the historical Q5 Top-1 timestamp and rubric label exactly. This is consistency with the historical baseline, not evidence of a semantic-model improvement. The historical persistent-index note also cautions that a wider castle view could outrank a closer group-selfie frame; that scene-level interpretation is retained as historical context only and is not independently asserted here without thumbnail inspection.

## Evidence boundary and disposition

- Evidence class of the rubric label: `EDITORIAL_INFERENCE` (derived from measured candidate PTS and the frozen anchor rule).
- Candidate timestamps remain retrieval evidence, not exact edit boundaries or frame-accurate cuts.
- No source media, index, model, or canonical implementation files were changed.
- No provider/cloud request, archive-scale claim, or production-quality claim follows from this single query result.

## Checks

- Verified starting branch/worktree/base tuple above.
- Recomputed all five absolute anchor distances from the supplied integer PTS and `1/600` timebase.
- Confirmed Q5 historical comparison against `A7-historical-baseline.md` and the preserved experiment/reconciliation records.

## Verdict

`PASS_Q5_STRONG__HISTORICAL_TOP1_REPRODUCED__NO_EDIT_BOUNDARY_CLAIM`

