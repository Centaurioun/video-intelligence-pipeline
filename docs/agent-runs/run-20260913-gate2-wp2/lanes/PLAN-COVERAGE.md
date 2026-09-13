# PLAN-COVERAGE — Gate-2 M2/M3 Synthetic Reliability Scaffolding Plan

**Run:** `run-20260913-gate2-wp2`
**Lane:** `PLAN-COVERAGE` (read-only)
**Scope:** plan-coverage review only. This is **not** an architecture certification generation.
**Verdict:** `PLAN_BLOCKED`

---

## 0. Lane preflight tuple (command-verified)

| Field | Value | Verification command / result |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` → same |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` → same |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `907a730cb924f4992cc8624565e212f892be3594` | owner-pinned |
| `head_sha` (observed) | `907a730cb924f4992cc8624565e212f892be3594` | `git rev-parse HEAD` — **equals base** |
| `write_mode` | `REVIEW_ONLY` | — |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp2/lanes/PLAN-COVERAGE.md` | this file, only |

`head_sha == base_sha` → preflight passes; review proceeds.

Pinned-artifact verification:

| Artifact | Pinned | Observed | Match |
| --- | --- | --- | --- |
| `PLAN_BLOB_UNDER_REVIEW` | `477463ebdd8418b5356412cb7dc4f0386712db1e` | `git hash-object docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md` → identical | ✅ |
| `APPROVED_DESIGN_BLOB_SHA` | `0fee9ae94c1640e665edd98ac11305838fd099ec` | `git hash-object docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md` → identical | ✅ |
| `SHARED_CONTRACT_BLOB` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` → identical | ✅ |

Plan size: 3,617 lines. Working tree: plan file untracked (`?? docs/superpowers/plans/`), read from the working tree as instructed. No mutation performed; no commit; no pytest; no workspace verifier run.

### 0.1 Method note — how the executability findings were verified

The plan was parsed (read-only) and every fenced code block whose preceding label is a `src/…`, `tests/…`, `schemas/…`, `config/…`, `requirements/…`, `scripts/…` or `docs/…` path was extracted into a throw-away tree at **`/tmp/g2probe`** (nothing was written inside the worktree). `gate0` was symlinked read-only from the repository `src/`. The plan's own `unittest` commands were then executed against the extracted code.

Result of the plan's own end-state suite:

```
PYTHONPATH=/tmp/g2probe/src python3 -m unittest discover -s tests/gate2 -t .
Ran 119 tests in 0.258s
FAILED (failures=6, errors=12)
```

So **119** tests exist (the plan asserts **117**), and **18 of them fail** when run exactly as the plan writes them (after supplying the fixtures the plan only describes in prose and the receipt files the plan does supply). Probe-only artifacts (missing `gate0` on `PYTHONPATH`, missing receipts) were eliminated from that figure before counting; the CLI/receipt module passes 9/9 once its inputs exist.

---

## 1. M2 criterion coverage — **BLOCKER**

Design §11.1 (`APPROVED_DESIGN_BLOB_SHA 0fee9ae9…`), lines 633–656. Plan task references are to the plan under review.

