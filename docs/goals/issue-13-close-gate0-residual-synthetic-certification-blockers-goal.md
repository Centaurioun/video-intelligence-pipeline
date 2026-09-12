# Goal — Issue #13: Close Gate-0 Residual Synthetic Certification Blockers

**STATUS: PREPARED — DO NOT EXECUTE UNTIL THE USER EXPLICITLY ACTIVATES THIS GOAL.**

Use Luna Medium for delegated children. Follow repository model/reasoning policy exactly.

Work in:

`/Users/yusuf/Repos/video-intelligence-pipeline`

This Goal is a bounded continuation of the already-executed Gate-0 T00–T11 synthetic implementation. It closes only the three known residual synthetic-certification blockers and then performs fresh whole-branch certification.

It does **not** authorize Pilot 1, real archive/media execution, model downloads, provider/cloud calls, external product/runtime network egress, package/dependency changes, Gate 1–3 execution, source mutation, real-media editing/render/export, or production promotion.

---

## 0. Activation rule

This file is prepared execution material only.

Do not start implementation merely because this file exists.

Execution begins only when the user explicitly instructs Codex to execute this Goal or otherwise gives equivalent current authorization.

If no such activation instruction is present, stop without changing implementation state.

A GitHub tracker Issue #13 is not assumed to exist. If one exists at activation, link task evidence to it. If it does not exist, do not create or mutate tracker state unless the activation instruction explicitly permits that action. The Git-backed run ledger remains the durable execution evidence surface.

---

## 1. Exact approved plan set

The approved planning set is immutable for this execution unless the user explicitly revises it.

Approved planning commit:

`43b88062056a9f4df3d7b12103e7c37b34ac219c`

Read these exact artifacts from that commit, not a later floating planning-branch interpretation:

1. Base implementation plan:

`docs/superpowers/plans/2026-09-12-gate0-residual-synthetic-certification-closure.md`

Expected blob SHA:

`7db42f3cad4cf48c8ae957641e3769f556d95021`

2. Normative launcher evidence-binding amendment:

`docs/superpowers/plans/2026-09-12-gate0-residual-closure-amendment-1-launcher-evidence-binding.md`

Expected blob SHA:

`0e8db8d78aaaa05f1843753ee893a42032c7a921`

3. Supporting planning audit:

`docs/audits/2026-09-12-issue13-residual-closure-planning-audit.md`

The amendment narrowly overrides base-plan Section 4 and `R1A-ATTEST` wherever launcher argv/mount construction, normalization, digest derivation, validation, or same-command execution binding differs.

Do not silently substitute a later revision of those planning files.

---

## 2. Fresh repository orientation and synchronization

Before any code/test/schema change:

1. use `superpowers:using-superpowers` routing;
2. use `superpowers:using-git-worktrees` / repository isolation rules where applicable;
3. follow `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md` completely;
4. synchronize canonical local `main` with `origin/main` non-destructively;
5. record the exact fresh synchronized execution base SHA;
6. read, in order:
   - `AGENTS.md`
   - `docs/INDEX.md`
   - `docs/project/00_PROJECT_CHARTER.md`
   - `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
   - `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
   - `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
   - `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
   - `docs/implementation-spec-v1.1.md`
   - `docs/implementation-spec-v1.1.1-erratum.md`
   - `docs/plans/2026-09-12-gate0-implementation.md`
   - Issue #12 ledger / terminal recertification evidence identified by the current handoff
   - the exact approved plan set in Section 1 of this Goal.

The planning-time canonical anchor was:

`b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`

That SHA is orientation evidence, **not** a promise that execution must start there.

If fresh canonical `main` has advanced:

- compare the relevant R1/R2/R3 dependency-cone paths and governing specs against the planning anchor;
- if advancement is unrelated/documentation-only and does not invalidate the approved plan, bind the fresh synchronized SHA as execution base and continue;
- if it materially changes an approved residual contract, write ownership, or blocker assumption, stop before implementation and report:

`ISSUE13_PLAN_RECONCILIATION_REQUIRED`

Do not improvise a new architecture inside execution.

---

## 3. Environment and side-effect boundary

Reuse the existing repository-local Gate-0 environment exactly.

Expected locked environment from current handoff:

- Python 3.11.9;
- pytest 8.3.3;
- `requirements/gate0.lock` exact conformance;
- `.venv-gate0/` reused offline.

Forbidden:

