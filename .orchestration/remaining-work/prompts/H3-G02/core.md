# H3-G02 — Frozen Core h3-g02-core-v1.0.1

This is the launch-stable H1-G task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies exact current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- exact dependency receipts/heads and evidence refs below

Repository/Git evidence wins over chat memory. H1-G converges completed roots; it does not reopen their settled architecture or widen execution authority.

## Goal

Assemble the exact G01-authorized root candidates on one isolated integration branch, resolve only enumerated convergence actions, and establish cross-system regression evidence without touching canonical main.

## Required deliverables

- Create/use an isolated integration branch/worktree from the exact BASE supplied by the Launch Overlay; bind the exact G01 matrix digest and six root candidate heads before any integration mutation.
- Integrate only the immutable root candidate generations named by G01, in its deterministic order. Mechanical conflict resolution is allowed only where the G01 row explicitly licenses it.
- If integration exposes a semantic/shared-contract issue not represented in G01, stop that resolution, create a bounded Problem/contract-delta record, and route the owning root to REPAIR; do not invent a cross-root architecture patch in G02.
- Run the cross-system regression families required by the merged surfaces, including current Atlas/source-authority/temporal/provenance/index/recovery/editorial/verification invariants as applicable to the integrated candidate.
- HEAVY_CPU work obeys resource-policy-v5 leases. Automated tests use generated/synthetic/non-protected fixtures only; no provider/cloud/model-download/protected-archive execution is introduced.
- Produce an exact integration candidate SHA/tree, merged-root identity vector, G01 matrix digest, fresh test evidence, remaining Problems, and any newly observed contract deltas. Do not merge to canonical main.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-G01

Every dependency identity is resolved at launch. If a consumed contract or candidate generation differs from the overlay/matrix, stop as `DIRTY_BY_CONTRACT_DELTA`, `BLOCKED`, or route bounded REPAIR as specified; never silently float to newer work.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- resource_policy_v5: `4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- H3-G01 exact BUILD_GREEN head, convergence matrix, resolution plan, and terminal receipt
- the six immutable root candidate heads named by G01
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml#blob=4e6f887a5b1e6b9855736adfe63fc6ac93ea5da9
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b

## Exclusive write domain

- src/
- tests/
- schemas/
- .orchestration/remaining-work/convergence/

Persist high-volume evidence under the task's run/convergence/verification artifact area; root context receives compact terminal receipts.

## Mandatory execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: parallelize genuinely independent read-only/test concerns where compatible with this task's executor mode.
- `ROOT_IS_CONTROL_PLANE`: root schedules, integrates/verifies, and adjudicates; substantive independent work belongs in children.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: refill useful capacity as children finish.
- `EXCLUSIVE_WRITER_OWNERSHIP`: no two active writers own the same mutable path.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not impose reviewer-after-every-inner-task loops.
- Use TDD for behavior changes, systematic-debugging for unexpected failures, and verification-before-completion for success claims.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN candidates enter feature-level review before convergence/current-main integration where applicable.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: verification debt blocks only candidates that actually depend on it.
- Executor mode for this task: `SERIAL_TIGHT_COUPLING`.

## H4 decomposition guidance

- Because product write domains converge here, SERIAL_TIGHT_COUPLING governs mutation order. Parallelize only read-only preflight and independent test families whose resource/write ownership is disjoint.
- Use one integration writer for src/tests/schemas conflict resolution; no competing product writers run concurrently on the integration candidate.
- Independent regression families may run concurrently within current resource leases; VERIFY does not authorize product mutation.
- Unexpected merge/test failure uses systematic-debugging and is mapped back to the smallest owning root or G01 matrix defect before any repair.

## Task-specific frozen contract

- G02 is the only H1-G task allowed to mutate product integration surfaces, and it does so only on an isolated integration branch.
- No clean-merge or test-pass claim grants production, Gate promotion, protected-media, or provider authority.
- Canonical main integration is outside G02.

## Focused verification hooks

- RED: integration refuses a root head, order, or matrix digest different from G01.
- RED: an unlicensed semantic conflict cannot be resolved by the integration writer.
- RED: stale-base/root-generation change invalidates the integration attempt rather than silently floating to newer work.
- RED: cross-system regressions preserve evidence classes, source immutability, source-native PTS authority, local-first/no-egress boundaries, and non-production preview scope.
- Run the exact cross-system suite named by G01 plus all focused regressions for materially overlapped contracts.
- Run current workspace/source-authorization checks and git diff --check.
- Record all command outputs/exit codes against the exact integration candidate before BUILD_GREEN.

Evidence before claims: completion requires exact candidate identity plus freshly observed verification. Do not treat a clean merge, worker success message, or historical test result as current evidence.

## Failure policy

- Unexpected failures use systematic-debugging before any fix.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated work continues.
- Authority/provenance/source-integrity failures fail closed.
- Real contract deltas create narrow invalidation/repair; unrelated implementation churn does not.
- Do not ask the owner to decide routine convergence mechanics already frozen here.

## Prohibited scope

- protected/archive-media execution unless separately and currently authorized for exact sources/scope
- provider/cloud inference or transport
- model/checkpoint/weights download or silent model/runtime substitution
- production render/export/publication/distribution
- Gate promotion, benchmark-winner claims, real Gate-2 M4 claims, or archive-scale readiness claims
- semantic/model timestamps promoted to exact edit boundaries
- seconds-times-nominal-FPS inference for VFR/source-frame work
- source/archive mutation, replacement, deletion, or destructive cleanup
- reopening settled architecture merely to make parallel-root integration convenient
- integrating an unreviewed root where H3-G03 has a HARD_VERIFY dependency
- canonical-main product integration from H3-G01/H3-G02 without separate current authorization
- destructive Git: hard reset, git clean, force push, reflog/prune/destructive worktree cleanup

## Terminal receipt

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `VERIFYING`, `VERIFIED`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`.
