# A10 — Frozen real-pilot query and rubric

## Identity and scope

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `A10-rubric-freeze`
- Base SHA: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- Effective executor: `gpt-5.6-luna` / `medium` (Luna Medium; verified by lane contract)
- Write mode: `CANDIDATE_WRITE`
- Exclusive path: this memo only
- Evidence boundary: this freeze was prepared from the task packet and historical
  authority only. No new real-pilot query results, thumbnails, or normalized result
  artifacts were inspected.

The frozen evaluation is an anchor-retrieval reproduction pilot. It does not measure
exact-boundary accuracy and does not establish general semantic quality or Gate
promotion.

## Exact query set

The following seven strings are frozen byte-for-byte and must be run unchanged:

1. `two young women taking a selfie inside a shopping mall`
2. `a line of ballet students standing in a dance studio`
3. `a group of dancers rehearsing together in front of mirrors`
4. `a male dance instructor leading a group dance rehearsal`
5. `three women taking a selfie outdoors in front of a historic castle and fountain`
6. `a large Gothic cathedral in a city square`
7. `a poster showing a male ballet dancer leaping through the air`

No query rewrite, prompt/template tuning, score-threshold tuning, post-hoc query
selection, or model change is permitted.

## Frozen rough anchors

These are approximate editorial observations, not exact boundaries or frame-accurate
cut points:

| Query | Rough anchor |
|---|---:|
| Q1 | ~3 s |
| Q2 | ~57 s |
| Q3 | ~134 s |
| Q4 | ~157 s |
| Q5 | ~174 s |
| Q6 | ~204 s |
| Q7 | ~220 s |

For each query, calculate distance from the anchor using the candidate's measured
integer source-native PTS and timebase. Do not substitute nominal FPS arithmetic or
semantic timestamps.

## Frozen per-query rubric

Apply labels in this order, using Top-3 and Top-5 membership from the frozen query
result:

| Label | Rule |
|---|---|
| `STRONG` | At least one Top-3 hit lies within ±2.25 s of the frozen rough anchor. |
| `USEFUL` | Otherwise, at least one Top-5 hit lies within ±4.5 s. |
| `WEAK` | Otherwise, at least one Top-5 hit lies within ±9.0 s. |
| `MISS` | No Top-5 hit lies within ±9.0 s. |
| `NOT_OBSERVED` | The query result is unavailable. |

`NOT_OBSERVED` is an availability/status condition, not an evidence class. It must
not be converted to a zero, miss, or other quality label. Anchor labels are
editorial-inference outcomes from the frozen rubric; they are not
`VISUALLY_OBSERVED` claims. A separate visual-review lane may add a visual relevance
note only when direct thumbnail inspection actually occurred.

Every non-`STRONG` result requires an explanation in the eventual report. The report
must preserve the raw result identity and measured PTS/timebase needed to reproduce
the label; no semantic timestamp may be promoted to an exact edit boundary.

## Pilot proceed signal

The rubric-level proceed signal is:

- at least 5 of 7 queries labeled `STRONG` or `USEFUL`; and
- no more than 1 query labeled `MISS`; and
- an explanation for every non-`STRONG` result.

This is a pilot proceed signal only. It is not a Gate promotion criterion. The
technical pilot disposition additionally depends on source immutability, exact
authorized-source use, repeatability, local-only/model identity controls, and
source-native refinement evidence; those outcomes remain `NOT_OBSERVED` in this
freeze memo.

## Freeze statement

The seven query strings, seven rough anchors, label thresholds, label precedence,
and proceed signal above are frozen before inspection of new query outputs. This
memo intentionally records no pilot result and makes no quality, runtime, visual,
refinement, network, or disposition claim.
