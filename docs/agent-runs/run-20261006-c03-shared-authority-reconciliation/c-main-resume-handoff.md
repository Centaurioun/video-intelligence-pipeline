# C Main Resume Handoff — C03 Shared-Authority Dependency-Closure Reconciliation

## Goal semantics

The prior C Goal correctly stopped after the owner/shared-authority blocker persisted.

Owner decision A is now durable and the complete shared-authority reconciliation design and implementation plan are approved.

Start a **new Goal in the existing C Main Controller instance**.

Do not steer/reopen the completed Goal.
Do not create a replacement C Main Controller.
Do not relinquish or recreate `controller/area/C`.

Preserve all prior C receipts, owner-action history, and the durable owner decision.

## Approved package

Fresh-fetch:

`planning/c03-shared-authority-dependency-closure-reconciliation-20261006`

Read:

- `docs/superpowers/specs/2026-10-06-c03-shared-authority-dependency-closure-reconciliation-design.md`
- `docs/superpowers/plans/2026-10-06-c03-shared-authority-dependency-closure-reconciliation-plan.md`
- `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation-plan/plan-self-review.md`
- `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/execution-control-packet.json`
- `docs/agent-runs/run-20261006-c03-shared-authority-reconciliation/execution-package-receipt.json`

Fresh-fetch runtime:

`implementation/area-controller-v1-rollout-20261005@68315403d288f124892f03b6552fef7f1dd3f54e`

Read:
- `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`
- `docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`
- `docs/agent-runs/run-20261006-peer-dispatch-compatibility-recovery/evidence.md`

## Starting-state guard

Before writing C's coordination ref, require:

- `controller/area/C == 232cbccac7e5f3cd84aa47f37bb05bfc6f1753ff` unless a fresh compatible descendant exists from this same controller generation;
- integration authority still exactly `2cd6095587a957575f02c2b996e881ee26c6285a`;
- canonical main still matches the reconciliation packet or is explicitly revalidated according to the plan;
- owner decision A remains durable.

If the shared integration/accepted dependency authority drifted, do not reinterpret the frozen 18-path manifest; stop with `C03_RECONCILIATION_AUTHORITY_STALE`.

## Operational state

Record this approved package on C's own non-authoritative operational ref.

The old owner blocker is resolved.

Transition Area C from `WAITING_EXTERNAL_DEPENDENCY` to `RUNNING` only for this newly authorized reconciliation Goal.

Do not mutate canonical Remaining-Work Atlas/controller authority directly from the C coordination ref.

## Execute the approved plan serially

Execute Tasks 1 through 5 exactly.

No later phase starts before the previous phase's exact gates pass.

### Task 1 — Authority freeze

Freshly verify all mutable refs and produce the exact manifest/audits required by the plan.

The materialization write set must be exactly:
- 18 changed paths;
- 14 REPLACE;
- 4 ADD;
- 0 DELETE.

No `.orchestration/**` dependency history enters DCM1.

### Task 2 — C03-DCM1 = D

Dispatch one peer/top-level Luna Medium writer from exact:

`2cd6095587a957575f02c2b996e881ee26c6285a`

Materialize only exact accepted Git blobs from the frozen 18-path manifest.

No merge.
No dependency-history cherry-pick.
No semantic edit.
No delete.

After writer DONE, require a new independent peer reviewer and a new independent exact verifier.

Do not proceed until:
- REVIEW=APPROVE
- VERIFICATION=VERIFIED_PASS
- exact path/blob map=MATCH.

Freeze exact D SHA/tree.

### Task 3 — tooling = T

From exact D, use TDD to implement:
- ledger-v2 validation;
- second explicit H3-C03 materialized-base profile;
- authenticated-projection workspace-preflight support.

Historical ledger v1 must remain valid.
Historical H3-E02 materialized-base/preflight behavior must remain valid.
Ordinary non-materialized tasks must retain raw dependency ancestry.

The C03 exception is allowed only after packet-level materialized-base authentication.

