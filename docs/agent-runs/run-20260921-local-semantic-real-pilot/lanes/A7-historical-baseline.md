# Lane A7 — Historical baseline freeze

**Run:** `run-20260921-local-semantic-real-pilot`  
**Lane:** `A7-historical-baseline`  
**Base SHA:** `c74a5206bb234b4168a4058d081a7d7bc6d827cf`  
**Effective model/reasoning:** `gpt-5.6-luna` / `medium` (Luna Medium)  
**Scope:** extractive freeze from preserved experiment reports; no reinterpretation.

## Frozen seven-query set and rough anchors

The real-video runs used these exact English queries without post-hoc rewriting:

| ID | Exact query | Human-observed rough anchor |
|---|---|---:|
| Q1 | `two young women taking a selfie inside a shopping mall` | `00:03` |
| Q2 | `a line of ballet students standing in a dance studio` | `00:57` |
| Q3 | `a group of dancers rehearsing together in front of mirrors` | `02:14` |
| Q4 | `a male dance instructor leading a group dance rehearsal` | `02:37` |
| Q5 | `three women taking a selfie outdoors in front of a historic castle and fountain` | `02:54` |
| Q6 | `a large Gothic cathedral in a city square` | `03:24` |
| Q7 | `a poster showing a male ballet dancer leaping through the air` | `03:40` |

The anchors are approximate editorial observations, not measured edit boundaries, and were used only for post-hoc evaluation (never as retrieval inputs). Source-native selected timestamps use timebase `1/600`.

## Prior corrected non-persistent baseline

The final optimized single-video run retained the same seven queries, approximately 4.5 s sampling, Top-K, corrected `padding="max_length"`, Apple MPS, batch size 8, one-pass PTS-bound extraction, and no query/model/source changes.

| ID | Rough anchor | Top-1 timestamp | Best expected rank | Classification |
|---|---:|---:|---|---|
| Q1 | 3 s | `4.500 s` | Top-1 | STRONG |
| Q2 | 57 s | `58.517 s` | Top-1 | STRONG |
| Q3 | 134 s | `139.550 s` | Top-2 (`135.1 s` also in Top-3) | USEFUL |
| Q4 | 157 s | `162.050 s` | Top-2 (`157.6 s` also in Top-3) | USEFUL |
| Q5 | 174 s | `175.550 s` | Top-1 | STRONG |
| Q6 | 204 s | `202.550 s` | Top-1 | STRONG |
| Q7 | 220 s | `220.550 s` | Top-1 | STRONG |

Aggregate classification was **5 STRONG / 2 USEFUL / 0 WEAK / 0 MISS**. The earlier uncorrected run was recorded as `0/0/0/7`; the controlled seven-anchor diagnostic changed from 1/7 expected Top-1 to 7/7 after the verified one-line text-padding fix. Device choice did not alter ranking semantics.

Final optimized-run timing (for historical context): total wall `44.839 s`, source duration `265.333 s`, RTF `0.169`; metadata probe `0.022 s`, sample extraction/decode `35.878 s`, model cold load `1.903 s`, MPS image embedding `6.359 s`, text embedding `0.029 s`, ranking/reporting `0.016 s`. The preceding unoptimized timing was total wall `313 s` (RTF `1.18`), including `271.612 s` frame enumeration.

## Persistent-index real-media baseline

The authorized source was one read-only real video at:

`/Users/yusuf/Movies/kolaj-1-uzun-persistent-index-smoke-20260915-bced5d2`

Frozen index facts: 59 selected/committed samples, 768-dimensional float32 vectors, 181,248 vector bytes, 59 thumbnails present, sampling interval 4.5 s, source-native timebase `1/600`, generation ID `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508`, semantic-space ID `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`, and fresh persistent index wall time **51.30 s**.

Observed seven-query process times were **3.07 s**, **2.58 s**, and **2.57 s**. An unchanged-source re-index returned `SKIPPED_UNCHANGED` in **2.74 s**.

Persistent-query result examples/ranks recorded in the reconciliation were:

| ID | Persisted result / expected-anchor rank |
|---|---|
| Q1 | `00:00:04.500`, Top-1, score ~`0.0722` |
| Q2 | `00:00:58.517`, Top-1, score ~`0.1596` |
| Q3 | Top-1 `00:02:19.550`; anchor-nearest expected frame Top-2, `+1.05 s` |
| Q4 | Top-1 `00:02:42.050`; anchor-nearest expected frame Top-2, `+0.55 s` |
| Q5 | Top-1 `00:02:55.550`; wider castle view beats closer group-selfie frame at rank 2 on a narrow margin |
| Q6 | `00:03:22.550`, Top-1 |
| Q7 | `00:03:40.550`, Top-1 |

The terminal persistent rubric reported 7 STRONG / 0 USEFUL / 0 WEAK / 0 MISS, but the report explicitly says this **must not be interpreted as a new semantic-model improvement** over the earlier 5 STRONG + 2 USEFUL result: Q3 and Q4 still placed the anchor-nearest sampled frame at rank 2; only the scene-oriented rubric counted the same appropriate scene a few seconds later as Top-1. Model, queries, scoring, and sampling were unchanged.

Equivalent seven-query invocations were reported byte-identical for 35/35 Top-5 hits (row ID, source SHA, measured PTS, timebase, timestamp, thumbnail identity; zero score delta for the same invocation shape). Query-time FFmpeg/ffprobe calls and source-media opens were 0; image re-embedding was structurally absent from the query surface.

## Caveats preserved verbatim in substance

- This is one real video and seven intentionally interpretable queries, not a held-out query set, multi-video recall study, false-positive corpus, archive-scale validation, or production benchmark.
- Semantic/model timestamps are candidate retrieval evidence only, not exact edit boundaries or frame-accurate cuts. No exact frame location was inferred from nominal 60 fps.
- The historical timing and runtime/performance claims are evidence-record claims from the preserved reports; the reconciliation states they were not independently re-executed during that reconciliation.
- The persistent index and implementation remain experimental and unmerged; no Gate promotion, archive-wide execution, provider/cloud inference, ANN/vector-database decision, or production-architecture approval follows from these records.
- Absolute cosine scores were modest; the reports state ranking quality, rather than a fixed absolute threshold, carried retrieval.
- The initial model/runtime-missing preflight was a false negative caused by repository-local-only discovery; the actual frozen runtime/model was under `~/.codex`.

## Source records

- `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md` (fixed queries/anchors, corrected baseline ranks and timings).
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md` (generation/space IDs, 51.30 s indexing, persistent query timings/results and qualifications).
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md` (context for later optimization; not used to reinterpret the historical quality baseline).
