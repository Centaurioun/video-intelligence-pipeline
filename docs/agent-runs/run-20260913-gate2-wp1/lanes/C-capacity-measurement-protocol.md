# Lane C — Gate-2 Capacity / Workload Measurement Protocol

**Lane:** C (one-shot, read-only-in-scope discovery) · **Gate:** 2 (Reliability / Scale) only · **Run:** run-20260913-gate2-wp1

This memo designs an executable, local-only, synthetic capacity/workload **measurement
protocol**. It measures and characterises; it does not threshold, promote, or adopt a
mechanism, and proposes no change to `docs/architecture/CANONICAL_CONTRACTS.md`.

## 0. Lane preflight tuple

Every field below was verified with a read-only command immediately before this memo was
written. No mutating git command was run in this lane.

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
head_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp1/lanes/C-capacity-measurement-protocol.md
```

Verification evidence (observed, read-only):

```text
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-gate2
$ pwd -P
/Users/yusuf/Repos/video-intelligence-pipeline-gate2
$ git branch --show-current
controller/gate2/portfolio-v1
$ git rev-parse HEAD
89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
$ git status --porcelain
?? .agents/
?? docs/agent-runs/run-20260913-gate2-wp1/
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
```

- `head_sha == base_sha` → **YES**; `branch == controller/gate2/portfolio-v1` → **YES**.
  The preflight gate is satisfied, so this lane proceeds and writes only its single
  assigned memo path.
- `write_mode=REVIEW_ONLY`: no commit, no mutating git call. The memo is a lane artifact
  awaiting main-controller disposition (AGENTS.md rule 26); it is not accepted evidence.
- The two untracked entries are the pre-existing `.agents/` directory (not created or
  modified by this lane) and this lane's own run directory. No tracked file was modified;
  the shared-contract blob remains `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (IMMUTABLE).

## 0.1 Envelope verification and scope boundary

| Frozen authority | Declared | Observed in this lane | State |
| --- | --- | --- | --- |
| `CANONICAL_AUTHORITY_SHA` (`origin/main`) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git rev-parse origin/main` → same | MATCHED |
| `CONTROLLER_BASE_SHA` (`controller/gate2/portfolio-v1`) | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` | `git rev-parse HEAD` → same | MATCHED |
| `SHARED_CONTRACT_BLOB` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `git hash-object` → same | MATCHED, unmodified |
| `GATE_EXECUTION_BASE_SHA` | `2d9981c1de62b77df6b095aadbc72439a86356a3` | not inspected (outside allowed read scope) | NOT_OBSERVED |
| Gate-2 maturity / deficit | `M1_CONTRACTED` / `NOT_OBSERVED` | consistent: this memo defines how a deficit would be observed, not that one exists | MATCHED |

Governing rule **D23** (`ASTRA_DECISION_REGISTER.md`): "Gate 2 introduces scale mechanisms
only when measured workload and recovery conditions justify each one … Reconsideration
trigger: predeclared capacity/fault test fails a simpler run." This memo is that
**predeclaration instrument**. Not proposed anywhere below: shared-contract mutation,
Redis / Kafka / vector service / durable queue / scheduler / lease registry / cache
hierarchy / Drive materialization / proxy lifecycle, gate promotion, protected or real
archive media, provider or cloud calls, production SLA numbers.

---

## 1. Exact workload and configuration identity

A Gate-2 capacity measurement is valid only if the following are frozen and hashed
**before** the first measured attempt, using the existing Gate-0 canonical-JSON and digest
conventions. No parallel identity scheme is introduced: every digest below is SHA-256
(`schemas/gate0/run_manifest.json` `$defs.digest`, pattern `^[0-9a-f]{64}$`) and every
identifier is `$defs.id` (pattern `^[a-z0-9][a-z0-9_-]{0,127}$`).

### 1.1 Binding to the existing Gate-0 conventions (real fields found)

