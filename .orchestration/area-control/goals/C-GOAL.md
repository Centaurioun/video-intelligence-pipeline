# C Main Controller Goal v1

## Identity

**Area:** C  
**Controller:** pinned Luna High  
**Workers/helpers:** Luna Medium  
**Coordination ref:** `refs/heads/controller/area/C`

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


Advance the C execution spine `C03 -> C04 -> C05` to the **maximum currently authorized verified state** while preserving exact dependency order, contract attribution, and exclusive write ownership.

## Required startup reads

Fresh-fetch, then read:

1. repository `AGENTS.md`;
2. `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`;
3. approved Area-Controller v1 design;
4. current Remaining-Work Atlas/progress/controller state;
5. current H3-C03/C04/C05 cores, overlays, receipts, Problems, verification/reconciliation evidence;
6. current B05 adopted evidence consumed by C05;
7. current B02/C02 and other exact dependencies consumed by the C chain.

Historical baseline below is orientation only.

## Historical baseline to verify

At Goal creation:
- C03 = `DIRTY_BY_CONTRACT_DELTA`;
- C03 Task3+Task4 candidate had exact v1.0.2 conformance evidence;
- full C03 remained incomplete because Task5/full successor reconciliation was not closed;
- C04 = PLANNED and hard-depends on full C03;
- C05 = PLANNED and hard-depends on C04;
- B05 side of C05 was already satisfied.

Do not promote these statements over fresher repository evidence.

## Required sequencing

### C03

First determine the exact remaining C03 work.

Do not redo already verified/conforming work unless current evidence requires it.

Complete/repair only the missing bounded scope, then obtain exact review/verification.

### C04

Do not dispatch C04 implementation until full C03 exact dependency requirements are satisfied.

Reconcile C04 consumed contracts against the actual accepted C03 output.

### C05

Do not dispatch C05 implementation until C04 is exact-complete under current authority.

Fresh-verify the B05 consumer side rather than relying on old receipt language.

## Concurrency

Within a node, parallelize only genuinely independent discovery/tests/reviews that do not share write ownership.

The C03→C04→C05 hard-build spine remains serial where governed.

## Cross-area seam awareness

At design time, the known exact file-level C/D overlap was:

`src/vip_fvs/cli.py`

Fresh-check file, contract, dependency, and authority overlap before every writer.

D is not initially active, but if a D controller/ref becomes active and a current C task requires a conflicting change:
- freeze only the conflicting scope;
- emit a `SHARED_SEAM` packet;
- continue independent C work.

Do not directly merge a D branch or edit D's coordination ref.

## Adoption behavior

C may produce exact verified candidate/adoption proposals.

C Main does not become a concurrent shared Atlas/controller writer.

Shared project-state adoption remains serialized through separately authorized controller authority.

## Authority boundaries

No:
- protected/archive media;
- model/provider expansion;
- production/Gate promotion;
- destructive Git;
- automatic canonical-main merge;
- dependency bypass;
- silent contract fingerprint substitution.

## Terminal states

Use exactly one:
- `AREA_COMPLETE`
- `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`
- `WAITING_EXTERNAL_DEPENDENCY`
- `OWNER_ACTION_REQUIRED`
- `AREA_BLOCKED_INTERNAL`