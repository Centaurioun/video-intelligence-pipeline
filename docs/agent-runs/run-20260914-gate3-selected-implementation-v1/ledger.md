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

Discovery state after the Task-1 wave. `LIVE_GAP` means an authority-derived defect was independently
confirmed at the base SHA with an empirically observed pre-fix failure. No FR is `DONE`.

| FR | Severity | State | Confirming lane | Proven RED designs | Key confirmed defect (one line) |
| --- | --- | --- | --- | --- | --- |
| FR-01 | BLOCKER | RED_PROVEN | L01 | yes | `refine()` emits binding-eligible `MEASURED` records from caller table/digest/stream with no byte read on the non-tail path. |
| FR-02 | BLOCKER | RED_PROVEN | L01 | yes | `stts`-derived decode order is labelled presentation/RETENTION and verifier-`AGREE`d; `ctts` never parsed; duplicate PTS collapse; multi-track silently takes track 0; edit-list origin ignored. |
| FR-03 | MAJOR | RED_PROVEN | L01 | yes | `DERIVED_NOT_OBSERVED` tail becomes binding-eligible with no uncertainty/derivation/measurement-ref state. |
| FR-04 | BLOCKER | PLANNED (L02 pending) | — | — | Caller-declared `residual==0` manufactures `exact` (`mapping.py:21-24`). Root-observed. |
| FR-05 | MAJOR | PLANNED (L03 pending) | — | — | Stage-attempt idempotency identity absent from observation grouping (`ingress.py:24-26`). |
| FR-06 | BLOCKER | RED_PROVEN | L05 | yes | 10 of 12 acceptance rows open; independence is a module constant; `mandatory_checks_passed` never inspects the attestation; no contract-blob self-check. |
| FR-07 | BLOCKER | RED_PROVEN | L07 | yes | `build_receipt` has no manifest interface; `--candidate-sha UNBOUND --passed 1` is claimable. |
| FR-08 | MAJOR | RED_PROVEN | L06 | yes | Constant `attempt_id='sandbox-linux'`; top-level non-recursive digest glob; caller-forged digests accepted; non-atomic write; single staged artifact. |
| FR-09 | MAJOR | RED_PROVEN | L06 | yes | `receipt.py:38` trusts `resource_failure` only; phase C outside authoritative timing; lock has no owner/attempt; dead stale owner never recovers. |
| FR-10 | MAJOR | RED_PROVEN (root probe R-01) | root | yes | Base is GREEN on required-key sets but RED against normative Appendix A.13: `PreRevisionRecord` signature blocks A.13's representative-runtime test. |
| FR-11 | MAJOR | RED_PROVEN | L08 | yes | Shallow immutability (digest mutates after construction); link mismatches accepted; `export_eligible == (plan_scope=="REAL")` violates a frozen rule (ruling R-02.h). |
| FR-12 | MAJOR | RED_PROVEN | L08 | yes | Equal raw intervals from different revisions/streams/domains become `DUPLICATE`; relations carry no coordinate-space proof. |
| FR-13 | MAJOR | RED_PROVEN | L08 | yes | `check_no_overlap` is an optional helper; overlapping same-track placements yield a valid REAL plan. |
| FR-14 | MAJOR | RED_PROVEN | L09 | yes | 0 of 2 support items verified; `may_consume_for_pass` exists with zero callers; one verified + 50 unverified ⇒ `PASS`. |
| FR-15 | BLOCKER | RED_PROVEN | L10 | yes (2 unblocked) | Chain stops after plan (~5/10 stages); render digest hashes inputs not output bytes; no reverse resolver; no traceability. |

State vocabulary: `PLANNED`, `READY_RED`, `RED_PROVEN`, `READY_WRITE`, `ACTIVE_WRITE`, `READY_REVIEW`, `READY_INTEGRATE`, `BLOCKED`, `DONE`.

## 7. Lane register

| Lane ID | Kind | Base SHA | Head SHA | Memo | Disposition |
| --- | --- | --- | --- | --- | --- |
| L01-temporal-source-authority | DISCOVERY | `ce420803` | `6ca63362` | `lanes/L01-temporal-source-authority.md` | ACCEPTED (integrated) |
| L05-verifier-attestation | DISCOVERY | `ce420803` | `f5b80ea9` | `lanes/L05-verifier-attestation.md` | ACCEPTED (integrated) |
| L06-runmanifest-resource | DISCOVERY | `ce420803` | `b72e78b4` | `lanes/L06-runmanifest-resource.md` | ACCEPTED (integrated) |
| L07-receipt-claimability | DISCOVERY | `ce420803` | `9b7fbc48` | `lanes/L07-receipt-claimability.md` | ACCEPTED (integrated) |
| L08-editorial-plan-relations | DISCOVERY | `ce420803` | `62e75642` | `lanes/L08-editorial-plan-relations.md` | ACCEPTED (integrated) |
| L09-qc-verifier-coverage | DISCOVERY | `ce420803` | `c873fa4a` | `lanes/L09-qc-verifier-coverage.md` | ACCEPTED (integrated) |
| L10-render-e2e-chain | DISCOVERY | `ce420803` | `c9dcc0c3` | `lanes/L10-render-e2e-chain.md` | ACCEPTED (integrated) |
| L02-mapping-t10-authority | DISCOVERY | `ce420803` | — | — | RUNNING |
| L03-ingress-hardening | DISCOVERY | `ce420803` | — | — | RUNNING |
| L04-normative-schemas | DISCOVERY | `ce420803` | — | — | RUNNING |
| L11-candidate-b-extraction | DISCOVERY | `ce420803` | — | — | RUNNING |
| L12-collision-dag-verifier-mechanics | DISCOVERY | `ce420803` | — | — | RUNNING |

