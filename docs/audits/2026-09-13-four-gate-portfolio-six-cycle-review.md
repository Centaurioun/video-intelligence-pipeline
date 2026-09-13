# Four-Gate Portfolio Orchestration — Six-Cycle Review

**Status:** DESIGN REVIEW FOR USER APPROVAL — no local worktree/bootstrap execution authority.  
**Date:** 2026-09-13  
**Design branch:** `design/four-gate-portfolio-orchestration-20260913`  
**Primary spec:** `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design.md`

This review performs six cumulative refinement passes over the proposed four-ChatGPT / four-Codex Gate-controller topology. The objective is accepted portfolio throughput, not maximizing visible parallel activity.

---

## Cycle 1 — Scope, objective, and topology

### Question

Can Gate 0/1/2/3 be progressed concurrently without violating evidence-gated sequencing?

### Evidence / reasoning

The project charter defines Gates as evidence boundaries rather than rigid serial work phases. Reversible separately authorized preparation may overlap, while outcome-dependent promotion remains a hard gate.

### Weakness found

A naive interpretation could create four autonomous mini-projects that diverge semantically and attempt to merge only at the end.

### Refinement

Adopt four logical Gate coordinators, but keep:

- one repository;
- shared project authority;
- immutable cross-Gate dependencies;
- one controlled portfolio reconciliation path.

### Disposition

`FOUR_LOGICAL_GATE_CONTROLLERS = ACCEPT`

`FOUR_AUTONOMOUS_REPOSITORIES = REJECT`

### Regression check

Gate definitions/evidence boundaries remain unchanged.

---

## Cycle 2 — Filesystem/Git isolation and base identity

### Question

Should all controllers use the current local checkout, four independent clones, or linked worktrees?

### Weakness found A

Four controllers cannot safely write one physical checkout because branch/index/working-tree state is shared.

### Weakness found B

Four independent clones provide isolation but duplicate object stores and make cross-Gate history/integration unnecessarily expensive.

### Refinement A

Use one canonical/admin worktree plus four sibling linked worktrees:

```text
video-intelligence-pipeline/
video-intelligence-pipeline-gate0/
video-intelligence-pipeline-gate1/
video-intelligence-pipeline-gate2/
video-intelligence-pipeline-gate3/
```

### Weakness found C

Using one common `PORTFOLIO_BASE_SHA` for all controllers is insufficient because accepted Gate implementation may live on certified/closeout branches not yet integrated to `main`.

### Refinement B — two-base model

Every Gate binds:

- `PORTFOLIO_AUTHORITY_SHA` — canonical project authority snapshot;
- `GATE_EXECUTION_BASE_SHA` — exact accepted Gate lineage from which implementation continues.

This prevents forced premature integration into `main` and prevents a controller from starting from stale code merely because canonical docs are current.

### Disposition

`LINKED_WORKTREES = ACCEPT`

`TWO_BASE_MODEL = ACCEPT`

### Regression check

Canonical/admin path remains preserved and usable for reconciliation. No current Gate-0 branch is moved or rewritten.

---

## Cycle 3 — Gate overlap, maturity ceilings, and speculative work

### Question

How far may each Gate progress before upstream evidence is available?

### Weakness found

“Run all four Gates in parallel” can be misread as authorization to make outcome-dependent decisions without evidence.

### Refinement

Use the existing maturity model instead of percentages:

```text
M0_NOT_STARTED
M1_CONTRACTED
M2_SCAFFOLDED
M3_SYNTHETIC_READY
M4_OUTCOME_GATED_READY
M5_GATE_EVIDENCE_COMPLETE
```

Gate-local rule:

> continue authorized reversible work until the next real dependency; park only the blocked dependency cone rather than globally stopping the Gate.

Specific guardrails:

- Gate 1 may build benchmark contracts/harnesses but not select a winner without valid evidence;
- Gate 2 may build measurement/fault/recovery scaffolding but not preselect production scale infrastructure;
- Gate 3 may build synthetic refinement/edit/QC surfaces but not claim protected-media editorial validity;
- Gate 0 preserves its existing authorization and current diagnostic continuity.

