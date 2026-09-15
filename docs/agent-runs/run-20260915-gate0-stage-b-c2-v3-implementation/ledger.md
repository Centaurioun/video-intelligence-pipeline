# Run ledger — `run-20260915-gate0-stage-b-c2-v3-implementation`

**Owner authorization:** pre-live implementation scope of the revision-9 Gate-0
Stage-B C² v3 implementation plan, Tasks 1–20. Live v3 signed Stage-B probe is
**NOT** authorized.

**Controller base SHA:** `7de380f5b113182cd9f5bbbc7c85b67b365937a0`
(`controller/gate0/portfolio-v1`, equal to `origin/controller/gate0/portfolio-v1` at start)

**Approved plan:** `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`
blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, revision 9.

## Authority verified at start of run

| Item | Verified value | Result |
|---|---|---|
| Controller HEAD | `7de380f5b113182cd9f5bbbc7c85b67b365937a0` | MATCH |
| `origin/controller/gate0/portfolio-v1` | `7de380f5b113182cd9f5bbbc7c85b67b365937a0` | MATCH |
| Plan blob at HEAD | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | MATCH |
| Python | 3.11.9 (`.venv-gate0`) | MATCH |
| pytest | 8.3.3 | MATCH |
| Swift | 6.3.3 (arm64-apple-macosx26.0) | MATCH |
| Xcode | 26.6 (17F113) | MATCH |

## FINDING B1 — pre-existing time-rot baseline failure (NOT caused by this run)

**Severity: load-bearing for Task 19 Step 4 / Task 20 Steps A and N.**

The plan's measured baseline (plan line 43) records **`794 passed, 2 deselected`**
at commit `9a76dcd443156fa663c80b4b412ac8f4fea02da1`.

The observed baseline at the controller head is:

```
25 failed, 769 passed, 2 deselected in 5.52s
```

`9a76dcd` **is** an ancestor of HEAD, and every intervening commit is a
plan-documentation-only commit (`docs(gate0): revise the v3 implementation
plan to revision N`). No executable code changed. Therefore the 25 failures are
**not** a code regression on the controller branch.

### Root cause (reproduced and proven, not hypothesised)

Fixture target-safety artifacts carry a hard-coded validity window:

* `tests/gate0/conftest.py:63-64` — `NOW = 2026-09-13T12:00:00+00:00`,
  `EXPIRES = 2026-09-14T12:00:00+00:00`
* `tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py:62-63` — same pair

Current UTC wall clock at the time of this run: **`2026-09-15`**.

`src/gate0/feasibility/macos_stage_b_target_safety.py:375-379` derives `STALE`
when `current > expires`. The three failing modules invoke
`scripts/verify-stage-b-sandbox.py` **without** `--now`, so the verifier uses the
real clock and C15 derives `TARGET_SAFETY_STATE:STALE`.

Minimal decisive experiment (same receipt, same capture, only the clock differs):

```
CLI without --now                       -> rc=20, verdict=NEEDS_WORK, failing=C15,
                                           detail=TARGET_SAFETY_STATE:STALE
CLI with --now 2026-09-13T12:00:00+00:00 -> rc=0,  verdict=PASS
```

Failure distribution: `test_macos_stage_b_v2_attribution_binding.py` (23),
`test_macos_stage_b_v2_verdict.py` (1),
`test_macos_stage_b_v2_cross_version.py` (1).

### Why this cannot be repaired inside frozen authority

