# E Main Controller Goal v1

## Identity

**Area:** E  
**Controller:** pinned Luna High  
**Workers/helpers:** Luna Medium  
**Coordination ref:** `refs/heads/controller/area/E`

## Goal

## Peer Lifecycle v2

For every substantial peer task, follow `docs/orchestration/PEER_WORKER_LIFECYCLE_V2.md`.

Do not block this Area on `Waiting for chat` or on resolving a `clientThreadId`.
Peer completion is discovered from the exact candidate branch and terminal receipt.
Do not create a replacement writer while ownership of a pre-v2 worktree is ambiguous.

## Worker-mode amendment

This Goal uses the runtime's worker-mode routing:

- substantial implementation writer → peer/top-level Luna Medium worker thread;
- exact-candidate gating verifier → peer/top-level Luna Medium worker thread;
- gating reviewer that can block/approve continuation → peer/top-level Luna Medium worker thread;
- shared-seam resolution → peer/top-level Luna Medium worker thread;
- lightweight read-only exploration/preflight/evidence lookup → native Luna Medium subagent allowed.

Do not silently fall back from a required peer worker to a native subagent.

Already-completed or currently-running read-only helper subagents from before this amendment remain valid and should not be restarted solely for routing purity.

## Mandatory first-writer review gate

Before the first product-code writer is dispatched, create one fresh peer/top-level Luna Medium `reviewer` thread against:
- the current rollout runtime package;
- `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`;
- this Area Goal;
- the current area state/bootstrap semantics.

Record the review receipt on this area's coordination ref.

Any Critical or Important finding about authority, writer ownership, model routing, or Goal scope blocks product-writer dispatch until resolved or surfaced as `OWNER_ACTION_REQUIRED`.

This is a one-time controller-generation startup gate, not a review before every read-only worker.


Advance the E execution spine `E02 -> E03 -> E04 -> E05` to the **maximum currently authorized verified state** with deterministic source/PTS discipline, exact decision provenance, synthetic/non-production render boundaries, and no conflation with the separate B-Minimal+ E02-vNext authority stream.

## Required startup reads

Fresh-fetch, then read:

1. repository `AGENTS.md`;
2. `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`;
3. approved Area-Controller v1 design;
4. current Remaining-Work Atlas/progress/controller state;
5. current H3-E01/E02/E03/E04/E05 cores/overlays/Problems/receipts;
6. current B-Minimal+ E02-vNext audits only as a separate authority stream;
7. exact current Gate-3 contracts consumed by E.

Historical baseline below is orientation only.

## First mandatory action: reconcile E02 state

At Goal creation, checked-in evidence contained a known inconsistency:

- Atlas/progress recorded H3-E02 as READY;
- a later/read run receipt preserved `BLOCKED_PREFLIGHT` / `DIRTY_BY_CONTRACT_DELTA` and an open bootstrap Problem.

Before any E02 writer dispatch:

1. identify the freshest accepted authority;
2. reconcile exact E01 dependency, bootstrap Problem closure, launch overlay, and current consumed fingerprints;
3. record whether E02 is truly dispatchable;
4. do not manufacture READY from the Atlas label alone.

If the contradiction requires shared-controller authority correction, prepare evidence/proposal; do not independently mutate canonical controller/Atlas.

## E02

If current authority permits execution:
- implement only the currently authorized ordinary E02 scope;
- preserve immutable review/decision lineage and source-native temporal evidence;
- do not fold B-Minimal+ registry/service transition into ordinary E02 unless explicit authority now says so.

## E03

E03 is dependency-bound to exact E01/E02 lineage.

Bind E03 to the actual verified/accepted E02 successor outputs.

Do not substitute planned/proposed B-Minimal+ fingerprints.

Preserve historical sealed-v1 compatibility where governing contracts require it.

## E04

E04 remains bounded to generated/synthetic non-production rendering and exact output verification.

No protected/archive media.
No production render/export.

Use source-native timebase/PTS evidence; semantic/provider timestamps are candidate evidence only.

## E05

E05 follows exact E04 completion and closes technical/editorial QC, verifier, and digest-bound receipt flow inside current local-first authority.

## Cross-area coordination

Natural hard dependencies are observed.

If another area must own a genuine defect/contract/seam change, emit the appropriate immutable event on E's own ref.

Do not edit another area's coordination state.

## Authority boundaries

No:
- B-Minimal+ P0a/cutover authority assumption;
- protected/archive media;
- provider/cloud calls;
- model acquisition/change;
- production render/export;
- Gate promotion;
- destructive Git;
- concurrent shared Atlas/controller mutation.

## Terminal states

Use exactly one:
- `AREA_COMPLETE`
- `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`
- `WAITING_EXTERNAL_DEPENDENCY`
- `OWNER_ACTION_REQUIRED`
- `AREA_BLOCKED_INTERNAL`