# H3-G01 — Frozen Core h3-g01-core-v1.0.0

This is the launch-stable H1-G task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies exact current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- exact dependency receipts/heads and evidence refs below

Repository/Git evidence wins over chat memory. H1-G converges completed roots; it does not reopen their settled architecture or widen execution authority.

## Goal

Compute the actual convergence surface from exact completed root candidates and durable handoffs, producing a deterministic resolution matrix without reopening settled architecture or mutating product code.

## Required deliverables

- Read the exact BUILD_GREEN candidate head, terminal receipt/handoff, changed paths, produced contract deltas, open Problems, and feature-review state for each of H3-A07, H3-B05, H3-C05, H3-D05, H3-E05, and H3-F03. Missing or ambiguous root identity fails closed.
- Calculate actual path overlap, shared-contract overlap, dependency-generation relationships, and stale-base conditions from Git/repository evidence; do not infer conflicts merely from chapter proximity.
- Emit a canonical convergence matrix classifying each interaction as NO_OVERLAP, MECHANICAL_ORDER_ONLY, CONTRACT_RECONCILIATION_REQUIRED, VERIFY_BLOCKED, REPAIR_BLOCKED, or PARKED_AUTHORITY with exact evidence refs and owner.
- For each real contract delta, identify only the smallest required reconciliation and which downstream candidate generation becomes stale. Never redesign settled architecture because a mechanical merge is inconvenient.
- Produce a deterministic integration order/resolution plan for G02, including exact immutable candidate heads, allowed conflict-resolution actions, required pre-integration reviews, and unresolved blockers.
- G01 is analysis/control-plane work only: it does not modify src/tests/schemas, merge product candidates, or claim system readiness.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-A07
- HARD_BUILD_DEPENDENCY: H3-B05
- HARD_BUILD_DEPENDENCY: H3-C05
- HARD_BUILD_DEPENDENCY: H3-D05
- HARD_BUILD_DEPENDENCY: H3-E05
- HARD_BUILD_DEPENDENCY: H3-F03

Every dependency identity is resolved at launch. If a consumed contract or candidate generation differs from the overlay/matrix, stop as `DIRTY_BY_CONTRACT_DELTA`, `BLOCKED`, or route bounded REPAIR as specified; never silently float to newer work.

## Consumed contract fingerprints

- canonical_contracts: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
- execution_portfolio_design: `ab92ab94584978e4c5d71450724b5b932ac80188`
- atlas_design: `164b8ebaa19beac8301be2f56fe2b66858722644`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/superpowers/specs/2026-10-03-remaining-work-execution-atlas-and-parallel-verification-design.md
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- all six exact terminal root candidate heads and their compact durable handoffs supplied by the Launch Overlay
- .orchestration/remaining-work/problems/ and VERIFY/REPAIR records relevant to those six roots

## Exclusive write domain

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
- Executor mode for this task: `PARALLEL_PORTFOLIO`.

## H4 decomposition guidance

- Dispatch independent read-only lanes for Git/path overlap, shared-contract delta reconciliation, open-Problem/verification-state audit, and integration-order falsification.
- No child writes product code. A single convergence-artifact writer owns the canonical matrix/resolution outputs after the read-only lanes return.
- A critic lane must attempt to prove each claimed conflict is only mechanical or each claimed no-conflict hides a shared-contract delta; unresolved ambiguity is BLOCKED, not guessed through.
- Do not require all six root feature reviews to be complete merely to analyze BUILD overlap; record review debt explicitly for G03 and block only interactions that actually require verified authority.

## Task-specific frozen contract

- Convergence begins from immutable root candidate heads; chat summaries are not candidate identity.
- A clean Git merge is not semantic proof, and a merge conflict is not automatically an architecture conflict.
- Canonical main remains untouched by G01.

## Focused verification hooks

- RED: missing terminal root head/receipt or a head not matching its receipt fails closed.
- RED: actual overlapping paths with identical bytes or mechanically ordered additions are not mislabeled semantic contract conflicts.
- RED: changed consumed-contract fingerprint marks only affected descendants DIRTY/REPAIR_BLOCKED rather than globally invalidating all roots.
- RED: unresolved shared-contract conflict cannot be converted into an integration instruction.
- RED: matrix bytes/digest are deterministic for the same exact root heads and evidence set.
- Run Atlas/convergence focused tests defined by the implementation when created; validate every matrix row has exact evidence refs and an allowed disposition.
- git diff --check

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
