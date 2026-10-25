# G2.1.3 — Representative Workload Observation Input Template

**Status:** PROPOSED_NOT_ADOPTED (owner-fillable observation input; no field is measured yet)
**Baseline:** `eaa90f3b984bae84f97f0cb229521378b24b7717`
**Scope:** measurement-readiness input for G2.1.3 / G2.2.2 prerequisites
**Not a promotion:** completing this form does not promote G2.1.3/G2.2.2, adopt a data format, or change `schemas/gate2/measurement.json`.

This is a **proposal** for how an owner would record one real observation run — explicitly *not* an adopted schema, a measurement runner, or evidence. Machine-readable mirror with identical field ids and order: `observation-input-template.yaml` (same directory).

**Field provenance.** Structure per `docs/agent-runs/2026-10-25-four-gate-first-wave/gate2-readiness.md:29`; record shape (`metric_id`, `unit`, `value`, `evidence_class`, `derivation`, or `status=NOT_OBSERVED` + `reason`) per `schemas/gate2/measurement.json:22-46`; typed-record rules per `src/gate2/measure.py:60-89`; measurement primitives and caveats per `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:56-67`; fault/capability labels per `src/gate2/faults.py:10-38`; C1–C7 / BR-1…BR-9 per `src/gate2/decision.py:24-43`.

## Fill rules

1. **Blank ≠ zero; leave blank + reason.** An empty field means *not observed*. Never enter `0`, `false`, or an example to look complete. In YAML an unmeasured leaf stays `null` with an inline `# NOT_OBSERVED: <reason>` comment.
2. **Units are mandatory.** No numeric value is admissible without its unit (s, ms, bytes, items, count). Unit-less numbers are ambiguous and are not measurements.
3. **One sample cannot claim a distribution.** `p50/p90/p95/p99` require a stated `sample_size`; a single sample may record only the single value, never a quantile claim.
4. **Cold and warm are never averaged.** Record them separately in `start_state`; each cold/warm claim needs its own `*_measurement_ref`.
5. **State the quantile convention.** `latency_quantile_convention` is a required string (nearest-rank, linear interpolation, `statistics.quantiles` method, …); an unstated p95 is not reproducible.
6. **Never relabel agent-orchestration quotas as operator concurrency.** `max_concurrent_operators`, `operator_count` and sessions-per-day mean *human* operators. Agent/worker slots, leases, or queue parallelism belong to `resource_policy.max_concurrent`.
7. **No protected/archive paths, no personal data.** `operator_or_owner` is a role string only (e.g. `OWNER`, `MEASUREMENT_OPERATOR`). Do not record archive locations, source media paths, names, or any person identifier.
8. **Every value carries a derivation and evidence class.** A number without how-it-was-derived and one of `MEASURED|MATCHED|VISUALLY_OBSERVED|AUDIO_OBSERVED|EDITORIAL_INFERENCE` is inadmissible. `NOT_OBSERVED` is a status, never an evidence class.
9. **State the RSS/time method.** Record whether peak RSS was process-self or isolated-child and which clock produced wall time (`getrusage(RUSAGE_CHILDREN).ru_maxrss` is bytes on macOS and is a max over all reaped children; `perf_counter()` for monotonic time — host-prereq lane §4).

## A. `run` block

Provenance: `gate2-readiness.md:29`; record shape `schemas/gate2/measurement.json:22-46`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `run_id`, `attempt_id` | text identity | n/a | blank + reason |
| `scope` | enum `SYNTHETIC` \| `AUTHORIZED_LOCAL_REAL` | n/a | blank, never a default |
| `evidence_class` | enum `MEASURED` \| `MATCHED` \| `VISUALLY_OBSERVED` \| `AUDIO_OBSERVED` \| `EDITORIAL_INFERENCE` | n/a | blank until an assertion exists |
| `source_set_digest`, `workload_config_digest`, `model_space_id` | sha256 64-hex; 64-hex; text identity | n/a | blank + reason if not frozen |
| `started_at_utc`, `finished_at_utc` | ISO-8601 UTC | instant | blank if no run |
| `policy_authority_ref` | path under `docs/authorizations/` — **reference only, never created here** | n/a | blank if no grant cited |
| `resource_policy.resource_class`, `resource_policy.max_concurrent` | enum `HEAVY_CPU` \| `FFMPEG_HEAVY` \| `MODEL_MPS` \| `MIXED_HEAVY` \| `LIGHTWEIGHT_CPU_TEST` \| `ENV_ADMIN`; int | n/a; leases | blank if no lease taken |
| `operator_or_owner` | role string only (no personal data) | n/a | blank if no operator recorded |

