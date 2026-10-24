# Lane memo — existing Gate-2 synthetic execution paths (read-only recon)

Base: `fe2e5352a284f0ce39012eb42f062cd3a47681e2` (branch `implementation/g2-reliability-workloads-20261025`).
Method: source reads + `git hash-object` + pytest runs. No production file edited; no wall-clock/memory number invented below.
Manifest: `[M]` = implemented code; `[T]` = synthetic test evidence (executed); `[H]` = recorded in a checked-in artifact from a prior run (not re-observed here); `NOT_OBSERVED` = not available.

## 1. Module inventory — `src/gate2/`

All 9 modules are import-pure at module scope; only `cli.py` and `recovery.py` have side effects.

- `src/gate2/__init__.py` [M] L3-4 re-exports `CANONICAL_EVIDENCE_CLASSES, NOT_OBSERVED, Measurement, MeasurementSet` (from `.measure`) and `FrozenPreregistration, Preregistration, PreregistrationError` (from `.preregistration`). It does **not** export `workload`, `faults`, `decision`, `recovery`, `verify`, `cli`.
- `src/gate2/workload.py` [M] pure — no FS/clock/network/global RNG. `WorkloadError(ValueError)` L15; `_LIMITS` L19-26 (jobs 1-100, stages 1-20, artifact_bytes 1-1e6, cost_units 1-1e6, concurrency 1, repetitions 1-100); `_MAX_TOTAL_ARTIFACT_BYTES=8_000_000` L27. `@dataclass(frozen=True) WorkloadSpec` L32-74 with `__post_init__` bounds L46-63 and `to_dict()` L66. `SyntheticStage` L77 (`artifact_digest` prop = sha256), `SyntheticJob` L88, `SyntheticFixture` L94 (`uses_wall_clock=False` L100, `to_dict()` L101 schema `gate2.synthetic-workload.v1`, `to_bytes()` L117 canonical JSON, `fixture_digest`/`generation_id` L123-126 = sha256 of bytes). `generate(spec: WorkloadSpec) -> SyntheticFixture` L129-148: seeds `random.Random` from sha256(canonical spec incl. all four identity digests) L132-135; stage cost `spec.cost_units*(stage_index+1)` L138; `fault_schedule` L144-147 = per-repetition `(rep, randrange(jobs), fault_position)`.
- `src/gate2/faults.py` [M] pure (hashlib/json only, no I/O). `Capability(str,Enum)` L10; `FaultClass(str,Enum)` L16 (a–m, 13 classes); `InjectionError(ValueError)` L32; `FAULT_CLASSES` L36; `InjectionResult` frozen L42-48; `capability(fault_class) -> Capability` L60-67; `inject(fault_class, payload: Mapping) -> InjectionResult` L69-145 (sha256 of canonical payload L74, non-HARNESSED short-circuit L77-79, per-class detection L81-141, `disposition = "PASS" if detected else "NOT_TRIGGERED"` L144). Mutates nothing.
- `src/gate2/decision.py` [M] pure. `DeficitClass` L24-31 (C1..C7); `Disposition` L34-43 (BR-1..BR-9); `MECHANISMS` L46-49 (9 names); `MECHANISM_BY_CLASS` L51-59 (C1→(), C2→scheduler, C3→persistence, C4→lease, C5→retry-backoff, C6→queue, C7→()); `REQUIRED_MEASURED_PATTERN` L61-71; `DecisionResult` frozen L77-97 (`to_dict()` L85 adds `production_eligible/gate_promotion/mechanism_adopted=False` + `disposition_digest` L96); `decide(*, bounds, observations, classification, dependency_heads, freeze_digest, workload_digest, config_digest, fault_schedule_digest, expected_repetitions=None, unmet_preconditions=(), policy_decision="ALLOW", crossing_reproduced=True, protocol_valid=True, evidence_valid=False) -> DecisionResult` L203-301. Order: BR-9 L216 → BR-2 L219 → BR-3 L222/L225 → per-metric carrier binding L239-259 → BR-7/BR-1 L276-284 → BR-4 L285 → BR-5 L287 → BR-7 for C7 L292 → BR-6 L296 → BR-8 L299.
- `src/gate2/measure.py` [M] pure. `CANONICAL_EVIDENCE_CLASSES` L12-15; `NOT_OBSERVED` sentinel L34-44; `Measurement` frozen L51-103 with `measured(...)` L61-79 (numeric/finite/derivation/evidence-class guards) and `not_observed(...)` L82-89; `MeasurementSet` L106-147 (`add`, `measured()`, `not_observed()`, `summarize(metric_id)` L121 returning n/min/median/max/is_distribution, `to_dict()` L140 schema `gate2.measurement.v1` + digest).
- `src/gate2/recovery.py` [M] filesystem side effects only (checkpoint file), no clock/network. `RecoveryRefusal(RuntimeError)` L17; `RecoveryBinding` frozen L21-46 (7 digest fields validated length 40/64 + hex L34-43, 3 identity strings L44-46); `_write_checkpoint(path,payload)` L61-69 (`.tmp` + fsync + `os.replace`, sealed envelope L57-58); `_read_checkpoint(path,binding)` L87-110 (JSON → integrity → closed key set → schema → binding digest → int/bool types, all failures wrapped as `RecoveryRefusal`); `RecoveryHarness` L113-192: `__init__` L114, `open(cls, checkpoint_path, binding, adapter)` L121-129 (reads existing or writes fresh), `_save()` L131, `run(self, crash_point: str | None = None) -> dict[str, Any]` L134-192 (validates crash_point L135; receipt first L138; `reconcile_sqlite_tail` L140; start_or_resume L145; per-op `is_complete`→`apply_idempotent`→optional crash raise L159/L167→`mark_complete` L168; returns attempts/checkpoints/operation_count/pre-/post-state digests + hard-coded `NOT_OBSERVED` scopes incl. `"wall clock"` L185-191).
- `src/gate2/preregistration.py` [M] pure. `PreregistrationError(ValueError)` L16; 15 closed top keys L25-31; 8 frozen contract ids L32-41; `_validate_values` L90-109 (rejects placeholders/preselection keys/non-finite/zero-digests); `_validate_payload` L112-209 (schema `gate2.preregistration.v1` L114; resource-policy identity L177; contract fingerprints L179; resource_request semantics L194-208); `FrozenPreregistration` L212-231 (`payload` from immutable bytes L221, `canonical_bytes()` L230); `Preregistration` L234-254 (`from_payload(..., *, consumed_contracts, resource_policy)` L240-249, `seal()` L251-254).
- `src/gate2/verify.py` [M] **side effects: subprocess `git` only** (no worktree writes). `_ACCEPTED_DEPENDENCY_HEADS` L82-85 = F01 `345f9526d54f4fbd582c15f4f0b613bc8ab3996e`/tree `daea7e43…`, F02 `d8c42ba7c276e8df86991904efaf0dc09ed5fd01`/tree `720459d5…`; `ProvenanceError` L89; `discover_git_root(start) -> Path | None` L103-120; `git_blob_sha(data: bytes) -> str` L123-126; `resolve_accepted_heads(git_root)` L153-166; `resolve_contract_fingerprints(git_root)` L169+; `resolve_gate2_provenance(git_root_text)` L224-240; `canonical_digest(value)` L243-248; `verify_evidence(evidence, expected_contract, *, carrier_root=None, git_root=None) -> dict[str, Any]` L251+ returns `{"verified", "errors", ...}` and fails closed on envelope v1, carrier content/value/hash, provenance, decision digest.
- `src/gate2/cli.py` [M] FS read + stdout write + calls verifier (which shells to git). `SAFETY` L16-20; `_read_json` L24; `_write_json` L34; `_frozen_inputs` L38-64; `_bind_rows` L67-79 (mutates rows: `dependency_id`→`H3-*`, candidate sha/tree); `_derive_disposition` L81-95 → `decide(... evidence_valid=True)`; `cmd_decide(args)` L98-136 (unknown-field rejection L101-108, verify L114, disposition-digest equality L123, scope `synthetic/generated` L129); `cmd_verify(args)` L139-160 (replays decision, `decision_replayed=True`); `main(argv=None) -> int` L163-183 (`decide`/`verify`; `--input`, `--contract`, optional `--git-root`; failure prints `gate2: {exc}` to stderr, returns 2).