- package installation;
- lockfile/dependency version changes;
- model downloads;
- provider/cloud calls;
- real archive/media reads for Gate execution;
- Google Drive materialization;
- Gate 1–3 work;
- Pilot 1;
- source mutation;
- destructive cleanup;
- force push/reset/clean/reflog pruning;
- weakening no-egress/security behavior because the host lacks Linux bwrap/Python paths.

Repository Git fetch/push required by the sync protocol is repository control-plane activity; it does not authorize product/runtime/provider egress.

Actual `/usr/bin/bwrap` + `/usr/bin/python3.11` host execution may remain `NOT_OBSERVED` when unavailable. Synthetic/static closure must not upgrade that fact.

---

## 4. Execution method / Superpowers routing

The approved design already exists; do not invoke architecture brainstorming as a substitute for executing it.

Use:

- `superpowers:subagent-driven-development` for focused coupled execution where appropriate;
- `superpowers:dispatching-parallel-agents` for genuinely independent lanes;
- `superpowers:test-driven-development` for every behavior change;
- `superpowers:systematic-debugging` for every unexpected failure before proposing/fixing a cause;
- `superpowers:requesting-code-review` before accepting candidate implementation;
- `superpowers:receiving-code-review` before applying non-trivial review findings;
- `superpowers:verification-before-completion` before every completion claim.

All delegated children:

- VERIFIED EFFECTIVE `gpt-5.6-luna` / reasoning `medium`;
- isolated branch/worktree lane;
- exact frozen base SHA;
- exact read scope;
- exact exclusive write set;
- durable lane memo;
- compact handoff;
- no direct write to canonical `main`;
- no nested child delegation unless separately authorized by repository rules.

The Issue #13 main execution agent is the sole canonical integrator.

---

## 5. Create durable Issue #13 run state before implementation

Use run id:

`run-20260912-issue13-residual`

Create the durable execution ledger at:

`docs/agent-runs/run-20260912-issue13-residual/ledger.md`

Before code, record at least:

- activation authority;
- fresh synchronized execution base SHA;
- exact approved planning commit `43b88062056a9f4df3d7b12103e7c37b34ac219c`;
- exact base-plan and Amendment-1 blob SHAs;
- current environment evidence;
- scope / forbidden side effects;
- dependency graph;
- exclusive write ownership;
- packet status;
- host process-boundary availability state;
- final closeout fields reserved separately for `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, and `REMOTE_DURABILITY`.

Execution controllers/lane children must **not** update global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of their own success claim. Independent post-run reconciliation owns that later.

---

## 6. Exact residual dependency graph

Execute exactly this topology:

```text
fresh synchronized main
        |
        v
P0-CONTRACT — serial shared residual-contract freeze
        |
        +--> CONTRACT_FREEZE_SHA
                 |
          +------+-------+
          |      |       |
          v      v       v
      R1A-ATTEST R2A-ORDER R3A-CLOSURE
          |          |          |
          |          |          +------------------+
          +-----+----+                             |
                |                                  |
                v                                  |
             I1-CLI                                |
                |                                  |
                +----------------+-----------------+
                                 |
                        deterministic integration
                             verification
                                 |
                         CERTIFICATION_BASE_SHA
                                 |
                     +-----------+-----------+
                     |           |           |
                   CERT-A      CERT-B      CERT-C
                     \           |           /
                      +----------+----------+
                                 |
                         union disposition
                                 |
                    PASS or one bounded
                    remediation generation
                                 |
                       fresh recertification
                                 |
                         COMPLETE / NEEDS_WORK