| Criterion | Plan task(s) | Specific test / artifact that would decide it | Verdict |
| --- | --- | --- | --- |
| `M2-1` validator exits `0`/non-zero on preregistration artifact | T3, T4 | `test_schema.py::test_valid_document_passes` etc.; `test_protocol_fixtures.py` | **PARTIAL** — no *validator command* exists; `validate()` raises in-process. No exit-code test. Receipt row (plan L3485) names `gate2.schema.validate`, not a validator. |
| `M2-2` `I1`–`I10` digest-named fields; placeholder scan exits non-zero | T2, T3, T4 | `_reject_placeholders` (plan L484–499); `test_placeholder_is_rejected` | **PARTIAL** — placeholder rejection is real; but no input carries a digest name (`workload_identity={"jobs":4,"stages":3,"artifact_bytes":128}`, plan L317) and no scan exits non-zero. |
| `M2-3` deterministic harness, two runs byte-identical | T7, T8 | `test_injection_is_repeatable` (L1518); `test_every_harnessed_class_is_repeatable` (L1782) | **YES (engineering)** — real TDD work; currently 7 errors + 2 errors from defects B9/B10. |
| `M2-4` measurement carrier without altering frozen surface; `git diff origin/main -- schemas/ config/gate0/default.json src/` empty | T9, T14 | `schemas/gate2/measurement.json`; `verify-gate2.sh` (L3038–3043) | **PARTIAL** — the design's exact command is never executed; the script checks a substituted pathspec (`src/gate0 schemas/gate0 config/gate0 tests/gate0`). No unit test asserts the diff. "coverage" quantity has no carrier. |
| `M2-5` verifier fails closed on unmet freeze digest / precondition, deterministic exit codes | T2, T3, T14 | `check_preconditions`; `test_unmet_precondition_yields_BR9` | **PARTIAL** — no freeze-digest verifier mode; the only CLI exits `0` for `M1` (`test_maturity_subcommand_fails_closed_on_empty_evidence` asserts `returncode == 0`, L3335). No non-zero-exit test. |
| `M2-6` case-insensitive scan of `requirements/gate0.lock` + Gate-2 lock for `redis\|kafka\|qdrant\|…` returns no match | — | **none** | **MISSING** — no task, no test, no script implements this scan. The receipt claims it (L3490: `tests/gate2 dependency scan`). `_MECHANISM_TOKENS` (L415–419) scans a *protocol payload*, not a lock, and omits `diskcache/joblib/etcd/zmq/rabbit/sqlite`. |
| `M2-7` local-only; zero transmitted bytes per egress-blocked event; no protected media read | — | **none** | **MISSING** — receipt says only "no egress surface exists in `src/gate2`" (L3491). No test, no artifact, and no egress event surface exists to record bytes. |
| `M2-8` §10.1 branch-closure conditions machine-readable, one per mechanism | T8, T12, T14 | `UNREACHABLE_TODAY`/`NOT_YET_HARNESSED` (L1579–1590); `EXPERIMENTS` (L2587) | **PARTIAL** — no test asserts that **all nine mechanisms** carry a closure record; `test_every_experiment_names_owner_fixture_oracle_and_mechanism` (L2513) only checks non-empty fields. |
| `M2-9` meta-guard wired to a checkable criterion + independent certifier sign-off | T11, T14 | `test_metaguard.py` (5 tests, pass) | **PARTIAL/HOLLOW** — the guard is checkable, but the property it must certify ("the sealed protocol can return `BR-1`") is **false in this plan**: see B5. The "certifier confirms in writing" element has no artifact or test (only the fiat key `metaguard_signed_off`). |

**Systemic finding (applies to all nine).** The M2/M3 "verifier" does not derive any criterion from evidence. Plan L3000–3012:

```python
def evaluate_bundle(bundle: EvidenceBundle) -> MaturityReport:
    results: dict[str, CriterionResult] = {}
    for criterion_id, key in {**M2_EVIDENCE, **M3_EVIDENCE}.items():
        value = bool(bundle.present.get(key, False))
```

and plan L3397–3398:

```python
def _complete_evidence() -> EvidenceBundle:
    return EvidenceBundle(present={key: True for key in EVIDENCE_KEYS})
```

No task computes any of the 17 booleans from a produced artifact. The only end-to-end command that "decides maturity" — `python3 -m gate2.cli maturity --evidence complete` (L3538) — reports `M3_SYNTHETIC_READY` unconditionally because every key is hard-coded `True`. That makes `M2-1`…`M2-9` and `M3-1`…`M3-8` "decidable by a command" only nominally.

---

## 2. M3 criterion coverage — **BLOCKER**

Design §11.2, lines 660–682.

