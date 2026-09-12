# v3 User Clarifications + Compact Consistency Pass

**Status:** ACCEPTED ARCHITECTURAL CLARIFICATIONS — planning history only; no execution authorization.  
**Date:** 2026-09-12  
**Branch:** `planning/superpowers-orchestration-v2`  
**Preserves:** `docs/audits/2026-09-12-independent-six-cycle-orchestration-review-v3.md` unchanged.  
**Temporal boundary:** GitHub Issue #12 remains explicitly NON-TERMINAL and MOVING. No post-Issue-12 reconciliation is performed here, and no next execution Goal is created.

## 1. Authority of this clarification

This document records the user's provisional acceptance of the v3 architectural deltas with the clarifications below. It does not rewrite historical planning. Where a statement here narrows or corrects the v3 review, this clarification is the current planning interpretation until post-Issue-12 reconciliation.

The current-best planning view is therefore:

`v2 design + v3 independent audit + this clarification/consistency pass`

subject to terminal Issue #12 evidence and later explicit execution authorization.

---

## 2. Preserved strategic north star

Pilot 1 is intentionally small because it is an experiment, not because two controllers are the intended permanent topology.

The strategic objective remains:

1. prove the two-controller model first;
2. if accepted-milestone throughput improves with bounded rework/coordination cost, expand to 3–4 top-level controllers;
3. advance multiple separately authorized reversible Gate 0/1/2/3 surfaces concurrently toward their highest legal maturity state;
4. increase aggregate useful-child concurrency only when measured ready work, harness capacity, local-resource capacity, and integration throughput justify it;
5. optimize project-wide wall-clock time to accepted/certified milestones, never agent count for its own sake.

Therefore v3's two-controller simplification is **Pilot-1 scope only**. The earlier measured expansion path remains strategically valid.

---

## 3. TDD-aware READY-frontier priority

The v3 role-based ordering that placed independent implementation ahead of tests/oracles is superseded.

Priority is dependency- and critical-path-driven, not role-driven.

Default READY selection rule:

1. **hard prerequisite / required RED evidence** needed to make downstream behavior-changing work legally READY;
2. **highest critical-path unlock** / work releasing the largest or most important blocked dependency chain;
3. **integration/review blocker** required to release already-produced candidates or close a dependency boundary;
4. **implementation whose hard prerequisites, including TDD RED requirements, are satisfied**;
5. **other authorized independent READY work**;
6. **review/certification work that is READY and not already a higher-order blocker**;
7. **reversible future preparation**.

A test/oracle node may therefore precede implementation whenever the DAG or TDD contract makes it a prerequisite. A review/certification node may also rise above implementation when it blocks the critical path. Role labels alone never determine priority.

No generalized scheduler optimizer is added; the existing DAG, packet dependencies, critical-path class, TDD contract, and deterministic tie-break are sufficient.

---

## 4. Pilot bootstrap/freeze metadata: outside frozen main, inside Git

The v3 bootstrap-paradox finding is accepted with a stricter durability rule.

Canonical `main` remains exactly at `PILOT_BASE_SHA` for the pilot base identity; the freeze record must not create a new canonical-main commit merely to document that SHA.

Important bootstrap/freeze metadata must remain Git-backed on an explicitly owned non-canonical run-evidence surface, for example:

`portfolio/bootstrap/<run_id>`

or an equivalently isolated bootstrap/evidence branch chosen during the post-Issue-12 activation plan.

That Git-backed surface records at minimum:

- `PILOT_BASE_SHA`;
- freeze tag identity;
- bundle path/storage class and SHA-256;
- `git bundle verify` result;
- refs intentionally included/excluded;
- inventory/status of valuable untracked or uncommitted surfaces;
- controller/bootstrap ownership metadata required for recovery.

The off-repository bundle remains required recovery evidence, but important freeze metadata must not exist only as ephemeral local prose beside the bundle.

---

## 5. Pilot-1 shared-contract immutability without a global barrier

Cross-controller shared contracts consumed during Pilot 1 bind to exact immutable SHAs.

If a controller discovers that a shared contract must change:

1. persist a contract change request;
2. park only packets whose dependency/contract bindings are affected;
3. continue all unrelated authorized dependency-safe work in the same controller and elsewhere in the portfolio;
4. do not silently create or consume contract epoch `N+1` inside the active controller;
5. if the change is later approved, create an explicit new contract/base epoch and rebaseline/revalidate only affected work.

