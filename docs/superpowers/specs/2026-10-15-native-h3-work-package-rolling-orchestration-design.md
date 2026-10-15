# Native H3 Work-Package Planning and Rolling-Frontier Orchestration — Design v1

**Date:** 2026-10-15
**Status:** OWNER-APPROVED DIRECTION; VERSIONED DESIGN CANDIDATE AWAITING EXACT-ARTIFACT REVIEW.
**Scope:** planning and the later operational model for Video Intelligence Pipeline (VIP); does not activate a Portfolio, a DAG, grants, leases, Gate promotion or any worker source write.
**Owner intent:** Coordinators primarily coordinate. Medium-sized H3 jobs are assigned to fresh native project-bound Codex threads; independent jobs run concurrently, and an empty safe slot is refilled as soon as a newly eligible job exists.

## 1. Problem and success

The previous operating pattern concentrated substantial coding, test triage, sign-off discussions and context in a long-lived Coordinator, often using many in-process subagents. Subagent count did not prove simultaneous independent work or native root dispatch. Long contexts required repeated compaction and could cause redundant evidence/authority rechecking.

The desired pattern is **one or more area Coordinators as orchestrators** with a thin portfolio H0 over shared dependencies/capacity. A Coordinator may code only when an operation genuinely cannot be safely/economically delegated (small inseparable integration, incident mitigation, or control-plane state requiring that one writer). The default for substantive isolated development, testing, debugging, fixtures or review is a fresh native H3 thread, not the Coordinator's own working context.

**Success is measured by accepted, independently verifiable deliverables per wall-clock time**, not thread count, agent count, nominal completion, or lines of code. Compare end-to-end completion, cost if observable, duplication, stale-base events, coordination overhead and usable milestone receipts.

## 2. Authority and evidence — do not conflate two programs

There are at least two distinct planning/authority surfaces:
- The **Remaining Work Execution Atlas** on canonical main, with H1 A–G, H2 and H3 nodes. Main's snapshot can be stale relative to the independently preserved terminal local-first H3 authority; its 57-node structure and historical state labels must not be read as today's unqualified execution authorization. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` explicitly notes 33 historical H3 VERIFIED for the *then-authorized local-first scope*, and incomplete main control-plane synchronization.
- The **VIP V2 M0–M5 proposed portfolio** pinned by `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json` and `docs/goals/vipv2-portfolio-controller-goal-template.md`. The 28-node v0.4 DAG at source ref `2ea14e17ca9795ab3dcf703d3652f20814afc98e` records `REVISED_CANDIDATE_AWAITING_INDEPENDENT_REVIEW`, and the manifest is `NON_OPERATIVE_DOCUMENTARY_CONFIGURATION`, with no READY-authorized worker roots. Planning must not silently adopt that DAG, promote its work, or replay accepted historical Tasks 1–5.

Each planning item must record its **source lane**, source commit/tree/blob, historical/current claim, and separately verified current authority. Never transfer H3 states between these scopes by matching ID strings alone. A published candidate is evidence, not READY, accepted production, or owner-issued execution permission.

Current governing references to inspect afresh on every execution epoch:
`AGENTS.md`; `docs/project/{00_PROJECT_CHARTER,01_CURRENT_STATE_AND_HANDOFF,02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN,STATE_MAINTENANCE_PROTOCOL}.md`; `docs/architecture/{THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL,REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL,MAIN_AGENT_SYNC_PROTOCOL}.md`; `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`; `.orchestration/remaining-work/CONTROLLER_START_HERE.md`.

Authority precedence remains explicit owner decision > governing/frozen specs > approved design > executable plan > exact task packet > coordinator > worker choice. Do not manufacture active issuer/trust, resource or source authorization evidence.

## 3. Responsibility hierarchy

```mermaid
flowchart TD
  OWNER[Owner: scope and irreversible decisions] --> H0[H0: portfolio integrator/capacity arbitration]
  H0 --> HA[H1-A: area coordinator]
  H0 --> HB[H1-B: area coordinator]
  H0 --> HF[H1-F: area coordinator]
  HA --> H3A[Fresh native H3 workers]
  HB --> H3B[Fresh native H3 workers]
  HF --> H3F[Fresh native H3 workers]
  H3A --> V[Independent VERIFY and compact Git handoff]
  H3B --> V
  H3F --> V
  V --> H0
