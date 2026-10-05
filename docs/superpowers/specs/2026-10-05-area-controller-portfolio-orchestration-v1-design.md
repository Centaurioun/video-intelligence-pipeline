# Area-Controller Portfolio Orchestration v1 — Design

**Date:** 2026-10-05  
**Status:** APPROVED; WAVE-1 CONTROL-PLANE ROLLOUT AUTHORIZED  
**Parent direction:** `docs/decisions/2026-10-05-goal-oriented-codex-orchestration-direction.md`  
**Pilot evidence:** `experiment/goal-oriented-codex-orchestration-pilot-20261005@bdb8b05ed12eeed80f7a3643f07332be2e03d191`

## 1. Intent

Replace the user's manual prompt/receipt routing with a durable portfolio of autonomous area controllers.

Each area controller owns one bounded project lane, advances that lane to the maximum currently authorized verified state, and delegates bounded work to Luna Medium workers while remaining a Luna High controller.

The design must:
- reduce Yusuf's routine orchestration work;
- preserve exclusive writer ownership;
- preserve current project authority and gate discipline;
- allow independent areas to advance concurrently;
- avoid direct controller-to-controller coupling as a correctness dependency;
- survive controller/worker restart or replacement;
- convert cross-area conflicts into explicit durable seam work rather than hidden merge conflicts.

## 2. Pilot findings that govern v1

The capability pilot established:

- peer/top-level worker creation: **SUPPORTED**;
- native subagents: **SUPPORTED**;
- parallel dispatch: **SUPPORTED**;
- file-backed worker reports: **WORKING**;
- user relay requirement: **0 interventions**;
- same-worker recovery: **NOT RELIABLY AVAILABLE IN THE PILOT** because async creation returned unresolved client-thread handles;
- effective worker model/reasoning observation: **NOT OBSERVED BY THE HARNESS**;
- requested worker routing to Luna Medium: supported by the creation interface and observed by the user UI, but not machine-verifiable in the pilot receipt.

Therefore v1 does not require same-worker continuation for correctness.

Workers and area-controller generations must be restartable from Git-backed state.

## 3. Controller hierarchy

v1 uses three levels.

### 3.1 User / owner

Yusuf handles only substantive owner decisions:
- new architecture/spec authority;
- protected/archive media;
- model acquisition/change;
- provider/cloud execution;
- production render/export;
- Gate promotion;
- destructive Git;
- unresolved cross-area authority conflict;
- other explicit project authority widening.

Routine Superpowers methodology transitions for this orchestration initiative remain pre-approved.

### 3.2 Area Controller

One persistent/pinned Luna High controller per active area.

Initial area identities:

- `B-AUX` — B05-adjacent Manifest-v2, processor-binding, candidate-identity, trust/license, and B-Minimal+ related work that is not the already-closed B05 primary node.
- `C` — H3-C03 → H3-C04 → H3-C05.
- `D` — D lane, activated when its hard upstream dependencies permit useful advancement.
- `E` — H3-E02 → H3-E03 → H3-E04 → H3-E05.
- `F` — F lane, activated when C/E dependencies permit useful advancement.
- `G` — final convergence/integration lane, not an early execution controller.

Area controllers do not normally write product code.

They:
- read the repository and current authority;
- compute local dependency-safe frontier;
- generate bounded task packets;
- create Luna Medium workers/verifiers/reviewers;
- reconcile receipts;
- decide bounded technical rulings;
- quarantine shared seams;
- publish area checkpoints;
- stop only when complete, maximally advanced, or at a genuine owner boundary.

### 3.3 Worker

Workers are Luna Medium by default.

A writer worker owns:
- one bounded task;
- one isolated worktree;
- one explicit write domain.

Nested child agents are read-only by default.

Workers are disposable and restartable. Their conversational context is not authoritative project state.

## 4. Model routing policy

- Area Controller: Luna High.
- Implementation worker: Luna Medium.
- Explorer: Luna Medium.
- Verifier: Luna Medium unless a later role policy explicitly requires High.
- Reviewer: Luna Medium by default; controller may perform final cross-area judgment at High.
- Nested helper: Luna Medium.

Every spawn sets model and reasoning effort explicitly when the active harness supports it.

Observed model/reasoning is recorded when available. Unobservable routing must not be misreported as observed compliance.

## 5. Area Goal semantics

