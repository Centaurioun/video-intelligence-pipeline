# Branch Hygiene Intelligence — Owner Summary

## Scope

Analysis-only branch intelligence for the 178 pre-existing remote branches observed on 2026-09-24.

No pre-existing branch was deleted, merged, rebased, force-pushed, retargeted, tagged, or preserved under a new ref.

The only authorized mutation in this task is the dedicated analysis branch:

`planning/branch-hygiene-analysis-v1`

Canonical main at analysis start:

`dbd3a55f16eafc219b3dda9e762d1bfd638382b4`

## Current state

Pre-existing remote branches analyzed: **178**

Top families at start:

- review/: 58
- planning/: 30
- chatgpt/: 18
- experiment/: 8
- control/: 5
- implementation/: 5
- audit/: 4
- controller/: 4
- design/: 4
- diagnostic/: 4
- integration/: 4
- docs/: 3
- archive/: 2
- research/: 2
- other/root/singleton families: remainder

Mechanical graph result:

- head reachable from current main: **24**
- divergent from current main: **154**
- exact current-main identity branches: **2** including main
- open PR branches: **1**
- exact duplicate-head clusters: several large accidental/documentary clusters

The large divergent count is why branch names alone are not a safe cleanup signal.

## Recommended future disposition counts

- KEEP_CURRENT: **2**
- KEEP_AUTHORITY_OR_EVIDENCE: **2**
- INTEGRATION_CANDIDATE: **5**
- PRESERVE_THEN_DELETE_CANDIDATE: **37**
- DELETE_CANDIDATE: **3**
- DUPLICATE_OR_EQUIVALENT: **20**
- SUPERSEDED_CHAIN_MEMBER: **109**
- UNKNOWN_NEEDS_INVESTIGATION: **0**

High-confidence future removal after required preservation/integration prerequisites: **136**

High-confidence direct cleanup classes excluding preserve-first branches: **116**

## Highest-confidence cleanup families

### review/

All **58** review branches are classified as SUPERSEDED_CHAIN_MEMBER.

The dominant Gate-0 review chains are successive review/remediation generations whose current authoritative successor is the Revision-18 authority/plan lineage.

Recommendation:

- do not retain the review branch swarm as active branches;
- preserve only exact heads if a specific historical/recovery need is identified;
- otherwise remove them after the authority lineage is canonicalized.

### accidental/root aliases

Fifteen root-level accidental/no-op names are exact duplicate/equivalent refs and are classified DUPLICATE_OR_EQUIVALENT.

Examples include:

- ACTUALLY-LAST
- DO_NOT_USE_5
- FINAL-ACCIDENT
- I-AM-STUCK
- NEVERMIND
- STOP
- ___STOP___
- __accidental_unused_branch_do_not_use
- stop-creating-branches
- tmp-noop-do-not-use

These names were not used as deletion evidence. Exact head/tree equivalence and main reachability were checked.

### planning/

Planning contains the largest mixed-value surface.

- 18 branches: SUPERSEDED_CHAIN_MEMBER
- 9: PRESERVE_THEN_DELETE_CANDIDATE
- 2: INTEGRATION_CANDIDATE
- 1: DUPLICATE_OR_EQUIVALENT

The Gate-0 Revision-18 V1-V7 plan/review chain should collapse around the exact approved V7 authority artifacts rather than retaining every predecessor branch.

### implementation/control/old diagnostics

- implementation/: all 5 SUPERSEDED_CHAIN_MEMBER
- control/: all 5 SUPERSEDED_CHAIN_MEMBER
- obsolete Stage-A/Stage-B diagnostic branches: mostly SUPERSEDED_CHAIN_MEMBER

These remain useful historical lineages but are no longer current writable execution surfaces.

## Critical integration candidates

These five branches must not be deleted before separate targeted integration decisions.

### 1. chatgpt/gate0-rev18-final-spec-closure-v1

Head:

`9bcdc6cebc8bd4b84fc6cc16ff687a582a19fe69`

Contains governing Gate-0 Revision-18 design spec:

`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

Exact blob:

`21e651503bff6dc2b369ad45923d16a3af8adf1c`

This exact governing spec is currently **absent from canonical main**.

Recommendation:

promote the exact authority artifact to canonical main in a separate bounded authority-integration step; do not blindly merge the branch.

### 2. planning/gate0-rev18-plan-v7-owner-approval-v1

Head:

`e41a9573e603d7442f43071eae5e15c6924fd8e7`

Contains approved V7 implementation plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`

Exact plan blob:

`aad90adfedd616eee25b8302ce4f937130462bd6`

Also contains owner final implementation-plan approval:

`docs/agent-runs/run-20260923-gate0-rev18-plan-v7-final-review-v1/owner-final-implementation-plan-approval.md`

Approval blob:

`588072fab0a436881565b3ed522fc9ac8c7f222d`

These artifacts are currently **absent from canonical main**.

### 3. planning/gate0-rev18-implementation-authorization-v1

Head:

`b16ed8eb21ade0e453301386286b877b2b182577`

Contains explicit owner implementation authorization:

`docs/agent-runs/run-20260923-gate0-rev18-implementation-authorization-v1/owner-implementation-authorization.md`

Blob:

`470d39c734e71aa32b7c82804e8ed5d73847bdf7`

It binds:

- authorized implementation base:
  `bd8ddce2eb024d927b2c8715d8545105479ae01c`
- approved V7 plan blob:
  `aad90adfedd616eee25b8302ce4f937130462bd6`

This authorization artifact is currently **absent from canonical main**.

### 4. controller/gate1/portfolio-v1

Head:

`fdb39ea358cbf8690321df2790696669818d91d6`

Current canonical handoff still references this Gate-1 controller.

The branch contains a real Gate-1 implementation surface absent from main, including:

- `src/gate1/`
- `schemas/gate1/`
- `scripts/verify-gate1.py`

Recommendation:

separate integration/convergence analysis against current main before any cleanup. Do not direct-merge during branch hygiene.

### 5. controller/gate2/portfolio-v1

Head:

`2ff37268d032af7287fc1f685e0e76f5b7654d2d`

Current canonical handoff still references this Gate-2 controller.

The branch contains a real Gate-2 implementation surface absent from main, including:

- `src/gate2/`
- `schemas/gate2/`
- `scripts/verify-gate2.sh`

Recommendation:

separate integration/convergence analysis against current main before any cleanup.

## Important preservation candidates

There are **37** PRESERVE_THEN_DELETE candidates.

Eighteen are still explicitly referenced by current canonical process/handoff material.

Examples include:

- audit/gate3-functional-acceptance-reconciliation-20260915
- certification/macos-stage-a-py314-post-remediation-20260913
- controller/gate0/portfolio-v1
- controller/gate3/portfolio-v1
- diagnostic/stage-b-provider-probe-observability-20260913
- experiment/gate3-authority-protocol-v1
- experiment/gate3-functional-prototype-v1
- experiment/local-semantic-real-pilot-v1
- experiment/persistent-local-semantic-index-v1
- experiment/single-video-semantic-spike-v1
- integration/functional-vertical-slice-v1
- integration/local-semantic-pilot-v1
- planning/execution-portfolio-orchestration-v1
- planning/gate3-authority-protocol-v1
- planning/persistent-local-semantic-index-v1
- planning/superpowers-orchestration-v2
- portfolio/bootstrap-v1

Before deleting any of these later:

1. decide whether current canonical references should be rewritten to immutable preservation refs or canonical artifacts;
2. create/verify the preservation ref only in the later authorized cleanup task;
3. verify exact former head;
4. only then remove the branch.

## Product/evidence lineage findings

### real-source FVS

`integration/real-source-fvs-mainline-v1` has **228/228 inspected runtime/test/schema blobs byte-identical to current main**.

Therefore its product implementation is already represented by main.

Its remaining reason to exist is historical/docs lineage, so it is a PRESERVE_THEN_DELETE candidate rather than an integration candidate.

Earlier real-source branches such as:

