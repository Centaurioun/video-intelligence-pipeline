# PLAN-YAGNI — adversarial YAGNI / scope-discipline review of the Gate-2 M2/M3 plan

**Lane:** PLAN-YAGNI (read-only, adversarial, YAGNI + scope discipline only)
**Run:** `run-20260913-gate2-wp2`
**Reviewer mandate:** find speculative infrastructure, hidden Gate-0 implementation, mechanism
adoption, and maturity creep in the plan. Not an architecture certification generation.

---

## 0. Mandatory lane preflight tuple (each field command-verified)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=907a730cb924f4992cc8624565e212f892be3594
head_sha=907a730cb924f4992cc8624565e212f892be3594
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp2/lanes/PLAN-YAGNI.md
```

Verification commands and observations:

- `pwd` → `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`;
  `git rev-parse --show-toplevel` → same path.
- `git rev-parse --abbrev-ref HEAD` → `controller/gate2/portfolio-v1`.
- `git rev-parse HEAD` → `907a730cb924f4992cc8624565e212f892be3594` = `base_sha` → **PROCEED**
  (no `BLOCKED` stop required; `head_sha == base_sha`).
- `git hash-object docs/superpowers/plans/2026-09-13-gate2-m2-m3-synthetic-reliability-scaffolding.md`
  → `477463ebdd8418b5356412cb7dc4f0386712db1e` = `PLAN_BLOB_UNDER_REVIEW` ✓
- `git hash-object docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
  → `0fee9ae94c1640e665edd98ac11305838fd099ec` = `APPROVED_DESIGN_BLOB_SHA` ✓
