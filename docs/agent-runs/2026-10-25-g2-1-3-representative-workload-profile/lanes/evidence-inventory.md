# Lane — Evidence Inventory for a Gate-2 Representative Workload Profile (G2.1.3)

- Lane: `g2-1-3-evidence-inventory` (READ-ONLY; only this file written).
- Date: 2026-10-25 (Europe/Istanbul).
- Worktree: `.agents/worktrees/docs/g2-1-3-representative-workload-profile-20261025`
  branch `docs/g2-1-3-representative-workload-profile-20261025`, HEAD `eaa90f3b984bae84f97f0cb229521378b24b7717`.
- Purpose: exhaustive catalogue of existing workload / performance / measurement / benchmark /
  reliability artifacts that could support a Gate-2 representative workload profile. Catalogue only;
  no design, no writes outside this file, no network, no archive/media/model access.
- Evidence classes follow `AGENTS.md:6` exactly: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
  `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is recorded only as an
  availability/status condition, never as a class.
- G2.1.3 acceptance text being audited: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:178-181`
  — "Capture expected archive counts, lengths, codec variety, storage, concurrency and operator
  usage", "Specify indexing, query, interruption, resume, repeatability, cache and failure
  workloads", "Freeze accepted metrics and workload identity without inventing representative
  production statistics". All three boxes are unchecked on this base.

---

## 1. Evidence artifact table

Legend for "carrier": a committed machine-readable artifact (raw JSON / journal / manifest /
receipt) that another party can re-read and re-digest, as distinct from a prose memo.

### 1.1 Gate-2 synthetic run-v2 bundle (PR #161) — the primary current workload evidence

Directory: `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/`
(+ `run-v2-confirmation/`, + `evidence/BUNDLE_MANIFEST.json`).
Bundle identity: `schema=gate2.synthetic-run-evidence-manifest.v1`, `scope=synthetic_generated_only`
(`BUNDLE_MANIFEST.json` top-level keys `bundles/note/schema/scope`; `note` states payload bytes were
verified in-run then discarded, 149 lines).

| Identity digest | run-v2 | run-v2-confirmation |
|---|---|---|
| `head_sha` | `4453430a9be0edd21d89ccaa389bd662f48219f6` | same |
| `head_tree` | `2a7423d5b643e9ab84f7a84ba67048afead15983` | same |
| `source_digest` | `a20ffdbb61311d95b97471ef4d41edeff41a2c7887c77b3974ba8ee5bfce14b2` | same |
| `config_digest` | `a2e3e050ee6663d6259f12eae2c23e9c201537e7d239c3468067ea6461c283fb` | same |
| `workload_digest` | `ccb38bfd2b1a46a3df51cd56b1186b753b7ee938073bcb3785b3dd5b329abcf7` | same |
| `fixture_digest` | `b5a8391774e428686cfeab55be5c33d2ebd8bde1500076b48528ef307a14fe4b` | same |
| `fault_schedule_digest` | `db283f36d3210c190db2981eb997261f5925f6afee52cc6a3e4a7dc3f2c3548e` | same |
| `preregistration_digest` | `f4e04e1c2204ff3c14f2cab6830514625559d95331ba1360ae89d055caea67e1` | same |
| `decision_digest` | `b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859` | same |
| `decision_disposition` | `BR-1` | `BR-1` |
| `receipt_digest` | `c88f241e6589c19b9c1440d648d4651b00fc7747b810e638db734747fb9e0ef3` | `58c86367bb31ac0adf4b61d7d38d8b46463868d88bc7984c45f53434f5b857b0` |

Per-file carriers (both bundles carry all 14 files; `BUNDLE_MANIFEST.json` `bundles.<name>.files`):

| file | bytes | sha256 (run-v2) | confirmation |
|---|---|---|---|
| `evidence/artifact_integrity_mismatches.raw.json` | 278 | `5a4772e0e618e4d062faead2f41262271596c7a76dd330bc3a3035b4f43de811` | identical |
| `evidence/disk_space_growth_bytes.raw.json` | 266 | `5155639bb70fce90e22331d7d88ff3d9db8f60a6eed824016c012b42d0de9163` | identical |
| `evidence/fixture_generation_wall_time.raw.json` | 304 | `2554e652228b71e992838ad95329d72341442003e4e67334857ff33d6133a251` | differs `7eb7b6a06b48d508224ec70349d3c7af3fcfb8b0451ce18668b06d9f1bf69ec3` |
| `evidence/peak_rss_bytes.raw.json` | 82 | `f54b49c6cf84c39e20e0cc24a02860313875b3380292a5a5cd94acf4004d7ec2` | differs `5551a5b0dc07e198b746019db7a5211bb9ebd28cafb7b1fadf1bec65a98cf5d4` |
| `evidence/repeatability_digest_mismatches.raw.json` | 94 | `56641a0986383a7390a2cec261f9e1e8c69943c4fdeb027372ca03707f21b1f4` | identical |
| `evidence/restart_duplicate_writes.raw.json` | 254 | `310de1c9b4971be5688c52ed402949979048b9521a55044ab77c86680b3721ea` | identical |
| `evidence/restart_idempotent_replays.raw.json` | 278 | `4a743ad5ca2771a1cb1afca455398f173b07e13c2c945a2eba6740ee943db14b` | identical |
| `evidence/restart_recovery_wall_time.raw.json` | 294 | `92272116611f0ff7e001d829c0ee52efd133dbc731c274ca0a926e623bfe4970` | differs `41cef042de17ec61b2a96adfcb563ad1604abfd2a24da2f9731850199e7a4d69` |
| `evidence/stage_execution_wall_time.raw.json` | 290 | `fef31450aeecc63956392c78db283a6e514be31030aa0276ebdd765e78d97873` | differs `5cd84c46f602696b34f8323b7d48fc0f6db1faab087c559298dcf162be8fdc44` |
| `preregistration.json` | 4496 | `340ea19e08a0bcd8961d36b4e4815d30d9bf53a4f0fd3925dfa600ed2176b1c7` | identical |
| `receipt.json` | 59690 | `f5943dab17ffe03fe054c54117fea3d56ef5b9e5d9feb67a3887678b85a6d5fe` | differs `527651b2af7b87668afc382eb96f39e8f4a86430931460c5a3460597c8e7dc68` |
| `repetitions/rep-1/journal.jsonl` | 6399 | `1256bbf76220d07202b8287795fa719601169c95d6362a1350e57eef9de3063a` | identical |
| `repetitions/rep-2/journal.jsonl` | 6399 | same sha as rep-1 | identical |
| `repetitions/rep-3/journal.jsonl` | 6399 | same sha as rep-1 | identical |

