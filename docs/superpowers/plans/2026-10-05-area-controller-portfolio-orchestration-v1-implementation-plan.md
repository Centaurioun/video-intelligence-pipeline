# Area-Controller Portfolio Orchestration v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for the docs/control-plane rollout. Product implementation is not part of this plan.

**Goal:** Install the repository-side control plane for autonomous B-AUX, C, and E Main Controllers and produce three compact Goal packages that let the user start those controllers with one short prompt each.

**Architecture:** The rollout is docs/control-plane only. It creates immutable message/state/seam contracts, repository-source role profiles, area-controller runtime policy, first-wave Goal packages, and deferred activation records for D/F/G. Area controllers themselves later spawn Luna Medium workers to perform product work; this plan does not implement B/C/E product tasks or mutate canonical Remaining-Work authority.

**Tech Stack:** Markdown, JSON Schema, TOML role templates, Git/GitHub, existing VIP Remaining-Work Atlas/controller evidence, Codex multi-agent primitives.

**Spec:** `docs/superpowers/specs/2026-10-05-area-controller-portfolio-orchestration-v1-design.md`

## Global Constraints

- No product source, product test, or product schema modification.
- No mutation of `.orchestration/remaining-work/atlas/**`, `.orchestration/remaining-work/controller-state.json`, canonical registry, or authoritative Remaining-Work refs.
- No protected/archive media, model download/change, provider/cloud execution, production render/export, or Gate promotion.
- No destructive Git.
- Area coordination refs are non-authoritative and single-writer.
- Requests/responses/seam packets are immutable events.
- Natural hard dependencies use state observation, not cross-controller commands.
- Main Controllers run Luna High; controller-created workers/helpers request Luna Medium.
- Same-worker recovery is not a correctness requirement; durable task packets/receipts/ledgers are.
- B05 primary remains VERIFIED/adopted and is not reopened by B-AUX.
- Routine Superpowers methodology transitions for this orchestration initiative are pre-approved, but substantive authority widening is not.
- The first live wave is exactly B-AUX, C, E.
- D/F/G are not started by this plan.

## Review Focus

1. **Shared-writer regression:** no schema/policy may require two controllers to edit the same coordination file/ref.
2. **Authority confusion:** area state must never be described as canonical Atlas/controller authority.
3. **Silent seam skipping:** deferred overlap must produce a structured seam packet and non-COMPLETE terminal status.
4. **Dependency chatter:** natural waits must not create PROBLEM_HANDOFF messages.
5. **Goal overreach:** B-AUX/C/E Goal packages must not implicitly authorize protected work, Gate promotion, shared Atlas writes, or canonical-main integration.

---

### Task 1: Create coordination runtime contracts

**Files:**
- Create: `.orchestration/area-control/_schemas/area-message-v1.schema.json`
- Create: `.orchestration/area-control/_schemas/area-state-v1.schema.json`
- Create: `.orchestration/area-control/_schemas/deferred-seam-v1.schema.json`
- Create: `.orchestration/area-control/_schemas/area-receipt-v1.schema.json`
- Create: `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`

**Interfaces:**
- Consumes: approved v1 design.
- Produces: machine-readable event/state contracts and one human-readable runtime policy used by every area Goal.

- [ ] **Step 1: Define immutable `area-message-v1` schema**

Require:
- schema_version;
- request/response ID;
- from/to area;
- type in `PROBLEM_HANDOFF|CONTRACT_QUERY|SHARED_SEAM|MILESTONE_NOTICE|RESPONSE`;
- source controller SHA/ref;
- blocking boolean where applicable;
- evidence refs;
- requested outcome or response disposition;
- forbidden scope;
- immutable-event semantics documented in description.

Reject a mutable shared `status` lifecycle field for requests.

Expected: request closure is represented by a separate response event.

- [ ] **Step 2: Define `area-state-v1` schema**

Require:
- area;
- controller generation;
- coordination ref;
- last reconciled project authority refs;
- area status enum:
  `RUNNING|AREA_COMPLETE|MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS|WAITING_EXTERNAL_DEPENDENCY|OWNER_ACTION_REQUIRED|AREA_BLOCKED_INTERNAL`;