- **Canonical JSON** — `src/gate0/config.py:18`: `(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")`. `src/gate0/canonical_json.py:22-34` adds `allow_nan=False` and exposes `canonical_bytes()` (no trailing LF) and `canonical_jsonl()` (records ordered by a unique string `record_id`). These are the only digest scopes to reuse.
- **Config / lock digest** — `src/gate0/config.py:165`: `config_digest = sha256(canonical_json_bytes(config))`; `dependency_lock_digest = sha256(raw lock bytes)`, the lock required to end in LF. Observed locally: `config_digest=fbab74c7…ca87`, `dependency_lock_digest=bfe36fb1…9ec` (full values in §4).
- **Run manifest** — `schemas/gate0/run_manifest.json` requires `schema_version` (const `gate0.run_manifest.v1`), `run_id`, `gate_owner_id`, `source_revision_ids`, `config_digest`, `dependency_lock_digest`, `policy_decision_ids`, `thresholds`, `runtime`, `sandbox`, `invocations`, `blinding`, `stage_transitions`, `attempts`, `artifact_envelopes`, `representations`, `repeat_comparisons`, `status`, with `additionalProperties: false` (plus nullable `stop_reason`).
- **Runtime identity** — `$defs.runtime` requires exactly `python_version`, `os_release_digest`, `runtime_executable_digest`, `dependency_lock_digest`, `config_digest`, `blas_thread_control_digest`, `tool_environment_digest`.
- **Sandbox identity** — `$defs.sandbox` requires `bwrap_path`, `bwrap_version`, `bwrap_digest`, `interpreter_path`, `interpreter_version`, `interpreter_digest`, `read_only_mounts`, `writable_mounts`, `clearenv` (const `true`), `net_unshared` (const `true`), `argv_digest`, `mount_policy_digest`, `child_network_sentinel` (const `true`).
- **Attempt / retry identity** — `src/gate0/repeat.py:13-18`: `idempotency_key(run_id, stage, input_digest, config_digest, tool_environment_digest)` = SHA-256 over 8-byte big-endian length-prefixed parts. `repeat.py:21-22` `can_retry()` legalizes a retry only when the prior attempt is sealed, has no `retry_of`, both sides carry `error_class == "TRANSIENT_IO"`, and `run_id`, `stage`, `input_digest`, `config_digest`, `tool_environment_digest`, `target_set_digest` match.
- **Repeat comparison** — `$defs.repeat` carries `comparison_id`, `attempt_id`, `mode` (`frozen-index` | `full-pipeline`), `expected_input_digest`, `observed_input_digest`, `equal`, `evidence_state`, `source_revision_ids`, `metrics_digest`, `created_at`, `first_difference`. `repeat.py:70-89` `frozen_input_digest(mode, manifest)` digests exactly `{mode, source_revision_ids, sample_manifest_digest, representation_digests, ranking_digest, metrics_digest, config_digest}`.
- **Artifact identity** — `$defs.envelope` requires `artifact_id`, `artifact_type`, `schema_version`, `digest_algorithm` (const `SHA-256`), `payload_digest`, `producer_attempt_id`, `input_artifact_refs`, `policy_decision_id`, `retention_class` (`SOURCE_REFERENCE` / `DERIVED_REPLAYABLE` / `DERIVED_RESTRICTED` / `AUDIT_MINIMUM` / `TOMBSTONE`), `availability_status`, `created_at`.
- **Model / representation identity** — `$defs.representation` requires `space_id`, `representation_id`, `revision_id`, `window_id`, `sampling_manifest_digest`, `model_identity`, `processor_digest`, `preprocessing_digest`, `pooling`, `dimension`, `dtype`, `normalization`, `metric`, `generation_attempt_id`, `representation_status`, plus for emitted vectors `vector_digest` / `vector_digest_algorithm` (const `SHA-256`) / `vector_encoding` (const `float64_le_row_major`) / `vector_length` / `accumulation_order`.
- **Ordering determinism** — `config/gate0/default.json` `tie_rules`: `score_order=descending`, `candidate_key=[source_revision_id, window_start, window_id, candidate_id]`, `window_start_key=reduced_rational`, `numeric_identity=float64_row_major`.
- **Result artifact inventory** — `scripts/verify-gate0.py:17` fixes exactly 13 filenames, including `run_manifest.json`, `runtime_and_failure_ledger.json`, `metrics.json`, `gate_decision.md`.

### 1.2 Values that must be frozen and hashed before a measurement is valid

| # | Identity component | Frozen value / source | Digest or binding |
| --- | --- | --- | --- |
| I1 | Control input | `config/gate0/default.json` | `config_digest` via `canonical_json_bytes`; recompute with `PYTHONPATH=src python3 scripts/verify-gate0.py --config` |
| I2 | Dependency lock | `requirements/gate0.lock` (currently only `pytest==8.3.3`) | `dependency_lock_digest` = SHA-256 of raw LF-terminated bytes |
| I3 | Runtime | manifest `$defs.runtime` seven fields | all 64-hex; `blas_thread_control_digest` binds `runtime.blas_thread_count = 1` |
| I4 | Sandbox boundary | manifest `$defs.sandbox` thirteen fields | `argv_digest`, `mount_policy_digest`, `interpreter_digest`, `bwrap_digest` |
| I5 | Source revision set | `source_revision_ids` (unique) + `corpus.source_manifest_digest` | per-envelope `payload_digest`; path is only a locator (D05) |
| I6 | Policy | `policy_decision_ids` + `policy.egress_manifest_digest` + `policy.permitted_artifact_types` | decision revalidated every stage boundary and cache read (`policy.revalidation`) |
| I7 | Model / arm | `model.semantic_arm_id`, `model_identity`, `weights_digest`, `processor_digest`, `space_id`, `dimension`, `dtype`, `offline_only`, `provider_model_boundary` | currently `model_identity=NOT_OBSERVED`, `weights_digest=null`, `space_id=NOT_OBSERVED`, `dimension=0` → no model-bearing capacity claim is valid yet |
| I8 | Sampling / window | `windows` + `sampling` blocks + per-representation `sampling_manifest_digest` | `duration_seconds=4`, `half_open=true`, `final_window_policy=omit_incomplete`, `target_fps_num/den=2/1`, 8 `target_ticks` |
| I9 | Attempt identity | `idempotency_key` over `(run_id, stage, input_digest, config_digest, tool_environment_digest)` | `repeat.py:13-18` |
| I10 | Retry edges | `attempt.retry_of` + `can_retry()` legality | `repeat.py:21-22` |
| I11 | Cache policy | `runtime.cache_policy` = **`cleared_between_replays`** | enum-enforced exact at `src/gate0/config.py:35` |
| I12 | Repetition / replay identity | `$defs.repeat` + `frozen_input_digest(mode, manifest)` | `repeat.py:70-89`; modes `frozen-index`, `full-pipeline` |
| I13 | Result-artifact set | the 13 filenames at `scripts/verify-gate0.py:17` | per-file SHA-256 payload digest |
| I14 | Host identity | **required, not carried by Gate-0** | Gate-2 manifest must declare+hash `uname -a`, `hw.ncpu`, `hw.memsize`, output-root `df`, clock source |
| I15 | Workload generator identity | **required, not carried by Gate-0** | generator script revision + seed (§2) |
| I16 | Seed, concurrency, repetition count | **required, not carried by Gate-0** | §6 |

