# VIP Orchestrator succession handoff — EX-091

**Purpose and authority.** Administrative custody handoff only. This document records status and orientation; it releases no work. Existing Owner delegation policy (`docs/project/OWNER_DELEGATION_AND_EXECUTION_CONTINUITY.md`) remains binding. The successor must use Codex In-App Browser to communicate directly with the designated Principal Architect, read complete replies, and verify the current live native tool schemas before use.

**Architect route.** The active Principal Architect remains https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b1f1bf3-a178-83ed-9feb-1b22f9b5277f . This Owner-supplied destination supersedes historical conversation-routing URLs for the next Orchestrator.

**Outgoing identity and custody.** Outgoing native Orchestrator thread: `01a26fc7-e070-73a3-a239-5f67180544c6`. At closeout, no implementation, test, physical process, review, remediation, integration or worker operation remained active under this Orchestrator's authority. No new worker or lease was dispatched/transferred. Historical workers, reviewers, branch/worktree lanes, commits, PRs, accepted/rejected candidates, and dirty/untracked artifacts remain preserved; this closeout did not clean or delete them. Other native worktree records exist across the shared repository and are not asserted quiescent merely from Git state; no process-wide scan or termination was performed. No unresolved process custody was reported in the accepted C03 evidence. Any newly observed external lease/activity must be reconciled by the successor before writes.

**Portfolio disposition: 18/27 accepted.** C03 is `ACCEPTED_FOR_CONTROLLED_INTEGRATION` under EX-090 and C04 is `ACCEPTED_FOR_CONTROLLED_INTEGRATION` under EX-066. Accepted implementation is distinct from integration, runtime/operational qualification, practical product acceptance, and Gate promotion. C03's scoped operational qualification passed; C04's acceptance remains scoped to EX-066 evidence. Neither candidate has been integrated. C05 is not released. Other packages remain held/paused under EX-086 and later binding dispositions; this handoff does not change their status.

Current H3 dispositions, grouped to preserve prior package-level records:

| Package(s) | Current disposition |
|---|---|
| A01, A03, A04, A05 | Previously accepted with scoped evidence; no new work authorized |
| A02 | Historical outcome/custody remains `NOT_ESTABLISHED` / `NOT_OBSERVED`; retain its problem record; no relaunch authority |
| B01, B02 | Previously accepted as recorded; B02 is the exact integration baseline below; no integration released |
| C01, C02 | Previously accepted/frozen as recorded |
| C03 | Accepted for controlled integration, frozen; EX-090 |
| C04 | Accepted for controlled integration, frozen; EX-066; PR #363 |
| C05 | Not released |
| D01, D03 | Held under EX-086; D03 remains operationally delegated/conditioned as recorded |
| D02 | Accepted read-only assessment; W06/B3 operational work remains held |
| E01 | Accepted read-only audit |
| E02, E03 | Held/conditional; source-rights and dependency constraints remain applicable |
| F01, F02 | Held under EX-086 |
| F03 | Parked/blocked on native-dispatch attempt-history reconciliation; see `VIP-PROB-F03-ATTEMPT-HISTORY-001`; do not infer an unused attempt |
| G01 | Accepted read-only audit |
| G02 | Held/conditional |
| G03 | Held delegated operational work; rights/runtime prerequisites and separate release apply |
| H01, H02, H03 | Held; integrated acceptance, product acceptance, and optional release are separate decisions |

Exact accepted-progress count is 18/27, as recorded by the Architect. Package-level historical evidence and any later dispositions in `PROGRESS.md`, `WORK_ATLAS.json`, and `.orchestration/goals/VIP-EX-001/` remain authoritative; do not reinterpret grouped wording above as changing those records.

**Pinned identities and publication.**
- B02 integration baseline: `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`.
- C03 source/test: `a55a76eb6018aa8e0356b707b9c796469923ff9c`, tree `f12a517fed0fbef87369b6341dd57756b2b7e9bd`; branch `codex/vip-c03-final-convergence-20261214`; PR #372 OPEN/DRAFT/UNMERGED, head at this handoff preparation `14a899011d7a35db7d957fb14f654022743e894c`, base B02 `a25fca9...`.
- C04 accepted candidate: `660fd55e106170c9d577dba94eb3b3488fccef28`; PR #363, preserved as independent candidate.
- E02: conditional package; exact source/contract authorities are in WORK_ATLAS task packet and its later disposition. No E02 release is created here.
- Governance PR #348: branch `docs/vip-unified-integration-20261213`, verified incoming checkpoint `268374fbd49b987ba55b81a70577e89ed32a0ff5`, OPEN/DRAFT against `codex/vip07-r279-product-completion-20261213` at `de6a106b973b222d9911b9036b748c42c5fd8a98`.
- Canonical main: `8b726fdb38835b808deddf6a654b22575abb3889` at last verification; no main integration authority.
- C03 six final physical cases passed on its one frozen source/test identity; cumulative fixture-start budget is exhausted, 14/14. No additional starts are authorized. The Architect accepted the reported evidence without independently reproducing raw runs; external reference-pack integrity remains `SKIPPED / NOT_OBSERVED`. See C03 RUN-RECORD.
- PR #371 Antigravity candidate and all earlier Codex candidates/diagnostic branches remain preserved and are not selected, merged, or discarded by this handoff.

**Blockers and orientation.** F03 remains parked for unresolved prior-attempt history/native dispatch; G03 remains held on its operational and rights prerequisites. A02 historic receipt custody is not established. E02/E03 remain conditional on their recorded evidence and dependency contracts. These are not owner actions unless a later governing record explicitly says so. Intended future order, only as orientation: obtain a new Architect release; controlled C03/C04 integration; then C05; then dependency-safe D01/E03 work and downstream qualification. This is not execution authority. Preserve exact candidate identities and history; no force-push, reset, rebase, branch/worktree deletion, or history rewrite.

**Native Codex thread lessons (historical, not compatibility guarantees).** A minimal `create_thread` request historically succeeded with:

```json
{
  "target": {
    "type": "project",
    "projectId": "1c15c3b9-5df2-46fb-9d3b-285b8c2189ee",
    "environment": { "type": "local" }
  },
  "prompt": "<SELF-CONTAINED TASK PACKET>"
}
```

EX-067 / VIP-DIAG-002 report successful `list_threads({})`; a `source` argument was rejected. Earlier create attempts failed with `create_thread received invalid arguments` when unsupported/mismatched fields were included (including a top-level `projectId` outside the target). Verify live schemas and actual effective model/tool behavior before reuse; do not assume this payload remains valid. Resolve the actual native thread ID from current inventory/creation result, distinguish `clientThreadId` from native `threadId`, and verify host, project, cwd, isolated worktree, branch, HEAD/tree, status, model/reasoning, task grant and exclusive path lease before write authority. Preserve exact arguments/errors; never guess retries or duplicate a worker.

**Durable references.** Start with `AGENTS.md`, `docs/INDEX.md`, Owner Delegation and Lead Controller Continuity Protocols, `UNIFIED_PROJECT_HANDOFF.md`, `PROGRESS.md`, and `WORK_ATLAS.json`. Then consult `docs/superpowers/specs/2026-12-13-vip-unified-integration-orchestration-design.md`, `docs/superpowers/plans/2026-12-13-vip-unified-integration-portfolio-plan.md`, C02/C03/C04 task packets and accepted handoffs, `docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md`, and C03 `docs/agent-runs/2026-12-14-vip-c03-final-convergence/RUN-RECORD.md`. Current mutable references must be reverified. Historical startup/lease states do not release work.