Every active area controller receives the same abstract goal form:

> Advance AREA to the maximum currently authorized verified state without violating dependency, contract, write-ownership, or project-authority boundaries.

The controller does not interpret "finish the area" as permission to bypass blocked dependencies.

Terminal area states are:

### `AREA_COMPLETE`

All current-scope nodes assigned to the area are exact-verified/adopted as required, with no open blocking seam.

### `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`

Every dependency-safe, exclusively owned task currently possible has been completed, but one or more cross-area seams or external dependencies prevent full area completion.

This is a successful bounded controller outcome, not a project-completion claim.

### `WAITING_EXTERNAL_DEPENDENCY`

No useful executable or read-only preparation remains and the next transition requires another area to advance.

### `OWNER_ACTION_REQUIRED`

A substantive authority decision is required.

### `AREA_BLOCKED_INTERNAL`

A technical failure remains inside the area's own authority after bounded remediation/debugging has been exhausted.

## 6. Ownership classes

Before any write task, the area controller classifies involved paths/contracts.

### 6.1 `EXCLUSIVE`

Owned by this area for the current task.

The area may implement, test, review, and verify it.

### 6.2 `READ_ONLY_SHARED`

Shared or externally owned material that this area may inspect but does not need to modify.

### 6.3 `DEFERRED_SEAM`

A path, contract, or authority surface whose required change overlaps another controller's ownership or changes another area's assumptions.

The area controller must not silently skip it and then claim completion.

It creates a durable seam packet and continues other dependency-safe work.

## 7. Conflict dimensions

Controllers must check four conflict classes before dispatching writers:

1. **File overlap** — same tracked path or intentionally coupled file set.
2. **Contract overlap** — one area proposes a produced/consumed contract change affecting another.
3. **Dependency overlap** — another area must produce an exact accepted predecessor before this area can proceed.
4. **Authority overlap** — shared Atlas/controller/registry/convergence authority would require more than one concurrent writer.

File overlap alone is not sufficient.

## 8. Natural dependency handling

Natural dependencies do not require controller-to-controller requests.

Example:

`F02` waits on `C04` and `E05`.

F records a local dependency wait and observes accepted Git/controller state.

It must not send C/E an instruction merely because they are predecessors.

When the dependency becomes exact and accepted, a later F generation re-runs launch reconciliation and proceeds.

Dependency observation is preferred to coordination chatter.

## 9. Inter-controller coordination protocol

Direct independent-thread messaging is not a correctness requirement in v1.

Coordination authority is Git-backed and asynchronous.

### 9.1 Message types

Only four request classes are required in v1:

- `PROBLEM_HANDOFF` — one area discovers an apparent defect owned by another area.
- `CONTRACT_QUERY` — one area needs bounded clarification/evidence from another area about a contract it owns.
- `SHARED_SEAM` — two or more areas require incompatible or jointly governed changes.
- `MILESTONE_NOTICE` — optional informational notice that an accepted milestone relevant to another area now exists; recipients must still verify current state independently.

Natural hard-dependency waits are not messages.

### 9.2 Single-writer coordination refs

Each area has one controller-owned coordination ref:

- `controller/area/B-AUX`
- `controller/area/C`
- `controller/area/D`
- `controller/area/E`
- `controller/area/F`
- later `controller/area/G`

Each ref is written by exactly one area controller generation at a time.

Other controllers fetch/read these refs only.

No shared mailbox branch exists.

### 9.3 Coordination refs are non-authoritative

Area coordination refs are operational ledgers only.

They are never:
- canonical main;
- the shared Remaining-Work controller root;
- an Atlas authority root;
- a product integration branch;
- a source of truth for another area's accepted candidate.

At creation, an area coordination ref may be based on the latest accepted shared-controller root for convenience, but subsequent authoritative reads always resolve explicit current repository/controller refs.

Area coordination refs are not merged into each other.

A stale area coordination ref does not make its cached project view authoritative; the controller must fresh-fetch current project authority at each reconciliation checkpoint.

A restarted controller may continue its own area ref only after confirming the previous writer is quiescent and the exact expected head matches its recovered ledger.

### 9.4 Repository layout

Each coordination ref uses:

```text
.orchestration/area-control/<AREA>/
  state.json
  ledger/
  outbox/
  receipts/
  deferred-seams/
```

Only AREA writes its own subtree on its own coordination ref.

