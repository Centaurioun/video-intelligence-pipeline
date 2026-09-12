# Post-Issue-12 Terminal Reconciliation

**Status:** DRAFT FOR USER APPROVAL — planning history only; no execution authorization.  
**Date:** 2026-09-12  
**Planning branch:** `planning/superpowers-orchestration-v2`  
**Canonical reconciliation anchor:** `main@b96efd86e0e3d0999d753e00495607dba68c62a4`  
**Run outcome:** `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK` / `SYNCED`

This document performs the deferred post-Issue-12 reconciliation required by the v2/v3 orchestration planning lineage. It does not create a new execution Goal, freeze a Pilot-1 base, authorize later Gates, or mutate canonical `main`.

The current architectural lineage after this reconciliation is:

`v2 design + v3 independent audit + accepted user clarifications + this terminal reconciliation`

---

## 1. Terminal-state verification and evidence classes

### MEASURED from GitHub during reconciliation

- Canonical `main` points to `b96efd86e0e3d0999d753e00495607dba68c62a4`.
- That commit is `docs: record pushed synchronization state` and is one commit ahead of `18e909dc99e8e229496485b8ab69dc71fa1db9df`.
- The final two commits after the code-verification base `071b5d9d45146d11837a4e5f784f1d93f51e6d2b` modify only the Issue #12 ledger and implementation receipt; no production/test code changes occur in those two commits.
- GitHub Issue #12 itself remains OPEN and has no comments. The user-provided terminal Codex response therefore opens the reconciliation boundary, but tracker closure and run terminality are distinct states.

### MATCHED to committed Issue #12 evidence

The committed receipt, ledger, and whole-branch certification memos consistently support:

- Python 3.11.9 / pytest 8.3.3 / exact locked environment claims;
- `143 passed` for the full synthetic Gate-0 suite at the certified code state;
- synthetic verifier PASS for the requested deny-network/schema/structural-FK/exact-13/secrets/redaction/prohibited/no-provider/repeatability/comparison-closure checks;
- clean `git diff --check`, workspace verification, and secret-audit evidence recorded by the run;
- policy/security whole-branch certification PASS;
- final disposition `NEEDS_WORK` because specification/determinism recertification retained three substantive implementation-contract gaps.

These command outcomes were not re-executed by this planning reconciliation; they are MATCHED to committed run evidence rather than newly MEASURED here.

### NOT_OBSERVED remains NOT_OBSERVED

- actual Linux `bwrap` + required Python process-boundary execution on the run host;
- real archive/media execution;
- local model feasibility/inference;
- provider/cloud behavior;
- archive-scale performance;
- Gate-0 diagnostic outcome on a real frozen corpus.

No reconciliation statement upgrades these facts.

---

## 2. Verified residual Gate-0 implementation blockers

The final whole-branch evidence supports three residual blocker classes.

### G0-R1 — launcher process-boundary attestation binding

The launcher contains the intended static boundary, but it does not compute/publish launcher `argv_digest` / `mount_policy_digest`, propagate launcher-produced process-boundary attestation into the child, and bind that observed evidence into `run_manifest.json`.

This contains two distinct facts that must remain separate:

1. **implementation gap:** attestation production/persistence/join is incomplete;
2. **runtime availability:** actual required host execution is `NOT_OBSERVED` because the certification host lacks the required runtime binaries.

Synthetic implementation may close the first without falsely claiming the second.

### G0-R2 — ordered CLI stage progression

The CLI exposes the legal stage names but does not enforce progression against durable run/stage state. A legal command can therefore be syntactically accepted without proving that its hard predecessor state exists.

### G0-R3 — verifier semantic dependency closure

The current `--foreign-keys` path is structural and does not fully enforce the plan-required cross-artifact owner/dependency closure. Remaining examples named by the certifier include dependency-closure membership, tombstone non-searchability, target-slot aggregation, and the launcher child-boundary sentinel.

These blockers mean the synthetic implementation is not COMPLETE. They do not authorize a real Gate-0 run and they do not constitute a Gate-0 outcome decision.

---

## 3. What Issue #12 empirically validates about the orchestration design