```

Pilot 1 remains blocked throughout.

---

## 7. P0-CONTRACT — serial prerequisite

Follow the approved base plan exactly.

P0 owns only:

- `schemas/gate0/run_manifest.json`;
- `schemas/gate0/runtime_and_failure_ledger.json`;
- `tests/gate0/unit/test_schemas.py`;
- its unique lane memo.

Required corrections are limited to the already-identified R1/R2/R3 dependency-cone contract defects:

- distinct top-level `run_status` including `REPORTED` vs stage-status namespace;
- executable closed `$defs.sandbox` with the exact attestation fields;
- field-complete required run-manifest residual surface;
- artifact-ID membership semantics for runtime/failure affected membership;
- closed `EGRESS_BLOCKED` evidence fields and zero-transmit/payload-null conditional.

Apply strict TDD.

Do not dispatch Wave 1 until P0 candidate is independently reviewed, integrated, verified, and the exact integrated SHA is recorded as:

`CONTRACT_FREEZE_SHA`

If P0 uncovers unrelated contract drift, use `systematic-debugging`; fix only if it is a direct R1/R2/R3 dependency already unambiguously governed by the approved spec/plan. Otherwise stop `NEEDS_WORK` rather than broadening scope.

---

## 8. Wave 1 — dispatch R1A / R2A / R3A concurrently

From the exact immutable `CONTRACT_FREEZE_SHA`, dispatch all three candidate lanes in the same wave because their approved write sets are disjoint.

Do not serialize them merely for convenience.

### 8.1 R1A-ATTEST

Use the base plan **plus Amendment 1**.

The approved config-bound policy-shape digests are exactly:

```text
argv_digest = 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
mount_policy_digest = 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

They are not free-floating runtime observations.

#### Required single-source evidence binding

R1 must ensure:

1. the actual final bwrap argv is materialized from real invocation inputs;
2. the ordered mount policy is derived from that same actual argv;
3. only these logical values are normalized:
   - `REPO_ROOT`
   - `INPUT_ROOT`
   - `OUTPUT_ROOT`
   - `RUN_DIR`
   - `RUN_ID`
   - `STAGE`
   - `ATTESTATION_JSON`;
4. normalized actual argv equals the approved `ARGV_TEMPLATE` exactly;
5. normalized actual mount sequence equals the approved `MOUNT_POLICY` exactly;
6. both digests are computed from those normalized actual representations through repository `digest_json()`;
7. both equal the config-bound expected digest values;
8. the resulting attestation carries those observed normalized digests;
9. the exact same final validated argv is passed to `/usr/bin/bwrap` at the exec boundary.

Do not allow an independent digest constant and a separately maintained shell bwrap command to drift apart.

The shell becomes only a thin fail-closed entrypoint; `gate0.launcher_attestation` owns materialization/normalization/validation/attestation and final exec handoff as specified by Amendment 1.

Use the approved two-pass attestation-value materialization only to resolve self-reference. The second/final actual argv validation is the execution evidence.

#### Mandatory R1 RED mutation evidence

Before GREEN, observe failing tests proving validation rejects at least:

- meaningful bwrap flag drift (`--unshare-net` removal/change);
- mount mode change;
- mount order change;
- meaningful environment binding drift, including `PYTHONPATH` shape;
- interpreter path/module/invocation change;
- CLI argument removal/rename/reorder/semantic shape change;
- config-bound expected digest mismatch;
- any attempt for the exec boundary to receive a separately reconstructed argv rather than the exact validated final argv.

A test that merely asserts the accepted constant exists does not satisfy this requirement.

Host-specific bwrap/Python version and binary digests remain separate observed fields and may remain `NOT_OBSERVED` on an ineligible host.

### 8.2 R2A-ORDER

Implement only the approved durable stage-order primitive:

`prepare -> inventory -> split -> label -> preflight -> extract -> embed -> rank -> evaluate -> report`

`repeat` remains legal only from a reported predecessor run under its existing frozen-input contract.

R2A owns its exact approved run-state/lifecycle paths and must not edit CLI during Wave 1.

### 8.3 R3A-CLOSURE

Replace structural-only foreign-key PASS with candidate-backed semantic closure exactly as approved.

Required closure includes the plan's typed artifact/dependency graph, membership digest, tombstone non-searchability, target-slot semantics, and process-boundary sentinel joins.

Do not claim static verifier evidence proves unavailable FFmpeg/model/real-host behavior.

---

## 9. Wave-1 review / disposition

When R1A/R2A/R3A hand off:

- independently inspect candidate commit + memo;
- run required focused commands;
- request fresh scoped review lanes;
- record explicit `INTEGRATED`, `REJECTED`, or `PARKED` disposition;
- never accept a child success message as evidence by itself.

R1 and R2 may become accepted while R3 review continues.

As soon as accepted R1A and R2A are integrated, `I1-CLI` becomes READY; it does not need to wait for unrelated R3 review.

---

## 10. I1-CLI — serialized R1/R2 convergence

I1 exclusively owns:

- `src/gate0/cli.py`;
- `tests/gate0/integration/test_cli_repeatability.py`;
- unique lane memo.

Follow base-plan requirements exactly:

- durable predecessor gate for all legal non-repeat stages;
- run/output/run-id identity checks;
- stable fail-closed prerequisite projection;
- preflight attestation ingress only after predecessor satisfaction;
- exact config-bound attestation verification;
- four synthetic child-sentinel rows;
- atomic binding into existing `run_manifest.json` + `runtime_and_failure_ledger.json` owners;
- rollback/restore on partial two-artifact publication failure;
- repeat REPORTED/frozen-input behavior preserved.

Do **not** use Issue #13 to wire all T02–T11 runtime stages into CLI. R2 closes order enforcement; it does not reopen wholesale stage orchestration.

---

## 11. Strict TDD and unexpected-failure rule

For every behavior-changing packet:

1. write a minimal failing test first;
2. run it and observe the expected RED failure;
3. verify RED is caused by missing/wrong behavior, not syntax/setup error;
4. implement only minimal GREEN behavior;
5. rerun focused tests to GREEN;
6. run required regression;
7. refactor only while staying green;
8. persist commands/results in lane memo.

If anything unexpected fails:

- stop patching;
- invoke `superpowers:systematic-debugging`;
- reproduce;
- trace root cause across component boundaries;
- compare working patterns;
- form one hypothesis;
- add/adjust the RED reproduction;
- only then fix.

Do not stack speculative fixes.

The Issue #12 historical `143 passed` suite is the regression floor for still-applicable behavior; Issue #13 will add tests, so the final count should be higher. Do not optimize for preserving an exact count at the expense of intentional approved contract corrections.

---

## 12. Deterministic integration verification boundary

After accepted R1A/R2A/R3A and I1 are integrated, run every focused command specified in the approved plan, then at minimum:

```bash
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q
```

and the approved full Gate-0 verifier including:

```text
--synthetic-only
--deny-network
--schemas
--foreign-keys
--artifact-count=13
--secrets
--redaction
--prohibited-artifacts
--no-provider
--repeatability
--repeat-comparison-closure
--manifest-closure
--candidate-root tests/gate0/fixtures/semantic-closure
```

Also require:

```bash
git diff --check
bash scripts/verify-workspace.sh
```

and the repository's current high-confidence/tracked secret audit, not a weaker substitute.

If all deterministic/static checks are green, freeze the exact current integrated content SHA as:

`CERTIFICATION_BASE_SHA`

No implementation/test/schema/config changes may occur between that freeze and initial whole-branch certification dispatch.

---

## 13. Fresh whole-branch certification

From the same exact `CERTIFICATION_BASE_SHA`, dispatch exactly three fresh review-only Luna Medium certifiers concurrently.

### CERT-A — spec / interface / ordered-stage / semantic closure

Verify all base-plan A-scope requirements plus Amendment 1 single execution-binding authority.

### CERT-B — determinism / TDD / launcher-attestation evidence

In addition to base-plan scope, independently prove from code/tests that:

- final actual argv is the object being validated;
- only the approved seven logical values are normalized;
- normalized final argv exactly equals `ARGV_TEMPLATE`;
- derived mount sequence exactly equals `MOUNT_POLICY`;
- both digests are computed from those final normalized actual representations;
- both equal config-bound values;
- attestation carries those values;
- the same validated final argv reaches exec;
- all required mutation tests fail closed;
- unavailable actual host boundary remains `NOT_OBSERVED`.

### CERT-C — policy / security / no-egress / source preservation

Use the exact base-plan scope. No expansion.

The main agent unions justified blockers once.

If all three PASS and deterministic checks remain green, proceed to closeout.

If blockers remain, use **at most one** bounded whole-branch remediation generation, followed by fresh deterministic verification and three fresh recertifiers.

No second remediation generation is authorized.

---

## 14. Exact stop conditions

Stop and preserve durable evidence instead of guessing if any of these occur:

- a required fix needs a new architecture decision;
- a direct R1/R2/R3 dependency is not governed unambiguously by the approved specs/plans;
- a new result artifact/owner is required;
- package/dependency change appears necessary;
- provider/cloud/network/model acquisition appears necessary;
- real archive/media is required;
- Gate 1–3 capability is required;
- source mutation would be required;
- shared write ownership cannot be resolved without changing the approved DAG;
- effective Luna Medium child model cannot be verified;
- a critical security/source-preservation condition cannot be proven;
- material blockers remain after the single permitted remediation/recertification generation.

Unexpected bugs that are clearly inside an approved residual dependency cone are debugged systematically; they do not automatically expand scope.

