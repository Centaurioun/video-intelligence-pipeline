# VIP Area Controller Runtime Policy v1

## Purpose

This policy governs autonomous area controllers introduced by the approved Area-Controller Portfolio Orchestration v1 design.

Area controllers reduce routine human routing while preserving the existing Video Intelligence Pipeline authority, evidence, dependency, and Git-safety rules.

## Authority order

The runtime does not change project authority.

Explicit current user authorization remains above frozen/governing specifications, approved designs/plans, task packets, controller rulings, and child implementation choices.

Area-control branches are operational ledgers only. They are never canonical main, the Remaining-Work controller root, Atlas authority, product integration authority, or evidence that a product candidate was adopted.

## Model policy

- Main Area Controller: Luna, High reasoning.
- Controller-created implementation/exploration/verification/review workers: Luna, Medium reasoning by default.
- Nested helper agents: read-only and Luna Medium by default.

Every spawn sets model and reasoning effort explicitly when supported. The runtime must record requested versus observed routing when observation is available and must not invent a model identifier.

## Worker-mode routing

v1 distinguishes two execution mechanisms.

### Peer/top-level worker thread — REQUIRED for substantial tasks

Use a peer/top-level Codex worker/task/thread, not a native subagent, for any task that:

- writes tracked product/test/schema code;
- owns a candidate branch/worktree;
- produces a candidate SHA/tree;
- performs exact-candidate verification that can gate adoption;
- performs an independent code/spec review whose disposition can gate writer continuation or adoption;
- resolves a cross-area shared seam;
- requires its own restartable lifecycle/receipt beyond a lightweight read-only probe.

Peer workers run Luna Medium.

The controller must use the actual peer/top-level worker creation primitive exposed by the active Codex harness. It must not implement a substantial task inline merely because peer dispatch is inconvenient.

If a project-bound peer creation request returns `create_thread received invalid arguments`:
- do not immediately classify peer creation as unavailable;
- apply the projectless top-level compatibility path in `PEER_WORKER_LIFECYCLE_V2.md`;
- initial projectless creation is bootstrap-only and omits creation-time routing overrides when required by the wrapper;
- substantive work starts only after corrective same-thread routing to requested Luna Medium is sent successfully.

If peer worker creation remains unavailable after the proven compatibility path:
- do not silently substitute a native subagent for a substantial writer/verifier/reviewer;
- record `PEER_THREAD_DISPATCH_BLOCKED`;
- continue only dependency-safe read-only/helper work;
- use systematic debugging to identify the harness/tooling issue;
- surface `OWNER_ACTION_REQUIRED` only if no independent work remains and the missing primitive cannot be recovered inside current authority.

### Native subagent — allowed only for lightweight helpers

Native subagents may be used for bounded read-only support such as:

- repository exploration;
- grep/search;
- dependency mapping;
- evidence discovery;
- small preflight checks;
- non-gating audit assistance;
- summarizing file-backed evidence for the controller.

Native subagents run Luna Medium and must not become hidden product writers.

A completed or currently running read-only helper subagent that predates this amendment does not need to be restarted merely to become a peer worker.

### Live-controller migration exception

For a controller generation that was already running when this amendment became authoritative:

- a startup-review gate already completed or already started before the amendment may be accepted without rerun;
- record its actual mode as `SUBAGENT` and annotate it `GRANDFATHERED_PRE_AMENDMENT_STARTUP_REVIEW`;
- this exception applies only to that startup-review gate, not to later gating reviews/verifications.

If a native subagent had already begun substantial write-capable work before the steer arrives:
- do not widen or discard that work;
- bring it to the nearest safe durable checkpoint/receipt;
- stop further substantial execution in that subagent;
- re-dispatch the remaining task from durable state as a peer/top-level Luna Medium worker.

### Receipt truthfulness

Every worker receipt must report the actual execution mode:

- `PEER_THREAD`
- `SUBAGENT`
- `CONTROLLER_INLINE`
- `SEAM_WORKER`

Do not label a subagent as a peer thread.

## Peer worker lifecycle

All substantial peer tasks follow:

`docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`

A Main Controller must not use chat/thread observability as a correctness dependency.