| Criterion | Plan task(s) | Specific test / artifact | Verdict |
| --- | --- | --- | --- |
| `M3-1` protocol run `N ≥ 2`, identical result digests, synthetic only | T15 | `test_two_runs_agree_on_every_identity_surface`, `test_run_reports_N_greater_or_equal_to_two` | **YES (engineering)** — passes. |
| `M3-2` at least one complete terminal branch exercised end-to-end, **including `BR-1`** | T15 | `test_run_reports_no_deficit_and_no_mechanism` (L3124–3128) | **BLOCKER** — the path is *declared, not exercised*. Empirically: `AssertionError: 'BR-9' != 'BR-1'`. The runner passes `unmet_preconditions=preconditions.unmet` (L3233) and `_protocol_inputs` sets `upstream_dependencies_frozen=False` (L3194), so `P6` is unmet and `decide()` short-circuits at plan L2272–2275 to `PRECONDITION_UNMET`. **No** terminal branch (not even one) is actually driven end-to-end through the disposition emitter. |
| `M3-3` conservation violation observed to fail closed | T6 | `test_unaccounted_residual_is_a_conservation_violation` (L1197) | **PARTIAL** — asserts the boolean `conservation_holds() is False`; nothing fails closed (no raise, no exit, no `BR-3`). `BR-3 PROTOCOL_INVALID` is never exercised by any test anywhere. |
| `M3-4` each of `C1`–`C7`: one positive case **and** one false-suggestion discrimination case; the `errno=8` vs attributed-denial is the `C1` case | T10 | `test_decision.py` | **BLOCKER.** `C5` and `C6` appear **only** in the enum (`L2181–2182`, `L2217–2218`) and in `MECHANISM_BY_CLASS`; **no test exercises either**. There is **no false-suggestion discrimination case for any class** — §9.7's "Falsely suggested by / Distinguisher" columns have no test counterpart. `grep -c errno <plan>` = **0**: the required `C1` `errno=8` distinction is absent. The receipt (L3511) claims "`C1`–`C7` discrimination cases in `test_maturity.py` and `test_decision.py`" — `test_maturity.py` contains no deficit class at all. |
| `M3-5` decision procedure actually executed, emits disposal for all nine mechanisms, each `adoption: false` | T10, T15 | `test_exactly_nine_mechanisms_and_none_adopted` (L2136); `test_run_reports_no_deficit_and_no_mechanism` | **YES (engineering)** — `_mechanism_rows` (L2255) emits 9 rows, all `adoption: False`, on every branch including `BR-9`. |
| `M3-6` every threshold numeric and non-placeholder; placeholder scan still passes | T2, T3, T4 | `_all_numeric` (L555); `test_missing_experiment_local_bound_is_rejected` (L839) | **PARTIAL** — enforces numbers on `experiment_bounds` and rejects placeholders in schema strings; no scan over an emitted threshold set. |
| `M3-7` scope receipt states synthetic ≠ production | T16 | `test_scope_receipt_states_synthetic_results_are_not_production` (L3356); verbatim receipt (L3451–3471) | **YES** — passes. |
| `M3-8` no SLA/availability/capacity-guarantee claim; case-insensitive scan for `SLA\|service level\|production target\|guarantee\|availability target\|\bp99\b\|\bp95\b` returns no match | — | **none** | **MISSING** — no task implements this scan (grep for `SLA` in the plan: 0 hits). The receipt claims "forbidden-claim scan over Gate-2 protocol/report artifacts" (L3515) but no such scan exists. |

---

## 3. Design responsibility coverage (`A`–`K`) — **BLOCKER**

**The premise does not hold against the pinned spec blob.** The plan asserts at L102:

> `**READY FOR GATE-2 SYNTHETIC IMPLEMENTATION (this plan):** `A`–`K` of the design's §7 responsibilities, expressed as Tasks 1–16 below.`

and repeats the `§7-A`…`§7-K` labels in its self-review table (L3556–3566). But design §7 is:

> `364: ## 7. Q7 — What evidence proves restart/recovery correctness`

whose content is the six predicates `R-1`…`R-6` (design L369–376). There is **no `A`–`K` responsibility list anywhere in the pinned design blob** (searched every heading and every `§7` reference). The plan also cites `§9.9` ("supersession discipline", plan L3570), but the design's supersession discipline is **`§9.8`** (design L527–544); the design has no §9.9. This contradicts the WP2 ledger's recorded check "Every design `§N`/`§N.M` reference resolves in-design" = PASS.

Mapping the plan's **own** `A`–`K` labels to the tasks it names, and testing whether each has executable work:

| Plan label (L3556–3566) | Task(s) | Executable coverage | Verdict |
| --- | --- | --- | --- |
| `§7-A` measurement/preregistration contract (`I1`–`I10`) | 2, 3, 4 | Yes, but `I1`–`I10` not digest-named; 2 fixture tests error (B11) | nominal |
| `§7-B` synthetic workload fixtures | 5 | 7/7 pass | **PASS** |
| `§7-C` attempt/job/projection model | 6 | 3 of 14 tests fail (B14) | defective |
| `§7-D` deterministic fault-injection harness | 7, 8 | 7 errors + 3 failures (B9, B10) | defective |
| `§7-E` measurement capture | 9 | 7/7 pass | **PASS** |
| `§7-F` decision engine with reachable `BR-1` | 10, 11 | Unit tests mostly pass, but `BR-1` is not reachable end-to-end (B5) | defective |
| `§7-G` falsification experiments `T1`–`T9` | 12 | 8/8 pass | **PASS** |
| `§7-H` M2/M3 verifier, evidence-derived, fail-closed | 13, 14 | Tests pass, but verifier consumes fiat booleans (§1 systemic) | nominal |
| `§7-I` valid/invalid protocol fixtures | 4 | 2 errors; 5/6 fixtures prose-only (B15) | defective |
| `§7-J` determinism/rebuildability (`N ≥ 2`) | 15 | 1 failure (B5) | defective |
| `§7-K` documentation/receipts | 16 | 9/9 pass | **PASS** |