### 9.5 Immutable request files

Example:

`.orchestration/area-control/F/outbox/REQ-20261005-F-D-0004.json`

Required fields:

```json
{
  "schema_version": "area-message-v1",
  "request_id": "REQ-20261005-F-D-0004",
  "from_area": "F",
  "to_area": "D",
  "type": "PROBLEM_HANDOFF",
  "created_from_controller_sha": "...",
  "blocking": true,
  "subject": "...",
  "evidence_refs": ["..."],
  "requested_outcome": "...",
  "forbidden_scope": ["..."]
}
```

Request files are immutable after commit.

### 9.6 Responses

Recipient never edits sender files.

D responds on its own ref:

`.orchestration/area-control/D/outbox/RESP-20261005-D-F-0004.json`

Required fields include:
- response ID;
- `in_reply_to`;
- responder area;
- disposition;
- evidence refs;
- accepted/rejected ownership finding;
- next action.

Request closure is derived from immutable request/response events, not a shared mutable status field.

## 9.7 Coordination checkpoints

Controllers do not continuously poll.

They inspect external area refs and current accepted project state at bounded reconciliation checkpoints, including:
- before dispatching a new writer;
- after a worker/verifier terminal receipt;
- before declaring a dependency wait;
- before resuming after a recorded dependency wait;
- before creating or closing a seam request;
- before any area-terminal status.

Live direct-thread notification may later accelerate these checkpoints, but it cannot replace Git verification.

## 10. Shared seam lifecycle

When an area detects `SHARED_SEAM`:

1. freeze only the conflicting write scope;
2. record exact candidate/base/contract evidence;
3. create immutable seam packet;
4. continue all independent area work;
5. terminal area status may become `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`;
6. a separate Seam Resolution Controller is launched for that seam;
7. seam controller receives no authority outside the named seam;
8. seam resolution occurs in its own isolated integration worktree;
9. affected areas requalify against the resolved seam before continuing.

No area controller directly merges another area's product branch.

## 11. Seam Controller

A seam controller is temporary and issue-specific.

Naming example:

`SEAM-C-D-001`

It is Luna High.

It may spawn Luna Medium workers.

It consumes:
- both areas' candidate SHAs/trees;
- exact conflicting paths/contracts;
- tests from both sides;
- relevant Frozen Cores/specs;
- seam packet.

It produces:
- one reconciled seam candidate or a bounded rejection;
- exact verification evidence;
- a requalification packet for each affected area.

A seam controller does not become a permanent project authority.

## 12. Worker restart model

Same-thread worker recovery is not required.

Authoritative restart material is:

```text
task packet
+ base SHA/tree
+ worker branch/worktree state
+ progress ledger
+ candidate/evidence commits
+ test results/receipt
```

If a worker disappears or cannot be followed up:
- controller does not reconstruct state from memory;
- controller spawns a replacement Luna Medium worker;
- replacement reads the task packet and durable state;
- replacement continues from the latest verified checkpoint.

The replacement must not silently repeat completed committed work.

## 13. Controller restart model

An area controller generation is also replaceable.

Its authoritative state lives on its area coordination ref.

A new pinned controller reads:
- area `state.json`;
- ledger;
- open outbox requests/responses;
- deferred seams;
- relevant current Atlas/controller state;
- current worker/candidate branches.

It then resumes the Area Goal.

Pinned chats are operational convenience, not authority.

## 14. Shared controller / Atlas authority

Area controllers do not independently mutate the canonical shared Remaining-Work controller/Atlas merely because their local candidate is ready.

Shared authority writes remain serialized under the existing controller rules.

An area controller may produce a verified adoption proposal/handoff.

Exactly one separately authorized shared-controller writer applies accepted state transitions.

The area-controller architecture must not create multiple competing authoritative Atlas roots.

## 15. Initial activation waves

### Wave 1 — activate now

#### `B-AUX MAIN`

Reason:
Substantial independent B-adjacent architecture/evidence work remains:
- Manifest-v2 Task4/Task5 line;
- processor-binding contract;
- candidate identity;
- trust/license;
- B-Minimal+ blocked authority lane.

It must preserve already-verified B05 primary.

#### `C MAIN`

Reason:
C03 Task3+Task4 conformance is established, but full C03 remains incomplete; C04 and C05 are downstream.

This is an active execution spine.