What it records (all `MEASURED`, local synthetic, host-bound):
- Frozen workload `gate2-synthetic-scale-v2` / `gate2-synthetic-config-20261025-v2`, seed `20261025`,
  dims `jobs=6, stages=4, artifact_bytes=65536, cost_units=400, fault_position=2, concurrency=1,
  repetitions=3`, `artifact_bytes_total=1572864`, interruption `after_side_effect_before_completion`,
  fault schedule `[[0,2,2],[1,3,2],[2,1,2]]`
  (`gate2-reliability-execution-report.md:47-56`; mirrored in `run-v2/preregistration.json`).
- 9 preregistered metrics with bounds, executed on a real local filesystem, artifacts 65,536 B written
  then discarded (`gate2-reliability-execution-report.md:286-288`).
- Raw carrier values, run-v2 (verbatim from the 9 files):
  - `fixture_generation_wall_time`: 178.02525 / 173.118959 / 174.831208 ms
  - `stage_execution_wall_time`: 8.662125 / 5.844167 / 5.757084 ms
  - `restart_recovery_wall_time`: 11.472125 / 5.746333 / 10.42075 ms
  - `peak_rss_bytes`: 42,532,864 B (one repetition)
  - `disk_space_growth_bytes`: 1,579,263 B × 3
  - `artifact_integrity_mismatches`: 0 / 0 / 0
  - `restart_duplicate_writes`: 0 / 0 / 0
  - `restart_idempotent_replays`: 1 / 1 / 1
  - `repeatability_digest_mismatches`: 0
- Receipt-derived descriptive observations (`run-v2/receipt.json` `derived_observations`):
  `artifact_write_throughput_bytes_per_second` 181,579,462 / 269,133,993 / 273,204,977 B/s;
  `job_completion` 6/6 with `failure_outcomes: []`; `stage_latency_ms_all` n=75, min 0.044917,
  median 0.210167, max 2.93025 ms; `stage_throughput_stages_per_second`
  2770.6827 / 4106.6588 / 4168.7771. These are explicitly labelled
  "single local observations … not reproducible identity".
- Integrity/source binding (`run-v2/receipt.json`): 72 artifacts verified, 144 journal records,
  0 mismatches, `idempotent_replays_total=3`, `duplicate_writes_total=0`,
  `worktree_clean=true`, `source_file_count=10`, `merge_base_origin_main=fe2e5352a284f0ce39012eb42f062cd3a47681e2`.
- Confirmation run differs only in the five observation-bearing files above and `receipt.json`;
  all identity digests and all three 6,399 B journals are byte-identical (see table), so the
  *observation* is non-deterministic while the *identity* is reproducible. The three rep journals
  are byte-identical to each other, i.e. the journal carries no wall-clock/timing field.
- Environment recorded in receipt: `concurrency=1`, `cpu_count=15`, `machine=arm64`,
  `macOS-27.0.1-arm64`, `CPython 3.14.9`, perf_counter resolution `4.1667e-08 s`,
  `durability_note="stdlib fsync only; F_FULLFSYNC / storage hardware flush NOT_OBSERVED"`.
- `not_observed` list in receipt: archive reliability, archive scale, protected media,
  provider/model behavior, production performance, storage hardware flush beyond fsync.

| Path | What it records | Class | Carrier present? | SHA binding | Comparable to what |
|---|---|---|---|---|---|
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/` (14 files) | executed synthetic filesystem workload, 9 metrics, 3 repetitions, fault+recovery | `MEASURED` (local synthetic) | yes — 9 raw JSON + preregistration + receipt + 3 journals | `BUNDLE_MANIFEST.json`; head `4453430a9`; `receipt_digest c88f241e…` | metrics-003 (same generator family, different dims); NOT comparable to real archive |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2-confirmation/` (14 files) | independent second invocation of the same frozen inputs | `MEASURED` | yes | `receipt_digest 58c86367…`; identity digests equal run-v2 | run-v2 (cross-invocation repeatability) |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/BUNDLE_MANIFEST.json` | file-level sha256 + identity digests for both bundles; `scope=synthetic_generated_only` | `MATCHED` (identity binding, not an observation) | yes (it is the manifest) | self; 149 lines | any consumer needing to re-verify the bundle |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md` (302 lines) | narrative report, §3B metric table, WBS recommendation | `MEASURED` claims + `EDITORIAL_INFERENCE` recommendations | prose; §3B table does **not** reproduce committed carriers (see §2.4) | none (not digested) | run-v2 |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/baseline-current-base.md` (119 lines) | metrics-003-dimension reproduction at `fe2e5352` (2 invocations), historical-vs-current comparison | `MEASURED` | memo only; **no** committed raw JSON for the two reproduction invocations | none | metrics-003 |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md` (104 lines) | host/OS/APFS/runtime identity, measurement primitive limits, lease verdict, G2.2.2 prereq checklist | `MEASURED` (host commands recorded) | memo with literal command output; **no** raw host probe file | none | any future local measurement |
| `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/existing-execution-paths.md` (22,175 B) | source audit of decide()/carrier binding and the shipped bundle's BR-7 | `EDITORIAL_INFERENCE` (code audit) | cited source lines | references `src/gate2/decision.py` | source contract, not measurement |

