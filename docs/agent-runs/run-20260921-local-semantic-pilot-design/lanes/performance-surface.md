# Lane I — Performance/resource surface

**Run/lane:** `run-20260921-local-semantic-pilot-design/performance-surface`  
**Mode:** `REVIEW_ONLY` (no product-code changes)  
**Base:** `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`  
**Effective model:** `gpt-5.6-luna / medium`

## Finding

The pilot should emit a compact, stage-decomposed diagnostic report for each
index and query invocation. It should measure cold model loading, source
decode/sample extraction, image embedding, text embedding, exact search, and
total wall time/RTF. Memory should be sampled opportunistically (RSS and, when
the runtime exposes them, mapped/resident vector bytes and MPS allocation); a
missing memory probe is `NOT_OBSERVED`, not zero. This is a local diagnostic
receipt, not an SLA, scheduler, benchmark service, or Gate-2 capacity test.

## Current fresh inventory (read-only)

The historically recorded assets were freshly checked in this lane on
2026-09-21:

* Model root exists:
  `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
* `model.safetensors` exists and hashes to
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, exactly
  the recorded digest.
* Historical runtime exists at
  `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`.
  Its read-only probe reported Python 3.14.7, Torch 2.14.0, Transformers 5.17.0,
  Pillow 12.3.0, NumPy 2.5.3, `mps_built=True`, and `mps_available=True`.

These observations establish asset/runtime availability only. They do not
authorize a real-media run or establish current inference timings.

## Historical evidence and implications

The strongest historical decomposition is in
`docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`:

* Before PTS optimization, 313 s total / RTF 1.18 was dominated by full-frame
  ffprobe enumeration (271.612 s). This path is not the pilot target.
* The optimized one-pass source-native extraction measured 35.878 s, model
  cold load 1.903 s, MPS image embedding 6.359 s, text embedding 0.029 s,
  metadata probe 0.022 s, and ranking/reporting 0.016 s; total was 44.839 s for
  265.333 s source duration (RTF 0.169).
* Controlled microbenchmarks recorded CPU serial image embedding at 19.12
  images/s, CPU batched at 24.39 images/s, and MPS batch-8 at 79.73 images/s.
  These are historical diagnostics, not thresholds or current guarantees.

The persistent-index reconciliation
`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`
adds the relevant separation:

* One authorized source indexed persistently in 51.30 s; repeat seven-query
  fresh processes took 2.57–3.07 s without source decode or image re-embedding.
* In the synthetic 320,000-row shape, exact vector scoring plus realistic Top-5
  selection was 41.99 ms median, while the full metadata+search path was
  3,043.62 ms median and metadata load alone 2,117.58 ms median.
* The same synthetic shape observed ~937.5 MiB mapped vectors, ~1,221 MB RSS
  after a full vector pass, and ~3.51 GiB peak process RSS; no swap growth was
  observed on the ~24 GiB Apple Silicon machine. `mapped != resident`, and
  these are not universal limits.

The report explicitly identifies metadata/result materialization as the first
optimization target and does not justify ANN/vector-database infrastructure.

## Proposed diagnostic contract

Each operation writes one JSON report (or an equivalent receipt section) with
stable stage names and explicit provenance. Required common fields:

```text
schema_version
run_id, attempt_id
operation: index | query
source_identity (index only; SHA and duration when authorized)
generation_id, semantic_space_id
model_identity, model_revision, weights_sha256, processor_digest
preprocessing_contract, device, runtime/package versions
started_at, finished_at, wall_seconds
status, evidence_state, authorization_scope
```

Use monotonic timers for durations. A process-level wall clock is useful for
human logs but must not be subtracted to obtain elapsed durations. Every stage
records `seconds`, `status`, and optional `notes`; omitted/unavailable values
are `NOT_OBSERVED`.

Index stages (in order):

1. `model_cold_load`: from session-load entry to ready-for-inference. The
   report must distinguish a fresh process from a warm session; do not call a
   model-cache hit “cold”.
2. `metadata_probe`: cheap stream metadata read, including source-native
   timebase and duration.
3. `decode_sample`: one-pass decode/select and image materialization. Count
   selected samples and record source duration, sampled duration, and sample
   count. PTS remains the media contract, not a performance surrogate.
4. `image_embedding`: include processor + model inference + synchronization;
   record image count, batch size, device, embedding dimension, and rows/s.
5. `index_persist`: vector write, metadata/thumbnail persistence, commit, and
   generation finalization; record rows, vector bytes, and index bytes.
6. `index_total`: process wall time from command entry through final commit.

Query stages (fresh-process and optional same-session forms are separately
labelled):

1. `model_cold_load` or `model_warm_ready`;
2. `text_embedding`: query count, batch shape, device, and texts/s;
3. `index_open_metadata`: index validation/open and metadata materialization
   time (must not be conflated with exact vector arithmetic);
4. `exact_search`: vector scoring, Top-K selection, and row IDs selected;
5. `result_materialization`: Top-K metadata join and `SearchHit` construction;
6. `query_total`: process wall time and per-query/per-batch summary.

Do not report a single “search latency” without identifying whether it means
`exact_search`, metadata/result materialization, or the full fresh-process
query. Preserve both median and p95 only when repeated runs are intentionally
collected; otherwise report one observation and label it diagnostic.

## Total RTF and resource measurements

For indexing, define `rtf = total_wall_seconds / authorized_source_duration_seconds`.
If duration is unavailable or zero, emit `rtf: NOT_OBSERVED`; never infer it
from nominal FPS or sample count. Report both total RTF and an optional
`rtf_excluding_model_load` only when the model-load boundary is measured in the
same invocation. Query operations have no meaningful source-duration RTF;
report query wall time and throughput instead.

Resource sampling should be bounded and local:

* Capture process RSS at session-ready, after image embedding, after index open,
  after full vector pass (if naturally reached), and at operation end. Include
  units and the probe method.
* For mmap-backed vectors, record mapped bytes from file size and resident/RSS
  observations separately. Never describe mapped bytes as resident memory.
* If Torch exposes MPS allocated/reserved counters, record them with Torch
  version and device; otherwise `mps_memory: NOT_OBSERVED`. Do not add a custom
  allocator, daemon, telemetry collector, concurrency harness, or resource
  budget enforcement.
* A lightweight child/process resource probe is acceptable for a CLI, but it
  must not change the local-only execution boundary or require a service.

## Minimal evidence matrix (diagnostic, not Gate-1 selection)

The pilot report should include one synthetic/stubbed run for deterministic
stage wiring and, only after explicit current authorization, a developer-local
real-media run. For each authorized real run, preserve model-space identity,
source SHA, run/attempt identity, device, batch size, sample count, and all
stage durations. Compare only like-for-like configurations (especially batch
shape and device).

Recommended small matrix:

* one fresh-process index invocation;
* one repeat/unchanged index invocation, if applicable;
* one fresh-process batch of fixed text queries;
* one same-session query batch if the CLI supports it;
* one synthetic index/query fixture with no model assets, proving report shape
  and fail-closed behavior.

The report may show historical reference rows (44.839 s / RTF 0.169 and
2.57–3.07 s persistent seven-query latency), but must label them `HISTORICAL`,
not re-measured. Do not set pass/fail thresholds from these numbers. Useful
pilot evidence is stage attribution, repeatability, absence of query-time
decode/image re-embedding, and a transparent quality report; it is not model
winner selection or a production latency claim.

## Explicit non-goals and authorization boundary

This surface does not introduce ANN/FAISS/vector DB, distributed workers,
durable scheduling, queueing, parallel archive indexing, hardware-decoder
experiments, service telemetry, or Gate-2 capacity/SLA machinery. It does not
authorize protected/archive media. Synthetic fixtures may exercise report
schemas and stub timings. A real developer-local run requires a separate,
explicit current authorization naming the source/input scope; absent that,
execution stops after synthetic verification and records `REAL_MEDIA_NOT_AUTHORIZED`.

## Acceptance conditions for the future implementation

* Every required stage is either measured or explicitly `NOT_OBSERVED`.
* Index and query reports distinguish model load, decode, embedding, search,
  materialization, and total wall time.
* RTF is calculated only from measured authorized source duration.
* CPU/MPS/resource values carry units, probe identity, and no false universal
  guarantee.
* Fresh versus warm process and query batch shape are visible.
* No stage performs network access, model download, provider fallback, or
  unapproved media access; missing/incompatible assets fail closed.
* Reports bind all measurements to generation/model-space identity and remain
  compact local artifacts suitable for owner review.

## Source references checked

* `docs/INDEX.md`
* `docs/agent-runs/run-20260921-local-semantic-pilot-design/TASK_PACKET.md`
* `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`
* `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`
* historical source at
  `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`:
  `experiments/persistent_local_index/embedding.py` and `cli.py`

No product code, model assets, media, network, installation, or provider was
accessed or changed. Only this lane memo is assigned for writing.
