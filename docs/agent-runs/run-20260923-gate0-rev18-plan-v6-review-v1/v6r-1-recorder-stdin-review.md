# Gate-0 Revision-18 Plan V6 — V6R-1 Pytest Recorder / Controlled-Command Stdin Review

**Role:** `V6R-1`  
**Review mode:** independent, review-only  
**Review subject:** `290f09b6363d963ce5b2b8cb699100f3a1ad78ba`  
**Plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v6.md`  
**Verified plan blob:** `8f324fe3951b307b4f634346cff37552d2ef38d8`  
**Reviewer branch:** `review/gate0-rev18-plan-v6-r1-recorder-stdin-v1`

This review is confined to V6-01, V6-03, FV1/FV2/FV4 interaction, the exact 942-node inventory, preserved V5-06 recorder/baseline closure, and preserved V5-09 PRE/POST path-set closure. It does not reopen Revision-18 architecture and does not execute the implementation plan.

## 1. Frozen identity and authority verification

Before substantive review I independently resolved the review subject and required artifacts.

| Artifact | Ref | Resolved blob | Result |
|---|---|---|---|
| V6 plan | `290f09b6363d963ce5b2b8cb699100f3a1ad78ba` | `8f324fe3951b307b4f634346cff37552d2ef38d8` | exact |
| V6 author verification | same review subject | `896ae51ffa82200cdb54de22438347d54367f37b` | exact |
| V6 moderator intake | `3b7fc3157419e3c34d69c8b6553c842b594c9b39` | `e9819950d80532641617083ae729956295539280` | exact |
| V5 moderator convergence | `35fcf85b8a3c4858b6613d2d2ab6516de2e61a90` | `50cdb498c1646e7d6a4a0d09a64f031345534c17` | exact |
| failed V5 plan | `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d` | `7df69992b520def485eb4a1cda6b7f0fe8982fdd` | exact |
| later freeze record | `9a2be99a81eb25dbcd36f5b359cf2dfc1eb0727d` | `03d7d11c5912e921efd455b1f470802a24e81a13` | exact; metadata only, not substituted as subject |
| Revision-18 spec | `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb` | `21e651503bff6dc2b369ad45923d16a3af8adf1c` | exact |
| Revision-18 ruling | `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb` | `97c8c7e0ebddad715bf1002a44d71720965735d9` | exact |
| final owner approval | `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1` | `3f6230e8663e4267eddf7cada1608ea5396708b2` | exact |

Repository bootstrap/handoff material read before the narrow review:
- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`

The current narrow frozen planning/review evidence controls over older global-handoff statements where stale. The final Revision-18 authority preserves Option-A/A2R/M1R, `C2_AMENDMENT_REQUIRED=NO`, `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`, and `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`. The governing ruling and owner approval keep implementation and all restricted runtime activity unauthorized.

## 2. Methods

I used only read-only repository/GitHub inspection plus deterministic text parsing, set arithmetic, UTF-8 octet counting, and an independently implemented SHA-256 calculation whose `abc` self-test matched the standard digest. I did not execute plan tasks or pytest, install dependencies, provision a venv, inspect the host, build/sign, perform profile-freeze measurement, run Generation B/live Stage B, call a provider/model, or access protected media.

For pytest semantics I read upstream `pytest-dev/pytest@8.3.3` source directly:
- `src/_pytest/skipping.py`, blob `9818be2ab032617986b6bb9b6f9bf1bcbbc92641`;
- `src/_pytest/reports.py`, blob `77cbf773e237a6ecab941ecdd68f685e4f06bf06`;
- `src/_pytest/runner.py`, blob `0b60301bf5f4b6369cc0991624a2a939b55fc9e5`;
- `src/_pytest/nodes.py`, blob `51bc5174628f9d172c037ed76e9f2a63e67ee92e`;
- `src/_pytest/_code/code.py`, blob `8fac39ea298fe594e00da72991f207d6e3d32d52`.

## 3. V6-01 pytest-8.3.3 recorder

`V6_01_RECORDER_CLOSURE = PASS_IN_ASSIGNED_SCOPE`