## 2. Test → symbol map (`tests/gate2/**`, 11 files, 815 tests)

Pure-function/unit (no real workload or journal):
- `unit/test_workload.py` (83 ln) → `WorkloadSpec`, `generate`: determinism L40, identity sensitivity L53-63, bounds L66-80, no-runtime-provenance L83, monkeypatched `open`/`socket`/`time.time` refusal L90-98.
- `unit/test_faults.py` (106 ln) → `capability`, `inject`, `FaultClass`; taxonomy L14, determinism+purity L26, refusal L44, `L_CONCURRENT_WRITER` schedule L54, corrupt-at-rest L61/L68, `H_INTERRUPTED_RECOVERY` outcomes L92.
- `unit/test_decision.py` (149 ln) → `decide`/`Disposition` — joint pinning L120, invalid class/bounds L129, repetition coverage L134, precondition+preselection L140.
- `unit/test_measure.py` (110 ln) → `Measurement`, `MeasurementSet`, `NOT_OBSERVED`.
- `unit/test_preregistration.py` (377 ln) → `Preregistration.from_payload`, `seal`, `FrozenPreregistration`, closed-key/placeholder refusals.
- `unit/test_verify.py` (732 ln) → `verify_evidence`, `resolve_*`: **real git-object resolution** `test_consumed_contract_fingerprints_are_derived_from_real_git_objects` L168 and `test_accepted_generations_resolve_to_declared_commits_and_trees` L178, `test_all_consumed_fingerprints_resolve_from_the_accepted_f01_commit` L599, `test_docs_fingerprints_do_not_track_worktree_bytes` L618; remainder are envelope mutation/refusal assertions against an in-tmp fixture (`bound_pair` L162).