So: 4 rows genuinely covered, 5 defective, 2 nominal — and none of the labels corresponds to a real design section. **The design's actual §7 obligations (`R-1`…`R-6`) have no task mapping at all.** `R-1` (one terminal transition per `(run_id, attempt_id, stage)`), `R-2` (artifact re-hash/rebuild), `R-3` (fault present as an output row), `R-4` (conservation), `R-5` (fresh replay `EQUAL` + byte-identical decision vector across processes), `R-6` (legal transition map) are only partially and implicitly touched. `R-3` has no test; `R-6` is touched only by fault class `(j)`.

---

## 4. Identifier completeness — **BLOCKER**

| Namespace | Declared | Built | Exercised by a test | Verdict |
| --- | --- | --- | --- | --- |
| Inputs `I1`–`I10` | 10 (plan L125) | 9 `ProtocolInputs` fields + `freeze_digest` on `SealedProtocol` | seal/verify tests only | **PARTIAL** — fields are free-form dicts, not digest-named; no per-input test. |
| Preconditions `P1`–`P8` | 8 (L126) | `check_preconditions` (L527) | `P4`, `P5`, `P6` only | **PARTIAL** — `P1`,`P2`,`P3`,`P7`,`P8` have no direct test; and the "all met" path never passes because `P6` defaults `False` (B16). |
| Steps `S0`–`S9` | 10 (L127) | Only `S5`/`S7` inside `decide()` | — | **BLOCKER** — the mapping names `gate2.cli.cmd_run()`, which **does not exist anywhere in the plan** (`grep cmd_run` → only L127). `S0`, `S1`, `S2`, `S3`, `S4`, `S6`, `S8`, `S9` have no implementation and no test. `S3`→`BR-3` is never exercised. |
| Dispositions `BR-1`–`BR-9` | 9 (L128, L2186–2195) | enum complete | `BR-1,2,4,5,7,8,9` | **BLOCKER** — `BR-3` never exercised; `BR-6` exercised only by a test that asserts the wrong value and fails (B8). |
| Deficit classes `C1`–`C7` | 7 (L129, L2176–2183) | enum complete | `C1,C2,C3,C4,C7` | **BLOCKER** — `C5`, `C6` never exercised; no discrimination cases (B6). |
| Fault classes `(a)`–`(m)` | 13 (L131, L1559–1572) | 13 enum, 10 builders, 3 recorded unreachable | all 13 classified | **BROKEN** — 7 injector tests error (B9); bucket oracle contradicts itself (B10). |
| Experiments `T1`–`T9` | 9 (L132, L2587) | 9 registry rows | registry + outcome tests pass | **PASS** |
| Mechanisms (9) | 9 (L130, L2198–2208) | 9, `adoption: False` | `len(MECHANISMS) == 9` passes | **PASS** |

Additional absent-but-declared symbols:

- `src/gate2/cli.py` is declared with "`seal`, `run`, `decide`, `maturity` subcommands" (L84); only `run` and `maturity` are implemented (L3405–3422). `seal` and `decide` never exist, which is also why `M2-1` has no command-level validator.
- `metaguard.py`, `runner.py`, `verify.py` (created by Tasks 11, 14, 15) are **absent from the File-structure table** (L72–97).
- L7 says "**four** empty `__init__.py` markers under `tests/gate2/`"; L90 and Task 1 (L145, L246) create **three**, and they are not empty (one comment line each).

---

## 5. Executability of the TDD commands — **BLOCKER**

### 5.1 Re-derived per-task test counts (union of my hand count and machine extraction; both agree)

| Task | Test file | Plan per-task | Actual `def test_` | Plan cumulative | Actual cumulative |
| --- | --- | --- | --- | --- | --- |
| 1 | `test_package.py` | 3 | 3 | — | 3 |
| 2 | `test_protocol.py` | 7 | 7 | 10 | 10 |
| 3 | `test_schema.py` | 7 | 7 | 17 | 17 |
| 4 | `test_protocol_fixtures.py` | 6 | 6 | 23 | 23 |
| 5 | `test_workload.py` | 7 | 7 | 30 | 30 |
| 6 | `test_model.py` | **13** | **14** | **43** | **44** |
| 7 | `test_faults.py` | 11 | 11 | **54** | **55** |
| 8 | `test_fault_coverage.py` | 4 | 4 | **58** | **59** |
| 9 | `test_measure.py` | 7 | 7 | **65** | **66** |
| 10 | `test_decision.py` | 11 | 11 | **76** | **77** |
| 11 | `test_metaguard.py` | 5 | 5 | **81** | **82** |
| 12 | `test_experiments.py` | 8 | 8 | **89** | **90** |
| 13 | `test_maturity.py` | **7** | **8** | **96** | **98** |
| 14 | `test_verify.py` | 5 | 5 | (none stated) | 103 |
| 15 | `test_runner_determinism.py` | 7 | 7 | **108** | **110** |
| 16 | `test_cli_and_receipts.py` | 9 | 9 | **117** | **119** |