### Disposition

`PARALLEL_PREPARATION = ACCEPT`

`OUTCOME_DEPENDENT_SPECULATION = REJECT`

### Regression check

No Gate promotion, protected media, provider/cloud inference, or Issue activation is implied.

---

## Cycle 4 — Shared contracts, dependency provenance, and cross-Gate writes

### Question

Can separate folders/branches alone prevent semantic conflicts?

### Weakness found A

No. Candidate, evidence, representation, temporal, identity, and artifact interfaces can be cross-Gate contracts even if paths do not overlap.

### Refinement A

Freeze an immutable `SHARED_CONTRACT_SET` per portfolio epoch.

A controller may consume but not silently mutate a shared contract.

Required change path:

```text
Gate change request
-> park affected cone
-> portfolio reconciliation
-> new approved contract ref / new epoch
-> consumer revalidation
```

### Weakness found B

Dependencies expressed as “latest Gate 1” or packet IDs are unstable.

### Refinement B

Bind consumers to exact immutable evidence:

- milestone/candidate SHA;
- receipt/blob/commit SHA;
- exact shared-contract SHA;
- required terminal/maturity state.

### Disposition

`IMMUTABLE_SHARED_CONTRACTS_FIRST_EPOCH = ACCEPT`

`SYMBOLIC_LATEST_DEPENDENCIES = REJECT`

### Regression check

No controller can alter another Gate's semantic base by advancing its own branch pointer.

---

## Cycle 5 — Context durability, coordinator roles, recovery, and resources

### Question

Will four ChatGPT/Codex streams reduce context pressure without creating new coordination failures?

### Weakness found A

If Gate state lives only in chat, four sessions multiply rather than solve context loss.

### Refinement A

ChatGPT = Gate control-plane coordinator; Codex = Gate execution controller; GitHub = durable memory.

Each fresh session recovers from current repository authority, Gate-local durable state, run receipts, and immutable milestones.

### Weakness found B

Four logical controllers could create unsafe aggregate local load if each independently uses maximum subagent/model/FFmpeg concurrency.

### Refinement B

Separate logical topology from physical concurrency:

- all four controllers may exist;
- all four may perform read/review/planning/light work;
- start with at most two simultaneous candidate-writer controllers;
- expand to three/four only after measured accepted-throughput improvement;
- keep heavy local runtime/model/FFmpeg work separately bounded;
- use static first-epoch resource allocations before considering dynamic borrowing.

### Weakness found C

“Git-backed recovery” is ambiguous.

### Refinement C

Differentiate:

- chat/context loss;
- controller process/session loss;
- host/storage loss.

Remote controller branches and accepted milestones cover the first two; in-flight child host-loss policy remains explicit rather than overclaimed.

### Disposition

`FOUR_CHATGPT + FOUR_CODEX_LOGICAL_TOPOLOGY = ACCEPT`

`UNBOUNDED_4xN_LOCAL_CONCURRENCY = REJECT`

### Regression check

Existing repository Luna Medium child policy, subagent lane protocol, and parallel-first rules remain intact within Gate/portfolio limits.

---

## Cycle 6 — Bootstrap sequencing, adversarial failure review, and operational usability

### Question

Can the user actually operate the topology simply without manually synchronizing eight long conversations?

### Weakness found A

The currently running Gate-0 provider-probe diagnostic is moving. Bootstrapping Gate 0 from today's `main` could lose accepted implementation lineage or duplicate work.

### Refinement A

Do not activate the topology until the current diagnostic terminates and is independently reconciled. Resolve Gate-0 execution base then.

### Weakness found B

A permanent fifth controller creates additional context and coordination overhead.

### Refinement B

Portfolio reconciliation is temporary/on-demand in the initial design.

### Weakness found C

