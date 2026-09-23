# Gate-0 Revision-18 Implementation Plan v5 — V5R-2 Independent Verification

Date: 2026-09-23

LANE: `V5R-2`  
ROLE: `PLAN_V5_RECORDER_EFFECTS_FINAL_VERIFICATION`

## Review subject and scope

Reviewed exactly:

- subject SHA: `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v5.md`
- plan blob: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`
- author memo blob: `25e4654378c16b4691660ea0eec338f98d5d4f1c`
- binding convergence commit/blob: `218ab8df5611a375f13a5e26a534d35de85bae4a` / `676ae0262ec648bfd447acd050090708ec94dc2a`
- moderator intake commit/blob: `797f85117b968aec2381db96275dba882cef30c6` / `69ed16b091865c8008d4476a5e8546f918fd116d`

The review branch was independently verified identical to the frozen subject before this memo was written. This lane performed review only. No implementation, remediation, code/test/schema edit, installation, build/sign, profile-freeze measurement, Generation B, live Stage B, provider/model activity, protected-media activity, or repository runtime execution was performed.

## Independent §7 test-inventory recomputation

The computation used only the frozen v5 plan-owned §7 JSON inventory and its stated expansion law. The author memo and implementation constants were not used as the source of counts.

Results:

- singleton count: **178**
- parameter-family count: **24**
- parameterized node count: **738**
- total expanded node count: **916**
- unique expanded node count: **916**
- duplicate expanded node count: **0**

All 24 parameter families were expanded as the exact prefix plus `[` + explicit id + `]`. No parameter id contains `[`, `]`, backslash, newline, carriage return, or non-ASCII characters that would invalidate the intended explicit pytest node-id spelling. No family-local or cross-family expanded node-id duplicate was found.

## Closure results

### V5-05 — exact pytest recorder outcome model: NOT CLOSED

The plan-owned §4.1 recorder correctly distinguishes ordinary call failures, setup/teardown errors, ordinary skips, ordinary xfail, non-strict xpass, success, deselection, and duplicate terminal outcomes. However, the exact pinned pytest version is 8.3.3, and the plan's strict-XPASS claim is incompatible with that version's report semantics.

Official pytest 8.3.3 source, `pytest-dev/pytest@8.3.3:src/_pytest/skipping.py` (blob `9818be2ab032617986b6bb9b6f9bf1bcbbc92641`), implements strict xpass by setting the call report to `outcome="failed"` with longrepr `[XPASS(strict)] ...`; it does **not** attach `wasxfail` on that strict-xpass branch.

The frozen v5 recorder checks `call.wasxfail` before `call.failed`. Therefore a strict XPASS reaches `call.failed` and is terminally classified as `FAILED`, contrary to the frozen v5 law that xpass => `XPASSED`.

### V5-06 — hook-order-independent historical baseline: CLOSED

The historical frozen `tests/gate0/conftest.py` already has an ordinary-priority `pytest_collection_modifyitems` hook that removes `requires_signed_app` items and emits `pytest_deselected`.

V5 explicitly freezes the recorder collection hook as `@pytest.hookimpl(tryfirst=True)`, snapshots the pre-deselection collection, records the exact later `pytest_deselected` set separately, and includes the plan-owned registration-order inversion regression `test_recorder_tryfirst_snapshot_is_registration_order_independent`. §10.2 additionally requires byte-identical synthetic snapshots under both ordinary plugin registration orders. `tests/gate0/conftest.py` is excluded from the writer table and frozen by FV6.

No hook-order defect was found within this lane's scope. This does not cure the separate V5-05 terminal-classification defect.

### V5-07 — plan-owned transitive effect policy/scanner: NOT CLOSED

The §10.3 JSON manifest contains exact-looking process, network, traversal, local-resolution, and fail-closed rules, but its machine-facing `EffectPolicy` contract in §5.2 does not carry all of that truth.

The §5.2 `EffectPolicy` fields are:

- `production_roots`
- `safe_module_prefixes`
- `forbidden_network_prefixes`
- `allowed_process_leaves`
- `allowed_traversal_leaf`
- `traversal_apis`
- `unresolved_dynamic_local_rule`
- `unknown_external_rule`

The §10.3 policy additionally contains `process_surfaces`, `network_allowlist`, `local_resolution`, and `shell_true`, and names the safe-import field `safe_stdlib_or_local_prefixes`. No plan-owned callable loads those missing fields into `EffectPolicy`; the scanner contract is `scan_production_effects(policy: EffectPolicy) -> EffectScanResult`. This leaves part of the purported plan-owned policy outside the typed scanner input and therefore requires implementation-side interpretation or duplication.

There is also a concrete closed-family escape. §10.3 marks `os` as safe and enumerates process surfaces as `os.system`, `os.popen`, `os.spawn*`, and `os.exec*`, but does not include `os.posix_spawn`, `os.posix_spawnp`, or `os.fork`. CPython 3.11.9 documents `os.posix_spawn` as a wrapper around the POSIX process-spawn API and recommends `subprocess.run` as the higher-level alternative. The §7 process-surface regression family likewise exercises `os.spawnv` and `os.execv` but not `os.posix_spawn`.

Under the literal frozen rule set, a direct or aliased `os.posix_spawn` call is rooted in a safe module, is not one of the named process families, is not network or traversal, and is not rescued by the unknown-external-import rule. Treating it as PROCESS would require scanner-author widening beyond the machine-carried policy.

### V5-08 — corroborated controlled-run FV4: NOT CLOSED

§4.2 freezes ledger events with canonical argv, cwd, selected environment, task/step, START/END marker, sequence values, and exit status. It then permits "exact plan verification Python here-docs". The frozen baseline/FV1/FV2-FV6/FV8 verification commands use `"$GATE0_PY" - <<'PY' ... PY`.

A here-doc body is stdin, not argv. The ledger schema has no stdin bytes, stdin digest, script digest, or equivalent binding. Consequently two materially different controller commands can produce the same allowed ledger argv (for example `["<GATE0_PY>", "-"]`), cwd, environment, and task/step while executing different Python bodies.

Adversarial example, not executed: replace an allowed verification here-doc body with a body that invokes a forbidden process or network effect. The ledger still records the allowed `python -` argv. FV3 scans only the frozen production roots, FV7 proves only the static Stage-B shell parser tests plus `bash -n`, and a transient stdin-driven action need not leave a VCS or prohibited-artifact delta. Therefore the frozen FV4 data model cannot mechanically establish that the logged stdin-driven verification command was the exact plan command/effect it claims to allow.

The scoped claim remains appropriately non-omniscient about external host history, but this is not an omniscience objection: it is an unbound input of commands that FV4 explicitly treats as controlled and allowlisted.

### V5-09 — phase-exact changed paths: CLOSED

The final v5 writer table was independently parsed.

- unique Task 1–15 writer union: **44 paths**
- frozen PRE list: **44 paths**
- PRE missing: **0**
- PRE extra: **0**
- unique Task 1–16 writer union: **45 paths**
- frozen POST list: **45 paths**
- POST missing: **0**
- POST extra: **0**
- duplicate writer paths: **0**
- POST-only path: exactly `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`

§10.5 requires exact equality in the applicable phase, so both a proper subset and a proper superset fail.

## Findings

### V5R2-F01

- **class:** MATERIAL_PLAN_BLOCKER / V5-05
- **exact v5 evidence:** §4.1 `ExactOutcomeRecorder.pytest_runtest_logfinish` classifies `XPASSED` only when the call report has `wasxfail`; otherwise `call.failed` becomes `FAILED`. The prose additionally claims strict-xpass reports carry `wasxfail`.
- **exact convergence requirement:** V5-05 requires xpass => `XPASSED`, with exact plan-owned recorder semantics; the review brief requires a block if xpass is misclassified.
- **adversarial example:** a pytest 8.3.3 test marked `@pytest.mark.xfail(strict=True)` whose body passes. Pytest emits a failed call report with `[XPASS(strict)]` and no `wasxfail`; v5 records `FAILED`.
- **consequence:** the exact terminal model is false for one required pytest outcome class; FV1/FV2 cannot claim exact outcome classification under the frozen recorder.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### V5R2-F02

- **class:** MATERIAL_PLAN_BLOCKER / V5-07
- **exact v5 evidence:** §10.3 freezes `process_surfaces`, `network_allowlist`, `local_resolution`, and `shell_true`, but §5.2 `EffectPolicy` omits those fields and renames the safe-import field; `scan_production_effects` accepts only `EffectPolicy`. The process family includes `os.spawn*`/`os.exec*` but not `os.posix_spawn` or `os.fork`, while `os` is safe.
- **exact convergence requirement:** V5-07 requires plan-owned exact effect-module rules, exact local-call resolution, exact process rules, no scanner-author discretion, and fail-closed handling of unknown/unresolved effects.
- **adversarial example:** `import os; os.posix_spawn("/usr/bin/true", ["/usr/bin/true"], {})` or the same call through a direct-import alias. It is a real process-creation surface but is not in the literal frozen process family.
- **consequence:** FV3 can either miss a process effect or recover only by implementation-authored policy widening; either outcome violates V5-07's required machine closure.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

### V5R2-F03

- **class:** MATERIAL_PLAN_BLOCKER / V5-08
- **exact v5 evidence:** §4.2 ledger binds argv/cwd/environment/task-step/START-END/exit status but no stdin/script content; the allowlist explicitly permits exact Python here-doc verification commands, and §4.1/§10.1/§10.6.1 use `"$GATE0_PY" -`.
- **exact convergence requirement:** V5-08 requires every controlled plan command to be ledgered and checked against the frozen plan command/effect allowlist, with forbidden process/network/build/provider/protected activity failing and independent corroboration.
- **adversarial example:** a ledger-valid `python -` command at an allowed verification task-step receives altered stdin that performs a forbidden subprocess or network action; the recorded argv remains identical to the allowed plan command.
- **consequence:** FV4 cannot mechanically distinguish the exact frozen here-doc from arbitrary stdin under the same allowed launcher, so controlled-command/effect compliance is not fully corroborated.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

No nonblocking finding was identified. No finding requires a new Revision-18 architecture decision.

## Task-16 FV1–FV8 repeatability

The repetition schedule itself is explicit and phase-correct:

1. before independent code review: PRE semantics;
2. after every accepted remediation: PRE semantics;
3. after receipt commit: POST semantics.

FV5 and FV6 are mechanically coherent in this lane. FV7 is restricted to the static boundary tests plus `bash -n`; it does not invoke Swift/build/codesign. FV8 is plan-owned shape comparison.

However, Task-16 repeatability as a whole is **not closed** because:

- FV1/FV2 depend on the defective strict-XPASS terminal model in V5R2-F01;
- FV3 is not mechanically closed under V5R2-F02;
- FV4 is not mechanically closed under V5R2-F03.

Therefore repeating FV1–FV8 cannot convert these plan-contract defects into valid closure.

## Current evidence / authorization honesty

The frozen plan continues to state and preserve:

`PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