## B. `host` block

Provenance: `gate2-readiness.md:21`; primitives `host-and-real-v1-prerequisites.md:58-67`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `host_id_label` | text label (no hostname/username) | n/a | blank + reason |
| `cpu_model`, `physical_cores`, `logical_cores` | text; int; int | n/a; count | blank if not read from the host |
| `memory_bytes`, `free_bytes_at_start` | int (`os.statvfs` for free) | bytes | blank if not sampled |
| `os_name_version`, `filesystem`, `storage_device` | text | n/a | blank if not read |
| `measurement_primitive_notes` | text (how RSS and monotonic time are obtained) | n/a | blank if no method stated |
| `thermal_power_state` | text | n/a | often `NOT_OBSERVED` — no stdlib telemetry |

## C. `inventory` profile (W1)

Provenance: `gate2-readiness.md:19-20` — counts/minutes/bytes/codec mix must be measured, not guessed.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `source_count_total` | int | count | blank + reason; never a guess |
| `source_count_by_container`, `source_count_by_codec` | map text→int | count | blank map + reason |
| `total_apparent_bytes`, `total_allocated_bytes` | int (`st_size`; `st_blocks*512`) | bytes | blank; keep APFS divergence |
| `total_duration_seconds` | number | s | blank + reason |
| `duration_stats.sample_size`, `duration_stats.p50_s`, `duration_stats.p90_s`, `duration_stats.p99_s`, `duration_stats.max_s` | int; numbers | count; s | blank; sample_size required for quantiles |
| `resolution_mix`, `frame_rate_mix` | map text→count | count | blank map + reason |
| `variable_frame_rate_count`, `audio_stream_presence` | int; text/bool | count; n/a | blank; VFR prevalence measured, not guessed |
| `camera_or_device_sources`, `proxy_present` | text; bool | n/a | blank until observed |
| `dedupe_group_count` | int | count | blank + reason |
| `storage_tiering_notes` | text | n/a | blank if nothing observed |
| `operator_count`, `operator_sessions_per_day`, `max_concurrent_operators` | int | count; count/day; count | blank; **human** operators only (rule 6) |
| `operator_workflow_steps` | list of `{step_id, description, typical_duration_s}` | n/a; s | empty list + reason |

## D. `indexing` profile (W2)

Provenance: `host-and-real-v1-prerequisites.md:86-92`; record shape `schemas/gate2/measurement.json`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `items_per_run`, `batch_size` | int | count | blank + reason |
| `index_build_mode` | enum `COLD` \| `WARM` \| `UNKNOWN` | n/a | blank until observed; `UNKNOWN` is not a measurement |
| `wall_time_seconds`, `items_per_minute` | number (`perf_counter`); number | s; items/min | blank; items/min only from measured wall time |
| `cpu_user_seconds`, `cpu_system_seconds` | number (`ru_utime`/`ru_stime`) | s | blank; ~0.01 s clock-tick floor |
| `peak_rss_bytes` | int; state self-vs-child method in notes | bytes | blank + reason |
| `index_bytes_apparent`, `index_bytes_allocated`, `vector_bytes` | int | bytes | blank; record apparent and allocated separately |
| `failure_count_by_reason`, `retry_count` | map text→int; int | count | blank/empty + reason |

## E. `retrieval` profile (W3)

Provenance: `gate2-readiness.md:29` (p50/p95 planned); quantile caveat `host-and-real-v1-prerequisites.md:64`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `query_set_id`, `query_set_digest` | text; sha256 | n/a | blank if no query set frozen |
| `query_count`, `top_k` | int | count | blank + reason |
| `search_mode` | enum `EXACT` \| `ANN` \| `UNKNOWN` | n/a | blank until observed |
| `latency_ms_stats.sample_size`, `latency_ms_stats.p50_ms`, `latency_ms_stats.p95_ms`, `latency_ms_stats.p99_ms` | int; numbers | count; ms | blank; sample_size required |
| `latency_quantile_convention` | string (required, must be stated) | n/a | blank ⇒ no quantile claim admissible |
| `result_digest`, `zero_result_count`, `concurrent_query_count` | sha256; int; int | n/a; count | blank + reason |

## F. `interruption_resume` profile (W4)

