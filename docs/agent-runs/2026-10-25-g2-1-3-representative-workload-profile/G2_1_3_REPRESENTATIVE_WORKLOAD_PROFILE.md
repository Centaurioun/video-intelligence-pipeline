# G2.1.3 — Representative Workload Profile and Measurement-Readiness Specification

**Run ID:** `2026-10-25-g2-1-3-representative-workload-profile`
**Baseline:** `eaa90f3b984bae84f97f0cb229521378b24b7717` (branch `docs/g2-1-3-representative-workload-profile-20261025`)
**Scope:** documentation-only specification packet for WBS `G2.1.3` (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:178-181`). No archive enumeration/probing/reading, no model loading/download, no provider call, no Gate promotion, no mechanism adoption.
**Status:** `SPECIFIED_NOT_OBSERVED_FOR_REAL_SCOPE` — the synthetic-scope profiles and metric contract are frozen and digest-bound in committed evidence; every real-archive value remains `NOT_OBSERVED`.
**Not a promotion:** nothing here promotes `BR-1`, Gate-2, production readiness, or any queue/cache/ANN mechanism. The frozen `BR-1` decision remains valid only for the frozen synthetic run (WBS:23).

---

## 0. What this document decides, and what it refuses to decide

**Decides (synthetic scope, traceable to committed evidence):** the workload identity tuple, the profile catalogue `W0–W10`, metric ids/units/aggregation, the acceptance rule form, the failure-classification vocabulary, and the reproducibility requirements that any later Gate-2 workload — synthetic *or* authorized-local-real — must satisfy to produce admissible evidence.

**Refuses to decide (no authentic evidence exists):** any archive count, duration, byte total, codec mix, storage demand, operator concurrency, operator workflow duration, real-model throughput, cold/warm real latency, real index growth, real peak RSS, storage-hardware durability, or production SLO. These are recorded as `NOT_OBSERVED` with a reason and an owner-input request (see `OBSERVATION_INPUT_TEMPLATE.md` and `G2_1_3_GAP_REGISTER.md`).

**Consequence:** `G2.1.3` cannot be checked `[x]`. Its synthetic-closable halves (subitems 2 and 3) are *specified* here; subitem 1 (authentic archive facts) is a hard blocker owned by the Owner. See `G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md`.

---

## 1. Evidence classes and notation used here

Assertion-level classes (AGENTS.md item 6): `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a **status marker**, not a class: it means "no admissible observation exists in this repository at this baseline".

Row provenance markers used in this packet:

- `VERIFIED` — repository fact reproducible from committed content at the baseline (command or `file:line`/blob SHA given).
- `MEASURED-SYNTHETIC` — an executed, digest-bound synthetic observation (committed carriers; values quoted from carriers, never retyped).
- `OWNER-REPORTED` — a real-workload statement the Owner explicitly supplies later; **none exists yet**, so this packet contains zero rows of this class.
- `ASSUMED` — a planning assumption that must be verified before use; never admissible as a measurement.
- `NOT_OBSERVED` — no evidence; carries a reason and a required input.

All numeric values below are quoted from committed carriers at
`docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/` and the bundle manifest
(`evidence/BUNDLE_MANIFEST.json`, schema `gate2.synthetic-run-evidence-manifest.v1`, scope
`synthetic_generated_only`), not from the human-written run report — the report's §3B/§4 tables
disagree with the digest-bound carriers (see `lanes/independent-verification.md` D-1). A second,
independent verification lane reproduced the carrier values, the 28/28 manifest sha256 entries, the
six byte-identical journals and the identity digests (checks C1–C9 in that memo).

---

## 2. Evidence matrix

### A. VERIFIED repository facts (implementation surface)

| ID | Fact | Evidence |
| --- | --- | --- |
| A1 | The executed workload contract is fixed Python literals, not a loadable config: `WORKLOAD_ID gate2-synthetic-scale-v2`, `CONFIGURATION_ID gate2-synthetic-config-20261025-v2`, seed `20261025`, dimensions `jobs 6 / stages 4 / artifact_bytes 65536 / cost_units 400 / fault_position 2 / concurrency 1 / repetitions 3`, interruption `after_side_effect_before_completion`. | `src/gate2/runner.py:57-84` |
| A2 | Generic workload bounds: jobs `(1,100)`, stages `(1,20)`, artifact_bytes `(1,1_000_000)`, cost_units `(1,1_000_000)`, concurrency `(1,1)`, repetitions `(1,100)`; total artifact product refused above `8_000_000` B. | `src/gate2/workload.py:20-27`, `:58-59` |
| A3 | Payload is uniform random bytes of one size per stage; cost is linear `cost_units × (stage_index+1)`; jobs×stages is a complete rectangular grid; no media, duration, codec, resolution, bitrate or PTS field exists. | `src/gate2/workload.py:32-45`, `:129-148` |
| A4 | Identity digests are deterministic functions of config/dimensions/dependency shas; host facts, timings, RSS and disk sizes are explicitly **not** identity inputs. | `src/gate2/runner.py:651,666,688,734`, `src/gate2/workload.py:66-74`, `:117-126` |
| A5 | Nine preregistered bounds are **max-only**; `gate2.decision.decide` crosses a bound only when a value is `>` the bound; no lower bound, no SLO floor, no per-metric repetition count in the verified contract. | `src/gate2/decision.py:261`, `:24-43`; `src/gate2/verify.py:317-319` |
| A6 | Fault vocabulary: `FaultClass` a–m; `Capability` `HARNESSED`/`NOT_YET_HARNESSED`/`UNREACHABLE`; `UNREACHABLE={D,G}`, `NOT_YET_HARNESSED={B,C}`. | `src/gate2/faults.py:10-39` |
| A7 | The executed run evaluates **only** classes `H_INTERRUPTED_RECOVERY` and `E_REPEATED_IDEMPOTENCY_KEY`; both must be `PASS`/detected/HARNESSED for self-verification. | `src/gate2/runner.py:597-630`, `:1109-1118` |
| A8 | Durability is stdlib `fsync` on artifact file + parent dir and on journal append; `F_FULLFSYNC` is unavailable from the stdlib and is declared `NOT_OBSERVED`. | `src/gate2/runner.py:28-30`, `:320-336`, `:412-422` |
| A9 | Journal is fail-closed (`seq` must be prev+1, shape/phase closed, digests 64-hex, duplicate artifact/completion refused). Resume is a fresh `StageJournal.load` + fresh executor: state comes from the journal only. | `src/gate2/runner.py:356-410`, `:770-780` |
| A10 | The typed measurement API (`gate2.measure`, schema `gate2.measurement.v1`, `measurement_set_digest`) exists but the executed runner does **not** import or use it; carriers are hand-built JSONL rows. Two disjoint measurement layers. | `src/gate2/measure.py:51-146`, `schemas/gate2/measurement.json`, `src/gate2/runner.py:565-594` |
| A11 | `summarize()` offers n/min/median/max only; there is no percentile/interpolation API, so any p95/p99 must be computed by an explicitly stated convention. | `src/gate2/measure.py:121-138` |
| A12 | CLI surface is exactly `run`, `decide`, `verify`; no freeze/generation/recovery-replay/lease/bundle subcommand exists; `SAFETY` flags hard-coded false. | `src/gate2/cli.py:16-20`, `:178-205` |
| A13 | Four schema strings have no JSON Schema at this baseline: `gate2.synthetic-run.v1`, `gate2.synthetic-run-preregistration.v1`, `gate2.synthetic-workload.v1`, `synthetic-recovery-apparatus-v1`. The executed receipt is therefore validated only by `runner._self_verify` + tests, and cannot be consumed by `gate2 verify` (which requires the `f03-evidence.v2` envelope). | `git cat-file -e HEAD:src/gate2/protocol.py` fails; `lanes/source-implementation-audit.md` §7.5 |
| A14 | No Redis/ANN/vector-store/queue/cache dependency or import exists in `src/`; those names occur only as decision-mechanism strings and as prohibition text. | `git grep -nE "redis|annoy|faiss|hnswlib|celery|kafka|rq|diskcache" -- src/` → no match |
| A15 | `src/gate2`, `schemas/gate2`, `tests/gate2` are **unchanged** between evidence head `4453430a9` and this baseline; the committed evidence is still code-current. | `git diff --stat 4453430a9…HEAD -- src/gate2 schemas/gate2 tests/gate2` → empty |
| A16 | Resource-policy-v5 binds Gate-2 machine checks: `HEAVY_CPU` `ADAPTIVE_MEASURED_LEASE` initial 2 / calibrate 3 / fallback 1; no code-enforced lease broker exists (v5 compliance is claim discipline). | `src/gate2/verify.py:71-81`, `:186-239`; `docs/portfolio/portfolio-v1/resource-policy-v5.yaml:73-77` |

### B. MEASURED synthetic workload facts (frozen, digest-bound)

Shape: 6 jobs × 4 stages × 65,536 B = **1,572,864 B** payload per repetition; 3 repetitions; concurrency 1; fault schedule `[[0,2,2],[1,3,2],[2,1,2]]`; two independently recorded bundles (`run-v2`, `run-v2-confirmation`) at evidence head `4453430a9be0edd21d89ccaa389bd662f48219f6`, head tree `2a7423d5b643e9ab84f7a84ba67048afead15983`, source digest `a20ffdbb61311d95b97471ef4d41edeff41a2c7887c77b3974ba8ee5bfce14b2` (PR #161 merge `eb4603a0ad9a0409055b4f969d4a00704ecc0b42`).

| Metric | run-v2 carrier values | confirmation carrier values | Bound (max) |
| --- | --- | --- | --- |
| `fixture_generation_wall_time` ms | 178.02525 / 173.118959 / 174.831208 | 173.872375 / 170.37925 / 172.724417 | 30000 |
| `stage_execution_wall_time` ms | 8.662125 / 5.844167 / 5.757084 | (carrier-recorded; see bundle) | 30000 |
| `restart_recovery_wall_time` ms | 11.472125 / 5.746333 / 10.42075 | 11.184875 / 5.722333 / 10.719042 | 30000 |
| `peak_rss_bytes` | 42,532,864 | 44,433,408 | 200,000,000 |
| `disk_space_growth_bytes` | 1,579,263 ×3 | 1,579,263 ×3 | 8,000,000 |
| `artifact_integrity_mismatches` | 0 / 0 / 0 | 0 / 0 / 0 | 0 |
| `restart_duplicate_writes` | 0 / 0 / 0 | 0 / 0 / 0 | 0 |
| `restart_idempotent_replays` | 1 / 1 / 1 | 1 / 1 / 1 | 24 |
| `repeatability_digest_mismatches` | 0 | 0 | 0 |

Derived observations (descriptive only; the receipt itself labels them "not reproducible identity"): 6/6 jobs and 24/24 stages completed with `failure_outcomes: []`; stage latency n=75 min 0.044917 ms / median 0.210167 ms / max 2.93025 ms; stage throughput 2,770.68 / 4,106.66 / 4,168.78 stages·s⁻¹; artifact write throughput 181,579,462 / 269,133,993 / 273,204,977 B·s⁻¹; 72/72 artifacts re-hashed with 0 mismatches; 144 journal records; `duplicate_writes_total 0`, `idempotent_replays_total 3`; every repetition was interrupted after a durable artifact write and before the completion record, then resumed in a fresh executor from the journal only (`recovered_stages=1`, `repairs=0`).

Identity determinism: the three `journal.jsonl` files (6,399 B each) are byte-identical within and across both bundles; identity digests (`config a2e3e050…`, `workload ccb38bfd…`, `fixture b5a83917…`, `fault_schedule db283f36…`, `preregistration f4e04e1c…`, `decision b80c9ec5…`) are equal across both receipts, while `receipt_digest` differs (`c88f241e…` vs `58c86367…`) because it covers timestamps and observed values.

Historical synthetic bundles (`.orchestration/remaining-work/runs/H3-F03/measurement/metrics-001`, `metrics-003`) are **not comparable**: 4 jobs × 3 stages × 64 B = 768 B payload against an in-memory adapter, `peak_memory` `NOT_OBSERVED`, decision `BR-7`. 1,572,864 / 768 = **2,048×** payload difference. They remain historical context only.

### C. Owner-reported real workload facts

**None.** No accessible approved artifact in this repository states an Owner-observed archive count, duration, byte total, codec mix, storage demand, operator concurrency or operator workflow. Statements that look like archive facts are `EDITORIAL_INFERENCE` (for example "archive can be roughly 400 hours" at `docs/research/pre-astra/08-orchestration.md:22`) or historical design targets (the 400-hour planning premise in `Video_Intelligence_Pipeline_Raporu_v1.0.md`), and the 320,000-sample figure is arithmetic derived from that premise (`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md:174-176`), not an observation. They are recorded below as assumptions, never as measurements.

### D. Assumptions requiring verification

| ID | Assumption | Why it is not admissible yet | Verification route |
| --- | --- | --- | --- |
| D1 | A "representative" archive is on the order of hundreds of hours encoded as MP4/MOV H.264 or HEVC. | Design-era inference; no codec/container census exists. | Owner inventory block (W1). |
| D2 | Operator concurrency is effectively one person driving one pipeline session. | In-repo "concurrency" numbers are agent-orchestration quotas (resource-policy-v5), not operator usage. | Owner workflow block (W1). |
| D3 | Sampling density of 4.5 s per sample generalises beyond the single measured file. | n=1 pre-Astra pilot (`kolaj-1-uzun.mp4`, 265.333 s, 59 samples). | Owner-declared sampling policy + later authorized run. |
| D4 | Index size scales linearly with sample count. | Only 59 vectors (181,248 B) and a 320k-scale *synthetic* study exist. | W7 measurement on authorized inputs. |
| D5 | The recorded single host represents the eventual host. | One host only (Apple M5 Pro, 24 GiB, APFS). | Owner host declaration. |
| D6 | Stdlib `fsync` durability suffices for restart semantics. | Crash/power-loss durability unmeasured; `F_FULLFSYNC` `NOT_OBSERVED`. | Out of scope until authorized hardware observation. |

### E. NOT_OBSERVED real archive characteristics

Archive source count; total and per-file duration; total bytes; container/codec mix; resolution and frame-rate mix including VFR prevalence; audio stream mix; storage tiering and free-space requirement; dedupe group count; operator count/sessions/concurrency; operator workflow steps and their durations; cold and warm ingest/query latency on real media; index disk growth on real media; peak RSS on a real workload; real-model (MPS/SigLIP) throughput on the current pipeline; interruption/restart behaviour on real media; queue saturation or arrival-vs-service; provider/model behaviour; production performance; archive-scale reliability; storage-hardware flush beyond `fsync`. Reasons are recorded per field in `OBSERVATION_INPUT_TEMPLATE.md` and mapped to the gap register.

---

## 3. Workload identity model (proposed adoption, synthetic scope already frozen)

**I0 — Deterministic identity (never contains observations).** A workload instance is identified by the 10-tuple:
`workload_id`, `workload_digest`, `config_id`, `config_digest`, `fixture_digest`, `fault_schedule_digest`, `seed`, `dimensions`, `dependency_generation_shas(F01,F02)`, `resource_policy_projection`.

Frozen instance (synthetic): `gate2-synthetic-scale-v2` / `ccb38bfd…` / `gate2-synthetic-config-20261025-v2` / `a2e3e050…` / `b5a83917…` / `db283f36…` / `20261025` / `{6,4,65536,400,2,1,3}` / `{F01 345f9526…, F02 d8c42ba7…}` / v5 `HEAVY_CPU` projection.

**I1 — Run/attempt binding (recorded, not identity).** Every admissible run additionally records: `run_id`, `attempt_id`, `receipt_identity`, `head_sha`, `head_tree`, `merge_base_origin_main`, `worktree_clean`, `source_digest`, `started_at`/`finished_at`, `host_identity`, `evidence_state`. Changing code head never changes `I0`; it changes `I1`, which is why evidence must be *rebound* (commit `53d8a3c1d` is that rebinding operation) and why `gate2 run --expect-head` refuses a stale base.

**I2 — Real-scope extension (proposal only, not adopted).** For `scope=AUTHORIZED_LOCAL_REAL` add: `source_set_digest` = sha256 over a canonical ordered list of `{source_id, sha256, apparent_bytes}`; `sampling_config_digest`; `model_space_id`; `policy_authority_ref` (path under `docs/authorizations/`, never invented by a lane). These do not change `I0` semantics: identity stays a function of declared inputs.

**I3 — Rules.** (i) Any change of dimensions/seed/fault schedule creates a **new** `workload_id`; frozen ids are never edited in place. (ii) Timings, RSS, disk bytes, throughputs, replay/duplicate/mismatch counts and the disposition are observations and must never enter an identity digest. (iii) Host facts are recorded but are not identity inputs. (iv) A metric value must not be a decision label (`BR-*`, `C1..C7`, `T1..T9`); `gate2.measure` enforces this for the typed API and this rule extends by convention to carriers.

---

## 4. Workload profile catalogue

Each profile is a record: purpose → current status → frozen synthetic instance → proposed authorized-real instance → metrics → acceptance form. "Acceptance form" is one of `BOUND_MAX` (frozen max bound), `BOUND_UNFROZEN` (must be proposed then frozen in a preregistration *before* execution), or `DESCRIPTIVE_ONLY` (no acceptance claim).

### W0 — Frozen reproducibility profile (control)
Purpose: prove the measurement apparatus and identity digests are reproducible independent of media. Status `MEASURED-SYNTHETIC` (Section B). Synthetic instance: `gate2-synthetic-scale-v2`. Real instance: not applicable. Metrics: the nine frozen metrics + identity digests. Acceptance `BOUND_MAX`; additionally I0 digests must be identical across ≥2 independent bundles.

### W1 — Inventory / archive census profile
Purpose: establish the real corpus facts that make any later workload "representative". Status `NOT_OBSERVED` (no census artifact exists; verified absence). Synthetic instance: none — the fixture generator cannot express lengths, codecs or heterogeneous sizes (A2–A3). Real instance: `OBSERVATION_INPUT_TEMPLATE.md` block C (count, container/codec mix, bytes apparent vs allocated, duration statistics with sample size, resolution/fps/VFR mix, audio presence, dedupe groups, storage tier, operator count/concurrency/workflow durations). Metrics: `inventory.*`. Acceptance `DESCRIPTIVE_ONLY` until the Owner declares them; they become admissible facts under class `OWNER-REPORTED` only with an explicit approval artifact. **Hard blocker for G2.1.3 subitem 1.**

### W2 — Indexing / ingest profile
Purpose: throughput and capacity of building an index from an input set. Status: `MEASURED-SYNTHETIC` only for the stage-executor abstraction (24 stages in ≈5.8–8.7 ms is apparatus cost, not media cost — the payload is random bytes and no decode/model step runs); real ingest `NOT_OBSERVED`. Real instance: block D (items/run, batch, cold vs warm mode, wall time with n, items/min, CPU seconds, peak RSS, index bytes apparent/allocated, vector bytes, failure counts by reason, retries). Metrics: `ingest.*`. Acceptance `BOUND_UNFROZEN` for real; the apparatus-cost numbers must never be relabelled as media-ingest throughput.

### W3 — Retrieval / query profile
Purpose: query latency and result stability. Status `NOT_OBSERVED` for the current pipeline; the only real query evidence is the pre-Astra n=1 pilot (`kolaj-1-uzun.mp4`: 7 frozen queries, ≈2.57–3.07 s per seven-query process, 35/35 Top-5, 0 query-time ffprobe/ffmpeg), which is a different code path and must be cited as historical context only. Real instance: block E (query set id + digest, count, top_k, mode EXACT/ANN, latency stats with sample size, **stated quantile convention**, result digest, zero-result count, concurrent query count). Metrics: `query.latency_ms`, `query.result_digest`, `query.zero_result_share`. Acceptance `BOUND_UNFROZEN`. No ANN/approximate mode may be introduced before an exact-mode deficit is measured (Section 9).

### W4 — Interruption / resume profile
Purpose: prove restart recoverability from durable journal alone. Status `MEASURED-SYNTHETIC` (class H executed: interruption after side effect before completion; fresh-instance resume; `recovered_stages=1`, `idempotent_replays=1`, `duplicate_writes=0`, `repairs=0`; 72/72 artifacts re-hashed clean; tamper detection covered by `test_integrity_verification_detects_tampered_artifacts`). Real instance: block F. Metrics: `recovery.wall_time`, `recovery.recovered_units`, `recovery.idempotent_replays`, `recovery.duplicate_writes`, `integrity.mismatches`, `recovery.post_recovery_digest`. Acceptance `BOUND_MAX` for synthetic; `BOUND_UNFROZEN` for real. Real-media restart is **not** covered by the synthetic evidence.

### W5 — Cold-start profile
Purpose: first-use latency/capacity with no warm state. Status `NOT_OBSERVED` (no cold-start measurement exists; the synthetic restart starts with an empty output dir but a warm OS page cache and does not drop caches). Definition (required): cold = fresh process, no journal for the run, index output absent, OS cache state recorded (`DROPPED` / `WARM` / `UNKNOWN`); on macOS, dropping the unified buffer cache is not available to this apparatus, so an honest cold claim needs either a documented reboot/drop procedure or the label `UNKNOWN`. Metrics: `start.cold.*`. Acceptance `BOUND_UNFROZEN`.

### W6 — Warm-start profile
Purpose: repeat-work latency with existing index/journal. Status `NOT_OBSERVED`. Definition: warm = same or fresh process, index/journal present, OS cache `WARM`, labelled separately and **never averaged with W5**. Metrics: `start.warm.*`. Acceptance `BOUND_UNFROZEN`.

### W7 — Storage-growth profile
Purpose: bytes per item and index growth. Status `MEASURED-SYNTHETIC` only for artifact+journal growth: 1,579,263 B = 1,572,864 B payload + 6,399 B journal (3 × 48 fsynced records), measured both as apparent `st_size` sum and (separately) as allocated `st_blocks×512`; APFS CoW/compression divergence is a recorded caveat. Real instance: block H. Metrics: `storage.payload_bytes`, `storage.index_growth_apparent`, `storage.index_growth_allocated`, `storage.journal_bytes`, `storage.growth_per_item`, `storage.growth_per_hour`, `storage.free_bytes_delta`. Acceptance `BOUND_MAX` (synthetic 8,000,000 B) / `BOUND_UNFROZEN` (real).

### W8 — CPU / MPS memory profile
Purpose: resource envelope per workload unit. Status: CPU `MEASURED-SYNTHETIC` via `resource.getrusage(RUSAGE_SELF).ru_maxrss` = 42,532,864 B (run-v2) / 44,433,408 B (confirmation) including interpreter baseline; the fixture is CPU-only. **MPS is `NOT_OBSERVED`**: no model is loaded, and `MODEL_MPS` work additionally requires an already-authorized local model runtime with `model_download_for_calibration_authorized: false`. Real instance: block I. Metrics: `process.peak_rss`, `process.cpu_user`, `process.cpu_system`, `model.resident_bytes`, `mps.device_memory`. Acceptance `BOUND_MAX` (synthetic 200,000,000 B) / `BOUND_UNFROZEN` (real/MPS). Note macOS `ru_maxrss` is **bytes**; `RUSAGE_CHILDREN` is a max-over-all-reaped-children and must be isolated or baseline-subtracted.

### W9 — Cache-behaviour profile
Purpose: justify or refute the need for any cache layer. Status: `cache_layer_present: false` (A14); repeated-work share unmeasured; no cache deficit exists. Real instance: block J (repeated-work share, identical idempotency-key count, repeated-work seconds, `measured_deficit_ref` empty unless a preregistered bound was exceeded). Metrics: `cache.repeated_work_share`, `cache.repeated_work_seconds`. Acceptance `DESCRIPTIVE_ONLY` until a deficit is measured; a cache may only be proposed against the measured pattern defined in `src/gate2/decision.py` (repeated identical idempotency keys exceeding a preregistered share). **Do not pre-select a cache.**

### W10 — Recoverability / failure-classification profile
Purpose: classify failure modes and decide whether a mechanism is warranted. Status `MEASURED-SYNTHETIC` for H and E only; other classes harnessed at API level but not executed; B/C not harnessed; D/G/L structurally unreachable. The decision for the frozen run is `BR-1` (`NO_DEFICIT_OBSERVED`) with `production_eligible=false`, `gate_promotion=false`, `mechanism_adopted=false` for all nine mechanisms. Real instance: block K. Metrics: `failure.class_attempted`, `failure.detection`, `failure.disposition`. Acceptance: a deficit class may be claimed only if its metric crosses a **preregistered** bound, and a mechanism may be proposed only if `MECHANISM_BY_CLASS` maps the class (C2/C3/C4/C5/C6 map; **C1 and C7 map to no mechanism** — a known limitation, so a pure capacity or observability deficit currently cannot adopt anything).

---

## 5. Acceptance metrics, units and aggregation

**Metric record shape (proposed, aligned with `gate2.measurement.v1`):** `metric_id`, `unit`, `aggregation`, `repetitions`, `bound {kind: max, value}`, `bound_origin` (`FROZEN_PREREGISTRATION` | `PROPOSED_UNFROZEN`), `evidence_class`, `derivation` (method in prose), `status` (`MEASURED` | `NOT_OBSERVED` + reason).

| Metric ID | Unit | Aggregation | Min repetitions | Bound form | Status at baseline |
| --- | --- | --- | --- | --- | --- |
| `fixture.generation_wall_time` | ms | per repetition, reported as distribution | 3 | max 30000 | MEASURED-SYNTHETIC |
| `stage.execution_wall_time` | ms | per repetition | 3 | max 30000 | MEASURED-SYNTHETIC |
| `recovery.restart_wall_time` | ms | per repetition | 3 | max 30000 | MEASURED-SYNTHETIC |
| `process.peak_rss` | bytes | single sample per run | 1 | max 200000000 | MEASURED-SYNTHETIC |
| `storage.disk_growth` | bytes | per repetition | 3 | max 8000000 | MEASURED-SYNTHETIC |
| `integrity.artifact_mismatches` | artifacts | total | 3 | max 0 | MEASURED-SYNTHETIC |
| `recovery.duplicate_writes` | writes | total | 3 | max 0 | MEASURED-SYNTHETIC |
| `recovery.idempotent_replays` | replays | total | 3 | max 24 (jobs×stages) | MEASURED-SYNTHETIC |
| `repeatability.digest_mismatches` | digests | total | 1 | max 0 | MEASURED-SYNTHETIC |
| `ingest.items_per_minute` | items·min⁻¹ | median over ≥3 runs | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `ingest.wall_time` | ms | distribution | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `ingest.cpu_seconds` | s | median | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `query.latency` | ms | p50/p95 with **stated convention** | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `query.result_digest` | sha256 | per query set | 2 | equality | NOT_OBSERVED |
| `start.cold.*` / `start.warm.*` | ms / bytes | separate ids, never averaged | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `storage.index_growth` | bytes | median | 3 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `model.resident_bytes` / `mps.device_memory` | bytes | single sample | 1 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `cache.repeated_work_share` | ratio | descriptive | 2 | PROPOSED_UNFROZEN | NOT_OBSERVED |
| `failure.detection` | boolean | per fault class | 1 | expected true for harnessed | MEASURED-SYNTHETIC (H,E) |

**Acceptance rules.**
1. A metric crosses only when its value is `>` its declared `max` bound (current contract). No lower-bound/SLO claims are currently enforceable; a minimum-throughput or freshness objective therefore cannot be accepted today.
2. `PROPOSED_UNFROZEN` values are **targets**, not measurements. Before execution the bound must be moved into a preregistration with a stated origin (Owner budget, prior measurement, or standards citation); until then any observed value is descriptive and closes nothing.
3. `BOUND_MAX` values in force for the synthetic profile are exactly the nine in `run-v2/preregistration.json`; they may not be relaxed after a run.
4. Distribution claims require ≥2 (prefer ≥3) independent identical-spec repetitions; n=1 is descriptive only, and `summarize()` reports `is_distribution=false` for it.
5. Units are frozen per metric: times in **ms** for run/stage/recovery (as frozen), CPU time in **s**, bytes in **B**, ratios unitless. Changing a unit requires a new `workload_id`/preregistration; never convert in place.
6. A single "accepted" metric must carry unit, derivation, aggregation, repetition count, bound and evidence class. A disposition label (`BR-*`) can never stand in for a measurement (A10/measure.py:16-19).
7. `NOT_OBSERVED` is recorded with a reason; it is never encoded as `0`, `null`-without-reason, or an owner guess.

---

## 6. Failure classification and reproducibility requirements

### 6.1 Vocabulary (do not invent synonyms)

- **Fault classes (a–m):** A before-stage-start; B during-attempt*; C partial-artifact*; D retry-failed-job (unreachable); E repeated-idempotency-key; F restart-reconstruction; G projection-rebuild (unreachable); H interrupted-recovery; I corrupt-at-rest; J post-success-invalidation; K identity-drift; L concurrent-writer (structurally unreachable at concurrency 1); M referential-divergence. `*` = not yet harnessed.
- **Deficit classes:** C1 capacity, C2 latency, C3 durability, C4 concurrency, C5 recovery-time, C6 failure-amplification, C7 observability. Mechanism mapping: C2→scheduler, C3→persistence, C4→lease, C5→retry-backoff, C6→queue; **C1, C7 → none**.
- **Dispositions:** BR-1 no-deficit-observed, BR-2 run-invalid-policy-or-identity, BR-3 protocol-invalid, BR-4 deficit-not-reproduced, BR-5 classification-ambiguous, BR-6 no-mechanism-mapped, BR-7 insufficient-observability, BR-8 mechanism-eligible-for-later-evaluation, BR-9 precondition-unmet.

### 6.2 Synthetic-case coverage map (what the frozen profile actually exercises)

| Area | Covered by frozen run | Not covered |
| --- | --- | --- |
| Interruption after durable write, before completion | H (executed, PASS) | crash/power-loss, hardware flush |
| Repeated idempotency key / idempotent replay | E (executed, PASS) | concurrent duplicate submission (L needs concurrency>1) |
| Artifact integrity at rest | re-hash of 72 artifacts, 0 mismatches | corrupt-at-rest I, identity-drift K as executed scenarios |
| Journal reconstruction | fresh executor from journal only | product journal/DB recovery (no adapter shipped) |
| Scale/heterogeneity | rectangular 6×4 grid, uniform 65,536 B | heterogeneous sizes/durations/codecs, DAG stages, >1 MiB payload |
| Resource envelope | CPU peak RSS, apparent disk bytes | MPS/GPU, multi-host, contention, thermal state |

### 6.3 Reproducibility requirements (binding for any later Gate-2 workload)

- **R1 Identity before observation.** Preregister workload/config/fault/identity digests and every bound before execution; a post-hoc bound is inadmissible.
- **R2 No in-place semantics edit.** Any dimension/seed/fault change is a new `workload_id`.
- **R3 Dual-bundle execution.** Executed evidence requires ≥2 independently recorded bundles at the same evidence head; distributions require ≥3 repetitions.
- **R4 Carrier-first.** Every metric value lives in a raw carrier with sha256; a bundle manifest lists files, sizes and digests.
- **R5 Report derives from carriers.** Human-readable tables must be generated from carriers; the existing report/carrier disagreement is exactly the defect R5 prevents — run-v2 fixture `187.3550` vs carrier `178.02525` ms; peak RSS `42,762,240` vs `42,532,864` B; confirmation peak RSS `42,352,640` vs `44,433,408` B; stage-throughput `2,971/3,821/3,382` vs `2,770.68/4,106.66/4,168.78` stages·s⁻¹; write-throughput `194.7/250.4/221.7 MB·s⁻¹` vs `181,579,462/269,133,993/273,204,977 B·s⁻¹`; stage-latency max `≈0.92` vs `2.93025` ms; RSS-before `42,647,552` vs `42,401,792` B. Cite carriers, never the report.
- **R6 Provenance binding.** Record `head_sha`, `head_tree`, `merge_base_origin_main`, `worktree_clean`, `source_digest`; refuse a stale `--expect-head`.
- **R7 Host recorded, never identity.** Host identity and evidence state are recorded per run; they never change `I0`.
- **R8 Observed never identity.** Wall times/RSS/disk/throughput/disposition stay out of identity digests.
- **R9 Determinism check.** Same code+config+seed ⇒ identical fixture/journal/identity digests across independent invocations (wall-clock excluded).
- **R10 Labelled start states.** Cold and warm are separate ids; state the quantile convention; never average across them; OS cache state `UNKNOWN` must be declared.
- **R11 `NOT_OBSERVED` discipline.** Every unmeasured field appears with a reason, and stays listed after a partial measurement.
- **R12 Re-binding.** After any code change, evidence must be rebound to the new head (a rebinding commit like `53d8a3c1d`), preserving the original bundle; historical bundles keep their original base SHA and stay non-comparable across payload changes.

---

## 7. Measurement-readiness gates

| Gate | Ready now? | Conditions |
| --- | --- | --- |
| M1 — re-run the frozen synthetic workload | **READY** (synthetic authority already granted for this scope) | recorded host, repository project venv (`.venv`, CPython 3.14.9, pytest 8.3.3; the isolated docs worktree has no `.venv`), `PYTHONPATH=src:experiments:scripts`, `gate2 run --out … --expect-head <sha> --discard-artifacts`; expect the `I0` digests above and a `BR-1` disposition. Test surface confirmed green at this baseline: `pytest tests/gate2 -q` → 829 passed in 20.00 s. |
| M2 — optional synthetic scale-up (e.g. jobs 20, ≤8 MB total) | CONDITIONAL_OWNER_REQUEST | still synthetic-only, still ≤ `8_000_000` B product and `concurrency=1`; produces a second synthetic point, not representativeness. Not required by G2.1.3. |
| M3 — bounded authorized-local real workload (G2.2.2) | NOT_READY | the 8-item checklist: authorized owner-designated already-local non-protected inventory; immutable source identity/no-follow/digest; accepted host+storage; frozen V1 provenance; fresh `A`; bounded v5 lease window; real-scope metric extension as proposal; written cold/warm + quantile + attempt-preservation rules. |
| M4 — MPS/model workload (G2.2.3) | NOT_READY | requires `G1.4` + `G2.2.2` + a fresh `A`; model download is not authorized (`MODEL_MPS.model_download_for_calibration_authorized: false`). |
| M5 — concurrency / multi-executor / queue-saturation | NOT_READY | `concurrency` is bounded `(1,1)` in the frozen generator (A2). Widening it is a **code capability change**, not a documentation act, and no measured deficit justifies it. |

---

## 8. Which G2.1.3 subitems can be closed now

| Subitem (WBS:179-181) | Verdict | Basis |
| --- | --- | --- |
| (1) Capture expected archive counts, lengths, codec variety, storage, concurrency, operator usage | **NOT CLOSABLE** — `NOT_OBSERVED`, owner input required | No census artifact exists; all candidate statements are editorial/derived; W1 blocked. |
| (2) Specify indexing, query, interruption, resume, repeatability, cache and failure workloads | **SPECIFICATION COMPLETE for synthetic scope; PROPOSED for real scope** | Sections 4–6 + coverage map; it is a specification, not a measurement, and does not make the parent closable. |
| (3) Freeze accepted metrics and workload identity without inventing representative statistics | **SYNTHETIC FREEZE EXISTS (PR #161); real-scope freeze NOT POSSIBLE** | Section 3 + Section 5; "accepted" remains an Owner/integration-controller act, and inventing archive numbers is explicitly refused. |

**Parent `G2.1.3` verdict:** stays `[ ]`. Recommended annotation (wording in `G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md`): `PARTIAL (synthetic profile only): …; real archive counts/lengths/codecs/storage/operator concurrency remain NOT_OBSERVED and require owner-provided inventory.` No checkmark, no `[~]`, no "representative" claim.

---

## 9. Prohibited and conditional architecture (do not pre-select)

No Redis, ANN/FAISS/vector DB, remote queue, daemon, distributed scheduler, cache service or lease broker is justified. Evidence: `src/` has no such dependency (A14); every mechanism is `adopted=false eligible=false` in both committed bundles; the decision engine requires a *measured, preregistered* deficit before a mechanism can even be eligible (C2/C3/C4/C5/C6 only; C1/C7 map to nothing); and mechanism adoption is barred by `.orchestration/remaining-work/prompts/H3-F01/core.md:130`, H3-F02:134, H3-F03:137 and WBS:23. This packet requests **no** architecture change. A future request must name the measured class, the preregistered bound it crossed, the profile that produced the crossing, and the disposition `BR-8`.

---

## 10. Unresolved inputs and the smallest next READY task

**Unresolved owner inputs (blocking):** W1 inventory block (counts, durations, bytes, codec/resolution/fps/VFR mix, audio, dedupe, storage tier) and operator-usage block (operator count, sessions/day, max concurrency, workflow steps with typical durations); plus an explicit approval artifact for whatever subset is declared, and a host declaration for any later execution host.

**Smallest next READY task:** Owner completes the `OBSERVATION_INPUT_TEMPLATE.md` **W1 inventory + operator blocks** for an already-local, non-protected, owner-designated subset (no enumeration performed by an agent). That single input converts the two hard blockers (G-01, G-02) into admissible `OWNER-REPORTED` facts and is the prerequisite for every `PROPOSED_UNFROZEN` bound in Section 5. Repo-side, nothing else is required for `G2.1.3` beyond this packet; `G2.2.2` remains `NOT_READY` until the 8-item checklist (M3) is satisfied.

**Cheap, already-authorized side check (optional, ~2 minutes):** re-run the frozen synthetic workload (`M1`) at the recorded host to confirm the `I0` digests and `BR-1` still reproduce on current main — useful only as apparatus regression, not as new representativeness evidence.

Cross-references: `G2_1_3_GAP_REGISTER.md`, `G2_1_3_WBS_CHECKBOX_RECOMMENDATIONS.md`, `OBSERVATION_INPUT_TEMPLATE.md`, `SIX_CYCLE_REFINEMENT.md`, `lanes/*.md`.

---

## 11. Verification performed on this packet

Independent verification lane: `lanes/independent-verification.md` (status `INDEPENDENT_VERIFICATION_WITH_DISCREPANCIES`; 8 PASS / 1 FAIL, the FAIL being the pre-existing report-vs-carrier defect this packet records as G-12, not a claim in this packet).

| Check | Result |
| --- | --- |
| Commit ancestry / provenance (`4453430a9` ancestor of `eaa90f3b9`; clean worktree; only the new run dir untracked) | PASS |
| Manifest integrity: 28/28 sha256 + byte counts across both bundles | PASS |
| Identity determinism: 6 journals sha256 `1256bbf7…`, 6,399 B, 48 records, zero time-like keys; identity digests equal across bundles, `receipt_digest` differs | PASS |
| Carrier values vs report §3B/§4 | FAIL (report defect; carriers/receipts/manifest internally consistent — recorded as G-12) |
| Four schema ids absent from `schemas/`; `HEAD:src/gate2/protocol.py` absent | PASS |
| No Redis/ANN/queue/cache imports; no root `pyproject.toml` | PASS |
| No archive inventory artifact presenting real counts as `MEASURED` | PASS (bounded `docs/` search) |
| `pytest tests/gate2 -q` via the project venv | PASS — 829 passed in 20.00 s |
| OBSERVATION template parity: 117 field ids in markdown = 117 flattened YAML paths; YAML parses (Ruby Psych 3.1.0, `PARSE_OK groups=12`; PyYAML absent, nothing installed); no `0`/`false`/example placeholders; no `docs/authorizations/*` created | PASS |

No archive enumeration/probing/reading, no model loading/download, no provider call, and no modification of `schemas/`, `src/`, `tests/`, the WBS, frozen contracts, or the Owner backup occurred in producing this packet. Nothing here was executed beyond read-only inspection and the existing test suite.