Require RED→GREEN evidence, combined tooling regression PASS, independent review APPROVE and exact verification VERIFIED_PASS.

Freeze exact T SHA/tree.

### Task 4A — execution-base A

From exact T:
- preserve exact D ancestry;
- advance only `persistent_index_indexer` registry authority:
  `8400a3fb52945a539995b041f72f1c1370f64d40 → 875122c70f9b35bd6fae2a68d734f602bb7aeb84`;
- append exact ledger-v2 C02 edge 3;
- record H3-C02 as exact producer of that indexer successor;
- create scope-identical H3-C03 v1.0.3 core files.

Do NOT promote:
- `vip_fvs_source_adapter`;
- `persistent_index_search`.

On A, keep active H3-C03 Atlas/core/overlay binding in its prior non-launchable state. The v1.0.3 core is present but unbound.

Require independent review APPROVE and exact verification VERIFIED_PASS.

Freeze exact A SHA/tree.

A is the future C03 **product execution base**.

### Task 4B — activation-head B

On top of exact A:
- write the exact reconciliation record;
- bind exact A SHA/tree;
- bind exact D/T identities and manifest digest;
- create the reconciled overlay with `base_sha = A`;
- atomically switch H3-C03 Atlas + prompt index + overlay to scope-identical v1.0.3;
- set H3-C03 READY only now;
- keep C04/C05 locked.

B may reference A.
B must not self-reference B.

Require independent review APPROVE and exact verification VERIFIED_PASS.

Freeze exact B SHA/tree.

### Task 5 — launch-pack head C

From exact B:
- render batch-009 using the existing renderer;
- include H3-C03 exactly once;
- default-exclude all unrelated READY tasks from this dedicated pack;
- set manifest `generated_at_head = B`;
- set controller launch base = A;
- do not mark prompt dispatched.

Then run exact packet preflight from controller checkout C.

Required PASS includes:
- BUILD lane;
- dependencies MATCH;
- contracts MATCH;
- indexer ledger VALID;
- materialized base AUTHENTICATED;
- v1.0.3 core MATCH;
- returned base = A.

Then run workspace preflight against a clean isolated C03 worktree based on A.

Required PASS includes:

`dependency_materialization_mode = AUTHENTICATED_PROJECTION`

C02/B02 commits are not required to be raw ancestors after exact profile authentication.

Run the negative unauthenticated-profile control too.

Final C package requires an independent exact peer verifier:

`VERIFIED_PASS`

Only then record:

`READY_FOR_C03_EXECUTION`

## Peer-thread compatibility

When project-bound `create_thread` works, use it.

If it returns `create_thread received invalid arguments`, use the proven compatibility path:

1. create an isolated local workspace/branch first;
2. create a **projectless top-level bootstrap-only thread**;
3. omit initial model/reasoning overrides;
4. initial peer does no substantive work;
5. after real thread ID exists, send corrective same-thread routing:
   - model = `gpt-6-luna`
   - reasoning = `medium`
6. only then permit substantive work.

If corrective routing fails, keep the peer inert and record `PEER_ROUTING_CORRECTION_BLOCKED`.

Do not substitute a native subagent for a substantial writer/reviewer/verifier.

## After READY_FOR_C03_EXECUTION

Stop this reconciliation Goal at the ready-to-execute boundary.

Do not implement C03 product behavior inside this Goal.

Produce the durable final receipt/handoff containing exact D/T/A/B/C SHA/tree identities.

C03 product execution will be a separate new Goal from exact A using the generated batch-009 authority.

Do not auto-launch C04.

Do not ask Yusuf for routine routing, worker prompts, receipt relay, ordinary technical/debugging choices, or standard Superpowers transitions.

Stop only on:
- `READY_FOR_C03_EXECUTION`;
- a documented stale-authority condition;
- an unresolved shared-authority contradiction;
- peer dispatch/routing failure after the proven compatibility path;
- another existing Area terminal state required by runtime policy.