Upstream pytest 8.3.3 confirms the V6 premise. In `_pytest/skipping.py`, strict XPASS is a call report with `outcome="failed"` and string `longrepr="[XPASS(strict)] " + reason`, without assigning `wasxfail` in that branch. Non-strict XPASS instead becomes passed with `wasxfail`.

V6's recorder therefore corrects the accepted V5 defect. Its strict branch is before generic call failure and requires the stored call report, failed outcome, no `wasxfail`, string `longrepr`, and exact `[XPASS(strict)]` prefix. Non-strict XPASS remains `wasxfail + passed`; expected XFAIL is skipped plus `wasxfail`; ordinary call failure is FAILED; setup/teardown failure takes precedence as ERROR; ordinary skip remains SKIPPED. `_terminal` rejects a second terminal classification.

The plan-owned tests include a real nested pytest-8.3.3 strict-XPASS case plus the preserved recorder family: `ORDINARY_PASS`, `ORDINARY_ASSERTION_FAILURE`, `SETUP_ERROR`, `TEARDOWN_ERROR`, `COLLECTION_ERROR`, `ORDINARY_SKIP`, `EXPECTED_XFAIL`, `NONSTRICT_XPASS`, `DESELECTED`, with separate duplicate-terminal and hook-order tests.

For ordinary Python failures, pytest 8.3.3's standard report construction uses structured failure representation rather than the strict-XPASS string injected by the skipping plugin; ordinary diagnostics that merely resemble XPASS do not satisfy the exact strict branch.

A collected node with no runtest/deselection path is rejected by `snapshot()`. A hypothetical delivered runtest report without `pytest_runtest_logfinish` would not be rejected by `snapshot()` alone, but pinned pytest 8.3.3's default `pytest_runtest_protocol` emits logfinish after `runtestprotocol`, and FV1 additionally requires exactly 942 outcomes. I found no successful frozen-path acceptance from this hypothetical; it is nonblocking.

## 4. V5-06 / FV1 / FV2 recorder regression

`V5_06_REGRESSION = PASS_IN_ASSIGNED_SCOPE`

The pre-Task-1 baseline embeds the same corrected `4.1 recorder used by FV1/FV2. FV2 explicitly reruns the historical suite with that recorder and compares exact pre-deselection collection, deselected set, executed set, node-to-terminal outcome map, and collection errors.

Collection capture remains `@pytest.hookimpl(tryfirst=True)`. The singleton `test_recorder_tryfirst_snapshot_is_registration_order_independent` requires byte-identical snapshots under the relevant ordinary plugin-registration orders. Deselection uses the same single-terminal guard. Failed collection reports retain ERROR semantics. No alternate baseline/FV1/FV2 terminal mapper was found.

## 5. Independent 942-node recomputation

I mechanically parsed the exact `7 JSON grammar.

| Quantity | Recomputed |
|---|---:|
| singleton nodes | 200 |
| parameter families | 24 |
| parameterized nodes | 742 |
| total nodes | 942 |
| unique nodes | 942 |
| duplicates | 0 |

FV1 binds the exact resulting set, not only the count. It requires pre-deselection collection == sorted expected set, executed set == sorted expected set, no deselections, no collection errors, exactly 942 terminal outcomes, every exact expected node PASSED, and pytest exit code zero. Duplicate generation, renamed/missing nodes, skipped/deselected expected nodes, extra implementation-authored nodes, and count equality with set inequality therefore fail.

## 6. V6-03 stdin manifest/body recomputation

