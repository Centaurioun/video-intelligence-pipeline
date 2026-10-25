# Gate-2 Workload / Measurement / Recovery — Source Implementation Audit

READ-ONLY evidence lane. Every claim below was read from the pinned worktree or resolved from Git objects at the stated commit. No design proposals are made. Where something is absent, the exact search is recorded.

Lane identity: `source-impl-audit` (read-only). Task: G2.1.3 representative-workload source audit.

---

## 1. Version identity

Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/g2-1-3-representative-workload-profile-20261025`
Branch: `docs/g2-1-3-representative-workload-profile-20261025`
`git rev-parse HEAD` = `eaa90f3b984bae84f97f0cb229521378b24b7717`
`git status --porcelain` at audit start = empty (clean).

### 1.1 `src/gate2` blobs at HEAD (`git ls-tree HEAD src/gate2/`)

| Path | Mode | Blob SHA |
|---|---|---|
| `src/gate2/__init__.py` | 100644 | `0b3130d09a93ed38490c7402e3b7a8973f0ed220` |
| `src/gate2/cli.py` | 100644 | `d3ee551af61a6edef6e0a644d3c9576f0478c438` |
| `src/gate2/decision.py` | 100644 | `82ff6ef81c06f3630b11c9099a65d02bfc3f409b` |
| `src/gate2/faults.py` | 100644 | `a5313492798ea7701f8335b7ae17799411da3049` |
| `src/gate2/measure.py` | 100644 | `c8d68e019d7b4340346f02162fd2e0cc8c7c936d` |
| `src/gate2/preregistration.py` | 100644 | `e416dc31ab171774e690f5f78df5444f7140a68d` |
| `src/gate2/recovery.py` | 100644 | `29c6eee2eed538763adf6dae00d0056a68987747` |
| `src/gate2/runner.py` | 100644 | `0aae2952da87efc7c54e27d4671bd92ed958c51c` |
| `src/gate2/verify.py` | 100644 | `dd997e3977a8665ec8d5ce63e012e6eb4fa89444` |
| `src/gate2/workload.py` | 100644 | `dcba4d5163f36a118a2095b198b4310b17f9899a` |

Line counts (`wc -l`): `__init__.py` 14, `cli.py` 209, `decision.py` 301, `faults.py` 145, `measure.py` 147, `preregistration.py` 254, `recovery.py` 195, `runner.py` 1125, `verify.py` 593, `workload.py` 148. Total 3131.

### 1.2 Provenance note

- `git log -1 --format=%H -- src/gate2` = `4453430a9be0edd21d89ccaa389bd662f48219f6` ("gate2: evaluate executed run facts through the existing fault-class API", Sun Oct 25 02:03:14 2026 +0300). The pinned HEAD `eaa90f3b…` is **later** than that commit; `src/gate2` has not been modified since `4453430a…`.
- `git log -1 --format=%H -- schemas/gate2` = `af617c2c7679deca67b1a26b3bc549ef7585458b` ("feat(gate2): converge accepted F01/F02/F03 with git-object provenance and rebuilt evidence").
- Runtime provenance is enforced by the code itself, not only by this memo: `runner._source_binding` records `head_sha`, `head_tree`, `merge_base_origin_main`, `worktree_clean`, `source_digest`, `source_digest_scope = "src/gate2/*.py working tree"` (src/gate2/runner.py:216-239; digest helper src/gate2/runner.py:208-213). `--expect-head` refuses the run when `HEAD != expect_head` before any measurement (src/gate2/runner.py:224-227), and `_self_verify` re-checks HEAD and the source digest after the run (src/gate2/runner.py:1094-1100).

### 1.3 Schema blobs at HEAD (`git ls-tree HEAD schemas/gate2/`)

| Path | Blob SHA | `$id` / `title` |
|---|---|---|
| `schemas/gate2/disposition.json` | `b0d8781755d5e6b3ab9cd52852f44a9defcd51f4` | id `gate2.disposition`, no title |
| `schemas/gate2/measurement.json` | `8eaa06b4b314cc97db73cf6eb05aea7089cd3aba` | `gate2.measurement.v1`, "Gate-2 measurement set" |
| `schemas/gate2/preregistration.json` | `559ca4ed8171cecbf3dc0023e955c9bacc4a0855` | `gate2.preregistration.v1`, "Gate-2 preregistration" |
| `schemas/gate2/verification-evidence.v2.json` | `be6263cf852fe7e22ba9e09977fe8e143e4cee92` | `gate2.verification-evidence.v2`, "Gate-2 synthetic verification evidence with reason provenance" |

All four have `"additionalProperties": false`. There is **no** JSON Schema for the executed-run receipt, for the synthetic workload fixture, or for the run preregistration — see §7.5.

### 1.4 Test blobs at HEAD (`git ls-tree HEAD tests/gate2`)

| Path | Blob SHA |
|---|---|
| `tests/gate2/integration/test_cli.py` | `7296ff974c3ee1bd140cf6440545dfc23ece7ff0` |
| `tests/gate2/integration/test_fault_refusal_cases.py` | `c2719aae8555dcad12a62b862511625c17effaed` |
| `tests/gate2/integration/test_preregistration_contract.py` | `7615056881ad431b799983c25813a00cf63dec21` |
| `tests/gate2/integration/test_recovery_apparatus.py` | `8727fe6982ab628689d375ede46f953e4a89efaf` |
| `tests/gate2/integration/test_scale_restart_decision.py` | `d40fe01f9a6f671c529377e87b3e860eed6bba71` |
| `tests/gate2/integration/test_synthetic_run_evidence_bundle.py` | `47cfdd410379a15bb7fe04a1a89de178d8c87325` |
| `tests/gate2/integration/test_synthetic_run_execution.py` | `e336697d4a8c7d81d3efb1dc9b8796dbad53613c` |
| `tests/gate2/unit/test_decision.py` | `51821a193ccf70691595ce324b55bd849d6ce1fc` |
| `tests/gate2/unit/test_faults.py` | `562b218325957a3fb1dbb6d03daee808215d1d69` |
| `tests/gate2/unit/test_measure.py` | `34d5db961dbe86820ca0b0007766da6aa03882c3` |
| `tests/gate2/unit/test_preregistration.py` | `53b3107c8594e7570d5a0ba2e11ef5ae6d74631a` |
| `tests/gate2/unit/test_verify.py` | `40c34c4d4521565835821bd123e7aaa12e5e396d` |
| `tests/gate2/unit/test_workload.py` | `4be229db26548313c3a2d5745271736a00f6007c` |

### 1.5 Committed executed-run evidence blobs

`git ls-tree HEAD docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/`:

| Path | Blob/tree SHA |
|---|---|
| `…/run-v2/preregistration.json` | `f6978513314ef6bd7a789e5445e1762fc0d6cae5` |
| `…/run-v2/receipt.json` | `927188590b3153f9cfbbba7071ce7f210a5e8274` |
| `…/run-v2/evidence/` | tree `13bbd2d7721ae45e1fa42aa1e794a3e96d66cb9d` |
| `…/run-v2/repetitions/` | tree `1d4ab0629b2c0b57f1f5c38fc1ccb1fcf15b193d` |

A second invocation is also committed: `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2-confirmation/` (receipt exists; confirmed by `test -f`), plus `…/evidence/BUNDLE_MANIFEST.json`.

---

## 2. Frozen workload configuration

The run is *frozen by Python literals*, not by an external config file. There is no workload YAML/JSON in the repo path chain; `runner._configuration()` synthesizes the configuration document from these literals.

### 2.1 Run-level literals (src/gate2/runner.py)

| Constant | Value | Citation |
|---|---|---|
| `RUN_SCHEMA` | `gate2.synthetic-run.v1` | runner.py:57 |
| `PREREGISTRATION_SCHEMA` | `gate2.synthetic-run-preregistration.v1` | runner.py:58 |
| `WORKLOAD_ID` | `gate2-synthetic-scale-v2` | runner.py:59 |
| `CONFIGURATION_ID` | `gate2-synthetic-config-20261025-v2` | runner.py:60 |
| `RECEIPT_IDENTITY` | `receipt:gate2-synthetic-run-v2-001` | runner.py:61 |
| `C04_SHA` | `5d482a1016b97d663c57ad31d8bac21c19c8c799` | runner.py:66 |
| `E05_SHA` | `e52b91d38a9f9c6651a4203eccbe59b03d908905` | runner.py:67 |
| `FROZEN_SEED` | `20261025` | runner.py:69 |
| `INTERRUPTION_MODE` | `after_side_effect_before_completion` | runner.py:84 |
| `TOTAL_ARTIFACT_BYTES` | `jobs * stages * artifact_bytes` = 6·4·65536 = 1572864 | runner.py:79-83 |

`FROZEN_DIMENSIONS` (runner.py:70-78):

| Dimension | Frozen value | Generic bound (workload.py) |
|---|---|---|
| `jobs` | 6 | `(1, 100)` — workload.py:20 |
| `stages` | 4 | `(1, 20)` — workload.py:21 |
| `artifact_bytes` | 65536 | `(1, 1_000_000)` — workload.py:22 |
| `cost_units` | 400 | `(1, 1_000_000)` — workload.py:23 |
| `fault_position` | 2 | must satisfy `0 <= fault_position < stages` — workload.py:56-57 |
| `concurrency` | 1 | `(1, 1)` — workload.py:24 |
| `repetitions` | 3 | `(1, 100)` — workload.py:25 |

Additional global generator bound: `_MAX_TOTAL_ARTIFACT_BYTES = 8_000_000` and the product check `jobs*stages*artifact_bytes > _MAX_TOTAL_ARTIFACT_BYTES` refuses (workload.py:27, 58-59). `seed` and `fault_position` are only required to be `int` (bool rejected) — no range beyond stage indexing (workload.py:52-57). `f01_sha`/`c04_sha`/`e05_sha` must be lowercase 40-hex (workload.py:60-62); `config_digest` must be lowercase 64-hex (workload.py:63-64).

### 2.2 Configuration document (`gate2.synthetic-run-configuration.v1`)

`runner._configuration()` (runner.py:551-562) is exactly:

```
schema:          gate2.synthetic-run-configuration.v1
generator:       gate2.workload.generate
executor:        gate2.runner.StageJournal
dimensions:      FROZEN_DIMENSIONS (all 7, including concurrency=1 and repetitions=3)
seed:            FROZEN_SEED
interruption:    INTERRUPTION_MODE
fault_schedule_rule: gate2.workload.generate fixture fault_schedule
config_digest_rule:  sha256 over canonical JSON of this document
```

Host facts are deliberately excluded: docstring "Workload-semantics configuration only: identity must be host independent" (runner.py:552).

### 2.3 How the payload is generated (src/gate2/workload.py:129-148)

- `identity = json.dumps(spec.to_dict(), sort_keys=True, separators=(",", ":"))`, then `rng = random.Random(int.from_bytes(hashlib.sha256(identity).digest(), "big"))` (workload.py:134-135). Comment at 132-133: salt the declared seed with **all** identity/dimension fields so an identity-only change regenerates payload bytes.
- Every stage artifact is `bytes(rng.randrange(256) for _ in range(spec.artifact_bytes))` (workload.py:139) — uniform random bytes, **the same byte count for every stage** (`artifact_bytes` is scalar).
- Stage cost is `spec.cost_units * (stage_index + 1)` (workload.py:138) — linear in stage index, identical across jobs.
- Job/stage topology is a complete rectangular grid: `for job_index in range(spec.jobs)` × `for stage_index in range(spec.stages)` (workload.py:136-141).
- Fault schedule is `repetitions` tuples `(repetition, rng.randrange(spec.jobs), spec.fault_position)` (workload.py:144-147) — one interruption per repetition, always at the same `fault_position` stage, job chosen by RNG. Frozen fixture yields `[[0,2,2],[1,3,2],[2,1,2]]` (committed receipt `workload_identity.fault_schedule`).
- `SyntheticFixture.uses_wall_clock` defaults `False` (workload.py:99); `to_dict()` hard-codes `"uses_wall_clock": False` (workload.py:105). No clock, filesystem, network or model access: module docstring workload.py:1-5, and unit test `test_generation_does_not_open_files_use_network_or_read_clock` (tests/gate2/unit/test_workload.py:79).

---

## 3. Identity digests

### 3.1 Definitions and exact feed

| Digest | Computed at | Function | Inputs |
|---|---|---|---|
| `config_digest` | runner.py:651 | `digest_json(_configuration())` | the §2.2 document only (dimensions, seed, interruption string). Host independent. |
| `workload_digest` | runner.py:666 | `digest_json(spec.to_dict())` | `WorkloadSpec.to_dict()`: `dimensions` = jobs, stages, artifact_bytes, cost_units, fault_position, concurrency, repetitions; `seed`; `identity` = f01_sha, c04_sha, e05_sha, config_digest (workload.py:66-74). |
| `fixture_digest` / `generation_id` | workload.py:117-126 | `sha256(fixture.to_bytes())`, and `generation_id == fixture_digest` | `to_dict()` = schema `gate2.synthetic-workload.v1`, spec.to_dict, `uses_wall_clock=False`, `fault_schedule`, **full generated jobs with `artifact_hex` and `artifact_digest` per stage** (workload.py:101-118). |
| `fault_schedule_digest` | runner.py:688 | `digest_json(fault_schedule)` where `fault_schedule = {"seed","repetitions","fault","events"}` (runner.py:682-687) | the generated fixture's schedule + frozen seed/reps + `INTERRUPTION_MODE`. |
| `freeze_digest` | runner.py:734 | `digest_json(preregistration)` | the run preregistration document (runner.py:690-733), which itself embeds `workload_digest` and `config_digest`. |
| `preregistration_sha256` | runner.py:735-736 | `sha256(canonical_bytes(preregistration) + b"\n")` | byte-level seal of the written `preregistration.json`. |
| `disposition_digest` | decision.py:96 | `digest_json(document)` with digest excluded, added after | the decision document (decision.py:85-97). |
| `receipt_digest` | runner.py:1018 | `digest_json(receipt)` (before receipt itself is written) | whole receipt minus `receipt_digest`. |
| `measurement_set_digest` | measure.py:146 | `digest_json(document)` | `{schema_version, measured, not_observed}` (digest added after). |

`digest_json` = `hashlib.sha256(canonical_bytes(value)).hexdigest()` (src/gate0/identity.py:26-27); `canonical_bytes` = UTF-8 `json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)` with no trailing LF (src/gate0/canonical_json.py:25-31).

### 3.2 Deterministic vs observed

**Deterministic (pure function of the frozen config/spec):** `config_digest`, `workload_digest`, `fixture_digest`/`generation_id`, `fault_schedule_digest`, `freeze_digest`, `preregistration_sha256`, every artifact `sha256`, `disposition_digest` (given identical observations), and the artifact manifest. Tests pin this: `test_repeated_runs_reproduce_identity_but_not_wall_clock` (tests/gate2/integration/test_synthetic_run_execution.py:142-155) asserts fixture digest, artifact manifest, preregistration digest and disposition digest are equal across two independent invocations, and asserts `"wall_time"` does **not** appear anywhere in `workload_identity`.

**Observed (never identity):** wall-clock latencies (`time.perf_counter_ns`), process peak RSS (`resource.getrusage`), disk bytes (`st_blocks`/`st_size`), stage/byte throughput, idempotent replay count, duplicate-write count, integrity-mismatch count, and the decision produced from them. Stated in the module docstring (runner.py:19-30), in `_environment()["durability_note"]` (runner.py:294-296), and in the receipt's `derived_observations.aggregation` sentence (runner.py:950-953).

**Evidence identity:** receipts carry `evidence_class: "MEASURED"` (runner.py:895), `scope: "synthetic_generated_only"` (runner.py:893), and host facts under `environment` (runner.py:275-297) which are explicitly *not* digest inputs. `NOT_OBSERVED` scopes are enumerated at runner.py:179-186 and emitted as `not_observed` (runner.py:980): `archive reliability`, `archive scale`, `protected media`, `provider/model behavior`, `production performance`, `storage hardware flush beyond fsync`.

Observed identity values in the committed record (`run-v2/receipt.json`): `config_digest=a2e3e050ee6663d6259f12eae2c23e9c201537e7d239c3468067ea6461c283fb`, `workload_digest=ccb38bfd2b1a46a3df51cd56b1186b753b7ee938073bcb3785b3dd5b329abcf7`, `fixture_digest=generation_id=b5a8391774e428686cfeab55be5c33d2ebd8bde1500076b48528ef307a14fe4b`, `fault_schedule_digest=db283f36d3210c190db2981eb997261f5925f6afee52cc6a3e4a7dc3f2c3548e`, `receipt_digest=c88f241e6589c19b9c1440d648d4651b00fc7747b810e638db734747fb9e0ef3`; the confirmation receipt reproduces the first four and has `receipt_digest=58c86367bb31ac0adf4b61d7d38d8b46463868d88bc7984c45f53434f5b857b0` (receipt digest differs because timestamps/host observations differ).

---

## 4. Measurement contract

### 4.1 Typed API (`src/gate2/measure.py`)

`Measurement` frozen dataclass fields (measure.py:51-58): `metric_id`, `unit`, `value`, `evidence_class: str | None`, `derivation`, `reason: str | None = None`.

`Measurement.measured(...)` (measure.py:60-79) enforces: valid metric id (`^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,255}$`, ASCII, 256 max, non-placeholder — measure.py:20-31), non-empty unit, non-empty derivation, `evidence_class ∈ {MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE}` (measure.py:12-15), value numeric and finite, and **not** a decision label (`_DECISION_LABEL` regex matches `BR-*`, `C1..C7`, `T1..T9`, case-insensitive ASCII — measure.py:16-19).

`Measurement.not_observed(...)` (measure.py:81-89) stores `unit="n/a"`, `value=NOT_OBSERVED`, `evidence_class=None`, `derivation="not measured"`, and a required non-decision-label `reason`. Serialization (`to_dict`, measure.py:91-103): measured branch emits `metric_id, unit, value, derivation, evidence_class`; NOT_OBSERVED branch emits `metric_id, unit, value: null, derivation, status: "NOT_OBSERVED", reason` and **no** `evidence_class`.

`NOT_OBSERVED` is a singleton `_NotObserved` instance with falsy `__bool__` and `repr "NOT_OBSERVED"` (measure.py:34-44) — an availability/status condition, never an evidence class.

### 4.2 MeasurementSet / schema / aggregation / quantile

`MeasurementSet` (measure.py:106-147) holds a list; `measured()`/`not_observed()` split on `value is NOT_OBSERVED`; `to_dict()` emits schema id `"gate2.measurement.v1"` with `measured`, `not_observed`, and a `measurement_set_digest` (measure.py:140-146). This matches `schemas/gate2/measurement.json` (required: `schema_version, measured, not_observed, measurement_set_digest`; `additionalProperties: false`; `$id: gate2.measurement.v1`).

Aggregation rule is *per-metric simple summary only*: `summarize(metric_id)` (measure.py:121-138) sorts measured values, returns `n`, `min`, `median` (`statistics.median` on the sorted list), `max`, and `is_distribution = len(values) >= 2`. **Quantile convention: median only; no percentile/interpolation API exists.** For even `n`, Python `statistics.median` averages the two middle values; the unit test pins single-sample behaviour (`test_single_sample_summary_does_not_claim_distribution`, tests/gate2/unit/test_measure.py:57).

### 4.3 Critical wiring fact

`gate2.measure` is exported from the package root (`src/gate2/__init__.py:3,5,10`) and exercised only by `tests/gate2/unit/test_measure.py`. **The executed-run path does not use `Measurement`/`MeasurementSet` at all.** `runner.py` imports only `gate0.canonical_json`, `gate0.identity.digest_json`, `gate2.faults`, `gate2.workload`, `gate2.decision`, `gate2.verify` (runner.py:48-53); it hand-builds observation rows via `_observation_row` (runner.py:573-594) with keys `metric_id, repetition, status, value, unit, evidence_class, carrier_path, carrier_sha256, dependency_id, candidate_sha, candidate_tree, freeze_digest, workload_digest, config_digest, fault_schedule_digest`, and writes carriers as line-delimited JSON records (`_carrier_bytes`, runner.py:565-570). No `measurement_set_digest` appears in any run receipt. Verified by `grep -rn "MeasurementSet\|Measurement(" src/ tests/` — the only hits are the module itself, `src/gate2/__init__.py`, and `tests/gate2/unit/test_measure.py`.

Therefore the "measurement contract" has two disjoint layers today: the typed F01 `gate2.measurement.v1` seam (unused by execution), and the executed-run row vocabulary in `runner.py` + `schemas/gate2/verification-evidence.v2.json` (used by the F03 verifier, not by the run receipt).

### 4.4 Host identity / evidence state

There is no `host_identity` field in `Measurement`. Host observation is recorded separately in the receipt `environment` block: `platform`, `python_version`, `python_implementation`, `machine`, `processor`, `cpu_count`, `timer {name: time.perf_counter_ns, implementation, monotonic, resolution_seconds}`, `resource_class: HEAVY_CPU`, `concurrency: 1`, `workspace: local isolated git worktree`, `network: not used`, `durability_note` (runner.py:275-297). "Evidence state" in the typed layer is `evidence_class` (measured) or `status=NOT_OBSERVED` + `reason` (unmeasured).

---

## 5. Fault / recovery contract

### 5.1 Enums (`src/gate2/faults.py`)

`Capability` (faults.py:10-13): `HARNESSED="HARNESSED"`, `NOT_YET_HARNESSED="NOT_YET_HARNESSED"`, `UNREACHABLE="UNREACHABLE"`.

`FaultClass` (faults.py:16-29), 13 members, exact ids:

| Member | Value |
|---|---|
| `A_BEFORE_STAGE_START` | `"a"` |
| `B_DURING_ATTEMPT` | `"b"` |
| `C_PARTIAL_ARTIFACT` | `"c"` |
| `D_RETRY_FAILED_JOB` | `"d"` |
| `E_REPEATED_IDEMPOTENCY_KEY` | `"e"` |
| `F_RESTART_RECONSTRUCTION` | `"f"` |
| `G_PROJECTION_REBUILD` | `"g"` |
| `H_INTERRUPTED_RECOVERY` | `"h"` |
| `I_CORRUPT_AT_REST` | `"i"` |
| `J_POST_SUCCESS_INVALIDATION` | `"j"` |
| `K_IDENTITY_DRIFT` | `"k"` |
| `L_CONCURRENT_WRITER` | `"l"` |
| `M_REFERENTIAL_DIVERGENCE` | `"m"` |

Capability partition (faults.py:36-39): `UNREACHABLE = {D, G}`; `NOT_YET_HARNESSED = {B, C}`; `HARNESSED = all - UNREACHABLE - NOT_YET_HARNESSED` (i.e. A, E, F, H, I, J, K, L, M). `capability()` maps accordingly (faults.py:60-66).

`InjectionResult` frozen fields (faults.py:42-48): `fault_class`, `disposition`, `detected: bool`, `details: Mapping`, `payload_digest`.

`inject(fault_class, payload)` (faults.py:69-145): canonical JSON of payload → `sha256` payload digest (faults.py:72-73). Non-harnessed classes return `InjectionResult(cls, state.value, False, {}, digest)` and **never** PASS (faults.py:74-76). Class-specific detection at 80-141 (A predecessor, E second_submission, F decision-vector equality, H interruption/recovery-swallowed with `FALSE_SUCCESS`/`RECOVERY_OUTCOME_NOT_OBSERVED`, I nested-JSON corruption, J legal lifecycle chain `AVAILABLE→QUARANTINED→CLEANUP_PENDING→CLEANED|TOMBSTONED`, K sealed-vs-observed digest, L >1 distinct writers, M referenced-but-unknown attempt ids). Final override: `disposition = "PASS" if detected else "NOT_TRIGGERED"` (faults.py:143-144) — PASS is reserved for a harnessed injector that actually detected the fault; per-class semantic dispositions remain in `details["disposition"]`.

Executed path only evaluates **two** classes, and only from executed observations (`runner._fault_evidence`, runner.py:597-630): `H_INTERRUPTED_RECOVERY` with payload `{"interruption_observed": all(interruptions), "recovery_swallowed": False}` and `E_REPEATED_IDEMPOTENCY_KEY` with `{"second_submission": all(replay >= 1)}`. `_self_verify` requires exactly those two, both `disposition == "PASS"`, both `detected`, both `capability == "HARNESSED"` (runner.py:1109-1118).

### 5.2 Durable journal (src/gate2/runner.py)

Record shapes:
- artifact: keys exactly `{"seq","job","stage","phase","digest","work_digest","bytes"}` (runner.py:343) — `phase="artifact"`, `digest` = sha256 of stage payload, `work_digest` = 64-hex `stage_work_digest`, `bytes` = payload length.
- complete: keys exactly `{"seq","job","stage","phase"}` (runner.py:344) — `phase="complete"`.
- File `journal.jsonl` (runner.py:345), one canonical-JSON record per line (`canonical_bytes(payload) + b"\n"`, runner.py:418).

Loading/replay is fail-closed (`StageJournal.load`, `_absorb`, runner.py:356-410): JSON parse error → `RunRefusal`; unknown phase/shape refused; `seq` must be exactly previous+1 (378-379); artifact digest must be lowercase 64-hex; work digest 64-char; bytes positive int; duplicate artifact record refused (392-393); completion must follow its artifact (405-406); duplicate completion refused (407-408). `is_complete(job,stage)` and `completed_stages()` over reconstructed entries (432-437).

Executor semantics (`_Executor`, runner.py:440-491): for each (job, stage) in nested order, skip if journal says complete; `_apply` computes the payload deterministically from the fixture, and:
- if an artifact record exists and on-disk sha256 matches the journal digest → `idempotent_replays += 1`, no write (runner.py:460-465);
- if it exists but the on-disk bytes differ (or are missing) → atomic rewrite, `repairs += 1` (runner.py:466-468);
- if no record → atomic write, then `append_artifact`, `primary_writes += 1` (runner.py:469-473).
Interruption is injected **after** `_apply` and **before** `append_complete` (runner.py:484-490), raising `SyntheticInterruption`. The run requires that interruption actually occurred, else `RunRefusal` (runner.py:766-767). Resume is a **fresh `StageJournal.load` + fresh `_Executor`** (runner.py:770-780) — state is reconstructed only from the persisted journal; `recovered` counts artifact-present-but-not-complete stages (runner.py:773-777). `verify_persisted_artifacts` recomputes every artifact's sha256 against the journal and requires `checked > 0 and mismatches == 0 and incomplete == 0` (runner.py:498-529).

### 5.3 What "durable" means in code (exact calls)

- Artifact write `_write_atomic` (runner.py:328-336): write to `<name>.tmp`, `stream.flush()`, `os.fsync(stream.fileno())`, `os.replace(temporary, path)`, then `_fsync_directory(path.parent)` which opens the dir and calls `os.fsync(descriptor)` (runner.py:320-326).
- Journal append (runner.py:412-422): open `ab`, write one canonical line, `stream.flush()`, `os.fsync(stream.fileno())`; directory fsync only when the journal file is first created (`created = not self.path.exists()`, runner.py:416-422).
- Explicit limit, quoted from runner.py:28-30: "The standard library ``fsync`` is used; a storage-hardware flush guarantee (``F_FULLFSYNC``) is not available from the standard library and remains ``NOT_OBSERVED``." Repeated as `durability_note` (runner.py:294-296) and in `not_observed` (`storage hardware flush beyond fsync`, runner.py:185).
- Recovery apparatus checkpoint write `_write_checkpoint` (recovery.py:64-72): write `.tmp`, `stream.flush()`, `os.fsync(stream.fileno())`, `os.replace`, **but no directory fsync** — weaker than the runner's artifact/journal path.

### 5.4 Recovery apparatus (src/gate2/recovery.py)

`RecoveryBinding` fields (recovery.py:21-33): `f01_sha, c04_sha, e05_sha, workload_digest, configuration_digest, previous_manifest_digest, current_manifest_digest, generation_id, semantic_space_id, receipt_identity`. Validation (34-49): `*_sha` must be lowercase 40- or 64-hex; `workload_digest`/`configuration_digest`/`previous_manifest_digest`/`current_manifest_digest` must be lowercase 64-hex; the three identity strings must be non-empty.

Checkpoint envelope: `{"payload": {...}, "integrity_sha256": sha256(canonical(payload))}` (`_seal`, recovery.py:60-61); payload schema `"synthetic-recovery-apparatus-v1"` with keys exactly `schema, binding_sha256, attempt, checkpoint, pre_state_digest, post_state_digest, operation_count, completed_count, crash_consumed, last_crash_point` (`_new_payload`, recovery.py:75-87). `_read_checkpoint` refuses: any exception, integrity mismatch, missing/extra keys, unknown schema, staleness of binding sha, non-int/negative counters, non-bool `crash_consumed`; all wrapped as `RecoveryRefusal("invalid recovery apparatus checkpoint: …")` (recovery.py:90-113). Comment at recovery.py:3-5: the checkpoint "records measurements and replay position only; it never mirrors the journal's operation records."

`RecoveryHarness.run(crash_point)` (recovery.py:137-195): allowed crash points are exactly `None`, `"before_action"`, `"after_side_effect_before_completion"` (recovery.py:138-139). Order is fixed: (1) `adapter.validate_receipt(binding.receipt_identity)` and refuse before any other adapter operation (141-142); (2) `adapter.reconcile_sqlite_tail()` (143); (3) `state_digest()` pre, `attempt += 1`, checkpoint save (144-147); (4) `adapter.start_or_resume(binding)` → operation ids, checkpoint save (148-151); (5) loop skipping `adapter.is_complete`, injecting the crash (persisting `crash_consumed`, `last_crash_point`, incrementing `checkpoint`, and for the post-side-effect point also recording `post_state_digest`) before or after the idempotent application (153-175); (6) final `post_state_digest`, `completed_count = len(operation_ids)`, checkpoint save, return report (177-195). Idempotency itself is delegated to the injected adapter (`apply_idempotent`), not implemented in `recovery.py`. Returned report includes `attempts`, `checkpoints`, `operation_count`, `pre_state_digest`, `post_state_digest`, and a `NOT_OBSERVED` map with `archive reliability`, `archive scale`, `wall clock`, `protected media`, `provider/model behavior` (recovery.py:182-194).

The recovery apparatus is **not wired into `runner.py`**. `grep -rn "RecoveryHarness" src/` yields only its definition; it is exercised only by `tests/gate2/integration/test_recovery_apparatus.py` and `tests/gate2/integration/test_fault_refusal_cases.py` with test-local adapters. The executed-run path uses `runner.StageJournal` instead. These are two different durability/recovery models.

---

## 6. Preregistered bounds (frozen metric table)

Source: `runner.METRIC_DEFINITIONS` (runner.py:86-170), mirrored into the run preregistration as `metric_definitions` / `numeric_bounds` / `classification` / `evidence_declarations` (runner.py:700-714). Bound direction in `decision.decide`: a metric "crosses" only when at least one measured value is **greater than** the bound (`all(value <= bound for value in values)` → continue; decision.py:261). There are no lower bounds in the executed-run contract.

| Metric id | Unit | Repetitions | Bound (`max`) | Deficit class |
|---|---|---|---|---|
| `fixture_generation_wall_time` | milliseconds | 3 | 30000 | `C2-latency` |
| `stage_execution_wall_time` | milliseconds | 3 | 30000 | `C2-latency` |
| `restart_recovery_wall_time` | milliseconds | 3 | 30000 | `C5-recovery-time` |
| `peak_rss_bytes` | bytes | 1 | 200000000 | `C1-capacity` |
| `disk_space_growth_bytes` | bytes | 3 | 8000000 | `C1-capacity` |
| `artifact_integrity_mismatches` | artifacts | 3 | 0 | `C3-durability` |
| `restart_duplicate_writes` | writes | 3 | 0 | `C3-durability` |
| `restart_idempotent_replays` | applications | 3 | 24 (= jobs·stages, runner.py:152) | `C3-durability` |
| `repeatability_digest_mismatches` | digests | 1 | 0 | `C3-durability` |

`evidence_declarations` declares all nine as `"MEASURED"` (runner.py:710). Total observation rows in the committed receipt = 23 (7 metrics × 3 reps + 2 metrics × 1 rep). The committed `run-v2/preregistration.json` `numeric_bounds` exactly matches this table, and its `classification` maps each metric to the class above.

Derivations (verbatim from runner.py:92, 99-102, 109-112, 119-122, 129-132, 139-141, 148, 155-158, 165-168) are the declared measurement method; note they are prose declarations, not coded assertions — e.g. `peak_rss_bytes` derivation says "bytes on macOS, KiB x 1024 on Linux", implemented at runner.py:270-272.

For contrast, the F01 preregistration schema's runtime contract (src/gate2/preregistration.py) uses a different shape: closed `metric_definitions` with `{name, unit, aggregation}` list form via `metrics` (preregistration.py:154-163) and `numeric_bounds` map (137-138). The runner's run-preregistration is **not** that schema (see §7.5).

Decision classes and reachability (`src/gate2/decision.py`): `DeficitClass` values are `C1-capacity` … `C7-observability` (decision.py:24-31); `MECHANISM_BY_CLASS` maps `C2→scheduler`, `C3→persistence`, `C4→lease`, `C5→retry-backoff`, `C6→queue`; `C1` and `C7` map to `()` (decision.py:51-59). `Disposition` values are BR-1…BR-9 (decision.py:34-43); BR-7 is returned for a C7 crossing *even though C7 has no mechanism*, and BR-8 only when exactly one class survives and maps to a mechanism (decision.py:292-300). Every result is hard-coded `mechanism_eligible` only for BR-8, and `production_eligible/gate_promotion/mechanism_adopted` are always `False` (decision.py:85-97).

Committed outcome: `run-v2/receipt.json` `decision.disposition = "BR-1"`, `notes = ["the simpler design met every preregistered bound"]`, `smallest_missing_mechanism = null`, `disposition_digest = b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859`.

---

## 7. Verify / CLI surface

### 7.1 CLI subcommands (`src/gate2/cli.py:178-205`)

Exactly three subcommands exist:

| Command | Arguments | Behaviour |
|---|---|---|
| `run` | `--out` (required), `--expect-head` (optional), `--discard-artifacts` (flag) | calls `runner.execute_and_emit`, prints the receipt, exit 0 iff `receipt.security_verification.verified is True` (cli.py:163-175, 193-199) |
| `decide` | `--input`, `--contract`, `--git-root` (optional) | verifies first via `verify_evidence`, then derives disposition, requires the recomputed `disposition_digest` to equal `contract.decision_digest`; prints with SAFETY flags (cli.py:98-136, 181-186) |
| `verify` | `--input`, `--contract`, `--git-root` (optional) | `verify_evidence` + decision replay, exit 0 iff verified (cli.py:139-160, 187-192) |

`SAFETY` is hard-coded `{production_eligible: False, gate_promotion: False, mechanism_adopted: False}` (cli.py:16-20) and is merged into every output (cli.py:117, 127, 129, 158).

There is **NO** CLI subcommand for: preregistration freeze/seal, workload generation, run-receipt verification, recovery/checkpoint replay, lease acquisition, queue inspection, or evidence bundling. Confirmed by reading the parser construction (cli.py:178-199) — only three `add_parser` calls.

### 7.2 `verify_evidence` checks (`src/gate2/verify.py:255-580`)

In order: evidence/contract must be mappings; git provenance must resolve (`discover_git_root` → `resolve_gate2_provenance`); contract field set exactly `{dependency_heads, preregistration_path, preregistration_digest, freeze_digest, workload_digest, config_digest, fault_schedule_digest, metric_definitions, decision_digest, candidate}` (verify.py:27-28, 278-279); digests lowercase 64-hex; dependency heads exactly `{F01, F02}` with 40-hex sha/tree and equal to accepted heads; `candidate` exactly 40-hex sha/tree and equal to F02; metric definitions each with unit, repetitions ≥1, and at least one of `min`/`max` numeric; preregistration path inside carrier root, sha256-matching, parsed, re-derived through `Preregistration.from_payload(...).seal()` and compared byte-for-byte with `canonical_bytes()`; expected digests matched against the preregistration payload (`workload_identity.digest`, `configuration_identity.digest`, `canonical_digest(fault_schedule)`, dependency generations); metric definitions derived from `payload["metrics"]` + `numeric_bounds` + `fault_schedule.repetitions` (verify.py:371-386); evidence envelope field set exactly `_EVIDENCE_FIELDS = _CONTRACT_FIELDS | {version, observations}` (verify.py:29); envelope `version` must be `f03-evidence.v2` (verify.py:24, 391-395) — the historical `f03-evidence.v1` is explicitly refused; evidence declarations must cover exactly the preregistered metrics; per-observation: v2 `reason_provenance` must have schema `gate2.reason-provenance.v1`, state/reason-code agreement (`MEASURED↔OBSERVED`, `UNAVAILABLE↔SOURCE_UNAVAILABLE`, `INFERRED↔CONTEXT_INFERENCE`), and an `evidence_identity` equal to the observation's identity subset (verify.py:36-43, 436-463); metric identity/unit/status/class checks; per-carrier digest bindings; dependency id ∈ `{F01,F02,F01+F02}`; Attempt-4 exclusion on dependency id and carrier path (`_ATTEMPT_4`, `_normalize_attempt_token`, verify.py:25, 243-245, 513-516); carrier file must live under `carrier_root`, sha256 match, and contain exactly one matching record whose `metric_id`, `unit`, `value` agree (525-552); repetition index must be 1-based, within contract reps, and unique per metric; per-metric count equals declared repetitions; decision digest equality; and a disclosure list `declared_measured_without_observation` (576-593).

Provenance resolution (`resolve_gate2_provenance`, verify.py:224-240) resolves, freshly each call ("Deliberately uncached", 226-229): accepted heads (`resolve_accepted_heads`, 149-161: F01 `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` / tree `daea7e43cfae051a56927daaf51da5e2a221759d`; F02 `d8c42ba7c276e8df86991904efaf0dc09ed5fd01` / tree `720459d545f387688bd1eae1c9a5656d39b75aee`, verify.py:82-85); consumed contract fingerprints from committed git objects, never worktree bytes (164-183; paths/ids at 44-70); resource-policy v5 lease projection (186-240).

### 7.3 Frozen resource-policy projection and narrow YAML parse

`_F01_RESOURCE_POLICY` (verify.py:71-81) hard-codes `schema_version: 5` and `HEAVY_CPU: {policy: ADAPTIVE_MEASURED_LEASE, initial_max_concurrent: 2, calibration_target_max_concurrent: 3, fallback_max_concurrent: 1}`. `_resource_policy_lease` (verify.py:186-221) is a deliberately narrow indentation parser over the committed `resource-policy-v5.yaml` blob: top-level `resource_leases:` and `schema_version:`, two-space `HEAVY_CPU:` key, four-space scalar lines; malformed HEAVY_CPU leaves or absent declarations raise `ProvenanceError`. The parsed result must equal the frozen projection exactly (237-239), otherwise "resource policy v5 lease semantics do not match the frozen projection".

This is a **policy projection check**, not a lease broker: there is no acquisition, release, renewal, contention, or owner-tracking code anywhere in `src/gate2`.

### 7.4 Preregistration freeze seam (src/gate2/preregistration.py)

`Preregistration.from_payload(payload, consumed_contracts=..., resource_policy=...)` requires: nonempty exact fingerprint map whose key set equals `_FROZEN_CONTRACT_IDS` (8 ids, preregistration.py:32-41, 240-245); resource policy `schema_version == 5` (246-247); closed top-level key set of 15 keys (25-31); `schema_version == "gate2.preregistration.v1"` (114-115); closed nested shapes for `workload_identity, configuration_identity, fault_schedule, classification_rule, run_attempt_identity, policy_authority, resource_request, baseline` (42-51); identifier syntax and placeholder rejection everywhere (53-70, 90-109); no preselection fields (`desired_mechanism`, `adoption`, `disposition` — casefolded, 97-99); canonical JSON with no NaN (73-78); per-metric closed keys `{name, unit, aggregation}` (156-163); resource-lease concurrency semantics against the supplied policy, including `CALIBRATE_SEPARATELY` refusal and adaptive-cap checks (181-208). `seal()` = `sha256(canonical_bytes(payload))` → `FrozenPreregistration` holding immutable canonical bytes and digest (212-254).

### 7.5 Explicit schema-coverage gap (observed, not a proposal)

The executed-run artifacts use schema strings that have **no** JSON Schema file at HEAD:

- `runner.RUN_SCHEMA = "gate2.synthetic-run.v1"` (runner.py:57) — receipt written at runner.py:1020-1021.
- `runner.PREREGISTRATION_SCHEMA = "gate2.synthetic-run-preregistration.v1"` (runner.py:58) — written at runner.py:735-739.
- `workload.SyntheticFixture.to_dict()["schema"] = "gate2.synthetic-workload.v1"` (workload.py:103).
- `recovery._new_payload()["schema"] = "synthetic-recovery-apparatus-v1"` (recovery.py:77).

Search: `grep -rn "gate2.synthetic-workload\|gate2.synthetic-run\|synthetic-recovery-apparatus" schemas/` returned no matches (exit 1). `schemas/gate2/` contains only the four blobs in §1.3. The run receipt is therefore validated only by `runner._self_verify` (runner.py:1030-1125) plus integration tests, and the `verify`/`decide` CLI cannot consume it: `verify_evidence` requires the `f03-evidence.v2` envelope keys (`version`, `preregistration_path`, …) and an F01-schema preregistration with `contract_fingerprints`, `resource_policy_identity`, and `freeze_digest` (verify.py:27-35, 389-395; preregistration.py:25-31), none of which the runner writes. The runner's `run_attempt_identity` is also shaped `{run_id, receipt_identity}` (runner.py:719-722) while the F01 shape requires `{run_id, attempt_id}` (preregistration.py:47).

### 7.6 Capability / subsystem existence confirmation

| Claimed subsystem | Exists in Gate-2 code? | Evidence |
|---|---|---|
| Lease broker | **NO** | `src/gate2/` has 10 modules only (`ls src/gate2/`); `grep -rn "LeaseBroker\|lease_broker"` → no matches. "lease" appears only as a deficit class / mechanism name (decision.py:47,55,67), preregistration policy validation (preregistration.py:181-208), and the verify resource-policy projection (verify.py:71-81, 186-240). |
| `protocol.py` | **NO at HEAD** | `git cat-file -e HEAD:src/gate2/protocol.py` → `fatal: path 'src/gate2/protocol.py' does not exist in 'HEAD'`. A blob for it does exist in certified commit `88bff2e1be00bf3717a48c00a3529cabce3d16b5` (`git cat-file -t 88bff2e…:src/gate2/protocol.py` → `blob`) and is referenced only as a consumed contract fingerprint (`_F01_CONSUMED_OBJECT_CONTRACTS`, verify.py:60-70, 173-180). |
| Queue subsystem | **NO** | No queue module/class in `src/gate2/`; "queue" appears only as `MECHANISMS`/`MECHANISM_BY_CLASS[C6]`/`REQUIRED_MEASURED_PATTERN` strings (decision.py:47,57,64). |
| Cache subsystem | **NO** | "cache" appears only as a mechanism name and required-pattern string (decision.py:47,63). |
| ANN / vector store | **NO** | "vector" appears only in `FaultClass.F_RESTART_RECONSTRUCTION`'s `decision_vector_a/b` payload keys (faults.py:87) and the `vector-persistence` mechanism string (decision.py:48,68). No index type, no embeddings, no store code. |
| Checkpoint subsystem | **PARTIAL / apparatus-only** | `recovery.py` requires an externally injected `adapter` and is exercised only by tests; no adapter implementation ships in `src/gate2`. The executed path uses the `journal.jsonl` replay instead. `grep -rn "reconcile_sqlite_tail"` shows the only call site is `recovery.py:143` inside the harness. |
| Media / archive / model / provider runtime | **NO** | Module docstrings state none is touched (workload.py:1-5; runner.py:19-30); `grep -ni "media\|codec\|duration\|pts\|frame\|bitrate" src/gate2/workload.py src/gate2/runner.py` returns only the "no media" disclaimer lines and `clock.resolution`. |

---

## 8. Explicit NON-CAPABILITIES for a representative (real-archive) workload profile

Each item below is a dimension a real-archive representative profile would have to express, which the current code **cannot** express. The reason is the exact mechanism or bound in code.

1. **Concurrency > 1 / multi-executor / parallel writers.** `WorkloadSpec.concurrency` is bounded `(1, 1)` (workload.py:24); the frozen run is `concurrency=1` (runner.py:76), `_environment()["concurrency"] = 1` (runner.py:291), `resource_request.concurrency = 1` (runner.py:728). The decision layer can classify `C4-concurrency → lease` (decision.py:55) but no workload can produce a concurrency observation.
2. **Any payload larger than 1 MiB per stage, or more than 8 MB total.** `artifact_bytes` bound `(1, 1_000_000)` (workload.py:22); total product check `> 8_000_000` refuses (workload.py:27, 58-59). A representative archive profile (TB-scale, per-item multi-GB) cannot be parameterized.
3. **Heterogeneous item sizes / durations / bitrates / codecs / resolutions / PTS.** `artifact_bytes` and `cost_units` are scalars applied uniformly to every stage and job (workload.py:138-139). `WorkloadSpec` has no media fields at all (workload.py:32-45); the artifact is uniform random bytes (`bytes(rng.randrange(256) …)`, workload.py:139), and "media" appears only in disclaimers (workload.py:3, runner.py:27).
4. **More than 100 jobs or more than 20 stages per job.** Bounds `jobs (1,100)` and `stages (1,20)` (workload.py:20-21). Stage count is per-spec, not per-job.
5. **Non-uniform job topology / DAG dependencies / variable stage counts.** Topology is a complete rectangular grid, all jobs have exactly `stages` stages (workload.py:136-141; executor loops identically runner.py:478-479). There are no dependency edges between stages, jobs, or archives.
6. **Any work cost not linear in stage index and identical across jobs.** `cost_units = spec.cost_units * (stage_index + 1)` (workload.py:138); `stage_work_digest` iterates `units` sha256 rounds over the artifact (runner.py:308-317). There is no CPU-vs-IO-vs-GPU mix, no decode/transcode cost model, no per-tool cost.
7. **A fault schedule other than "one interruption per repetition at the same fixed stage index".** `INTERRUPTION_MODE` is a single frozen string (runner.py:84); the schedule is `(repetition, rng.randrange(jobs), fault_position)` per repetition (workload.py:144-147), and `fault_position` must be one stage index `< stages` (workload.py:56-57). The executor injects exactly that crasher (`runner.py:484-490`, 755-767).
8. **Fault classes other than H (interrupted recovery) and E (repeated idempotency key) executed against the workload.** The 13-class taxonomy exists (faults.py:16-29) but the run only evaluates H and E, and only from already-executed observations (runner.py:597-630, 1109-1116). B/C are explicitly `NOT_YET_HARNESSED`; D/G `UNREACHABLE` (faults.py:37-39). L (concurrent writer) is unreachable in a `concurrency=1` runner.
9. **Crash/power-loss/hardware or OS-level durability.** "Durable" here means stdlib `fsync` on the artifact file + parent directory and on the journal file (runner.py:320-336, 412-422), plus `os.replace` atomicity. `F_FULLFSYNC`/storage-hardware flush is explicitly `NOT_OBSERVED` (runner.py:28-30, 185, 294-296). A real-archive profile on network/object storage cannot be represented.
10. **Recovery of an externally authoritative product journal / database.** `RecoveryHarness` is an apparatus around an injected adapter (`adapter: Any`, recovery.py:117-122); the adapter (including `reconcile_sqlite_tail`, `start_or_resume`, `apply_idempotent`, `mark_complete`) is not implemented in `src/gate2`. The executed path's journal is a per-repetition JSONL of stage applications only (runner.py:343-430), not a product work queue or task journal.
11. **Latency percentiles / distributions / variance-based bounds.** The decision rule is a flat upper bound per metric: cross only if some value `> bound`, else continue (decision.py:261); no percentile, no variance, no confidence interval, no sample-size logic. `MeasurementSet.summarize` offers only `n/min/median/max` and `is_distribution = n>=2` (measure.py:121-138) and is not used by the run path (§4.3).
12. **Minimum-throughput / SLO lower bounds.** Bounds are `max` only in the executed contract (runner.py:86-170, 994-995); `decide` never checks a lower bound (decision.py:230-274). `verify_evidence` accepts a `min` field in metric definitions (verify.py:317-319) but the decision engine ignores it. Zero throughput would pass every preregistered bound.
13. **Throughput as a preregistered/decision metric.** `stage_throughput_stages_per_second` and `artifact_write_throughput_bytes_per_second` are computed only into `receipt.derived_observations` (runner.py:795-798, 937-947) — they are descriptive, have no metric id, no bound, no deficit class, and no carrier.
14. **Per-metric repetition counts in the F01 verified contract.** The run preregistration carries per-metric repetitions (`peak_rss_bytes` = 1, others 3; runner.py:117, 90, 152, 163), but `verify_evidence` re-derives *all* metric repetitions from `payload["fault_schedule"]["repetitions"]` (verify.py:383), so an F01 contract cannot express mixed per-metric sample counts.
15. **Mixed real input identity / source media provenance.** The only workload identity inputs are commit SHAs `f01_sha`, `c04_sha`, `e05_sha` and a `config_digest` (workload.py:40-43, runner.py:659-662); there is no archive path, file list, media hash, camera/proxy identity, or source-revision manifest in the workload contract. `C04_SHA`/`E05_SHA` are hard-coded literals (runner.py:66-67).
16. **Host-independent representative capacity measurement.** Capacity evidence is a single-process `ru_maxrss` and a `st_size`/`st_blocks` walk (runner.py:270-272, 540-548), explicitly "single local observations of this synthetic run; they are not reproducible identity" (runner.py:950-953). Multi-host, cgroup/container memory, page-cache, filesystem-type, and device-queue behaviour cannot be expressed.
17. **Queue/cache/scheduler/lease/vector/drive/proxy mechanism observations.** All seven exist only as *mechanism names* with prose `required_measured_pattern` strings (decision.py:46-71) and as deficit-class mappings (51-59). No probe, metric, workload dimension, or injector produces their required measurements.
18. **Workload fixture serialized at archive scale.** The fixture's `to_dict()` embeds every stage's payload as `artifact_hex` (workload.py:107-115), and `fixture_digest` hashes those bytes (`to_bytes`, workload.py:117-122). Fixture identity therefore materializes the whole payload twice (hex expansion) in memory; it is bounded by the 8 MB total-artifact rule (workload.py:27, 58-59).

---

## 9. Test coverage map

Counts are `wc -l` line counts; names are the actual `def test_` functions in the pinned blobs.

| File (lines) | Invariants pinned |
|---|---|
| `tests/gate2/integration/test_synthetic_run_execution.py` (173) | Executed run measures **every** preregistered metric, self-verifies, derives BR-1, reports job completion and fault H/E PASS from executed observations (41-102); interruption resumes from journal with `recovered_stages == 1`, `idempotent_replays == 1`, `duplicate_writes == 0`, all stages completed, zero integrity mismatches (104-117); tampered artifact detected (`verify_persisted_artifacts.mismatches == 1`, `verified is False`) (119-134); stale `--expect-head` refuses **before** creating the output dir (136-140); two independent runs reproduce fixture digest, artifact manifest, preregistration digest and disposition digest but not wall clock (142-155); CLI `run` exits 0 and prints BR-1 (156-166); CLI stale base exits 2 with no output dir (168-173). |
| `tests/gate2/integration/test_synthetic_run_evidence_bundle.py` (150) | Committed `run-v2` and `run-v2-confirmation` receipts both self-verified, `scope=synthetic_generated_only`, preregistration recorded before observations, safety flags false, bound to 40-hex head and 64-hex source digest (51-66); fault evidence H/E derived from executed observations with capability HARNESSED, detected, PASS, 64-hex payload digest (68-79); every preregistered metric has a committed carrier whose hash and value match rows with declared repetition coverage (81-104); identity reproducible across independent invocations (106-116); committed `journal.jsonl` files parse under the real fail-closed loader, fully complete, completion never before artifact (118-132); disposition BR-1 with no mechanism adopted (134-143); archive/model/provider/production remain NOT_OBSERVED (145-150). |
| `tests/gate2/integration/test_recovery_apparatus.py` (363) | Binding accepts real F01 digest and rejects non-digests (45); public recovery API importable without collection failure (104); E05 receipt validated **before** sqlite-tail reconciliation and before any journal/write (108-135, 248-262); exact dependency/workload binding refuses stale identity and stale manifest/generation/space/receipt fields (263-284); corrupt or partial checkpoint fails closed (285-293); restart replay converges at both crash points without duplicate canonical writes (294-307); checkpoint contains measurements only, never a second journal or provenance copy (308-320); report exposes explicit NOT_OBSERVED scopes and deterministic digests (321-335); NOT_YET_HARNESSED/UNREACHABLE faults never report PASS (336-349); recovery run touches no protected media/network/model runtime (350-363). |
| `tests/gate2/integration/test_fault_refusal_cases.py` (250) | Detected blocked-prerequisite faults report PASS (83-120); H false-success (`recovery_swallowed=True`) is detected as FALSE_SUCCESS (121-135); unsupported fault classes never PASS (136-142); crash-then-resume preserves idempotent application (143-163); refused receipt identity fails closed before tail/state (164-171); tampered/partial/invalid-measurement/stale-binding checkpoints refuse (172-233); unsupported crash point refuses without adapter side effects (234-242); `RecoveryBinding` rejects malformed generation sha and empty identity (243-250). |
| `tests/gate2/integration/test_preregistration_contract.py` (392) | Freeze is canonical and binds inputs/authority (56); invalid or preselection inputs fail closed (81); descriptive baseline storage/index identity is not mechanism preselection (88); resource concurrency follows policy without a historical ceiling (94); runtime seal matches `schemas/gate2/preregistration.json` for threshold and empty-fault cases (105); Draft 2020-12 validates the sealed payload and rejects placeholders/zero-sentinel across value categories and identifier fields (130-392). |
| `tests/gate2/integration/test_scale_restart_decision.py` (203) | Receipt binds exact dependencies and synthetic scope (35); only carried metrics are measured, unavailable ones are explicit NOT_OBSERVED (45); workload bounds and freeze recorded before measurements (62); rebuilt metrics bind git objects, frozen F01 preregistration and exact carriers via the CLI (80). |
| `tests/gate2/integration/test_cli.py` (229) | No mechanism-preselection CLI option (86); `decide` deterministic with fixed safety flags (94); decision rows receive candidate identity from verified evidence (120); request cannot supply a mechanism field (143); changed raw carrier digest fails before decision (151); `verify` calls the bound verifier and keeps safety flags, accepts explicit `--git-root`, rejects a forged decision digest (170-228). |
| `tests/gate2/unit/test_workload.py` (86) | Fixture preserves accepted F01 sha (20); identical complete identity ⇒ identical bytes/digest/fault schedule (35); any identity or dimension change changes generation (50, parametrized); dimensions are explicitly bounded (64); fixture is generated data and encodes no runtime provenance (69); generation opens no files, uses no network, reads no clock (79). |
| `tests/gate2/unit/test_verify.py` (732) | Git-object provenance (168-197, 599-619); only `f03-evidence.v2` admitted, v1 downgrade and historical v1 NOT_OBSERVED rejected (223-248); exact current v2 evidence accepted (214, 430); F01 preregistration freezing/canonical bytes/freeze-digest rebound attempts rejected (249-282, 589); strict field sets, unit/class/status/repetition/carrier-path/carrier-hash/carrier-value checks (283-430, 674-692); reason-provenance state/identity rules (441-515); Attempt-4 provenance exclusion including `attempt-40` false positive and path variants (515-551); forged contract bounds/classes and top-level candidate mismatch rejected (569-588); cross-metric carrier substitution rejected (661); declared-MEASURED-without-observation disclosed (693). |
| `tests/gate2/unit/test_decision.py` (149) | BR-1 clean negative never adopts (48); missing carrier ⇒ BR-7 (59) and cannot be ignored when another metric crosses (64); invalid policy/protocol fail closed (76); unreproduced/ambiguous crossings fail closed (82); C1/C7 unmapped fail closed (90); BR-8 never becomes adoption (97); Attempt-4 numbers without current carrier not measured (104); dependency/frozen-identity mismatch fail closed (113); joint F01+F02 preserves both pinned sources (120); invalid classification/bounds fail closed (127); repetition coverage required before BR-1/BR-8 (134); unmet preconditions and mechanism preselection closed (142). |
| `tests/gate2/unit/test_faults.py` (106) | 13 stable ids with explicit capability states (14); required faults deterministic, detected, pure (26); unavailable faults never PASS; unknown fault refuses (44); schedule payload-deterministic without wall clock/threads (54); corrupt-at-rest JSON cases (61-91); H outcome semantics (92). |
| `tests/gate2/unit/test_measure.py` (110) | Exactly the five canonical evidence classes (15); measurement requires evidence class and derivation, finite numeric value, no decision label (22-56); NOT_OBSERVED carries status/reason, no class, no decision label, unicode casefold cannot hide ASCII labels (29-56); single sample is not a distribution (57); serialization digest-deterministic (64); metric-id placeholder policy (83-101); package exports the current seam (102-110). |
| `tests/gate2/unit/test_preregistration.py` (377) | Freeze deterministic and digest tracks material inputs (64); sealed views cannot mutate canonical payload/digest (84); null/placeholder/stale fingerprint maps and missing contracts fail closed (99-130); closed top-level/nested key sets (131); prospective decision fields rejected (143); descriptive baseline allowed (150); fault-event and metric closed-schema types (162-219); identifier placeholder/casefold policy (231-377). |

Additional wiring fact for the test map: `test_synthetic_run_evidence_bundle.py` reads `BUNDLE_ROOT / name / "receipt.json"` for `RUN_NAMES = ("run-v2", "run-v2-confirmation")` (tests/gate2/integration/test_synthetic_run_evidence_bundle.py:26-49) — the committed bundle is the artifact under test, not a regenerated run.

---

## Appendix A — searches run for absence claims

- `ls src/gate2/` → 10 modules listed in §1.1; no `protocol.py`, no lease/queue/cache/ANN module.
- `git cat-file -e HEAD:src/gate2/protocol.py` → `fatal: path 'src/gate2/protocol.py' does not exist in 'HEAD'`.
- `git cat-file -t 88bff2e1be00bf3717a48c00a3529cabce3d16b5:src/gate2/protocol.py` → `blob`.
- `grep -rni "lease\|queue\|cache\|ann\b\|vector\|sqlite\|broker" src/gate2/*.py` → only decision-mechanism strings, preregistration lease-policy validation, recovery `reconcile_sqlite_tail` call, and verify resource-policy parsing (all cited in §7.6).
- `grep -rn "gate2.synthetic-workload\|gate2.synthetic-run\|synthetic-recovery-apparatus" schemas/` → no matches (exit 1).
- `grep -rn "from gate2.measure\|from gate2 import measure\|MeasurementSet\|Measurement(" src/ tests/` → module, package export, and `tests/gate2/unit/test_measure.py` only.
- `grep -ni "media\|codec\|duration\|pts\|frame\|bitrate\|resolution" src/gate2/workload.py src/gate2/runner.py` → only "no media" disclaimers and clock resolution.
- `ls docs/agent-runs/2026-10-25-g2-1-3-representative-workload-profile/` → absent at audit start (lane directory created by this memo; no other files written).