The user wants a short future instruction to an admin-root Codex, but embedding the full bootstrap procedure in chat would create another fragile memory surface.

### Refinement C

After the written design is approved, use `writing-plans` to create one authoritative executable GitHub bootstrap/activation plan. The user's later Codex prompt can be intentionally short: verify GitHub and execute that plan exactly.

### Adversarial failure table

| Failure mode | Consequence | Architectural control |
|---|---|---|
| Four Codex controllers share one checkout | branch/index/worktree corruption/interference | four linked sibling worktrees |
| Gate controller writes another Gate branch | cross-Gate race | branch/worktree ownership + controller contract |
| Gate changes shared schema locally | semantic divergence | immutable shared-contract set + change request |
| Consumer follows “latest” upstream | nondeterministic base | exact milestone/receipt SHA binding |
| Gate 2 builds infrastructure early | wasted/biased architecture | evidence-to-mechanism maturity barrier |
| Gate 3 assumes real editorial validity | unsupported claim | synthetic/protected-media authority barrier |
| Four controllers saturate 24 GB host | failures/slowdown | resource ramp + heavy-exec budget |
| All controllers merge to main | integration chaos | temporary portfolio reconciliation + serialized canonical integration |
| Long chats become source of truth | context loss | Gate-local Git-backed state |
| Current Gate-0 diagnostic gets superseded | lost evidence/rework | terminal reconciliation before bootstrap |
| Admin worktree becomes a Gate scratch tree | canonical state interference | admin/reconciliation-only contract |
| Linked worktree contention proves problematic | operational friction | measured fallback to separate clones, not default |

### Final cycle verdict

`DESIGN_COHERENT_FOR_WRITTEN_USER_REVIEW`

The architecture is sufficiently specified to persist as a design, but Superpowers methodology requires user approval of the written spec before `writing-plans` creates the executable bootstrap plan.

---

# Consolidated decisions

Accepted:

1. one repository;
2. one admin/canonical worktree plus four Gate linked worktrees;
3. four ChatGPT coordinators in separate conversations;
4. four Codex projects bound to the four Gate worktrees;
5. Gate-local rolling-frontier/subagent orchestration;
6. `PORTFOLIO_AUTHORITY_SHA` + Gate-specific `GATE_EXECUTION_BASE_SHA`;
7. immutable shared contracts in the initial portfolio epoch;
8. exact cross-Gate dependency SHA binding;
9. maturity ceilings instead of percentage contracts;
10. temporary portfolio reconciliation, not a permanent fifth controller;
11. logical four-controller topology with measured physical-concurrency ramp;
12. GitHub as durable coordination memory;
13. current Gate-0 diagnostic completes/reconciles before bootstrap.

Rejected/deferred:

1. four writers in one checkout;
2. four independent clones as the default;
3. four direct `main` writers;
4. path-only isolation;
5. mutable shared-contract epochs during first activation;
6. fixed 4×24 subagent target;
7. permanent live Portfolio Integrator at initial activation;
8. Gate-specific Superpowers skills;
9. speculative Gate-2 production infrastructure;
10. Gate outcome claims before their required evidence.

---

# Remaining decisions intentionally deferred to implementation planning

These are implementation choices, not unresolved architecture contradictions:

- exact commands used to create/lock linked worktrees;
- exact Gate-local ledger file paths and schema;
- exact portfolio bootstrap receipt path;
- exact initial static resource numbers after current-state/host verification;
- whether controller branches are pushed at bootstrap or immediately after initial ledger creation;
- exact recovery metadata format;
- exact shared-contract registry file/schema;
- exact canary/activation commands and verification script changes.

They must be fixed by the later executable bootstrap plan after written-spec approval.

---

# Approval boundary

No local folders/worktrees are created by this review.
No Gate-1/2/3 implementation begins.
No current Gate-0 work is changed.
No canonical-main integration is performed.

The next step, only after user approval of the written design, is `superpowers:writing-plans` for the executable four-Gate portfolio bootstrap/activation plan.
