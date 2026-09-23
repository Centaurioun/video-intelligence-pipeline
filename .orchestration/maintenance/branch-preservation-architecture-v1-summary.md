# Branch Preservation / Reference Migration Architecture v1

**Mode:** design / analysis only  
**Canonical main at task start:** `01378575dddf4ac3bb84716db55599126daf7861`  
**Remote branches at task start:** **181**  
**Design branch:** `planning/branch-preservation-architecture-v1`

No branch deletion, merge, cherry-pick, product implementation, Gate execution, canonical-main mutation, tag creation, preservation-ref creation, or synthetic preservation commit is performed by this design.

## What changed since the original 178-branch analysis?

The original branch-intelligence snapshot was taken against canonical main `dbd3a55f16eafc219b3dda9e762d1bfd638382b4` and a 178-branch population.

Current main is exactly one ordinary parent-descendant commit later:

`dbd3a55... -> 01378575...`

The intervening commit, `docs: promote Gate-0 Revision-18 authority artifacts`, has one parent and canonically promotes these exact approved blobs:

- Gate-0 Rev18 design: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- V7 implementation plan: `aad90adfedd616eee25b8302ce4f937130462bd6`
- owner final-plan approval: `588072fab0a436881565b3ed522fc9ac8c7f222d`
- owner implementation authorization: `470d39c734e71aa32b7c82804e8ed5d73847bdf7`

Therefore the former Gate-0 authority integration candidates are **no longer integration blockers**. Their unique branch lineages are still not reachable from main, so their new cleanup posture is historical preservation before retirement.

The later Gate-1/Gate-2 convergence analysis also completed. It leaves both controller branches at:

- `controller/gate1/portfolio-v1` -> `RETAIN_UNTIL_EXECUTION_DISPOSITION`
- `controller/gate2/portfolio-v1` -> `RETAIN_UNTIL_EXECUTION_DISPOSITION`

Three branches existed after the old 178-branch baseline and before this design:

- `planning/branch-hygiene-analysis-v1` — preserve maintenance-analysis history before retirement;
- `planning/gate0-rev18-authority-promotion-v1` — exact alias of current main, direct-ready later;
- `planning/gate1-gate2-convergence-analysis-v1` — preserve convergence-analysis history before retirement.

This task adds one authorized design branch, making the design-time census 182.

## What is actually direct-delete-ready later?

**24 remote branches** meet the current design's remote `DIRECT_READY` criteria, subject to mandatory fresh revalidation immediately before any future deletion.

The original 23-member mechanical core was revalidated: every head is unchanged from the frozen analysis, every head was already reachable from the prior main, and the prior main is an ancestor of current main.

The 24th member is the now-redundant Gate-0 authority-promotion branch, whose head is exactly current main.

Exact set:

1. `ACTUALLY-LAST`
2. `DO_NOT_USE_5`
3. `DO-NOT-USE-placeholder-2`
4. `FINAL-ACCIDENT`
5. `I-AM-STUCK`
6. `NEVERMIND`
7. `NO-MORE-BRANCHES`
8. `STOP`
9. `___STOP___`
10. `__accidental_unused_branch_do_not_use`
11. `audit/post-astra-six-cycle-refinement`
12. `design/native-macos-gate0-execution-20260913-main`
13. `design/native-macos-gate0-execution-20260913-v2`
14. `docs/attempt4-reconciliation-v1`
15. `docs/persistent-index-real-media-reconciliation-v1`
16. `docs/persistent-index-terminal-reconciliation-v1`
17. `evidence-terminal-placeholder`
18. `last-mistake`
19. `mistake-6`
20. `planning/execution-portfolio-policy-promotion-v1`
21. `planning/gate0-rev18-authority-promotion-v1`
22. `reconciliation/post-four-gate-bootstrap-20260913`
23. `stop-creating-branches`
24. `tmp-noop-do-not-use`

No preservation tag/ref is needed for these branch heads because their histories are already reachable from canonical main.

