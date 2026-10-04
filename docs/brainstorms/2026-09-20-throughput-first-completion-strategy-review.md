# Throughput-First Completion Strategy Review
## Governance Churn Diagnosis + Improved SAFE Six-Cycle Refinement

**Date:** 2026-09-20  
**Status:** `BRAINSTORMING_RECORD_ONLY` — non-authoritative; no implementation, Gate promotion, live probe, provider/network activity, protected-media use, build/sign, or canonical-main mutation is authorized by this document.  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Observed controller at start:** `controller/gate0/portfolio-v1@eb22125e6148d355aa80473df9560dac99af539d`  
**Observed canonical main:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`

---

## 1. User intent

The owner wants the project to stop spending most of its engineering budget on governance/certification/documentation loops and instead make visible executable progress toward the actual end-user workflow:

`source/archive -> inventory/provenance -> semantic useful-moment retrieval -> source-native temporal refinement -> measured PTS/frame evidence -> human editorial decision -> versioned edit plan -> render/export -> technical/editorial QC`.

The target is **not** "remove all quality controls" and **not** "ship sloppy code." The target is:

> keep the minimum controls that prevent real rework or unsafe irreversible actions, but spend the overwhelming majority of effort on executable code, integration, tests, and honest runtime evidence.

The owner specifically wants formal certification cycles deferred until either:
1. the project is approximately at the end-to-end functional-completion frontier (roughly "90%" in user terms), or
2. a hard technical/safety/authority boundary makes a certification/hardening checkpoint genuinely unavoidable.

The owner also wants future execution to move primarily to **Codex**, with a Luna-Medium main orchestrator and Luna-Medium isolated subagents, using short Goals that point to GitHub task packets rather than repeating giant prompts.

---

## 2. Evidence snapshot: why the "we are not moving" complaint is justified

### 2.1 Last ~24h repository activity

The current Gate-0 controller is **76 commits ahead** of the pre-2026-09-20 working frontier used for this comparison.

Mechanical comparison showed:

- **153 changed files**
- **152 / 153** changed files are under `docs/`
- the only non-doc path changed is `AGENTS.md`
- **0** changed files under `src/`
- **0** changed files under `scripts/`
- **0** changed files under `tests/`
- **0** changed files under `macos/`
- approximately **11,844 inserted lines**
- **16 deleted lines**
- approximately **49 / 76 commits (~64.5%)** have commit subjects classified by simple text matching as certification/review/remediation activity
- **7** explicit spec-freeze style commits occurred

**Status:** `VERIFIED` from GitHub branch/compare evidence.

### 2.2 Interpretation

For the user's actual product objective, the last ~24h delivered **essentially zero new executable capability**.

It did deliver valuable design certainty:

- the Evidence-DAG architecture converged to A′;
- Revision 7 was independently certified;
- the owner approved the actual frozen Revision-7 spec;
- the first implementation plan exposed twelve real plan defects before product code was changed.

Those are not worthless outcomes. Several findings were genuinely load-bearing.

However, by the user's product-progress definition, the work remained almost entirely meta-work.

**Conclusion:** the user's frustration is evidence-supported, not merely perceptual.

---

## 3. Positive state that must not be lost

The project is not "almost empty." Significant functional assets exist on non-main branches.

### Gate 0

Canonical/controller code includes substantial Gate-0 implementation under:

- `src/gate0/`
- `tests/gate0/`
- `schemas/gate0/`

The current Stage-B recovery line is still `NEEDS_WORK`, and the live v3 probe has not executed.

### Gate 1

`controller/gate1/portfolio-v1` contains `src/gate1/`.

Current state records:

- `M3_SYNTHETIC_READY`
- synthetic B′ protocol machinery exists;
- real benchmark/model/provider/winner evidence remains `NOT_OBSERVED`;
- further real benchmark work is parked on upstream evidence.

### Gate 2

`controller/gate2/portfolio-v1` contains `src/gate2/`.

Current state records:

- `M3_SYNTHETIC_READY`;
- a certified synthetic candidate exists;
- 233 Gate-2 tests passed at its candidate;
- real reliability/scale deficit remains `NOT_OBSERVED`;
- further mechanism adoption is intentionally parked until measured workload evidence exists.

### Gate 3

`experiment/gate3-functional-prototype-v1` contains `src/gate3/`.

Current state records:

- `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`;
- synthetic functional prototype exists;
- production, protected-media execution, and real-media validation remain unclaimed/unobserved;
- the state file explicitly says the next Gate-3 action must **not** be another audit or recertification campaign.

### Persistent local semantic index

`experiment/persistent-local-semantic-index-v1@93f5d362...` already demonstrated an important product-facing retrieval component.

Measured Attempt-4 evidence includes:

- exact search retained;
- 320k-row metadata+search path around **47.69 ms median**;
- fresh seven-text process around **3.04 s**;
- exact-output equivalence against the prior path;
- no ANN/vector DB required for the measured ~320k exact-search case;
- query path opened no source media and did no FFmpeg/ffprobe/re-embedding.

**Status:** existing functionality is materially ahead of what canonical `main` alone suggests.

---

# 4. Root-cause analysis of governance churn

This section applies Superpowers-style systematic debugging to the process itself.

## RC-1 — governance artifacts became the primary deliverable

The intended role of review/certification is to protect implementation quality.

In practice, the loop became:

`spec -> review -> blocker -> remediation -> freeze -> certifiers -> blocker -> new revision -> state reconciliation -> repeat`.

Because each cycle generated new prose, the review surface itself generated new defects.

This created a self-sustaining documentation system.

**Status:** `VERIFIED`.

## RC-2 — strong universal prose created defects unrelated to executable behavior

Examples included statements equivalent to:

- "every changed section...";
- "every authority cell...";
- exact cross-document attribution universals.

Tiny record-honesty defects could force a complete certification failure even when the underlying architecture was unchanged.

**Status:** `VERIFIED`.

## RC-3 — freeze discipline amplified small findings

Freeze-after-write is useful when preserving evidence.

But applying "any material wording finding after freeze => new complete revision" to prose artifacts created a high-cost loop.

A one-sentence defect could cause:
- new revision;
- new ledger;
- new multiple reviewer wave;
- new closeout;
- new state reconciliation.

**Status:** `VERIFIED`.

## RC-4 — repository process rules optimized for assurance, not owner throughput

Current `AGENTS.md` / subagent protocol explicitly prefer:

parallel discovery -> remediation -> deterministic checks -> parallel certification.

That is sensible for high-assurance decision points.

It is expensive when applied to every internal planning/document iteration.

The user now explicitly prioritizes product throughput over repeated assurance cycles.

**Status:** `VERIFIED`.

## RC-5 — bounded-convergence rules were bypassed semantically by starting a "new task"

The repository says convergence should be bounded.

In practice, when one certification task stopped `NEEDS_WORK`, the next narrowly named revision task restarted a fresh certification lifecycle.

The letter of the cap was respected while the project-level behavior remained an effectively unbounded sequence.

**Status:** `PARTIALLY_VERIFIED` — the repeated revision chain is visible; intent was not necessarily to evade the cap.

## RC-6 — branch fragmentation hides functional progress

Gate 1, Gate 2, Gate 3, and the persistent index have meaningful code on separate branches, while canonical `main` contains only `src/gate0`.

Therefore product capability is more advanced than mainline integration.

But the user cannot experience it as one finished workflow.

**Status:** `VERIFIED`.

## RC-7 — gates were operationally treated as more serial than necessary

Project architecture explicitly allows dependency-safe overlap.

Yet upstream "not promoted/certified" states have often parked downstream real integration.

That is correct for **claims** and **promotion**, but not necessarily necessary for a reversible development-only vertical slice.

**Status:** `VERIFIED` as a process opportunity; an actual integrated dev slice remains `NOT_OBSERVED`.

---

# 5. Improved SAFE six-cycle refinement

The owner's previously developed improved SAFE method is used exactly as a six-cycle process.

Evidence states in this section are:

- `VERIFIED`
- `PARTIALLY_VERIFIED`
- `NOT_OBSERVED`
- `FAILED`

A genuine hard blocker overrides aggregate optimism.

---

## Cycle 1 — Authority & Traceability

### Question

Can we suspend certification/governance churn without silently authorizing unsafe or irreversible work?

### Findings

1. Explicit owner authorization outranks lower repository process rules.  
   **VERIFIED**

2. Current repeated certification is a project process choice, not an external legal requirement and not SSL-style security certification.  
   **VERIFIED**

3. Several boundaries still require explicit owner authorization under the project contract:
   - protected/archive execution;
   - provider/cloud/network activity;
   - model download;
   - destructive Git;
   - real-media edit/export;
   - Gate promotion.  
   **VERIFIED**

4. Therefore a "certification moratorium" can be created for ordinary development/review work without automatically authorizing those hard boundaries.  
   **VERIFIED**

### Cycle-1 refinement

Separate two concepts that have been conflated:

**Development completion controls**
- tests;
- synthetic smoke;
- code review;
- reversible integration.

versus

**Promotion / real-world authority controls**
- protected media;
- live network/provider;
- production claims;
- Gate promotion;
- destructive/irreversible actions.

Only the second group needs formal hard checkpoints during the build-first period.

---

## Cycle 2 — Implementation Correctness

### Question

What is the honest executable path we should optimize for?

### Findings

The project already owns most component families in some form:

- inventory/provenance: Gate 0;
- semantic local retrieval: Gate 0 + persistent index experiment;
- representation benchmarking apparatus: Gate 1;
- reliability/fault instrumentation: Gate 2;
- temporal refinement/edit-plan/render/QC prototype: Gate 3.

What is missing is primarily **one integrated developer workflow** joining the useful existing components.

The highest-value next engineering objective is therefore not another Gate-0 prose artifact.

It is:

> create one development-only end-to-end vertical slice that can take local development/synthetic video through search -> candidate -> deterministic refinement -> edit plan -> render/QC.

This vertical slice does not need to claim that any Gate has passed.

**Status:** integration is `NOT_OBSERVED`; component availability is `VERIFIED`.

### Cycle-2 refinement

Prioritize integration and missing glue over additional subsystem hardening.

Do not rewrite working Gate-1/2/3 components merely to normalize architecture.

---

## Cycle 3 — Verification / Runtime / Adversarial Discipline

### Question

How do we remain "düzgün" without returning to certification loops?

### Refined rule

During build-first mode, the mandatory quality bar becomes:

1. task-local RED/GREEN test or concrete reproduction;
2. targeted regression;
3. one synthetic/dev-local end-to-end smoke at milestone boundaries;
4. one code reviewer for load-bearing implementation tasks;
5. defects that do not break executable behavior or a hard safety boundary go to a deferred ledger rather than blocking progress.

Formal multi-lane certification is suspended.

### What remains blocking

A finding blocks forward progress only if it is one of:

- executable correctness failure;
- data corruption/source mutation risk;
- unsatisfied hard project invariant;
- destructive/irreversible side effect;
- unauthorized network/provider/protected-media action;
- a dependency that makes the next implementation step impossible;
- architecture contradiction after repeated failed fixes.

### What becomes deferred

Normally non-blocking during build-first mode:

- prose perfection;
- historical metadata hygiene;
- documentation cross-reference nits;
- duplicated review wording;
- non-executable record-honesty defects that do not change authority;
- security/provenance hardening that does not invalidate functional correctness and is not required for the current local development boundary.

### Cycle-3 refinement

Adversarial/security findings remain recorded, but—as in the improved SAFE method—are **deferred rather than functional-completion blockers** unless they cross a hard boundary.

---

## Cycle 4 — Architecture & Integration

### Recommended architectural target

Create a **development vertical-slice integration line**, separate from production/promotion claims.

Conceptual dataflow:

```
local dev/synthetic source
  -> Gate-0 inventory/source identity
  -> persistent local semantic index/search
  -> ranked useful-moment candidates
  -> Gate-3 source-native refinement / PTS evidence
  -> human/editorial selection
  -> versioned edit plan
  -> local render adapter
  -> technical/editorial QC
  -> development receipt