Independent `4.2.1 parse:
- task-step records = **70**;
- unique task-step ids = **70**;
- duplicate task-step ids = **0**;
- `EXACT_BYTES` records = **3**.

The three exact stdin blocks are `PRETASK_BASELINE_PY`, `FV1_PY`, and `FV_DRIVER_PY`. Every `NONE` record has null block id, zero octets, and null digest.

Using the frozen byte law — bytes after the here-doc delimiter through the final LF immediately before terminating `PY`, excluding delimiter lines — I independently recomputed:

| Block | Octets | SHA-256 | Match |
|---|---:|---|---|
| `PRETASK_BASELINE_PY` | 3741 | `988f93f310ff698872539012a0f60cc2516a4dc82a380fda425832170ef9d9b5` | exact |
| `FV1_PY` | 1183 | `71c2dc7755156b008b639c9805bc3487c4958bd9be66e0d049265055d031f39b` | exact |
| `FV_DRIVER_PY` | 916 | `e95cac418661c273caab9157bdf17d51f8e9a952f386122dd47bcad25edd69d4` | exact |

All three extracted bodies include the final LF.

The event contract captures exact bytes before execution, records count/hash in START, passes those same bytes as child stdin, and requires END to repeat identical stdin metadata. `NONE` forbids nonzero stdin metadata. Event/command sequences are strictly increasing. Exact argv, cwd, selected environment, task-step, and stdin metadata are pair-bound.

## 7. FV1/FV4 interaction and circular-truth review

FV1's driver is the controlled `FV1_EXACT_TEST_SET` command bound to exact `FV1_PY` count/hash. The shared FV2/FV3/FV4/FV5/FV6/FV8 driver is bound to exact `FV_DRIVER_PY`. Replacing either Python body while retaining argv `("${GATE0_PY}", "-")` changes count/hash and fails.

However, the command identity does not close over all behavior-defining inputs. This is the material finding in `10.

## 8. V5-09 PRE/POST writer-path regression

I independently parsed the `11 writer table and the frozen PRE/POST JSON lists.

Task 1–15:
- raw paths = 44;
- unique paths = 44;
- duplicates = 0.

Task 1–16:
- raw paths = 45;
- unique paths = 45;
- duplicates = 0.

The table-derived sets exactly equal the frozen PRE/POST lists. PRE-only is empty. POST-only is exactly:
`docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`.

FV5 requires exact set equality; proper subset and proper superset both fail.

`V5_09_REGRESSION = PASS_IN_ASSIGNED_SCOPE`

## 9. Adversarial falsification table

| Falsifier | Frozen V6 behavior | Disposition |
|---|---|---|
| ordinary failed Python call with XPASS-like text not in exact strict report form | FAILED | closed |
| non-strict XPASS | `wasxfail + passed` -> XPASSED | closed |
| strict XPASS | failed call + no `wasxfail` + exact string prefix -> XPASSED | closed |
| expected XFAIL | skipped + `wasxfail` -> XFAILED | closed |
| ordinary assertion failure | FAILED | closed |
| setup error | ERROR | closed |
| teardown error | ERROR | closed |
| ordinary skip | SKIPPED | closed |
| duplicate terminal event | `_terminal` raises | closed |
| missing collected node with no runtest/deselection path | `snapshot` raises | closed |
| report observed but hypothetical absent logfinish | default pytest 8.3.3 emits logfinish; FV1 separately requires 942 outcomes | nonblocking |
| same argv + one-byte stdin mutation | count/hash mismatch | closed |
| same argv + different Python body | count/hash mismatch | closed |
| omitted final LF | count/hash mismatch | closed |
| wrong count / correct digest | fails | closed |
| correct count / wrong digest | fails | closed |
| START/END stdin disagreement | fails | closed |
| `NONE` + nonzero stdin | fails | closed |
| unlisted controller command | no manifest match | closed |
| extra argv | fails exact argv | closed |
| alternate interpreter | fails exact argv | closed |
| altered one of seven selected environment keys | fails | closed |
| event/command sequence inconsistency | fails | closed |
| same argv/stdin/seven-key projection but altered `G0_REV18_V6_PLAN_PATH` | recorded identity unchanged while expected-truth source changes | **material** |
| same argv/stdin/seven-key projection but altered `G0_REV18_IMPLEMENTATION_BASE` | recorded identity unchanged while comparison base changes | **material, same root cause** |
| same argv/stdin/seven-key projection but altered `G0_REV18_VERIFY_PHASE` | recorded identity unchanged while PRE/POST semantics change | **material, same root cause** |

## 10. Material finding

### V6R1-F01 — controlled verifier identity omits behavior-defining environment inputs

**Evidence.** V6 `4.2 freezes selected environment to exactly seven keys:
`GATE0_PY`, `PYTHONPATH`, `PATH`, `LC_ALL`, `LANG`, `TZ`, `PYTHONHASHSEED`.

