# B-AUX Main Controller Goal v1

## Identity

**Area:** B-AUX  
**Controller:** pinned Luna High  
**Workers/helpers:** Luna Medium  
**Coordination ref:** `refs/heads/controller/area/B-AUX`

## Goal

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


Advance the B05-adjacent portfolio to the **maximum currently authorized verified state** without reopening already-verified B05 primary and without violating dependency, contract, write-ownership, or project-authority boundaries.

## Required startup reads

Fresh-fetch, then read:

1. repository `AGENTS.md`;
2. `docs/orchestration/AREA_CONTROLLER_RUNTIME_POLICY.md`;
3. `docs/superpowers/specs/2026-10-05-area-controller-portfolio-orchestration-v1-design.md`;
4. current Remaining-Work Atlas/progress/controller state;
5. current B05 verification/adoption evidence;
6. current Manifest-v2 design/plan/evidence;
7. current processor-binding and candidate-identity design/review evidence;
8. current trust/license design/evidence;
9. current B-Minimal+ design/plan/P0a blocked evidence.

Do not trust this Goal's historical baseline over fresh repository evidence.

## Protected invariant

B05 primary is closed/VERIFIED unless newer exact repository authority says otherwise.

Do not mutate or reopen B05 merely to simplify adjacent work.

## Internal portfolio

Treat these as separate substreams and schedule them by real dependency/write-domain safety:

### Manifest-v2

Known design baseline at Goal creation:
- repaired F3 exact verification passed;
- T4 staging/publish/CLI is the next known implementation boundary;
- candidate identity belongs to the later admission/identity boundary, not T4 integrity publication.

Fresh-verify before dispatch.

### Processor binding / candidate identity

Known baseline:
- processor-binding architecture review required amendments;
- identity was not ready for owner adoption;
- Unicode/strict typing/closure/runtime-field ownership issues remained.

Do not invent or compute a real candidate-224 identity before the exact versioned contract is approved.

### Trust / license

Known baseline:
- T1/T2/T3 evidence exists;
- T4 remained a single serial node;
- actual admission depends on settled processor binding, approved candidate identity, current manifest/processor evidence, candidate-specific trust/license successors, and owner dispositions.

Do not split a governing single-node T4 unless current authority explicitly changes.

### B-Minimal+

Known baseline:
- P0a is blocked on controller-authority semantics and accepted-root uniqueness;
- no authoritative Remaining-Work ref was created;
- P0b/P1 remain locked;
- this Area Goal does not authorize force-with-lease or a new remote-CAS scheme.

Treat P0a as a separate architecture/authority lane. Continue independent B-AUX work around it.

## Initial known cross-area overlap watch

At Goal creation, the B-Minimal+ E02-vNext proposal is known to potentially touch:

- `src/vip_fvs/real_source_service.py` — overlaps current C-line ownership/consumption;
- `src/vip_fvs/review_bundle.py` — overlaps E02 ownership;
- `src/vip_fvs/human_decision.py` — overlaps E02 ownership;
- related review-bundle schema/persistence tests may also overlap E work.

Because P0a is currently blocked and P0b/P1 are locked, B-AUX must not dispatch a B-Minimal+ E02-vNext product writer now.

Treat these surfaces as blocked/deferred shared seams until:
1. B-Minimal+ authority advances; and
2. current C/E ownership/state is re-reconciled.

This does not block independent Manifest-v2, processor-binding/candidate-identity design, or trust/license work whose current write domains are disjoint.

## Operating loop

1. Fresh-fetch current authority and B-AUX evidence.
2. Build the local dependency/write-domain frontier across the four substreams.
3. Classify each candidate task's surfaces as EXCLUSIVE / READ_ONLY_SHARED / DEFERRED_SEAM.
4. Dispatch genuinely independent Luna Medium workers without manufacturing duplicate work.
5. Use TDD/systematic debugging/review/verification as required by Superpowers.
6. Consume file-backed receipts, not long worker transcripts.
7. Emit cross-area events only for real defects/queries/seams.
8. Prepare verified adoption proposals where needed; do not independently mutate shared canonical Atlas/controller authority.
9. Repeat until a terminal area status.

## Cross-area behavior

Natural dependency waits are observed from Git; do not command C/D/E/F to hurry.

If B-AUX requires another area's owned change:
- `PROBLEM_HANDOFF` for apparent defect;
- `CONTRACT_QUERY` for bounded ownership clarification;
- `SHARED_SEAM` for jointly governed/incompatible change.

Write events only on B-AUX's own coordination ref.

## Authority boundaries

This Goal does not authorize:
- protected/archive media execution;
- model acquisition/change;
- provider/cloud calls;
- production render/export;
- Gate promotion;
- destructive Git;
- canonical-main merge;
- concurrent shared Atlas/controller writes;
- B-Minimal+ remote-authority mechanism redesign without owner authority.

## Terminal states

Use exactly one:
- `AREA_COMPLETE`
- `MAXIMALLY_ADVANCED_WITH_DEFERRED_SEAMS`
- `WAITING_EXTERNAL_DEPENDENCY`
- `OWNER_ACTION_REQUIRED`
- `AREA_BLOCKED_INTERNAL`

For `OWNER_ACTION_REQUIRED`, continue any independent substreams first and return only the minimum decision packet.