- `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` →
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` = `SHARED_CONTRACT_BLOB` ✓
  (`git ls-tree -r HEAD | grep c0b665d7` confirms this is `docs/architecture/CANONICAL_CONTRACTS.md`).
- `git status --porcelain` → `?? .agents/`, `?? docs/superpowers/plans/`.
  **Note for the coordinator:** the reviewed plan is currently an **untracked working-tree file**;
  its identity is established only by `git hash-object`. Re-hash before relying on it.

Reviewed plan line numbers below are 1-based lines of the reviewed blob `477463eb…`.
Design line numbers are 1-based lines of blob `0fee9ae9…`.

---

## 1. Speculative infrastructure — **PASS**

**Finding:** no task creates, requires, installs, configures, deploys, or presupposes any durable
service (queue, scheduler, lease, broker, cache service, vector store, database, daemon, worker
pool, container, or long-running process). The plan is explicit and the claim survives inspection
of every code block.

Quoted plan text:

- L9: "**Tech Stack:** Python 3.14.7 (measured present), standard library only (`unittest`, `json`,
  `hashlib`, `dataclasses`, `enum`, `pathlib`, `subprocess`, `tempfile`, `statistics`). No pytest,
  no third-party dependency, no installation, no network."
- L238: "# Gate-2 synthetic scaffolding intentionally has NO third-party dependencies."
- L1543–L1544: "Every injector is a pure function of its payload: no sleeping, no timers, no
  threads, no signals, no wall-clock reads."
- L3141–L3144 (runner docstring): "The run never touches media, never egresses, never sleeps and
  never adopts a mechanism."
- L995: `MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1` (concurrency hard-capped at the
  resource-policy ceiling; L1019–L1022 rejects above it).

The only `subprocess` use is L3317–L3323, a test that invokes the plan's own CLI
(`[sys.executable, "-m", "gate2.cli", *args]`) with a pinned `PATH`/`PYTHONPATH` environment — no
external process, no service.

**Non-blocking observation (naming only).** L217 declares
`"cache_policy": "cleared_between_replays"` in `config/gate2/default.json`. It configures **no**
cache service; it is a vestigial key whose name collides with a §10 mechanism ("cache"). See
Finding C1 under item 6 for the correction (delete it with the rest of the unconsumed config).

---

## 2. Hidden Gate-0 implementation — **PASS**

**2a. No task modifies a Gate-0 path.** Task 1 (L140–L146) and Task 14 (L2874–L2877) file lists
touch only `src/gate2/**`, `scripts/verify-workspace.sh`, `scripts/verify-gate2.sh`,
`schemas/gate2/**`, `config/gate2/**`, `requirements/gate2.lock`, `tests/gate2/**`,
`docs/gates/gate2/receipts/**`. Plan L45 makes it a non-goal: "- Modifying
`docs/architecture/CANONICAL_CONTRACTS.md` or any Gate-0 path." L3588 confirms: "**5. Cross-gate
scope scan:** no task edits `src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0`, or
`requirements/gate0.lock`." Task 14's verifier (L3039) mechanically asserts it:
`if ! git diff --quiet origin/main -- src/gate0 schemas/gate0 config/gate0 tests/gate0`.

**2b. No task depends on a Gate-0 stage body executing.** All Gate-0 imports are `gate0.identity`
pure primitives (L393, L983, L1256, L1552, L1918, L2172, L2574, L2767, L3152). Read-only
verification: `src/gate0/identity.py` imports only `.canonical_json`; `src/gate0/failure.py`
imports only `gate0.identity`; `src/gate0/__init__.py` **does not exist**, so `gate0` resolves as a
PEP-420 namespace package and `from gate0.identity import digest_json` executes no stage body.
Stage bodies are reached only through `gate0.cli`/`gate0.stages`, none of which the plan imports.
The plan's own claim at L55 is therefore accurate ("its stage bodies return `NOT_OBSERVED`/20 and
are never depended on").

**2c. No parked defect is silently "fixed".** Every parked cone is a marker or a Gate-2-local
synthetic predicate, as L104–L117 requires:

- `DEP-2` → L1305 `base_markers = base_markers + ("UPSTREAM_PARKED_DEP-2",)`; L1178 test asserts
  `"UPSTREAM_PARKED_DEP-2"`.
- `DEP-3` → L1323 `"""Gate-2 model serialization retains every field (contrast Gate-0 DEP-3)."""`
  (records the Gate-0 defect; Gate-0 code untouched).
- `DEP-4` → L1413 `"markers": ["UPSTREAM_PARKED_DEP-4"],`; L1230 test asserts it.
- `DEP-10` → L1703 `markers=("UPSTREAM_PARKED_DEP-10",)`; L1419–L1427 docstring: "Gate 2 can
  detect this in its own model. Validating it in Gate-0 is parked as DEP-10 and is not repaired
  here."
- `DEP-1` → L108 "`gate2.workload` generates its own synthetic jobs; no Gate-0 stage body is
  called."

`gate2.model` re-implements the retry predicate and the idempotency key as a Gate-2 test model,
which design §21.3 (L1045–L1046) expressly permits: "Parked dependencies may be represented in the
Gate-2 M2/M3 plan **only** by synthetic fakes or interfaces. They must not be 'fixed' there."
This is a fake, not a repair. **PASS.**

**2d. `scripts/verify-workspace.sh` — see item 7 below for the full reasoned judgement.**

---

## 3. Mechanism adoption — **BLOCKER**

**Finding:** the plan's T1–T9 experiment registry emits a machine-readable mechanism licence on
experiment FAIL, and four of its assignments either contradict the approved design outright or are
unsupported by it. Because `run_experiment` writes that licence into a digested outcome artifact
that the runner republishes (L2620–L2647, L3224–L3225, L3264), a reader or later agent can consume
it as "the approved design licenses this mechanism". The nine mechanisms themselves remain
`adoption: false` **everywhere** (verified below), but the licence field leaks adoption pressure the
design explicitly refuses.

**The leak, quoted (plan):**

- L2603–L2604:
  `FalsificationExperiment("T8", "gate2.drive", "local_fixture_only",`
  `                        "every declared dimension is exercisable locally", "drive-materialization"),`
- L2595–L2596:
  `FalsificationExperiment("T4", "gate2.scheduler", "serial_workload_bounded",`
  `                        "the serial implementation completes within the declared session", "scheduler"),`
- L2599–L2600:
  `FalsificationExperiment("T6", "gate2.lease", "heavy_exec_overlap_observed",`
  `                        "no overlap and blocking within the preregistered budget", "lease"),`
- L2634: `licensed = None if result == "PASS" else experiment.licensed_mechanism`
- L2537: `self.assertEqual(outcome.licensed_on_fail_points_to, "scheduler")`  ← the test **hard-codes**
  the T4 mis-licence, so a TDD executor is forced to implement it.
- L2542: `self.assertNotEqual(outcome.licensed_on_fail_points_to, "queue")`

**The design text these contradict (quoted, with design line numbers):**

- Design L611–L613 (§10.1 T8): "FAIL: a dimension cannot be exercised locally. PASS: every
  dimension is exercisable locally. **No capacity or fault observation can ever *authorize*
  materialization**; T8 can only return 'not needed by Gate 2'."
  → The plan's T8 row declares `drive-materialization` as the licensed mechanism on FAIL. This
  directly inverts the design's T8 clause: an *unexercisable local dimension* would be emitted as
  a licence to plan Drive materialization — a provider/cloud-adjacent materializer that design §16
  (L822–L824) forbids.
- Design L619–L622 (§10.1 cross-cutting filter): "After any FAIL the licensed action is to name
  **the smallest mechanism** addressing the observed failure and re-run — not to adopt the larger
  mechanism the failure was rhetorically attached to. A FAIL on T4 does not license a durable
  queue; it licenses a digest-bound successor attempt."
  → The plan's T4 row licenses `scheduler`, and L2537 makes it a required test outcome.
- Design L604–L605 (§10.1 T6): "Limb (a) failing without (b) licenses **enforcement of the
  existing serial rule**, not a lease mechanism."
  → The plan's single-valued `licensed_mechanism` for T6 can only emit `lease`; it cannot express
  the limb-conditional condition and therefore over-licenses on the limb-(a)-only case.
- T3 (`queue`, plan L2593–L2594) is not supported by the design's queue row (design L561, which
  requires "Measured arrival rate exceeding deterministic service rate under the frozen workload");
  T3's FAIL limb is poisoned-item isolation. This is a plan-authored attribution, not a design
  licence.

**What is *not* a leak (verified, so the finding is precisely scoped):**

- L2198–L2208 `MECHANISMS` — the nine names, as categories only.
- L2255–L2264 `_mechanism_rows` sets `"adoption": False` unconditionally for all nine.
- L2222–L2232 `_EVIDENCE_PATTERN_BY_MECHANISM` reproduces design §10's "minimal measured pattern
  for later evaluation" conditionals; it is a later-evaluation requirement list, not a procurement
  path.
- L2126–L2132: "`test_mapped_reproduced_deficit_yields_BR8_and_still_adopts_nothing`" asserts
  `Disposition.MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION`, `mechanism_eligible is True`, and
  `all(row["adoption"] is False …)`.
- L2327–L2329 note: "adoption still requires separate authority and a second preregistered
  comparison".
- No CLI subcommand adopts, installs, or prototypes a mechanism (`gate2.cli` exposes only `run` and
  `maturity`, L3405–L3416); `requirements/gate2.lock` (L237–L244) contains only comments.

**Exact minimal correction (plan-only):**

1. Delete the single `licensed_mechanism` field from `FalsificationExperiment` (L2578–L2584) and
   make the T1–T9 registry carry the design's own FAIL→action semantics instead:
   - T8: both PASS and FAIL emit **no** mechanism; FAIL emits `"NOT_NEEDED_BY_GATE2"` (design
     L613).
   - T6: replace the single value with the limb-conditional outcome — limb (a) only →
     `"ENFORCE_EXISTING_SERIAL_RULE"`; limb (b) or (a)+(b) → `lease` eligible for later
     evaluation (design L604–L605).
   - T4: FAIL emits `"DIGEST_BOUND_SUCCESSOR_ATTEMPT"`, not `scheduler` (design L621–L622);
     the plan must cite the design limb that would license a scheduler, or drop the row.
   - T3: either cite the design's queue evidence pattern (design L561) or emit
     `"NO_MECHANISM_MAPPED"`.
2. Update the Task 12 tests at L2534–L2542 accordingly (remove the `assertEqual(..., "scheduler")`
   and `assertNotEqual(..., "queue")` assertions).
3. Add one plan-level assertion that no `ExperimentOutcome` may name a mechanism whose design
   §10.1 FAIL limb is `NOT justified` — mirroring the `adoption: false` invariant.

**Supporting weakness (same item, non-blocking):** M2-6 (design L645–L648) requires a
case-insensitive scan of `requirements/gate0.lock` and any Gate-2 lock for
`redis|kafka|qdrant|…` returning no match, and the plan's own receipt claims it (L3490:
"`tests/gate2` dependency scan; `requirements/gate2.lock` has no third-party dependency"). No task
in the plan implements that scan — the only mechanism-name rejection is
`gate2.protocol._MECHANISM_TOKENS` (L415–L419), which scans *protocol input strings*, not
dependency locks. The M2-6 guard is therefore asserted, not enforced. Minimal correction: add the
one-line regex scan to `scripts/verify-gate2.sh` over `requirements/gate0.lock` and
`requirements/gate2.lock`.

---

## 4. Maturity creep — **PASS**

**Finding:** no task claims, computes, or implies `M4_OUTCOME_GATED_READY`, an outcome-gated
readiness, a production SLA, a production throughput/latency/memory target, or an archive-scale
requirement. No numeric bound is presented as anything other than an experiment-local,
synthetic/protocol-test value.

Quoted plan text:

- L29: "**Deliverable maturity:** `M1_CONTRACTED` → `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY`. Nothing
  beyond."
- L40: "- `M4_OUTCOME_GATED_READY` or any outcome-gated claim." (explicit non-goal)
- L2777: `M4 = "M4_OUTCOME_GATED_READY"`; L2819–L2823 raises `MaturityError` for it;
  L2848: `m4_ready=False` hard-coded.
- L3343–L3347: `test_no_subcommand_can_request_M4` asserts a non-zero exit and `"M4"` in the output.
- L3462: "`M4_OUTCOME_GATED_READY is not claimed`, and cannot be claimed from synthetic evidence."
- L3521–L3522: "**Maturity claim:** `M3_SYNTHETIC_READY` only. Reliability/scale deficit remains
  `NOT_OBSERVED`; no mechanism is justified; `M4` is not claimed."
- Grep for `SLA|production target|throughput|p99|p95|availability target|archive-scale|guarantee`
  returns no claim surface anywhere in the plan (only the prohibition list and the M4 refusal).

**Numeric bounds examined (all experiment-local / synthetic):**

| Plan line | Value | Judgement |
| --- | --- | --- |
| L321–L322 | `experiment_bounds={"recovery_latency_units": 10, "duplicate_work_count": 0}` | Synthetic protocol-test bound, unit-named ("units", "count"), never seconds/bytes; no production analogue. |
| L995 | `MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT = 1` | Governance ceiling from the resource policy, not a production target. |
| L1011 | `repetitions: int = 2` | Matches design M3-1's `N ≥ 2`. |
| L220–L221 | `"heavy_local_exec_max_concurrent_without_new_measurement": 1`, `"same_gate_simultaneous_writer_controllers": 1` | Governance caps, not targets. |
| L952 | `scaling_law="linear_in_jobs_times_stages_times_artifact_bytes"` | Declared synthetic scaling law (design §6 requires one). |
| L1874–L1876 | `wall_units` synthetic cost values 3/5/4 | Test-only fixture values. |

No task reuses the Gate-0 retrieval diagnostics (20/24, 5/24, 3/6) as capacity thresholds
(design L291–L292 forbids it); the plan does not mention them at all.

**Non-blocking observation (AR-4 labelling).** Design AR-4 (L1026) requires synthetic
fixture/oracle bounds to be "labelled synthetic/protocol-test values". The plan's bounds are
carried as bare numbers inside `inputs.experiment_bounds` (L321–L322, L811, L3188); the only
synthetic marker is the global `config/gate2/default.json` key
`"synthetic_only": true` (L223), which **no module ever reads** (see C1). Minimal correction:
carry an explicit `bound_class: "synthetic_protocol_test"` (or equivalent) alongside each bound in
the preregistration schema (L734–L745) and the runner's bounds (L3188), so M3-6's "numeric and
non-placeholder" is accompanied by AR-4's required label. This is a labelling gap, not creep:
nothing in the plan presents these values as production targets.

---

## 5. Real-world scope creep — **PASS**

**Finding:** no task reads protected/real media, performs network egress, calls a provider,
downloads or changes a model, or writes canonical `main`.

- No network import or call anywhere: the enumerated stdlib stack (L9) contains nothing that
  egresses, and no `socket`/`urllib`/`requests`/provider SDK appears in any code block.
- Synthetic bytes only: L1087 `artifact=bytes(rng.randrange(256) for _ in range(spec.artifact_bytes))`
  — generated in memory; no file, no media, no path read. L971–L975: "They never read media, never
  call a Gate-0 stage body, and never sleep".
- No model download/change; no provider call. The scope receipt states it (L3469–L3470): "No
  protected or real media was read. No provider or cloud request was made. No model was downloaded
  or changed."
- No canonical-`main` write: every commit step (L285–L287, L3543–L3546) commits to the checked-out
  controller branch; no `push`, no `reset`, no `checkout main`, no merge. L3617: "**This plan is not
  authorized to execute.**"
- The Task 16 CLI test even pins the child environment (L3321–L3322:
  `env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", ...}`),
  which reduces rather than widens egress surface.

---

## 6. Over-engineering (YAGNI) — **PASS** (with numbered corrections)

**Minimality assessment — genuinely minimal and necessary.** Every substantive module maps to a
real approved requirement, and none is speculative generality:

| Plan artifact | Real requirement served |
| --- | --- |
| `src/gate2/protocol.py` (L294) | design §9.2 `I1`–`I10`, §9.3 `P1`–`P8`, §9.8 supersession; M2-2, M2-5 |
| `src/gate2/schema.py` (L589) | M2-1 (validator exits 0 on valid / non-zero on invalid), M2-2 placeholder scan; no third-party json-schema is permitted, so a small subset validator is required |
| `src/gate2/workload.py` (L908) | design §6 dimensions + declared scaling law; synthetic-fixture requirement |
| `src/gate2/model.py` (L1121) | design §3 definitions and predicates; sanctioned synthetic fakes for DEP-2/3/4/10 |
| `src/gate2/faults.py` (L1452) | design §4 classes (a)–(m) + honest unreachability |
| `src/gate2/measure.py` (L1829) | design §5 / M2-4 measurement carrier, MEASURED vs NOT_OBSERVED |
| `src/gate2/decision.py` (L2052) | design §9.4–§9.7, §10 mechanisms with `adoption:false` |
| `src/gate2/metaguard.py` (L2373) | design §9.6 + M2-9 |
| `src/gate2/experiments.py` (L2490) | design §10.1 `T1`–`T9` |
| `src/gate2/maturity.py` (L2672) | design §11.1/§11.2, M4 prohibition |
| `src/gate2/verify.py` + `scripts/verify-gate2.sh` (L2875–L2876) | M2-4/M2-5 fail-closed verifier and frozen-surface check |
| `src/gate2/runner.py` (L3074) | M3-1 (`N ≥ 2`, identical digests), M3-2 (`BR-1` end-to-end) |
| `src/gate2/cli.py` + receipts (L3297–L3300) | M2-1 command decidability, M3-7 scope receipt |

No module, abstraction or extension point is built "for a later gate". There is no plugin system,
no strategy registry beyond the design's own enumerated sets, no persistence, no configuration
framework.

Corrections (none of which enlarges scope; each removes or fixes an artifact that serves no
approved requirement):

**C1 — dead configuration surface, and the resource-policy binding is not actually bound.**
`config/gate2/default.json` (L200–L233) is consumed by exactly one test, and only for
`bindings.shared_contract_blob` / `bindings.approved_design_blob` (L165–L176). Never read by any
module: `runtime.interpreter_path`, `runtime.observed_version`, `runtime.third_party_dependencies`,
`runtime.cache_policy` (L217), `resource_ceiling.*` (L219–L222), `synthetic_only` (L223),
`policy.permitted_artifact_types` (L224–L231), `bindings.erratum_commit_sha`,
`bindings.gate_execution_base_sha`, `bindings.resource_policy_blob`,
`bindings.executor_amendment_blob`. Meanwhile the ceiling that *is* enforced is a hard-coded
constant (L995) and `ProtocolInputs.bindings` (L3172–L3175) carries neither `resource_policy_blob`
nor `executor_amendment_blob`, although design binding rule G2-A1 (L58–L66) requires every Gate-2
preregistration to bind the resource policy by exact blob digest.
*Design requirement served:* none for the unread keys. *Minimal correction:* either (i) load the
config once in `gate2.protocol`/`gate2.workload` and bind `resource_policy_blob` +
`executor_amendment_blob` into `ProtocolInputs.bindings` and the preregistration schema
(L734–L745), or (ii) delete the unconsumed keys and state in the scope receipt that this synthetic
plan does not consume the resource policy. Option (i) is preferred because G2-A1 already requires
it.

**C2 — two fixtures are created and never used; one is incoherent.**
L774 `missing_bound.json` and L776 `mechanism_preselect.json` are listed as created files, but the
Task 4 tests build their payloads inline instead (L840–L842, L850–L852); no test reads either file.
Worse, L882 defines `missing_bound.json` as "identical to `valid.json` with `"inputs": {}`" while
`valid.json` already has `"inputs": {}` (L876) — so the fixture would be byte-identical to the
valid fixture and could not carry a defect.
*Design requirement served:* M2-1 requires a fixture with a missing threshold **or** digest; the
missing-digest fixture (L772) already satisfies it. *Minimal correction:* delete both unused
fixtures and the L882 description, or add tests that load them and give `missing_bound.json` a
genuinely missing/empty bound that the schema or `P5` rejects.

**C3 — maturity is obtainable by fiat, not from evidence.**
`EvidenceBundle` (L2995–L3012) is only ever populated from an all-`True` literal:
`complete_bundle()` in tests (L2892–L2913) and `_complete_evidence()` in the CLI
(L3397–L3398, L3415, L3426). Nothing in the plan converts `run_synthetic_protocol`'s actual output
(L3248–L3272) into an evidence bundle, so Task 16 Step 5's governing check
(`gate2.cli maturity --evidence complete` → `M3_SYNTHETIC_READY`, L3538–L3539) demonstrates that
the *verifier* can print M3, not that the executed protocol earned M3. Two criteria have no
implementing machinery at all: M2-6's lock scan and M3-8's forbidden-claim scan (design L677–L682),
which the M3 receipt asserts anyway (L3515: "forbidden-claim scan over Gate-2 protocol/report
artifacts").
*Design requirement served:* none requires a fabricated-evidence CLI flag; §11 is explicit that
criteria are decided by command or named artifact, and M3-5 (design L670–L673) requires the
decision procedure to be "**actually executed** (not merely schema-checked)".
*Minimal correction:* remove `--evidence complete|empty` (or rename it `--self-test` and print a
`SELF_TEST_NOT_EVIDENCE` marker), add one integration test that derives the bundle from the
executed run or a recorded evidence artifact file, and implement the M2-6/M3-8 scans in
`scripts/verify-gate2.sh`. **Flagged for the coordinator:** this is an evidence-integrity defect
rather than a YAGNI defect; I have kept it out of this lane's blocker list so that the
coverage/evidence lane owns the verdict, but it is the most consequential non-scope defect I
found.

**C4 — rebuildability tests are tautological.**
L1214–L1218 (`test_projection_is_rebuildable_and_deterministic`) and L1220–L1225
(`test_rebuild_does_not_mutate_retained_records`) call `rebuild_projection(ledger)` twice on the
same in-memory object; the runner does the same (L3236–L3238, L3267–L3270). Equality is guaranteed
by construction and proves nothing about rebuilding from *retained records* (design §3 row 13,
L225; DEP-4).
*Minimal correction:* serialize the ledger (`records_digest` inputs → dict/JSON), reconstruct a
fresh `JobLedger`, and rebuild the projection from that, asserting the digests still match.

**C5 — the "distribution over repetitions" is nominal.**
L3218–L3222 adds the same deterministic `cost` value on every repetition, so
`summarize(...)["is_distribution"]` is `True` with zero variance, and the only varying observation
(`wall_clock_seconds`, L3261) is deliberately excluded from `measurements`.
*Requirement served:* M3-1/design §5 ("a distribution over declared repetitions") — met only
nominally. *Minimal correction:* either record a genuinely varying declared measurement, or state
in the artifact that synthetic repetition variance is zero by construction.

**C6 — phantom traceability references.** L102 ("`A`–`K` of the design's §7 responsibilities") and
the self-review table L3556–L3566 ("§7-A … §7-K") and L3570 ("§9.9 supersession discipline") cite
sections that do not exist in the approved design or its predecessor. Verified: design blob
`0fee9ae9…` has `§7 = Q7 — What evidence proves restart/recovery correctness` with predicates
`R-1`…`R-6` (L364–L388) and `§9.1`–`§9.8` only (supersession discipline is **§9.8**, L535);
prior blob `3acc03fa…` (present locally) is identical in this respect; `§7-A`/`§9.9` appear in no
reviewed authority document.
*Requirement served:* every task does map to a real requirement elsewhere (§3, §4, §5, §6, §9.2,
§9.3, §9.4–§9.8, §10.1, §11.1, §11.2), so no task is unjustified — but a certifier cannot verify
the cited mapping, and the plan's claim at L3580 ("No approved design requirement is left without a
task") is asserted through fabricated labels. *Minimal correction:* relabel the table to the
actual sections (`§9.2`/`§9.3` for I/P, `§3` for the model, `§4` for faults, `§5` for measurement,
`§6` for workload, `§9.4`–`§9.8` for the decision engine, `§10.1` for T1–T9, `§11.1`/`§11.2` for
M2/M3, `§3` row 13 + DEP-4 for rebuildability, `§16` for scope prohibitions), and `§9.8` for
supersession.

**C7 — file-structure map is incomplete and self-inconsistent.** The map at L72–L96 omits three
modules that later tasks create: `src/gate2/metaguard.py` (Task 11, L2373), `src/gate2/verify.py`
(Task 14, L2875), `src/gate2/runner.py` (Task 15, L3074). L7 says "four empty `__init__.py` markers
under `tests/gate2/`" while L90 and L145 create three.
*Minimal correction:* add the three rows; change "four" to "three". Also L141 cites
`scripts/verify-workspace.sh:244-256`; the actual block is L244–L255 (L256 is blank).

**C8 — package-marker justification is asserted, not demonstrated.** L90: "Package markers so
dotted `unittest` targets work". Dotted imports resolve through PEP-420 namespace packages, and
Gate-0's own 34-module package has no `__init__.py` anywhere (verified: `src/gate0/__init__.py`
absent). The markers may still be needed for `unittest discover -t .`, but the plan asserts a
general reason that is not generally true. *Minimal correction:* either drop the markers after
demonstrating that `python3 -m unittest discover -s tests/gate2 -t .` still collects, or restate
the reason as the specific discovery constraint that requires them.

**C9 — five independent copies of the two binding digests.** The shared-contract and
approved-design literals appear in `config/gate2/default.json` (L206–L207), the Task 1 test
(L168, L175), the Task 2/Task 4 test constants (L310–L311, L794–L795), `gate2.runner.BINDINGS`
(L3172–L3175), the preregistration schema `enum` (L742–L743), and both receipts (L3481,
L3503–L3504) — and no production module reads the config at runtime. L3592 nonetheless presents
this as authority binding. *Minimal correction:* load the two digests once from
`config/gate2/default.json` and assert the schema `enum`, the receipts and `runner.BINDINGS`
against that single load. (Not a duplication *defect* in the design's sense; the duplication is
what makes drift invisible.)

**C10 — Gate-0 semantics are duplicated without an equality guard.** L7 claims the plan reuses
Gate-0 primitives "rather than duplicating them", but `gate2.model.LogicalJob.idempotency_key`
(L1272–L1279) is a byte-identical re-implementation of `src/gate0/repeat.py:13`,
`idempotency_key`, and `Attempt.is_legal_retry_of` (L1310–L1320) mirrors
`src/gate0/repeat.py:21` `can_retry`. `AR-5A` (design L1027) requires the idempotency-key formula to
remain unchanged. The duplication is design-sanctioned as a synthetic fake (§21.3), but nothing
asserts equality, so "unchanged" is only self-asserted. *Minimal correction:* add one unit test
asserting the Gate-2 key equals `gate0.repeat.idempotency_key` for representative inputs. The
import is pure — verified: `src/gate0/repeat.py` imports only `gate0.canonical_json`,
`gate0.failure` and `gate0.identity`, and `gate0/failure.py` imports only `gate0.identity` — so
this adds no Gate-0 stage dependency and no repair.

---

## 7. The one governance-visible change — `scripts/verify-workspace.sh`

**Plan's edit (quoted, L248–L267):** replace the `find` predicate (L250–L255) with a version that
adds `! -path 'src/gate2/*' \` (L264) and update two message strings (L267). The cited target
`scripts/verify-workspace.sh:244-256` is accurate as a block (the script's comment is at L244–L246,
the `find` at L247–L250, the `if` at L251–L255).

**Independent verification of the current script.** `scripts/verify-workspace.sh` L247–L255:

```bash
unexpected_source_path="$(find src -type f \
  ! -path 'src/README.md' \
  ! -path 'src/gate0/*' \
  -print -quit)"
if [[ -z "$unexpected_source_path" ]]; then
  pass 'source files are limited to src/README.md and authorized src/gate0/ paths'
else
  fail "unexpected source file exists outside authorized paths: $unexpected_source_path"
fi
```

with the governing comment at L244–L246: "Gate-0 implementation is explicitly authorized under
src/gate0/. Keep the source boundary fail-closed: src/README.md is repository documentation, and
**every other src path must be within the authorized Gate-0 subtree.**"

**Judgement.**

- **Minimal: yes.** Exactly one predicate is added, one declared subtree wide, plus two message
  strings. No existing predicate is loosened, no wildcard like `src/*` is introduced, and the
  granularity (`src/gate2/*`) matches the existing `src/gate0/*` rule. The quoted replacement
  strings match the current file verbatim (verified against L252 and L254), so the edit is
  executable as written.
- **Fail-closed: yes, behaviourally.** The check remains a deny-by-default allowlist: any path
  outside `src/README.md`, `src/gate0/*` and `src/gate2/*` still fails and still names the first
  offender via `-print -quit`. What is **lost** is the *meaning* of the boundary — it no longer
  says "the only implementation under `src/` is Gate-0". What is **gained** is a Gate-2
  implementation home that is covered by the repository's own fail-closed check instead of
  escaping it.
- **Genuinely necessary: yes, conditional on the chosen layout.** With `src/gate2/__init__.py`
  created (L142), the unmodified predicate would print `src/gate2/__init__.py` and produce a new
  FAIL. Task 1 Step 5 (L279–L280: "Expected: `3` … **No new failure may appear.**") and Task 16
  Step 5 (L3535–L3536) both require the FAIL count to stay at the activation baseline, so the
  edit is required for the plan's own acceptance steps.
- **Is the widening an unjustified weakening?** No, but the plan's *justification* is thin — it is
  asserted four times (L7, L61, L138, L248) and argued nowhere. The authority exists and the plan
  never cites it: design `AR-2` (L1024) grants
  `AR-2 = APPROVED_GATE2_LOCAL_ARTIFACT_SURFACE` and states "The plan may define exact Gate-2-local
  paths, schemas, validators and ownership." The widening is therefore authorized by the approved
  design, not a unilateral boundary change — but the plan must say so.

**Alternative placement, and why I do not recommend it.** Gate-2 code could live outside `src/`
(e.g. `scripts/gate2/`), which would avoid this edit entirely, since `verify-workspace.sh` guards
only `src/` (plan L63 correctly notes `tests/` is likewise unguarded). I judge that **worse**, for
three reasons: (i) it *evades* rather than satisfies the boundary — implementation would sit where
the fail-closed check cannot see it, which is a larger governance regression than a one-subtree
allowlist widening; (ii) it breaks the repository's established convention that implementation
lives under `src/` (`src/gate0/`, with the 34-module package verified present); (iii) it does not
actually avoid the governance deviation, because `schemas/gate2/**` and `config/gate2/**` are still
created, and design `M2-4` (L640–L642) reads "`git diff origin/main -- schemas/ config/gate0/default.json
src/` is empty" — which is **already unsatisfiable** once `schemas/gate2/` exists. So the
alternative saves one script edit at the cost of unguarded implementation plus the same criterion
deviation.

**Recommended option: keep the plan's `src/gate2/` layout and the widening**, with two required
corrections:

1. **Update the now-false comment** at `scripts/verify-workspace.sh:244-246`. After the edit it
   would still assert "every other src path must be within the authorized Gate-0 subtree", which
   the new predicate contradicts. The plan updates the two `pass`/`fail` strings (L267) but not the
   comment that states the rule. Minimal correction: extend the same replacement to rewrite
   L244–L246 as, e.g., "Gate-0 and Gate-2 implementation are explicitly authorized under
   `src/gate0/` and `src/gate2/`. Keep the source boundary fail-closed: `src/README.md` is
   repository documentation, and every other `src` path must be within one of those authorized
   subtrees."
2. **Record the M2-4 scope deviation explicitly.** Task 14's verifier checks only the Gate-0
   directories — L3039: `git diff --quiet origin/main -- src/gate0 schemas/gate0 config/gate0
   tests/gate0` — whereas approved `M2-4` (design L640–L642) names `schemas/ config/gate0/default.json
   src/` in full. The narrowing is *necessary and authorized* (AR-2 permits Gate-2-local
   `schemas/gate2/` and `src/gate2/`), but it is currently silent; the M2 receipt (L3488) merely
   maps `M2-4` to "`scripts/verify-gate2.sh` frozen-surface check". Minimal correction: add one
   sentence to the plan and to `docs/gates/gate2/receipts/m2-scaffolded-receipt.md` stating that
   `M2-4`'s literal `git diff` scope is interpreted as the Gate-0 subtree only
   (`src/gate0`, `schemas/gate0`, `config/gate0`, `tests/gate0`) because `AR-2`
   (`APPROVED_GATE2_LOCAL_ARTIFACT_SURFACE`) authorizes Gate-2-local `src/gate2/`, `schemas/gate2/`
   and `config/gate2/`.

Because the plan's choice is sound and the two gaps are correctable without changing the
architecture, **item 7 is PASS, not a blocker.**

---

## 8. Out-of-lane observations (recorded for routing; not part of this lane's verdicts)

These are real defects I observed while reading, but they belong to coverage/evidence/correctness
rather than YAGNI or scope discipline. Recording them so they are not lost.

1. **`gate2.schema.validate` crashes on a schema `type` array.** `preregistration.json` declares
   `"supersedes": {"type": ["string", "null"]}` (L739), and `validate` does
   `_TYPES[expected](document)` where `_TYPES` is a `dict` keyed by name (L692–L694). Probed
   locally: `_TYPES[["string","null"]]` raises
   `TypeError: cannot use 'list' as a dict key (unhashable type: 'list')`, not `SchemaError`.
   The Task 4 Step 4 expectation "PASS (6 tests)" (L888–L889) would therefore be an ERROR, not a
   pass, on the first fixture test. Minimal correction: normalise `type` to a tuple of names and
   accept a document matching any one of them.
2. **M2-6 and M3-8 have no implementing machinery** (design L645–L648 and L677–L682) while the
   receipts assert both (L3490, L3515) — see C3.
3. **M3-4's "at least one synthetic positive case and one false-suggestion discrimination case
   per class"** (design L666–L669) is not covered for all of `C1`–`C7`; the M3 receipt points at
   `test_maturity.py` and `test_decision.py` (L3511), but `test_decision.py` exercises only
   `C1`/`C2`/`C3`/`C4`/`C7` and no class has a paired false-suggestion case.
4. **Task 1 Step 5's baseline FAIL count of `3`** (L280) could not be verified because the plan
   prohibits running the verifier. Read-only environment probes confirm the branch is not `main`,
   `external/` is absent and `prototypes/google-video-analyzer/.env.local` is absent (3 candidate
   failures), but `gh` is PRESENT, so the count depends on whether `gh repo view` succeeds
   (script L257–L263); no network was used to check. Not a scope concern.

---

## 9. Final verdict

**PLAN_BLOCKED** — one in-lane blocker. The plan is otherwise disciplined: no durable service, no
Gate-0 modification, no maturity creep, no real-media/network/model/canonical-`main` surface, and
its module set maps to real approved requirements.

### Numbered blocker list (plan-only defects, exact minimal correction)

1. **[Item 3 — mechanism adoption leak] The T1–T9 registry emits mechanism licences that the
   approved design refuses.**
   Evidence: L2599–L2606 declares `licensed_mechanism` = `scheduler` (T4), `lease` (T6),
   `drive-materialization` (T8), `queue` (T3); L2634 emits it as
   `licensed_on_fail_points_to` into a digested `ExperimentOutcome` that the runner republishes
   (L3224–L3225, L3264); L2537 and L2542 hard-code the T4 mis-licence into required tests.
   Contradicted design text: L611–L613 ("**No capacity or fault observation can ever *authorize*
   materialization**; T8 can only return 'not needed by Gate 2'"), L619–L622 ("A FAIL on T4 does
   not license a durable queue; it licenses a digest-bound successor attempt"), L604–L605 ("Limb
   (a) failing without (b) licenses **enforcement of the existing serial rule**, not a lease
   mechanism"), L561 (the queue evidence pattern T3 does not test).
   *Exact minimal correction:* replace the single `licensed_mechanism` field with design-faithful,
   limb-conditional outcomes: T8 emits no mechanism for either result (FAIL →
   `"NOT_NEEDED_BY_GATE2"`); T6 emits `"ENFORCE_EXISTING_SERIAL_RULE"` for limb (a) only and
   `lease` only for limb (b)/(a)+(b); T4 FAIL emits `"DIGEST_BOUND_SUCCESSOR_ATTEMPT"`; T3 either
   cites design L561 or emits `"NO_MECHANISM_MAPPED"`. Update L2534–L2542 to assert the corrected
   outcomes, and add a plan-level invariant that no emitted licence may name a mechanism whose
   design FAIL limb is `NOT justified` (mirroring the `adoption: false` invariant at
   L2255–L2264).

2. **[Item 3 — supporting, same correction pass] M2-6's mechanism-dependency scan is asserted but
   never implemented.** L3490 claims "`tests/gate2` dependency scan; `requirements/gate2.lock` has
   no third-party dependency"; no task performs the design L645–L648 regex scan over
   `requirements/gate0.lock` and `requirements/gate2.lock`.
   *Exact minimal correction:* add the one-line case-insensitive scan
   (`redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib`) to
   `scripts/verify-gate2.sh` (L3015–L3046) and make `M2-6`'s evidence key derive from its exit
   status.

### Required corrections before execution (non-blocking to this lane's scope verdict)

- `scripts/verify-workspace.sh:244-246` comment must be updated with the predicate (item 7,
  correction 1).
- The `M2-4` literal-scope deviation must be recorded in the plan and the M2 receipt (item 7,
  correction 2).
- Item 4: attach AR-4's synthetic/protocol-test label to each experiment-local bound.
- Item 6: C1 (dead config + unbound resource policy), C2 (two unused/incoherent fixtures),
  C3 (maturity-by-fiat CLI path), C4 (tautological rebuild tests), C6 (phantom `§7-A`–`§7-K` /
  `§9.9` citations), C7 (file-map omissions; "four" → "three"), C9 (five copies of the binding
  digests), C10 (duplicate Gate-0 key formula with no equality guard). C3 is the most consequential
  and should be routed to the coverage/evidence lane if it is not already reported there.
- Section 8 item 1 (`type: ["string","null"]` → `TypeError`) must be fixed or Task 4's own tests
  error out; it is a one-line correction to `gate2.schema.validate`.