Real execution of the substrate (synthetic test evidence):
- `integration/test_recovery_apparatus.py` → **real `RecoveryHarness`** over tmp_path checkpoints with in-memory fake journals: ordering L98, refused receipt L113, E05-binding refusal L125, accepted-receipt precedence L238, stale binding L253/L264, corrupt checkpoint L275, **crash→resume idempotency** `test_restart_replay_converges_without_duplicate_canonical_writes` L284, checkpoint-not-journal L298, NOT_OBSERVED scopes L311, unavailable faults L326, no-network L340.
- `integration/test_fault_refusal_cases.py` → **real `faults.inject` + real `RecoveryHarness`** (docstring L1-6 explicitly: "asserts the observed outcome, so a fabricated fault transcript cannot satisfy these tests"): A L83/L92, F L98, J L106, K L113, H L121, unavailable enum L136, **crash→resume** `test_crash_then_resume_preserves_idempotent_application` L143 (asserts `attempts==2`, no double-apply), refusals L164-248.
- `integration/test_cli.py` → `cli.main` boundary: no `--mechanism` option L118, deterministic + safety flags L127, candidate binding into rows L160, request-side mechanism rejection L171, fail-closed before decision L180, verify/replay L195/L213/L228. **`verify_evidence` and `decide` are monkeypatched** in most cases; only the unknown-field/argparse cases exercise real code.
- `integration/test_preregistration_contract.py` (392 ln) → preregistration schema/contract refusals (static artifacts + pure functions).
- `integration/test_scale_restart_decision.py` (203 ln) → reads checked-in `metrics-001`/`metrics-003` bundles; **real** `resolve_accepted_heads` L88, `resolve_contract_fingerprints` L108, `verify_evidence` L136, `cli.main(["decide", ...])` L141; asserts recorded receipts. It does **not** generate a workload or execute recovery.

**No test threads workload→fault→recovery→decision end-to-end.** The closest true chain is `experiments/gate2_evidence_rebuild.py` (generate → inject → crash/resume → time → preregister → decide → CLI replay), and **no pytest test or CI job invokes it** (grep over `tests/`, `.github/` = zero hits; only docs reference it, e.g. `docs/agent-runs/2026-10-24-deepseek-pr-convergence/GATE2_CONVERGENCE_REPORT.md:221,263`).

## 3. Fault capability matrix (`src/gate2/faults.py:37-39`)

