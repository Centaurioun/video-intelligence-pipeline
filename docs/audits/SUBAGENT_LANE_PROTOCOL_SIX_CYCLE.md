# Subagent Lane Protocol — Six-Cycle Refinement Record

**Date:** 2026-09-12  
**Scope:** repository process design only; no Gate-0 implementation or real-media execution.  
**Subject:** `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`

This refinement uses six cumulative cycles. Early PASS does not stop the process. A cycle with no justified edit would be recorded as a verification pass rather than forcing changes.

## Cycle 1 — authority, safety, and scope

**Risk found:** giving every child generic read/write access could allow concurrent edits to `main`, authority widening, or accidental mutation of canonical files.

**Refinement:** made the main agent the sole integrator; prohibited child work directly on `main`; introduced explicit `REVIEW_ONLY` and `CANDIDATE_WRITE` modes; required exact base SHA and explicit write scope; preserved the repository-wide Luna Medium rule.

**Regression check:** review lanes remain able to inspect overlapping sources while only unique lane-owned output is writable.

## Cycle 2 — durability and data-loss resistance

**Risk found:** chat-only subagent reports disappear under context compaction and branch deletion can destroy rejected-but-useful findings.

**Refinement:** added git-backed lane memos under `docs/agent-runs/<run_id>/lanes/`; required committed evidence before handoff; separated evidence preservation from candidate-change acceptance; prohibited branch deletion until evidence/disposition is durable.

**Regression check:** a rejected code/doc patch can still leave an auditable memo on the canonical history.

## Cycle 3 — context-window efficiency

**Risk found:** returning full child transcripts, diffs, and logs to the main agent multiplies token usage and can exhaust the main context even when each child has its own large context.

**Refinement:** defined a compact handoff envelope carrying only status, branch/SHAs, memo path, changed paths, verdict, and blockers. The main agent retrieves details on demand from git/files.

**Regression check:** no information required for later reconstruction depends on the compact chat handoff alone.

## Cycle 4 — concurrency and integration correctness

**Risk found:** parallel writable agents can conflict even when they use separate branches, and a completed child can be mistaken for an accepted change.

**Refinement:** required exclusive writable path sets for candidate-write lanes; banned concurrent ownership of the same path; made shared run ledger main-agent-only; required explicit integration disposition (`INTEGRATED`, `REJECTED`, or `PARKED`).

**Regression check:** parallel review remains possible; canonical write integration remains single-writer controlled.

## Cycle 5 — lifecycle, failure recovery, and closure

**Risk found:** completed children can remain in UI/history, failed lanes can be deleted too early, and context reset can leave the main agent unsure what finished.

**Refinement:** added lane state machine, verify-before-close checklist, explicit harness close/terminate requirement when available, `COMPLETED_INACTIVE` fallback when no close primitive exists, worktree cleanup only after evidence preservation, and recovery from ledger/memos/SHAs after context compaction.

**Regression check:** UI history is not treated as evidence that an agent is active; unresolved work stays `PARKED` rather than being lost.

## Cycle 6 — simplicity, repository hygiene, and usability

**Risk found:** pushing one remote branch per subagent or storing raw transcripts would create branch/repository clutter and defeat the intended context savings.

**Refinement:** made lane branches local by default; canonical main integration is the normal remote durability surface; prohibited raw hidden reasoning/transcript dumps and oversized artifacts; defaulted nested delegation to off; kept one shared protocol plus concise lane memos.

**Regression check:** the workflow remains usable for review-only planning today and candidate-write implementation tasks later without changing the core protocol.

## Final refined design

The stable pattern is:

`main agent → isolated Luna Medium lane/worktree → durable committed memo/candidate branch → compact pointer handoff → main-agent verification/integration → durable ledger disposition → explicit child close → safe worktree/branch cleanup`

The repository, not the chat transcript, is the durable memory layer. The main context contains coordination and decisions; detailed child work remains addressable through paths and SHAs.

**Verdict:** `SUBAGENT_LANE_PROTOCOL_READY_FOR_REPOSITORY_USE`
