# Lane Q4 — frozen real-media query analysis (replacement B)

**Run:** `run-20260921-local-semantic-real-pilot`  
**Lane:** `Q4-analysis-b`  
**Base SHA:** `9758d681a70b12cfd751370481c1aeaf365c4a2e`  
**Effective model/reasoning:** `gpt-5.6-luna` / `medium` (Luna Medium)  
**Frozen query:** `a male dance instructor leading a group dance rehearsal`  
**Approximate anchor:** `157.0 s` (post-hoc evaluation anchor; not an edit boundary)

## Supplied result

The supplied result identifies Top-1 as row `36`, with source-native PTS
`97230/600 = 162.050000 s` and score `0.14332944`. The supplied Top-5 row
ordering is:

| Rank | Row ID |
|---:|---:|
| 1 | 36 |
| 2 | 35 |
| 3 | 22 |
| 4 | 20 |
| 5 | 31 |

The run packet explicitly assigns **MISS**, with a stated nearest-Top-5
delta of **57.05 s**. No edit-boundary claim is made.

## Arithmetic/evidence note

The supplied fields are internally inconsistent: `162.05 s - 157.0 s =
5.05 s`, not `57.05 s`. Because no PTS/timebase or timestamp was supplied for
rows 35, 22, 20, or 31, the stated nearest-Top-5 delta cannot be independently
recomputed from the packet. This memo therefore preserves the requested
classification (**MISS**) and the stated `57.05 s` diagnostic, while marking
the delta as **UNRESOLVED/INCONSISTENT** rather than converting the result to a
different label. The Top-1 timestamp itself is reported exactly as supplied.

## Historical comparison

The frozen historical corrected non-persistent baseline records Q4 at the same
Top-1 timestamp, `162.050 s`, but classifies it **USEFUL**, because the
anchor-nearest sampled candidate at approximately `157.6 s` was Top-2 (and also
appeared within Top-3). The persistent-index historical record likewise lists
Q4 Top-1 at `00:02:42.050` and the anchor-nearest expected frame at Top-2,
`+0.55 s`.

Thus, the current supplied Top-1 timestamp/score should not be presented as a
semantic-model improvement or as a confirmed regression without the complete
Top-5 PTS table and a resolution of the 5.05-versus-57.05 delta discrepancy.
The requested current label remains **MISS** under the supplied run packet;
historically, the same scene/query was recorded as **USEFUL** under the
anchor-nearest rubric.

## Evidence boundary

The `157.0 s` value is an approximate editorial anchor used only for post-hoc
ranking comparison. Semantic/model timestamps are candidate retrieval evidence,
not frame-accurate cuts or edit boundaries; no edit-boundary claim is made.

**Source records:** `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A7-historical-baseline.md`; `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`; `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`.
