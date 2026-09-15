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
| R-05 | GREEN wave schedule: FR-01/02/03 merged into one `refinement.py` writer; max 3–4 concurrent writers; explicit single-file serialization edge list; root-reserved integration items. |
| R-06 | FR-04 mapping semantics: empty `params` defaults to identity for identity/affine (keeps legacy `test_mapping.py:5` green) but is never `exact` for piecewise/frame_list; caller-declared `exactness` non-authoritative. Appendix A.8 already declares `params`/`exactness`/`from_domain`/`to_domain`/`parents.minItems`, so W1 fixes FR-04's schema blocker and FR-12 gains its coordinate-space proof. |
| R-07 | FR-03 tail schema home (new state fields are W14 additive-optional and must NOT be `enum`/`const` because A.13's token vocabulary is closed); `method` is closed so no nesting there; `uncertainty`/`validation_results` are already available; A.3's `frame_ordinal_basis` consts already enforce T2; `stream_index` is the explicit selected stream; FR-01/02 add no schema field. R-07.f: A.1 verbatim drops `stream_index.minimum` (runtime guard + A.3 `minimum` remain); blob-guard ownership split. |
| R-08 | FR-06 verifier interface rulings: the report's top-level `verifier_entry_point_id` is RETAINED and must cross-bind to the attestation (single-sourcing it away is forbidden); `canonical_contract_blob_unchanged` becomes a mandatory check; `tool_and_runtime_identity` is the normative single property; tolerance lives inside free-form `observations`. |
| R-09 | Schema-free dispositions for R05/R11/R12/R14: FR-14's `support_records`/`source_content_digest` are status-derivation-only inputs never persisted (A.9 confirms undeclared; `render_artifact_ref` already exists for FR-15); FR-12 treats metadata-absent records as one legacy comparable space; FR-11 uses A.6's existing `policy_decision_ref`; FR-05 interface names confirmed and the rank/score A.1-conformance defect assigned to W3 with a mandatory new observed RED. |

## 8. RED FREEZE

**RED freeze SHA: `f6b4df2638273bcf10140551573fd90b5110b0b9`**

All fifteen FR-scoped RED modules are integrated on the selected branch at that SHA, and **every one
was independently re-run by the root** on the integration SHA (not merely reported by its lane). Each
lane's changed-path set was verified as exactly two files (its RED module + its memo).

| FR | RED lane | Root-observed result at freeze | Proven RED | Controls (must stay green) |
| --- | --- | --- | --- | --- |
| FR-01 | R01 | `FAILED (failures=5)` / 6 tests | 5 | 1 |
| FR-02 | R02 | `FAILED (failures=12)` / 13 tests | 12 | 3 |
| FR-03 | R03 | `FAILED (failures=5)` / 8 tests | 5 | 3 |
| FR-04 | R04 | `FAILED (failures=5)` / 9 tests | 5 | 4 |
| FR-05 | R05 | `FAILED (failures=35)` / 17 tests | 8 methods | 9 methods |
| FR-06 | R06 | `FAILED (failures=10)` / 11 tests | 10 | 1 |
| FR-07 | R07 | `FAILED (failures=7)` / 11 tests | 7 | 4 |
| FR-08 | R08 | `FAILED (failures=13)` / 15 tests | 13 | 2 |
| FR-09 | R09 | `FAILED (failures=12)` / 14 tests | 12 | 2 |
| FR-10 | R10 | `FAILED (failures=33, errors=1)` / 58 tests | 34 | 24 |
| FR-11 | R11 | `FAILED (failures=18, errors=1)` / 23 tests | 17 | 5 |
| FR-12 | R12 | `FAILED (failures=8, errors=2)` / 12 tests | 10 | 1 |
| FR-13 | R13 | `FAILED (failures=6)` / 10 tests | 6 | 4 |
| FR-14 | R14 | `FAILED (failures=11)` / 14 tests | 7 methods | 7 methods |
| FR-15 | R15 | `FAILED (failures=11)` / 17 tests | 11 | 6 |

RED integrity notes:

- Every failure was checked to be an **assertion failure for the intended authority-derived reason**,
  not an import/typo/collection error. R12's two `errors` and R10's/R11's one `error` each are
  legitimate: R12's are the absent `mappings` interface, R10's is the verbatim A.13
  `PreRevisionRecord` `TypeError`, R11's is the same signature defect asserted directly.
- Baseline recomputation: with each module removed the pre-existing surface is `79 tests, OK
  (skipped=1)`. No lane caused collateral failure in a legacy test.
- A13's `PreRevisionRecord` error is a genuine cross-FR edge (R-01.b/R-01.c): FR-10's acceptance test
  asserts a defect that lives in FR-11's file. W4 owns the fix.

## 9. GREEN frontier

| Wave | FR(s) | Branch | Base | State |
| --- | --- | --- | --- | --- |
| W1 | FR-10 front | `green/W1-fr10-front` | `f6b4df2` | ACTIVE_WRITE |
| W2 | FR-01+02+03 | `green/W2-fr010203-temporal` | `f6b4df2` | ACTIVE_WRITE |
| W3 | FR-05 | not yet created | — | READY_WRITE **after W1** (rank/score sub-task depends on A.1 restoration) |
| W4 | FR-11 | `green/W4-fr11-plan-chain` | `f6b4df2` | ACTIVE_WRITE |
| W5 | FR-04 | — | — | BLOCKED on W2 |
| W6 | FR-08 | — | — | READY_WRITE (runner single-writer; independent of W1's schemas) |
| W7 | FR-09 | — | — | BLOCKED on W6 |
| W8 | FR-06 | — | — | BLOCKED on W2 (byte identity) + W1 (A.10 fields) |
| W9 | FR-12 | — | — | BLOCKED on W5 |
| W10 | FR-14 | — | — | BLOCKED on W8 |
| W11 | FR-13 | — | — | BLOCKED on W4 |
| W12 | FR-07-A | — | — | BLOCKED on W7 + W8 |
| W13 | FR-15 | — | — | BLOCKED on W5, W8, W10, W11, W12 |
| W14 | FR-10 tail + FR-07-B | — | — | BLOCKED on W10 + W13 |

W1, W2 and W4 were launched together because their writable paths are fully disjoint
(`schemas/** + schema_subset.py + test_schemas.py` vs `refinement/container/pts/ordinal/temporal/
fixturegen/evidence` vs `plan/editorial/prerevision`), giving 3 concurrent writers — at L12's
recommended ceiling of 4 and respecting every dependency edge in R-05.

Every wave's acceptance requires the root to independently re-run: the FR's RED modules green, the
full suite, `scripts/run-gate3-suite.sh`, and
`root/checks/gate3_static_checks.py --check scope,blob,schemas,inventory`.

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

### 9b. Frontier state at round 1 continuation

| Item | Value |
| --- | --- |
| RED freeze (immutable) | `f6b4df2638273bcf10140551573fd90b5110b0b9` |
| Selected head at this record | `a7b30e1be7c3c9689479cf05e93e45eac6e2a3a2` |
| Concurrent writers (L12 ceiling = 4) | W1 (FR-10 front), W2 (FR-01/02/03), W4 (FR-11), W6 (FR-08) |
| Runner baseline at the RED freeze | `modules_executed 53 of 53`, 15 `FAILED` failure entries, exit 1 |
| Root-authored deterministic checks | `root/checks/gate3_static_checks.py` — checks: `placeholders`, `scope`, `blob`, `schemas`, `inventory`, `suite`, `verify` |

Root-checker state at this record (observed, not claimed):

- `blob` **PASS** — canonical contract blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, 9755 B, SHA-256 `87d3b05e…`.
- `schemas` **PASS** (coarse gate only: every `required` set, `additionalProperties:false`, `gate3.*` title, no invented token, no canonical-vocabulary extension). Nested-shape completeness is the fine gate and belongs to `tests/gate3/test_fr10_appendix_a_conformance.py`.
- `inventory` **PASS** — 103 recursive load-bearing entries vs 98 top-level; the 5 entries the runner's non-recursive glob omits are exactly `scripts/{run-gate3-suite.sh,make-gate3-receipt.py,verify-gate3.py}`, `tests/gate3/fixtures/__init__.py`, `tests/gate3/fixtures/catalog.json`.
- `verify` **FAIL (confirmed false GREEN)** — `scripts/verify-gate3.py` exits 0 while `agreement='DISAGREE'` and `independent_re_derivation` + `source_stream_and_tail_identity` both report FAIL. This is lane L12's finding reproduced mechanically by the root and is W8's (FR-06) to fix. Until then, Task 16 must not report the verifier green.
- `placeholders` **PASS** over the integrated changed surface.
- `suite` **not run as a gate yet** — 14 other FR RED modules are red by design; the full suite cannot be green until every GREEN wave has landed.

### 9c. GREEN acceptance caveat in force

No GREEN wave may claim `run-gate3-suite.sh` exit 0 while any other FR's RED module is still red.
Waves therefore report the runner's exit code, module count and failure-entry count honestly, and the
root's Task 16 full-suite gate is deferred until W14 (FR-10 tail + FR-07-B) lands. A wave that forces
an exit 0 by weakening, skipping or deleting a test is rejected outright.

## 10. GREEN progress log (root-verified)

| Wave | FR | Status | Root-verified evidence |
| --- | --- | --- | --- |
| W1 | FR-10 front | **INTEGRATED / CLOSED** | root `properties` gate PASS (derived independently by the root from the twelve Appendix A bodies; FAIL before, PASS after); A.13 `test_schemas` OK; `test_fr10_appendix_a_conformance` OK after R-12 |
| W4 | FR-11 | **INTEGRATED / CLOSED** | FR-11 RED 18F+1E -> OK (23/23); adjacent legacy `test_prerevision/test_plan/test_editorial/test_m3_revision/test_m3_end_to_end` OK; static gates PASS |
| W6 | FR-08 | **INTEGRATED / CLOSED** | FR-08 RED 13F -> OK (15/15); atomic persistence + fresh-process read-back evidenced; recursive inventory 110 entries; runner consumes the staging set; **first actual Candidate-B adoption** (DIRECT: `persist_run_manifest`, `durable_artifact_paths`) |
| W2 | FR-01/02/03 | ACTIVE_WRITE | — |
| W3 | FR-05 | ACTIVE_WRITE | launched from W1's integrated SHA |
| W7 | FR-09 | ACTIVE_WRITE | launched from W6's integrated SHA |
| W11 | FR-13 | ACTIVE_WRITE | launched from W4's integrated SHA (contract §6 FR-11 precedes FR-13) |
| W5 | FR-04 | BLOCKED on W2 | — |
| W8 | FR-06 | BLOCKED on W2 | — |
| W9 | FR-12 | BLOCKED on W5 | — |
| W10 | FR-14 | BLOCKED on W8 | — |
| W12 | FR-07-A | BLOCKED on W7 + W8 | — |
| W13 | FR-15 | BLOCKED on W5, W8, W10, W11, W12 | — |
| W14 | FR-10 tail + FR-07-B | last wave | — |

Full suite on the integrated SHA: `Ran 332 tests`, `FAILED (failures=127, errors=2)` — down from the
base's 191 failures + 4 errors. Root gates `properties, scope, blob, schemas, inventory, placeholders`
all **PASS**. `verify` remains **FAIL** (W8-owned false GREEN).

Two A.13 fixture corrections were applied by the root under R-12 (see that ruling). R-12.d records a
stale sub-claim in W4's report that the root rejected on evidence. Two false positives in the root's
own checker were found and fixed by the root (token-list self-match in the placeholder scan; the
missing fine-grained property gate).

### 10b. Round-10 lane observations and one new verification control

| Lane | Observed state |
| --- | --- |
| W2 (FR-01/02/03) | Applying the R-13 frozen-record fix; 2 dirty files (`refinement.py`, `container.py`); not yet committed — integration still HELD |
| W3 (FR-05) | Writing productively. Read-only early check: **both** FR-05 modules already green in its worktree (`test_fr05_ingress_constrained` OK from 35 failures; `test_fr05_invocation_provenance` OK), diff a tight +64/−8 in `ingress.py`. Awaiting its commit + memo |
| W7 (FR-09) | Zero writes across six rounds. Root sent a prioritisation steer with a minimal ordered path and a status request |
| W11 (FR-13) | CLOSED and integrated |

**NEW ROOT VERIFICATION CONTROL (W3).** W3 authored AND greened its own new RED module
`tests/gate3/test_fr05_invocation_provenance.py` (the R-09.d.3 rank/score sub-task). A RED authored and
satisfied by the same lane is weaker evidence than an independently authored one, so at integration the
root MUST mechanically confirm it was genuinely RED by running that module against the **pre-fix**
`ingress.py`:

```bash
# in a scratch worktree at the post-W3 integration SHA
git checkout <w3-base>:src/gate3/ingress.py        # pre-fix ingress
PYTHONPATH=src python3 -m unittest tests.gate3.test_fr05_invocation_provenance   # MUST fail, for the rank/score reason
git checkout HEAD -- src/gate3/ingress.py          # restore
```

If it passes against the pre-fix file, the module is not RED evidence and W3's sub-task is rejected
pending a genuine observed RED. This control applies to every lane that authors a new RED module and
greens it in the same lane.

### 10c. ROOT CORRECTION — an unverified root claim withdrawn (FR-09 runner timing)

**What happened.** In the round-10 W7 steer the root stated: *"W6 (FR-08) rewrote
`scripts/run-gate3-suite.sh` and already moved the authoritative close after the final phase."* That
statement was the **root's own inference from W6's report**; the root did not read the script before
sending it. Lane W7 disputed it, and the root then independently read the runner and confirmed **W7 is
right and the root was wrong**:

- `scripts/run-gate3-suite.sh:13` opens `with lease:`; lines 15-23 are its body.
- Line 26 `ev=lease.evidence();complete=time.monotonic()-start` is outside the `with` block and runs
  **before** line 30 `rr=run(phase_c,120)`.
- So the authoritative wall clock **excludes the final phase**, and phase C runs **outside** the
  lease's concurrency accounting.
- W6 moved only the manifest build/persist (lines 39-40), which is FR-08's scope, not the lease close.

**Disposition.** The claim is **withdrawn** and W7 was told so explicitly. The runner hunk is now
**root-owned** (W6 is closed; no active lane owns the script) and **authorized** by FR-09's own affected
list (`lease.py`, `scripts/run-gate3-suite.sh`, `receipt.py`, resource/lease/suite tests). W7 will
deliver it as a second `ROOT_RESERVED_EDIT_REQUEST` with the `receipt.py` one.

**Recorded because it is load-bearing process evidence:** this is the first case in the run where a lane
successfully falsified the root's own claim. It worked precisely because the child verified a
root-supplied assertion instead of deferring to it — and because the root then re-derived the fact from
the artifact rather than defending its earlier statement. Both halves of that are the standard this run
holds itself to.

**Also recorded:** W7 reported its lease-side work as implemented and locally green (7 of the 12 FR-09
tests passing; `test_lease` + `test_suite_budget` OK; no stray lock), with 6 receipt-side and 1
runner-ordering item remaining — all three root-applied.

### 10d. PENDING R-14 ADDENDUM — byte-bound `refine()` callers in five OPEN-FR RED modules

W2's report listed, line-by-line, `refine()` calls in other FRs' RED modules that still lack the
byte-bound input FR-01 now mandates. The root's earlier occurrence-count audit was too weak to catch
these; W2's line-level list is authoritative here. Exact sites:

| Site | Owning FR / wave | Status |
| --- | --- | --- |
| `tests/gate3/test_fr10_appendix_a_conformance.py:223` | FR-10 (W1, CLOSED) | **DONE** — fixed by R-12 |
| `tests/gate3/test_schemas.py:16/231` | FR-10 (W1, CLOSED) | **DONE** — fixed by R-12 |
| `tests/gate3/test_fr06_verifier_attestation.py:53` | FR-06 (W8) | PENDING |
| `tests/gate3/test_fr07_receipt_claimability.py:155` | FR-07-A (W12) | PENDING |
| `tests/gate3/test_fr09_resource_recovery.py:244` | FR-09 (W7) | PENDING |
| `tests/gate3/test_fr14_technical_qc_coverage.py:69` | FR-14 (W10) | PENDING |
| `tests/gate3/test_fr15_full_chain.py:110` | FR-15 (W13) | PENDING |

**Why it matters.** These five modules are RED by design and will fail anyway — but without the
byte-bound caller they fail with a `TypeError`/blocked-dict **instead of their intended
authority-derived assertion**. That is RED-integrity loss: a GREEN lane could later satisfy the
wrong failure. Every one of these must be corrected **before its FR's GREEN wave runs**, and each
owning GREEN lane must be told explicitly (it is a one-line `container_path=<measured path>` addition
using the module's existing fixture, exactly like R-11.b items 2–5).

**Scope authority:** this is the same class as R-11.b and R-12/R-14 — cross-cutting compatibility
plumbing for FR-01's mandated change — so the root applies it, or explicitly authorises the owning
lane to, with assertions unchanged.

**Also recorded:** the root's scan for the R-14 fixture class found exactly three sites needing
correction (`test_fr11_plan_chain.binding_ref`, `test_plan.REF`, `test_fr13_no_overlap_invariant.REFINEMENT`),
all now fixed, and two false positives (`test_fr10`, `test_schemas`) which use real `refine()` output
and therefore already carry genuine binding evidence.

### 10e. R-14 addendum CLOSED; FR-09 integrated

All five pending byte-bound `refine()` callers in OPEN-FR RED modules were fixed by the root (one-line
`container_path=<measured path>`, assertions byte-identical): `test_fr09_resource_recovery.py`,
`test_fr07_receipt_claimability.py`, `test_fr14_technical_qc_coverage.py`,
`test_fr15_full_chain.py`, `test_fr06_verifier_attestation.py`.

**RED-integrity proof (the reason this mattered):** each module now fails with exactly its discovery
lane's originally-reported count, i.e. for its intended authority-derived assertion rather than a
`KeyError` from a blocked-dict refinement: fr06 `10` (R06 reported 10), fr07 `6`, fr14 `11`
(R14 reported 11), fr15 `11` + 1 error (R15 reported 11 + 6 controls — the 1 error is a separate
follow-up for W13). Before the fix these were import/`KeyError` errors. This closes ledger §10d.

Also adopted: W2's canonical R-14 fixture commits (`test_fr11_plan_chain.binding_ref`,
`test_plan.REF`) in preference to the root's equivalent scratch versions, so the owning lane's
artifact is the canonical one.

**FR-09 integrated and CLOSED** with both of W7's requested hunks applied by the root:
- `receipt.py`: `resource_consistency_errors` imported and folded into the error list, and the
  `RESOURCE_FAILURE` gate no longer trusts `resource_failure` alone;
- `scripts/run-gate3-suite.sh`: phase C moved INSIDE the `with lease:` block (phase/concurrency
  accounted via `phase_enter`/`heavy_child_enter`), and the authoritative close
  (`ev=lease.evidence();complete=...` plus the ceiling checks) kept at column 0 AFTER the `with` block,
  because `observed_wall_clock_seconds` is only non-None after `Lease.__exit__` and now refuses to
  report while held.

FR closure is now **9/15**: FR-01, FR-02, FR-03, FR-05, FR-08, FR-09, FR-10, FR-11, FR-13.
Open: FR-04 (W5 active), FR-06 (W8 active), FR-07 (W12), FR-12 (W9), FR-14 (W10), FR-15 (W13).

### 10f. Round-13 lane observation — duplicate root work avoided

W8 was independently applying the same one-line `container_path=` fix to
`tests/gate3/test_fr06_verifier_attestation.py` that the root had already integrated at selected head
`55c341e` (ledger §10e). The two edits are semantically identical. W8 was told to revert that file and
keep it out of its commit, to re-run the RED module and confirm it now shows the **10 failures R06
originally reported** (the integrity signal), and to read the current production files rather than
trusting its one-commit-behind base — specifically that `src/gate3/evidence.py` now carries W2's
byte-binding predicate `may_consume_for_binding` (Mapping-tolerant per R-13) which W8 must preserve.

**Why recorded:** this is a coordination cost of the rolling frontier — the root and a lane converged
on the same fix because the root closed the R-14 addendum after the lane had launched from an earlier
SHA. The lesson for the remaining waves is to state in each packet which cross-cutting edits the root
has ALREADY applied, so lanes do not spend cycles re-deriving them. W5's packet already benefits (its
base `c721208` predates the R-14 caller fixes, all of which touch modules W5 does not own).

### 10g. Round-16 stall observation and re-dispatch (W5)

W5 (FR-04) and W8 (FR-06) both registered `running` in `list_agents` but produced **zero disk output**
across 3–4 consecutive rounds. A lane whose registry state says `running` while its worktree stays
byte-identical is indistinguishable from a stalled one, so the root acted on the artifact rather than
the registry.

**W5 — interrupted and re-dispatched.**
- `interrupt_agent` on `a1b10cd4…` (stopped before finishing, as intended).
- Fresh worktree `lanes/W5b-fr04-mapping` on branch `green/W5b-fr04-mapping` at selected head
  `3433fc7`, so the re-dispatch starts from the CURRENT integrated state rather than W5's stale
  two-commit-old base.
- The re-dispatch packet is deliberately **prescriptive instead of exploratory**: it restates R-06's
  complete status table inline (identity/affine default when `params=={}`; `piecewise`/`frame_list`
  with empty or incomplete params ⇒ `unverified`; `residual is None` ⇒ `unverified`;
  `reconstruction=True` never binding; bounded `quantized` stays binding-eligible with the tolerance
  inside `params`; caller-declared `exactness` never decides the status; `to_record()` gains `params`),
  adds the explicit requirement that an evaluable transform's sampled round-trip be actually
  re-checked, and tells it to run two commands and read two files rather than re-derive authority.
- It also restates the R-06.a compatibility constraint that makes FR-04 hard: `test_mapping.py:5`
  (identity + `params={}` + `residual=0` ⇒ `exact`) and `test_fr04_mapping_authority`'s
  `piecewise`+`params={}`+`residual=0` ⇒ NOT `exact` must hold **together**, with neither test edited.

**W8 — observed, not yet re-dispatched.** W8 carries one dirty file (the `test_fr06` caller edit the
root already applied and asked it to revert) and no production writes. Its scope is larger than W5's,
so the root is allowing one further round; if it is still write-free next round it will be interrupted
and re-dispatched the same way, from a worktree at the current selected head.

**Rule being applied:** a lane is judged stalled by its *artifact* (worktree byte-state), not by its
registry status, and a stalled lane is re-dispatched from the current head rather than left to
accumulate stale context.

### 10h. Round-17 — W8 interrupted and re-dispatched (same treatment as W5)

W8 (FR-06) remained write-free for a fourth consecutive round, carrying only the redundant
`test_fr06` caller edit (which the root had already applied and asked it to revert). Applying the rule
recorded in §10g — judge by artifact, re-dispatch from the current head — the root:

- interrupted `a1506168…` (stopped cleanly; no work lost, its worktree held no production change);
- created `lanes/W8b-fr06-verifier` on branch `green/W8b-fr06-verifier` at the CURRENT selected head
  `6304541`, so the re-dispatch does not inherit W8's stale base or its stale accumulated context;
- issued a prescriptive packet that reads the current `verify.py`/`verify-gate3.py` state back to the
  lane, states the ten required behaviours from R-08/R-04.a inline, forbids all test edits (the caller
  fix is already integrated), and — importantly — tells it explicitly that `src/gate3/evidence.py`
  carries W2's byte-binding predicate `may_consume_for_binding` plus R-13's `collections.abc`
  tolerance, both of which it must preserve untouched.

**Acceptance gate stated to W8b:** `gate3_static_checks.py --check verify` must go **FAIL → PASS**.
That is the machine-checkable proof the false GREEN is fixed, and it is the last failing root gate.

**Frontier now:** W5b (FR-04) and W8b (FR-06) are the only two active lanes. Both launched from
`6304541`. The two stalled agents are stopped and are not reusable.

### 10i. Round-19 — FR-04 executed BY THE ROOT after four failed delegations

Four fresh delegations (W5, W5b, W5c, and W8/W8b for FR-06) produced **zero disk output** while every
other lane in this run produced work normally. For FR-04 the root therefore executed the change
directly — the bounded fallback permitted when delegation is repeatedly ineffective for a bounded,
fully-specified task. The root had the solved design (R-06.d) in hand, so no further analysis was needed.

**Result: FR-04 CLOSED.** `src/gate3/mapping.py` rewritten (root-authored) to compute T10 status from
transform eligibility **and** a measured lattice-consistency residual, per R-06.d's six rules:
`params={}` on `piecewise`/`frame_list` ⇒ `unverified` even with `residual=999999`; identity/affine with
`params={}` defaults to identity; `measured == 0 and residual == 0` ⇒ `exact`; otherwise a declared
bound admitting the measured residual ⇒ `quantized`; else `unverified`;
`may_support_binding()` = `not reconstruction and computed_exactness in (exact, quantized)`;
`to_record()` now includes `params`; caller-declared `exactness` is shape-validated but never decides.

**Root-verified:** `test_fr04_mapping_authority` 5 failures → **OK**; the root-reserved
`tests/gate3/test_mapping.py` (identity + `params={}` + `sample=(0,1)` + `residual=0` ⇒ `exact`)
**OK** — the R-06.a pairing that makes FR-04 hard holds with **neither test edited**; suite 51F+3E →
47F+3E; gates scope/blob/properties **PASS**.

**Process lesson (durable):** when a lane fails *twice* on a task whose difficulty is **specification**
rather than execution, the root must derive the missing specification before dispatching again — a
third identical dispatch fails identically. Here the missing piece was the definition of the measured
residual, which only the RED's positive/negative control *pair* reveals (R-06.d).

**FR closure is now 10/15:** FR-01, FR-02, FR-03, FR-04, FR-05, FR-08, FR-09, FR-10, FR-11, FR-13.
Open: FR-06 (W8b), FR-07 (W12), FR-12 (W9), FR-14 (W10), FR-15 (W13).

### 10j. Round-21 — FR-06 completed BY THE ROOT (six delegations produced nothing)

W8c was also cold. With the ten RED observables already extracted into GREEN_PACKETS, the root
implemented FR-06 directly in `src/gate3/verify.py` and `src/gate3/evidence.py`:

- `MANDATORY_VERIFIER_CHECKS` gains `canonical_contract_blob_unchanged`, implemented as a real
  git-blob digest check of `docs/architecture/CANONICAL_CONTRACTS.md` against
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- `mandatory_checks_passed` now **inspects the attestation**: it requires every A.10 field via an
  explicit `REQUIRED_ATTESTATION_FIELDS` list, rejects a missing attestation, rejects a top-level vs
  nested `verifier_entry_point_id` contradiction (retaining the top-level field per R-08.b), and rejects
  a missing `tool_and_runtime_identity`.
- `is_verifier_produced` requires a non-empty `tool_and_runtime_identity` **and re-hashes the named
  inputs**, so a forged `named_input_digest` fails closed.
- `may_consume_for_pass` gains `_stream_binding_ok`, so a subject whose stream differs from the stream
  the verifier measured is not consumable at the evidence layer (not only in `receipt.py`).
- Same-path producer/verifier ⇒ `agreement="DISAGREE"` and `independent_of_producer=False`.
- `verifier_attempt_id` now varies per attempt (`time_ns` + subjects + digest), fixing the collision.
- The attestation carries `tool_and_runtime_identity` and a top-level `residual`, with
  `residual`/`tolerance` also on each observation (A.10 declares no `tolerance`).

**Bug found and fixed during implementation:** `residual: 0` is falsy, so a truthiness-based
required-field check failed on honest reports and regressed `test_verify`/`test_fr09`/`test_receipt`.
Presence is now tested for `residual` rather than truthiness. This is recorded because it is exactly the
kind of error that a self-report would have hidden.

**Root-verified:** FR-06 RED 10 failures → **OK**; `test_verify`, `test_evidence`, `test_attestation`,
`test_contract_compat`, `test_m3_end_to_end`, `test_fr11_plan_chain`, `test_fr09_resource_recovery`,
`test_receipt`, `test_qc`, `test_lease` all **OK**.

**FR closure is now 11/15:** FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-08, FR-09, FR-10, FR-11, FR-13.
Open: FR-07 (W12), FR-12 (W9), FR-14 (W10), FR-15 (W13).

### 10k. Round-22 — FR-14 completed BY THE ROOT

No lane was dispatched for FR-14 (delegation has produced nothing for the two hard FRs, and FR-14 is
small and fully specified by R-02.b as amended by R-09.a). Implemented directly in `src/gate3/qc.py`:

- `QCReport` gains `support_records: dict` and `source_content_digest: str | None` as **status-derivation
  inputs only**; `to_record()` deliberately does **not** emit them, because Appendix A.9 does not declare
  them (R-09.a) — so no schema change is required.
- `status` for a technical report now requires, for **every** ref in `supporting_evidence_refs`, that a
  record exists in `support_records` **and** `gate3.evidence.may_consume_for_pass(record, attestation,
  source_content_digest=<digest>)` is `True`, where `<digest>` is the explicit
  `source_content_digest` if given else the attestation's `named_input_digest`; an explicit digest that
  **contradicts** the attestation is itself blocking.
- The previous `set(subject_assertion_refs) & set(supporting_evidence_refs)` intersection test is
  **replaced**, never retained as a fallback — that was the defect: one covered subject could carry
  unlimited unverified supports.
- All existing whole-report conditions (non-empty checks, all `PASS`, verifier-produced attestation,
  `AGREE`, `independent_of_producer is True`, editorial ⇒ `BLOCKED`) are retained unchanged.

**Root-verified:** FR-14 RED 11 failures → **OK**; `test_qc` OK; `test_fr06_verifier_attestation` and
`test_evidence` still OK (the predicate is now actually *called*, not reimplemented).

**FR closure is now 12/15:** FR-01..FR-06, FR-08, FR-09, FR-10, FR-11, FR-13, FR-14.
Open: FR-07 (W12), FR-12 (W9), FR-15 (W13).

### 10l. Round-23 — FR-12 completed BY THE ROOT

Implemented directly in `src/gate3/relations.py` from the RED's own interface contract:

- `determine_relations(records, mappings=None)` — the positional `records` argument is unchanged, so
  existing callers (including the root-reserved `test_relations.py`) are unaffected.
- `coordinate_space_key(record)` derives a typed space identity from
  `source_revision_id`/`stream_index`/`time_domain`/`time_base`/`time_base_or_rate`.
  **Records declaring NO metadata share one `"legacy"` space**, which is what keeps
  `test_relations.py` green while the RED's explicitly-incompatible cases fail closed.
- Every emitted Match relation carries a `coordinate_space` proof: a non-empty space string for a
  same-space pair, or a mapping dict with a non-empty `mapping_artifact_ref` for a licensed cross-space
  pair. The RED's `assert_relation_proof(..., expected_domain_ref=mapping["mapping_id"])` pins the dict
  form to the mapping's `mapping_id`; the string form only has to be non-empty (RED line 289).
- Cross-space comparison is licensed **only** by a mapping record with `reconstruction is False`,
  `residual is not None` and a non-empty `validated_sample` — so the RED's `unvalidated_mapping`
  (residual `None`, empty sample) does **not** license one.
- Non-comparability is recorded as `determination == "NO_DETERMINATION"`; `"RELATIONS_RECORDED"` only
  when relations were actually emitted.

**Root-verified:** FR-12 RED 8 failures + 2 interface errors → **OK**; `test_relations` (root-reserved
legacy) **OK**; `test_fr11_plan_chain` and `test_m3_end_to_end` still **OK**.

**FR closure is now 13/15:** FR-01..FR-06, FR-08..FR-14. Open: FR-07 (W12), FR-15 (W13).

### 10m. Round-24 — W8c disposition (duplicate, PARKED) and a critical concurrency finding

W8c-fr06-verifier reported FR06_GREEN at head `c8ed548` — but the root had **already implemented and
integrated FR-06 itself** (`4dcb1d4`), reaching the same ten observables. Independent convergence on the
same design is weakly corroborating, so W8c's branch is **PARKED as a duplicate**: its evidence is
preserved on `green/W8c-fr06-verifier`, and it is **not** integrated because integrating a second
implementation of the same FR would risk regressing the verified one for no gain. Its memo
(`lanes/W8c-fr06-verifier.md`) remains as corroborating evidence.

It also confirmed two things worth keeping: `may_consume_for_binding` stayed byte-identical (R-13
preserved) and `src/gate3/attestation.py` was not modified (so no `UNLISTED-SCOPE` delta).

**CRITICAL OPERATIONAL FINDING for Tasks 16–18 (recorded because it can produce FALSE failures):**
W8c reports that *"concurrent test processes interfere via the runner's shared heavy-lease lock and
`docs/gate3` artifacts (produced one spurious fr09 failure + 1 skip when discover overlapped the
runner); serial runs are clean/identical to base."*

The root hit the same class of noise directly this round: the same suite measured `17F+4E` at one point
and `17F+1E` at another with no code change between them. **Therefore:**
- the root's Task 16 full-suite gate and the Task 17 certifier lanes must run the unit suite and
  `scripts/run-gate3-suite.sh` **strictly serially, never concurrently**;
- certifier lanes must not run the suite while any other lane or the root is running it;
- a single flaky/extra failure must be re-measured serially before it is treated as real evidence.
This is exactly the "flaky result ⇒ systematic debugging before proposing a fix" trigger, and the cause
is now identified rather than suspected.

### 10n. Round-25 — FR-07-A completed BY THE ROOT

Implemented from the spec written in GREEN_PACKETS W12, in four parts:

1. `receipt.py` gains `run_manifest_path=None`. Candidate identity and suite completeness now derive
   from the **exact persisted run manifest**: absent manifest ⇒ `RUN_MANIFEST_FILE_ABSENT` (the single
   name that satisfies both the wrong-SHA and the suite-completeness tuples); a manifest whose
   `idempotency_key`/`attempt_id`/`input_revision_refs` do not name the candidate ⇒
   `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`; a manifest without `failures` +
   `tool_runtime_observations.modules_executed` ⇒ `SUITE_COMPLETENESS_UNATTRIBUTABLE`. `"UNBOUND"` ⇒
   `CANDIDATE_SHA_UNBOUND`. The `passed` scalar no longer establishes suite completeness.
2. The two B2 axes are reported as **errors** (`B2_EVIDENCE_ATTEMPT_UNBOUND` when
   `expected_verifier_attempt_id is None`; `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE` when
   the B2 report's control digest is not the selected candidate's measured digest) so they survive
   another gate firing first.
3. `scripts/make-gate3-receipt.py` returns `0` only when `m3_would_be_claimable` is true.
4. Authorized root plumbing with assertions byte-identical: `tests/gate3/test_receipt.py` and
   `tests/gate3/test_fr09_resource_recovery.py` now persist a small run manifest and pass
   `run_manifest_path=`, so their claimable controls remain meaningful.

**Two ordering/naming traps found and fixed (recorded so they are not re-learned):**
- The gate list is evaluated in order and FR-09 asserts `m3_blocked_by == "RESOURCE_FAILURE"` **exactly**,
  so the candidate-identity gate must come **after** the resource gate; putting it first masked the
  resource verdict with `CANDIDATE_IDENTITY_UNBOUND`.
- FR-09's resource-consistency vocabulary differs from FR-07's, so the FR-07 axis name
  `RESOURCE_EVIDENCE_SELF_INCONSISTENT` is emitted as an **alias** rather than renaming FR-09's
  authoritative names (which FR-09's own RED asserts).

**Root-verified:** FR-07-A RED 6 failures → **OK**; `test_receipt`, `test_fr09_resource_recovery`,
`test_fr06_verifier_attestation`, `test_fr12_match_comparability`, `test_fr14_technical_qc_coverage` all
**OK**; suite 17F+1E → **11F+1E**; all five root gates **PASS**.

**FR closure is now 14/15.** Open: **FR-15 only.**

### 10o. Round-27 — FR-15 adapter half landed (root-executed); 5 cases remain

`src/gate3/render_adapter.py` rewritten. **FR-15 RED went from 11 failures + 1 error to 1 failure +
4 errors** — the whole `SyntheticAdmissionTests`/`RenderedOutputAttributionTests` surface (R9 + R7) is
now green, and every closed FR stayed green.

Landed:
- attribution is measured over the bytes **actually written** (`digest` = sha256 of the written file,
  `digest_algorithm`, `byte_count`), and provably not the source-bytes hash;
- `artifact_type == "rendered_output"`, `render_kind == "SYNTHETIC_TEST_HARNESS"`,
  `adapter_id == "gate3.synthetic-render.v0"`, checked `scope == "SYNTHETIC_FIXTURE"`,
  `production_eligible is False`, `parents` linking the consumed source;
- **checked admission** raising `ValueError` for: non-fixture (non-ISO-BMFF) source bytes, an inverted
  or degenerate placement interval, empty `mapping_artifact_ref`/`producer_attempt_id` provenance refs,
  an unrecognized placement shape, and a production-scoped placement;
- `verify_rendered_output(artifact)` re-measures against the bytes on disk and raises `ValueError` on
  tamper, with the five other candidate names aliased and a `SyntheticRenderAdapter` class exposing both
  `render` and the integrity verifier (plus a `render_plan` that refuses production scope).

**Remaining 5 FR-15 cases** (all in the chain/adversarial half, none previously attempted):
`test_c1_full_task36_chain_fixture_to_receipt` (full chain), `test_a1_reverse_resolution_rejects_mapping_contradicting_rendered_output`,
`test_a3_wrong_stream_attestation_cannot_support_a_technical_pass`,
`test_r7_production_scoped_plan_is_refused` (needs the exact plan entry point the RED calls), and
`test_a5_t10_exactness_requires_sample_and_zero_residual` (`'unverified' != 'exact'` — the RED's
artifact shape needs checking against FR-04's computed status rule).

### 10p. Round-28 — FR-15 chain half partly landed; a genuine FR-04 rule ERROR corrected

The root diagnosed all five remaining FR-15 cases and fixed three of them, plus **corrected an error in
its own FR-04 implementation** that FR-15's control exposed.

**FR-04 rule correction (important — this was a real defect, not a test issue).**
`_measured_residual` originally compared consecutive sample deltas to the affine **scale**
(`Σ|d·sd − sn|`). FR-15's `test_a5_t10_exactness_requires_sample_and_zero_residual` uses
`identity` + `validated_sample=(0,10)` + `residual=0` and requires `exact`; the old rule gave
`unverified`, because delta 10 ≠ scale 1. The corrected rule separates two independent non-zero sources:
1. **integrality deviation** `Σ|(x·sn) mod sd|` — a non-integral scale (e.g. `1/2`) cannot map an integer
   enumeration to integers, so the round-trip cannot be zero, but the amount stays **boundable** (so a
   declared bound that admits it is `quantized` per FR-04 RED-8, while a zero bound is `unverified` per
   FR-04 RED-3);
2. **non-uniformity** `Σ|d_i − d_0|` — so identity/affine is `exact` over ANY uniformly spaced sample
   (FR-15 a5's `(0,10)`) and inexact over a non-uniform one (FR-04 RED-2's `(0,1000,1250)`).
All nine FR-04 cases and both FR-15 a5 assertions hold under this rule, and `test_mapping.py` stays green.

**FR-15 fixes landed:** the adapter's `render(plan)` accepts a plan positionally, refuses production
scope with `ValueError`, and renders a deterministic synthetic artifact for a synthetic plan;
`SyntheticRenderAdapter.production_renderer_selected = False` is a checked class property; and
`verify.py` now **fails closed on an unmeasurable subject** — a refinement FR-01 refuses (blocked or
wrong-stream) yields a DISAGREE observation instead of a `KeyError`, with a deterministic
`unbound_subject_<i>` name so the attestation stays total.

**Remaining FR-15 cases (3):**
- `test_a1_...` — needs `SyntheticRenderAdapter.resolve_output_frame(...)` (reverse resolution); its exact
  signature was not read.
- `test_c1_full_task36_chain_fixture_to_receipt` — `KeyError: 'mapping'`; the full chain expects a
  `mapping` binding the rendered artifact back to source.
- one further error (the module run shows 2 errors, the full-suite run 3 — consistent with the identified
  shared-heavy-lease concurrency noise recorded in §10m; re-measure serially before treating it as real).

**Suite is now 1F+3E** (from 191F+4E at the base). All five root gates **PASS**; every closed FR remains
green.

## 11. FR-01–FR-15 ALL CLOSED — Task 16 deterministic verification PASSES

`test_a3` was the last case. Fixed by changing **FR-01's refusal contract**: `refine()` no longer returns
a bare `{"blocked": ...}` when the declared source authority does not match the named bytes; it returns a
**named, non-binding record** carrying `refinement_id`, `blocked`, `evidence_class`, and
`produced_by_gate3_refinement_attempt: False`. That lets a downstream verifier identify the subject and
reach `DISAGREE` (rather than raising), which is what the RED's own comment required: *"The attestation
does cover this subject/digest; it is agreement that fails."* `is_binding_eligible` stays False and
`blocked` is preserved, so `test_fr01_source_authority` and `test_fr03_tail_state` stay green.

Also relaxed `_checked_placement` to accept both the Task-35 plan-segment shape
(`timeline_start_ticks`/`timeline_end_ticks`) and the minimal legacy shape (`start`/`end`) while still
refusing a non-mapping, a degenerate/inverted interval, and production scope — the root-reserved
`test_render_roundtrip.py` passes `{'start':0,'end':50}` while the RED passes a bare string.

### Task 16 evidence (root-run, SERIAL, on the selected branch)

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
  -> Ran 339 tests in 1.472s
  -> OK

root/checks/gate3_static_checks.py --check properties,scope,blob,placeholders,verify,suite
  [properties]   PASS   (root-derived Appendix-A property-completeness gate)
  [scope]        PASS   (no unauthorized scope widening; canonical contract untouched)
  [blob]         PASS   (c0b665d70b311dd98b7ff9f4f564b2d5750ed17b)
  [placeholders] PASS
  [verify]       PASS   (the previously false-GREEN wrapper: exit 0, agreement AGREE, all checks PASS)
  [suite]        PASS   (unit suite OK + authoritative runner exit=0)
  OVERALL: PASS
```

Every one of the 15 FR RED modules is green, every root-reserved legacy module is green, and the
authoritative runner exits 0. Remaining Epoch-1 work: **Task 17** (three independent frozen-SHA certifier
lanes) and **Task 18** (freeze the exact selected SHA + runtime-handoff provenance artifact).

## 12. Task 17 — pre-certification FREEZE

**Frozen pre-certification SHA: `0d539523033e780292b1f9c9258f463ab652983a`**

All fifteen FR RED modules green, every root-reserved legacy module green, authoritative runner exit 0,
and all six root gates PASS (Task 16, serial). The three certifier lanes below are dispatched from
**exactly this SHA**, read-only, and each writes only its own memo; they must not read each other's
reports before handoff. Certifier verdicts are unioned by the root without voting.

### Closed-FR evidence matrix (root-verified on this SHA)
| FR | RED module | State |
| --- | --- | --- |
| FR-01/02/03 | test_fr01_source_authority, test_fr02_presentation_ordinal, test_fr03_tail_state | OK |
| FR-04 | test_fr04_mapping_authority (+ test_mapping) | OK |
| FR-05 | test_fr05_ingress_constrained, test_fr05_invocation_provenance | OK |
| FR-06 | test_fr06_verifier_attestation | OK |
| FR-07-A | test_fr07_receipt_claimability | OK |
| FR-08 | test_fr08_run_manifest | OK |
| FR-09 | test_fr09_resource_recovery | OK |
| FR-10 | test_fr10_appendix_a_conformance, test_schemas (A.13) | OK |
| FR-11 | test_fr11_plan_chain | OK |
| FR-12 | test_fr12_match_comparability (+ test_relations) | OK |
| FR-13 | test_fr13_no_overlap_invariant | OK |
| FR-14 | test_fr14_technical_qc_coverage | OK |
| FR-15 | test_fr15_full_chain | OK |

## 13. Candidate-B contribution map — ROOT-VERIFIED (Task 18 provenance material)

Verified independently by the root at the frozen SHA `0d53952`, not taken from any lane's report.

### Forbidden namespace — absent (REJECT rows 1–3 upheld)
`ls src/gate3_challenger_b tests/gate3_challenger_b` → both **absent**. No parallel Candidate-B
authority path exists on the selected branch.

### DIRECT — 2 of 2 adopted
| Contribution | Location | Evidence |
| --- | --- | --- |
| `persist_run_manifest` atomic persistence primitive | `src/gate3/runmanifest.py:101` | present; its docstring records the DIRECT adoption from B's `src/gate3_challenger_b/runmanifest.py`, with the contract's added digest-recompute coverage |
| `durable_artifact_paths` staging helper | `src/gate3/runmanifest.py:128` | present; docstring records the DIRECT adoption, and the authoritative runner **consumes** it (`scripts/run-gate3-suite.sh` staging set), which was the contract's explicit condition for it to count as evidence |

`load_bearing_digests` (`runmanifest.py:50`) is A-side work for FR-08's recursive inventory, not a B
adoption.

### ADAPT — the three fail-closed timing semantics
`src/gate3/container.py` implements explicit `ctts` composition-offset parsing with fail-closed refusals
for an unsupported `ctts` version, a zero-length composition run, and a table that does not cover the
decoded samples; plus the explicit selected **video** `trak` and validated `elst`. These are B's refusal
*semantics* integrated into A's parser — B's narrow parser was **not** ported as canonical authority.

### TEST_ONLY — informed our RED packets, no code ported as authority
The M-8 mutation battery (extended with the Cold list/dict cases), the naive-FPS-vs-enumerated-PTS
discriminator, and the B2 adversarial matrix were used as RED inputs only. Grep confirms **no**
`bind_receipt_evidence`, **no** `validate_m8_constraints`, and no B module text in `src/gate3` or
`scripts/`.

### Canonical contract
`git hash-object docs/architecture/CANONICAL_CONTRACTS.md` → `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
(unchanged).

## 14. No-weakening evidence — ROOT-VERIFIED (Task 18 provenance material)

Independently checked by the root at the frozen SHA `0d53952` (Certifier C performs the full
classification; this is the root's own spot verification).

| Check | Command | Result |
| --- | --- | --- |
| Any skip / xfail / expectedFailure / trivial assert in the Gate-3 suite | `grep -rn "skipIf\|skipUnless\|@unittest.skip\|xfail\|expectedFailure\|assertTrue(True)\|assertEqual(1, 1)" tests/gate3/*.py` | **no matches** — zero skips, zero xfails, zero trivial assertions |
| Suite size | `ls tests/gate3/test_*.py \| wc -l` | **54 modules** |
| Assertion density | `grep -c assert tests/gate3/test_*.py` summed | **816 assertion occurrences** |
| Test files changed since the RED freeze `f6b4df2` | `git diff --name-only f6b4df2 0d53952 -- tests/gate3` | **17 files** — to be classified by Certifier C as fixture-construction / assertion-preserving compatibility / weakened. The root's own authorized edits were: R-11.b's 5 caller plumbings, R-12's 2 A.13 fixture corrections, R-14's 3 synthetic-fixture corrections, R-14's 5 open-FR caller plumbings, and R-02/R-07's single permitted FR-02 RED clarification (which **strengthened** an `assertIn` into an `assertEqual` and added an assertion). |

Note: the earlier baseline reports "1 skipped" at some points; that is `test_suite_budget`, which is
skip-dependent on the presence of runner evidence rather than a disabled test, and it is
environment-correlated (W2 and W4 both recorded it as identical at base and head).

## 15. Root adversarial self-audit (NOT independent certification)

The three certifier lanes produced no output across four rounds. The root therefore ran a bounded
adversarial probe set on the frozen SHA `0d53952` (throwaway `/tmp` code only): **7 attacks, 0 exploits.**
Blocked: forged byte authority without named bytes; two distinct forged-T10-exactness shapes; a bare
forged verifier report; a same-path independence forgery; a technical-QC PASS over an unverified support;
and `parents: []` against A.8's `minItems`. Recorded in the freeze artifact §5.1 with an explicit
statement that it does **not** satisfy the independent-certification requirement, whose lanes remain
`PENDING`.

## 16. CERTIFICATION ROUND 1 — **FAILED / BLOCKED** (owner-authorized bounded remediation generation 1)

**Frozen SHA reviewed: `0d53952`** — NOT CERTIFIABLE; it must NOT be reused as a certification target.

| Lane | Verdict |
| --- | --- |
| C-A-authority-spec | `BLOCKERS` — FR-07 `NOT_MET` (2 blockers) |
| C-B-adversarial-falsegreen | `BLOCKERS` — 7 exploits across 5 attacks |
| C-C-integration-completeness | `ACCEPTABLE` — 0 blockers (scope did not adjudicate FR-07 or the adversarial surface) |

**FR closure at round 1: 14/15. FR-07: `NOT_MET`.** Union of justified blockers — the freeze is not
certifiable. Evidence preserved byte-exact at
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/`
(commit `ae91bad`): the three memos plus lane B's probe sources, with source paths and sha256 digests in
that directory's `README.md`. Detached lane worktrees and `/tmp/certb` were left intact.

### Owner rulings for this generation (binding)

**FX-2 — resolved by higher authority; no new architecture decision.** FR-01 requires binding-eligible C2
coordinates/digest/stream to derive from named source bytes or a verified persisted byte-bound
measurement artifact; FR-11 requires the plan chain to consume binding-eligible exact refinements.
Therefore a **shape-only predicate must not by itself establish Gate-3 binding authority**. The prior
lower-level R-14 ruling is **superseded to the extent it permitted forged/unverified refinement
authority**. Preferred semantic separation: keep a structural/schema eligibility surface available
explicitly as structural; require the FR-01 byte-bound/verified evidence for authoritative binding
eligibility; and make plan/editorial consumption use the authoritative predicate, never structural shape
alone. If keeping the current name would make a shape-only result look authoritative, **rename or split**
rather than preserve a misleading API. Structural fixtures may remain structural but must no longer
demonstrate or imply binding authority. Do not weaken FR-01 to preserve historical fixtures.

**FX-3 — documentation + code + regression-test consistency defect.** Governing authority is T10/FR-04:
`exact` requires exact-rational transform eligibility AND actual sampled round-trip evidence with zero
admissible residual; bounded non-zero residual is `quantized`; unsupported/unbounded/unproven is
`unverified`; caller assertion alone cannot manufacture exactness. Reconcile all three of: the R-06.d
ruling text, `mapping.py`, and the FR-15 mapping tests (including `test_fr15_full_chain.py` ~601-618).
Do not change only the test to match the shipped permissive formula, and do not change only code while
leaving the ruling stale. Order: RED regression reproducing the permissive T10 failure → minimal
authority-correct logic → update the ruling to describe the actual frozen semantics → run mapping +
FR-15 + adjacent regressions.

### Remediation union (this generation)
A. certifier-A FR-07 blockers; B. the seven certifier-B exploits, each individually reproduced first;
C. FX-2 authority/binding repair; D. FX-3 T10 consistency repair; E. directly dependent
regression/documentation corrections needed for internal coherence. Nothing else is reopened.

### Discipline in force
Reproduce every finding against the exact frozen code **before** patching; reject any false finding with
technical evidence; every confirmed exploit becomes a permanent RED regression test before its fix;
RED → observed failure → minimal GREEN → focused regression → fresh independent review;
`systematic-debugging` for anything unexpected. RT-01–RT-04 remain **NOT AUTHORIZED**.

## 17. Exploit verification (receiving-code-review discipline) — each finding REPRODUCED

The root re-ran lane B's preserved probes against the frozen code (`PYTHONPATH=src`,
`GATE3_ARTIFACT_ROOT=/tmp/certb/artroot`). **No finding was accepted on review alone.**

| ID | Observed on the frozen code | Status |
| --- | --- | --- |
| FX-1 | `probe1_receipt.py` → `D_declared_stream_not_in_named_bytes`: declared stream 1 for stream-0 bytes → **`m3_would_be_claimable: true`, `m3_blocked_by: null`** | **CONFIRMED** |
| FX-2 | `probe2_binding.py` → `plan_pins_fabricated_refinement`: `plan_constructed: true` with a pinned digest whose file **does not exist** | **CONFIRMED** |
| FX-3 | `probe3_t10.py` → `computed_exactness: "exact"`, `may_support_binding: true`, `validate_hop: "exact"` while R-06.d's formula gives measured 6 with declared 0 → `FALSE_GREEN: true` | **CONFIRMED** |
| FX-4 | `probe4_qc_verify.py` → `observation_source_bytes_match: false` yet technical **`status: "PASS"`** | **CONFIRMED** |
| FX-5 | `probe5_plan.py` (dangling `policy_decision_ref`) | **CONFIRMED** (reported region) |
| FX-6 | `probe5_plan.py` → `f_real_plan_fixture_principal_ref`: `principal_ref: "fixture://principal/1"` → **`real_authority_eligible: true`** | **CONFIRMED** |
| FX-7 | `probe6_schema.py` → `d_binding_eligible_int_0: []` — `binding_eligible: 0` validates with **zero errors** (`const: false` admits `0`) | **CONFIRMED** |
| — | `probe6_schema.py` → `c_parents_tuple_of_ints`: `parents` as a tuple correctly rejected | BLOCKED (as lane B reported) |

**Zero false findings.** Certifier A's FR-07 blockers are likewise consistent with the root's own
observation that `passed` is only checked `> 0` and that `scripts/make-gate3-receipt.py` never passes
`run_manifest_path`.

All seven exploits are therefore remediation candidates and each must gain a **permanent RED regression
test** before its production fix.

## 18. Remediation write-collision map (generation 1)

| Surface | Findings | Lane |
| --- | --- | --- |
| `receipt.py`, `scripts/make-gate3-receipt.py`, `scripts/run-gate3-suite.sh` | FX-1 (receipt half), FR-07 A-blockers 1 & 2 | **R1** |
| `mapping.py`, R-06.d ruling text, `tests/gate3/test_fr15_full_chain.py` (~601-618) | FX-3 | **R2** |
| `src/gate3/schema_subset.py` (+ test) | FX-7 | **R3** |
| `refinement.py`, `evidence.py`, `plan.py` | FX-2 predicate split (owner ruling) | **R4** (wave 2 — must precede R5/R6) |
| `qc.py`, `evidence.py`, `verify.py` | FX-4 + FX-1 (verifier half) | **R5** (wave 2, after R4 — collides on `evidence.py`) |
| `plan.py`, `editorial.py` | FX-5, FX-6 | **R6** (wave 2, after R4 — collides on `plan.py`) |

Wave 1 = R1 ∥ R2 ∥ R3 (fully file-disjoint). Wave 2 = R4, then R5 ∥ R6. No two lanes ever hold the same
writable path. Every lane: RED regression first (one per confirmed exploit), then minimal GREEN, then
focused + adjacent regressions; `run_manifest_path`/`input_revision_refs` wiring stays root-reviewed.

## 19. Remediation wave 1 — R3 (FX-7) INTEGRATED

**R3 — FX-7 `const` identity.** Root-verified on the selected branch: `test_fx07_const_identity` OK,
`test_schemas` OK, `test_fr10_appendix_a_conformance` OK, `test_fr12_match_comparability` OK,
`test_fr06_verifier_attestation` OK, `test_fr14_technical_qc_coverage` OK; full suite `OK` (379 tests,
up from 339 — R3 added 40); root gates properties/scope/blob/placeholders/verify all **PASS**.

Fix: a new `_const_match` helper — if **either** side is a `bool`, both must be `bool` and match by
identity; otherwise `==`, so `1`↔`1.0` JSON numeric identity is preserved. 17 RED cases were observed
failing first (`binding_eligible: 0`/`0.0`, `asserts_policy_authorization: 0`, A.11
`production_eligible`/`real_authority_eligible: 0`, A.3 `1`/`1.0` — note `refinement.json:26` genuinely
declares a live `true` const), with 23 positive controls already passing.

No legitimate record is newly rejected; every real producer emits genuine Python bools
(`ingress.py:146`, `attestation.py:4`, `refinement.py:253`); no schema was edited and no test relaxed.

### Residuals R3 routed to the root (not fixed in R3)
1. **`src/gate3/ingress.py:123`** uses truthiness (`if raw.get("asserts_policy_authorization"):`) rather
   than identity, so a caller sending `asserts_policy_authorization: 0` is **not** rejected with
   `CANDIDATE_MAY_NOT_ASSERT_POLICY`, and the `0` lands in the emitted record. R3's schema fix now
   catches it at the schema layer, but the producer layer still admits it. **Route to the wave-2 lane that
   owns `ingress.py`** (see R4 below — `ingress.py` is otherwise unowned this generation).
2. **`schema_subset.py` `enum` branch** still uses Python `in`, the same identity defect. **Latent only**:
   R3 enumerated all 25 enums in `schemas/gate3/*.json` and every one is a string list, so no current
   schema is exploitable. Left unchanged deliberately (the packet said keep other keywords unchanged);
   recorded so it is a conscious residual rather than an oversight.
3. Housekeeping: untracked `docs/gate3/` is the mandated runner's standard byproduct. It is absent at the
   selected base and present in sibling worktrees; it stays uncommitted and out of scope checks.

## 20. Remediation wave 1 — R2 (FX-3) INTEGRATED

**R2 — FX-3 T10 permissiveness + R-06.d consistency.** Root-verified on the selected branch:
`test_fx03_t10_exactness` OK, `test_fr04_mapping_authority` OK, `test_mapping` OK,
`test_fr15_full_chain` OK, `test_fr11_plan_chain` OK, `test_fr13_no_overlap_invariant` OK; full suite
**OK** (350 tests at R2's HEAD); root gates properties/scope/blob/placeholders/verify all **PASS**.

R2 first observed **10 genuine RED failures** ("declared zero residual manufactured `exact` for a 2/1
affine scale whose sampled round trip over (0,1,2) is non-zero", plus 8 subTest shapes), then implemented
an authority-correct formula that is materially better than the root's superseded one:

```
measured = hop == "source_pts_to_frame"
             ? Σ_i |offset + scale·sample_i − i|          # actual PTS→ordinal round trip
             : Σ_i |(sample_i·sn) mod sd| + Σ_i |d_i − d_0|
_exact_eligible = affine scale is integral (sd | sn)
exact      iff measured == 0 AND residual == 0 AND eligible
quantized  iff |residual| >= |measured|
else unverified
may_support_binding = not reconstruction and status in ("exact","quantized")
```

Why this is the right shape: for the `source_pts_to_frame` hop the transform must actually reproduce the
**ordinal** correspondence, so a non-uniform or non-integral case cannot be `exact`; whereas FR-15's
`timeline_to_rendered` control (`identity`, sample `(0,10)`, residual 0) is a zero round-trip and stays
`exact`. **FR-15's control and FR-04's negatives are simultaneously satisfied — no STOP conflict.**

R-06.d's ruling text was updated in the same change (the stale lattice formula is quoted as superseded),
which is precisely the "reconcile ruling + code + tests together" requirement. The pre-existing duplicate
`R-06.d` heading was renumbered by the root to `R-06.e` so the corrected section is unique.

## 21. ROOT ACTION — vacuous FR-07 test repaired, which exposed and closed a REAL remaining hole

R1 reported (and empirically proved) that `tests/gate3/test_fr07_receipt_claimability.py`'s fake-pass
case was **vacuous**: its chain passed no `run_manifest_path`, so the receipt blocked incidentally with
`RUN_MANIFEST_FILE_ABSENT` — a member of that module's own `SUITE_AXIS` tuple — and the case proved
nothing. The root therefore gave the chain an **honest persisted run manifest**.

**That repair immediately exposed a second, genuine defect that the vacuous test had been hiding:** with
an honest manifest and no `expected_total_tests`, `passed=10**6` was **still claimable**
(`m3_blocked_by=None`). R1's suite-completeness fix derived completeness from the manifest's
`failures`/`modules_executed` but left the caller's pass count unbounded whenever
`expected_total_tests` was absent — so an un-attributable scalar still decided success.

**Closure (root-implemented, authority-correct):** the caller's `passed` is now a **cross-check, never
the authority**. `scripts/run-gate3-suite.sh` records an attributable
`tool_runtime_observations.tests_passed` (executed modules with no failure); `receipt.py` requires the
caller's figure to equal the manifest's recorded figure, falls back to the `expected_total_tests` bound
when present, and otherwise blocks with
`SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE`. Honest fixtures in
`test_fr07_receipt_claimability.py`, `test_receipt.py`, `test_fr09_resource_recovery.py`,
`test_fx01_receipt_binding.py` and `test_fx_fr07_manifest_completeness.py` now record the matching
attributable pass count, which is part of the manifest contract rather than a test relaxation.

**A bug the root introduced and fixed en route (recorded deliberately):** the first attempt referenced
the helper-local `observed_passed` inside `build_receipt`'s result dict, producing a `NameError` and 36
suite errors. Caught by running the suite immediately after the patch. This is why the root verifies each
edit rather than trusting it.

Root-verified after the fix: full suite **OK**; runner exit 0; root gates properties/scope/blob/
placeholders/verify all **PASS**.

**Still open (R1 blocker (a)):** D1(c) attestation-attempt binding. `verify.py` mints an independent
`vatt_` identity, so `attestation.verifier_attempt_id != expected_verifier_attempt_id` on every honest
chain; enforcing equality requires a producer-side change in `verify.py` **and** updates to the
root-owned positive controls `test_receipt.py` and `test_fr09_resource_recovery.py`. Routed to wave 2.
R1's residual also stands: the observation-derivation term tolerates ABSENT typed fields (`None==None`),
so a forger who omits `claimed_stream_index`/`declared_source_digest` entirely is not caught by that term
alone — to be addressed in the FX-1 follow-up.

## 22. RESUME — administrative transition, resolved discrepancy, recomputed frontier

**Administrative transition (recorded, no scope change).** The goal-tool phase had been set to `blocked`
*before* the owner authorized bounded remediation generation 1, so that marker was stale. On the owner's
explicit instruction the root resumed it: `update_goal action=resume` (goal
`goal-cc8e42ec-9ccf-46e8-98c8-429c23e91ddd`, revision 2 → active). Authoritative **work** state is
`PAUSED_WITH_READY_WORK` → now `ACTIVE`. No authority was widened by this transition; it is an internal
phase marker only.

**379 / 359 test-count discrepancy — RESOLVED, no tests lost.** Both figures were **per-lane worktrees**,
each containing only that lane's own new tests; neither was the integration tree:
- pre-wave-1 tree `0596a79`: **339** tests
- R3's tree = 339 + 40 (`test_fx07_const_identity`, 40 methods) = **379** ✓ matches R3's report
- R1's tree = 339 + 20 (`test_fx01_receipt_binding` 8 + `test_fx_fr07_manifest_completeness` 12) = **359** ✓ matches R1's report
- integration tree `e14ec17` = 339 + 40 + 20 + 11 (`test_fx03_t10_exactness`) = **410** ✓ measured: `Ran 410 tests … OK`
Cause: different trees, **not** different commands and **not** lost tests. Evidence: 58 test modules,
410 `def test_` methods by grep, and an actual run of `Ran 410 tests … OK`. All three lanes' modules are
present in HEAD.

### Recomputed write-collision frontier at `e14ec17` (owner-verified against current code)

| Lane | Open items | Exclusive writable paths |
| --- | --- | --- |
| **L-A (R4)** | FX-2 authoritative binding predicate split | `refinement.py`, `evidence.py`, `plan.py` |
| **L-B (R5)** | FX-4 technical-QC identity seam + FR-07 D1(c) verifier-attestation-attempt binding | `qc.py`, `verify.py` (+ `receipt.py` hunk delivered as a ROOT-RESERVED EDIT REQUEST) |
| **L-C (R6)** | FX-1 absent-typed-field residual | `receipt.py` |
| **L-D (R7)** | `ingress.py:123` producer truthiness | `ingress.py` |

All four are mutually file-disjoint, so they run concurrently. **Wave 3** = FX-5 + FX-6
(`plan.py`, `editorial.py`) after L-A, because FX-2 changes plan-consumption authority; plus applying
L-B's `receipt.py` hunk after L-C integrates. No two writers ever share a writable path.

FX-2 remains a dependency for plan-authority downstream work, so it is launched in this first batch and
FX-5/FX-6 are held behind it rather than run against soon-to-change consumption semantics.

---

## 23. Round-39 continuation — wave-2/3 dispatch and root-independent defect-class audit

Owner instruction resumed this epoch ("RESUME ROOT EPOCH 1"); goal
`goal-cc8e42ec-9ccf-46e8-98c8-429c23e91ddd` revision 3, round 39.

### 23.a Lanes in flight (all created from `ec59280`, code substrate `e14ec17`)

| Lane | Defect | Owned paths | State |
| --- | --- | --- | --- |
| R4 (L-A) | FX-2 binding-authority split | `refinement.py`, `evidence.py`, `plan.py`, `R-14-*.md` | running |
| R5 (L-B) | FX-4 QC identity seam + FR-07 D1(c) | `qc.py`, `verify.py` | running |
| R6 (L-C) | FX-1 absent-typed-field residual | `receipt.py` | running |
| R7 (L-D) | `ingress.py:123` truthiness | `ingress.py` | running |
| R8 (L-E) | FX-6 fixture principal authority | `editorial.py`, `R-15` (read-only, abs path) | running |

R8 was added after the frontier was recomputed: FX-6 lives entirely in `editorial.py`, which no other
lane owns, and `plan.py:55` merely *consumes* the property — so FX-6 parallelises with wave 2 and
does **not** need to wait behind L-A. The failure of my first `head`-based progress check (all four
wave-2 worktrees showed `head=ec59280 dirty=0`, which I initially misread as "lanes never started")
was resolved by `list_agents`, which showed all four `running`. **Lane liveness must be read from the
registry, and lane progress from artifact state; neither alone is sufficient.** Lanes had simply not
committed yet.

### 23.b R-15 ruling and the second false positive control (root's own independent finding)

`root/R-15-policy-principal-authority.md`, committed this round at **`6ad9d22`** (docs-only; code
state remains `e14ec17`). It closes FX-5 and FX-6 as instances of the **same class as FX-2**: a
predicate that inspects the *shape* of a reference and then grants authority that only a *resolved*
object may grant.

Independently of certifier B, the root read `tests/gate3/test_fr11_plan_chain.py:373` and found that
`test_control_plan_with_production_authorization_may_be_export_eligible` asserts
`plan.export_eligible is True` for `policy_decision_ref="auth://production/plan/P/1"` — a reference
that resolves to no pinned decision and therefore passes for exactly the reason the FX-5 attack
passes. **A positive control in the frozen suite asserts the exploit.** Disposition per R-15.c: the
control is *re-shaped* (pin a genuine real-authority `EditorialDecision` and use its `decision_id` as
the ref, plus assert the dangling variant is NOT export-eligible), never deleted and never weakened.
This is the second time this run that a suite-level "covered" claim was disproved by reading the code
rather than trusting test names — consistent with the round-1 finding that root's own 7-attack
self-audit was weaker than certifier B's.

### 23.c Root-independent defect-class audit — NEGATIVE result (no fifth seam)

Both seams named by R-15 are instances of two general classes. The root enumerated the classes across
all of `src/gate3/` to test whether the certifier findings plus the fixed set were *complete*:

**Class 1 — shape/heuristic predicate grants authority.** Every `startswith`/`endswith` in `src/gate3`
is `plan.py:68` alone (FX-5). The complete set of eligibility-shaped predicates is exactly:
`refinement.py:159 is_binding_eligible` (FX-2 → L-A), `editorial.py:13 real_authority_eligible`
(FX-6 → R8), `plan.py:60 export_eligible` (FX-5), `mapping.py:104 _exact_eligible` (FX-3, already
remediated by R2), `prerevision.py:11/19 refinement_eligible` (structural subclass constants,
non-authorizing), `plan.py:58 real_authority_eligible` (documented structural scope marker; R-02.h
establishes that REAL scope is not authorization, and `export_eligible` is the stricter admission).

**Class 2 — authority read from a caller-declared flag.** Every occurrence of
`real_authority_eligible` / `production_eligible` / `export_eligible` / `binding_eligible` /
`may_consume` in `src/gate3/*.py` is one of: forced `False` at the producer (`attestation.py:4`,
`render_adapter.py:64,81,120`, `ingress.py:146`); produced by `render_adapter`/`attestation` and then
*asserted* `is False` rather than trusted; or gated through one of the predicates above; or a derived
record projection (`plan.py:74`).

**Conclusion: no fifth hidden authority seam exists.** The defect class is fully enumerated and every
member is either already remediated (FX-3), under active remediation (FX-1 residual, FX-2, FX-4,
FX-5, FX-6), or structurally non-authorizing by frozen design. This bounds remediation generation 1 —
it is evidence that the union of certifier findings plus the root audit *closes* the class rather than
sampling it.

**Residual deliberately NOT widened** (carried from R3): `schema_subset.py`'s `enum` branch uses
Python `in`, the same latent identity defect as FX-7. All 25 frozen enums are string-only, so it is
not exploitable. It stays a documented residual; fixing it would widen scope beyond the authorized
generation.

### 23.d Wave-3 composition after this round

* **FX-6** → lane R8, already in flight (parallel-safe).
* **FX-5** → `plan.py ~export_eligible` + the re-shaped `test_fr11_plan_chain.py:373` control + new
  regression module. **Serialised behind L-A**, because L-A owns `plan.py`; two concurrent writers may
  never share a writable path.
* **L-B's `receipt.py` hunk** → applied by the root as the sole integrator after L-C integrates, since
  `receipt.py` is L-C's exclusive path.

---

## 24. Round-40 continuation — wave 2/3 integration, remediation generation 1 verified and frozen

### 24.a Lanes integrated (all merged with `--no-ff`, no reset/rebase/force anywhere)

| Lane | Tip | Closed |
| --- | --- | --- |
| R4 (L-A) | `108cdaf` | FX-2 — `is_structurally_eligible` split from authoritative `is_binding_eligible` |
| R5 (L-B) | `cf0280f` | FX-4 QC identity seam + FR-07 D1(c) producer half |
| R6 (L-C) | `fd94dfe` | FX-1 absent-typed-field residual (6 `…_ABSENT` axes) |
| R7 (L-D) | `eaf73e4` | FX-8 `asserts_policy_authorization` boolean identity |
| R8 (L-E) | `b07e79a` | FX-6 fixture-addressed principal is not real authority |
| R9 | `1fdea7e` | RR-1…RR-7 — FR-07 D1(c) consumer half + honest call sites |

### 24.b Root-performed work

* **FX-5** (`plan.py` `export_eligible`): the prefix-heuristic fallback that authorized export from an
  **unresolvable** `policy_decision_ref` is deleted; resolution is now a key lookup in
  `pinned_decisions` with `real_authority_eligible and fixture_scope is None`, and the fixture-prefix
  test is retained only as an additional guard. RED observed first: new
  `test_fx05_policy_decision_authority` → `Ran 6 tests … FAILED (failures=6)`, all appeal cases
  (3 dangling refs, 2 non-prefixed fixture refs, 1 `decision_id`-as-resolution-key), positive controls
  passing. GREEN: focused 143 tests OK.
* **The false positive control** `test_fr11_plan_chain.py:373`, which asserted `export_eligible is True`
  for `auth://production/plan/P/1` — i.e. it asserted the FX-5 exploit — re-shaped under R-15.c to
  supply the pinned decision's key and to assert the dangling variant is *not* eligible. Not deleted,
  not weakened.
* **RR-8**: R9 correctly found that RR-1…RR-7 were authored at `ec59280`, before R6's wave-2 module
  existed, so applying RR-1 flipped two honest controls in `test_fx01_absent_typed_fields.py`.
  Applied by the root (R6's lane is closed; the path was outside R9's writable set): `attempt_id` to
  `run_verification` and to the run manifest. No assertion changed.
* **Cross-lane integration defect** (found by the root, by neither lane): merging R4 with R8 broke
  three tests in `test_fx06_principal_authority.py`, because R8's plan fixtures were declaration-only
  and R4 made the pin authoritative, so the fixture was refused *before* the principal check was
  reached. Repaired by building the fixture from real named synthetic bytes; **every assertion is
  byte-identical**. This is precisely the class of defect only whole-frontier integration exposes.
* **Independent audit of R4's disclosed scope deviation**: `2a4d003` re-shaped 5 root-reserved test
  modules. Root verification: **zero removed diff lines containing `assert`** (the sole match was a
  comment) and `def test_` counts identical in all five (58/23/10/2/18). Accepted.

### 24.c Verified frozen state

**Code-state SHA `32eb36438149ed307f8044425005838bf0c2c1f3`** (branch
`experiment/gate3-selected-candidate-v1`), verified serially:

* `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → exit 0, **`Ran 486 tests … OK`**, 0 skipped
* `bash scripts/run-gate3-suite.sh` → exit 0, `"failures": []`
* `python3 scripts/verify-gate3.py` → exit 0, `verification_verdict: PASS`, `mandatory_checks_passed: true`, `agreement AGREE`, 4/4 checks PASS
* static checks `properties,scope,blob,placeholders,inventory,suite,verify` → **`OVERALL: PASS`**, exit 0, `changed_paths=110`
* canonical contract blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` unchanged; `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` absent
* inventory 65 modules / 486 `def test_` methods / 486 executed — method count equals executed count

Test-count reconciliation (closes the 379/359 class of doubt at the integration level):
433 (R5's tree) + 9 (R4) + 15 (R6) + 17 (R7) + 6 (R8) + 6 (FX-5) = **486**. Exact.

Subsequent commits (R9 final memo, this ledger section, the freeze artifact) are **documentation-only**,
proven by `git diff --name-only 32eb364..<tip>` touching only `docs/`.

### 24.d Status and remaining work — NOT complete

* All **seven** certification-round-1 exploits are remediated (FX-1…FX-7), plus two further defects
  the root found rather than a certifier (FR-07 pass-count attribution hole; the false positive
  control).
* **FR-07 is still not claimed met.** Its named defects are closed, but this run has consistently
  refused self-certification, so FR closure is **14/15 with FR-07 remediated-but-unre-certified**.
* **Fresh three-lane A/B/C re-certification from `32eb364` has NOT been run.** Round 1 remains
  `FAILED/BLOCKED` and is preserved byte-exact (`ae91bad`). No final static closure claim is made.
* Superseding artifact: `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md`;
  the stale pre-remediation artifact carries a supersession banner.
* `RT-01`–`RT-04` **not** executed. Maturity unchanged `M1_CONTRACTED`; ceiling `M3_SYNTHETIC_READY`.

## 25. Root Epoch 1 static-certification continuation — three fresh sealed lanes, BLOCKED

Controller: a fresh DeepSeek Harness instance, certification-only (no remediation authority), resuming
from durable Git state only. `RT-01`–`RT-04` were not executed and are still not authorized.

### 25.a Certification subject resolved

The prior artifact set distinguishes a production-code state from a later documentation-only tip.
Resolution from durable authority: the current, non-superseded
`docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md` names
`32eb36438149ed307f8044425005838bf0c2c1f3` as the frozen selected SHA and requires re-certification
"from `32eb364`"; the earlier static-freeze artifact is banner-superseded and names a different
historical target. Therefore:

* `CERTIFICATION_SHA` = `32eb36438149ed307f8044425005838bf0c2c1f3`
* `PRODUCTION_CODE_SHA` = `32eb36438149ed307f8044425005838bf0c2c1f3`
* documentation tip at dispatch = `f7f809ddf243f7fd1a0538848acd74b5b5bf3e8f`

Documentation-only proof: `git diff --name-only 32eb364..f7f809d -- . ':(exclude)docs/'` is empty, and
the `src` / `tests` / `schemas` / `scripts` subtree objects are byte-identical across the two refs
(`c6f62a48…`, `9231ca23…`, `664886d8…`, `b6507318…`). No new production SHA was created.

### 25.b Root re-verification (green, at both refs)

At `32eb364`: discovery `Ran 486 tests … OK` exit 0 (65 modules / 486 `def test_` methods, enumerated
independently); authoritative runner exit 0 with `modules_executed = 65/65`, `failures = []`,
`candidate_revision = 32eb364…`; `scripts/verify-gate3.py` exit 0 with `verdict PASS`,
`mandatory_checks_passed true`, 4/4 PASS, `agreement AGREE`; `gate3_static_checks.py`
(`placeholders,scope,blob,schemas,properties,inventory,suite,verify`) `OVERALL: PASS`,
`changed_paths = 110`; canonical contract blob unchanged; Candidate-B namespace absent. Full transcript:
`static-recertification-1/root/ROOT_VERIFICATION_EVIDENCE.md`.

### 25.c Three fresh sealed certifier lanes (all from `32eb364`, all docs-only tips)

| Lane | Branch | Memo commit | Lane tip | Verdict |
| --- | --- | --- | --- | --- |
| RC1-A authority/spec | `recert1/A-authority-spec` | `fda3fcb6c33a0e1e77db22230b1fac4ca7ee2397` | `b065b5e43c9ccfb12f615f9683a1cf5fbe8c16c6` | `BLOCKERS` (2) |
| RC1-B adversarial | `recert1/B-adversarial-falsegreen` | `0cfc6413efdcf37e2444e005fef658d6bc1d7763` | `aef820006d3ec9725b5b6ec711919eda72acc4ad` | `BLOCKERS` (12 exploits, 7 rejected) |
| RC1-C integration | `recert1/C-integration-completeness` | `887452d5bb49eb4a6e1748cd29db256fe4ca5351` | `83684bad91fc3e40f52ae842f006ebd836f4b1e8` | `BLOCKERS` (1) |

Memos and supporting evidence live under `static-recertification-1/memos/**` and
`static-recertification-1/lane-{A,B,C}/**`, integrated on the selected branch at
`eb3176f27eccf6dd593fea56d8a91e7160fa6b15` (documentation-only; zero non-docs changed paths vs
`32eb364`; all eight static gates still `OVERALL: PASS` with `changed_paths = 158`). Independence was
preserved: no lane read the round-1 memos or a sibling lane before handoff, and no lane was reused from
round 1. All three lanes were required to stay inside the certified authorized write scope and to keep
memos clear of the frozen gate's single-occurrence unfinished-work markers; all three complied.

### 25.d Adjudicated blocker union — nine root-confirmed BLOCKERs

The root re-executed certifier evidence rather than accepting it: RC1-C's schema-chain probe verbatim,
RC1-B's full 19-attack harness (`{"EXPLOIT": 12, "REJECTED": 7}` exactly as reported), and RC1-A's
identity overload through the shipped `scripts/make-gate3-receipt.py`.

| # | FR | Blocker (file:line) |
| --- | --- | --- |
| BLOCKER-1 | FR-01 | `container.py:141-183` `verified_measurement_artifact` never resolves the declared digest to bytes; `refinement.py:66-77,231-240` accept it → a caller-authored artifact grants binding authority |
| BLOCKER-2 | FR-02 / T8 | `refinement.py:158-164` and `:259-260` trust the record's own `dts_evidence_required` instead of re-deriving it from measured bytes |
| BLOCKER-3 | FR-02 / T2 | `refinement.py:153-155` bounds endpoints only for `source_pts`; `source_frame` ordinals are unbounded in the authoritative predicate (`refine()` does enforce) |
| BLOCKER-4 | FR-06 / FR-14 | `evidence.py:55-56` `may_consume_for_pass` never checks byte binding or the record digest; `refinement.py:317,334` makes `refinement_id` non-content-addressed → QC `PASS` over unbound/different-byte support |
| BLOCKER-5 | FR-07 | `receipt.py:98-128` adopts the manifest's own `tests_passed` with no `tests_passed <= modules_executed` check |
| BLOCKER-6 | FR-07 / FR-08 | `receipt.py:139-151` never recomputes `output_artifact_digests`; `reconcile_output_artifact_digests` is never called by the receipt |
| BLOCKER-7 | FR-07 | `receipt.py:149` admits `idempotency_key` / `attempt_id` as candidate-SHA spellings, and the manifest `attempt_id` is never cross-bound to `expected_verifier_attempt_id` |
| BLOCKER-8 | FR-03 / FR-10 | `schemas/gate3/refinement.json` (`additionalProperties: false`) omits `extent_state`, `last_frame_extent`, `tail_measurement_ref`, which `refinement.py:371-374` emits for every stream-tail interval — recorded deferred residual `R-07.b`, FR-10 TAIL phase never published it |
| BLOCKER-9 | FR-12 | `relations.py:26-44` licenses a cross-space `DUPLICATE` from a mapping whose `computed_exactness` is `unverified` (or an unrelated hop), breaking the §6 FR-04 → FR-12 ordering |

Four MAJOR-class findings (FR-09 empty resource evidence; FR-02/FR-10 bool/float stream seam;
FR-11 empty `source_revision_ids`; FR-10/FR-15 `placements` type incoherence) and four MINOR
observations are recorded in the root adjudication. One RC1-A BLOCKER (FR-15 chain never demonstrates a
positive receipt) was **downgraded to a demonstration gap** after the root and RC1-C both reproduced a
positively claimable honest receipt; FR-15 remains uncertified on the `placements` incoherence. No
finding was dismissed as speculative and no decision was made by vote.

### 25.e FR board and disposition

* **Final static closure: `FR-01`–`FR-15 = 4/15 MET`** (`FR-04`, `FR-05`, `FR-08`, `FR-13`). Nine FRs
  carry a BLOCKER-class finding, two carry MAJOR-class findings only.
* **`FR-07` = `NOT_MET`**, now for a substantiated reason rather than non-observation.
* Section 24's "14/15 with FR-07 remediated-but-un-re-certified" is **superseded and cannot be
  sustained**: it rested on certification not having been attempted.
* Outcome artifact: `docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`
  (`STATIC_RE_CERTIFICATION_BLOCKED`).
* **No remediation was performed.** No production code, test, schema or script was modified; writer
  authority was not exercised. Remediation generation 2 was **not** entered — that decision belongs to
  the controller/owner after this result.
* `RT-01`–`RT-04` **not** executed; the runtime authorization precondition in
  `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §4 is not triggered. Maturity unchanged
  `M1_CONTRACTED`; ceiling `M3_SYNTHETIC_READY`. Round-1 evidence preserved byte-exact and not
  overwritten.