`DIRECT_READY` is nevertheless **not present deletion authorization**. Future deletion still requires an exact-head recheck, open-PR check, current-reference check, and separate destructive authorization. Local branch/worktree deletion also requires Goal-0/local-state reconciliation.

## What must be preserved first?

The design classifies **135 current branches** as `PRESERVATION_REQUIRED` and another **17** as `REFERENCE_MIGRATION_REQUIRED`; the latter also require preserved reachability because their heads are not main-reachable.

Large preservation families include:

- `review/*`: 58 branches, 58 non-main-reachable heads;
- `planning/*`: long revision/planning lineages, including Gate-0 Rev18 predecessors and the maintenance analyses;
- `chatgpt/*`: Gate-0 revision/remediation lineage and preparation history;
- `experiment/*`: Gate-3 and semantic-index/pilot history;
- `implementation/*`, `diagnostic/*`, `integration/*`, `control/*`: execution and diagnostic history;
- audit/certification/research/portfolio/reconcile families where unique historical commits remain.

The eleven previously identified medium-confidence superseded sources were independently rechecked against their reported successors and remain **diverged**, so all require preservation before retirement:

- `acceptance/real-source-fvs-preflight-20260921`
- `diagnostic/real-preview-failure-portfolio-v1`
- `diagnostic/stage-b-signing-identity-root-cause-20260913`
- `experiment/gate3-builder-a-reuse-v1`
- `experiment/gate3-challenger-b-v1`
- `fix/real-preview-exact-interval-v1`
- `implementation/macos-stage-a-py314-continuation-20260913`
- `integration/real-source-fvs-integration-v1`
- `planning/functional-vertical-slice-implementation-plan-v1`
- `planning/functional-vertical-slice-v1`
- `planning/macos-stage-b-evidence-closure-20260913`

Five other medium superseded heads are contained by their reported successor, but that is used only to **prune redundant preservation parents**; it does not itself authorize deletion while the successor may also later be retired.

The four targetless historical branches remain preservation-required:

- `reconcile/post-stage-a-pass-20260913`
- `review/chatgpt-a-c-e-v1`
- `review/chatgpt-b-d-v1`
- `review/chatgpt-f-synthesis-v1`

## What current canonical references must migrate?

The fresh scan of the required current canonical documents found **20 live branch names**.

Two are intentionally operational and stay unchanged for now:

- `controller/gate1/portfolio-v1`
- `controller/gate2/portfolio-v1`

One occurs only as truthful origin provenance inside the frozen/current Execution Portfolio design:

- `planning/execution-portfolio-orchestration-v1`

That self-provenance line should remain byte-unchanged; the originating commit simply needs durable reachability before the branch is retired.

The remaining **17 branch references** occur in mutable current navigation/handoff surfaces and must migrate before those branches can retire:

- `archive/linux-bwrap-pre-macos-pivot-20260913`
- `archive/macos-native-pivot-base-20260913`
- `audit/gate3-functional-acceptance-reconciliation-20260915`
- `controller/gate0/portfolio-v1`
- `controller/gate3/portfolio-v1`
- `design/four-gate-portfolio-orchestration-20260913`
- `experiment/gate3-authority-protocol-v1`
- `experiment/gate3-functional-prototype-v1`
- `experiment/local-semantic-real-pilot-v1`
- `experiment/persistent-local-semantic-index-v1`
- `experiment/single-video-semantic-spike-v1`
- `integration/functional-vertical-slice-v1`
- `integration/local-semantic-pilot-v1`
- `planning/gate3-authority-protocol-v1`
- `planning/persistent-local-semantic-index-v1`
- `planning/superpowers-orchestration-v2`
- `portfolio/bootstrap-v1`

Primary current files involved:

- `docs/INDEX.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`

Migration should prefer canonical-main evidence/design paths already present there, plus exact immutable SHAs made reachable by the preservation root.

Examples:

- single-video and persistent-index branch navigation -> canonical files under `docs/experiments/`;
- FVS/local-semantic branch navigation -> their canonical reconciliation audits;
- old Gate-0 controller -> canonical Gate-0 Rev18 design/plan/owner approval/authorization;
- old Gate-3 controller/authority branches -> canonical Gate-3 reconciliation plus exact accepted functional/evidence SHAs;
- old four-Gate/bootstrap process references -> current Execution Portfolio documents, retaining old exact SHAs only as historical provenance.

The old section of `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` that still says the active topology is four Gate controller worktrees is a **STALE_REFERENCE**, not merely a preservation pointer: its own 2026-09-24 overlay supersedes that model.

Exact historical SHA references such as Stage-A closeout `95cb7c...` and Gate-0 continuation base `865c55c...` may remain unchanged; the preservation root must keep those commits reachable.

Historical audit/review/agent-run/certification/receipt documents are **not rewritten** merely because a historical branch is later retired.

## What branches must remain because of code/execution disposition?

### Gate 1

`controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`

Status: `RETAIN_UNTIL_EXECUTION_DISPOSITION`.

Future unblock condition:

- current benchmark/comparison layer canonicalized or explicitly replaced;
- useful historical tests/methodology dispositioned;
- history preserved;
- branch equivalence/reachability rechecked.

### Gate 2

`controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`

Status: `RETAIN_UNTIL_EXECUTION_DISPOSITION`.

Future unblock condition:

- measurement primitive dispositioned;
- useful reliability semantics canonicalized or explicitly replaced;
- historical M3 evidence preserved;
- history preserved;
- branch equivalence/reachability rechecked.

### Transition/workspace consolidation

`transition/workspace-consolidation-v2@8f43dc1fe2fd66bd87105b0f0d7529d268c54114`

Status: `CODE_DISPOSITION_REQUIRED_BEFORE_DELETE`.

Representative noncanonical executable surfaces are still absent from main, including:

- `src/gate0/feasibility/macos_stage_b_contract.py`
- `scripts/run-stage-b-feasibility.sh`
- `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json`

It must not be swept into a generic history batch.

### Open PR

The Dependabot branch at `58b60e3f8c350eb77c8497150323a711a0bb4692` remains `OPEN_PR_BLOCKED` because PR #1 is open and unmerged.

A separate large historical branch, `remediation/real-preview-autonomous-v1`, was checked for hidden code-disposition risk. Representative persistent-index, Gate-3 and FVS blobs are byte-identical to current main, and current main contains additional selected-stream guards in `real_source_service.py`. It remains preservation-required history, not a new product-integration blocker.

## Recommended preservation architecture

### Selected: hierarchical family-anchor DAG with one final immutable ref

Do **not** create one tag per retired branch.

Instead, a later separately authorized preservation execution should:

1. freeze the exact branch heads;
2. remove heads already reachable from main;
3. defer still-active/code/execution/PR-blocked branches;
4. globally prune any head proven ancestor of another selected preservation head;
5. group remaining maximal heads by family;
6. create reachability-only synthetic commits with at most **12 parents** each;
7. aggregate those leaf commits into a family root when needed;
8. aggregate family roots through additional <=12-parent nodes if needed;
9. create one final reachability-only root;
10. attach exactly one new immutable annotated preservation ref, proposed as:

`refs/tags/archive/history/branch-preservation-v1`

Every synthetic anchor commit must use the same frozen neutral canonical-main tree. Its parents exist **only to retain graph reachability**. The commit message and manifest must explicitly state `REACHABILITY_ONLY` / `NO_SEMANTIC_MERGE`.

Intermediate family/aggregate commits require **no named refs** because they remain reachable from the final root.

### Review family

For the 58 `review/*` branches, do not keep 58 branches or create 58 tags.

In the worst case before ancestor pruning, max fan-in 12 requires five leaf anchors for 58 heads, then one review-family root. Those commits are then covered by the same single final preservation ref.

### Individual preservation refs

**No new per-head preservation refs are proposed.**

A later per-head ref should exist only if a specific external consumer, legal/compliance requirement, or independently named authority contract requires a stable named ref that cannot be satisfied by:

- exact SHA;
- machine-readable preservation manifest;
- ancestry to the single immutable preservation root.

No such additional requirement was observed in this analysis.

The repository's four existing annotated pivot tags remain unchanged. They are not sufficient to preserve the two current `archive/*` branch heads because they point to older pivot commits, so those branch heads also enter the preservation DAG.

## Mechanical proof before future deletion

For every branch `B` selected for deletion, the future cleanup must prove one of:

`B_HEAD <= canonical main`

or

`B_HEAD <= immutable preservation root`

where `<=` means Git ancestor reachability.

Core checks should include:

`git merge-base --is-ancestor <B_HEAD> <CANONICAL_MAIN>`

or:

`git merge-base --is-ancestor <B_HEAD> <PRESERVATION_ROOT^{commit}>`

For preservation anchors, every synthetic anchor's tree must equal the frozen neutral tree SHA.

Deletion also requires:

- exact remote head still equals frozen manifest head;
- no open PR;
- no active execution role;
- current-reference migration closed/not required;
- code/execution disposition closed/not required;
- no required authority/evidence becomes unreachable.

After each deletion batch, ancestry must still succeed from the deleted head SHA to the retained main/root.

A SHA written only in a manifest is **not preservation** unless an actual retained Git ref keeps the commit graph reachable.

## Proposed future long-lived ref surface

Under the current blockers:

`ACTIVE_BRANCH_COUNT ≈ 5`

- `main`
- Gate-1 controller
- Gate-2 controller
- `transition/workspace-consolidation-v2`
- open Dependabot branch

If PR #1 resolves before cleanup, active branches can be approximately **4**.

Immutable preservation refs:

`IMMUTABLE_PRESERVATION_REF_COUNT ≈ 5`

- four existing annotated pivot tags;
- one new global branch-history preservation tag.

No new per-head tags are proposed.

Therefore:

`TOTAL_LONG_LIVED_REFS ≈ 10`

or approximately **9** if PR #1 resolves first.

This estimate does not assume Gate-1, Gate-2, or the transition branch will be resolved during the cleanup itself.

## Future destructive-cleanup phases

No phase below is executed by this design.

### Phase A — Freeze and reference-migration preparation

- refetch main, all heads, open PRs and tags;
- freeze candidate manifest;
- prepare exact current `INDEX` / `01` / `02` migration patch;
- do not rewrite historical documents.

### Phase B — Create and verify preservation DAG

- globally ancestor-prune preservation candidates;
- create <=12-parent reachability-only family/aggregate commits;
- create the one immutable final preservation ref;
- prove every preservation-dependent frozen head is an ancestor of that root.

### Phase C — Canonical current-reference migration

With separate explicit canonical-main authority:

- migrate current navigation/handoff references to canonical artifact paths or immutable reachable SHAs;
- record the preservation-root identity/manifest;
- leave Gate-1/Gate-2 operational branch refs unchanged.

### Phase D — Direct-ready pilot retirement

- revalidate all 24 `DIRECT_READY` heads;
- check PR/reference state again;
- only under separate explicit destructive authorization, retire those remote refs;
- verify main reachability after deletion.

### Phase E — Preservation-backed historical retirement

- retire historical families in bounded batches only after preservation-root proof;
- retire `review/*` as a family, not via one tag per reviewer branch;
- verify retained reachability after every batch.

### Phase F — Leave blockers intact

Do not retire:

- Gate 1;
- Gate 2;
- `transition/workspace-consolidation-v2`;
- the Dependabot branch while PR #1 remains open.

### Phase G — Goal-0/local convergence before local deletion

Separately inspect:

- local worktrees;
- dirty/untracked state;
- local-only commits;
- local-only branches/divergence.

Only afterward may any separately authorized local branch/worktree retirement occur.

## Design disposition

`READY_FOR_CLEANUP_PLANNING`

This means the preservation/reference-migration architecture is sufficiently specified to write a later destructive-cleanup plan. It does **not** authorize preservation-ref creation or branch deletion.