### 1.3 Explicit gaps in the frozen Gate-0 identity surface

Verified by inspection, not assumed:

- `config/gate0/default.json` contains **no** `seed`, `concurrency`, `repetition`, `throughput`, `latency`, `warm`, `cold`, `timeout`, or `deadline` field (case-insensitive grep: no match); `schemas/gate0/run_manifest.json` likewise has no seed/concurrency/repetition/elapsed field. **I14–I16 are therefore Gate-2 additions, and they must be added as a Gate-2 measurement manifest digested with the *same* `canonical_json_bytes` rule — never by editing the frozen Gate-0 config or the shared contract.**
- `src/gate0/repeat.py:25` defines `_RUNTIME_ONLY = {"runtime","host","rss","timing","timing_ms","thermal","temperature"}`, and `repeat_projection()` **strips these keys** before replay comparison. Consequence governing this whole protocol: **timing/host/memory observations are deliberately outside the replay-equality identity surface.** Measured quantities must be persisted under their own declared `artifact_type` with their own `payload_digest`, never smuggled into a `repeat_comparisons` entry where `compare_replays()` would silently drop them.
- `schemas/gate0/runtime_and_failure_ledger.json` is the existing owner for runtime/failure observations and `metrics.json` for metric values; an additional Gate-2 measurement artifact owner is a controller decision, not a change this memo may make.
- `$defs.at` is only `{"type":"string","format":"date-time"}`; sub-second precision is **not** contracted, and per AGENTS.md rule 7 no sub-second or frame-accurate timestamp may be fabricated from it.
- The verifier's `python_version=3.11.9` is printed from the **config**, not the executing interpreter (observed under Python 3.14.7). That command attests **config** identity, not **runtime** identity; `runtime_executable_digest` and `os_release_digest` must be captured separately.
- `config/gate0/default.json` declares `runtime.ffmpeg_path`/`ffprobe_path` but `$defs.runtime` has **no** ffmpeg version/digest field; ffmpeg identity is reachable only through the construction-undefined `tool_environment_digest`.
- Eight digests in `config/gate0/default.json` are 64-zero placeholders (`corpus.source_manifest_digest`, `model.processor_digest`, `policy.egress_manifest_digest`, `sandbox.bwrap_digest`, `sandbox.interpreter_digest`, `sandbox.argv_digest`, `sandbox.mount_policy_digest`, `blinding.blind_mapping_digest`). A run over placeholder identity digests is a **template**, not a valid measurement.

---

## 2. Synthetic workload dimensions

All generation is local-only, deterministic, and uses no protected, real, or archive media.
Two permitted generator primitives:

- **G1 — pure-Python deterministic byte synthesis (preferred).** For declared `seed` and index `i`, emit `sha256(canonical_bytes({"seed":…,"i":…}))` blocks truncated to the target byte count. No media, no ffmpeg, no network, byte-identical on re-run. Cost bounded by disk only.
- **G2 — ffmpeg lavfi synthetic media** (`-f lavfi`, e.g. `testsrc2`/`sine`). Exercises container/decode paths with fully synthetic pixels. Consumes the `ffmpeg_or_model_heavy_exec` serial lease; output bytes are version-dependent, so artifact digests are stable only for a fixed ffmpeg identity.

| Dimension | Deterministic generation | Deficiency it can expose | Cost | Limits |
| --- | --- | --- | --- | --- |
| **Job count** | `N` jobs, each identified by `idempotency_key`; emitted as JSONL ordered by a unique string `record_id` per `canonical_jsonl()`, fixed seed. | Whether per-job bookkeeping (attempt rows, envelopes, transitions) stays closed at `N`; whether the 13-artifact contract holds per run; whether wall time scales linearly or super-linearly. | Disk for `N` envelopes/manifests; wall time scales with stages × `N`. | Job count alone omits real per-job heterogeneity; a defect needing a rare job shape will not appear. `N` is not a production archive size and must never be reported as one. |
| **Stage count** | `S` synthetic stages in a declared fixed order, each with `stage` string, `input_digest`, `config_digest`; `S` varied by prefixing a declared stage-name list. | Whether closure of `stage_transitions` chains and `run_status` vs `stage_status` survives longer pipelines; whether `stop_reason`/`BLOCKED` handling is positional; whether partial-failure position interacts with stage count. | Linear in `S`; one manifest row set per stage per job. | Synthetic stages have no real cost profile; a longer chain of trivial stages does **not** evidence decoder, model, or IO-heavy stage behaviour. |
| **Artifact size** | G1 at byte counts from a declared geometric ladder (e.g. ×2 steps); each artifact gets `payload_digest` plus declared byte count / `vector_length` where applicable. | Digest/hash throughput and disk ceiling behaviour; whether large-artifact handling changes envelope closure or memory footprint; where temp growth bites. | Disk = sum of sizes (largest dimension); hashing CPU cheap relative to disk. | G1 blobs are structureless: no decode, no demux, no vector math, so size alone cannot expose codec or numeric-kernel memory behaviour. Observed disk budget is finite (`df -k .` → `Available 466130264` KiB ≈ 444 GiB). |
| **Deterministic synthetic duration / complexity** | Prefer **complexity-as-declared-parameter**: a stage performs a declared count `K` of deterministic operations derived from the seed (e.g. `K` HMAC rounds), so "duration" is a *measured outcome*, never a fabricated input. If media-shaped input is genuinely required, G2 lavfi clips at declared frame counts. | Fixed per-stage overhead vs scaling cost; whether retry/recovery cost is dominated by setup or by work; sensitivity of wall time to `K`. | CPU-bound; `K` is the cost dial. G2 additionally costs the serial heavy-exec lease. | **No nominal "duration" may be injected as a fact** — only `K`, a declared operand count, plus the *measured* time. G2 output is not byte-stable across ffmpeg versions, so it cannot be a frozen artifact digest without pinning ffmpeg identity. |
| **Injected failure position** | Declared fault schedule: list of `(job_index, stage_index, error_class)`, `error_class` drawn from the contract's classes (retry legality requires `TRANSIENT_IO`). Injected by a deterministic wrapper that raises at exactly the declared position, or by a fixture that omits a declared input. | Whether recovery is legal and complete (edge accepted by `can_retry()`); whether `FAILED`/`PARTIAL` → `SUCCEEDED` transitions are recorded; whether previously completed work survives; whether orphans appear. | Near-zero marginal cost (a raise at a position); the real cost is the recovery run. | Only faults at *persisted* positions are observable; a fault injected before any envelope is written leaves no artifact trace (§3.1). Injection is synthetic and does not evidence real hardware, filesystem, or network fault behaviour. |
| **Concurrency permitted by portfolio resource policy** | Exercised only at the policy-authorized level; every run declares its concurrency value in the measurement manifest as identity field I16. | Whether serialized heavy execution is actually sufficient; whether exceeding the cap produces contention or rework. **The only dimension whose higher levels are not yet authorized.** | Contention cost is unmeasurable today (§3.1). | See exact limits in §2.1. Ceiling is 1; levels > 1 are `BLOCKED_AUTHORIZATION`, not "not yet tried". |