#### `E MAIN`

Reason:
E is the clearest serial execution spine:
`E02 -> E03 -> E04 -> E05`.

It must reconcile the known E02 state inconsistency and preserve the separate B-Minimal+ authority stream.

### Wave 2 — activate on upstream readiness

#### `D MAIN`

Activate when C05 or other exact D prerequisites permit useful execution beyond preparation.

Until then, a long-lived High controller would mostly wait.

#### `F MAIN`

Activate when C04 and E05 prerequisites make F02 meaningfully executable.

F01 is already VERIFIED; F02 is dependency-bound.

### Wave 3 — convergence

#### `G MAIN`

Do not activate as an ordinary early execution controller.

G01 depends on the completed roots A07, B05, C05, D05, E05, F03.

G is the convergence/integration controller after upstream lanes materially close.

## 16. First-wave controller startup policy

The user manually creates/pins exactly three Main Controller chats for v1:

1. `B-AUX MAIN` — Luna High
2. `C MAIN` — Luna High
3. `E MAIN` — Luna High

Each receives a short Goal message pointing to repository authority files.

They spawn Luna Medium workers themselves.

This requires only three initial user actions instead of per-task prompt routing.

## 17. Area controller task generation

Area controllers should not be given dozens of static prompts.

The controller:
1. fetches current repository state;
2. reads area goal/policy;
3. computes frontier;
4. creates bounded task packets in its own coordination branch or worker branch;
5. dispatches workers;
6. reviews/verifies results;
7. records area checkpoint;
8. repeats.

Task packets contain only variable task-specific data.

Repeated global rules remain in repository authority docs/role definitions.

## 18. Permanent custom-agent roles

After v1 design approval, repository-level roles should be defined where the active Codex environment supports them:

- `orchestrator`
- `explorer`
- `implementer`
- `verifier`
- `reviewer`
- `reconciler`

Role definitions must preserve:
- controller High vs worker Medium routing policy;
- one writer per bounded task;
- read-only nested helpers by default;
- Superpowers trigger routing;
- compact file-backed receipts;
- no silent authority widening.

## 19. Progress reporting

Area controllers never invent completion percentages.

Project current-scope progress remains governed by the Remaining-Work weighted progress denominator.

Area status is categorical:
- COMPLETE;
- MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS;
- WAITING_EXTERNAL_DEPENDENCY;
- OWNER_ACTION_REQUIRED;
- AREA_BLOCKED_INTERNAL.

Area completion does not automatically change the project denominator.

## 20. Six-Cycle Iterative Refinement

### Cycle 1 — Remove the human message bus
Area controllers own routine task routing; Yusuf handles only exceptional owner decisions.

### Cycle 2 — Avoid direct-thread correctness dependency
Direct controller chat is optional acceleration only. Git-backed events are authority.

### Cycle 3 — Preserve exclusive writers
Per-area coordination refs and immutable outbox events prevent a new shared-mailbox writer conflict.

### Cycle 4 — Separate dependency from defect
Dependency waits are observed; only real cross-area defects/queries/seams create messages.

### Cycle 5 — Make workers restartable
Same-thread recovery is removed from correctness requirements; Git/task packets carry restart state.

### Cycle 6 — Activate controllers only when useful
Start B-AUX, C, and E now; defer D/F until their hard dependencies open; reserve G for convergence.

## 21. Non-goals

v1 does not:
- solve B-Minimal+ P0a controller-authority semantics;
- permit concurrent shared-Atlas writers;
- permit automatic canonical-main merges;
- permit protected/archive execution;
- permit new provider/cloud calls;
- permit Gate promotion;
- permit production render/export;
- require reliable independent-thread live messaging;
- require permanent background polling.

## 22. Success criteria

v1 is successful when:

1. B-AUX, C, and E can run concurrently without routine user message relay.
2. Each controller generates and dispatches its own bounded worker tasks.
3. Workers are restartable from Git-backed state.
4. Cross-area dependencies do not create unnecessary messages.
5. Cross-area defects/queries create durable immutable requests.
6. Shared conflicts become explicit deferred seam packets.
7. No controller writes another controller's coordination ref.
8. Shared Atlas/controller adoption remains serialized.
9. User intervention is limited to substantive owner decisions and later activation of dependency-blocked area controllers.
10. Final G convergence consumes exact accepted upstream roots, not conversational claims.