# Gate-0 Stage-B C² implementation-planning ledger

**Run:** `run-20260913-gate0-stage-b-c2-implementation-planning`
**Controller branch:** `controller/gate0/portfolio-v1`
**Input controller SHA (frozen planning base):** `aba910c3f89ab5c1dc4084fb1fc59379d7c47b33`
**Owner-approved revision-2 spec blob:** `c6105a758d7547609cb171b366a616005df704c6`
**Canonical `origin/main`:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Gate-0 execution / diagnostic base:** `865c55c30147eb5320a80b70344f6201f98332f8`
**Preserved Stage-B closeout:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`
**Canonical-contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**Maturity:** `M3_SYNTHETIC_READY`
**Durable Goal:** `goal-47a021df-4490-4ace-8a4d-f1af901ff020` (resumed, not recreated)

## Preflight (all verified before any write)

- Worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, branch
  `controller/gate0/portfolio-v1`; exactly one worktree on this branch — no competing Gate-0
  writer controller.
- `HEAD == aba910c3f89ab5c1dc4084fb1fc59379d7c47b33` at start, equal to
  `origin/controller/gate0/portfolio-v1`; `origin/main == b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`.
- Owner-approved spec blob `c6105a75…` matched; canonical-contract blob `c0b665d7…` identical at
  controller HEAD and `origin/main`.
- `865c55c3…` and `95ab12cd…` ancestry confirmed.
- Tracked diff empty; 0 stashes; only the pre-existing untracked `.agents/` tree present.
- No implementation delta: `git diff --stat aba910c..HEAD -- src scripts schemas tests
  requirements macos docs/gate0 docs/architecture docs/superpowers/specs` was empty at start.

## Owner authorization for this run

The owner approved C² Stage-B Specification Revision 2 at `aba910c` subject only to the
non-architectural §8.4 wording consistency correction, closing the C² specification-review gate.
This run was authorized to apply that correction, create the implementation plan, perform
planning-only inspection, and record truthful coordinator state. Implementation remains a
separate future owner approval.

## Step 1 — §8.4 consistency correction

Spec-only commit `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`; resulting spec blob
`b2d282dd12b032d39f3da1cba9b569e57cfa9738` (revision 3). The diff is 9 insertions / 3 deletions
confined to the status line, revision-history row 3, and §8.4. §8.4 now states that an (A)
observation may carry a factual observed stage of `RESOLVER_SUPPORT` or `TRANSPORT`, but only (A)
whose **satisfying** stage is `RESOLVER_SUPPORT` may satisfy C12; `TRANSPORT` is factual but
non-satisfying under S9 (yielding `NEEDS_WORK`). No other architecture semantics altered.
Pushed and verified: `local HEAD == origin/controller/gate0/portfolio-v1`.

## Planning-time read-only lanes

| Lane | Question | Child id | Result | Parent verified | Closure |
|---|---|---|---|---|---|
| A | Code / interface + test inventory map | `80929026-c1d2-42c9-b35d-70443cd0ea9f` | Complete symbol + test inventory; five-probe edit surface; exact pytest environment | YES — spot-checked symbol lines, test names, and pytest environment independently | terminated (settled) |
| B | OS-evidence instrument / attribution design review | `acb8c290-32f8-4e15-bb9c-54a85ac9e2cf` | Instrument interface; closed stage mapping; `deny(N)` is not errno; A3/A6 "exactly one operation" is not establishable from the OS surface and must become a fail-closed set condition | YES — module placement rationale and set-condition conclusion adopted | terminated (settled) |
| C | Test / negative-oracle coverage map | `bc1537e0-6a3b-42c2-8b34-043914eeaad1` | Full N1–N24 / U1–U16 / I1–I5 / R1–R5 / S1–S11 mapping with test nodes and commands; five recorded gaps | YES — test paths and the no-`conftest.py` finding independently re-checked | terminated (settled) |
| D | Target-safety validation workflow review | `7e5a2041-3af6-45f2-8e45-57ec3337288f` | Artifact format + pinned ruleset + offline checks C01–C08; recommends fail-closed target validation first; T9 not offline-provable | YES — recommendation adopted verbatim in Task 2 | terminated (settled) |

**Coordination finding.** The controller committed the §8.4 correction while the lanes were
running, so HEAD moved `aba910c` → `71fd8dc` mid-lane. Lanes A, B, and D detected this
independently and confirmed the delta is confined to the specification's §8.4/status/revision
history. All source, schema, verifier, script, and test files they inventoried are byte-identical
at both SHAs, so the inventories are valid for both; lane analyses were performed against the
**live revision-3 text (`b2d282d`)**, not the frozen revision-2 blob. This is recorded rather than
smoothed: a strict "all lanes on one frozen SHA" premise did not hold for this wave.

**Lane-derived corrections adopted into the plan.**

1. The OS-evidence instrument is a new focused module (`macos_stage_b_os_evidence.py`), not an
   addition to `macos_stage_b_network.py` (that module is imported into the signed child, and
   `_is_sandbox_denial` is MUST-NOT-CHANGE).
2. A3/A6 "exactly one candidate operation" is implemented as a fail-closed **set condition**
   (exactly one admissible resolver-support cluster and zero transport-class records), never as a
   per-operation ordinal the OS surface cannot provide.
3. The sandbox action token `deny(N)` is never mapped to an errno.
4. Task 2 is a bounded, fail-closed target-validation task; no target literal is frozen by
   assumption, and `C07_entitlement_inventory` is `NOT_OBSERVED` offline until the signed run.
5. The shared v2 test fixture lives in a new `tests/gate0/conftest.py`, because the repository has
   no `__init__.py` and no packaging metadata, so a helper module at `tests/gate0/` would not be
   importable from both `tests/gate0/unit/` and `tests/gate0/integration/`.

## Step 2 — Implementation plan

- Plan: `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md`
- Spec authority bound by the plan: commit `71fd8dc`, blob `b2d282dd…` (revision 3).
- 10 tasks, 55 checkbox steps, exact files, locked interfaces, exact pytest commands with the
  frozen interpreter, expected RED and GREEN observations, and per-task commit boundaries.
- Self-review: `PASS` — spec coverage, placeholder scan, type/interface consistency, and
  authority/scope all checked; two defects found and fixed inline (a wrong `tests/gate0/unity`
  path and the un-importable shared fixture module).

## Disclosed limitations carried into the plan

Executable only under separate future authorization: the live signed-app run (I1/I2), the
`C07` signed entitlement inventory, positive T9 target safety, the two instrument unknowns
(whether an isolated synthetic-hostname `getaddrinfo` emits exactly one resolver-support cluster;
whether the target macOS build exposes stable structured log fields), and R2/R4 (git-history
properties). Each is recorded with an explicit fail-closed consequence; none is a TODO.

## Plan revision 2 — owner review returned `APPROVE_WITH_REQUIRED_CHANGES`

The owner reviewed plan candidate `c9f66faa6fd02025ce90528d685cf4155b115d0b`
(blob `9968a92c172ae9dd280d7c4d4dbac3b4ea77c66f`) and returned
`APPROVE_WITH_REQUIRED_CHANGES` with eight required corrections. The C² architecture and the
corrected specification remain `OWNER_APPROVED` and were not reopened. Plan revision 2 applies
all eight:

| # | Correction | Applied as |
|---|---|---|
| A | No partial-v2 intermediate state | Task 1 removes the ambiguous `STAGE_B_SCHEMA_VERSION` alias entirely, keeps the v1 assembler explicitly on `_V1`, and implements the **complete** v2 structural validator before any v2 producer exists; Task 5 adds `assemble_stage_b_v2_receipt` as the only v2 producer. Tests assert incomplete-v2 rejection from the first v2-dispatch commit, v1-emission preservation, no field-presence upgrade, and no v2-labelled v1 envelope. |
| B | A0 must be real execution isolation | New `macos_stage_b_probe_entrypoint.py`; `subprocess.Popen` dedicated child with a real captured PID, marker-bounded lifetime, App-Sandbox inheritance evidence, documented linkage chain, companions excluded, and `EXECUTION_IDENTITY_NOT_DISTINCT` with no same-process fallback. Live inheritance remains a fail-closed limitation, not a weakening. |
| C | PASS fixtures must satisfy C13 and C15 | `tests/gate0/conftest.py` provides four fixture classes (COMPLETE_PASS_CANDIDATE, C15_NOT_OBSERVED, C13_NOT_OBSERVED, C12_STAGE_CASE) plus a `target_safety_artifact` factory, so stage tests always supply valid evidence for every earlier predicate and the fixed precedence is directly observable. |
| D | Derived fields must not reappear in generic producer rows | `V2_GENERIC_ROW_FIELDS` carries primitives only; `derive_row_boundary_outcome` moves the mapping to the verifier for all five rows; parametrized tests reject eight derived field names on both a generic and the hostname row. |
| E | Task 8 commit must include its source changes | §4.3 commit-closure table; Task 8 stages both modified source files explicitly and ends with a `git status` closure assertion. |
| F | Historical freeze must target named paths/refs | §4.4 replaces the whole-tree `git diff` with a seven-path blob manifest pinned at its own frozen ref plus eight ref-position assertions by exact SHA. |
| G | Final verification against the approved base | §4.5 derives `IMPLEMENTATION_BASE_SHA` from the plan document's own last-touching commit with a post-approval-edit guard; §4.2 pins `DENIAL_ERRNOS` + `_is_sandbox_denial` by AST digest `a32f8609…` instead of a whole-file or `git log | head` check. |
| H | Target-safety artifact semantics consistent | §4.6 defines TARGET_CANDIDATE_SELECTED vs TARGET_VALIDATED_FOR_C15; the artifact is renamed `*.target-safety-validation-attempt.json` with `artifact_role: VALIDATION_ATTEMPT`; `derive_target_safety_state` returns `VALIDATED` only when every required check is `PASS`. |

Additionally, the plan now states the two authorization frontiers explicitly (§0): Implementation
Phase A covers Tasks 1–8 with no live signed probe execution, and Task 9 is a separate
live-synthetic execution gate requiring its own explicit owner authorization. Task 10 is split into
10A (Phase-A closeout, may run before Task 9) and 10B (post-Task-9 Stage-B disposition).

Four internal-consistency gaps found by the re-run self-review were fixed inline: the fixture
receipt now carries the same `run_config_digest` as the target-safety artifact binding; the
entitlement object declares `inventory_complete` and `temporary_exceptions`; the C13 predicate
returns `NOT_OBSERVED` when the inventory is incomplete (with a dedicated test); and the observed
stage used by stage-fidelity tests comes from the caller-supplied capture mapping rather than any
receipt field.

## Terminal state

- C² architecture: `OWNER_APPROVED`
- C² corrected specification: `OWNER_APPROVED` (revision 3, blob `b2d282dd…`)
- Implementation plan: revision 2, `CREATED / AWAITING OWNER REVIEW`
- Implementation: `NOT AUTHORIZED` (not started; no Task 1 step executed)
- Task 9 live signed probe: `NOT AUTHORIZED` (separate owner gate)
- Stage B: `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no `CERTIFIED_CANDIDATE_SHA`
- Disposition: `GOAL_BLOCKED_AUTHORIZATION` — `STAGE_B_C2_IMPLEMENTATION_PLAN_REVISION_AWAITING_OWNER_APPROVAL`