Provenance: classes/mode `src/gate2/faults.py:16-29`; schedule `evidence/run-v2/preregistration.json`; C3/C5 `src/gate2/decision.py:24-31`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `interruption_mode`, `interruption_position` | enum, e.g. `after_side_effect_before_completion`; text/index | n/a | blank until injected |
| `journal_format_id`, `recovery_wall_time_seconds` | text; number | n/a; s | blank + reason |
| `recovered_stage_count`, `recovered_job_count` | int | count | blank + reason |
| `idempotent_replay_count`, `duplicate_write_count` | int | count | blank + reason |
| `repair_count`, `integrity_mismatch_count` | int | count | blank + reason |
| `post_recovery_result_digest` | sha256 | n/a | blank + reason |

## G. `start_state` profile (W5/W6)

Provenance: cold/warm never averaged — `host-and-real-v1-prerequisites.md:66`; `gate2-readiness.md:23`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `cold_start_definition`, `warm_start_definition` | text (written before measuring) | n/a | blank ⇒ cold/warm claims inadmissible |
| `os_cache_state`, `process_state` | enum `DROPPED` \| `WARM` \| `UNKNOWN`; enum `FRESH` \| `WARM` | n/a | blank until observed |
| `index_present_before_run` | bool | n/a | blank until observed |
| `cold_measurement_ref`, `warm_measurement_ref` | text refs (never averaged together) | n/a | blank + reason |

## H. `storage_growth` profile (W7)

Provenance: apparent vs allocated bytes `host-and-real-v1-prerequisites.md:61`; capacity class C1 `src/gate2/decision.py:25`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `payload_bytes_written`, `journal_bytes` | int | bytes | blank + reason |
| `index_growth_bytes_apparent`, `index_growth_bytes_allocated` | int | bytes | blank; keep both |
| `growth_per_item_bytes`, `growth_per_hour_bytes` | number | bytes/item; bytes/h | blank unless derived from measured values |
| `free_bytes_before`, `free_bytes_after` | int (`statvfs`) | bytes | blank if not sampled at boundaries |

## I. `cpu_mps_memory` profile (W8)

Provenance: `gate2-readiness.md:21,24-25` (MPS capacity and peak RSS `NOT_OBSERVED`); RSS caveat `host-and-real-v1-prerequisites.md:59,67`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `cpu_seconds_per_item` | number | s/item | blank unless derived from measured values |
| `peak_rss_bytes`, `model_resident_bytes` | int | bytes | blank; note self-vs-child method |
| `mps_device_memory_bytes` | int | bytes | often `NOT_OBSERVED` — no stdlib primitive |
| `measured_on` | enum `CPU` \| `MPS` \| `CPU_AND_MPS` | n/a | blank until measured |

## J. `cache_behavior` profile (W9)

Provenance: no cache mandate without measured deficit — `gate2-readiness.md:26`; dispositions `src/gate2/decision.py:34-43`.

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `repeated_work_share`, `identical_idempotency_key_count` | number; int | ratio; count | blank + reason |
| `repeated_work_seconds` | number | s | blank + reason |
| `cache_layer_present` | bool (expected `false` at this baseline) | n/a | blank until observed |
| `measured_deficit_ref` | text ref; **must stay empty unless a preregistered bound was exceeded** | n/a | blank by default |

## K. `failure_classification`

Provenance: `src/gate2/faults.py:10-38` (classes a–m; `HARNESSED`/`NOT_YET_HARNESSED`/`UNREACHABLE`); `src/gate2/decision.py:24-43` (C1–C7, BR-1…BR-9).

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `fault_classes_attempted` | list of `a`–`m` | n/a | empty + reason if none attempted |
| `harnessed_capability`, `detection_observed` | per class a–m: `HARNESSED` \| `NOT_YET_HARNESSED` \| `UNREACHABLE`; bool | n/a | blank maps + reason; never copy expectations as observations |
| `deficit_classes_observed` | list of `C1`…`C7` | n/a | empty + reason |
| `disposition`, `rebuildable` | enum `BR-1`…`BR-9`; bool | n/a | blank; disposition is one per run |

## L. `unresolved` block

Provenance: `schemas/gate2/measurement.json:35-46` (`NOT_OBSERVED` row shape).

| Field ids | Type / allowed values | Unit | Blank-state rule |
|---|---|---|---|
| `not_observed` | list of `{metric_id, reason}` | n/a | empty + reason |
| `open_questions` | list of text | n/a | empty + reason |
| `provenance_note` | text (owner-supplied vs inferred, per value) | n/a | blank if no entries |

## How this connects to the gap register

Every field left blank with a reason is a candidate row in `G2_1_3_GAP_REGISTER.md` (same directory; owned by the Lead, not by this lane). The register owns gap narrative and the W1–W9 → requirement mapping; this form supplies only per-run raw values. Do not pre-empt the register with a guess: a blank with a reason is the intended input, and a filled value without derivation/evidence class is worse than a blank.