- active tasks;
- dependency waits;
- open outbound request IDs;
- open seam IDs;
- latest receipts;
- timestamps/evidence references that are observational, not authority.

Expected: schema states explicitly that area state is operational, non-authoritative project state.

- [ ] **Step 3: Define `deferred-seam-v1` schema**

Require:
- seam ID;
- affected areas;
- conflict dimensions;
- exact paths/contracts/authority surfaces;
- candidate/base SHAs where available;
- blocking scope;
- independent work still allowed;
- tests/requalification requirements;
- forbidden scope;
- seam-controller recommendation.

Expected: a seam cannot be closed by simply marking a boolean; resolution evidence is external/append-only.

- [ ] **Step 4: Define `area-receipt-v1` schema**

Require:
- area;
- task packet ID;
- worker/candidate/evidence identity;
- verification/review disposition;
- write-domain audit;
- produced/consumed contracts;
- problems;
- unlocks;
- cross-area requests/seams emitted;
- user intervention count.

- [ ] **Step 5: Write runtime policy**

Document:
- single-writer coordination refs;
- non-authoritative semantics;
- bounded reconciliation checkpoints;
- ownership classes;
- four conflict dimensions;
- immutable outbox protocol;
- restartability;
- model routing;
- terminal area statuses;
- shared Atlas/controller serialization.

- [ ] **Step 6: Validate contracts**

Run JSON parsing and JSON-Schema validation with positive and negative fixtures generated in temporary workspace.

Negative cases must include:
- sender editing recipient area identity;
- unsupported message type;
- AREA_COMPLETE with unresolved blocking seam;
- request with mutable lifecycle status;
- seam with no affected area;
- canonical-authority claim in area state.

Expected: positive fixtures pass; negative fixtures fail.

---

### Task 2: Define repository-source Codex role profiles

**Files:**
- Create: `.orchestration/area-control/roles/orchestrator.toml`
- Create: `.orchestration/area-control/roles/explorer.toml`
- Create: `.orchestration/area-control/roles/implementer.toml`
- Create: `.orchestration/area-control/roles/verifier.toml`
- Create: `.orchestration/area-control/roles/reviewer.toml`
- Create: `.orchestration/area-control/roles/reconciler.toml`
- Create: `.orchestration/area-control/roles/README.md`

**Interfaces:**
- Consumes: runtime policy.
- Produces: versioned role-source templates from which active Codex custom-agent files may be installed/configured after the controller detects the current harness.

- [ ] **Step 1: Define role-source format**

Role TOML files are repository authority/source templates, not an assertion that project-local `.codex/agents` is natively loaded.

Each role defines:
- role purpose;
- allowed write/read behavior;
- required Superpowers routing;
- output contract;
- worker model policy as symbolic `Luna / Medium` unless a verified runtime identifier is available at installation time.

- [ ] **Step 2: Define `orchestrator` and `reconciler`**

`orchestrator`:
- ordinarily no product writes;
- computes frontier;
- dispatches;
- reads receipts;
- emits requests/seams;
- High controller context is not duplicated into workers.

`reconciler`:
- read-only comparison of area state, worker evidence, other area refs, and current accepted project authority.

- [ ] **Step 3: Define `implementer`, `verifier`, `reviewer`, `explorer`**

`implementer`: exclusive bounded writer, TDD, isolated worktree.

`verifier`: exact-candidate verify-only; no repair while verifying.

`reviewer`: independent diff/spec/receipt review; no product mutation.

`explorer`: read-only discovery/evidence.

- [ ] **Step 4: Document runtime installation rule**

A Main Controller:
1. inspects actual Codex custom-agent support/allowlist;
2. maps repository role source to supported runtime config;
3. uses Luna Medium for worker roles;
4. records any unsupported field;
5. must not silently install guessed model identifiers.

Expected: repository remains portable across Codex builds.

---

### Task 3: Create first-wave area Goal packages