Issue #12 does not test the future multi-controller topology, but it provides useful lower-level evidence.

### Supported

- isolated child lanes/worktrees with exclusive write ownership can produce durable candidate evidence;
- explicit TDD RED → GREEN → regression records can survive across many task cards;
- bounded review/remediation can terminate cleanly with `NEEDS_WORK` rather than forcing convergence;
- fresh whole-branch certifiers can disagree by scope while preserving a unioned final disposition;
- durable lane memos and a run ledger materially improve post-run reconstruction;
- preserving unavailable runtime facts as `NOT_OBSERVED` works in practice;
- a controller/main-agent integration role can carry a long dependency chain without child lanes remaining active dependencies at closeout.

### Not established by Issue #12

- one-controller versus two-controller orchestration speedup;
- maximum useful child concurrency;
- two simultaneous top-level controller capacity;
- local CPU/RAM/IO/FFmpeg safe envelope;
- Portfolio Integrator behavior;
- cross-controller shared-contract behavior;
- host-loss recovery;
- higher-Gate parallel execution value.

Therefore the planned concurrency characterization and two-controller pilot remain necessary.

---

## 4. Reconciliation against the accepted v2/v3 architecture

### A. Two-controller Pilot 1 and long-term topology

**No contradiction.** Issue #12 used one main integration authority plus child lanes, not the planned two-controller portfolio. It neither validates nor invalidates later 3–4-controller expansion.

The accepted north star remains unchanged: prove two controllers first; expand only on measured portfolio throughput/rework evidence.

### B. TDD-aware READY frontier

**Reinforced.** The canonical plan states T03 depends on T02. Historical Issue #12 evidence shows T03's actual lane base was created only after the T02 integration-record commit, so no execution-time dependency violation is observed.

However, the final ledger contains a stale/misleading `Ready tasks: T02, T03` line while simultaneously declaring `T03 depends on T02`. This is an evidence-record inconsistency.

Refinement: future controller READY records must be derived from/materialized against exact dependency receipts/candidate SHAs. A packet may not be labeled READY merely because paths are non-conflicting. This is already the accepted packet/DAG rule; no new scheduler mechanism is required.

### C. Immutable Pilot-1 shared contracts

**No contradiction.** Issue #12 did reopen a T00 dependency contract after a concrete downstream regression exposed missing launcher-digest fields. That is useful evidence that dependency contracts can be wrong even when previously accepted.

For Pilot 1, the accepted policy still stands: a cross-controller shared contract does not silently advance in-run. Persist a change request, park only the affected dependency cone, continue unrelated work, and explicitly rebaseline affected work if a new contract/base epoch is approved.

### D. Bounded remediation

**Validated as a failure-containment pattern.** The one permitted whole-branch remediation generation was consumed and the run terminated `NEEDS_WORK` with durable blockers rather than entering an unbounded fix loop.

No architectural change is required.

### E. Issue vs ledger authority

**Accepted rule survives, with one closeout clarification.** Technical execution evidence remains branch + immutable candidate SHA + committed receipt/ledger; GitHub Issue remains mailbox/index/status surface.

GitHub Issue #12 staying OPEN despite an explicit terminal run response demonstrates why issue state must not be the sole technical terminality authority.

### F. Recovery SLA

**No contradiction.** Durable remote main/ledger/memos preserve the completed run evidence; preserved local untracked surfaces remain outside Git-backed host-loss guarantees. The previous session/controller/host-loss distinction remains necessary.

### G. Performance model

**No new speedup claim is justified.** Issue #12 is descriptive evidence about one-controller child-lane orchestration, not a controlled 1-vs-2 controller benchmark. The accepted controlled-canary + real portfolio-makespan model remains unchanged.

### H. Custom skills

**No new skill is justified.** Issue #12 does not demonstrate systematic baseline failure specifically attributable to absence of a reusable rolling-frontier skill. Keep project rules in repository authority surfaces and retain the skill only as a RED-pressure-test candidate.

---

## 5. Concrete evidence-discipline refinement: certified SHA vs closeout SHA

