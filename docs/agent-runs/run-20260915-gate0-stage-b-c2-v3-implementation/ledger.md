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

## Task ledger

| Task | State | Base SHA | Candidate SHA | Notes |
|---|---|---|---|---|
| 1 v3 vocabulary/schema/scaffolding | IN_PROGRESS | `7de380f5` | — | |
| 2 v3 receipt validator | PLANNED | — | — | depends on 1 |
| 3 Swift Mode A + census ingest | PLANNED | — | — | path-disjoint from 1/2 |
| 4 execution/verifier source identity | PLANNED | — | — | path-disjoint from 1/2 |
| 5 worker v3 lazy Stage-A isolation | PLANNED | — | — | depends on 1,2 |
| 6 certification dispatcher | PLANNED | — | — | depends on 1 |
| 7–14 v3 predicates (single writer) | PLANNED | — | — | depends on 5 |
| 15 v3 verdict + terminal sweep | PLANNED | — | — | depends on 7–14 |
| 16 assembler/controller/target-safety/run-evidence | PLANNED | — | — | depends on 15 |
| 17 v3 repeatability | PLANNED | — | — | depends on 16 |
| 18 falsifier sensitivity suite (25/39) | PLANNED | — | — | depends on 15 |
| 19 legacy freeze | PLANNED | — | — | depends on 18 |
| 20 pre-live freeze/build/evidence/certify | PLANNED | — | — | depends on 19; STOP at live boundary |