### 2.1 Exact portfolio resource-policy limits (no paraphrase)

From `git show origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
(schema_version 2, portfolio_epoch `portfolio-v1`):

```text
logical_controller_count: 4
preferred_gate_executor: DEEPSEEK_HARNESS
allowed_admin_or_fallback_executor: CODEX
same_gate_simultaneous_writer_controllers: 1
max_simultaneous_candidate_writer_controllers: 2
canonical_integration_budget: 1
heavy_local_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
ffmpeg_or_model_heavy_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
writer_expansion:
  allowed_sequence: [2, 3, 4]
  requirement: MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK
```

`docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` §7
repeats these as authoritative: "at most two simultaneous candidate-writer Gate
controllers; at most one heavy local model/FFmpeg/runtime execution lease without new
accepted measurement." Consequence: **the maximum concurrency this protocol may measure
without new accepted measurement is 1 heavy execution.** Any measurement at concurrency > 1
is itself a *new* measurement requiring explicit lease/authority, and
`writer_expansion.allowed_sequence [2,3,4]` is gated on the very throughput-and-contention
result this protocol exists to produce — a dependency edge, not a reason to widen the cap.

---

## 3. Measurement variable table

Commands assume the Gate-2 measurement root plus the existing verifier surface. Reliability
uses only the three permitted values; limits are stated as limits, not defects to be
silently fixed.

| Variable | Operational definition | Unit | Measurement method (exact command/API) | Reliability classification |
| --- | --- | --- | --- | --- |
| Exact workload/config identity | The I1–I16 frozen set from §1.2, all hashed pre-run | 64-hex SHA-256 per component + declared scalars (`seed`, `concurrency`, `repetition_count`, job/stage counts) | `PYTHONPATH=src python3 scripts/verify-gate0.py --config` → `config_digest`, `dependency_lock_digest`; `git rev-parse HEAD`; `git hash-object <path>`; `shasum -a 256 <file>`; `python3 -c "from gate0.config import canonical_json_bytes; import hashlib; print(hashlib.sha256(canonical_json_bytes(<obj>)).hexdigest())"` | **RELIABLY_MEASURABLE_NOW** — config/dependency identity recomputed and confirmed this lane; the digest rule is content-addressed and interpreter-independent for the config bytes |
| Completed / failed / partial attempt counts | Count of `attempts[]` by `stage_status` ∈ {`SUCCEEDED`,`PARTIAL`,`FAILED`,`CANCELLED`,`BLOCKED`} | attempts (count) | `python3 -c "import json,collections;m=json.load(open('run_manifest.json'));print(collections.Counter(a['stage_status'] for a in m['attempts']))"` | **RELIABLY_MEASURABLE_NOW** — enum-closed, schema-required, exact |
| Retries | Count of attempts with non-null `retry_of`, split by legality | attempts (count); legality boolean | Parse `attempts[]` where `retry_of is not None`; evaluate `gate0.repeat.can_retry(previous, candidate)` on each edge | **RELIABLY_MEASURABLE_NOW** |
| Duplicated work | Distinct `attempt_id`s sharing an equal `idempotency_key` **and** equal `input_digest`+`config_digest`+`tool_environment_digest`, where the later attempt is **not** joined by a legal `retry_of` edge | duplicate attempts (count) + idempotency keys | Group `attempts[]` by `idempotency_key`; subtract edges accepted by `can_retry()` | **MEASURABLE_WITH_STATED_LIMITS** — detects identical-digest recomputation only; semantically equivalent work with different inputs, and duplicated *effect* on outputs, are not detectable from the manifest |
| Lost previously completed work | An artifact whose producing attempt previously ended `exit_code == 0` / `SUCCEEDED` is later absent from the result inventory, or its `availability_status` moves to `CLEANED`/`TOMBSTONED` without a retention-class-authorized cleanup | lost artifacts (count) + artifact ids | Diff two successive `run_manifest.json` `artifact_envelopes[]` by `artifact_id`→`payload_digest`; cross-check `retention_class` `cleanup_action`/`expiry_event`; check `repeat_comparisons[].equal == false` where `expected_input_digest` was a prior `SUCCEEDED` output digest | **MEASURABLE_WITH_STATED_LIMITS** — requires a prior run manifest to diff against; loss of work never persisted as an envelope is invisible |
| Recovery outcome | For a stage with a `FAILED`/`PARTIAL` attempt, the terminal status of the next attempt in that stage and whether its `retry_of`/resume edge satisfied `can_retry()` | categorical (`RECOVERED` / `RECOVERED_ILLEGAL_EDGE` / `UNRECOVERED` / `NO_FAILURE`) | Reconstruct per stage from `stage_transitions[]` (`from_status`,`to_status`,`event_time`,`failure_event_ids`) + `attempts[]` | **MEASURABLE_WITH_STATED_LIMITS** — only persisted transitions are visible; a process dying before writing a transition or envelope leaves no trace |
| Recovery latency | `ended_at` of the recovering `SUCCEEDED` attempt minus `event_time` of the last failure transition in that stage | seconds (wall clock) | Parse `$defs.at` strings from `stage_transitions[]` and `attempts[]`; compute the ISO-8601 difference in Python | **MEASURABLE_WITH_STATED_LIMITS** — `$defs.at` is contracted only as `format: date-time`; precision is whatever was emitted; no monotonic clock source exists in the contract and NTP/clock steps are undetectable |
| Total wall time | Last terminal timestamp minus first `started_at` over the run, **or** externally observed real time of the whole command | seconds | Manifest method as above; external `/usr/bin/time -l <cmd>` (`real`); both recorded, neither substituted for the other | **MEASURABLE_WITH_STATED_LIMITS** — observed BSD `/usr/bin/time` reports `real` at 2-decimal resolution (`0.00 real` for `/usr/bin/true`), too coarse for short synthetic stages; manifest timestamps inherit the `at` precision limit |
| Throughput | Completed units ÷ total wall time, with the unit of work declared explicitly (job, stage, window, or artifact) | units/second | Derived from the two rows above; report the median over declared repetitions with min/max, never a single sample | **MEASURABLE_WITH_STATED_LIMITS** — inherits numerator and denominator limits; a comparison is invalid unless the unit of work is identical and declared |
| Peak memory | Maximum resident set size of the measured process tree | bytes (declared) | `/usr/bin/time -l <cmd>` → `maximum resident set size` (observed `1261568` for `/usr/bin/true`, i.e. bytes on this host); or `resource.getrusage(RUSAGE_SELF).ru_maxrss` and `RUSAGE_CHILDREN` sampled **after** `wait` | **MEASURABLE_WITH_STATED_LIMITS** — Darwin reports `ru_maxrss` in **bytes** while Linux reports **kilobytes**, so the unit must be declared per host; GNU `time -v` is unavailable (observed `illegal option -- -`); `psutil` is not installed and must not be installed; the value covers only a serial (concurrency = 1) workload |
| CPU consumption | User + system CPU time of the measured process tree | seconds (CPU) | `/usr/bin/time -l <cmd>` → the `real/user/sys` line; `resource.getrusage(RUSAGE_SELF).ru_utime` / `.ru_stime` | **MEASURABLE_WITH_STATED_LIMITS** — BSD `/usr/bin/time` prints CPU at 2-decimal resolution; `getrusage` gives float seconds but no per-thread breakdown; `blas_thread_count = 1` is configured yet `os.sched_getaffinity` is absent here, so CPU *allocation* cannot be bound or verified, only CPU *consumption* measured |
| Disk / temp growth and IO | Byte growth of the declared output/writable root, plus block IO counts | bytes; block operations (count) | `df -k .` before/after (observed `Available 466130264` KiB); `du -sk <output_root>`; `/usr/bin/time -l <cmd>` → `block input operations`, `block output operations` (observed `0` for `/usr/bin/true`) | **MEASURABLE_WITH_STATED_LIMITS** — `df -h` is too coarse (observed 1 GiB units) so `df -k` is required; BSD block-IO counters are commonly `0` on APFS even under real writes; APFS copy-on-write understates write amplification; no per-process physical IO attribution exists |
| Artifact volume | Total bytes and count of persisted result artifacts, per `artifact_type` | bytes; artifacts (count) | `wc -c` + `shasum -a 256` over the 13 filenames from `scripts/verify-gate0.py:17`; corroborate with envelope `payload_digest` | **RELIABLY_MEASURABLE_NOW** — fully local, deterministic, digest-anchored |
| Recomputation / rebuild cost | Wall + CPU cost of re-deriving a projection from retained inputs versus reading the retained artifact | seconds wall; seconds CPU; ratio | Run both `frozen_input_digest` modes (`frozen-index`, `full-pipeline`; `repeat.py:70-89`) under `/usr/bin/time -l`, once each per declared repetition | **MEASURABLE_WITH_STATED_LIMITS** — requires both modes to be executable; the frozen Gate-0 runtime (`runtime.python_path = /usr/bin/python3.11`, `python_version = 3.11.9`, `.venv-gate0`, `sandbox.bwrap_path = /usr/bin/bwrap`) is **absent in this worktree** (all four observed missing), so any figure under the available Python 3.14.7 is a different runtime identity and cannot be compared to a Gate-0 baseline |
| Orphan / inconsistent artifact detection | Count of referential-closure violations: envelope `producer_attempt_id` with no attempt; attempt `output_artifact_refs` with no envelope; envelope `input_artifact_refs` resolving to nothing; retained artifact past its `expiry_event`; `artifact_type` outside `policy.permitted_artifact_types` | violations (count) + first failing path | `PYTHONPATH=src python3 scripts/verify-gate0.py --foreign-keys --manifest-closure --candidate-root <root>` (requires exactly the 13 files; `scripts/verify-gate0.py:20-43`); plus a filesystem sweep of `writable_mounts` for files claimed by no envelope | **MEASURABLE_WITH_STATED_LIMITS** — the contract verifier covers only the 13-artifact closure; stray temp files, caches, and worktrees outside the candidate root are detected by no current check, and the extra sweep is not yet a verifier flag |
| Provenance completeness | For every envelope/attempt/transition/representation/invocation: fraction of schema-required fields present and format-valid, with `policy_decision_id` non-null where policy applies | fraction (0–1); missing-field list | `PYTHONPATH=src python3 scripts/verify-gate0.py --schemas`; per-record required-field check against `$defs`; foreign-key check of `policy_decision_ids` against `policy_decisions.jsonl` | **MEASURABLE_WITH_STATED_LIMITS** — field *presence and format* are reliably measurable; a syntactically complete record can still name a policy decision or revision that never existed, and that truth is not verifiable from artifacts alone |

### 3.1 Variables that are NOT_RELIABLY_MEASURABLE, and exactly what would be needed

Stated as impossibility-with-conditions, **not** as implicit requests to build the missing
surface. None of the needed surfaces is currently authorized.

1. **Aggregate peak memory / IO contention at concurrency > 1 — NOT_RELIABLY_MEASURABLE.** Portfolio policy caps heavy execution at `max_concurrent_without_new_measurement: 1`; macOS exposes no cgroup-level per-run accounting (`os.sched_getaffinity` absent; no cgroup v2 memory/io controller); and `bwrap` is absent, so the frozen accounting boundary cannot be instantiated. *What would be needed:* an OS-level per-run accounting surface (e.g. a Linux host with cgroup v2 memory and io controllers, or an equivalent sandboxed accounting boundary) **plus** a declared measurement lease authorizing concurrency > 1 for the probe's duration. Absent both, contention is reported as unmeasured rather than estimated.
2. **Host thermal / CPU-frequency effects on measured throughput — NOT_RELIABLY_MEASURABLE.** No frequency or thermal telemetry surface is reachable in this unprivileged environment, and the contract itself treats thermal state as non-identity (`_RUNTIME_ONLY` includes `thermal` and `temperature`, `repeat.py:25`). *What would be needed:* a privileged telemetry surface capturing frequency/thermal state at a declared sampling interval, a declared non-interactive host state, and an agreed canonical digest treatment for that capture — none of which exists. Absent it, throughput is reported with host state declared only at §4's coarse level.
3. **Work lost before any artifact is persisted (crash-before-persist) — NOT_RELIABLY_MEASURABLE.** Every observable trace in the frozen contract is a persisted record (`attempts[]`, `stage_transitions[]`, `artifact_envelopes[]`); a process dying before writing any of them is invisible. *What would be needed:* an out-of-process append-only observer that survives the crash — i.e. precisely a durable log or queue, which D22 rejects for Gate 0 and which Gate 2 may consider **only** after a predeclared capacity/fault test demonstrates the simpler design is deficient (D23). The protocol therefore bounds the claim: it measures recovery of *persisted* failures and reports pre-persistence loss as `NOT_OBSERVED`.

---

## 4. Environment probe (observed output, verbatim)

Run read-only. Nothing was installed, no network was used, no caches or verifier checks were
written.

```text
$ uname -a
Darwin Yusuf-MacBook-Pro.local 25.6.0 Darwin Kernel Version 25.6.0: Fri Jul 31 19:19:08 PDT 2026; root:xnu-12377.161.14~5/RELEASE_ARM64_T6050 arm64

