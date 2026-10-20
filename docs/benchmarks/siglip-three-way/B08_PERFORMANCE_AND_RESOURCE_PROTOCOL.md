# Performance and Resource Measurement Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

## Purpose

Measure operational cost under a controlled envelope so retrieval-quality differences can be interpreted together with indexing time, query latency, memory, and storage.

Performance evidence is valid only for the exact recorded hardware/runtime/model identity.

## Common Runtime Envelope

All candidate measurements should use, as far as technically possible:

- the same physical machine;
- the same OS build;
- the same power mode;
- the same thermal environment;
- the same source corpus and sample plan;
- the same storage volume;
- the same Python/runtime stack unless a candidate strictly requires otherwise;
- the same benchmark harness version;
- no unrelated high-load jobs;
- the same relevant MPS environment policy, including explicit recording of `PYTORCH_ENABLE_MPS_FALLBACK`.

Record every unavoidable difference. If the project policy requires no silent fallback, an unexpectedly enabled `PYTORCH_ENABLE_MPS_FALLBACK=1` is a benchmark-environment mismatch and must be resolved or explicitly invalidate comparability; do not let it silently turn an MPS arm into mixed MPS/CPU execution.

## Equal-Envelope Gate

Cost-based selection is valid only when the arms were measured under one common envelope. The gate is evaluated **before** any cost branch, cost tier, or cost tie-break.

### Exact-equality field set

`ENVELOPE_EQUAL(a, b)` is true only if every field below is normalized and exactly equal between arms `a` and `b`:

- **hardware:** `machine_identifier`, `cpu`, `gpu_or_accelerator`, `memory_bytes`, `storage_volume_type`, `power_mode`;
- **runtime/stack:** `os_name`, `os_version_build`, `architecture`, `python_version`, `python_executable_identity`, `torch_version`, `transformers_version`, `numpy_version`, `pillow_version`, `ffmpeg_identity`, `ffprobe_identity`, `device`, `mps_built`, `mps_available`;
- **relevant environment:** variables such as `PYTORCH_ENABLE_MPS_FALLBACK`, recorded with the rule that **`UNSET`, empty string `""`, and `"0"` are three distinct values** and must not be normalized together;
- **input identity:** `frame_extraction_id`, `frame_extraction_manifest_digest`, per-frame canonical decoded bytes policy (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — NF1: frame digest bytes and canonical resolution cap), `sampling_policy_id`, `sample_plan_digest`;
- **protocol identity:** `benchmark_code_sha`, `harness_version`, `requested_top_k = 20`, `deterministic_tie_breaker`, `query_set_digest`, `runtime_receipt_digest`.

### Predicate and consequences

```text
ENVELOPE_EQUAL(a,b) =
    all normalized envelope fields equal
    AND runtime_receipt_digest(a) == runtime_receipt_digest(b)
```

- If `ENVELOPE_EQUAL` is false for any pair, the pair is recorded as `ENVELOPE_MISMATCH`.
- A mismatch is evaluated before any cost branch, cost tier, or cost tie-break.
- Under a mismatch, the operational-cost comparison for that pair is `NOT_COMPUTABLE`; no cost tier or tie-break may consume it.
- The quality comparison may still proceed under `B13` when it does not depend on cost; the outcome is inconclusive unless a non-cost rule independently selects.
- Strictness rule (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — V2): whether exact `machine_identifier`/OS-build equality is required, or an allowed pairing rule is permitted, is **not** decided here. Until the Owner decides, exact equality applies.

## Candidate Order

To reduce order/thermal bias, repeated performance runs use a rotating order.

For three repetitions, preferred order is:

1. V1 Base -> V2 Base -> V2 So400m
2. V2 Base -> V2 So400m -> V1 Base
3. V2 So400m -> V1 Base -> V2 Base

If more repetitions are used, continue a balanced rotation.

## Index-Build Measurement

### Primary method

Perform **three clean index builds per candidate** on the complete frozen benchmark corpus when this is operationally reasonable.

Each repetition must:

- begin with no reusable candidate index for that run;
- use the same frozen sample plan;
- write to a fresh isolated index root;
- record start/end monotonic time;
- record success/failure;
- record total rows and vector bytes;
- record any retries or exceptional events.