Every discovery lane above changed **exactly one file** (its own memo). The root verified each head
SHA and changed-path set independently before recording `ACCEPTED`; memo files were integrated onto
the selected branch by exact-blob checkout.

## 7b. Root rulings issued

| Ruling | Subject |
| --- | --- |
| R-01 | Normative Appendix A.13 probe on the base: 17/18 pass, 1 error (`PreRevisionRecord` signature). Required-key sets already exact (0 missing / 0 extra). |
| R-02.a | FR-08 ∥ FR-09 is **not** ownership-legal; `scripts/run-gate3-suite.sh` is single-writer. FR-06 ∥ FR-08 is legal. |
| R-02.b | FR-14 additive QC interface: `support_records` + `source_content_digest`; wire the existing `may_consume_for_pass`; no weakened predicate. |
| R-02.c | FR-01 owns its caller updates; legacy test modules stay root-reserved; FR-01→02→03 serial on `refinement.py`. |
| R-02.d | FR-10 is a **trailing** schema-sync FR; its RED is early, its GREEN is late. |
| R-02.e | Candidate-B harvest is function-level into A's files; `gate3_challenger_b/**` paths forbidden. |
| R-02.f | Per-FR schema-file ownership; deltas additive **optional** only (A.13 pins `required` exactly); no FR-10 global barrier. |
| R-02.g | FR-15: re-measure output bytes; no thirteenth schema; verifier subject model does **not** widen. |
| R-02.h | FR-11 `export_eligible` must not derive from `plan_scope` alone (frozen-rule violation). |
| R-03 | **Corrects R-02.d.** FR-10 is TWO-PHASE: FRONT restores the twelve frozen Appendix A.1–A.12 bodies verbatim (they already declare `residual`, `tool_and_runtime_identity`, `invocation_provenance.rank/score`), TAIL reconciles producer deltas. Removes the FR-06/FR-10 mutual block. |
| R-04 | Verification mechanics + §6 cycle breaks. `scripts/verify-gate3.py` is a confirmed false GREEN (exit 0 with 2/3 checks FAIL) — FR-06 fixes the wrapper, Task 16 parses the JSON. `verify-workspace.sh` cannot gate Gate-3 (asserts branch==main, forbids `src/gate3/**`) — Task 16 uses the offline subset plus a root-authored boundary check. Cycles {FR-07,FR-15} and {FR-10,FR-14} broken by phase-splitting FR-07 into A/B and FR-10 into front/tail. FR-05 Stage idempotency identity is a keyword-only parameter. `attestation.py`/`discriminating.py` declared in-scope with mandatory reporting. |

## 7c. Discovery wave disposition (COMPLETE)

All twelve Task-1 discovery lanes delivered **memo-only** changes and are **CLOSED /
completed-inactive** (they are not reusable for new work). Each was independently verified by the
root — exact head SHA, changed-path set (`git diff --name-status` = one memo file), and memo
structure — before `ACCEPTED` and integration as an exact blob.

| Lane | Memo commit | Memo lines | Verdict |
| --- | --- | --- | --- |
| L01-temporal-source-authority | `6ca63362` | 389 | FR-01/02/03 live gaps; 8/8 REDs proven failing |
| L02-mapping-t10-authority | `43a14bd8` | 296 | FR-04 live; 3 proven forgery REDs |
| L03-ingress-hardening | `b8e8d4c5` | 303 | FR-05 live; real REDs = `invocation_ref` guard + Stage idempotency; M-8 already closed |
| L04-normative-schemas | `9909ee73` | 442 | FR-10 live; 37 atomic discrepancies; 7/7 positives rejected, 21/21 negatives accepted |
| L05-verifier-attestation | `f5b80ea9` | 400 | FR-06 live; 2 of 12 acceptance rows closed; 9 RED designs |
| L06-runmanifest-resource | `b72e78b4` | 362 | FR-08 + FR-09 live; B DIRECT primitives extracted |
| L07-receipt-claimability | `9b7fbc48` | 375 | FR-07 live; `--candidate-sha UNBOUND --passed 1` claimable |
| L08-editorial-plan-relations | `62e75642` | 364 | FR-11/12/13 live; 17 failures/19 tests |
| L09-qc-verifier-coverage | `c873fa4a` | 375 | FR-14 live; 0 of 2 supports verified; `may_consume_for_pass` unwired |
| L10-render-e2e-chain | `c9dcc0c3` | 411 | FR-15 live; chain ~5/10 stages; 9 REDs, 2 unblocked |
| L11-candidate-b-extraction | `f8ab1618` | 1116 | 9 non-REJECT contributions extracted verbatim; 3 REJECT boundaries pinned |
| L12-collision-dag-verifier-mechanics | `0e1d0b77` | 551 | 63 paths (29 contended / 34 free); max 4 concurrent writers; 3 blocking mechanics defects |