**Count mismatches (plan → correct):** `13 → 14` (Task 6, L1433); `7 → 8` (Task 13, L2856); cumulative `43 → 44` (L1438), `54 → 55` (L1728), `58 → 59` (L1815), `65 → 66` (L2038), `76 → 77` (L2359), `81 → 82` (L2476), `89 → 90` (L2658), `96 → 98` (L2861), `108 → 110` (L3283), `117 → 119` (L3533). Empirically confirmed: the full suite reports **`Ran 119 tests`**.

### 5.2 Commands that cannot produce the stated result

The plan's end-state command `bash scripts/verify-gate2.sh` (L3532) expects "exit 0, all Gate-2 tests passing (117 tests)". As written it exits 1 with **119 tests, 6 failures, 12 errors**. Individual defects:

- **B9 — fault injectors cannot construct their result.** Plan L1634: `return InjectionResult(payload_digest=digest, **result)` but no builder supplies `fault_class` (L1637–1703). All 7 `TestInjection` tests error: `TypeError: InjectionResult.__init__() missing 1 required positional argument: 'fault_class'`. Task 7 expects "PASS (11 tests)" (L1723).
- **B10 — Task 8's coverage oracle is self-contradictory.** `FaultClass.B_DURING_ATTEMPT` and `C_PARTIAL_ARTIFACT` are in `NOT_YET_HARNESSED` (L1587–1590) **and** in `REPEATABLE_PAYLOADS` (L1760–1761), so `test_every_class_is_in_exactly_one_bucket` (L1773) fails: `AssertionError: 2 != 1 : b buckets=[False, True, True]`. Task 8 Step 4 still expects "PASS (4 tests)" (L1810), and Step 2's own failure description (L1801) is incoherent.
- **B11 — the schema validator cannot validate its own shipped schemas.** `schemas/gate2/preregistration.json` declares `"supersedes": {"type": ["string", "null"]}` (L739) and `disposition.json` declares `"smallest_missing_mechanism": {"type": ["string", "null"]}` (L2343), but `validate()` does `_TYPES[expected](document)` (L693) with no union support. Result: `TypeError: cannot use 'list' as a dict key (unhashable type: 'list')`; 2 of 6 Task-4 tests error, and Task 14's disposition schema is likewise unvalidatable. Task 4 expects "PASS (6 tests)" (L889).
- **B5 — the clean-negative end-to-end test cannot pass** (Task 15, see §2): `AssertionError: 'BR-9' != 'BR-1'`.
- **B8 — the `BR-6` test asserts the wrong branch.** `test_no_mapped_mechanism_yields_BR6` (L2121–2124) classifies `C7`, but `decide()` short-circuits `C7` to `BR-7` (L2316–2318) before the `NO_MECHANISM_MAPPED` check (L2320–2324). Empirically: `<Disposition.INSUFFICIENT_OBSERVABILITY: 'BR-7'> is not <Disposition.NO_MECHANISM_MAPPED: 'BR-6'>`.
- **B14 — Task 6 has three test/implementation contradictions.**
  - `test_duplicate_work_is_detected` (L1183) calls `JobLedger()` but `planned` is a required field (L1340): `TypeError: JobLedger.__init__() missing 1 required positional argument: 'planned'`.
  - `test_incomplete_work_requires_conservation_and_a_residual` (L1190) uses `planned=4` with 2 terminal attempts; `conservation_holds()` (L1369) is then `False`, so `assertTrue(ledger.conservation_holds())` fails.
  - `test_upstream_parked_marker_is_recorded` (L1177) asserts `"UPSTREAM_PARKED_DEP-2" in Attempt.for_job(job()).markers`, but `for_job` adds that marker only when `retry_of is not None` (L1304–1305): `AssertionError: 'UPSTREAM_PARKED_DEP-2' not found in ()`.
  - (Related structural point: because `Attempt.for_job` derives `attempt_id` deterministically from `(key, retry_of)` (L1300–1302), two attempts of one job with no retry share an ID, so `duplicate_work_count()` (L1378) can never return 1 — the `C4`/duplicate-work quantity the runner keys on is structurally always 0.)