Report:

- each repetition;
- median wall time;
- minimum/maximum;
- rows per second;
- source-duration-to-index-time ratio.

### Cost-control fallback

If a first full benchmark-corpus build for any candidate exceeds **2 hours**, do not automatically spend six or more additional hours repeating every arm.

The `2 hours` trigger is PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence (B2).

Freeze and document one of these before further comparative timing:

- one canonical full-corpus build per candidate plus three repeats on the same standardized subset; or
- a separately approved larger timing budget.

The fallback choice must apply consistently to all candidates.

A subset timing result must never be presented as measured full-archive timing.

## Model Load / Cold Start

Measure model initialization in a fresh process.

Minimum:

- 5 fresh-process repetitions per candidate.

Record separately:

- process start to model/processor ready;
- first query start to first returned result when a cold end-to-end measure is needed.

Report median and range.

Do not mix model-load latency into warm-query latency.

## Warm Query Latency

Before comparative execution, freeze a **latency probe set of 10 representative benchmark queries** spanning language and difficulty where possible.

For each candidate:

1. load the model/index once;
2. execute 5 warm-up queries that are excluded from timing;
3. execute each latency-probe query 20 timed repetitions;
4. preserve deterministic result checking;
5. record per-call latency.

Report:

- median;
- p90;
- p95;
- min/max;
- query count and repetition count.

If future runtime cost makes this excessive, reduce the repetition count only before comparative timing begins and apply the same count to all arms.

## Cold Query Latency

Use a fixed subset of 5 latency-probe queries.

For each query/candidate:

- launch a fresh process;
- load runtime;
- issue one query;
- record end-to-end time to results.

Report cold end-to-end latency separately from pure model-load time.

## Memory

Where the target OS/tooling permits reproducible measurement, record:

- process resident memory before model load;
- post-load resident memory;
- peak resident memory during index build;
- peak resident memory during warm-query workload.

If GPU/MPS memory is available through a reliable tool/API, record it separately.

Do not combine process RAM and accelerator allocation into one ambiguous number.

The exact measurement command/API must be frozen in the run manifest.

## Persistent Storage

Record exact bytes for:

- model bundle;
- vector file(s);
- metadata database;
- thumbnails/derived cache if included in the candidate benchmark footprint;
- total isolated index directory.

Report raw vector bytes separately from total index footprint.

For float32 vectors, expected raw row width is:

- 768-D: 3072 bytes;
- 1152-D: 4608 bytes.

Use measured bytes, not only formula estimates.

## Stability

Record operational events including:

- load failure;
- out-of-memory event;
- MPS fallback/error;
- corrupted/incomplete index;
- retry;
- query exception;
- non-finite embedding;
- unexpected dimension mismatch.

A candidate with intermittent failures must not have failed runs silently discarded.

## Cache and Thermal Notes

Perfect cache control is usually impractical on a desktop OS.

Therefore:

- distinguish clean index builds from warm queries;
- rotate candidate order;
- record whether source files were likely OS-cached;
- record machine idle/cooldown procedure;
- avoid claiming “cold disk” unless it was actually controlled.

## Statistics

For repeated performance measures, emphasize:

- raw observations;
- median;
- p90/p95 for query latency;
- range or IQR;
- candidate ratios.

Do not overstate precision from a small number of build repetitions.

## Archive-Scale Interpretation

The benchmark measures the small frozen corpus.

Any extrapolation to the approximately 400-hour archive must be labeled `EDITORIAL_INFERENCE` or planning inference, not `MEASURED`.

Full-archive performance remains `NOT_OBSERVED` until separately authorized and measured.

## Freeze Receipt

Before performance comparison, record:

```text
hardware_identity:
os_build:
power_mode:
runtime_receipt:
mps_environment:
PYTORCH_ENABLE_MPS_FALLBACK:
envelope_predicate_version:
envelope_status:
envelope_mismatches:
runtime_receipt_digests:
index_build_repetitions:
latency_probe_query_ids:
warmup_count:
timed_repetitions_per_query:
cold_query_ids:
model_load_repetitions:
memory_measurement_method:
storage_measurement_method:
candidate_order_schedule:
cooldown_policy:
determinism_rerun_count:
```