- acceptance/real-source-fvs-preflight-20260921
- diagnostic/real-preview-failure-portfolio-v1
- fix/real-preview-exact-interval-v1
- integration/real-source-fvs-integration-v1

are classified as superseded chain members.

### local semantic / FVS

Current main contains the accepted runtime surfaces from the local semantic/FVS work, while several historical branches retain earlier/different versions and evidence.

The current referenced pilot/evidence heads are preservation candidates rather than automatic merge candidates.

### Gate-3 historical candidate branches

Gate-3 builder/challenger/sandbox branches are historical candidate lineages and are not recommended for direct integration merely because they contain files absent from main.

The accepted Gate-3 functional/authority evidence heads should be preserved first if the branches are later removed.

## KEEP branches

KEEP_CURRENT:

- main
- dependabot/npm_and_yarn/reference-pack/recurser/source/frontend/npm_and_yarn-29cc12f3e6

The Dependabot branch has an open pull request and therefore remains current until that PR is dispositioned.

KEEP_AUTHORITY_OR_EVIDENCE:

- archive/linux-bwrap-pre-macos-pivot-20260913
- archive/macos-native-pivot-base-20260913

These are already explicit preservation/archive lineages.

## Proposed hypothetical post-cleanup surface

Current pre-existing branch count:

`178`

After adding this analysis branch, observed remote count should be:

`179`

If:

- duplicate/reachable branches are removed;
- superseded chains are removed after final checks;
- preservation candidates are replaced with exact durable tags/refs or canonical artifacts;
- the five integration candidates remain until separately resolved;
- the two archive branches remain;
- the open PR branch remains;
- main remains;
- this analysis branch remains;

then an evidence-supported future branch surface is approximately:

`10-15 remote branches`

This is a forecast, not cleanup authority.

If the integration candidates are later integrated and their branches retired, the steady-state branch count could be lower.

## Recommended next cleanup order

1. **First integrate/protect critical authority**
   - Gate-0 Revision-18 spec
   - approved V7 plan + owner plan approval
   - explicit implementation authorization

2. **Separately adjudicate product integration candidates**
   - Gate-1 controller implementation
   - Gate-2 controller implementation

3. **Then direct high-confidence cleanup**
   - exact duplicate/equivalent refs
   - fully main-reachable delete candidates
   - Gate-0 review/revision predecessor chains
   - superseded control/planning/implementation branches

4. **Then preservation conversion**
   - current canonical references to old evidence branches
   - selected audit/evidence/pilot heads
   - historical branches with unique recovery value

5. **Unknown/local last**
   - verify local worktree attachments during Goal-0/local convergence before any corresponding local branch/worktree deletion

## Important unknowns / limitations

- `LOCAL_WORKTREE_STATE=NOT_OBSERVED` for remote branches in this ChatGPT/GitHub-only analysis.
- A full repository-wide historical text-reference search for every one of the 178 branch names was not performed; current canonical authority/handoff references were explicitly checked.
- INTEGRATION_CANDIDATE means “must be separately reconciled before cleanup,” not “merge this branch wholesale.”
- No product behavior was tested in this branch-intelligence task.
- No deletion safety claim extends to local worktrees until Goal 0 reconciles the local repository.

## Six-Cycle disposition

- Cycle 1 — PASS: authority/scope/inventory integrity
- Cycle 2 — PASS: complete Git graph/reachability/equivalence
- Cycle 3 — PASS: semantic value/current relevance
- Cycle 4 — PASS: consolidation options assigned for all 178 branches
- Cycle 5 — PASS: destructive-risk falsification; no currently referenced branch is classified for direct deletion/superseded removal
- Cycle 6 — PASS: conceptual survivor surface reduced without executing cleanup

## Bottom line

The repository does appear reducible from roughly 178 historical branches to a low-teens branch surface.

However, cleanup should **not** start by deleting branches.

Three Gate-0 authority lineages and two Gate-1/Gate-2 implementation lineages must be resolved first.

After those five integration decisions, the majority of the branch surface is high-confidence historical/duplicate/superseded material suitable for bounded cleanup.