- **B16 — the "all preconditions hold" test cannot pass.** `ProtocolInputs.upstream_dependencies_frozen` defaults `False` (L438), `inputs()` (L315–329) never overrides it, and `check_preconditions` records `P6` unmet (L541). Empirically: `test_all_preconditions_hold_for_a_synthetic_protocol` → `AssertionError: False is not true : ('P6',)`. Task 2 expects "PASS (7 tests)" (L570).

### 5.3 Tests depending on symbols defined by a later task

None found. Every cross-module import resolves to a module created in an **earlier** task (`gate2.schema`→T3, `gate2.faults`→T7, `gate2.measure`→T9, `gate2.decision`→T10, `gate2.metaguard`→T11, `gate2.workload`→T5, `gate2.model`→T6, `gate2.maturity`→T13, `gate2.verify`→T14, `gate2.runner`→T15). The only undefined symbol is `gate2.cli.cmd_run()` (B7), which no task defines at all.

---

## 6. Dependency ordering — **PASS (with comment)**

Every task's imports are satisfied by earlier tasks only; the extract-and-run probe imported and executed Tasks 1–16 in order with no `ImportError` attributable to ordering. No forward reference exists.

Comments (not blockers by themselves):

- `gate2.cli` imports `gate2.runner` (T15) and `gate2.verify` (T14) — both earlier. Correct.
- `gate2.runner` imports `gate2.metaguard` (T11) — earlier. Correct.
- The probe did surface **undefined**, not forward-referenced, symbols: `cmd_run` (B7) and the `seal`/`decide` CLI subcommands (§4).

---

## 7. Actionability — **BLOCKER**

1. **B15 — fixtures described only in prose.** Task 4 Step 3 states (L862) "All six fixture files are JSON documents with the same shape" and then gives bytes for **only** `valid.json`. L880–884 describes the other five relative to it: "`missing_digest.json`: identical to `valid.json` with the `freeze_digest` key removed", "`placeholder.json`: identical with …", etc. An engineer cannot copy byte-exact content the plan never prints. Additionally `missing_bound.json` (L882) and `mechanism_preselect.json` (L884) are created but **used by no test** — the corresponding tests build inline payloads instead (L839–852), so two declared fixtures are dead.
2. **B9/B10/B11/B14/B16** are instructions that cannot be executed as written (the code shown does not run as shown).
3. **No runnable M2/M3 decision path is specified.** The only end-to-end maturity command hard-codes success (`_complete_evidence`, L3397) and `cmd_run` does not exist; `M2-1`'s "validator exits 0/non-zero", `M2-5`'s "deterministic exit codes" and `M3-8`'s scan have no command to run.
4. **Dead code / irrelevance in Task 16 cli.py:** `results = {cid: CriterionResult(cid, True, "evidence") for cid in EVIDENCE_KEYS}` (L3432) is built and never used.
5. **Typo carried into a public symbol:** `_reject_mechanism_preselction` (L502) — internally consistent, so harmless, but a plan-quality defect.
6. **`scripts/verify-workspace.sh:244-256`** (L141) is accurate: the quoted block matches working-tree lines 250–254 and both adjacent strings match lines 256/258. This edit is fully actionable.
7. **`tests/gate2/**/__init__.py` markers** are correctly required for the dotted `unittest` targets and are created in Task 1 — the commands do work with the stated layout (probe confirms).
8. L7's "four `__init__.py` markers" vs L90/Task 1's three is a minor internal inconsistency.

---

## 8. Consolidated blocker list (plan-only defects + exact minimal correction)

1. **B1 — Fabricated design cross-references.** L102 and L3556–3566 attribute an `A`–`K` responsibility list to design §7; the pinned design's §7 is `Q7 — What evidence proves restart/recovery correctness` (design L364) containing `R-1`…`R-6`. L3570 cites `§9.9`; the design has `§9.8` (L527).
   *Correction:* delete the `§7-A`…`§7-K` labels; relabel the self-review rows with the real design sections (`§9.2` inputs, `§9.3` preconditions, `§9.4` steps, `§9.5` branches, `§9.7` classes, `§9.8` supersession, `§10.1` experiments, `§11.1`/`§11.2` criteria) and add an explicit `R-1`…`R-6` coverage row.
