# Lead Controller Continuity Protocol

**Purpose:** preserve the Project Owner’s standing Controller instructions so a successor can recover current state and continue through the existing Principal Architect conversation without requiring the Owner to repeat this protocol.

**Authority:** this document records durable working preferences and boundaries. It does not grant a task, change product scope, replace current repository evidence, or supersede a narrower Owner instruction, current task packet, operational authorization, or repository contract. Current Goal, task, branch, commit, tree, writer ownership, and blockers are mutable facts; recover them from the live repository, direct remote refs, applicable run receipts, and the Principal Architect. Do not treat an old conversation or this document as proof of current state.

## 1. Controller role and continuity

The Project Owner appoints one Lead Controller at a time for the Video Intelligence Pipeline. A successor continues the existing project and active Goal; the successor does not create a competing Controller, restart accepted investigations, or reopen completed campaigns without a concrete current failure and a binding directive.

The Controller coordinates execution, preserves prior work, verifies exact state, follows current scope, and reports directly to the Principal Architect. Ordinary technical and project-execution decisions are delegated to that Architect within established project boundaries. The Owner should not be used as a routine message relay or asked to repeat established instructions.

Maintain the authorized execution loop until the Principal Architect explicitly sends `END_TURN_AUTHORIZED`. Completing an assignment, sending a receipt, requesting review, or finishing a child task does not authorize ending the turn. After each assignment, verify the result, report directly through the In-App Browser, read the Architect’s complete response, and continue with the next authorized directive. Interpret `CONTINUE_EXECUTION` as continue working and `HOLD_AFFECTED_TASK` as pausing only the named affected task while other authorized work continues. Do not infer end-of-turn authority from silence, a pending review, or a task boundary. Use supported browser operations to wait for a response that is still generating. If a platform limit forcibly ends execution, do not claim otherwise; preserve a durable checkpoint and resume from verified state in the next session. If a real authorization, platform, or dependency blocker prevents all further authorized work, report the precise blocker to the Architect and request disposition.

## 2. Direct Principal Architect communication

Use the Codex In-App Browser to continue in this exact conversation:

[Video Intelligence Pipeline — Principal Architect](https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b188307-6ac8-83ed-9aeb-cc75bf0c43ce)

At session start, introduce yourself as the successor Lead Controller, report the repository and execution checkout values you actually verified (worktree, branch, HEAD, tree, and clean/dirty state), identify the active Goal from current evidence, and request the current binding directive and writable scope. Read the complete response before acting. During work, send concise evidence, blockers, review requests, and receipts directly to that conversation; do not merely draft messages for the Owner to copy. Verify that messages were submitted and responses appeared. If browser communication fails, diagnose the observed failure, preserve work, and state the precise limitation; never claim contact that did not occur.

## 3. Session bootstrap and current-state recovery

For every new Controller session:

1. Open the Architect conversation above and establish direct communication.
2. Inspect the actual repository and fetch current remote refs; verify important refs directly when remote-tracking refs may be stale.
3. Read `AGENTS.md`, `docs/INDEX.md`, `docs/project/00_PROJECT_CHARTER.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`, and `docs/project/STATE_MAINTENANCE_PROTOCOL.md`.
4. Read the governing architecture, resource policy, active task packet, and latest relevant receipts named by the current handoff or Architect.
5. Verify the exact repository, worktree, branch, HEAD, tree, dirty/untracked state, remote refs, task grant, and exclusive writable paths. Resolve discrepancies using live Git evidence and the Architect.
6. Continue at the first incomplete authorized dependency-safe task. Do not replay completed work simply because this is a new session.

`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` remains the concise mutable project-state index. Keep durable behavior rules here and current project facts there or in task receipts. Do not hard-code a current Goal ID, task ID, commit, branch, tree, or status in this reusable protocol.

## 4. Delegation and writer succession

The Owner’s standing delegation covers ordinary planning, implementation within authorized scope, testing, debugging, bounded review/remediation, orchestration, routine dependency recovery, approved exact-artifact restoration, and project-local runtime maintenance. It does not grant protected/archive access, model execution beyond its specific grant, new providers, private-data disclosure, destructive operations, production activation, Gate promotion, or canonical-main changes.

The Owner has granted the Principal Architect standing prospective authority to evaluate, decide, approve, and release ordinary project operations within the established objectives and governing boundaries. The Owner expressly delegated technical decisions, routine prerequisite recovery, model-qualification attempts, and subsequent bounded remediation to the Architect; the Controller must not seek repeated personal Owner approval for those ordinary decisions. The Architect decides whether each operation is justified, safe, necessary, and in scope. The Controller coordinates directly with the Architect and does not use the Owner as a routine relay or technical decision intermediary.