Cross-wave corrections the root applied on the strength of later evidence (recorded because they
changed lane instructions mid-flight):

- L11's "list/dict enum cases are already deterministic" was **narrower** than L03's measurement.
  L03 proved `invocation_ref` has **no** type guard and raises `TypeError` for 14 non-string
  container forms. R05 was re-steered: the `invocation_ref` cases are RED, the enum-shaped cases are
  regression guards.
- L11's A2 warning (Candidate-B's blanket `edts` refusal would regress
  `test_container_timing.py::T.test_origin`) was pushed to R02 before it authored its RED.

## 7d. RED lane register

All RED lanes are file-disjoint by construction (ledger decision D1: one new
`tests/gate3/test_fr<NN>_<slug>.py` module per FR), so all fifteen run concurrently without write
contention. Base SHA for the whole RED wave: `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`.

| Lane | FR | Branch | RED module | State |
| --- | --- | --- | --- | --- |
| R01-fr01-source-authority | FR-01 | `red/R01-fr01-source-authority` | `test_fr01_source_authority.py` | ACTIVE_WRITE |
| R02-fr02-presentation-ordinal | FR-02 | `red/R02-fr02-presentation-ordinal` | `test_fr02_presentation_ordinal.py` | ACTIVE_WRITE (steered) |
| R03-fr03-tail-state | FR-03 | `red/R03-fr03-tail-state` | `test_fr03_tail_state.py` | ACTIVE_WRITE |
| R04-fr04-mapping-authority | FR-04 | `red/R04-fr04-mapping-authority` | `test_fr04_mapping_authority.py` | ACTIVE_WRITE |
| R05-fr05-ingress-constrained | FR-05 | `red/R05-fr05-ingress-constrained` | `test_fr05_ingress_constrained.py` | ACTIVE_WRITE (steered twice) |
| R06-fr06-verifier-attestation | FR-06 | `red/R06-fr06-verifier-attestation` | `test_fr06_verifier_attestation.py` | ACTIVE_WRITE |
| R07-fr07-receipt-claimability | FR-07-A | `red/R07-fr07-receipt-claimability` | `test_fr07_receipt_claimability.py` | ACTIVE_WRITE |
| R08-fr08-run-manifest | FR-08 | `red/R08-fr08-run-manifest` | `test_fr08_run_manifest.py` | ACTIVE_WRITE |
| R09-fr09-resource-recovery | FR-09 | `red/R09-fr09-resource-recovery` | `test_fr09_resource_recovery.py` | ACTIVE_WRITE |
| R10-fr10-schema-conformance | FR-10-front | `red/R10-fr10-schema-conformance` | `test_fr10_appendix_a_conformance.py` | ACTIVE_WRITE |
| R11-fr11-plan-chain | FR-11 | `red/R11-fr11-plan-chain` | `test_fr11_plan_chain.py` | ACTIVE_WRITE |
| R12-fr12-match-comparability | FR-12 | `red/R12-fr12-match-comparability` | `test_fr12_match_comparability.py` | ACTIVE_WRITE |
| R13-fr13-no-overlap | FR-13 | `red/R13-fr13-no-overlap` | `test_fr13_no_overlap_invariant.py` | ACTIVE_WRITE |
| R14-fr14-qc-coverage | FR-14 | `red/R14-fr14-qc-coverage` | `test_fr14_technical_qc_coverage.py` | ACTIVE_WRITE |
| R15-fr15-render-attribution | FR-15 | `red/R15-fr15-render-attribution` | `test_fr15_full_chain.py` | ACTIVE_WRITE |

RED is accepted only when the root independently re-runs the module on the integration SHA and
observes the intended failure reason. A module that already passes is not RED evidence.

## 8. Certification

_Pending._

## 9. Freeze / runtime handoff

_Pending._

## 10. NOT_OBSERVED / non-claims

- Runtime certification `RT-01`–`RT-04` **NOT_OBSERVED** — not run in Root Epoch 1; deferred to a fresh runtime epoch.
- Protected/archive media execution, real-media editing/export, production promotion, provider/cloud inference, model download/change: **NOT_OBSERVED** and not authorized.
- Gate-3 maturity is **not** promoted by this run.