$ python3 --version
Python 3.14.7

$ python3 -c "import resource,sys; print(sys.version)"
3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]

$ sysctl -n hw.memsize
25769803776

$ sysctl -n hw.ncpu
15

$ which -a time
/usr/bin/time

$ df -h .
Filesystem      Size  Used Avail Capacity iused ifree %iused  Mounted on
/dev/disk3s5   926Gi 457Gi 444Gi    51%  6.3M  4.7G    0%   /System/Volumes/Data

$ git rev-parse HEAD
89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
```

Supporting probes conditioning the §3 table:

```text
$ df -k .
Filesystem   1024-blocks      Used Available Capacity iused      ifree %iused  Mounted on
/dev/disk3s5   971298980 479017184 466130264    51% 6253818 4661302640    0%   /System/Volumes/Data

$ /usr/bin/time --version
/usr/bin/time: illegal option -- -
usage: time [-al] [-h | -p] [-o file] utility [argument ...]

$ /usr/bin/time -l /usr/bin/true
        0.00 real         0.00 user         0.00 sys
             1261568  maximum resident set size
                   0  average shared memory size
                   0  average unshared data size
                   0  average unshared stack size
                 226  page reclaims
                   0  page faults
                   0  swaps
                   0  block input operations
                   0  block output operations
              950464  peak memory footprint