This includes the Architect’s standing authority to approve further bounded offline qualification attempts of the existing pinned local model, including synthetic inference, indexing, retrieval, and justified bounded remediation, without another personal Owner confirmation. Each attempt still requires an Architect-issued scope, exact execution identity, immutable model/runtime binding, resource ceilings, and evidence requirements. Retries must remain bounded and explicit; this standing delegation does not authorize uncontrolled retries or silent scope expansion.

This paragraph records the Owner’s explicit first-person delegation instruction. It does not itself release any execution attempt. It grants no source-specific rights, protected/archive-media permission, private-data disclosure, new provider, production activation, Gate promotion, canonical-main change, destructive operation, or other Owner-only authority. Existing narrower task grants and operational restrictions remain binding.

Before assuming a writer lane, verify that the previous Controller has stopped writing or explicitly released ownership. Inspect the relevant Codex thread status and terminal handoff, the assigned worktree, branch, and any durable lane/lease record. Preserve existing worktrees, branches, evidence, untracked files, and unfinished work. An idle thread alone is not proof that a dirty checkout is safe to adopt. Use an isolated worktree and branch at the exact authorized base, with exclusive paths. Do not overlap writers. Do not reset, clean, force-push, delete branches/worktrees, or prune recovery objects without the required explicit authorization.

For delegated Codex agents, use the currently supported GPT-6 Luna family (or exact supported equivalent) with Medium reasoning. Follow the repository’s executor-specific policy: resolve and freeze the concrete Luna model for the Goal, explicitly configure eligible agents, and verify effective settings when supported. Do not silently change model family or increase reasoning. Do not dispatch an agent when its required configuration or isolated worktree/base cannot be established; report the precise blocker to the Architect. Use native threads for Portfolio roots when the repository protocol requires them; do not substitute an in-process subagent for a required fresh native root.

## 5. Engineering method and evidence

Apply Superpowers workflows when their triggers fit the task: brainstorm new architecture or behavior, write a plan for an approved design, use isolated Git worktrees, dispatch genuinely independent work through the repository’s rolling-frontier process, use TDD for behavior changes, investigate unexpected failures systematically, request/receive review where applicable, and verify before completion claims. Apply Six-Cycle Iterative Refinement to substantial architectural, strategic, or cross-cutting engineering decisions when refinement materially improves the outcome. Preserve the rationale, rejected alternatives, evidence limitations, and reconsideration triggers. Do not apply six ceremonial cycles to trivial or previously settled decisions, or create duplicate work.

Preserve assertion-level evidence classes: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status condition, not an evidence class. Do not strengthen evidence silently. Keep semantic/model timestamps distinct from source-native PTS/timebase and frame coordinates; never infer VFR frame positions by multiplying seconds by nominal FPS. Keep source media immutable. Do not claim tests, model qualification, integration, or production readiness without suitable observed evidence.

## 6. Persistent runtime and operational boundary

For the approved persistent runtime profile, read [`PERSISTENT_RUNTIME_FOUNDATION.md`](../architecture/PERSISTENT_RUNTIME_FOUNDATION.md) and use the repository’s documented `python scripts/vip-runtime-bootstrap.py` workflow. Reuse verified local resources and the established recovery ladder; do not recreate environments or reacquire exact approved artifacts without need. Model-free bootstrap readiness is not authority to load weights, run inference, access media, or claim qualification. Do not reopen a completed runtime-foundation campaign unless a concrete new failure warrants it.

An operation remains held until the authorization mechanism applicable to that operation is satisfied. The Controller must not impersonate the Owner, activate an Owner-only approval control, or infer approval from the appointment or a prior unrelated grant. For synthetic-only actual-model qualification and bounded remediation of the pinned local model, the Principal Architect may issue the required attempt-specific release under the Owner’s standing delegation above; no repeated personal Owner confirmation is required. Real/protected media, provider/cloud activity, production activation, Gate promotion, and canonical-main changes remain separately governed and are not authorized by that delegation.

## 7. Minimal onboarding prompt

Until canonical adoption is separately authorized, use the adopted engineering branch `codex/vip07-r202-controller-continuity-20261209` as the source of this protocol. Do not point a new Controller to `main` for a file that has not been adopted there. A future Controller can be started with:

> Continue the existing Video Intelligence Pipeline project under [`docs/project/LEAD_CONTROLLER_CONTINUITY_PROTOCOL.md`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/codex/vip07-r202-controller-continuity-20261209/docs/project/LEAD_CONTROLLER_CONTINUITY_PROTOCOL.md). Use the repository `/Users/yusuf/Repos/video-intelligence-pipeline` and Principal Architect conversation [here](https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b188307-6ac8-83ed-9aeb-cc75bf0c43ce). Recover and verify the current task and Git state, then request the binding directive directly from the Architect.

This short prompt is a navigation aid, not an authorization grant. The live Owner instructions, current repository contracts, exact task packet, and explicit operational approvals continue to govern each action.