In particular:
- unresolved `clientThreadId` is observational metadata only;
- `Waiting for chat` is not a valid Area scheduling state;
- substantial peer tasks must have a predetermined candidate branch and terminal receipt path;
- terminal peer evidence must be committed and non-force pushed;
- substantial peers use the unique append-only receipt namespace `.orchestration/worker-receipts/<AREA>/<TASK_PACKET_ID>/<WORKER_GENERATION>.json`;
- the parent discovers completion from Git;
- same-thread follow-up is optional, not required;
- no duplicate writer is created while an earlier peer worktree's ownership/quiescence is ambiguous.

## Ownership

Every candidate write task classifies touched surfaces as:

- `EXCLUSIVE`: writable by the assigned area/task.
- `READ_ONLY_SHARED`: readable, never modified by this task.
- `DEFERRED_SEAM`: required change crosses another area or shared authority.

One bounded writer owns one worktree/write domain.

Nested writer trees are not part of v1.

## Conflict checks

Before writer dispatch, check:

1. file overlap;
2. contract overlap;
3. dependency overlap;
4. authority overlap.

A same-path match is not the only form of conflict.

## Natural dependencies

Hard dependencies are observed from current accepted repository/controller state.

Do not create a cross-area request merely to tell an upstream area to finish its normal dependency.

At bounded reconciliation checkpoints, fresh-fetch the required accepted state and continue only when the exact dependency is satisfied.

## Cross-area events

Allowed v1 message types:

- `PROBLEM_HANDOFF`
- `CONTRACT_QUERY`
- `SHARED_SEAM`
- `MILESTONE_NOTICE`
- `RESPONSE`

Every event is an immutable file committed on the sender's own coordination ref.

A recipient never edits the sender event.

Request closure is derived from later immutable response/evidence events.

## Area coordination refs

Operational refs:

- `refs/heads/controller/area/B-AUX`
- `refs/heads/controller/area/C`
- `refs/heads/controller/area/D`
- `refs/heads/controller/area/E`
- `refs/heads/controller/area/F`
- later `refs/heads/controller/area/G`

Exactly one controller generation writes each area ref at a time.

Other controllers read/fetch only.

Area refs are not merged into each other.

Controllers fresh-fetch current authoritative project refs before every reconciliation checkpoint. Cached area state never overrides newer project authority.

## Reconciliation checkpoints

Fresh reconciliation occurs at least:

- before dispatching a new writer;
- after a worker/verifier terminal receipt;
- before declaring dependency wait;
- before resuming after dependency wait;
- before creating or responding to a cross-area event;
- before creating or closing a seam resolution;
- before any area-terminal claim.

No continuous short polling is required.

## Worker restart

Worker conversational context is not authoritative.

Restart inputs are:

- task packet;
- exact base SHA/tree;
- worker branch/worktree state;
- progress ledger;
- candidate/evidence commits;
- tests/receipt.

If a worker cannot be resumed, a replacement Luna Medium worker reads durable state and continues from the latest verified checkpoint.

## Controller restart

Pinned chat identity is not authority.

A replacement Area Controller:

1. fetches current project authority;
2. reads its area coordination ref/state/ledger/outbox/seams;
3. proves the prior writer is quiescent;
4. verifies the exact coordination-ref head it is assuming;
5. resumes the Area Goal.

If concurrent ownership is ambiguous, fail closed with `OWNER_ACTION_REQUIRED`.

Do not introduce force push, force-with-lease, or a new CAS authority mechanism to hide ownership ambiguity.

## Shared seams

A `DEFERRED_SEAM` freezes only the conflicting scope.

The area continues all other dependency-safe work.

A dedicated Seam Controller receives exact seam authority and produces resolution/requalification evidence.

Area controllers do not directly merge another area's product branch.

## Shared Atlas/controller writes

Area controllers may prepare verified adoption proposals.

They do not concurrently mutate canonical Remaining-Work Atlas/controller state.

Exactly one separately authorized shared-controller writer applies accepted project-state transitions.

## Terminal area states

- `AREA_COMPLETE`
- `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`
- `WAITING_EXTERNAL_DEPENDENCY`
- `OWNER_ACTION_REQUIRED`
- `AREA_BLOCKED_INTERNAL`

`MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS` is not `AREA_COMPLETE`.

No area controller invents project completion percentages.

## Protected boundaries

This runtime policy does not authorize:

- protected/archive media execution;
- model acquisition/download/change;
- provider/cloud calls or new egress;
- production render/export;
- Gate promotion;
- destructive Git;
- automatic canonical-main integration;
- Frozen Core/spec/write-domain widening beyond current authority.