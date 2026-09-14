# Gate-3 Selected-Candidate Implementation Ledger (Root Epoch 1)

**Run ID:** `run-20260914-gate3-selected-implementation-v1`
**Owner role:** DeepSeek Harness root — Gate-3 controller / scheduler / dependency-frontier manager / sole selected-candidate integrator / independent verifier of child handoffs.
**Plan:** `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`
**Contract:** `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`

## 1. Authority binding

| Item | Value |
| --- | --- |
| Controller branch | `controller/gate3/portfolio-v1` |
| Controller authority SHA at root activation | `9c444ae44c37f9940204c37510d25add0000e7a2` |
| Permanent controller worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` |
| Prior Gate-3 repair authority base | `50fa58344c77188cb240b77e49a7c974c6a5b2cc` |
| Final reconciliation SHA | `79b8b5262d0aeee26944e651832eac31c7457765` |
| Selected implementation base (Candidate A) | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` |
| Candidate B implementation SHA | `5a983d1487a879751b594fb59d53a317614d8092` |
| Selected branch | `experiment/gate3-selected-candidate-v1` |
| Selected integration worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected` |
| Child lane worktree root | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/<lane-id>` |
| Maturity at entry | `M1_CONTRACTED` |
| Maximum maturity under authorization | `M3_SYNTHETIC_READY` |
| Shared canonical-contract blob at selected base | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |

### Authority-verification notes

- Local controller branch was one commit behind origin at activation (`50fa583` vs `9c444ae`); it was advanced with a **fast-forward-only** merge. No reset, no clean, no force, no branch/worktree deletion.
- Pre-existing untracked controller state: `.agents/` (repository-local orchestrator skill tree). Preserved untouched.
- `experiment/gate3-selected-candidate-v1` did **not** exist locally or on `origin` before creation. It was created exactly from `b8af3378da7c9b84a07573f5c71ca03ae86f1087`.
- `experiment/gate3-builder-a-reuse-v1` is the remote branch that contains the selected base; no unexplained work is present on the new selected branch beyond the bootstrap commit recorded below.
- Canonical profile/resource-policy documents (`docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`, `resource-policy-v2.yaml`) live on `origin/main`, not in the selected-base tree. Children read them through the controller worktree or `origin/main`.

## 2. Capability preflight

| Capability | Observed state |
| --- | --- |
| Repository-local orchestrator skill | **PRESENT** — `.agents/skills/video-intel-orchestrator/SKILL.md` (read; preflight executed) |
| Orchestrator preflight script | **PRESENT** — `python3 .agents/skills/video-intel-orchestrator/scripts/preflight.py --json` → `ok: true` |
| Harness goal tools | **PRESENT** — `create_goal` succeeded (`goal-cc8e42ec-9ccf-46e8-98c8-429c23e91ddd`) |
| Harness separate-context subagents | **PRESENT** — `subagent` / `subagent_fork` available with background execution |
| Harness workflow fan-out | **PRESENT** — `workflow` tool available |
| Explicit child-close operation | `interrupt_agent` available; children are marked closed/completed-inactive after disposition |
| Persistent same-session goal rounds | **PRESENT** — `max_goal_rounds=40` |
| Codex Luna model policy | **NOT APPLICABLE** — `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` is Codex-specific authority; DeepSeek execution uses the Harness amendment/profile plus this execution package. |

## 3. Bootstrap

Portable execution-package files copied from controller authority `9c444ae4` onto the selected branch (documentation/bootstrap only — **not** evidence that any FR repair is complete):

- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`
- `docs/superpowers/specs/2026-09-14-gate3-selected-candidate-orchestration-design.md`
- `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`
- `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md`
- `src/gate3/AGENTS.md`
- `tests/gate3/AGENTS.md`
- `schemas/gate3/AGENTS.md`

## 4. Baseline (pre-repair)

Baseline was taken on the bootstrap commit `4db2790cc3a35c3da30adaedd92fe2964b510b6a`
(selected base `b8af3378` + bootstrap docs only; **no** production/test/schema file differs
from `b8af3378` at this commit).

Environment / tool identity:

- `python3` → `Python 3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]`
- platform → `Darwin Yusuf-MacBook-Pro.local 25.6.0 Darwin Kernel Version 25.6.0 ... arm64`
- worktree → `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected`
- suite artifacts → `/tmp/gate3-baseline-unittest.log`, `/tmp/gate3-baseline-runner.log`

## 5. Baseline results

| # | Command (as run) | Exit | Observed result |
| --- | --- | --- | --- |
| B1 | `python3 -m unittest discover -s tests/gate3 -p 'test_*.py' -v` | **1** | 38 loader errors, all `ModuleNotFoundError: No module named 'gate3'`. **Invocation artifact, not a code defect**: this worktree has no `src/` on `sys.path`. The repository's own runner sets `PYTHONPATH=src`, and the plan's documented command is only valid with that environment. |
| B2 | `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | **0** | `Ran 79 tests ... OK` |
| B3 | `bash scripts/run-gate3-suite.sh` | **0** | `modules_executed: 38`, `modules_expected: 38`, `failures: []`, wall clock ≈1.40 s, peak disk ≈0.029 MiB, max heavy children 1 (ceiling 1). |

**Inherited-failure disclosure:** no inherited Candidate-A assertion failure was observed.
The only baseline non-zero exit (B1) is an environment/path invocation artifact reproduced
identically by the repository's own runner (`B3` green). It is recorded here deliberately and
is **not** treated as a repair regression. Every repair lane runs the suite with `PYTHONPATH=src`.

Side effects of `B3`: the runner writes `docs/gate3/evidence/` and `docs/gate3/run-manifest.json`
inside the worktree. These are untracked suite outputs; they are **not** committed by the root and
are not source. (`.gitignore` covers `.gate3-artifacts/` but not `docs/gate3/`; the root keeps
`docs/gate3/` untracked deliberately.)

## 5b. Authorized non-repository authority snapshots

`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/` holds byte-exact
read-only snapshots of tree-external governing authority (final reconciliation at `79b8b526`,
DeepSeek Harness amendment + controller profile + resource policy at `origin/main`) so children and
any replacement root can read them without network or SHA reconstruction. Per the README in that
directory these are **non-authoritative copies**; the source ref/SHA wins on any disagreement.
This is run evidence under the authorization's explicit `docs/agent-runs/<run_id>/**` grant and
does not create a second canonical authority path.

## 5c. Root substrate findings and scheduling decisions (Epoch 1)

### Provenance facts independently verified by the root