`IMPLEMENTATION_AUTHORIZED=NO`

The plan explicitly states that synthetic fixtures are capability fixtures only and that the controller ledger is verification metadata, not Gate evidence. This review created no real Gate evidence and executed no restricted runtime activity.

## Lane disposition

`BASE_VERIFIED=YES`

`LANE_VERDICT=BLOCKED`

`MATERIAL_FINDINGS=V5R2-F01,V5R2-F02,V5R2-F03`

`NONBLOCKING_FINDINGS=NONE`

`ARCHITECTURE_DECISION_FINDINGS=NONE`

`EXPECTED_SINGLETON_COUNT=178`

`EXPECTED_PARAMETER_FAMILY_COUNT=24`

`EXPECTED_PARAMETERIZED_COUNT=738`

`EXPECTED_NEW_TEST_COUNT=916`

`EXPECTED_TEST_DUPLICATES=0`

`V5_05_PYTEST_RECORDER_CLOSED=NO`

`V5_06_HOOK_ORDER_BASELINE_CLOSED=YES`

`V5_07_EFFECT_POLICY_CLOSED=NO`

`V5_08_FV4_CONTROLLED_RUN_CLOSED=NO`

`V5_09_PHASE_PATH_SETS_CLOSED=YES`

`FV1_FV8_REPEATABILITY_CLOSED=NO`

`BASELINE_NOT_OBSERVED_PRESERVED=YES`

`IMPLEMENTATION_AUTHORIZED=NO`

`PLAN_MUTATED=NO`

`RUNTIME_ACTIVITY_EXECUTED=NO`