$ python3 -c "import resource; r=resource.getrusage(resource.RUSAGE_SELF); print('ru_maxrss', r.ru_maxrss, 'ru_utime', r.ru_utime)"
ru_maxrss 15581184 ru_utime 0.011521

$ python3 -c "import os; print(os.sched_getaffinity(0) if hasattr(os,'sched_getaffinity') else 'UNAVAILABLE: os.sched_getaffinity absent on this platform')"
UNAVAILABLE: os.sched_getaffinity absent on this platform

$ python3 -c "import psutil; print(psutil.__version__)"
ModuleNotFoundError: No module named 'psutil'

$ which -a shasum sha256sum
/usr/bin/shasum
/sbin/sha256sum

$ ls -la /usr/bin/bwrap
ls: /usr/bin/bwrap: No such file or directory

$ ls -la .venv-gate0/bin/python
ls: .venv-gate0/bin/python: No such file or directory

$ ls -la /usr/bin/python3.11
ls: /usr/bin/python3.11: No such file or directory

$ /usr/bin/python3 --version
Python 3.9.6

$ PYTHONPATH=src python3 scripts/verify-gate0.py --config
config_digest=fbab74c76529a7950c15afdd814226ae8ad65a93c7cfc78aa2b6371e03ceca87
dependency_lock_digest=bfe36fb15e17f245e9cd8f133e25d6939546c63d0ded7d11868b26bbd3c2e9ec
python_version=3.11.9
runtime_feasibility=NOT_OBSERVED
```

Unavailable, reported as unavailable rather than substituted:

- GNU `time` with `-v` is **unavailable**; only BSD `/usr/bin/time` with `-l` exists.
- `bwrap` at the configured `/usr/bin/bwrap` is **unavailable**, so the frozen sandbox boundary (`clearenv`, `net_unshared`, `child_network_sentinel`) cannot be instantiated locally; `scripts/gate0-run.sh`'s `--unshare-net`/`--die-with-parent` boundary is therefore `NOT_OBSERVED` here.
- The configured Gate-0 runtime `/usr/bin/python3.11` (3.11.9) and repository-local `.venv-gate0` are **unavailable** in this worktree; `python3` on PATH is 3.14.7, `/usr/bin/python3` is 3.9.6, and `pytest` is not importable (`No module named pytest`) despite `requirements/gate0.lock` pinning `pytest==8.3.3`.
- `psutil` is **unavailable** and must not be installed; `tracemalloc` **is** available for Python-level allocation tracing only. `os.sched_getaffinity` is **unavailable** on this platform.
- `ffmpeg`/`ffprobe` are present at `/opt/homebrew/bin/` (Homebrew), not at a repository-pinned path, and their version/digest is not carried by any frozen field.

---

## 5. No-invented-threshold rule

1. **Measurements characterise; they never gate.** A Gate-2 capacity result is reported as a **distribution over declared repetitions**: `min`, `median`, `max`, plus the exact repetition count and the seed. A single-run number is a sample, never a result.
2. **No threshold may appear in this protocol, its manifests, or its reports.** "Acceptable", "too slow", "exceeds budget", "regression", and "pass/fail" are forbidden on a capacity row until step 4 is satisfied.
3. **Production SLA numbers are explicitly forbidden.** No latency, throughput, memory, or cost target derived from production expectation, product requirement, vendor claim, public benchmark, or intuition may be written, cited, or implied. The only numeric thresholds in this repository are the Gate-0 **diagnostic** retrieval gates in `config/gate0/default.json` `thresholds` (`semantic_hit_at_10` 20/24, `paired_lift` 5/24, `family_hit_at_10` 3/6), which D28 marks `REVERSIBLE` and describes as "provisional diagnostic gates" while explicitly rejecting "production SLA" as an alternative. Those are **retrieval-quality** thresholds; they must not be reused, scaled, or reinterpreted as capacity thresholds.
4. **Any later comparison must be preregistered before the run that tests it.** The durable preregistration must state, before execution: the hypothesis; the exact variable(s) and unit; the direction; the decision rule including variance handling (e.g. "the two runs' `[min, max]` intervals must not overlap"); the frozen identity set (§1.2); the repetition count; and the prediction for the **simpler** design. A comparison lacking a durable preregistration timestamped earlier than the run is exploratory and cannot justify a mechanism.
5. **D23 is the only path to a mechanism.** A mechanism may be considered only when a predeclared capacity/fault test demonstrates the simpler design is deficient. Step 4 plus step 1 are the two required halves of that demonstration. Absent either, the correct output is `deficit NOT_OBSERVED`, which is the current Gate-2 state.

---

## 6. Reproducibility and variance protocol

**Seeding.** The seed is a declared integer in the Gate-2 measurement manifest (I16) and part
of the identity set. Every generator (G1, G2 parameters, fault schedule, job/stage ordering)
derives from that single seed; no unseeded RNG, clock, hostname hash, PID, temp path, or set
iteration order may influence generated inputs. Byte identity of the generated fixture set
is verified by SHA-256 before the measured run.

**Cache policy (quoted).** `config/gate0/default.json` `runtime.cache_policy` is
**`"cleared_between_replays"`**, enum-enforced exact at `src/gate0/config.py:35`. The
protocol honours it literally: the declared cache/temp surface is cleared between replays,
and the clearing event is recorded as a step in the measurement, not assumed.

**Cold/warm handling.** Each replication is labelled `cold` or `warm` in the manifest, and
the label is part of the identity:

- `cold` = declared cache/temp surface cleared immediately before the attempt, per `cleared_between_replays`.
- `warm` = the preceding attempt's cache/temp surface intentionally retained.
- Cold and warm observations are reported as **separate distributions** and are never pooled or averaged; a cold/warm pair is a paired observation with both members reported.
- The distinction is a *label on the run*, never a silent host condition. Measured limit: OS page cache, APFS metadata cache, and interpreter import cache are **not** under the protocol's control, so "cold" means "declared application cache surface cleared", not "cold hardware caches" — that weaker meaning is what must be written down.

**Repetition count.** Declared in advance (I16), never chosen after seeing results, and
recorded in every report. Minimum for any distribution claim is 3 repetitions per
(cold/warm × configuration) cell; where observed `min` and `max` differ by more than the
instrument resolution (§3/§4), additional repetitions require a new preregistration rather
than ad hoc accumulation. Each repetition is a distinct run with a distinct `run_id`;
identical inputs across repetitions are expected and are not a defect — but in the frozen
Gate-0 surface that identity is expressed through `repeat_comparisons` with `mode` ∈
{`frozen-index`,`full-pipeline`} and `expected_input_digest`/`observed_input_digest`, **not**
by reusing one `run_id`.

**How variance is reported.** Per (configuration × cold/warm) cell, report: repetition count;
`min`; `median`; `max`; the declared unit; the measurement instrument and its resolution;
and the identity digests of every repetition. Dispersion is the observed `[min, max]` span
with instrument resolution stated alongside it. No derived spread statistic (standard
deviation, confidence interval, coefficient of variation) may be reported from fewer than
the declared repetitions, and none may be reported for a variable already classified
`NOT_RELIABLY_MEASURABLE` in §3.1.

**Classification of a non-reproducible result.** A repetition set is **non-reproducible**
when two repetitions with identical identity sets (§1.2) and identical cold/warm labels
disagree on an *identity-bearing* quantity. Handling is by recorded cause class:

- **Identity divergence** (I1–I16 differ) → `INVALID_PROTOCOL`, consistent with D29 ("A policy or identity failure invalidates a run") and the `benchmark_status` value `INVALID_PROTOCOL`. No capacity claim may be drawn; the fix is a corrected identity set and a new run.
- **Runtime-only divergence** (differing host/timing/thermal/memory observations while I1–I16 match) → the repetitions remain **valid**; per `repeat.py:25` these fields are deliberately excluded from replay identity, so they are reported as **measured variance**, not a violation.
- **Unknown-cause divergence** (identity matches, labels match, yet a *non*-runtime field differs) → recorded as `NOT_OBSERVED` with the first differing path captured from `compare_replays()` / `first_difference`, and treated as an unexplained residual. It must not be averaged away and must be reported before any comparison.
- Any non-reproducible observation is preserved as a durable artifact and is **not** re-run until it agrees; discarding disagreeing repetitions is prohibited result-laundering.

**Cache-policy interaction with replay identity.** Because `repeat_projection()` strips
`runtime`/`host`/`rss`/`timing`/`timing_ms`/`thermal`/`temperature`, a Gate-2 measurement
must persist its quantities under their own declared `artifact_type` with their own
`payload_digest`. Timing values placed inside a `repeat_comparisons` entry would be silently
discarded and would not constitute evidence.

---

## 7. NOT_OBSERVED list

Recorded per AGENTS.md rules 13 and 18. `NOT_OBSERVED` is an availability/status condition,
not an evidence class; nothing below is marked VERIFIED.

1. **Gate-2 reliability/scale deficit** — `NOT_OBSERVED`. No capacity or fault run has been executed; `M1_CONTRACTED` with deficit `NOT_OBSERVED` is unrefuted. This memo is the predeclaration, not the observation.
2. **`GATE_EXECUTION_BASE_SHA` `2d9981c1de62b77df6b095aadbc72439a86356a3`** — not inspected by this lane (outside allowed read scope). `NOT_OBSERVED`.
3. **Gate-0 frozen runtime identity** — `NOT_OBSERVED` as executable: `/usr/bin/python3.11` (3.11.9), `.venv-gate0`, and `pytest==8.3.3` are all absent here; observed interpreters are 3.14.7 and 3.9.6.
4. **Sandbox/network boundary enforcement** — `NOT_OBSERVED`. `/usr/bin/bwrap` does not exist on this host, so `clearenv`, `net_unshared`, and `child_network_sentinel` cannot be instantiated or attested. Consistent with `docs/gate0/implementation-receipt.md`, which records Linux bwrap execution as `NOT_OBSERVED` and leaves launcher process-boundary attestation as an open certifier gap.
5. **Model / arm feasibility and identity** — `NOT_OBSERVED`: `model_identity = "NOT_OBSERVED"`, `space_id = "NOT_OBSERVED"`, `weights_digest = null`, `dimension = 0`. No model-bearing capacity claim is possible.
6. **Placeholder identity digests** — `NOT_OBSERVED` as real values (eight 64-zero placeholders listed in §1.3).
7. **`tool_environment_digest` construction** — `NOT_OBSERVED`: required by `$defs.runtime`, but no canonical ffmpeg/ffprobe version-or-digest source is defined in the frozen config.
8. **Sub-second / monotonic timing** — `NOT_OBSERVED` and unresolvable from the contract: `$defs.at` is only `format: date-time`, and BSD `/usr/bin/time` reports `real` at 2-decimal resolution here.
9. **Aggregate resource contention at concurrency > 1** — `NOT_OBSERVED`, and `NOT_RELIABLY_MEASURABLE` today (§3.1); policy ceiling `max_concurrent_without_new_measurement: 1`.
10. **Pre-persistence (crash-before-persist) work loss** — `NOT_OBSERVED` and `NOT_RELIABLY_MEASURABLE` without a durable out-of-process observer (§3.1).
11. **Host thermal / CPU-frequency state** — `NOT_OBSERVED`; no telemetry surface reached, and the contract excludes `thermal`/`temperature` from replay identity.
12. **`permitted_artifact_types` coverage for Gate-2 measurement artifacts** — `NOT_OBSERVED`: the list is currently `["source_manifest", "discovery_authorization"]`, so a Gate-2 measurement artifact owner/type is not yet declared; assigning one is a controller/policy decision.
13. **Real archive, protected media, provider, or cloud behaviour** — `NOT_OBSERVED` by design and by prohibition; no media, provider call, network egress, or cloud surface was touched.
14. **Certification status of this memo** — `NOT_OBSERVED`; lane output, not accepted evidence. Acceptance is the main controller's disposition (AGENTS.md rule 26).