**Files:**
- Create: `.orchestration/area-control/goals/B-AUX-GOAL.md`
- Create: `.orchestration/area-control/goals/C-GOAL.md`
- Create: `.orchestration/area-control/goals/E-GOAL.md`
- Create: `.orchestration/area-control/goals/activation-manifest.json`

**Interfaces:**
- Consumes: approved design, runtime policy, current authoritative project state.
- Produces: exact repository-backed goals for the three pinned Luna High Main Controllers and later activation gates for D/F/G.

- [ ] **Step 1: Write common Goal contract**

Every Goal package requires the controller to:
- fresh-fetch before acting;
- identify current accepted authority rather than trust cached state;
- bootstrap/use only its own non-authoritative coordination ref;
- install/use supported custom worker roles or equivalent explicit worker prompts;
- request Luna Medium on all workers;
- use rolling-frontier scheduling;
- use systematic debugging and bounded remediation inside authority;
- emit immutable cross-area events;
- defer shared seams;
- avoid shared Atlas/controller writes;
- stop only in one defined terminal area state.

- [ ] **Step 2: Write B-AUX Goal**

Purpose:
advance the B05-adjacent portfolio without reopening B05 primary.

Current known workstreams to discover/reconcile from repository, not blindly assume:
- Manifest-v2 continuation after repaired F3 VERIFIED_PASS, including T4 and later identity/admission boundaries;
- processor-binding contract amendments;
- candidate-identity readiness;
- trust/license T4 dependency reconciliation;
- B-Minimal+ P0a controller-authority blocker and subsequent plan path.

Rules:
- treat B-Minimal+ P0a as a separate blocked architecture lane until authority is resolved;
- do not invent candidate-224 identity;
- do not perform protected/provider/model work;
- parallelize independent audits/implementation only where write domains do not conflict;
- produce OWNER_ACTION_REQUIRED only for substantive unresolved architecture/authority choices.

- [ ] **Step 3: Write C Goal**

Purpose:
advance `C03 -> C04 -> C05` to maximum authorized verified state.

Known baseline:
- C03 Task3+Task4 v1.0.2 conformance evidence exists;
- full C03 is not yet complete;
- C04 requires full C03;
- C05 requires C04; B05 side of C05 is already satisfied.

Rules:
- fresh-verify these statements;
- identify/complete remaining C03 work before C04;
- detect C/D `src/vip_fvs/cli.py` overlap or any newer file/contract overlap as a seam if D becomes active;
- no C04 launch on partial C03;
- no C05 launch on partial C04.

- [ ] **Step 4: Write E Goal**

Purpose:
advance `E02 -> E03 -> E04 -> E05` to maximum authorized verified state.

Known baseline:
- Atlas/progress recorded E02 READY at the design baseline;
- recent run evidence also exposed an E02 readiness/closure inconsistency;
- E03 is DIRTY_BY_CONTRACT_DELTA;
- B-Minimal+ E02-vNext is a separate authority stream and must not be conflated with ordinary E execution.

Rules:
- reconcile the E02 current-state inconsistency before writer dispatch;
- only use exact current authority after reconciliation;
- bind E03 to actual accepted E02 outputs, not proposed fingerprints;
- E04 uses generated/synthetic non-production boundaries;
- E05 follows exact E04 completion;
- no protected/archive execution or production render/export.

- [ ] **Step 5: Write activation manifest**

Initial:
- B-AUX = ACTIVE_WAVE_1
- C = ACTIVE_WAVE_1
- E = ACTIVE_WAVE_1
- D = DEFERRED_UPSTREAM
- F = DEFERRED_UPSTREAM
- G = DEFERRED_CONVERGENCE

Activation checks:
- D: activate when exact current D prerequisites make implementation useful; current design expectation includes C05 dependency but controller must fresh-check Atlas.
- F: activate when exact F02 prerequisites are satisfied; current design expectation includes C04 + E05 + F01.
- G: activate when exact G01 upstream roots are complete/accepted.

---

### Task 4: Bootstrap first-wave coordination structures