Quoted sets: L37 `_UNREACHABLE = {FaultClass.D_RETRY_FAILED_JOB, FaultClass.G_PROJECTION_REBUILD}`; L38 `_NOT_YET_HARNESSED = {FaultClass.B_DURING_ATTEMPT, FaultClass.C_PARTIAL_ARTIFACT}`; L39 `_HARNESSED = set(FAULT_CLASSES) - _UNREACHABLE - _NOT_YET_HARNESSED`.

| class | capability | proof |
|---|---|---|
| A_BEFORE_STAGE_START | HARNESSED | `tests/gate2/integration/test_fault_refusal_cases.py:83,92`; `experiments/gate2_evidence_rebuild.py:317` |
| B_DURING_ATTEMPT | NOT_YET_HARNESSED | `test_fault_refusal_cases.py:133-140`; `unit/test_faults.py:44` |
| C_PARTIAL_ARTIFACT | NOT_YET_HARNESSED | same L133-140 / L44 |
| D_RETRY_FAILED_JOB | UNREACHABLE | `experiments/gate2_evidence_rebuild.py:327`; `unit/test_faults.py:44` |
| E_REPEATED_IDEMPOTENCY_KEY | HARNESSED | `unit/test_faults.py:26-40` |
| F_RESTART_RECONSTRUCTION | HARNESSED | `test_fault_refusal_cases.py:98`; rebuild L319 |
| G_PROJECTION_REBUILD | UNREACHABLE | `unit/test_faults.py:44` |
| H_INTERRUPTED_RECOVERY | HARNESSED | `unit/test_faults.py:92-105` (`FALSE_SUCCESS` + `RECOVERY_OUTCOME_NOT_OBSERVED`); `test_fault_refusal_cases.py:121` |
| I_CORRUPT_AT_REST | HARNESSED | `unit/test_faults.py:61,68` |
| J_POST_SUCCESS_INVALIDATION | HARNESSED | `test_fault_refusal_cases.py:106`; rebuild L323 |
| K_IDENTITY_DRIFT | HARNESSED | `test_fault_refusal_cases.py:113`; rebuild L325 |
| L_CONCURRENT_WRITER | HARNESSED | `unit/test_faults.py:54-59` (deterministic schedule tuple) |
| M_REFERENTIAL_DIVERGENCE | HARNESSED | `unit/test_faults.py:26-40` |

Non-HARNESSED injectors always return `disposition == capability.value` and `detected is False` (`faults.py:77-79`); `test_unavailable_faults_never_pass_and_unknown_fault_refuses` (`unit/test_faults.py:44`) enforces this over all 13.

## 4. Measurement instrumentation (whole repo search)

- `time.perf_counter_ns` — **only** `experiments/gate2_evidence_rebuild.py:75,83,198,220,222,259,261` (module-level timer strings + `_measure_*`). No occurrence anywhere in `src/gate2/**`.
- `time.monotonic` — only `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:67,84,111` and `src/gate3/lease.py:124,126,154,157,161`.
- `time.time` — only `src/gate3/lease.py:39,41,82,88,92,109,141,142` and `src/gate3/verify.py:132`; also monkeypatched-to-forbid in `tests/gate2/unit/test_workload.py:5,91`.
- `resource.getrusage` — **0 hits**. `psutil` — **0 hits**. `os.times` — **0 hits**.
- `tracemalloc` — only `tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py:18,178,181,183`; **not** in Gate-2.
- `/proc` — only policy/attestation strings, never runtime reads: `src/gate0/launcher_attestation.py:15,30`, `src/gate0/contracts/validator.py:360`, `tests/gate0/integration/test_preflight_egress.py:153`.
- Definitive statement: **`src/gate2/**` contains no clock, memory, or disk-growth instrumentation at all.** The only Gate-2 timing lives outside the package in the untested `experiments/gate2_evidence_rebuild.py`. `peak_memory` is declared as metric with derivation "no memory instrumentation exists in the synthetic apparatus" (`experiments/gate2_evidence_rebuild.py:102`) and emitted as `NOT_OBSERVED`/`SOURCE_UNAVAILABLE` (L628-633). Disk/index byte growth is measured nowhere. `generation.json`-recorded host identity = `platform macOS-27.0.1-arm64`, `CPython 3.14.9` [H].

## 5. Fixture-identity blob hashes vs `gate2-readiness.md:9-11`