### 1.2 Historical synthetic bundles under `.orchestration/`

Enumerated with `git ls-files '.orchestration/' | grep -i measurement` → **exactly two measurement
directories**: `metrics-001` and `metrics-003` (`metrics-002` is not in this worktree; the
convergence report marks it "not taken": `GATE2_CONVERGENCE_REPORT.md:58` — "PR #122 evidence
(`metrics-002`) … **not taken** (stale generation, stale fingerprints, v1 envelope)").

`metrics-003` — `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/` (18 files):
`configuration.json`, `evidence.json`, `expected-contract.json`, `fault-refusal.json`,
`fixture_generation_wall_time.raw.json`, `generation.json`,
`idempotent_duplicate_applications.raw.json`, `measurement.json`, `preregistration.json`,
`restart_recovery_wall_time.raw.json`, `workload-identity.json`,
`checkpoints/repetition-1.json`, `checkpoints/repetition-2.json`,
`refusal-apparatus/{invalid-crash,partial,refused-receipt,tampered}.json`.

- Workload: `jobs=4, stages=3, artifact_bytes_per_stage=64, concurrency=1,
  cost_units_per_first_stage=5, fault_position=1, repetitions=2, seed=20261024`,
  generator `gate2.workload.generate`, recovery `gate2.recovery.RecoveryHarness`,
  base `17edacbe64983ae284f09a8386377200bf538ec3` (`configuration.json`).
- Class: `MEASURED` for fixture generation / restart recovery / idempotent applications;
  `NOT_OBSERVED` (status, `reason_code: SOURCE_UNAVAILABLE`, carrier null) for `peak_memory`.
- Values: `fixture_generation` 0.135 / 0.101041 ms; `restart_recovery` 1.097417 / 1.026208 ms;
  `idempotent_duplicate_applications` 1.0 / 1.0 (`measurement.json`,
  `metrics_summary`-equivalent rows). `security_verification.verified=true`,
  `declared_measured_without_observation=["peak_memory"]`.
- Decision: `decision_disposition=BR-7` ("one or more preregistered metric carriers are absent"),
  all 9 mechanisms `adopted=false eligible=false`, `gate_promotion=false`,
  `production_eligible=false` (`measurement.json`).
- Identity: `schema=h3-f03.measurement-receipt.v3`, workload_digest
  `94046d37240747bf0312f3d8b047b27f1fa8b735b542f17445c54f8f750ee96e`; preregistration
  `config_id=h3-f03-config-20261024-003`, config digest
  `f89fe558f878bb3314c81024412b9b631aa490cbc6c8bcf7b7e2a15b6aeda7ce`,
  `run_id=h3-f03-20261024-003`, attempt-003, `freeze_digest`
  `bf03eb12d28960f53c7c5327200cf0d93a2f539f8bdcb7d20a04c0fbf2eb1d6c`.
  Candidate `d8c42ba7c276e8df86991904efaf0dc09ed5fd01` (tree
  `720459d545f387688bd1eae1c9a5656d39b75aee`), dependency generations F01
  `345f9526d54f4fbd582c15f4b0f613bc8ab3996e`, F02 `d8c42ba7c276e8df86991904efaf0dc09ed5fd01`
  (preregistration + `generation.json`).
- Carrier gap: the two `checkpoints/*.json` are in-memory adapter checkpoints; the fixture is
  never written to disk (`baseline-current-base.md:110-116`), so no disk-growth/throughput carrier exists.

`metrics-001` — `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/` (5 files):
`fixture_generation_wall_time.raw.json`, `idempotent_duplicate_applications.raw.json`,
`measurement.json`, `preregistration.json`, `restart_recovery_wall_time.raw.json`.

- Schema `h3-f03.measurement-receipt.v1`, `scope=synthetic_generated_only`, same 4×3×64 B shape,
  seed `20261007`, 2 repetitions, deps F01 `cf8567cbbba321e79059b5e029e58c326dee9d01` /
  F02 `83bfb1732e18d58688a008fae27785c9f6c6e4ee`; workload_digest
  `c585c1e8fa397ebc011998d4775f79ebbd0cfe032fa7bbcbfc1e5c79a19a02bd`.
- Values: fixture_generation min 0.120709 / max 0.1365 ms; restart_recovery min 1.0045 / max 1.44875 ms;
  duplicate applications 1/1. `peak_memory` and `materialization_latency` NOT_OBSERVED.
  `attempt4_values_used_as_current_evidence=false`; `corrections` records an F01 expected-tree
  transcription fix, i.e. the bundle is a v1 envelope with a recorded correction.
- `decision_disposition="measurement evidence only; no mechanism disposition made in this lane"`.

### 1.3 Real-media measured artifacts (pre-Astra pipeline, not the current Gate-2 runner)

`docs/experiments/2026-09-21-local-semantic-real-pilot-report.md` +
`docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` (4,893 B,
`schema=vip-local-semantic-real-pilot.v1`) + `ledger.md` + 13 lane memos +
`docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json`.

- Source (the only authorized one): `/Users/yusuf/Movies/kolaj-1-uzun.mp4`,
  SHA-256 `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`,
  size `841,521,389` B, mtime `1789495404` unchanged before/after
  (`normalized-results.json` `source`; `run-20260921-local-semantic-real-pilot/lanes/A1-source-identity.md:13-19`).
- Media facts (`MEASURED` for this one file, `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md:65-80`):
  HEVC stream 0, 1440×2560, duration 265.333333 s, source timebase `1/600`, MPS device,
  4.5 s sampling, 59 samples/rows, 768-D float32, vector bytes 181,248, 59 thumbnails,
  fresh index wall time **51.30 s** (the 2026-09-21 pilot re-run recorded **52.55 s**:
  `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md:15`).
- Query behaviour (`MEASURED`): 7 frozen queries × 2 equivalent batches byte-identical;
  ~2.57–3.07 s per seven-query process; 35/35 Top-5 match across rows; 0 query-time
  FFmpeg/ffprobe calls and 0 source-media opens
  (`…/2026-09-15-…-real-media-and-320k-scale-reconciliation.md:98-160`).
- `320k` synthetic scale study (no real media): 400 fake sources × 800 samples; exact-search
  path with peak repository RSS ~3.51 GiB; conclusion "does not justify jumping to ANN/FAISS/vector DB"
  (`…/2026-09-15-…-real-media-and-320k-scale-reconciliation.md:182-274`, and
  `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md:755,796`).
- Comparability: this is the `vip_fvs` persistent-local-index chain, **not** `src/gate2/*`. The
  module lineage still exists (`src/vip_fvs/semantic_index.py`, `local_semantic.py`,
  `multi_source_index.py`, `pilot_authorization.py`), so the code path is inspectable, but the
  media is outside the repository and the pilot is n=1 (0.0737 h of media).
- Note on class: the 2026-09-15 doc states its measurements are "grounded in the DeepSeek terminal
  reports and branch evidence ledger; they were not independently re-executed" by the reconciler
  (`…:38-40`). They remain `MEASURED` at origin, provenance doc-level only.

### 1.4 Benchmark corpus

`docs/benchmarks/` contains only `.gitkeep` plus `docs/benchmarks/siglip-three-way/` with 21 files:
`B00_BENCHMARK_CHARTER.md`, `B01_CORPUS_SELECTION_AND_FREEZE_PROTOCOL.md`,
`B02_corpus-manifest-template.yaml`, `B03_QUERY_TAXONOMY.md`, `B04_query-set-template.csv`,
`B05_RELEVANCE_AND_ANNOTATION_GUIDE.md`, `B06_relevance-judgment-template.csv`,
`B07_METRICS_AND_STATISTICAL_PROTOCOL.md`, `B08_PERFORMANCE_AND_RESOURCE_PROTOCOL.md`,
`B09_BENCHMARK_EXECUTION_PROTOCOL.md`, `B10_result-schema.json`,
`B11_benchmark-run-manifest-template.yaml`, `B11_run-manifest.schema.json`,
`B12_BENCHMARK_REPORT_TEMPLATE.md`, `B13_WINNER_DECISION_RULES.md`,
`B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md`, `B15_BENCHMARK_AUDIT_CHECKLIST.md`,
`B16_PRE_EXECUTION_FREEZE_CHECKLIST.md`, `B17_sample-plan-template.csv`,
`B17a_frame-extraction-manifest-template.csv`, `B18_DIGEST_CANONICALIZATION.md`.
Status: protocol/template only, `B00_BENCHMARK_CHARTER.md:12` "benchmark-ready, not frozen, and
not execution-authorized"; no README/status file; no populated manifest, no run manifest, no
result file exists. `B08` §"Archive-Scale Interpretation" says full-archive performance
"remains `NOT_OBSERVED` until separately authorized and measured" (`B08:240`).

### 1.5 Readiness / planning docs that bound the profile

| Path | What it states | Class | Carrier | Comparable to what |
|---|---|---|---|---|
| `docs/agent-runs/2026-10-25-four-gate-first-wave/gate2-readiness.md` (73 lines) | `PROFILE_TEMPLATE_READY`; frozen template fields; all real archive/host facts NOT_OBSERVED (`:5,19-26`); do not install queue/cache/ANN on speculation (`:26`) | `EDITORIAL_INFERENCE` (+ NOT_OBSERVED status) | prose only | defines the G2.1.3 template gap |
| `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:178-184` | G2.1.3 unchecked; G2.1.4 checked for "LOCAL SYNTHETIC environment only" with PR #161 evidence | status record | cites PR #161 | acceptance criteria |
| `docs/agent-runs/2026-10-24-deepseek-pr-convergence/GATE2_CONVERGENCE_REPORT.md` | F01/F02 identity, `metrics-002` not taken, v2-envelope migration, `BR-7` for absent carriers (`:58,106-176,195-201`) | `EDITORIAL_INFERENCE` (review) | cites accepted heads | source/evidence contract, not a measurement |
| `docs/agent-runs/2026-10-24-gate2-errata/ERRATA_REPORT.md` + `ERRATA_MATRIX.json` | R-1 re-measured test counts (1292/576), declared-MEASURED/observed-NOT_OBSERVED policy, `BR-7` fail-closed | `MEASURED` (test counts only) | json matrix | not a workload measurement |
| `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-{evidence,attempt4-reconciliation,terminal-implementation}.md` | pre-Astra index implementation/measurement record | `MEASURED` at origin | docs (branch evidence doc) | historical, different pipeline |

---

## 2. Historical vs current comparability notes

### 2.1 Payload and shape

| Bundle | Dims | Payload per run | Storage path | Reps | Journal |
|---|---|---|---|---|---|
| `metrics-001` | 4 jobs × 3 stages × 64 B | 768 B | in-memory adapter | 2 | none committed |
| `metrics-003` | 4 jobs × 3 stages × 64 B | 768 B | in-memory adapter (never lands on disk: `baseline-current-base.md:110-116`) | 2 | `checkpoints/repetition-{1,2}.json` |
| run-v2 / confirmation | 6 jobs × 4 stages × 65,536 B | 1,572,864 B | real local filesystem, 24 artifacts per repetition × 3 = 72 verified per run, payloads discarded after verification | 3 | 3 × `journal.jsonl`, 48 fsynced records each |

Payload ratio current:historical = `1,572,864 / 768 = 2048×` exactly
(1024× larger artifact × 1.5× more jobs × 1.333× more stages). The observed fixture-generation
median ratio is ~1,470× (≈175 ms vs ≈0.119 ms), same order of magnitude but **not** a clean scale
law: the historical runtime is in-memory with a different adapter, and run-v2 pays filesystem
`write`+`fsync` for 65,536 B artifacts while metrics-001/003 write none.

### 2.2 What is genuinely comparable

- Identity discipline: all three bundles use the same `WorkloadSpec.config_digest` /
  `fixture_digest` / `preregistration` / `receipt` / `decision` shape
  (`src/gate2/workload.py`, `src/gate2/measure.py`, `src/gate2/decision.py`), so
  "same-generator, different-dims" comparisons are legitimate for *identity*.
- Recovery semantics: metrics-003 recovery transcript
  `attempts=2, checkpoints=7, reconcile_calls=2, …pre_state_digest=e6c9b273…73e9,
  post_state_digest=d423d75c…216d, crash_observed=true` matches the historical trace exactly at the
  current base (`baseline-current-base.md:73-79`), and run-v2 records "1 recovered stage, 0 repairs,
  0 duplicate writes" per repetition. Recovery *behaviour* is comparable; timings are not.
- The current-base reproduction of the metrics-003 fixture is byte-identical when the historical
  `base_sha`/config digest is recomputed (`baseline-current-base.md:100-108`), so fixture
  determinism is inherited, not re-derived.

### 2.3 What is not comparable

- `metrics-001/003` "peak_memory": `NOT_OBSERVED` (no carrier). Current-base lane measured
  `ru_maxrss` = **27,066,368 B** (25.8125 MiB) for the historical 4×3 shape
  (`baseline-current-base.md:92`), and run-v2 measured **42,532,864 B** for the 2048× larger shape.
  These are *new* observations, not reproductions.
- No throughput, disk growth, or restart-integrity-beyond-in-memory-adapter in the historical
  bundles; run-v2 has all three but only at 1.5 MB payload.
- The real pilot (841 MB HEVC source, 59 samples) and run-v2 (1.5 MB synthetic payload, 24 artifacts)
  share no workload dimension; they are complementary, not interchangeable.
- metrics-003 `decision_disposition=BR-7` vs run-v2 `BR-1`: the difference is **carrier presence**
  (memory row absent → BR-7; all nine carriers present and within bounds → BR-1), not a difference
  in measured reliability.

### 2.4 A documentation-versus-carrier inconsistency to flag

`gate2-reliability-execution-report.md` §3B presents run-v2 values "from `evidence/run-v2/receipt.json`"
that do **not** match the committed, digest-bound carriers/receipt:

| Metric | report §3B (run-v2) | committed carrier + receipt |
|---|---|---|
| `fixture_generation_wall_time` | 187.3550 / 185.3045 / 186.3842 ms | 178.02525 / 173.118959 / 174.831208 ms |
| `stage_execution_wall_time` | 8.0790 / 6.2807 / 7.0960 ms | 8.662125 / 5.844167 / 5.757084 ms |
| `restart_recovery_wall_time` | 9.3874 / 6.0862 / 11.3645 ms | 11.472125 / 5.746333 / 10.42075 ms |
| `peak_rss_bytes` | 42,762,240 B | 42,532,864 B |
| confirmation `fixture_generation` | 181.5020 / 181.5604 / 177.8449 | 173.872375 / 170.37925 / 172.724417 |
| confirmation `peak_rss` | 42,352,640 | 44,433,408 |

The manifest, carriers and receipts are internally consistent (carrier sha256 → `receipt.json`
rows → `BUNDLE_MANIFEST.json`); the report table appears stale relative to the committed run.
**Disposition for G2.1.3: treat `run-v2/evidence/*.raw.json` + `receipt.json` + `BUNDLE_MANIFEST.json`
as authoritative and do not quote the report table numbers.** This is a documentation defect, not
evidence fabrication (both value sets are plausible local observations).

---

## 3. Real-archive claims audit

Requirement: every statement about real-archive counts/lengths/codecs/storage/concurrency/operator
workflows, classified, with explicit NOT_OBSERVED list. The repository contains **no archive
inventory artifact**. Commands establishing absence:

```
git ls-files | grep -riE 'archive.*(inventory|manifest|inventory\.json|inventory\.csv)'   # no hit
grep -rniE "400 ?(hours|h)|320,?000|320k" docs/ --include=*.md                           # planning/research only
grep -rniE "archive (count|inventory|size|length|duration|minutes|hours|bytes|codec)" docs/ --include=*.md
```

| # | Claim (path:line) | Class | Carrier | Verdict |
|---|---|---|---|---|
| 1 | "the archive can be roughly 400 hours" (`docs/research/pre-astra/08-orchestration.md:22`) | `EDITORIAL_INFERENCE` | none — planning premise repeated from the v1.0 report | `UNSUPPORTED_ASSERTION` (planning premise, no measured archive) |
| 2 | "Bütün 400 saat…" / "400 saat" cost and throughput planning (`Video_Intelligence_Pipeline_Raporu_v1.0.md:66,867,955,1076,1082,1121`; historical design report, Turkish) | `EDITORIAL_INFERENCE` | none | `UNSUPPORTED_ASSERTION`; the file is explicitly "historical design evidence, not the current approved architecture contract" (`AGENTS.md:1`) |
| 3 | "~400 hours" design scale and `400 h × 3600 / 4.5 s = 320,000 samples` (`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md:174-176`) | `EDITORIAL_INFERENCE` (derived arithmetic) | derivation only; the 320k run itself is synthetic | extrapolation, not observation |
| 4 | "archive-scale reliability at ~400 hours" listed as explicitly **out of scope** (`docs/benchmarks/siglip-three-way/B00_BENCHMARK_CHARTER.md:161`) | `EDITORIAL_INFERENCE` | none | correctly excluded; confirms not measured |
| 5 | "full 400h indexing duration — NOT_OBSERVED … measure, do not infer" (`docs/migrations/siglip2-post-completion/18_STALENESS_AND_REVERIFY_REGISTER.md:81`); R020 "small smoke timing extrapolated as measured 400h timing" risk (`17_RISK_REGISTER.md:39`) | NOT_OBSERVED (status) + risk register | n/a | correct status; corroborates absence |
| 6 | "60–120 minutes of authorized, already-local media from at least three recording sessions and six source revisions" (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:21-22`; restated `docs/implementation-spec-v1.1.md:144`, `docs/project/12_…WBS.md:74`, `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-pilot-input-spec.md:215`) | `EDITORIAL_INFERENCE` — an **input envelope/requirement**, not an observed archive fact | none; `authorized-corpus.json` admission is closed and `authorized_local_execution_gate_open()=False` (`WBS:72`) | `UNSUPPORTED_ASSERTION` if read as archive fact; it is a target authorisation envelope. Real corpus remains NOT_OBSERVED |
| 7 | "this archive's codecs, VFR sources, crop styles, watermarks, or camera motion; no benchmark set was run" (`docs/research/pre-astra/01-dedupe-provenance.md:58`) | `EDITORIAL_INFERENCE` (negative claim) | none | no codec/container/VFR mix observed anywhere in repo |
| 8 | Real single-source media facts: HEVC, 1440×2560, 265.333 s, timebase 1/600, 841,521,389 B (`docs/experiments/2026-09-15-…-real-media-and-320k-scale-reconciliation.md:65-80`; `…/2026-09-21-local-semantic-real-pilot-report.md:11-15`; `run-20260921-local-semantic-real-pilot/normalized-results.json`) | `MEASURED` (n=1 file) | yes — `normalized-results.json` + authorizations JSON | valid but **not** archive-representative; 0.0737 h of 1 file |
| 9 | Storage: current host APFS `/dev/disk3s5`, 926 GiB total, ~163 GiB free (`lanes/host-and-real-v1-prerequisites.md:15-18`; `gate2-reliability-execution-report.md:78`) | `MEASURED` (host) | memo with literal command output | host fact only; archive storage requirements NOT_OBSERVED |
| 10 | Archive counts / total length / total bytes / per-codec distribution / VFR share / operator concurrency / operator workflow | NOT_OBSERVED | none | **every one is NOT_OBSERVED**; `gate2-reliability-execution-report.md:235` confirms "counts/lengths/codecs/storage/operator concurrency remain NOT_OBSERVED"; `gate2-readiness.md:19-28` marks the same fields NOT_OBSERVED |
| 11 | Concurrency numbers found in docs are **agent-orchestration** limits, not operator usage (`docs/portfolio/portfolio-v1/resource-policy-v5.yaml`; `docs/audits/2026-09-13-…:58` "max two simultaneous candidate-writer Gate controllers") | `EDITORIAL_INFERENCE` (process policy) | policy file | must not be reused as operator-concurrency evidence for G2.1.3 |
| 12 | Gate-3 human editorial authority / `VISUALLY_OBSERVED` / `AUDIO_OBSERVED` | NOT_OBSERVED | — | `gate3-lane-gap-analysis.md:329` and `gate3-synthetic-execution.md:254` record `human editorial authority`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED` as NOT_OBSERVED |

Explicit NOT_OBSERVED list (no carrier anywhere in this worktree): archive source count; total and
per-file duration; total bytes; codec/container mix; resolution/frame-rate/VFR mix; storage tiering
and free-space requirement; operator count, sessions and concurrency; operator workflow steps and
timings; cold vs warm query latency on real media; index disk growth on real media; peak RSS on a
real workload; real-model (MPS/SigLIP) throughput on the current pipeline; interruption/restart
outcome on real media; queue saturation / arrival-vs-service rates; provider/model behaviour;
production performance; archive-scale reliability.

---

## 4. Resource policy v5 excerpt table

File: `docs/portfolio/portfolio-v1/resource-policy-v5.yaml` (170 lines; declared current resource
authority by `AGENTS.md:1` item 1).

| Lease class | Numbers / rules | Lines |
|---|---|---|
| `LIGHTWEIGHT_CPU_TEST` | `policy: ADAPTIVE_READY_WORK`, `fixed_quota: false` (no lease required) | 70–72 |
| `HEAVY_CPU` | `policy: ADAPTIVE_MEASURED_LEASE`, `initial_max_concurrent: 2`, `calibration_target_max_concurrent: 3`, `fallback_max_concurrent: 1` | 73–77 |
| `FFMPEG_HEAVY` | same 2 → 3 → 1 shape plus `synthetic_or_non_protected_inputs_only_for_calibration: true` | 78–83 |
| `MODEL_MPS` | `initial_max_concurrent: 2`, `fallback_max_concurrent: 1`, `requires_already_authorized_local_model_runtime: true`, `model_download_for_calibration_authorized: false` | 84–89 |
| `MIXED_HEAVY` | `CALIBRATE_SEPARATELY` | 90–91 |
| `ENV_ADMIN` | `SERIALIZED`, `max_concurrent: 1` | 92–94 |
| failure policy | `fail_soft_by_class: true`; `lower_only_affected_lease_class: true`; `globally_serialize_lightweight_work_on_heavy_failure: false`; `optimize_wall_clock_not_process_count: true` | 96–100 |
| root writers | adaptive, `same_branch_writer_roots: 1` | 24–30 |
| canonical-main integration | `EXPLICIT_OWNER_DECISION`, `max: 1` | 157–159 |

Binding to the evidence: run-v2 preregistration declares `resource_class: HEAVY_CPU`,
`concurrency: 1`, `resource_policy: docs/portfolio/portfolio-v1/resource-policy-v5.yaml`
(`run-v2/preregistration.json`); `src/gate2/verify.py:186-221` narrow-parses exactly the `HEAVY_CPU`
block and `:237-239` requires it to equal the frozen projection. There is **no code-enforced lease
broker** — v5 compliance is claim discipline (`lanes/host-and-real-v1-prerequisites.md:54`).
The workload fixture itself caps `concurrency` at `(1, 1)` (`src/gate2/workload.py:24`), so the
profile's concurrency axis is frozen at 1, not measured adaptively.

---

## 5. Benchmark corpus status

- Exists: a complete B00–B18 **protocol/template** corpus for a SigLIP three-way representation
  benchmark (`docs/benchmarks/siglip-three-way/`), including a performance/resource protocol
  (`B08`), result schema (`B10`), run-manifest template (`B11`), statistical protocol (`B07`),
  winner rules (`B13`), and a pre-execution freeze checklist (`B16`).
- Status: **benchmark-ready, not frozen, not execution-authorized**
  (`B00_BENCHMARK_CHARTER.md:12`); execution is `BLOCKED` until preconditions are met
  (`B00:54-71`). Corpus-selection values are `PROVISIONAL_DESIGN` carrying `OWNER_DECISION_PENDING`
  until the B16 freeze after real corpus inspection (`B00:118`).
- Not measured / not present: no populated `B02` corpus manifest, no `B11` run manifest, no `B10`
  result, no benchmark report; `B08:240` states full-archive performance `NOT_OBSERVED`. There is
  no README/status file and no executed result anywhere under `docs/benchmarks/`.
- Consequence for G2.1.3: the benchmark corpus cannot supply a representative workload profile; it
  can supply the *metric definitions and freeze discipline* a profile should reuse.

---

## 6. Prohibited-architecture audit (Redis / ANN / vector store / queues / cache)

| Requirement | Finding |
|---|---|
| Dependencies | No `pyproject.toml` at repo root; `requirements/` contains only `gate0.lock` pinning `pytest==8.3.3` ("runtime feasibility remains NOT_OBSERVED"). No Redis/Kafka/ANN/cache client dependency declared. |
| Imports | `grep -rnwE 'redis|annoy|faiss|hnswlib|celery|kafka|rq|diskcache' src/` → **no match**. (Bare `grep -li ANN` over docs is noisy — e.g. "channel", "annotation"; only word-boundary hits were assessed.) |
| Explicit prohibition | `docs/agent-runs/2026-10-25-four-gate-first-wave/ROOT_EXECUTION_LAUNCH_PROMPT.md:59` "DO NOT add cache, queue, scheduler, Redis/ANN or checkpoint machinery unless a measured workload deficit demonstrates the need." `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:516` "Do not assume ANN/vector DB/Redis/Kafka is needed." `docs/project/11_2026-10-24_CHATGPT_CONTINUITY_AND_PARALLEL_ROADMAP.md:101` lists "Redis/Kafka/vector service by conjecture" as a Gate-2 non-goal. |
| Decision-code gate | `src/gate2/decision.py:34-43` `Disposition` enum `BR-1..BR-9`; `:51-59` `MECHANISM_BY_CLASS` maps only C2→`scheduler`, C3→`persistence`, C4→`lease`, C5→`retry-backoff`, C6→`queue`; C1 and C7 map to `()`. `:61-71` `REQUIRED_MEASURED_PATTERN` requires, e.g., queue = "measured arrival rate exceeding deterministic service rate", cache = "repeated work over identical idempotency keys exceeding a preregistered share", vector-persistence = "measured rebuild-time share above the preregistered bound with representation digests fixed", scheduler = "measured starvation … or makespan regression", lease = "measured duplicate execution … by two or more executors". `:295-301`: a mapped class only yields `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` with `adoption=false`; unmapped → `NO_MECHANISM_MAPPED`. So Redis/ANN/queue/cache can never be *adopted* from the shipped evidence path; at most flagged for later evaluation. |
| Observed deficit | None. run-v2 `receipt.json`: `gate_promotion=false`, `mechanism_adopted=false`, `mechanism_eligible=false`, `production_eligible=false`, and all nine mechanisms (`persistence`, `cache`, `queue`, `scheduler`, `retry-backoff`, `lease`, `vector-persistence`, `drive-materialization`, `proxy-lifecycle`) `adopted=false eligible=false`; decision `BR-1` "the simpler design met every preregistered bound". metrics-003: same nine `false`, `BR-7`. |
| Counter-evidence honesty | The 320k-row synthetic exact-search study reports ~3.51 GiB peak RSS and concludes the measurement "does not justify jumping to ANN/FAISS/vector DB"; the first measured optimisation target is metadata/result materialization (`docs/experiments/2026-09-15-…-real-media-and-320k-scale-reconciliation.md:234-241,274`). This is a synthetic, pre-Astra, non-current-pipeline signal, and the risk register forbids extrapolating smoke timings to 400 h (`docs/migrations/siglip2-post-completion/17_RISK_REGISTER.md:39`). It does **not** establish a deficit. |
| Conclusion | No measured deficit in this repository justifies Redis, ANN, a vector store, a message/remote queue, or a cache layer. The only legitimate statement is `BR-1` (simpler design within bounds) at synthetic scale plus `NOT_OBSERVED` at archive scale. |

---

## 7. Gaps in the evidence base (ranked by blocking impact on G2.1.3)

1. **No real-archive inventory at all** — counts, total/per-file duration, bytes, codec/container mix,
   resolution/frame-rate/VFR mix. This is the first unchecked G2.1.3 bullet
   (`WBS:178-179`) and nothing in-repo can substitute. Requires an owner-provided,
   already-local inventory plus the separate `A` authorization (host lane §5). **Hard blocker.**
2. **No operator-usage observation** — no operator count, session length, or concurrency data; the
   only concurrency numbers in the repo are agent-orchestration quotas (resource-policy v5) and
   must not be re-labelled. **Hard blocker for the "operator usage" clause.**
3. **No real-model / real-media workload on the current pipeline** — the only real-media measurements
   are the 2026-09-15/2026-09-21 `vip_fvs` single-file pilot (n=1, 0.0737 h, 59 samples, 52.55 s
   index build, ~2.6–3.1 s queries), which does not exercise `src/gate2/*`. **Blocks a
   representative profile, not just a template.**
4. **No cold/warm query latency, index disk growth, or real-workload peak RSS** — run-v2 has
   synthetic 1.5 MB disk growth and one `ru_maxrss` value; the real pilot has wall time only for
   index/query and no committed RSS/disk carrier.
5. **No storage-hardware durability** — `F_FULLFSYNC`/power-loss is explicitly
   `NOT_OBSERVED` (host lane §4; run-v2 receipt `durability_note`). Restart claims stop at
   process-level `fsync`.
6. **No multi-executor / contention measurements** — queue, lease, and scheduler deficits require
   concurrent executors; every committed bundle is `concurrency=1`, so those mechanisms are
   untestable by construction (`MECHANISM_BY_CLASS` patterns require duplicate execution or
   arrival-vs-service rates).
7. **Scale gap of ~6–7 orders of magnitude** — 1.5 MB generated payload vs a ~400 h premise; the
   report itself recommends at most a cheap scale-up (`jobs 20`, `artifact_bytes 1_000_000`, ≤8 MB
   bound) and says current evidence does not require it (`gate2-reliability-execution-report.md:299-302`).
   There is no mid-scale point between 1.5 MB and a real archive.
8. **Documentation/carrier inconsistency in the primary report** (§2.4) — the one narrative table a
   G2.1.3 reviewer would cite does not reproduce the committed carriers. Low scientific risk, but it
   must be corrected before any profile cites PR #161 numbers.
9. **Benchmark corpus is not frozen** — `B01` values remain `PROVISIONAL_DESIGN` /
   `OWNER_DECISION_PENDING` until B16, so no benchmark-derived workload distribution exists
   (`B00:118`, `B08:240`).
10. **Historical bundle gaps** — metrics-001/003 measure only fixture generation, restart recovery,
    and idempotent applications (in-memory, 768 B); `peak_memory` was declared `MEASURED` but
    observed `NOT_OBSERVED` (BR-7), and `metrics-002` was deliberately not taken
    (`GATE2_CONVERGENCE_REPORT.md:58`).
11. **Single host, single OS** — every measurement is Apple M5 Pro / macOS 27.0.1 / APFS; no second
    host, no Linux, no storage-tier variation.
12. **No provider/model behaviour, production performance, or archive-scale reliability** — recorded
    `NOT_OBSERVED` in the receipt, the report, and the readiness lane.

### Bottom line

The strongest *measured* facts in-repo are: (a) the PR #161 synthetic filesystem run — 9 metrics,
3 repetitions, deterministic identity, BR-1 with zero mismatches/duplicate writes and all bounds met
at 1.57 MB payload; (b) the metrics-003/001 synthetic bundles and their byte-identical fixture
reproduction at current base; (c) host/runtime identity; (d) the single real 841 MB HEVC source
pilot (52.55 s index build, 59 samples, ~2.6–3.1 s seven-query process, 7/7 STRONG anchors).
None of them observes archive counts, lengths, codec variety, storage demand, operator concurrency,
or operator workflow. G2.1.3 can record a *synthetic* profile and a measurement contract; it cannot
yet record a *representative* one, and the WBS boxes at `WBS:178-181` must stay unchecked until an
owner-provided real inventory and the corresponding `A` authorization exist.
