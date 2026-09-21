# Lane Q1 — Frozen real-media query analysis

**Run:** `run-20260921-local-semantic-real-pilot`  
**Lane:** `Q1-analysis`  
**Base SHA:** `9758d681a70b12cfd751370481c1aeaf365c4a2e`  
**Effective model/reasoning:** `gpt-5.6-luna` / `medium` (Luna Medium)  
**Frozen query:** `two young women taking a selfie inside a shopping mall`  
**Approximate anchor:** `3.0 s` (post-hoc evaluation anchor, not an edit boundary)

## Frozen Top-5 interpretation

The supplied source-native timestamps use timebase `1/600`; seconds below are
`pts / 600`.

| Rank | Row ID | PTS / timebase | Time (s) | Score | Delta from 3.0 s |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | `2700/600` | 4.500000 | 0.07222034 | **+1.500000 s** |
| 2 | 0 | `0/600` | 0.000000 | 0.06015991 | -3.000000 s |
| 3 | 12 | `32410/600` | 54.016667 | 0.03167911 | +51.016667 s |
| 4 | 2 | `5400/600` | 9.000000 | -0.00160462 | +6.000000 s |
| 5 | 10 | `27010/600` | 45.016667 | -0.00539127 | +42.016667 s |

The nearest returned candidate to the 3.0 s anchor is rank **1**, at 4.5 s,
with an absolute delta of **1.5 s**. Therefore the best anchor-near rank is
**Top-1**. Top-1 time/score are **4.500000 s** (`2700/600`) and
**0.07222034**, respectively.

## Frozen-rubric label

**Label: STRONG.** Q1 is a Top-1 retrieval at the anchor-nearest sampled
candidate, matching the frozen historical Q1 rubric. This label describes
retrieval relevance/ranking only; it does not assert an exact frame, cut point,
or edit boundary.

## Historical comparison

The historical corrected non-persistent baseline records Q1 as **4.500 s,
Top-1, STRONG**, with score approximately **0.0722**. The current supplied
result is concordant in timestamp, rank, and score (`0.07222034`). The
persistent-index historical record likewise lists Q1 as `00:00:04.500`,
Top-1, score approximately `0.0722`. This single Q1 result does not support a
claim of semantic-model improvement or generalization beyond the preserved
seven-query experiment.

## Evidence boundary

The 3.0 s value is an approximate editorial anchor used only for post-hoc
ranking comparison. Semantic/model timestamps are candidate retrieval evidence,
not frame-accurate cuts or edit boundaries; no edit-boundary claim is made.

**Source records:** `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A7-historical-baseline.md`; `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`.
