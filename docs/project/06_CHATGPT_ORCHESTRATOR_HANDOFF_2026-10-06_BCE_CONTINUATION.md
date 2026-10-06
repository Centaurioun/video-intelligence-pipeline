# Video Intelligence Pipeline — ChatGPT Orchestrator Handoff

**Date:** 2026-10-06  
**Purpose:** Fresh-ChatGPT continuation for the current B-AUX / C / E Area-Controller portfolio orchestration.  
**Role of this file:** durable continuation aid. It does **not** replace canonical project authority, current Git refs, frozen specs/plans, controller receipts, or explicit user authorization.

---

## 0. Fresh-session rule

The new ChatGPT instance must treat this file as a continuity map, not as a substitute for repository verification.

Before making any current-state claim or giving the user a new Goal/steer:

1. read `AGENTS.md`;
2. read `docs/INDEX.md`;
3. read canonical main:
   - `docs/project/00_PROJECT_CHARTER.md`
   - `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
   - `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
   - `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
4. read this handoff;
5. fresh-fetch the relevant mutable Git refs;
6. read the exact controller state/receipts/spec/plan/task packet involved in the user's latest report;
7. only then conclude.

Authority order remains:

`explicit current user authorization`
>
`current governing repository specs/contracts + verified Git state`
>
`approved design`
>
`approved implementation plan`
>
`task packet`
>
`controller ruling`
>
`worker implementation choice`

A terminal Codex/controller message pasted by the user is a **user report** and must be independently checked against GitHub before being treated as current project state.

---

## 1. Durable project invariants

Project objective:

`source/archive`
→ deterministic inventory/provenance
→ semantic useful-moment retrieval
→ source-native temporal refinement
→ measured PTS/frame evidence
→ human editorial decision
→ versioned edit plan
→ render/export
→ technical/editorial QC

Hard invariants:

- source media immutable by default;
- semantic/model/provider timestamps are candidate evidence only;
- exact edit boundaries require source-native PTS/timebase/frame evidence;
- never infer VFR frame position as seconds × nominal FPS;
- evidence classes are:
  - `MEASURED`
  - `MATCHED`
  - `VISUALLY_OBSERVED`
  - `AUDIO_OBSERVED`
  - `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` is an availability/state marker, not an evidence class;
- technical refinement is not a human editorial decision;
- Gate promotion remains explicit and evidence-gated.

Never infer authorization for:
- protected/archive-media execution;
- provider/cloud calls;
- model/checkpoint acquisition or changes;
- production render/export;
- real-media editing;
- Gate promotion;
- destructive cleanup;
- force push / force-with-lease unless separately and explicitly authorized.

Do not use hard reset, `git clean`, branch/worktree destruction, reflog pruning, or destructive recovery-object cleanup without explicit authorization.

---

## 2. Current orchestration architecture

The active high-level model is **Area-Controller Portfolio Orchestration v1**.

Current substantive areas in this continuation are:

- **B-AUX Main**
- **C Main**
- **E Main**

D/F/G remain dependency-driven and are not to be fabricated merely to create parallel work.

Key principles:

- useful rolling-frontier scheduling;
- exclusive writer ownership;
- immutable candidate/milestone SHAs;
- durable Git-backed task packets, receipts and handoffs;
- parent controllers should schedule from Git evidence rather than chat lifecycle;
- do not create duplicate work merely to occupy agents;
- do not silently widen authority across areas;
- canonical main/shared authority integration remains separately controlled.

### Main-controller / worker model policy

Preferred controller routing:

- Main Controller = **Luna High**
- substantial writer/reviewer/exact verifier = **peer/top-level Codex Luna Medium**
- lightweight read-only helper may be a native Luna Medium subagent when appropriate
- do not silently use a native subagent as a substitute for a substantial peer writer/reviewer/verifier when the task packet requires peer mode

Record requested and observed/effective routing separately. Never invent observed model identity when the runtime does not expose it.

---

## 3. Goal semantics — critical continuation rule

A completed/terminal Goal is not later “steered” back into execution.

When new owner-approved authority appears after a Goal has correctly terminated:

- keep the **same pinned Main Controller instance** when it still owns the coordination ref;
- start a **NEW Goal** in that same controller instance;
- preserve prior terminal receipts/history;
- do not rewrite the old Goal as if it had never terminated;
- do not create a replacement Main Controller unless the old controller instance is truly unavailable/invalid.

This pattern was used for B-AUX, C and E.

If a Goal is still active and the controller is merely waiting on an in-flight peer, do not create another Goal merely because chat output is unavailable. Consume durable Git candidate branches and receipts.

---

## 4. Peer Worker Lifecycle v2

Runtime package branch:

`implementation/area-controller-v1-rollout-20261005`

Current verified runtime branch head at this handoff:

`68315403d288f124892f03b6552fef7f1dd3f54e`

Required runtime docs:

- `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`
- `docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`
- `docs/agent-runs/run-20261006-peer-dispatch-compatibility-recovery/evidence.md`

### Core lifecycle rule

A peer task packet fixes:

- exact task ID/generation;
- exact base SHA/tree;
- candidate branch/worktree;
- write domain;
- required tests;
- review/exact-verification requirements;
- terminal receipt path;
- allowed/forbidden scope;
- requested Luna Medium routing.

Worker completion is consumed from:

- pushed candidate branch;
- exact candidate SHA/tree;
- unique Git-backed terminal receipt.

Parent Main Controller must not use:
- `Waiting for chat`;
- repeated thread-list polling;
- unresolved `clientThreadId`;
- chat resumption as the completion condition.

Thread IDs are optional acceleration/diagnostic metadata. Git is the durable control plane.

### Pre-v2 worktree safety

For historical unresolved peer worktrees:

- clean + committed + quiescent can be recovered when exact evidence proves it;
- dirty/changing/locked/ambiguous means **do not touch**;
- do not duplicate a writer while quiescence is unproven;
- do not destructively clean an old worktree merely to unblock scheduling.

---

## 5. Codex peer-thread compatibility recovery

A major runtime finding was established on 2026-10-06.

The Codex App wrapper may reject otherwise valid-looking **project-bound** `create_thread` requests with:

`create_thread received invalid arguments`

This does **not** prove peer-thread creation is unavailable.

B-AUX provided durable evidence for a working fallback, now captured in the runtime package.

### Proven compatibility path

If project-bound peer creation works, use it.

If it returns invalid arguments:

1. create/identify the exact isolated local workspace + branch first;
2. create a **projectless top-level thread**;
3. initial thread is **BOOTSTRAP-ONLY**;
4. omit initial model override;
5. omit initial reasoning override where required by the wrapper;
6. the bootstrap peer performs **no substantive work**;
7. after a real thread ID exists, send a corrective same-thread follow-up:
   - model = `gpt-6-luna`
   - reasoning = `medium`
   - exact task packet/worktree/branch/receipt contract;
8. only after corrective routing is accepted may substantive work begin.

Record:
- project-bound failure;
- projectless creation result;
- real thread ID if observed;
- initial override omission;
- corrective routing request;
- requested vs observed model/reasoning separately.

If projectless creation succeeds but corrective routing cannot be sent:
- keep the peer inert;
- record `PEER_ROUTING_CORRECTION_BLOCKED`;
- do not allow substantive work.

If both paths fail:
- record `PEER_THREAD_DISPATCH_BLOCKED`;
- do not silently substitute a native substantial writer.

This recovery pattern is operational transport compatibility only. It does not widen project authority.

---

## 6. Superpowers methodology for the new ChatGPT

The user explicitly wants the next ChatGPT to continue the same methodology.

Use Superpowers as **triggered workflows**, not ceremonial boilerplate on every answer.

Important routing:

- new architecture / subsystem / interface / authority-contract design
  → `brainstorming`
- approved written design
  → `writing-plans`
- implementation requiring isolation
  → `using-git-worktrees`
- 2+ genuinely independent tasks
  → `dispatching-parallel-agents` / rolling-frontier rules
- suitable implementation execution
  → `subagent-driven-development` where appropriate
- any behavior change / feature / bugfix / refactor
  → `test-driven-development`
- unexpected failure / integration problem / test failure
  → `systematic-debugging` before proposing a fix
- completed candidate before integration
  → `requesting-code-review`
- incoming review feedback
  → `receiving-code-review`
- any success/completion claim
  → `verification-before-completion`

### User approval preference

The user has pre-approved **routine technical routing and ordinary Superpowers transitions** for these ongoing orchestration Goals.

Do not repeatedly ask:
- “continue?”
- whether to dispatch the next already-authorized worker;
- whether to relay receipts;
- whether to run ordinary verification;
- whether to perform ordinary debugging inside an approved plan.

However, keep the actual Superpowers hard gate for **substantive new authority/architecture**:

- new architecture direction → present design;
- written architectural spec → user reviews/approves it;
- written implementation plan → user reviews/approves it;
- substantive amendment discovered during planning → return to the relevant hard gate.

The user specifically prefers being asked only at **important architecture/authority boundaries**, not in every reply.

---

## 7. Six-Cycle Iterative Refinement policy

The user wants the same “6 Döngülü İteratif İyileştirme / Six-Cycle Iterative Refinement” discipline.

Apply it to important artifacts such as:

- architectural designs;
- implementation plans;
- reconciliation packages;
- controller Goals;
- durable handoffs;
- high-risk authority/protocol prompts.

Do **not** mechanically announce or run six cycles for every status update, receipt interpretation, or trivial answer.

A useful default six-cycle structure is:

1. **Authority truth** — exact user/spec/repo authorization and immutable identities.
2. **Dependency truth** — exact predecessors, current refs, stale-base risk.
3. **Scope minimization** — smallest write domain / no authority laundering.
4. **Failure semantics** — fail-closed states, rollback/non-rollback, retry boundaries.
5. **Independent verification** — review, exact candidate verification, durable receipts.
6. **Continuation correctness** — downstream locks, new Goal vs steer, next frontier.

When a cycle discovers a substantive spec contradiction, stop and reconcile authority instead of burying the change inside an implementation plan.

---

## 8. B-AUX — current verified snapshot

Current coordination ref at handoff:

`controller/area/B-AUX@d489ac16305e60210f063d6b04b5b4bf58f9a7fc`

Current state:

`MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`

Writer ownership remains claimed by the existing B-AUX controller generation.

### Manifest-v2 T4R / F4R

F4R is verified.

Exact accepted product candidate:

- branch: `implementation/baux-manifest-v2-t4r-repair-20261006-g01`
- candidate SHA:
  `5545fc1ce4ebfddcde3b8c7f0dfd44a5fd01eccb`
- tree:
  `20dbdccd98ea3828044c570f9691e83ef57af05f`
- base:
  `547bffd0bb819bf31ad23b592ac7dac985ef0525`
- base tree:
  `c57351ad26ecf23f111ac0924f28b3ea27e75b29`

Independent gates:

- review = `APPROVE`
- exact verification = `VERIFIED_PASS`

The prior NUL-generation-name review finding was repaired before final F4R acceptance.

### B-AUX remaining frontier

Still not authorized:

1. `B05-CANDIDATE-IDENTITY-AND-TRUST-T4`
   - waiting on owner-approved versioned processor-binding / candidate-identity contracts and separate trust/license T4 reconciliation;
   - do not compute candidate-224 identity.

2. `B-MINIMAL-PLUS-E02-VNEXT`
   - deferred seam;
   - P0A expected-old / authority / accepted-root uniqueness issues remain;
   - do not let B-AUX cross active C/E ownership boundaries.

T5 remains:

`LOCKED_PENDING_IDENTITY_AND_SEPARATE_AUTHORIZATION`

Do not auto-dispatch T5.

### Important user continuation note for B

The user intends to paste the latest B Main terminal response into the new ChatGPT conversation.

Treat that pasted response as user-supplied report, then:

1. fresh-fetch `controller/area/B-AUX`;
2. inspect its exact current state/receipts;
3. verify any claimed new SHA/tree/state;
4. only then decide whether a new design/owner authority is needed.

If B is terminal and later receives new approved authority, use **same B-AUX instance + new Goal**, not steer.

---

## 9. C — current verified snapshot

Current coordination ref at handoff:

`controller/area/C@5185699365d7341fecaea6f73afce1d32339cc8c`

Current Area status:

`RUNNING`

Current active task:

`C03-SA-T1-AUTHORITY-FREEZE`

The approved reconciliation package is:

branch:

`planning/c03-shared-authority-dependency-closure-reconciliation-20261006`

package HEAD:

`1a53c0c03fc717df3d0057c1615cf6f1d1159787`

tree:

`2db622e766837a15009f7d381590e0494c9b62ca`

Read:

- `docs/superpowers/specs/2026-10-06-c03-shared-authority-dependency-closure-reconciliation-design.md`
- `docs/superpowers/plans/2026-10-06-c03-shared-authority-dependency-closure-reconciliation-plan.md`
- `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation-plan/plan-self-review.md`
- all files under:
  `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/`

The package receipt reports:

`READY_FOR_C_MAIN_RECONCILIATION_GOAL`

### C owner decision

Owner decision is durable:

`C-OWNER-C03-SUCCESSOR-AUTHORITY-01 = A`

Meaning:

- successor-enumeration/snapshot authority is **outside** current H3-C03 completion criteria;
- C03 remains aligned to frozen v1.0.2 semantics;
- the shared-authority dependency-closure reconciliation must not reintroduce that scope.

### C reconciliation topology

Serial topology:

`D → T → A → B → C`

where:

- **D** = exact C03-DCM1 18-path product/test materialization
- **T** = ledger-v2 + materialized-base + authenticated-projection preflight tooling
- **A** = execution base
- **B** = activation head
- **C** = launch-pack head

Important:

- the reconciliation Goal does **not** implement C03 product behavior;
- after final `READY_FOR_C03_EXECUTION`, C03 implementation is a **separate later Goal** from exact execution-base A;
- C04/C05 remain locked.

### DCM1 fixed rules

- exact base:
  `2cd6095587a957575f02c2b996e881ee26c6285a`
- exact frozen write set:
  18 changed paths
  - 14 REPLACE
  - 4 ADD
  - 0 DELETE
- no branch merge;
- no dependency-history cherry-pick;
- no semantic reconstruction;
- no `.orchestration/**` dependency history.

Only `persistent_index_indexer` receives a new shared contract transition.

Do **not** promote:
- `vip_fvs_source_adapter`
- `persistent_index_search`

merely because their implementation blobs are present in the composed base.

### Current Task 1 peer

Task packet:

`.orchestration/area-control/C/ledger/c03-sa-t1-authority-freeze-v1-packet.json`

Worker generation:

`areaC-v3-20261006-0001`

Project-bound creation was rejected with invalid arguments.

Projectless compatibility path succeeded:

- thread ID:
  `01a10ed2-39d6-7470-8dbe-b1b0d6e92294`
- bootstrap-only initial thread;
- model/reasoning overrides omitted initially;
- corrective routing to `gpt-6-luna / medium` accepted.

As of the handoff snapshot, the candidate branch was **not yet remotely visible**. The new ChatGPT must fresh-fetch before assuming the task is still in flight.

Do not wait on chat. Consume the candidate branch/receipt when they appear.

### C next behavior

If Task 1 returns DONE:
- independently verify exact authority + 18-path manifest;
- proceed serially to D only if its gate passes.

If Task 1 reports stale authority:
- stop;
- do not opportunistically recompute the manifest;
- reconcile the stale authority.

If final launch package eventually reaches `READY_FOR_C03_EXECUTION`:
- stop this reconciliation Goal;
- do not implement C03 in the same Goal;
- create a later new Goal in the same C Main instance using exact A as product execution base.

---

## 10. E — current verified snapshot

Current coordination ref at handoff:

`controller/area/E@e4126bd12b28d7e95e3de804b2375ea9dc66b633`

Current Area status:

`RUNNING`

Active goal ID:

`E02_RECONCILED_LAUNCH_AND_AREA_CONTINUATION`

Current active task according to Area-E state:

`PEER_THREAD_IN_FLIGHT:H3-E02-R-20261006-G05`

### E02 launch reconciliation package

Approved package:

`planning/e02-launch-authority-reconciliation-20261006@35957c79959c8b17dbd67b23d94200e3f5ad42d9`

### E02-MAT1

Frozen accepted exact candidate:

- branch:
  `implementation/e02-mat1-20261006-g01`
- SHA:
  `08f90528a04aa0188ac6df6c66f2989abd8ea0ed`
- tree:
  `287e65f7c10e42f560b5f61ea39731c12daaeb33`
- base:
  `2cd6095587a957575f02c2b996e881ee26c6285a`

Gates:

- writer = DONE
- review = APPROVE
- exact verification = VERIFIED_PASS
- required candidate suite recorded as 159 passing

MAT1 is the exact base for H3-E02-R.

### H3-E02-R generation g05

g04 terminated `FAILED` **without a product candidate**. Its durable reconciliation records:

- candidate remained the exact MAT1 base;
- only its terminal receipt changed;
- one expected RED was observed for a missing persisted artifact;
- no implementation/GREEN run followed;
- no successor fingerprint was measured;
- the failure was classified as an incomplete generation, not evidence that the approved architecture is impossible.

Current retry task packet:

`.orchestration/area-control/E/tasks/H3-E02-R-20261006-g05.json`

Candidate branch:

`implementation/h3-e02-r-20261006-g05`

Candidate worktree:

`/private/tmp/h3-e02-r-20261006-g05`

Exact base remains:

`08f90528a04aa0188ac6df6c66f2989abd8ea0ed`

g05 explicitly requires the worker **not to stop after the expected RED**. It must complete the full authorized E02-R contract, run the exact focused suite after implementation, preserve v1 compatibility, and measure the actual successor fingerprint before DONE.

The permitted approach remains:

- resolve the exact persisted E01 refinement artifact through the in-scope ReviewBundle layer;
- cross-check evidence digest;
- revalidate source identity and byte-measured timescale through existing E01 authority functions;
- missing/unresolvable/mismatched artifact must fail closed;
- tests use generated local bytes/artifacts;
- do not touch protected/archive media;
- do not edit out-of-scope publisher/MAT1 paths.

At the final handoff read, Area-E state listed g05 as in-flight and a dedicated g05 dispatch receipt was present. The peer was created through the projectless bootstrap-only compatibility path, corrective `gpt-6-luna / medium` routing was accepted, and completion remains Git branch + terminal receipt driven.

### E02-R write domain

Product/test write domain is limited to:

- `src/gate3/editorial.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/human_decision.py`
- `schemas/vip_fvs/review_bundle.v2.json`
- `tests/vip_fvs/unit/test_review_bundle.py`
- `tests/vip_fvs/unit/test_human_decision.py`
- `tests/vip_fvs/integration/test_editorial_resume.py`

Historical v1 schema remains immutable.

Historical v1 schema blob guard:

`040d19f2770795e19cc2d2452a4101e07245ac12`

### Recent peer-dispatch evidence

g04 used the proven projectless compatibility path:

- thread ID:
  `01a10ed6-85aa-7eb0-b550-bfecf4b66fa6`
- corrective routing accepted;
- requested `gpt-6-luna / medium`;
- observed model/reasoning not exposed.

g04 then terminated incomplete as described above.

g05 has now also been dispatched through the compatibility path:

- dispatch receipt:
  `.orchestration/area-control/E/receipts/H3-E02-R-dispatch-20261006-g05.json`
- thread ID:
  `01a10edb-8d6a-7852-ab73-4787b8a763ec`
- projectless bootstrap-only initial thread;
- initial model/reasoning overrides omitted;
- corrective routing accepted;
- requested `gpt-6-luna / medium`;
- observed model/reasoning not exposed;
- completion transport = Git candidate branch + unique terminal receipt.

Do not poll/wait on chat; fresh-fetch the g05 candidate branch and receipt when reconciling progress.

### After E02-R DONE

Require new independent peers for:

- review = APPROVE;
- exact candidate verification = VERIFIED_PASS;
- historical v1 compatibility = VERIFIED;
- actual successor `vip_fvs_review_bundle` fingerprint measured from the exact candidate.

Never predict the successor fingerprint.

E03 remains:

`DIRTY_BY_CONTRACT_DELTA`

Do not auto-launch E03.

After exact E02-R verification:
- record actual successor fingerprint;
- create a separate E03 consumer-reconciliation design/authority if needed;
- only after that may E03 product work become eligible.

### E runtime nuance

The global runtime branch is at `68315403...`, but the active E02-R Goal/task receipts still pin historical runtime package identity `1c007052...` for that Goal.

Do not silently rewrite existing receipt provenance.

Use current runtime-policy evidence for future/new Goal transport behavior, but preserve exact historical runtime SHA recorded by already-issued task packets.

---

## 11. Canonical project refs at this handoff snapshot

Verified at handoff creation:

- `main@9f95b25f93cf6e5011b966209d882bc0fb2e60e6`
- `integration/h3-a07-verified-adoption-20261005@2cd6095587a957575f02c2b996e881ee26c6285a`
- `implementation/area-controller-v1-rollout-20261005@68315403d288f124892f03b6552fef7f1dd3f54e`
- `controller/area/B-AUX@d489ac16305e60210f063d6b04b5b4bf58f9a7fc`
- `controller/area/C@5185699365d7341fecaea6f73afce1d32339cc8c`
- `controller/area/E@e4126bd12b28d7e95e3de804b2375ea9dc66b633`
- `planning/c03-shared-authority-dependency-closure-reconciliation-20261006@1a53c0c03fc717df3d0057c1615cf6f1d1159787`

These are a snapshot, not permanent truth. Fresh-fetch before use.

---

## 12. What the new ChatGPT should do with controller replies

When Yusuf pastes a B/C/E controller response:

### Step 1 — classify the report

Is it:
- DONE / terminal?
- BLOCKED?
- NEEDS_CONTEXT?
- active/in-flight update?
- owner-decision request?
- architecture contradiction?
- review finding?

### Step 2 — verify repository evidence

Check:
- exact coordination ref;
- state.json;
- exact task packet;
- candidate branch;
- candidate SHA/tree;
- receipt branch/path;
- review/verifier receipts;
- any claimed contract/core/Atlas changes;
- current runtime package.

Never trust “Goal achieved” / “DONE” alone.

### Step 3 — choose the right continuation primitive

- active Goal + ordinary worker completion
  → continue same Goal/controller scheduling;
- terminal Goal + no new authority
  → accept terminal state;
- terminal Goal + new approved authority
  → same controller instance + **NEW Goal**;
- substantive authority contradiction
  → brainstorming/reconciliation, not an ad-hoc worker prompt;
- unexpected test/runtime failure
  → systematic-debugging before fixes.

### Step 4 — preserve hard downstream gates

Do not infer:
- C04 from C03 readiness;
- E03 from E02-R readiness;
- B T5 from F4R;
- D/F/G work from unrelated progress.

### Step 5 — minimize user burden

The user wants ChatGPT to:
- do repository verification itself;
- write reconciliation specs/plans/packages itself;
- provide the final controller Goal/prompt only when needed;
- avoid asking for routine routing decisions.

Ask the user only when a genuine substantive architecture/authority hard gate requires it.

---

## 13. Important B/C/E separation rules

### B vs C/E

B-AUX must not use its deferred B-Minimal+ E02-vNext seam to overwrite or bypass current C/E ownership.

### C

C03 reconciliation is a shared-authority composition problem with an approved exact D→T→A→B→C architecture.

Do not collapse:
- DCM1 materialization,
- tooling,
- shared authority,
- activation,
- launch-pack generation

into one opaque candidate.

### E

E02-R is distinct from:
- B-Minimal+ E02-vNext;
- old dirty pre-v2 E02 worktree;
- historical v1 ReviewBundle schema;
- E03 consumer authority.

Do not merge these streams.

---

## 14. Current major safety / scope boundaries

Still not authorized without separate explicit current authority:

- protected/archive media;
- provider/cloud inference or transport;
- model/checkpoint download/change;
- production render/export;
- Gate promotion;
- real-media edit/export;
- destructive Git cleanup;
- force push;
- canonical-main integration;
- B candidate-224 identity computation;
- C04/C05 launch;
- E03 launch;
- B T5 launch.

No terminal result silently widens these boundaries.

---

## 15. Six-cycle refinement applied to this handoff

### Cycle 1 — Authority

This handoff makes repository refs/specs/receipts the technical source of truth and explicitly demotes chat/controller prose to reported evidence until verified.

### Cycle 2 — Runtime

It preserves Area-Controller v1, Peer Worker Lifecycle v2 and the projectless peer compatibility recovery, including the no-chat-wait rule.

### Cycle 3 — Controller continuity

It records the terminal-Goal rule: same Main Controller instance + new Goal after new authority, rather than reopening a completed Goal.

### Cycle 4 — Area truth

It separates:
- B terminal/deferred seams;
- C active D→T→A→B→C reconciliation;
- E active E02-R g05 retry after g04 ended incomplete with no product candidate; MAT1 remains frozen.

### Cycle 5 — Methodology

It carries forward Superpowers hard gates without making every reply ceremonial, and keeps Six-Cycle refinement for substantive artifacts rather than routine chatter.

### Cycle 6 — Future continuation

It gives the new ChatGPT a deterministic procedure for any new B/C/E response: classify → Git verify → preserve authority → choose steer/new Goal/reconciliation → verify before claiming completion.

---

## 16. Immediate fresh-chat recommendation

The first user message in the new chat should:

1. point to this handoff;
2. tell the new ChatGPT to bootstrap from the repository;
3. tell it to use Superpowers + Six-Cycle as described here;
4. mention that Yusuf may immediately paste the latest B Main response;
5. instruct it to verify B/C/E refs before answering.

The new ChatGPT should not ask Yusuf to restate the whole history already preserved here.

---

## 17. Final caution

This project intentionally distinguishes:

- product candidate SHA;
- receipt/evidence head;
- operational coordination ref;
- shared-authority integration base;
- canonical main.

Never substitute one for another.

A later docs/receipt commit does not become the product candidate merely because it is the branch tip.

Similarly, a Main Controller coordination ref is operational/non-authoritative and cannot by itself mutate canonical Remaining-Work authority.

When uncertain, fail closed, preserve evidence, and reconcile authority rather than guessing.