**Files:**
- Create on each future area coordination ref:
  - `.orchestration/area-control/<AREA>/state.json`
  - `.orchestration/area-control/<AREA>/ledger/.gitkeep`
  - `.orchestration/area-control/<AREA>/outbox/.gitkeep`
  - `.orchestration/area-control/<AREA>/receipts/.gitkeep`
  - `.orchestration/area-control/<AREA>/deferred-seams/.gitkeep`
- Create: `.orchestration/area-control/BOOTSTRAP.md`

**Interfaces:**
- Consumes: schemas + Goal packages.
- Produces: exact bootstrap procedure executed by each Main Controller on first launch.

- [ ] **Step 1: Define bootstrap procedure**

Each Main Controller:
1. fetches current remote refs;
2. verifies its area ref does not have an active writer;
3. if absent, creates its own coordination ref non-force from a recorded current accepted root;
4. if present, validates exact expected head + ledger generation before continuing;
5. creates only its own area subtree;
6. never treats that ref as project authority.

- [ ] **Step 2: Define initial area state**

Initial state records:
- `RUNNING`;
- controller generation ID;
- area goal path;
- current accepted authority refs observed;
- no active tasks until fresh reconciliation;
- no open request/seam IDs.

- [ ] **Step 3: Define restart handoff**

A replacement Main Controller must prove old writer quiescence before assuming the ref.

Because v1 does not yet have a globally trusted remote CAS protocol, bootstrap documentation must fail closed on ambiguous concurrent-writer ownership and surface OWNER_ACTION_REQUIRED rather than invent a lock.

---

### Task 5: Verify rollout package and publish three compact startup prompts

**Files:**
- Create: `docs/agent-runs/run-20261005-area-controller-v1-rollout/verification.md`
- Create: `docs/agent-runs/run-20261005-area-controller-v1-rollout/receipt.json`

**Interfaces:**
- Consumes: Tasks 1-4.
- Produces: reviewed rollout package and three user-facing compact Main Controller prompts.

- [ ] **Step 1: Static validation**

Verify:
- all JSON/TOML/Markdown parse where applicable;
- no product/shared-authority files changed;
- Goal packages reference existing authority paths;
- no role grants hidden shared writes;
- no unsupported claim that repo-local role TOML is automatically loaded by Codex.

- [ ] **Step 2: Cross-goal conflict audit**

Compare B-AUX/C/E:
- write domains;
- consumed/produced contracts;
- shared authority;
- known seams.

Expected:
- no planned concurrent shared Atlas/controller writer;
- cross-area conflicts are read-only/deferred-seam until separately resolved.

- [ ] **Step 3: Six-Cycle refinement**

1. minimize human routing;
2. remove repeated prompt boilerplate;
3. ensure coordination refs remain non-authoritative;
4. verify restart without same-thread dependence;
5. verify dependency waits do not create chatter;
6. verify Wave-1 controllers have enough independent work to justify High contexts.

- [ ] **Step 4: Fresh review**

Use requesting-code-review against:
- approved design;
- this plan;
- all rollout artifacts.

Critical/Important findings must be remediated inside docs/control-plane scope before handoff.

- [ ] **Step 5: Produce three compact startup prompts**

Each prompt should contain only:
- role name;
- repository URL;
- current rollout/ref pointer;
- exact Goal file path;
- controller model policy (Luna High);
- worker policy (Luna Medium);
- instruction to execute autonomously until an area terminal state.

Do not repeat global project rules already in repository authority.

## Six-Cycle Plan Refinement

### Cycle 1 — Scope
Only orchestration control-plane rollout; no product implementation.

### Cycle 2 — Reuse
Global policy lives once; Goal prompts reference it rather than duplicate it.

### Cycle 3 — Ownership
Per-area refs/subtrees preserve one writer; shared authority remains separate.

### Cycle 4 — Recovery
Workers/controllers resume from durable Git state, not conversation identity.

### Cycle 5 — Coordination
Dependency waits are observations; defect/query/seam events are immutable messages.

### Cycle 6 — Launch economy
Only B-AUX/C/E are started now; D/F/G activation is event/dependency-driven.