A contract blocker is therefore **local to its dependency cone unless evidence shows broader invalidation**. It does not create a portfolio-wide barrier merely because the contract is shared.

The existing mutable shared-contract epoch protocol remains deferred for later phases where measured benefit justifies live in-run contract evolution.

---

## 6. Recovery SLA and durability boundaries

Recovery guarantees are now explicit by failure class.

### Session/context loss

Expected to be recoverable from durable controller ledger/branch state plus committed lane/candidate evidence available on the surviving host.

### Controller-process loss

Expected to be recoverable from the pushed controller branch and its committed receipts/ledgers and immutable candidate SHAs.

### Host/storage loss

Only artifacts already persisted remotely or copied to independent storage are guaranteed to survive.

A local Git bundle on the same physical storage device is useful recovery evidence but is **not** a complete host-loss backup. Host-loss protection requires an independent storage location if that guarantee is required.

`git bundle --all` also does not capture valuable untracked/uncommitted files. Bootstrap evidence must therefore record their existence/status separately and identify which such surfaces are intentionally protected, copied, or accepted as non-durable.

No claim of generic “Git-backed recovery” is valid without naming the failure class covered.

---

## 7. GitHub Issue vs committed ledger authority

Technical execution authority is:

`committed controller branch + immutable candidate SHA + committed receipt/ledger`

The GitHub Issue is:

`mailbox + status surface + coordination/index`

Issue comments may point to checkpoints, candidate SHAs, receipts, blockers, and dispositions, but they do not duplicate mutable authoritative execution state.

If an Issue status and committed execution evidence disagree, the committed branch/candidate/receipt/ledger evidence governs unless a higher authority explicitly supersedes it.

---

## 8. Performance evidence model

Use two complementary evidence layers and keep the benchmark bounded.

### A. Controlled concurrency canary

Use the same synthetic/read-only workload to compare one-controller vs two-controller scheduling behavior, including capacity, overhead, throttling, and coordination effects.

### B. Real Pilot-1 portfolio makespan

Primary real-world metric:

`portfolio authorized start → certified integrated candidate`

This captures controller execution plus integration/certification cost and therefore answers whether the orchestration reduces actual wall-clock delivery time.

Historical summed task/service durations may be retained as descriptive context or an explicitly labeled estimated sequential counterfactual. They are not experimental speedup evidence.

Do not over-engineer the benchmark. Its purpose is only to determine whether additional orchestration complexity yields sufficient real throughput benefit.

---

## 9. Custom skills

Current decision remains unchanged:

- no Gate-specific skills merely to store project rules;
- Gate/project authority remains in versioned specs, plans, task packets, protocols, and applicable repository instructions;
- `rolling-frontier-orchestration` remains only a reusable skill candidate;
- create it only if `writing-skills` RED pressure tests show systematic baseline failure without the skill;
- if repository instructions/validation already produce correct behavior, do not create the skill.

---

## 10. Issue #12 temporal boundary

Unchanged:

- Issue #12 remains NON-TERMINAL and MOVING;
- no intermediate Issue #12 branch, commit, ledger, partial implementation, or repository observation is treated as final evidence;
- no post-Issue-12 reconciliation occurs in this planning turn;
- no future execution Goal or exact post-Issue-12 executable packet is created now.

The next high-information event remains the explicit terminal Issue #12 response plus independent verification of the resulting repository state.

---

# 11. Compact consistency pass: v2 + v3 + clarifications

This pass adds no mechanism unless required to resolve a concrete contradiction.

## A. Strategic scaling

**v2:** staged expansion from a conservative two-controller pilot toward 3–4 controllers if measured benefit exists.  
**v3:** deliberately minimizes Pilot 1 to two controllers and defers 3–4 controllers.  
**Clarification:** two controllers are Pilot-1 scope only; broad project-wide concurrency remains the north star.

**Disposition:** `CONSISTENT_AFTER_CLARIFICATION`. No design change beyond interpretation is required.

## B. READY priority and TDD

**v2:** rolling frontier plus `critical_path_class`, but no complete READY tie/order rule.  
**v3:** proposed a simple priority list but placed independent implementation before deterministic tests/oracles.  
**Clarification:** hard prerequisites and required RED evidence precede implementation; priority follows DAG/critical path rather than role.

**Disposition:** `V3_ORDERING_SUPERSEDED`. Concrete contradiction resolved without adding a new scheduler mechanism.

## C. Pilot-base terminology and bootstrap evidence