2. **B2 — `M2-6` has no executable work.** No lock/dependency scan task exists; the receipt claims one (L3490).
   *Correction:* add a task with a test that reads `requirements/gate0.lock` and `requirements/gate2.lock` and asserts no case-insensitive match for the design's exact token list (design L647), mapping the result to the `no_mechanism_dependency` evidence key.
3. **B3 — `M2-7` has no executable work.** Only the fiat key `local_only_zero_egress` (L2900, L2976) and prose (L3491).
   *Correction:* add a task that (a) asserts `src/gate2` imports no network module, and (b) emits/records a zero-byte egress-evidence artifact that the `M2-7` key is derived from; or explicitly descope `M2-7` in the plan with a recorded rationale.
4. **B4 — `M3-8` has no executable work.** No forbidden-claim scan exists; the receipt claims one (L3515).
   *Correction:* add a test that scans the Gate-2 protocol/preregistration/report artifacts case-insensitively for the design's exact pattern (design L681) and asserts no match, and derive the `no_forbidden_claim` key from it.
5. **B5 — `M3-2` cannot be exercised; the clean negative is unreachable end-to-end.** `_protocol_inputs` sets `upstream_dependencies_frozen=False` (L3194) → `P6` unmet → `decide()` returns `BR-9` (L2272–2275), while `test_run_reports_no_deficit_and_no_mechanism` asserts `"BR-1"` (L3126). Empirically `'BR-9' != 'BR-1'`.
   *Correction:* declare the synthetic protocol's upstream dependency set frozen for the sealed fixture set (`upstream_dependencies_frozen=True`, marked synthetic-only) so `P1`–`P8` hold and `BR-1` is emitted, and add a second end-to-end case for one non-`BR-1` branch (e.g. `BR-3`).
6. **B6 — `M3-4` is not satisfied.** `C5` and `C6` have no positive case; no class has a false-suggestion discrimination case; the `errno=8`/`C1` case is absent (0 occurrences).
   *Correction:* add a table-driven test covering all seven classes with, per class, a positive observation and the §9.7 "falsely suggested by" counter-example asserting the discriminator rejects it — including the `C1` `errno=8`-vs-attributed-denial pair with `C7` as discriminator.
7. **B7 — Steps `S0`–`S9` are not implemented or exercised.** L127 maps them to `gate2.cli.cmd_run()`, which no task defines; `seal` and `decide` subcommands (L84) are never built; `S3`→`BR-3` is never exercised.
   *Correction:* either implement the ordered procedure as a single named function with one test per step (`S0`…`S9`), including a `BR-3` protocol-invalid case, or replace the mapping with the subset actually implemented and remove the `cmd_run`/`seal`/`decide` claims from L84 and L127.
8. **B8 — `BR-6` test is wrong; `BR-3` is untested.** `test_no_mapped_mechanism_yields_BR6` (L2121) uses `C7`, which short-circuits to `BR-7`.
   *Correction:* change the test's classification to a class that maps to no mechanism (`C1` maps to `()` at L2213), and add a `protocol_valid=False` → `BR-3` test.
9. **B9 — Fault injectors cannot run.** `inject()` omits `fault_class` when constructing `InjectionResult` (L1634); 7 tests error.
   *Correction:* `return InjectionResult(fault_class=fault_class, payload_digest=digest, **result)`.
10. **B10 — Task 8's classification oracle is self-contradictory.** `(b)`/`(c)` are in both `NOT_YET_HARNESSED` and `REPEATABLE_PAYLOADS`, so "exactly one bucket" cannot hold.
    *Correction:* keep `(b)`/`(c)` out of `REPEATABLE_PAYLOADS` in the bucket assertion (or restructure the oracle as: unreachable ∪ not-yet-harnessed ∪ harnessed == all 13, pairwise disjoint), and make `(b)`/`(c)` explicitly `NOT_YET_HARNESSED` while still never scoring them as passing.
11. **B11 — Union JSON types unsupported by the shipped validator.** `_TYPES[expected]` (L693) vs `"type": ["string", "null"]` (L739, L2343); 2 tests error with `TypeError: cannot use 'list' as a dict key`.
    *Correction:* make `validate()` accept a list of type names (pass if any matches), or replace the two union types with an explicit `nullable: true` extension handled by the validator.
12. **B12 — Test-count arithmetic is wrong throughout.** Task 6 is 14 (not 13), Task 13 is 8 (not 7), and every cumulative from Task 6 onward is off by one or two; the real total is 119, not 117.
    *Correction:* update L1433→14, L2856→8, and cumulatives L1438→44, L1728→55, L1815→59, L2038→66, L2359→77, L2476→82, L2658→90, L2861→98, L3283→110, L3533→119.