`git hash-object` in worktree: `workload.py` `dcba4d5163f36a118a2095b198b4310b17f9899a` → **MATCHED**; `faults.py` `a5313492798ea7701f8335b7ae17799411da3049` → **MATCHED**; `decision.py` `82ff6ef81c06f3630b11c9099a65d02bfc3f409b` → **MATCHED**. All three current.

## 6. Commands and observed results (this lane, base `fe2e5352`)

- `PYTHONPATH=src:experiments:scripts .venv/bin/python -m pytest -q tests/gate2` → `815 passed in 14.18s` (Python 3.14.9 / pytest 8.3.3).
- CI smoke subset (`python-synthetic-smoke.yml`, 6 files) → `78 passed in 14.71s`. Note: of those, Gate-2 contributes only `tests/gate2/unit/test_faults.py`; no Gate-2 integration/workload/decision test is in CI.
- `bash scripts/verify-workspace.sh` → `Verification failed with 4 failure(s).` and `DISABLED  development source authorization: DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`. Failures: branch is not `main`; "Python bootstrap or curation script does not compile"; "reference-pack source/map integrity check failed"; "prototype .env.local is absent or not ignored" — all worktree/local-environment conditions, none Gate-2 related, none introduced by this lane (script is read-only by its own header).

## 7. GAP LIST — WBS G2.2.1

G2.2.1 asks: *execute representative bounded generated workloads and interruptions; record latency, throughput, space growth, restart identity and integrity.*

| capability | status | evidence |
|---|---|---|
| bounded generated workload | EXISTS but not representative: `jobs=4, stages=3, artifact_bytes=64, cost_units=5, repetitions=2` (`experiments/gate2_evidence_rebuild.py:192-212`, receipt `metrics-003/measurement.json`) | [H] |
| interruptions / crash-resume | EXISTS: `after_side_effect_before_completion` and `before_action` (`recovery.py:135`, proven `test_fault_refusal_cases.py:143`, `test_recovery_apparatus.py:284`) | [M]/[T] |
| restart identity + integrity | EXISTS: binding digests, checkpoint `integrity_sha256`, pre/post state digests, `fixture_digest`; proven by refusal tests | [M]/[T] |
| latency | PARTIAL: only `fixture_generation_wall_time` and `restart_recovery_wall_time` (2 reps); recorded `[0.135, 0.101041]` ms and `[1.097417, 1.026208]` ms at base `17edacbe…` | [H] |
| throughput | **ABSENT** — no ops/s, stages/s or artifacts/s metric; not in `METRICS` (`experiments/gate2_evidence_rebuild.py:69-104`) | NOT_OBSERVED |
| space growth (disk/index bytes) | **ABSENT** — checkpoint/artifact byte counts never sampled; `os.stat`/`du` unused; no index exists | NOT_OBSERVED |
| memory / RSS | **ABSENT** — metric declared then reported `NOT_OBSERVED`/`SOURCE_UNAVAILABLE` (L628-633); forces `BR-7` in the shipped bundle (`measurement.json: decision_disposition=BR-7`) | NOT_OBSERVED |
| current-base binding | **ABSENT** — bundle records `base_sha 17edacbe64983ae284f09a8386377200bf538ec3`, worktree HEAD is `fe2e5352…`; verifier binds only pinned F01/F02 objects, no test compares evidence base to HEAD | [H] |
| reproducibility from tests/CI | **ABSENT** — rebuild script never invoked by pytest or CI; needs `--force` (L422-425) and writes into the repo | [T] |
| synthetic vs real separation | EXISTS as declaration only: scope `synthetic_generated_only`, `NOT_OBSERVED` scopes in `recovery.py:185-191` and readiness template | [M] |

Minimal interface that closes the gap without changing existing semantics (do **not** implement here):
1. Add a pure measurement adapter that emits the *existing* observation envelope — `{metric_id, repetition, status, value, unit, evidence_class, carrier_path, carrier_sha256, dependency_id, freeze/workload/config/fault_schedule digests}` — so `decide` (`decision.py:203`) and `verify_evidence` (`verify.py:251`) consume it with **zero** signature or branch changes.
2. New metric ids only: `workload_throughput` (completed_stages / elapsed_s from existing `perf_counter_ns`), `measurement_peak_rss_bytes` (`resource.getrusage(RUSAGE_SELF).ru_maxrss`), `space_growth_bytes` (`os.stat` over checkpoint file + generated artifact bytes). Each needs a preregistration entry (`preregistration.py:112` allows arbitrary metric names) written **before** observation, which the existing bundle writer already enforces (`experiments/gate2_evidence_rebuild.py:519`).
3. `expected_repetitions` and bounds are already per-metric, so no schema change.
4. Optional (not required for G2.2.1): bind `configuration.base_sha` to HEAD in `verify.py` as a new fail-closed check; that is a semantic change and must be a separate authorized decision.