Issue #12 exposes a self-reference problem in closeout bookkeeping.

The ledger records that a post-push check observed `HEAD == origin/main == 18e909d...`, then commit `b96efd86...` was created to record that fact. Canonical main is therefore one commit beyond the SHA named by the ledger's own synchronization line. GitHub confirms `b96efd86...` differs from `18e909d...` only by three ledger lines.

Likewise, the receipt correctly binds substantive integrated verification to the earlier code-verification SHA `071b5d9...`; the two later commits are documentation-only.

Future run/controller closeout must therefore distinguish at least conceptually:

- **CERTIFIED_CANDIDATE_SHA** — the exact content state on which substantive tests/certification ran;
- **CLOSEOUT_HEAD_SHA** — the later branch head after receipt/ledger bookkeeping, if bookkeeping commits are needed;
- **REMOTE_DURABILITY observation** — established by the remote branch/ref itself or an external reconciliation check, not by attempting an infinite sequence of commits that each records the previous HEAD as final.

This is not a new service or authority layer. It is a correction to receipt/ledger semantics and should be folded into the existing lifecycle/task-packet protocol during the eventual approved design update.

For promotion, any content-changing commit after certification requires revalidation appropriate to the changed scope. Documentation-only closeout commits may inherit the earlier substantive code certification only when the diff is independently verified to be documentation/evidence-only; they must not be mislabeled as the SHA on which the substantive suite executed.

---

## 6. Pilot-base consequence

`b96efd86e0e3d0999d753e00495607dba68c62a4` is the **post-Issue-12 reconciliation anchor**, not yet `PILOT_BASE_SHA`.

Do not freeze it as the pilot base until:

1. the reconciled architecture is approved by the user;
2. the Pilot-1 activation plan is written under `writing-plans`;
3. exact authorized controller scopes are selected;
4. the non-canonical Git-backed bootstrap/evidence branch, tag/bundle procedure, and capacity characterization sequence are materialized;
5. any canonical-main changes that the approved pre-pilot sequence intentionally requires are complete.

Known Gate-0 residual blockers do **not** create an architectural global barrier. They remain one blocked dependency cone. Whether they are remediated before Pilot 1 or become one authorized Pilot-1 controller scope is an execution-planning/authorization decision, constrained by write-path independence and available second-controller work; it is not decided by this reconciliation.

No later-Gate work is authorized by the existence of spare capacity.

---

## 7. Architectural verdict

**Verdict:** `POST_ISSUE12_RECONCILIATION_PRESERVES_CURRENT_ARCHITECTURE_WITH_TWO_EVIDENCE_DISCIPLINE_REFINEMENTS`

No topology change is required.

The current-best design remains:

- two-controller first pilot from one immutable `PILOT_BASE_SHA`;
- rolling frontier inside controllers;
- TDD/DAG prerequisite-aware READY selection;
- exclusive writer ownership and immutable dependency bindings;
- static first-pilot resource leases;
- immutable cross-controller shared-contract SHAs with dependency-cone-local blocking;
- Git-backed bootstrap evidence outside canonical main;
- deferred portfolio integration/certification;
- committed branch/candidate/receipt/ledger technical authority and GitHub Issue as mailbox/index;
- explicit session/controller/host-loss durability boundaries;
- controlled canary + real portfolio-makespan performance evidence;
- no custom orchestration skill without baseline RED;
- later expansion toward 3–4 controllers and higher useful-child concurrency only when measured evidence justifies it.

Two narrow refinements should be incorporated when the consolidated design is next updated:

1. READY/ledger statements must be consistent with exact dependency bindings and must not retroactively describe blocked work as READY;
2. receipt/ledger semantics must distinguish certified candidate SHA from later closeout head and external remote-durability observation.

---

## 8. Approval gate

No implementation planning or execution Goal is created by this document.

The next step, if the user approves this reconciliation, is to transition to `superpowers:writing-plans` for the exact Pilot-1 activation plan. That plan must begin from fresh canonical evidence and must not infer authorization for Gate-0 remediation, later-Gate work, real media, model downloads, provider/cloud calls, or archive execution.