```

Gate 1 and Gate 2 should support this line, not block its existence.

### Gate 1 role during build-first mode

Use an already-existing local development representation as a **provisional development arm**.

Do not claim:
- winner;
- promotion;
- production choice.

Gate-1 real benchmark can occur later when it changes an actual decision.

### Gate 2 role during build-first mode

Do not add reliability/scale mechanisms speculatively.

Reuse existing measurement/fault machinery where helpful.

Wait until the integrated vertical slice produces measured workload/failure evidence before adding more scale infrastructure.

### Gate 3 role

The existing functional prototype is a high-value asset.

Prefer adaptation/integration over reopening Gate-3 auditing.

### Cycle-4 refinement

The project should optimize for the first **usable integrated command/workflow**, not the next independently perfect Gate artifact.

---

## Cycle 5 — Repository & Operational Readiness

### Codex execution topology

The owner's intended Codex mode is compatible with context-efficient execution:

**Main Codex agent**
- role: orchestrator/integrator/adjudicator only;
- model: Luna Medium;
- avoid substantive implementation in the main context.

**Children**
- Luna Medium only;
- isolated clean context;
- task-specific file pointers;
- no inherited giant chat history;
- implementation/review done in children.

### Prompt transport

Use:

`short Codex Goal -> immutable GitHub task packet -> on-demand source reads -> subagents`.

Do not paste the same governance boilerplate in every Goal.

### Superpowers routing

Reference the existing plugin skills directly in each Goal/task where they apply.

Examples:

Planning/debugging Goal:
- `systematic-debugging`
- `writing-plans`
- `dispatching-parallel-agents`
- `verification-before-completion`

Implementation Goal:
- `subagent-driven-development`
- `test-driven-development`
- `systematic-debugging`
- `requesting-code-review`
- `verification-before-completion`

No custom Superpowers skill is required.

### Documentation budget

Recommended during build-first mode:

**Keep**
- one immutable task packet per Goal;
- Git commits;
- tests;
- one compact progress/decision ledger;
- one deferred-hardening ledger.

**Stop generating by default**
- separate multi-hundred-line memo per reviewer;
- repeated certification closeouts;
- state-reconciliation documents after every small turn;
- duplicate explanation of already-governing repository rules.

Detailed evidence is added only when a real blocker or hard-boundary decision needs it.

### Cycle-5 refinement

Repository state should make executable progress visible.

A future integration branch should be measured primarily by:
- changed product/test files;
- passing executable tests;
- working end-to-end milestones;
not by document count.

---

## Cycle 6 — Claim Calibration & Final Usability

### Honest claim during build-first mode

Allowed claim:

`DEVELOPMENT_VERTICAL_SLICE_FUNCTIONAL`

when the integrated local/synthetic workflow actually runs end-to-end.

Not allowed merely from build-first work:

- Gate PASS;
- production ready;
- archive-safe;
- provider-safe;
- scale-ready;
- protected-media validated;
- frame-perfect editing on all source types.

### Deferred hardening checkpoint

Formal certification/release-hardening should return only when one of the following triggers fires:

1. **First protected/archive-media execution**.
2. **First provider/cloud/network-enabled execution**.
3. **First irreversible/destructive source mutation path**.
4. **First real-media edit/export operation whose output will be operationally relied upon**.
5. **Gate promotion or production-ready claim**.
6. **Canonical-main release/integration milestone where the owner wants a stable release baseline**.
7. **Three failed fixes in the same load-bearing area**, indicating the architecture itself may be wrong.
8. **An end-to-end test cannot be made truthful without contradicting a frozen higher-authority invariant**.

Absent one of those triggers, no formal certification wave is required.

### Final refined strategy

Use the rest of development to build and integrate first.

Run one consolidated hardening/certification pass near the end, over the **working system**, instead of repeatedly certifying intermediate prose.

---

# 6. Three candidate operating models

## Option A — "Current process, but fewer reviews"

Keep existing gate/spec/freeze/certifier architecture but reduce each review wave.

### Advantages

- minimal process-rule change;
- strongest continuity with current records.

### Disadvantages

- still optimizes for artifact assurance;
- still generates repeated docs;
- still risks prose findings resetting work;
- does not address branch fragmentation.

### Disposition

**Rejected as primary strategy.**

It treats symptoms, not root cause.

---

## Option B — Throughput-First Functional Completion Mode

**Recommended.**

Key rules:

1. Certified Revision-7 Gate-0 spec is frozen and not reopened absent runtime falsification.
2. Formal certification waves are suspended during ordinary development.
3. A concise executable plan/task packet is enough; do not create another 4,000+ line plan.
4. Codex main is orchestrator only; Luna-Medium children do substantive work.
5. TDD + targeted regression + milestone E2E smoke replace formal certification as the day-to-day quality loop.
6. Functional code integration is prioritized over Gate promotion.
7. Gate 1/2/3 development assets may be integrated provisionally without claiming promotion/winner/production.
8. One deferred-hardening ledger preserves known non-blocking flaws.
9. Formal hardening/certification resumes only on the explicit trigger list in Cycle 6.
10. Documentation output is capped to what is required for durable task execution and important decisions.

### Advantages

- directly optimizes for executable product progress;
- preserves hard safety/authority boundaries;
- uses existing code rather than reopening architecture;
- context-efficient for Codex;
- converts reviews into code-quality tools instead of project-stopping ceremonies.

### Disadvantages

- deferred debt accumulates;
- intermediate branches may contain known rough edges;
- later hardening pass may be substantial;
- development-only behavior must not be mistaken for Gate promotion.

### Disposition

**Recommended.**

---

## Option C — Prototype-first, almost no process

Create one broad integration branch and let Codex implement until the whole workflow appears to work, backfilling tests/docs later.

### Advantages

- fastest visible demo;
- minimal planning overhead.

### Disadvantages

- high hidden-rework risk;
- easiest way to violate exact PTS/evidence invariants;
- debugging integrated failures becomes harder;
- future hardening debt can become larger than the time saved.

### Disposition

**Rejected.**

The owner asked for fast progress, not sloppy progress.

---

# 7. Proposed product-completion roadmap under Option B

This is an architectural roadmap, not implementation authorization.

## Milestone F0 — Process switch and integration surface

Goal:
- establish build-first operating mode;
- create one integration line/task packet system;
- park formal certification.

Output:
- no product claim yet.

## Milestone F1 — Searchable local archive development slice

Connect:

inventory/source identity
+
persistent local semantic index
+
natural-language query
+
ranked candidate output.

Success is executable behavior, not benchmark promotion.

## Milestone F2 — Deterministic candidate refinement

Take a candidate and produce:

- source-native PTS/timebase evidence;
- refined in/out candidate interval;
- handles;
- attribution to source identity.

No semantic timestamp is accepted as an exact cut.

## Milestone F3 — Human decision -> edit plan -> render/QC

Reuse Gate-3 functional work to complete:

candidate
-> human/editorial choice
-> versioned edit plan
-> local render
-> QC
-> receipt.

Use synthetic/development media until real-media authorization exists.

## Milestone F4 — One user-facing end-to-end workflow

Target user experience:

> "Find children doing ballet with occasional instructor appearance, energetic/aesthetic; prepare candidate material / rough cut."

The development system should:
- retrieve;
- refine;
- assemble an editable/inspectable plan;
- render a preview;
- expose provenance/QC;
- permit human correction.

This is the project's most important "it works" milestone.

## Milestone F5 — Measured reliability/scale only where actual evidence requires it

Apply Gate-2 mechanisms to measured bottlenecks/failures.

Do not pre-build queue/scheduler/cache/infrastructure without evidence.

## Milestone F6 — Consolidated hardening checkpoint

Only after the development vertical slice is substantially complete:

- reconcile deferred findings;
- run broad regression;
- run one adversarial review;
- decide which Gate claims/promotions are actually needed;
- authorize real/protected archive smoke separately;
- prepare canonical release/integration.

---

# 8. New progress metric

Stop using document/certification activity as a proxy for progress.

Track three separate percentages:

## A. Functional component readiness

How much necessary capability exists somewhere in verified code?

Current rough interpretation:
**materially > integrated readiness** because Gate 1/2/3 and persistent-index code already exist off-main.

## B. Integrated user-workflow readiness

How much of the target end-to-end workflow is connected and runnable from one development surface?

Current state:
**low**, because the major components are fragmented across branches.

## C. Release / hardening readiness

How much has been tested under real/protected workload and release constraints?

Current state:
**low / largely NOT_OBSERVED**.

The owner-visible dashboard should prioritize **B**, because that best matches "are we actually getting closer to using the product?"

---

# 9. Process rules proposed for the future governing amendment

If the owner approves Option B, a later short governing amendment should encode:

### 9.1 Certification moratorium

`FORMAL_CERTIFICATION_DEFAULT = OFF`

during build-first development.

Certification resumes only on Cycle-6 hard triggers.

### 9.2 Documentation cap

A Goal may create only:
- its task packet;
- product/test changes;
- one compact progress/decision record;
- deferred-hardening entries when needed.

Additional review documents require a concrete reason.

### 9.3 Reviewer blocking policy

Review findings are classified:

- `BLOCKING_FUNCTIONAL`
- `BLOCKING_HARD_BOUNDARY`
- `DEFERRED_HARDENING`
- `NIT`

Only the first two stop the Goal.

### 9.4 No review of review of review

A reviewer memo is never itself sent into a certification wave.

Review evidence is consumed by implementation/debugging.

### 9.5 Milestone-level broad review only

One whole-branch review per functional milestone.

No spec/prose certification wave unless a hard trigger fires.

### 9.6 Codex context budget

Main orchestrator reads:
- task packet;
- governing concise authority;
- child compact handoffs.

Children read only their task-relevant source/spec slices.

### 9.7 Luna Medium everywhere for Codex

Main:
`gpt-5.6-luna / medium`

Children:
`gpt-5.6-luna / medium`

Unknown/alternate effective model:
block that child rather than silently change model.

---

# 10. Rejected alternatives preserved

## R-A — delete all quality checks

Rejected because the project depends on:
- exact PTS/timebase discipline;
- source immutability;
- local/network boundaries;
- reproducible edit attribution.

No-review development would make later debugging expensive.

## R-B — keep certification but change the name

Rejected because naming does not solve the cost structure.

## R-C — finish every Gate serially before integration

Rejected for development mode.

Promotion claims can remain gated, but reversible integration can overlap.

## R-D — merge every experimental branch straight into main immediately

Rejected.

An integration line should first reconcile interfaces and pass end-to-end tests.

## R-E — custom Superpowers project skill to encode the workflow

Rejected for now.

Existing Superpowers skills already exist in Codex; the project-specific workflow belongs in repository process/task packets rather than a custom skill.

---

# 11. Reconsideration triggers

Reconsider the throughput-first design only if one of these occurs:

1. integration creates repeated source corruption or provenance loss;
2. three root-cause-confirmed fixes in one subsystem fail;
3. branch integration proves the current contracts genuinely incompatible;
4. protected/archive execution is requested;
5. provider/cloud/network execution is requested;
6. real-media output will be operationally relied upon;
7. canonical release/promotion is requested;
8. a hard security/authorization boundary cannot be enforced with ordinary tests.

Do **not** reconsider merely because a reviewer finds prose hygiene issues.

---

# 12. Recommended decision

Adopt **Option B — Throughput-First Functional Completion Mode**.

The most important behavioral change is:

> From now until the consolidated hardening checkpoint, success is measured by executable end-to-end milestones and tests, not by the number of certified intermediate artifacts.

The immediate post-approval work should be:

1. write one short governing process amendment (not a multi-wave certification target);
2. create the Codex task-packet / short-Goal mechanism;
3. stop the failed 4,763-line Plan-R2 rewrite from becoming another meta-project;
4. replace it with a concise executable integration plan derived from the certified design + known PB-1…PB-12 hazards;
5. start product implementation through Codex subagent-driven development;
6. aim first for the integrated local development vertical slice.

---

# 13. Approval boundary

This document records brainstorming and SAFE refinement only.

It does **not** authorize:
- product/runtime implementation;
- protected/archive media;
- live provider/network;
- build/sign/live Stage-B probe;
- real-media edit/export;
- Gate promotion;
- destructive Git;
- canonical-main writes.

If the owner approves Option B, the next architectural artifact should be a **short** governing process amendment plus a concise implementation/integration plan, after which execution can move to Codex.