The artifact's `validity.max_window_seconds` cap is `86400`, so a hard-coded
fixture window is guaranteed to rot within 24 h of its `created_at`. The three
files that carry the constant are historical v1/v2 **fixtures and tests**, which
Global Constraint 3 freezes ("v1/v2 evaluators, constants, `$id`s, fixtures
**and tests** are frozen; never delete a historical test or fixture") and which
the owner prompt §11 repeats ("Do not change: historical fixtures; historical
tests").

**Action taken:** not repaired. Recorded as a pre-existing baseline deviation.
The v3 fixture surface authored by this run is made **rot-immune** by deriving
its validity window from the fixture's own pinned `now` instead of the wall
clock, so no new v3 oracle inherits this defect.

**Disposition required from owner:** a narrow ruling either (a) authorising a
3-constant refresh of the frozen expiry values, or (b) accepting a documented
deviation so that Task 19/20's "0 failures" criterion is replaced by
"0 failures excluding the 25 known pre-existing time-rot nodes".

### B1 — OWNER RULING (received) and RESOLUTION

The owner ruled: **do not** refresh or rewrite the frozen v1/v2 expiry constants
or historical fixtures/tests, and **do not** waive the 25 failures as an accepted
certification deviation. The condition is a **test-harness deterministic-time
defect**, and a test-only/non-historical correction was authorised using the
verifier's already-supported explicit `--now` mechanism.

**Resolution — `tests/gate0/conftest.py` deterministic-time seam.** All 25
failing nodes invoke `scripts/verify-stage-b-sandbox.py` through
`subprocess.run` without `--now`. The seam is an autouse harness fixture that
supplies `--now 2026-09-13T12:00:00+00:00` (the fixtures' own pinned `NOW`) when,
and only when, a subprocess targets that exact script and the caller did not
already choose an instant. It is narrow by construction: non-verifier subprocess
calls — including the v1 driver and every worker/probe child — pass through
verbatim.

Owner requirements, each met and evidenced:

| Requirement | Evidence |
|---|---|
| frozen v1/v2 fixture/test bytes unchanged | `git diff --name-only` shows neither `test_macos_stage_b_v2_attribution_binding.py`, `test_macos_stage_b_v2_verdict.py`, `test_macos_stage_b_v2_cross_version.py`, `test_macos_stage_b_v2_target_safety.py`, nor any `tests/gate0/fixtures/stage-b-v2/` file |
| production evaluator semantics unchanged | no `src/`, `scripts/` or `schemas/` change in the seam commit; `verify_v2_receipt(now=None)` still means wall clock |
| wall clock still derives `STALE` | `test_wall_clock_evaluation_of_the_expired_artifact_is_stale` — real `subprocess.run`, rc 20, `C15` = `TARGET_SAFETY_STATE:STALE` |
| pinned replay derives the original PASS | `test_pinned_replay_restores_the_original_pass` — rc 0, `verdict == PASS` |
| both behaviours have regression evidence | `tests/gate0/unit/test_stage_b_historical_time_replay.py` (4 nodes, all passing) |
| conftest change is additive only | `git diff <base> -- tests/gate0/conftest.py \| grep -E "^-"` is empty |
| Task 19/20 keep a real zero-failure criterion | full suite is `815 passed, 2 deselected`, **0 failed** — "zero failures" is not redefined |

The anti-masking guard is deliberate: the STALE oracle fails if anyone ever
neuters the validity check instead of pinning the evaluation instant.

## FINDING B2 — defects inside the approved revision-9 plan text

Revision 9 is owner-approved and is being executed as the governing authority.
Three defects in its literal text were found during Tasks 1–2. Each is resolved
**against the plan's own oracle** (Task 18 Step 4: "Never weaken an oracle"),
never by weakening a test, and each is recorded here as a bounded correction.

### B2-1 — `test_v3_forbids_producer_c4_observed_and_boundary` targets a nonexistent path

Plan Task 2 Step 1 writes `r["child_inheritance"][key] = ...` at the **receipt**
top level. The v3 envelope carries C4 primitives only at
`worker_receipt.child_inheritance` (see the plan's own `make_v3_receipt`), so the
literal test raises `KeyError` — a test-setup error, which R9-9 states is **not**
valid RED. **Resolution:** the oracle now mutates
`r["worker_receipt"]["child_inheritance"]` and keeps the identical expected code
`FORBIDDEN_DERIVED_FIELD:child_inheritance:<key>`. Strengthening, not weakening.

### B2-2 — the Task-2 body omits the filesystem derived-field ban its own oracle requires

`test_v3_forbids_producer_filesystem_outcome` requires
`FORBIDDEN_DERIVED_FIELD:filesystem:outcome`. The plan's `_reject_derived_fields_v3`
*excludes* `outcome` when `where == "filesystem"`, and `_validate_v3_filesystem`
would instead raise `UNKNOWN_FIELD:filesystem:outcome`, which does not match the
oracle. **Resolution:** `_validate_v3_filesystem` now rejects
`V3_FORBIDDEN_FILESYSTEM_FIELDS = {"outcome", "closure_state"}` with the
`FORBIDDEN_DERIVED_FIELD:filesystem:<key>` code before the generic unknown-field
check. Additionally `C4_PID_FIELDS` now rejects non-positive PIDs and `bool`
(so `True` is never admitted as a PID), which R4-2 requires and the plan states
prose-only.

### B2-3 — `ALLOWED_ENVIRONMENT_KEYS_V2` does not exist in the repository

Plan Task 1 Step 3 presents the environment rule sets as additive to an existing
`ALLOWED_ENVIRONMENT_KEYS_V2`. That symbol existed nowhere in the tree (nor any
`ENVIRONMENT_ALLOWLIST*`). **Resolution:** the constant is introduced with the
plan's exact 15-key body; the v3 rule set is derived from it and the v2 constant
is left unmutated, so the `test_v3_rule_sets_do_not_mutate_the_v2_allowlist`
oracle holds as written.

### B2-4 — Task 3 and Task 4 are **not** path-disjoint from each other

Prompt §7 states Tasks 3 and 4 "may exploit disjoint Swift/source-identity
ownership where safe". The plan's own File map contradicts this: Task 3 owns
`macos/stage_b/Sources/StageBSandboxRunner/ChildLauncher.swift` (S16) and Task 4
also lists S16 as a modify target. Tasks 4 and 5 additionally share
`src/gate0/feasibility/macos_stage_b_worker.py` (S5). **Resolution:** Task 4 is
serialized behind Task 3 (Swift) and Task 5 (worker); Task 3 || Task 5 is the
only genuinely disjoint concurrency available on the early spine.

## Model-policy ruling (owner) — concurrency limitation, not a blocker

`AGENTS.md` rule 21 and `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` §2 require
every delegated child to have a **verified effective** model of `gpt-5.6-luna`
with reasoning effort `medium`.

This session runs on the DeepSeek Harness. The supported runtime surface
(`~/.dsh/settings.yaml` → `agent-default-model`) resolves the effective child
model to **`deepseek-flash` with reasoning effort `high`**, and the harness's
`subagent` tool exposes **no** `provider` / `model` / `reasoning_effort`
override. There is therefore **no supported surface that positively verifies an
effective child model of `gpt-5.6-luna` / `medium`**, and no Luna Medium lane can
be established.

**Owner ruling:** prompt §7 does **not** override rule 21. Because Luna Medium is
unverifiable, **no child lanes are spawned** — not DeepSeek Flash, not any
unknown-model child. Implementation proceeds **in-root**, preserving every TDD,
verification and evidence requirement.

**Recorded consequence:** this is a **concurrency limitation**, not a blocker to
Tasks 3–20. It has one substantive effect on the owner prompt's orchestration
model that must be visible at certification:

* The prompt's `CONTROLLER → SCHEDULER → OWNERSHIP MANAGER → INTEGRATOR →
  VERIFIER` topology and its ~8–16 concurrent lanes **cannot be instantiated** in
  this session.
* Consequently **no writer task in this run can receive independent child
  review** as prompt §15 requires ("Every meaningful writer task receives fresh
  review before root integration"), and no independent certifier lanes can be
  spawned for prompt §20 / plan Task 20 Step N.
* Tasks integrated in-root are therefore **provisional** pending either a
  harness that can verify Luna Medium, or an owner-authorised alternative
  review/certification surface.

## Task ledger

| Task | State | Base SHA | Candidate SHA | Verification |
|---|---|---|---|---|
| 1 v3 vocabulary/schema/scaffolding | **DONE** | `7de380f5` | `de9085b4` | RED `ImportError: STAGE_B_SCHEMA_VERSION_V3`; GREEN 8 passed; full-suite delta +8 pass / 0 new fail; no v1/v2 constant deleted |
| 2 v3 receipt validator | **DONE** | `de9085b4` | `a8ab9bb` | RED `ImportError: validate_stage_b_v3_receipt`; GREEN 9 passed; 61-test focused regression PASS; full-suite delta +9 pass / 0 new fail |
| 3 Swift Mode A + census ingest | READY_WRITE | `a8ab9bb` | — | not started |
| 4 execution/verifier source identity | BLOCKED (serialized behind 3 and 5, B2-4) | — | — | not started |
| 5 worker v3 lazy Stage-A isolation | READY_WRITE | `a8ab9bb` | — | not started |
| 6 certification dispatcher | READY_WRITE (path-disjoint) | `a8ab9bb` | — | not started |
| 7–14 v3 predicates (single writer) | PLANNED | — | — | depends on 5 |
| 15 v3 verdict + terminal sweep | PLANNED | — | — | depends on 7–14 |
| 16 assembler/controller/target-safety/run-evidence | PLANNED | — | — | depends on 15 |
| 17 v3 repeatability | PLANNED | — | — | depends on 16 |
| 18 falsifier sensitivity suite (25/39) | PLANNED | — | — | depends on 15 |
| 19 legacy freeze | PLANNED | — | — | depends on 18 |
| 20 pre-live freeze/build/evidence/certify | PLANNED | — | — | depends on 19; STOP at live boundary |

### Full-suite trajectory

| Point | Result |
|---|---|
| controller head `7de380f5` (pre-run) | `25 failed, 769 passed, 2 deselected` |
| after Task 1 `de9085b4` | `25 failed, 777 passed, 2 deselected` |
| after Task 2 `a8ab9bb` | `25 failed, 786 passed, 2 deselected` |
| after the B1 deterministic-time seam | **`815 passed, 2 deselected, 0 failed`** |

The 25 failures were the pre-existing time-rot set (Finding B1), unchanged
throughout until the seam resolved them. Every increment in `passed` is a newly
authored v3 oracle plus the 4 seam-evidence nodes. Task 19/20's "0 failures"
criterion is now met by a genuine zero-failure suite, not by redefinition.

## Workspace-verifier baseline (Task 20 Step N pre-validation)

`bash scripts/verify-workspace.sh` at `8634264` exits 1 with **exactly** the three
historical `FAIL` lines the plan records at line 44, and no others:

```
FAIL  local branch is not main
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
PASS  high-confidence secret scan has no tracked-file matches
```

This confirms the plan's Task-20 Step N expectation ("exactly the three recorded
FAIL lines and no others, plus `PASS high-confidence secret scan`") is accurate
at the controller head, and that Tasks 1–2 plus the B1 seam introduced **no new**
workspace-verifier failure.

## Not-yet-executed (unchanged authority)

`LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; real App-Sandbox
lifecycle/census feasibility = `NOT_OBSERVED`; Stage B = `NEEDS_WORK`;
Gate-0 maturity = `M3_SYNTHETIC_READY`; no gate promotion; no provider/cloud,
model, dependency, MPS/CUDA, protected-media or Issue #17 activity.