But the exact frozen stdin programs consume three additional control values:
- `PRETASK_BASELINE_PY` reads `G0_REV18_IMPLEMENTATION_BASE`;
- `FV1_PY` reads `G0_REV18_V6_PLAN_PATH`;
- `FV_DRIVER_PY` reads `G0_REV18_V6_PLAN_PATH`, `G0_REV18_IMPLEMENTATION_BASE`, and `G0_REV18_VERIFY_PHASE`.

The helper contracts do not remove this freedom: `load_plan_contract(plan_path: Path)` and `verify_fv4(plan_path, ...)` accept the supplied path; FV1 and the shared driver obtain path/base/phase from environment. Task 16 text tells the future controller what to export, but those values are not in the machine command identity FV4 certifies.

I mechanically projected two environments differing in all three behavior-defining variables while agreeing on all seven selected keys. Their ledger-selected environment tuples are byte-identical.

Most critically, with identical argv, exact stdin count/hash, and identical seven-key selected environment, FV1/FV4 can be pointed at a different `G0_REV18_V6_PLAN_PATH`. An alternate untracked plan file is not by itself excluded by the exact tracked changed-path set. This breaks the required separation between frozen plan-owned expected truth and runtime-selected truth.

**Why material.** V6-03 is intended to make the controlled verifier command single-valued. The frozen machine record still permits the same recorded command identity to consume different plan truth, implementation base, or phase. FV4 therefore cannot prove from its frozen command evidence that the recorded `python -` command used the intended control inputs. This requires a plan change before implementation.

**Narrowest required remediation.** Within already approved Revision-18 authority:
1. mechanically bind all behavior-defining verifier control inputs used by the three stdin programs, at minimum canonical `G0_REV18_V6_PLAN_PATH`, explicit authorized `G0_REV18_IMPLEMENTATION_BASE`, and `G0_REV18_VERIFY_PHASE`;
2. make START/END and FV4 validate them, by extending selected-environment truth or equivalent explicit fields;
3. require the plan path to equal the canonical frozen-plan path / reviewed lineage rather than an arbitrary runtime path;
4. distinguish or validate PRE versus POST driver use mechanically;
5. add RED tests mutating each variable under identical argv/stdin and require rejection.

`ARCHITECTURE_REOPEN_REQUIRED=NO`

## 11. Nonblocking observations

**NB-01 — recorder snapshot totality under hypothetical missing logfinish.** `snapshot()` itself checks collected-vs-deselected/executed presence rather than exact outcomes-vs-executed equality. Pinned standard pytest emits logfinish and FV1 independently requires all 942 outcomes, so no successful frozen-path acceptance was demonstrated. This does not require a plan change in this lane.

No other nonblocking observation was found.

## 12. Safety / no widening

~~~text
PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
IMPLEMENTATION_AUTHORIZED                   = NO
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO

IMPLEMENTATION_EXECUTED                     = NO
PROFILE_FREEZE_MEASUREMENT_EXECUTED         = NO
BUILD_SIGN_EXECUTED                         = NO
GENERATION_B_EXECUTED                       = NO
LIVE_STAGE_B_EXECUTED                       = NO
PROVIDER_MODEL_ACTIVITY_EXECUTED            = NO
PROTECTED_MEDIA_TOUCHED                     = NO
~~~

## 13. Final verdict

`VERDICT = BLOCKED`

`MATERIAL_FINDING_COUNT = 1`

`MATERIAL_FINDING_IDS = V6R1-F01`

V6-01 recorder semantics, the independent 942-node expansion, exact stdin body count/digests, V5-06 baseline/recorder preservation, and V5-09 PRE/POST sets pass this lane. V6-03 remains incomplete because controlled verifier identity omits behavior-defining environment inputs.

`ARCHITECTURE_REOPEN_REQUIRED = NO`
