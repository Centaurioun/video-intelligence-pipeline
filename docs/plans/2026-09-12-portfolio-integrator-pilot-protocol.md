# Portfolio Integrator Protocol — Two-Controller Pilot

**Status:** planning-only process design.  
**Branch:** `planning/superpowers-orchestration-v2`

Purpose: integrate and certify two independently produced controller milestones without allowing controllers to race on canonical `main`.

Pilot 1 uses **deferred integration**: controllers finish bounded milestones first; the Portfolio Integrator runs afterward.

---

## 1. Preconditions

Portfolio integration begins only when:

- post-Issue-12 freeze/backup is verified;
- two-controller pilot authorization exists;
- both controller branches are remote-durable;
- both controllers have terminal milestone comments/receipts;
- exact immutable milestone SHAs are known;
- both controller scopes/packets were authorized;
- controller children required for submitted milestones are closed/inactive;
- no unresolved controller security/destructive blocker exists.

If one controller is blocked, Portfolio Integrator may still evaluate the other candidate only if the candidates are truly independent and pilot protocol explicitly allows a single-candidate disposition. It must not invent missing partner output.

---

## 2. Integration workspace

Create isolated branch/worktree from frozen pre-pilot SHA:

```text
portfolio/integration/<portfolio_run_id>
```

Do not integrate directly into `main`.

Portfolio Integrator owns this branch exclusively.

Before work, record:

```text
frozen_main_sha
current_remote_main_sha
integration_branch
integration_worktree
controller_A_candidate_sha
controller_B_candidate_sha
controller_receipts
shared_contract_registry
backup_manifest
```

If current `main` differs from frozen SHA, record `BASE_MAIN_ADVANCED`; continue evaluating against the frozen pilot base, but final promotion requires a separate reconciliation with current main.

---

## 3. Candidate intake verification

For each controller candidate:

1. fetch exact commit;
2. verify it is reachable from declared controller branch or otherwise durably preserved;
3. read controller milestone receipt;
4. verify base frozen SHA;
5. verify packet set;
6. verify declared write/dependency paths;
7. verify shared-contract bindings;
8. verify controller tests/reviews were freshly observed;
9. verify no undeclared paths relative to allowed packet scopes;
10. verify candidate contains durable packet/lane evidence required by controller contract.

Do not trust controller status comment alone.

Disposition before integration:

```text
INTAKE_ACCEPTED
INTAKE_REJECTED
INTAKE_NEEDS_REVALIDATION
```

---

## 4. Cross-controller conflict analysis

Before applying either candidate, compare controller A and B:

### Path conflicts

- overlapping write paths;
- one candidate changes the other's declared dependency paths;
- generated/schema/registry paths that imply semantic overlap.

### Shared contract conflicts

- different epoch for same contract;
- both candidates edit same shared-contract path without owner authority;
- consumer candidate binds superseded contract.

### Resource/evidence conflicts

- both candidates claim ownership of same runtime artifact/registry owner;
- incompatible configuration/protocol version assumptions;
- contradictory test fixture semantics;
- conflicting architecture decisions.

If any load-bearing conflict exists, do not choose a winner by merge order. Return affected candidates to a later remediation/controller epoch with explicit conflict record.

---

## 5. Integration ordering

If candidates are independent, choose deterministic ordering:

1. shared-contract owner candidate first, if any;
2. critical-path/base interface candidate second;
3. otherwise lexical controller ID or packet-ID order.

After each candidate integration:

- run candidate's focused acceptance checks;
- run cross-controller shared-contract consistency checks;
- verify next candidate remains safe against the integration branch state.

A clean Git cherry-pick/merge is not acceptance evidence.

---

## 6. Integration mechanism

Preferred for Pilot 1:

- integrate exact controller milestone commits or a bounded commit range whose head is the submitted milestone and whose base is frozen/declared;
- preserve authorship/provenance;
- do not integrate later moving-branch commits;
- resolve trivial mechanical conflicts only when authority is unambiguous;
- any semantic conflict becomes a blocker, not an improvised resolution.

Record exact integrated commits in integration ledger.

---

## 7. Portfolio tests after both candidates

Run:

1. all controller-required focused suites;
2. repository-wide/static verifier checks affected by both candidates;
3. shared-contract registry/epoch consistency;
4. task-packet ownership/path validation;
5. secret/security/no-egress checks applicable to scope;
6. full relevant synthetic suite;
7. `git diff --check` and workspace integrity checks;
8. any pilot-specific orchestration verification.

Unexpected failure routes through `superpowers:systematic-debugging` before fixes.

Portfolio Integrator does not silently patch broad controller behavior. If a fix is small/mechanical and authority/test path is clear, it may use TDD on the integration branch; otherwise create a remediation packet/controller epoch.

---

## 8. Whole-portfolio certification

After integrated state is green, freeze one integration-branch SHA and dispatch fresh independent certifiers in parallel.

Minimum Pilot 1 scopes:

1. **Authority/spec/packet compliance** — all integrated work remains within approved packet/Gate boundaries.
2. **Cross-controller semantic compatibility** — shared contracts, dependency assumptions, identities, schemas, time/policy semantics.
3. **Testing/security/process integrity** — TDD evidence, no forbidden side effects, durable handoffs, branch/main isolation, verification evidence.

Certifiers inspect the same immutable integration SHA.

Union justified blockers once. Use at most the repository-approved bounded remediation generation unless user explicitly changes budget.

---

## 9. Pilot performance measurement

Record separately from functional correctness:

```text
controller_A_elapsed
controller_B_elapsed
parallel_pilot_elapsed_to_both_milestones
portfolio_integration_elapsed
portfolio_certification_elapsed
accepted_milestone_end_to_end_elapsed
single_controller_baseline_comparator
stale_revalidation_count
rejected_candidate_count
semantic_conflict_count
integration_backlog_high_water
manual_user_interventions
```

Do not claim speedup merely because both controllers ran concurrently. Compare accepted integrated output wall-clock time.

---

## 10. Pilot disposition

Functional disposition:

```text
PORTFOLIO_INTEGRATION_READY
PORTFOLIO_INTEGRATION_NEEDS_WORK
PORTFOLIO_INTEGRATION_BLOCKED_<reason>
```

Orchestration disposition:

```text
PROMOTE_TO_3_CONTROLLERS
PROMOTE_TO_4_CONTROLLERS
KEEP_2_CONTROLLERS
ROLL_BACK_TO_SINGLE_CONTROLLER
REPEAT_2_CONTROLLER_PILOT
```

Promotion requires measured net benefit and no material safety/governance degradation.

---

## 11. Final branch decision

Even when `PORTFOLIO_INTEGRATION_READY`, do not merge automatically to `main`.

Use `superpowers:verification-before-completion` for final claims, then present the user-owned integration choice consistent with repository policy and, where appropriate, `superpowers:finishing-a-development-branch`.

If current remote main advanced during pilot, first reconcile/test the integration candidate against that new main in a fresh isolated branch. Never force-push or overwrite unrelated main changes.

---

## 12. Pilot rollback

If pilot is rejected:

- leave canonical main unchanged;
- preserve controller branches/issues and integration branch as audit evidence until user-directed cleanup;
- freeze final pilot metrics/decision;
- return to single-controller execution from the original frozen SHA or current reconciled main as appropriate.

No accepted pre-pilot work is lost because the experiment never depended on mutating canonical main.