```

- **H0** maintains the cross-area dependency DAG, one controlled integration path, global/adaptive capacity, shared-contract ownership, priority, canonical evidence and open Problems. H0 does not take over normal H3 implementation.
- **H1 area Coordinators** maintain their chapter's work-package frontier and exact grants/paths; they partition, dispatch, monitor, independently verify, adjudicate incidents and refill useful capacity. They may perform exceptional bounded coding with written justification and tests/review.
- **H2** is a conceptual subsystem/milestone grouping; it need not be a separate thread.
- **H3** is the independently deliverable/testable execution unit and ordinarily one *fresh* native Codex thread with self-contained task packet, isolated context and verified worktree. An indivisible larger H3 may run longer.
- **H4 subagents** are optional in-process bounded helpers inside H3 or for independent planning/review shards; they are not substitutes for native H3. Do not force a deeper delegation tree. A subagent's output is not an authority or exact Git identity.

## 4. Right-size H3: semantic units, not arbitrary page/time quotas

An H3 is worth an isolated thread when it has (a) one coherent capability or defect family, (b) a bounded file/contract owner, (c) independently testable acceptance, (d) reviewable result, (e) real reuse/integration value. Fold trivial scaffolding, one-off lookups and tiny checks into neighboring H3; do not manufacture H3s to occupy slots. Split oversized work only when independent ownership and test gates exist.

Heuristic classification:
- **MICRO:** a lookup, hash check or a trivial adjustment; absorb into a parent worker/Coordinator, not a fresh native thread.
- **MEDIUM (default):** a coherent module, contract adapter, fixture suite, bounded remediation family or reproducible integration slice with tests and review.
- **LARGE INDIVISIBLE:** a single tightly coupled transaction or protocol whose separation would violate safety; may be longer; mark the split rejection rationale.
- **TOO LARGE:** multiple independent modules or review surfaces; split along stable interfaces, not randomly by LOC or 30-minute quotas.

Time estimates (e.g. 30–90 minutes) may be calibration hypotheses, never absolute acceptance constraints. Record estimated and measured elapsed time when observed.

## 5. Discover and reconcile rather than regenerate

For each H1 area:
1. Enumerate active and historical H2/H3 items from the actual, pinned Atlas and authoritative terminal state; note stale snapshots and explicit accepted limits.
2. Map canonical product source, tests, specs, historical candidate/source receipts, current candidate branches and uncommitted local items separately.
3. Classify each item as `SATISFIED_IN_ACCEPTED_SCOPE`, `REUSABLE_CANDIDATE_PENDING`, `DELTA_REQUIRED`, `NEW_MISSING_CAPABILITY`, `BLOCKED_BY_HARD_GATE`, or `NOT_OBSERVED`. This is a **planning classification**, not an Atlas rewrite.
4. Describe meaningful, moderate H3 packages **only for real deltas**. Preserve old IDs and provenance; successor IDs must be versioned and new, not silently replacing prior Frozen Cores.
5. Define exact dependency types: **INDEPENDENT**, **SOFT_DEPENDENCY** (candidate build may proceed on frozen proposed interface but acceptance requires lineage), **HARD_DEPENDENCY** (cannot begin before verified prerequisite), **HARD_VERIFY**, **RESOURCE**, **SHARED_CONTRACT**.
6. Identify cross-area contracts and a single prospective owner; no two simultaneous writers on a shared path.
7. Return evidence-backed proposed packages and disputed assumptions for cross-area arbitration.

## 6. Work-package schema (planning output)

Each proposed package must include:
`package_id`, `source_program`, `H1/H2/H3`, `title`, `classification`, `exact_source_refs` (commit/tree/blob), `problem_or_gap`, `in_scope`, `out_of_scope`, `deliverables`, `consumed_contracts`, `produced_contracts`, `dependencies`, `shared_contract_owner`, `proposed_read_paths`, `proposed_exclusive_write_paths`, `suggested_worker_model`, `resource_class`, `tests`, `review_gate`, `completion_evidence`, `relative_size`, `split_or_merge_reason`, `authority_requirements`, `execution_admissibility`, `risk`, `uncertainty`, and `owner_decision_if_any`.

Explicitly label: **PLANNING_PROPOSAL / NOT_DISPATCH_AUTHORITY**. A design suggestion must not self-label READY. For cross-area interactions include an interface-change proposal and consumer impact list rather than altering registries.

## 7. Rolling-frontier execution model (future, NOT activated by this spec)

At each active Coordinator iteration:
- Recompute only genuinely READY + authorized work from frozen dependencies, source/grants, active task/local resource leases, unique worktree and exclusive paths.
- Rank by unblock value/critical path, measured integration risk, resource cost, verification burden and confidence. Never turn a score into a gate override.
- Start all useful eligible independent *native* workers before waiting for any one. A long indivisible H3 is allowed beside short/medium H3s.
- Monitor via `wait_threads`, `read_thread` and bounded cursors; receive compact receipts, independently verify exact commit/tree/paths/contracts/tests/review, and record disposition.
- On acceptance, release that writer's ownership; immediately refill a safe capacity slot with newly eligible work. Run BUILD, VERIFY and REPAIR concurrently unless true HARD gates intervene.
- Detect stale consumed contracts and stale base *before* integrating downstream work. Put stale work into bounded REPAIR or blocked state; preserve its provenance.
- Never confuse native `create_thread` with in-process `spawn_agent` or `fork_thread`. The first worker turn is READ_ONLY until actual project/worktree/branch/base/scope binding is verified. Pending `clientThreadId` is not usable as native thread ID; do not retry ambiguous creations.
- The runtime does not evidence autonomous scheduling after the live Controller turn exits. Plan a durable continuation checkpoint and a new active turn, not a fictional persistent daemon.

No fixed number (5, 10, 15) is mandated. Parallel capacity is adaptive and bounded by actual independent READY work, path/contract conflicts, workload, project machine resources, and measured leases; heavy FFmpeg/model/GPU classes obey separate explicit rules.

## 8. Two-area planning pilot (owner-approved direction)

**Provisional pilot areas: B and D**, selected because their existing published candidates create useful baseline/delta and interface-ownership test cases without involving currently active F01 and E04 source writers:
- **B:** semantic-retrieval lineage/contract and B04→B05 compatibility; candidate `execution/ag-b05-03-candidate-reconciliation@e40cb22412ca2b7af5b9bc185b6407f2afc699b7`. Include B04 verified/historical evidence separately; include C05 only as a dependency/consumer, not as C-area source ownership.
- **D:** query modality and Gate-1 harness relationships; candidates `candidate/ag-d02-07-query-contracts@f85ab74ef470d559d069d84de7730ea03ca6dfb0` and `execution/ag-d05-08-readiness-20261015@2da9ae79f34494091c3ccaecc14431be3d72d4b7`. Flag D05's known stale-base/divergence hazard; no blind merge. B/D share retrieval interface surfaces; these are proposal-level collision checks, not permission for either to write the shared implementation.

These are **planning roots, not H3 source implementation workers**. The two roots may analyse concurrently and use independent H4 read-only review shards. Their only outputs are versioned planning packets in disjoint namespaces and compact, grounded reports. No Atlas/Controller/prompt-index changes.

Pilot progression: independent B and D reports → cross-area arbiter checks duplicates/contract conflicts → owner reviews revised decomposition and capacity measurements → remaining relevant H1 areas receive planning packets; do not spawn execution H3s during pilot.

## 9. Objective acceptance / evaluation

A successful pilot is not “two threads created.” Demand:
- Two correctly identified distinct project-bound native thread IDs; isolated context; exact same immutable canonical source anchor; no assumptions from inherited chat.
- Observed overlapping *analysis* sessions (timestamps/status evidence); no claim of concurrent implementation.
- B and D packets identify accepted vs proposed evidence without re-promoting prior H3 VERIFIED or draft VIP V2 DAG.
- Each proposed H3 is medium/indivisible and independently reviewable, with dependencies, exact paths, test/acceptance criteria, no duplicate “busywork”.
- All B↔D and B/D↔C shared interfaces are explicit; conflicting write scopes routed to arbitration.
- Zero source edits, real/provider calls, model downloads, archive execution, Gate promotion, signer/grant/lease or controller mutations.
- Independent skeptical review of exact candidate planning artifacts; unresolved findings and deviations recorded rather than suppressed.
- Control-plane token/context efficiency is evaluated only by observed useful facts (elapsed, compact handoffs, replay/redundancy); no invented token or weekly allowance measurements.

## 10. Failure handling and rejected alternatives

Do not dispatch a write root if contract, exact path owner, grant, lease, base or review gate is missing; planning and read-only evidence recovery can proceed independently. Escalate only genuine owner decisions, not normal bugs, after bounded systematic-debugging. For tool communication failures, record actual native IDs/error/cursors and stop after bounded checks.

Rejected for now:
1. One giant Coordinator that writes all code and plans everything — context pressure, serial bottleneck.
2. A new native thread for each tiny check — startup/context overhead and fake parallelism.
3. One thread per every H2 regardless of work — fixed hierarchy creates duplicate supervision.
4. Rebuilding the entire historical Atlas — erases accepted provenance and duplicates work.
5. Treating existing 28-node VIP V2 draft as operative — conflicts with its recorded status.
6. Maximizing thread count for its own sake — increases conflict and cost.
7. Creating new trust/lease frameworks just to make a planning worker READY — unnecessary for read-only planning.

Reconsider when: measured workload proves medium-task splits inefficient; independent active capacity exceeds current scheduler; a verified source/contract resolution requires a different cut; or actual persistent scheduler capability is separately implemented and approved.

## 11. Boundaries and sign-off

Design direction approved by owner in this chat. **This written design itself is a candidate pending exact-artifact independent review and explicit implementation/pilot launch disposition.** No automatic main merge. No archive/protected media, downloads, provider egress, production rendering/export, Gate decisions, F01/E04 authority changes, destructive Git, trust enrollments or source changes.

Companion: `docs/superpowers/plans/2026-10-15-h3-work-package-planning-pilot-plan.md`.