**v2:** uses frozen-main language and a repo backup-manifest concept.  
**v3:** replaces literal global-main freeze with immutable `PILOT_BASE_SHA` and identifies the manifest bootstrap paradox, allowing a non-canonical planning/run-evidence/bootstrap branch and/or bundle-adjacent metadata.  
**Clarification:** important bootstrap metadata must be Git-backed on a dedicated non-canonical bootstrap/evidence branch; local-only prose is insufficient.

**Disposition:** `V3_NARROWED`. No new orchestration service is introduced.

## D. Shared contracts

**v2:** one-owner mutable epoch protocol is available.  
**v3:** Pilot 1 freezes shared contracts and defers in-run epoch changes.  
**Clarification:** only affected dependency cones park; unrelated work continues.

**Disposition:** `CONSISTENT_WITH_LOCALIZED_BLOCKING`. The mutable epoch protocol remains a later-phase option, not Pilot-1 behavior.

## E. Recovery

**v2:** controller branches remote; child branches local by default; durable Git-backed recovery emphasized.  
**v3:** distinguishes session/controller/host-loss classes.  
**Clarification:** explicitly defines guarantees and notes that same-disk bundles and `git bundle --all` do not cover full host-loss/untracked state.

**Disposition:** `CONSISTENT_AFTER_SLA_CLARIFICATION`.

## F. Issue vs ledger

**v2:** controller Issue is mailbox/checkpoint surface and branch/ledger contain durable evidence, but precedence is implicit.  
**v3:** makes committed ledger/branch authoritative.  
**Clarification:** confirms this and forbids duplicate mutable authority.

**Disposition:** `CONSISTENT_AFTER_PRECEDENCE_CLARIFICATION`.

## G. Performance evidence

**v2:** measures accepted milestone wall-clock and compares against a single-controller baseline.  
**v3:** separates controlled canary from real portfolio makespan and rejects non-equivalent historical speedup claims.  
**Clarification:** confirms the two-layer model and explicitly keeps benchmarking lightweight.

**Disposition:** `CONSISTENT_AFTER_MEASUREMENT_CLARIFICATION`.

## H. Skills and Superpowers routing

**v2/v3:** no Gate-specific skills; reusable rolling-frontier skill only after baseline RED under `writing-skills`.  
**Clarification:** unchanged.

**Disposition:** `CONSISTENT`.

## I. Authorization / Gate boundaries / Issue #12

**v2/v3:** no later-Gate execution authorization is inferred; Issue #12 terminal reconciliation precedes activation planning.  
**Clarification:** unchanged.

**Disposition:** `CONSISTENT`.

---

# 12. Current-best architecture after clarification

The current-best design remains **hierarchical rolling-frontier parallelism with a deliberately minimal Pilot 1**, followed by evidence-based scale-up:

```text
Issue #12 non-terminal
        │
        └─ no reconciliation / no execution Goal yet

AFTER TERMINAL EVIDENCE + RECONCILIATION + USER APPROVAL

immutable PILOT_BASE_SHA
+ policy-immutable freeze tag
+ verified off-repo bundle / appropriate independent-storage handling
+ Git-backed portfolio/bootstrap/<run_id> evidence surface
        │
   ┌────┴────┐
   │         │
Controller A Controller B
rolling DAG  rolling DAG
frontier     frontier
TDD-aware    TDD-aware
priority     priority
static       static
leases       leases
frozen       frozen
contract SHA contract SHA
   │         │
immutable milestone SHAs + committed receipts/ledgers
   └────┬────┘
        ▼
one deferred Portfolio integration/certification phase
        │
current-main reconciliation if required
        │
USER promotion decision
        │
      main
```

If this bounded pilot demonstrates net accepted-output wall-clock improvement with bounded rework, resource contention, integration cost, and user intervention, the strategic path remains expansion toward 3–4 controllers and higher aggregate useful-child concurrency across separately authorized reversible Gate surfaces.

---

# 13. Consistency verdict and planning stop

**Verdict:** `ARCHITECTURE_CONSISTENT_FOR_PRE_ISSUE12_PLANNING`.

No concrete unresolved contradiction remains among v2, v3, and the accepted clarifications that requires another architectural mechanism before Issue #12 finishes.

No architectural question currently requires another user decision before the terminal Issue #12 result.

Therefore apply the planning stop rule:

> Do not continue speculative orchestration design. Wait for the explicit terminal Issue #12 response, then independently verify/reconcile the actual repository state before deciding whether any assumption changed and before entering `writing-plans` or generating execution Goals.