| Fact | Evidence |
| --- | --- |
| `b8af3378` is the Candidate-A *implementation* materialization: it adds 82 files / 2341 lines under `src/gate3`, `tests/gate3`, `schemas/gate3` on top of `50fa583`. | `git diff --stat --diff-filter=A 50fa583 b8af3378 -- src tests schemas` |
| `experiment/gate3-builder-a-reuse-v1` remote head is `762d84f` ("docs(gate3-builder-a): freeze Candidate A"), a **documentation-only** freeze commit one step past `b8af3378`. | `git log --oneline b8af3378..origin/experiment/gate3-builder-a-reuse-v1` |
| The selected base is therefore **`b8af3378`**, exactly as the contract and `COORDINATOR_STATE.md` line 23 state. The root did **not** advance to `762d84f`. | — |
| Candidate B does **not** contain the A substrate. B's own contribution is a separately-namespaced implementation: `src/gate3_challenger_b/{runmanifest,measurement,receipt,ingress,discriminating}.py` (42/175/55/54/107 lines) plus `tests/gate3_challenger_b/**`, added on top of `50fa583`. B's branch parent is `8bd7039`. | `git diff --stat --diff-filter=A 50fa583 5a983d1` |
| Consequence: B contributions are **harvested as functions/primitives into A's files**, never merged as a branch and never admitted as a second canonical namespace (`src/gate3_challenger_b/**` must not appear on the selected branch). | contract §5 REJECT row 1 |
| Candidate A's test surface is thin: 38 modules, 449 test lines total, 79 tests. Several modules are 3–9 lines. The repair register therefore requires a **substantial new RED test surface**, not just edits to existing tests. | `wc -l tests/gate3/test_*.py` |
| Canonical shared-contract blob at the selected base is `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, matching `COORDINATOR_STATE.md`. | `git rev-parse b8af3378:docs/architecture/CANONICAL_CONTRACTS.md` |

### Root scheduling decisions (binding on all lanes)

**D1 — RED ownership rule to eliminate the largest collision class.** Multiple FRs would otherwise
contend for the same existing test modules (e.g. `test_refinement.py` for FR-01/02/03, `test_verify.py`
for FR-01/06, `test_evidence.py` for FR-01/06/14). Therefore every RED packet is authored in a **new,
FR-scoped test module** named `tests/gate3/test_fr<NN>_<slug>.py`. Concurrency safety comes from file
disjointness, not from sequential scheduling. The runner globs `tests/gate3/test_*.py`, so new modules
are picked up automatically by both the runner and `unittest discover`.

**D2 — Existing test modules are ROOT-RESERVED.** Pre-existing `tests/gate3/test_*.py` modules may be
touched only by the root controller during GREEN integration, and only for compatibility adjustments
that do not weaken an assertion. A lane that believes an existing test must change raises it to the
root instead of editing it.

**D3 — Promotion of RED to GREEN.** A RED module is integrated onto the selected branch only after the
root independently re-runs it on the integration SHA and observes the intended failure reason. A RED
module that already passes is rejected as RED evidence.

**D4 — `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` are forbidden paths** on the
selected branch. Their appearance is a Candidate-B widening violation and must fail integration.

**D5 — Shared production surfaces** (`evidence.py`, `verify.py`, `mapping.py`, `placement.py`, `qc.py`,
`receipt.py`, `plan.py`, `scripts/run-gate3-suite.sh`) follow the dependency order in contract §6.
Where two FRs must touch the same file, the second writer branches from the SHA that already contains
the first writer's integrated change and owns only its own functions. `scripts/run-gate3-suite.sh` and
`scripts/make-gate3-receipt.py` are ROOT-RESERVED-INTEGRATION artifacts.

**D6 — Suite invocation.** All Python suite commands run as
`cd <worktree> && PYTHONPATH=src python3 -m unittest ...`. A bare `python3 -m unittest discover`
without `PYTHONPATH=src` cannot import `gate3` and is not a valid signal.

## 6. FR status board

| FR | Severity | State | RED commit | Writer lane | Candidate SHA | Review | Integrated SHA |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FR-01 | BLOCKER | PLANNED | — | — | — | — | — |
| FR-02 | BLOCKER | PLANNED | — | — | — | — | — |
| FR-03 | MAJOR | PLANNED | — | — | — | — | — |
| FR-04 | BLOCKER | PLANNED | — | — | — | — | — |
| FR-05 | MAJOR | PLANNED | — | — | — | — | — |
| FR-06 | BLOCKER | PLANNED | — | — | — | — | — |
| FR-07 | BLOCKER | PLANNED | — | — | — | — | — |
| FR-08 | MAJOR | PLANNED | — | — | — | — | — |
| FR-09 | MAJOR | PLANNED | — | — | — | — | — |
| FR-10 | MAJOR | PLANNED | — | — | — | — | — |
| FR-11 | MAJOR | PLANNED | — | — | — | — | — |
| FR-12 | MAJOR | PLANNED | — | — | — | — | — |
| FR-13 | MAJOR | PLANNED | — | — | — | — | — |
| FR-14 | MAJOR | PLANNED | — | — | — | — | — |
| FR-15 | BLOCKER | PLANNED | — | — | — | — | — |

State vocabulary: `PLANNED`, `READY_RED`, `RED_PROVEN`, `READY_WRITE`, `ACTIVE_WRITE`, `READY_REVIEW`, `READY_INTEGRATE`, `BLOCKED`, `DONE`.

## 7. Lane register

| Lane ID | Kind | Base SHA | Head SHA | Memo | Disposition |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — |

## 8. Certification

_Pending._

## 9. Freeze / runtime handoff

_Pending._

## 10. NOT_OBSERVED / non-claims

- Runtime certification `RT-01`–`RT-04` **NOT_OBSERVED** — not run in Root Epoch 1; deferred to a fresh runtime epoch.
- Protected/archive media execution, real-media editing/export, production promotion, provider/cloud inference, model download/change: **NOT_OBSERVED** and not authorized.
- Gate-3 maturity is **not** promoted by this run.