13. **B13 — M2/M3 criteria are decided by fiat, not derived.** `evaluate_bundle` (L3000) reads booleans from an `EvidenceBundle` that only `_complete_evidence()` (L3397–3398) ever populates, always `True`.
    *Correction:* add a task that derives each of the 17 evidence keys from a produced artifact/execution (schema validation result, fault-repeat digest comparison, diff check, scan results, receipt presence, emitted dispositions), and test at least one key both ways (present → pass; absent/negative → criterion fails).
14. **B14/B16 — Task 6 and Task 2 test/implementation contradictions** (`JobLedger()` without `planned`; `planned=4` with 2 terminal attempts; retry marker asserted on a non-retry attempt; `upstream_dependencies_frozen` default `False`).
    *Correction:* `JobLedger(planned=…)` in the duplicate-work test; set that ledger's `planned`/records consistently in the conservation test (or assert `conservation_holds()` is `False`); move the `UPSTREAM_PARKED_DEP-2` marker assertion to a retry attempt or add the marker for any attempt of a job whose logical key is parked; pass `upstream_dependencies_frozen=True` in the Task 2 `inputs()` helper.
15. **B15 — Five of six Task-4 fixtures have no byte-exact content, and two are unused.**
    *Correction:* print the full JSON body of `missing_digest.json`, `placeholder.json`, `missing_bound.json`, `stale_contract.json`, `mechanism_preselect.json`; wire `missing_bound.json` and `mechanism_preselect.json` into the tests that currently build inline payloads (or delete them).
16. **B17 — File/documentation incompleteness.** `metaguard.py`, `runner.py`, `verify.py` are missing from the File-structure table (L72–97); L7 says "four `__init__.py` markers" while three are created.
    *Correction:* add the three module rows to the File-structure table and change "four" to "three".

---

## 9. Criterion → task coverage table (compact)

| Criterion | Task(s) that would decide it | Executable TDD work? |
| --- | --- | --- |
| `M2-1` | 3, 4 | Partial — no validator command/exit codes |
| `M2-2` | 2, 3, 4 | Partial — no digest-named inputs, no exit code |
| `M2-3` | 7, 8 | Yes (currently failing: B9/B10) |
| `M2-4` | 9, 14 | Partial — exact diff command not run |
| `M2-5` | 2, 3, 14 | Partial — no deterministic failure exit code |
| `M2-6` | — | **None** |
| `M2-7` | — | **None** |
| `M2-8` | 8, 12, 14 | Partial — no per-mechanism closure test |
| `M2-9` | 11, 14 | Partial/hollow — certified property is false (B5) |
| `M3-1` | 15 | Yes |
| `M3-2` | 15 | **None/blocked** — emits `BR-9`, test asserts `BR-1` |
| `M3-3` | 6 | Partial — boolean predicate only, no fail-closed |
| `M3-4` | 10 | **Incomplete** — `C5`/`C6` absent; zero discrimination cases |
| `M3-5` | 10, 15 | Yes |
| `M3-6` | 2, 3, 4 | Partial |
| `M3-7` | 16 | Yes |
| `M3-8` | — | **None** |

---

## 10. Final verdict

**`PLAN_BLOCKED`**

17 numbered blocker classes above, of which the load-bearing ones are: the fabricated `§7 A`–`K` / `§9.9` cross-references (B1); three M2/M3 criteria with literally no executable work (`M2-6`, `M2-7`, `M3-8` — B2–B4); `M3-2`'s clean negative being unreachable because the plan's own runner returns `BR-9` (B5); `M3-4`'s missing `C5`/`C6` positive cases and entirely missing false-suggestion discrimination cases, including the required `errno=8` pair (B6); undeclared-but-referenced `cmd_run`/`seal`/`decide` surfaces and unexercised `S0`–`S9`/`BR-3`/`BR-6` (B7–B8); and four classes of code defect that make the plan's own commands fail (B9–B11, B14/B16) — with the suite returning **119 tests, 18 failing** against the plan's claimed 117 passing. The M2/M3 verifier is nominal throughout: it consumes a hard-coded all-`True` boolean bundle rather than evidence (B13).

No plan text was modified; no commit was made; the only file written is this memo at the authorized lane path.

**Probe artifacts:** `/tmp/g2probe` (outside the worktree) — retained as supporting evidence for the reproduction commands in §0.1.

**Change surface:**
- Wrote `docs/agent-runs/run-20260913-gate2-wp2/lanes/PLAN-COVERAGE.md` (authorized lane memo).