## 8. Defects and `VERIFIED_NO_CHANGE` areas

- **D1 (provenance, medium):** shipped `metrics-003` evidence is stale-base and no test notices. Repro: `git -C . rev-parse HEAD` → `fe2e5352…`; `python -c "import json;print(json.load(open('.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/generation.json'))['base_sha'])"` → `17edacbe…`; `pytest -q tests/gate2/integration/test_scale_restart_decision.py` → 4 passed. Consequence: G2.2.1 "restart identity/integrity" evidence is verifiable but not bound to the branch under test; a rerun at current HEAD is required.
- **D2 (test efficacy, low):** tautological assertions prove nothing — `tests/gate2/unit/test_workload.py:20-21` (`assert IDENTITY["f01_sha"] == "<same literal>"`) and `tests/gate2/integration/test_recovery_apparatus.py:45` (`assert binding(...).f01_sha == "<same literal>"`). Their names imply accepted-SHA binding; they test a literal against itself. (Real coverage exists in `unit/test_verify.py:178,599`.)
- **D3 (structure, informational):** `MECHANISM_BY_CLASS` (`decision.py:51-59`) maps only C2→scheduler, C3→persistence, C4→lease, C5→retry-backoff, C6→queue. Therefore `cache`, `vector-persistence`, `drive-materialization`, `proxy-lifecycle` can **never** become `eligible_for_later_evaluation` at BR-8 even though `MECHANISMS`/`REQUIRED_MEASURED_PATTERN` list them (L46-71). G2.3.2's cache/ANN candidates are structurally unreachable from C1–C7; this is either an intentional later-gate mapping or a spec gap needing an owner decision — reported, not changed.
- **D4 (message accuracy, cosmetic):** `recovery.py:43` raises "must be a lowercase SHA-256 digest" for `f01_sha/c04_sha/e05_sha`, which legitimately accept 40-hex SHA-1 (L39); repro: `RecoveryBinding(f01_sha="zz"*20, ...)` → misleading text.
- **D5 (dead code, cosmetic):** `experiments/gate2_evidence_rebuild.py:105-107` defines `MEASURED_METRICS` and never uses it.
- `VERIFIED_NO_CHANGE`: all 9 `src/gate2` modules import cleanly and are deterministic; blob hashes match readiness doc; `faults.py` capability partition is exactly L37-39 with no extra state; `815/815` Gate-2 tests pass at this base; `recovery.py` never writes outside its checkpoint path and never opens network/protected media (proven `test_recovery_apparatus.py:340`); `decision.py` rejects request-side mechanism preselection at the signature level (`test_decision.py:140`); `cli.py` cannot emit a disposition without `verify_evidence` success (`cli.py:114-125`).

HANDOFF
1. Gate-2 substrate is real and fully unit/integration-tested (815 passed), but the only end-to-end workload→fault→recovery→decision runner is the untested `experiments/gate2_evidence_rebuild.py`.
2. G2.2.1 gap verdict: bounded workload + interruptions + restart identity/integrity EXIST; latency PARTIAL; throughput, space growth, memory all `NOT_OBSERVED` — and no clock/memory/disk instrumentation exists inside `src/gate2/**`.
3. Shipped evidence bundle is stale-base (`17edacbe` vs HEAD `fe2e5352`) yet verifies, because provenance binds only pinned F01/F02 objects — rerun at current base is required for G2.2.1.
4. Three fixture blob hashes MATCHED; CI smoke covers only `tests/gate2/unit/test_faults.py`; `verify-workspace.sh` has 4 pre-existing local failures unrelated to Gate-2.
5. Minimal closing interface is additive metric ids + carriers under the existing observation envelope; `decide`/`verify` signatures need no change.