---

## 15. COMPLETE / NEEDS_WORK semantics

Final substantive disposition is exactly one of:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

or

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

### COMPLETE requires all of the following

- P0 accepted and frozen;
- R1/R2/R3 closed according to plan + Amendment 1;
- all applicable strict RED -> GREEN evidence persisted;
- focused and full synthetic regressions green;
- semantic verifier closure green;
- exact 13 result owners preserved;
- final three whole-branch certifiers PASS after any single permitted remediation generation;
- policy/security/no-egress/source-preservation checks PASS;
- unavailable real host runtime kept `NOT_OBSERVED` rather than promoted;
- final substantive candidate and closeout evidence are durable;
- canonical sync completes or the sync blocker is explicitly recorded separately.

### NEEDS_WORK

Any justified material blocker after the allowed bounded process returns NEEDS_WORK.

Do not call a partially closed R1/R2/R3 state COMPLETE because the legacy suite is green.

A COMPLETE result is synthetic implementation/certification only. It does not constitute Gate-0 real-corpus outcome evidence and does not authorize Pilot 1 by itself until independent reconciliation updates global state.

---

## 16. Closeout SHA and durability semantics

Do not collapse these fields:

### `CERTIFIED_CANDIDATE_SHA`

Exact content SHA on which final substantive deterministic checks and successful whole-branch certification were performed.

### `CLOSEOUT_HEAD_SHA`

Later branch/main head after task-local ledger/receipt/documentation bookkeeping, if any.

A documentation-only closeout commit may inherit prior substantive certification only after an independent diff check proves no behavior/code/test/schema/config change relative to `CERTIFIED_CANDIDATE_SHA`.

### `REMOTE_DURABILITY`

External observation after safe non-force push + fetch/compare.

Record exact remote ref/SHA equality or an explicit blocker. A commit cannot self-attest its own final remote durability from inside itself.

Before final response follow `MAIN_AGENT_SYNC_PROTOCOL.md`, including fresh fetch, verifier/secret/task checks, safe non-force push, post-push fetch/compare, and pushed-state verification where applicable.

Final repository sync state is exactly one of:

`SYNCED`

or

`SYNC_BLOCKED_<reason>`

---

## 17. Global project-state ownership after terminal result

Do not have the execution controller update global:

`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`

as part of its own success claim.

The execution run owns:

- code/tests/schemas within approved scope;
- task ledger;
- lane memos;
- candidate/review/certification evidence;
- `docs/gate0/implementation-receipt.md` when required by the plan;
- candidate/closeout/durability SHAs.

After the terminal response, a separate independent ChatGPT/reconciliation agent must verify repository evidence and update the global handoff according to:

`docs/project/STATE_MAINTENANCE_PROTOCOL.md`

Pilot 1 remains blocked until that independent reconciliation verifies a fresh synthetic COMPLETE result.

---

## 18. Final response contract

Return a compact terminal report containing:

- exact execution base SHA;
- `CONTRACT_FREEZE_SHA`;
- R1/R2/R3/I1 candidate/disposition summary;
- actual child count and lane roles;
- RED/GREEN evidence summary;
- focused/full test results;
- verifier result;
- three-certifier verdicts and any bounded remediation generation;
- host process-boundary state (`MEASURED` only if actually observed; otherwise `NOT_OBSERVED`);
- forbidden-side-effect/security/source-preservation result;
- `CERTIFIED_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA` if different;
- `REMOTE_DURABILITY` observation;
- remaining blockers/unknowns;
- exactly one substantive verdict:
  - `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`
  - `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`
- exactly one sync verdict:
  - `SYNCED`
  - `SYNC_BLOCKED_<reason>`

Do not claim Gate-0 real-world retrieval success, real host sandbox behavior, Pilot-1 readiness, later-Gate readiness, or production readiness unless separately and actually observed/authorized.

---

## Governing principle

Close the three known synthetic conformance blockers with the smallest dependency-cone changes that make the existing approved contracts executable and falsifiable.

For launcher evidence specifically, **the thing attested must be the thing executed**: normalize the actual final launcher policy, validate it against the approved template, derive the config-bound digest from that normalized actual policy, bind it into evidence, and pass that same final argv to bwrap.

Do not manufacture broader work to fill agent slots. Do not weaken evidence because the host is ineligible. Do not start Pilot 1 in this Goal.
