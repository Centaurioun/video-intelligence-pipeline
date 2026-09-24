# Branch Preservation and Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for execution. Do not use subagent-driven-development reviewer topology for this repository-maintenance program; Git/ref administration is serialized and this plan uses deterministic graph predicates rather than review swarms. Steps use checkbox syntax for tracking.

**Goal:** Reduce the remote historical branch surface safely by first freezing the live graph, computing an irredundant preservation set, constructing one verified reachability-only preservation DAG, migrating current mutable branch references, and only after separate explicit owner authorization retiring bounded branch batches with complete recovery evidence.

**Architecture:** Implement the approved OPTION_B_HIERARCHICAL_FAMILY_ANCHOR_DAG_WITH_ONE_FINAL_IMMUTABLE_REF. Synthetic commits use one frozen canonical-main tree, have fan-in at most 12, and exist only to make selected historical commits reachable; they never merge or select product content. Intermediate synthetic commits receive no long-lived refs; one final immutable annotated tag, refs/tags/archive/history/branch-preservation-v1, is the durable repository preservation root.

**Tech Stack:** Git CLI and Git plumbing (rev-parse, merge-base, cat-file, commit-tree, tag, ls-remote, fetch, push), POSIX shell, Python 3 standard library for deterministic JSON/graph calculations, GitHub PR/ref observation where required, repository Markdown/JSON maintenance artifacts.

**Spec:** .orchestration/maintenance/branch-preservation-architecture-v1.json and .orchestration/maintenance/branch-preservation-architecture-v1-summary.md at planning/branch-preservation-architecture-v1@db696c9ab4feaf7b5c4da43ab7d62ec1db84d58c.

## Frozen planning inputs

- Canonical main: 01378575dddf4ac3bb84716db55599126daf7861
- Preservation architecture: planning/branch-preservation-architecture-v1@db696c9ab4feaf7b5c4da43ab7d62ec1db84d58c
- Branch intelligence: planning/branch-hygiene-analysis-v1@ca28eeb66964314e35324d12a565398d208527e4
- Gate-1/Gate-2 convergence: planning/gate1-gate2-convergence-analysis-v1@21605e74dd0c6eec50cbe34b1266ba7996aecb47
- Remote branch census before this plan branch: 182
- Current plan branch: planning/branch-hygiene-cleanup-plan-v1, created from exact frozen main
- Preservation design readiness snapshot: DIRECT_READY=24, PRESERVATION_REQUIRED=135, REFERENCE_MIGRATION_REQUIRED=17, CODE_DISPOSITION_REQUIRED=1, EXECUTION_DISPOSITION_REQUIRED=2, OPEN_PR_BLOCKED=1, ACTIVE_BRANCHES=2, UNKNOWN=0
- Current open PR blocker: PR #1, head dependabot/npm_and_yarn/reference-pack/recurser/source/frontend/npm_and_yarn-29cc12f3e6@58b60e3f8c350eb77c8497150323a711a0bb4692, currently open and unmerged

## Global Constraints

1. This plan is not destructive authority. Plan approval permits only the explicitly approved future preparation scope.
2. Preservation commit/tag creation requires a separate explicit owner authorization after STATE_2_DAG_MANIFEST_FROZEN.
3. Canonical-main reference migration requires a separate explicit owner authorization for the exact docs/recovery commit.
4. Branch deletion requires a separate explicit owner authorization after STATE_5_PRE_DELETE_VERIFIED. The hard boundary is DESTRUCTIVE_EXECUTION_AUTHORIZATION_REQUIRED.
5. Never force push, rebase, hard reset, git clean, reflog-expire, prune recovery objects, or delete worktrees as part of this program.
6. Never delete or move a branch whose live head differs from its frozen cleanup manifest head.
7. Never treat semantic labels such as SUPERSEDED_CHAIN_MEMBER as deletion authority.
8. Local worktree/dirty/local-only state remains outside remote cleanup authority. Any local deletion waits for the later Goal-0 local convergence task.
9. Gate-1 and Gate-2 controller branches remain RETAIN_UNTIL_EXECUTION_DISPOSITION.
10. transition/workspace-consolidation-v2 remains CODE_DISPOSITION_REQUIRED_BEFORE_DELETE.
11. An open-PR branch remains OPEN_PR_BLOCKED until the PR is re-queried and dispositioned.
12. Historical audits, review records, agent-run evidence, frozen designs, certification records, and receipts remain byte-unchanged when their old branch references are truthful provenance.
13. The one final preservation tag is immutable: no force-update, deletion, or retargeting is permitted under this plan.
14. Branch-count reduction is an outcome of proven reachability and completed dispositions, never a numeric quota.
15. Product code, Gate behavior, scientific evidence classes, and Gate maturity are outside this cleanup plan.

## Review Focus

These are the five failure modes that every execution must explicitly test with the owning phase's deterministic checks:

1. **Stale cleanup input:** any branch or governing head moves after freeze. Expected behavior: STOP_STALE_INPUT before preservation or deletion.
2. **Under-preserved history:** a retiring head is not an ancestor of canonical main or the immutable preservation root. Expected behavior: STOP_UNCOVERED_HEAD.
3. **False semantic merge:** any synthetic anchor tree differs from the frozen neutral tree. Expected behavior: STOP_ANCHOR_TREE_MISMATCH.
4. **Broken current navigation:** a retired branch name remains required by current INDEX/01/02 or a replacement target is absent. Expected behavior: STOP_REFERENCE_MIGRATION_INCOMPLETE.
5. **Blocker leakage:** Gate-1, Gate-2, workspace-consolidation, open-PR, or other newly active branches enter a generic deletion batch. Expected behavior: STOP_BLOCKER_INCLUDED.

## Execution state machine

STATE_0_INPUT_FREEZE
-> STATE_1_PRESERVATION_SET_FROZEN
-> STATE_2_DAG_MANIFEST_FROZEN
-> PRESERVATION_OBJECT_CREATION_AUTHORIZATION_REQUIRED
-> STATE_3_PRESERVATION_GRAPH_CREATED
-> CANONICAL_REFERENCE_MIGRATION_AUTHORIZATION_REQUIRED
-> STATE_4_REFERENCE_MIGRATION_COMPLETE
-> STATE_5_PRE_DELETE_VERIFIED
-> STATE_6_DESTRUCTIVE_AUTHORIZATION_REQUIRED
-> STATE_7_BATCH_CLEANUP
-> STATE_8_FINAL_VERIFICATION

States 3 onward are future execution states. This plan-generation task stops after this document is written and verified.

## Future writable surface

Use one isolated maintenance worktree on the already-created planning/branch-hygiene-cleanup-plan-v1 branch for STATE_0 through STATE_2 preparation. Do not create another planning/review/certification branch merely to execute this plan.

Before execution, invoke superpowers:using-git-worktrees. If the plan branch is already checked out in a linked worktree, reuse it. Otherwise create an isolated worktree through the harness-native worktree mechanism if available. Worktree/ref administration remains serialized.

Future preparation artifacts on the plan branch:

- .orchestration/maintenance/branch-hygiene-cleanup-v1/population.json
- .orchestration/maintenance/branch-hygiene-cleanup-v1/maximal-preservation-heads.json
- .orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-dag-plan.json
- .orchestration/maintenance/branch-hygiene-cleanup-v1/deletion-batches.json

After STATE_3 creates actual synthetic objects, the exact object identities and recovery mapping are written locally as:

- .orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json

That file, together with the reference-migration patch, is committed to canonical main only after separate explicit owner approval. The plan branch must not advance after its head has been admitted to the frozen preservation generation unless a later preservation generation is explicitly designed.

---

# PHASE A — FREEZE LIVE CLEANUP INPUT

### Task A1: Establish the exact cleanup population

**Consumes:**
- AGENTS.md
- docs/INDEX.md
- docs/project/00_PROJECT_CHARTER.md
- docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
- docs/project/STATE_MAINTENANCE_PROTOCOL.md
- docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md
- docs/architecture/SUBAGENT_LANE_PROTOCOL.md
- docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md
- docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md
- docs/portfolio/portfolio-v1/resource-policy-v3.yaml
- the three frozen analysis/design branches listed above

**Creates:**
- .orchestration/maintenance/branch-hygiene-cleanup-v1/population.json

**Produces:** CLEANUP_POPULATION, EXCLUDED_ACTIVE_HEADS, exact branch->head mapping, exact tag census, open-PR census, and a stale-input verdict.

- [ ] **Step A1.1 — Enter isolated plan worktree and prove starting cleanliness**

Run:

~~~bash
git status --short
git branch --show-current
git rev-parse HEAD
git rev-parse --show-toplevel
~~~

Expected:
- current branch is planning/branch-hygiene-cleanup-plan-v1;
- the working tree is clean;
- HEAD is the approved plan head at execution start.

Stop condition:
- unknown dirty/untracked state -> STOP_LOCAL_STATE_UNRESOLVED; preserve it and do not stash/reset/clean.

- [ ] **Step A1.2 — Fetch non-destructively and freeze canonical authority**

Run:

~~~bash
git fetch --prune origin
git rev-parse refs/remotes/origin/main
git rev-parse refs/remotes/origin/planning/branch-preservation-architecture-v1
git rev-parse refs/remotes/origin/planning/branch-hygiene-analysis-v1
git rev-parse refs/remotes/origin/planning/gate1-gate2-convergence-analysis-v1
~~~

Required exact values:

~~~text
origin/main = 01378575dddf4ac3bb84716db55599126daf7861
origin/planning/branch-preservation-architecture-v1 = db696c9ab4feaf7b5c4da43ab7d62ec1db84d58c
origin/planning/branch-hygiene-analysis-v1 = ca28eeb66964314e35324d12a565398d208527e4
origin/planning/gate1-gate2-convergence-analysis-v1 = 21605e74dd0c6eec50cbe34b1266ba7996aecb47
~~~

Stop condition:
- any mismatch -> STOP_STALE_INPUT. Do not silently reclassify against moved inputs.

- [ ] **Step A1.3 — Freeze all remote branch heads**

Run:

~~~bash
git for-each-ref --format='%(refname:strip=3) %(objectname)' refs/remotes/origin/   | grep -v '^HEAD '   | LC_ALL=C sort > /tmp/vip-remote-heads.txt
wc -l /tmp/vip-remote-heads.txt
sha256sum /tmp/vip-remote-heads.txt
~~~

Expected:
- count equals the live cleanup population, not a hard-coded target;
- every branch name is unique;
- the SHA256 is recorded in population.json.

The executor must compare this population against the 182-branch preservation-design census and separately identify:
- branches from the original 178 analysis population;
- post-analysis branches;
- branches added after the preservation design;
- branches whose head moved;
- branches missing since the preservation design;
- the current plan branch.

Any moved/missing classified branch is STOP_STALE_INPUT until explicitly reconciled. A newly added branch is not auto-deleted; classify it ACTIVE_BRANCH or UNKNOWN/PRESERVATION_REQUIRED by current evidence and keep it out of deletion until resolved.

- [ ] **Step A1.4 — Freeze existing tags and verify the proposed preservation tag does not already exist**

Run:

~~~bash
git for-each-ref --format='%(refname) %(objectname) %(objecttype)' refs/tags/ | LC_ALL=C sort > /tmp/vip-tags.txt
git show-ref --verify --quiet refs/tags/archive/history/branch-preservation-v1
test $? -eq 1
~~~

Expected:
- the proposed final preservation ref does not yet exist;
- existing four annotated pivot tags remain present and are recorded unchanged.

Stop condition:
- proposed preservation tag already exists -> STOP_PRESERVATION_REF_COLLISION. Never overwrite it.

- [ ] **Step A1.5 — Re-query open PR state**

Query the repository's open PRs and record for every PR:
- PR number;
- state;
- base;
- head branch;
- exact head SHA.

At the frozen planning input, PR #1 is open and its head is:
dependabot/npm_and_yarn/reference-pack/recurser/source/frontend/npm_and_yarn-29cc12f3e6@58b60e3f8c350eb77c8497150323a711a0bb4692.

If it remains open, classify it OPEN_PR_BLOCKED and exclude it from generic retirement. If closed or merged, reclassify from the live Git graph; do not infer deletion readiness from PR closure alone.

- [ ] **Step A1.6 — Write population.json deterministically**

Schema:

~~~json
{
  "version": 1,
  "canonical_main_sha": "<exact>",
  "canonical_main_tree_sha": "<exact>",
  "design_head": "<exact>",
  "branch_intelligence_head": "<exact>",
  "gate12_analysis_head": "<exact>",
  "remote_branch_count": 0,
  "remote_heads_sha256": "<sha256>",
  "tags_sha256": "<sha256>",
  "branches": [
    {
      "branch_name": "<name>",
      "head_sha": "<sha>",
      "source_population": "ORIGINAL_178|POST_ANALYSIS|POST_DESIGN|PLAN_BRANCH",
      "design_deletion_readiness": "<value-or-NOT_IN_DESIGN>",
      "live_status": "UNCHANGED|MOVED|NEW|MISSING",
      "open_pr_numbers": [],
      "excluded_from_generic_cleanup": false
    }
  ],
  "excluded_active_heads": []
}
~~~

Ordering:
- branches sorted bytewise by branch_name under LC_ALL=C;
- PR numbers ascending;
- JSON emitted with sorted object keys and two-space indentation.

Verification:

~~~bash
python3 -m json.tool .orchestration/maintenance/branch-hygiene-cleanup-v1/population.json >/dev/null
git diff --check
~~~

Expected:
- valid JSON;
- zero UNKNOWN branches are admitted to deletion;
- exact live counts reconcile.

Commit point:

~~~bash
git add .orchestration/maintenance/branch-hygiene-cleanup-v1/population.json
git commit -m "docs: freeze branch cleanup population"
~~~

Do not proceed to Phase B if any stale-input blocker remains.

---

# PHASE B — COMPUTE EXACT MAXIMAL PRESERVATION HEAD SET

### Task B1: Compute MAXIMAL_PRESERVATION_HEADS by graph pruning

**Consumes:**
- population.json
- preservation architecture JSON
- frozen branch-intelligence JSON
- frozen Gate-1/Gate-2 analysis JSON

**Creates:**
- .orchestration/maintenance/branch-hygiene-cleanup-v1/maximal-preservation-heads.json

**Git predicates:**
- git merge-base --is-ancestor A B
- git rev-parse
- exact SHA equality

**Principle:** Do not preserve 135 branch heads independently. Preserve the smallest deterministic set that still covers every branch head that may later retire.

- [ ] **Step B1.1 — Build the preservation candidate universe**

Candidate branch heads are every live branch whose current/frozen status is:
- PRESERVATION_REQUIRED;
- REFERENCE_MIGRATION_REQUIRED;
- a governing analysis/design/plan branch that becomes eligible after its governing work completes.

Do not make DIRECT_READY main-reachable aliases independent preservation parents.

Do not classify these blockers as ordinary retirement candidates:
- controller/gate1/portfolio-v1;
- controller/gate2/portfolio-v1;
- transition/workspace-consolidation-v2;
- any still-open PR head.

The current plan branch and the three governing maintenance branches are explicitly tracked in family maintenance-analysis:
- planning/branch-hygiene-analysis-v1
- planning/gate1-gate2-convergence-analysis-v1
- planning/branch-preservation-architecture-v1
- planning/branch-hygiene-cleanup-plan-v1

The plan branch head must be frozen before STATE_2 and must not advance after it is included in this preservation generation.

- [ ] **Step B1.2 — Collapse identical-head aliases**

Deterministic algorithm:

1. Group candidate branches by exact head SHA.
2. Sort branch names in each group with LC_ALL=C bytewise order.
3. Use the lexicographically first branch name as representative_name.
4. Record all other names as aliases.
5. One SHA appears at most once in the parent candidate list.

Expected output field:

~~~json
{
  "head_sha": "<sha>",
  "representative_branch": "<lexicographically-first-name>",
  "aliases": ["<other-name>"]
}
~~~

- [ ] **Step B1.3 — Remove heads already reachable from canonical main**

For each unique candidate head H:

~~~bash
git merge-base --is-ancestor "$H" "$CANONICAL_MAIN"
~~~

If exit 0:
- mark H as PRUNED_MAIN_REACHABLE;
- do not make H a synthetic parent.

If exit 1:
- keep evaluating.

Any other exit code is STOP_GRAPH_QUERY_FAILED.

- [ ] **Step B1.4 — Define retained coverage roots without changing their blocker status**

RETAINED_COVERAGE_ROOTS is the frozen exact head set for branches that must remain alive during this cleanup:
- Gate-1 controller;
- Gate-2 controller;
- transition/workspace-consolidation-v2;
- still-open PR branches;
- any newly discovered ACTIVE_BRANCH explicitly retained by reconciliation.

These heads are not deletion candidates. They may be used as graph coverage roots when testing ancestor redundancy.

To satisfy the stronger preservation-proof requirement that every preservation-dependent retiring head becomes reachable from the immutable root, if a candidate head is pruned solely because it is an ancestor of a retained coverage root, that retained coverage root must be added to the synthetic DAG as a COVERAGE_ONLY parent. Doing so does not change its deletion status and does not imply code integration.

- [ ] **Step B1.5 — Global ancestor-prune candidate heads**

For each remaining unique head H, test whether H is an ancestor of any other remaining candidate head K.

Use a deterministic order:
1. candidate representative_branch bytewise ascending;
2. head SHA as tiebreaker.

If:

~~~bash
git merge-base --is-ancestor "$H" "$K"
~~~

returns exit 0 and H != K:
- mark H PRUNED_BY_DESCENDANT;
- record covering_head_sha=K;
- H is not an independent synthetic parent.

Do this globally, not only inside one family. Family grouping happens after graph pruning.

Also test candidates against RETAINED_COVERAGE_ROOTS. If H is covered only by retained root R:
- record PRUNED_BY_RETAINED_ROOT;
- include R in COVERAGE_ONLY_PARENTS for the preservation DAG.

- [ ] **Step B1.6 — Freeze MAXIMAL_PRESERVATION_HEADS**

maximal-preservation-heads.json schema:

~~~json
{
  "version": 1,
  "canonical_main_sha": "<sha>",
  "candidate_head_count_before_dedup": 0,
  "unique_head_count_after_dedup": 0,
  "main_reachable_pruned_count": 0,
  "descendant_pruned_count": 0,
  "retained_root_pruned_count": 0,
  "maximal_preservation_heads": [
    {
      "head_sha": "<sha>",
      "representative_branch": "<branch>",
      "aliases": [],
      "family": "<family>",
      "reason": "<preservation reason>"
    }
  ],
  "coverage_only_parents": [
    {
      "branch_name": "<retained blocker branch>",
      "head_sha": "<sha>",
      "covers_pruned_heads": ["<sha>"]
    }
  ],
  "pruned_heads": [
    {
      "head_sha": "<sha>",
      "reason": "MAIN_REACHABLE|IDENTICAL_ALIAS|COVERED_BY_DESCENDANT|COVERED_BY_RETAINED_ROOT",
      "covering_sha": "<sha-or-null>"
    }
  ]
}
~~~

Do not hard-code MAXIMAL_PRESERVATION_HEADS count in this plan.

Verification:
- every original preservation/reference-migration head is either:
  - main-reachable;
  - present in maximal_preservation_heads;
  - ancestor of another maximal head;
  - ancestor of a coverage-only retained parent.
- no maximal head is ancestor of another maximal head.
- no duplicate head SHA remains.

Stop condition:
- any candidate has no recorded coverage disposition -> STOP_PRESERVATION_SET_INCOMPLETE.

Commit point:

~~~bash
git add .orchestration/maintenance/branch-hygiene-cleanup-v1/maximal-preservation-heads.json
git commit -m "docs: freeze maximal preservation head set"
~~~

---

# PHASE C — FREEZE EXACT SYNTHETIC PRESERVATION DAG

### Task C1: Build a deterministic parent manifest before object creation

**Consumes:**
- population.json
- maximal-preservation-heads.json
- preservation architecture

**Creates before authorization:**
- .orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-dag-plan.json

**Future creates only after separate authorization:**
- reachability-only synthetic commit objects;
- one annotated tag refs/tags/archive/history/branch-preservation-v1.

- [ ] **Step C1.1 — Freeze neutral tree and deterministic identity**

Run:

~~~bash
CANONICAL_MAIN=01378575dddf4ac3bb84716db55599126daf7861
NEUTRAL_TREE=$(git rev-parse "$CANONICAL_MAIN^{tree}")
ANCHOR_DATE=$(git show -s --format=%cI "$CANONICAL_MAIN")
git cat-file -t "$NEUTRAL_TREE"
~~~

Expected:
- type=tree;
- neutral_tree_sha recorded in manifest;
- every future synthetic anchor uses exactly this tree SHA.

Fixed synthetic identity:

~~~text
author_name = Video Intelligence Pipeline Preservation
author_email = branch-preservation@video-intelligence-pipeline.invalid
committer_name = Video Intelligence Pipeline Preservation
committer_email = branch-preservation@video-intelligence-pipeline.invalid
author_date = ANCHOR_DATE
committer_date = ANCHOR_DATE
~~~

This identity is metadata for deterministic synthetic reachability objects only.

- [ ] **Step C1.2 — Assign deterministic families and parent order**

Family assignment:
- use top-level branch prefix for ordinary heads;
- use controller-history for historical controller heads;
- use maintenance-analysis for the four governing analysis/design/plan branches;
- coverage-only retained blockers use retained-coverage.

Sort parents inside every anchor by:
1. parent kind: branch_head before anchor;
2. normalized family bytewise;
3. representative branch name bytewise;
4. SHA bytewise.

Fan-in must be <=12.

- [ ] **Step C1.3 — Build hierarchical anchors without creating commits**

For each family:
1. take sorted maximal heads;
2. chunk into groups of at most 12;
3. if a family has <=12 direct heads, define one family root anchor over those heads;
4. if >12, define level-0 leaf anchors over chunks of <=12, then recursively group child anchor IDs in chunks of <=12 until one family root remains.

Then combine family roots plus required retained-coverage roots using the same <=12 recursive aggregation rule until exactly one final root anchor remains.

Anchor IDs:
- family leaves: family-L0-0001, family-L0-0002, ...
- next levels: family-L1-0001, ...
- family root is the last remaining family anchor ID;
- global aggregation: global-L0-0001, global-L1-0001, ...
- final anchor ID: preservation-root-v1.

No anchor is a semantic merge.

- [ ] **Step C1.4 — Freeze preservation-dag-plan.json**

Schema:

~~~json
{
  "version": 1,
  "preservation_generation": "branch-preservation-v1",
  "canonical_main_sha": "<sha>",
  "neutral_tree_sha": "<sha>",
  "fan_in_max": 12,
  "final_ref": "refs/tags/archive/history/branch-preservation-v1",
  "synthetic_identity": {
    "author_name": "Video Intelligence Pipeline Preservation",
    "author_email": "branch-preservation@video-intelligence-pipeline.invalid",
    "author_date": "<canonical-main-commit-date>",
    "committer_name": "Video Intelligence Pipeline Preservation",
    "committer_email": "branch-preservation@video-intelligence-pipeline.invalid",
    "committer_date": "<canonical-main-commit-date>"
  },
  "source_heads": [
    {
      "branch_names": ["<name>"],
      "head_sha": "<sha>",
      "family": "<family>"
    }
  ],
  "anchors": [
    {
      "anchor_id": "<id>",
      "family": "<family-or-global>",
      "level": 0,
      "tree_sha": "<neutral-tree-sha>",
      "parents": [
        {
          "kind": "branch_head|coverage_only_head|anchor",
          "sha": "<sha-if-known>",
          "anchor_id": "<id-if-anchor>",
          "branch_name": "<name-if-branch>"
        }
      ],
      "fan_in": 0,
      "reachable_source_head_shas": ["<sha>"]
    }
  ],
  "final_anchor_id": "preservation-root-v1"
}
~~~

Before commit creation, synthetic parent entries refer to parent_anchor_id rather than invented commit SHAs.

Validation:
- every anchor fan_in is 1..12;
- every anchor tree_sha equals neutral_tree_sha;
- every anchor reference points backward in topological order;
- exactly one final anchor exists;
- every maximal preservation head and every required coverage-only parent has a path to final anchor;
- deterministic re-run produces byte-identical JSON.

Stop condition:
- any parent omission, fan-in >12, cycle, tree mismatch, or nondeterministic output -> STOP_DAG_MANIFEST_INVALID.

Commit point:

~~~bash
git add .orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-dag-plan.json
git commit -m "docs: freeze branch preservation DAG plan"
~~~

At this point record the exact plan-branch head and include it in maintenance-analysis before finalizing STATE_2. After STATE_2, do not commit again to the plan branch in this preservation generation.

## HARD GATE: PRESERVATION_OBJECT_CREATION_AUTHORIZATION_REQUIRED

Stop. Synthetic commit/tag creation is not authorized by the plan or by the prompt that created it.

### Task C2: Future creation mechanics after explicit authorization

This task is future-only.

For each anchor in topological order:

~~~bash
printf '%s
'   "BRANCH_PRESERVATION_V1"   "REACHABILITY_ONLY"   "NO_SEMANTIC_MERGE"   "anchor_id=<ANCHOR_ID>"   "neutral_tree=<NEUTRAL_TREE>"   | GIT_AUTHOR_NAME="Video Intelligence Pipeline Preservation"     GIT_AUTHOR_EMAIL="branch-preservation@video-intelligence-pipeline.invalid"     GIT_AUTHOR_DATE="$ANCHOR_DATE"     GIT_COMMITTER_NAME="Video Intelligence Pipeline Preservation"     GIT_COMMITTER_EMAIL="branch-preservation@video-intelligence-pipeline.invalid"     GIT_COMMITTER_DATE="$ANCHOR_DATE"     git commit-tree "$NEUTRAL_TREE" -p <PARENT_1> -p <PARENT_2> ...
~~~

Rules:
- use parent order exactly as frozen;
- replace parent anchor IDs only with commit SHAs produced earlier in the same topological run;
- record every resulting synthetic commit SHA;
- never update any branch ref.

Immediately after each synthetic commit:
- git cat-file -t COMMIT_SHA -> commit;
- git rev-parse COMMIT_SHA^{tree} -> NEUTRAL_TREE;
- parent list from git cat-file -p exactly matches manifest order.

After final root creation, verify every preserved source head:

~~~bash
git merge-base --is-ancestor "$SOURCE_HEAD" "$FINAL_ROOT"
~~~

Expected exit 0 for every preservation-dependent branch head that is to become retireable.

Also verify every exact historical SHA that current canonical text will continue to cite is either:
- ancestor of FINAL_ROOT; or
- ancestor of canonical main.

Only after all local coverage checks pass may the final annotated tag be created:

~~~bash
git tag -a archive/history/branch-preservation-v1 "$FINAL_ROOT"   -m "Video Intelligence Pipeline branch preservation v1; REACHABILITY_ONLY; NO_SEMANTIC_MERGE"
git rev-parse refs/tags/archive/history/branch-preservation-v1^{}
test "$(git rev-parse refs/tags/archive/history/branch-preservation-v1^{tree})" = "$NEUTRAL_TREE"
~~~

Push only the tag, non-force:

~~~bash
git push origin refs/tags/archive/history/branch-preservation-v1
~~~

Remote verification:

~~~bash
git ls-remote --tags origin 'refs/tags/archive/history/branch-preservation-v1*'
~~~

Required:
- annotated tag object exists remotely;
- peeled ^{} target equals FINAL_ROOT;
- no branch ref moved.

If tag creation/push or remote verification fails, STOP_PRESERVATION_NOT_DURABLE. No branch deletion is allowed.

Create local preservation-recovery.json containing:
- exact branch->old head mapping;
- maximal heads;
- pruned-head covering relationships;
- anchor IDs and actual synthetic commit SHAs;
- final root SHA;
- tag object SHA and peeled commit SHA;
- neutral tree SHA;
- all ancestor-check results.

Do not commit this file to the plan branch after its head has been frozen into the same preservation generation.

---

# PHASE D — FREEZE THE 17 CURRENT CANONICAL REFERENCE MIGRATIONS

### Task D1: Prepare exact current-reference migration patch

**Consumes:**
- current canonical main at the frozen SHA;
- preservation-recovery.json after STATE_3;
- current docs/INDEX.md;
- current docs/project/01_CURRENT_STATE_AND_HANDOFF.md;
- current docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md.

**Future modifies only with separate main authority:**
- docs/INDEX.md
- docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
- .orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json

Do not mass-edit historical audits, reviews, agent-run records, certifications, frozen designs, or receipts.

## Exact migration matrix

| Branch reference | Current file / exact context | Class | Replacement semantics |
| --- | --- | --- | --- |
| experiment/single-video-semantic-spike-v1 | docs/INDEX.md line 82, exact ref at 0c14fce... | CURRENT_NAVIGATION | Navigate to docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md; retain exact 0c14fce... as historical SHA and require it reachable from preservation root. |
| planning/persistent-local-semantic-index-v1 | docs/INDEX.md line 84, sentence "The persistent-index approved design and plan live on ..." | CURRENT_NAVIGATION | Replace the mutable branch-navigation claim with canonical evidence ledger docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md and exact planning authority head 0a84753148938fccf3f786b070723dd57ca5a3fc preserved by root. Important correction: the referenced approved spec/plan paths are not present on current main; they exist on this planning head with blobs fd9ff05ed1331fd233ca6214bb9c8c44e043b204 and 49fb067bb4f583b0c52448d490ff998f7e4318e4. Do not claim those paths are canonical-main files. |
| experiment/persistent-local-semantic-index-v1 | docs/INDEX.md line 86, exact ref at 93f5d362... | CURRENT_NAVIGATION | Navigate to canonical persistent-index evidence/reconciliation files under docs/experiments/ and current main experiments/persistent_local_index/; retain 93f5d362... as preserved historical head. |
| planning/superpowers-orchestration-v2 | docs/INDEX.md line 97, preferred orchestration planning lineage | CURRENT_NAVIGATION | Current process navigation points to docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md; preserve old exact head fd72fe2ad4401d64f50457dcb9c6b3ff6a106299 as historical lineage through root. |
| controller/gate0/portfolio-v1 | docs/project/01... lines 101 and 369; docs/project/02... line 169 | CURRENT_HANDOFF | Remove mutable old controller-branch dependency. Current Gate-0 authority points to canonical Rev18 design blob 21e651503..., V7 plan aad90ad..., owner approval 588072f..., and implementation authorization 470d39c... on main. Historical snapshot SHA may remain as an exact preserved SHA, not as a required branch. |
| controller/gate3/portfolio-v1 | docs/project/01... lines 104 and 459; docs/project/02... line 172 | CURRENT_HANDOFF | Replace current branch dependency with docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md plus accepted functional code/evidence SHAs already recorded in handoff. Preserve controller head af60ab8... by root. |
| audit/gate3-functional-acceptance-reconciliation-20260915 | docs/project/01... lines 109 and 475 | CURRENT_HANDOFF | Navigate to canonical Gate-3 completion reconciliation on main; retain exact audit head 8f4b6afb... as preserved provenance. |
| experiment/gate3-authority-protocol-v1 | docs/project/01... lines 110 and 477 | CURRENT_AUTHORITY | Convert mutable branch dependency to exact historical SHA edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7 plus canonical Gate-3 reconciliation path; require SHA ancestor of preservation root. |
| planning/gate3-authority-protocol-v1 | docs/project/01... lines 110 and 478 | CURRENT_AUTHORITY | Convert mutable branch dependency to exact historical SHA c926195b19edea00171f1824299dbb9d4cbdde02 plus canonical Gate-3 reconciliation path; require SHA ancestor of preservation root. |
| experiment/gate3-functional-prototype-v1 | docs/project/01... line 471 with preserved tip on following lines | CURRENT_HANDOFF | Replace branch/worktree-as-current wording with accepted functional/evidence SHAs and canonical Gate-3 reconciliation; exact d02186627ddb48113b79ddd97022dfc5062200bf remains preserved provenance. |
| integration/functional-vertical-slice-v1 | docs/project/01... line 129 | CURRENT_HANDOFF | Navigate to docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md and current-main product surface; preserve 48d8889... historical head through root. |
| integration/local-semantic-pilot-v1 | docs/project/01... line 178 | CURRENT_HANDOFF | Navigate to docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md and current-main implementation; preserve ca3e1785... through root. |
| experiment/local-semantic-real-pilot-v1 | docs/project/01... line 182 | CURRENT_HANDOFF | Navigate to docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md; preserve b1784038... through root. |
| archive/linux-bwrap-pre-macos-pivot-20260913 | docs/project/01... line 553 | HISTORICAL_PROVENANCE | Keep exact e29af835563bee9a1ca759a2fbeb7d4f1d62f508 provenance but remove dependency on mutable branch name; state that the SHA is reachable through the preservation root. Existing older pivot tags remain unchanged. |
| archive/macos-native-pivot-base-20260913 | docs/project/01... line 554 | HISTORICAL_PROVENANCE | Keep exact 755f5b2776921d02332fce55b2c1562dce982969 provenance but remove dependency on mutable branch name; state that the SHA is reachable through the preservation root. Existing older pivot tags remain unchanged. |
| design/four-gate-portfolio-orchestration-20260913 | docs/project/02... line 76 in the old four-Gate section | CURRENT_AUTHORITY | Mark the four-Gate design as historical provenance by exact referenced SHA e69832477313c65e5ddd78e611d2eed4f5d78746, preserved via root; current process authority is the 2026-09-24 Execution Portfolio overlay and execution-portfolio design. |
| portfolio/bootstrap-v1 | docs/project/01... lines 115 and 324; docs/project/02... line 80 | CURRENT_HANDOFF | Replace "current/bootstrap branch" dependency with current Execution Portfolio design for present orchestration; retain exact historical bootstrap SHA 369e8a6b141b36c81b947e406b00676987553aa4 as preserved provenance. |

Two Gate controller references are explicitly **not** part of the 17 migrations:
- controller/gate1/portfolio-v1 remains OPERATIONAL_BRANCH_REFERENCE;
- controller/gate2/portfolio-v1 remains OPERATIONAL_BRANCH_REFERENCE.

Historical immutable exceptions:
- docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md line 4 may continue truthfully naming planning/execution-portfolio-orchestration-v1; preserve its originating head before retirement, do not rewrite the frozen design solely for hygiene.
- exact historical SHAs such as 95cb7c... and 865c55... may remain byte-unchanged when root/main reachability is verified.

- [ ] **Step D1.1 — Prove every replacement target exists**

Before editing:
- git cat-file -e every canonical replacement path at current main;
- git cat-file -e every exact historical SHA;
- git merge-base --is-ancestor every preserved SHA FINAL_ROOT.

The persistent-index correction above is mandatory: do not reference nonexistent main paths for the old approved spec/plan.

Stop condition:
- absent replacement path or uncovered historical SHA -> STOP_REFERENCE_TARGET_INVALID.

- [ ] **Step D1.2 — Apply only the three current mutable-file edits**

Edit:
- docs/INDEX.md;
- docs/project/01_CURRENT_STATE_AND_HANDOFF.md;
- docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md.

Do not touch historical evidence documents.

Verification:
- grep/search all 17 branch names across those three files;
- each retired mutable dependency must be gone or explicitly recast as exact historical provenance, not operational branch dependency;
- Gate-1/Gate-2 operational refs remain unchanged;
- all new path targets exist on main;
- git diff --check passes;
- git diff --name-only contains only the three files plus preservation-recovery.json when canonicalizing recovery state.

## HARD GATE: CANONICAL_REFERENCE_MIGRATION_AUTHORIZATION_REQUIRED

Do not commit to main until the owner explicitly authorizes the exact migration/recovery patch.

After authorization:
1. refetch origin/main;
2. require it still equals the frozen expected base or stop for reconciliation;
3. commit only the approved current-reference files plus preservation-recovery.json;
4. non-force push main only if separately authorized;
5. refetch and verify local/remote main equality.

Expected STATE_4 result:
- current navigation/handoff no longer requires any of the 17 retiring branch refs;
- Gate-1/Gate-2 refs remain;
- preservation-recovery.json is durably reachable from canonical main;
- preservation root tag is already remotely durable.

---

# PHASE E — ISOLATE ALL NON-HISTORICAL CLEANUP BLOCKERS

### Task E1: Freeze blocker exclusions

**Consumes:**
- population.json;
- Gate-1/Gate-2 convergence analysis;
- open PR state;
- live Git graph.

**Updates before STATE_2:**
- deletion-batches.json

Required blockers:

1. controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6
   - deletion_readiness=EXECUTION_DISPOSITION_REQUIRED
   - future unblock: current benchmark/comparison layer canonicalized or explicitly replaced; useful historical tests/methodology dispositioned; history preserved; branch equivalence/reachability rechecked.

2. controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d
   - deletion_readiness=EXECUTION_DISPOSITION_REQUIRED
   - future unblock: measurement primitive dispositioned; useful reliability semantics canonicalized or explicitly replaced; historical M3 evidence/history preserved; branch equivalence/reachability rechecked.

3. transition/workspace-consolidation-v2@8f43dc1fe2fd66bd87105b0f0d7529d268c54114
   - deletion_readiness=CODE_DISPOSITION_REQUIRED
   - hard precondition NO_BRANCH_RETIREMENT_UNTIL_CODE_DISPOSITION_COMPLETE for this branch.
   - representative noncanonical paths include src/gate0/feasibility/macos_stage_b_contract.py, scripts/run-stage-b-feasibility.sh, schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json.

4. current open-PR branch
   - OPEN_PR_BLOCKED while its PR remains open.
   - if PR closes/merges, reclassify from live evidence; do not auto-delete.

5. governing maintenance branches
   - planning/branch-hygiene-analysis-v1
   - planning/gate1-gate2-convergence-analysis-v1
   - planning/branch-preservation-architecture-v1
   - planning/branch-hygiene-cleanup-plan-v1
   - these become F5 candidates only after their governing work is complete and their exact frozen heads are preservation-root reachable.

Verification:
- none of the first four blocker categories appears in F1-F5 generic deletion members;
- maintenance branches do not appear before F5;
- any new active branch is excluded unless explicitly reconciled.

Stop condition:
- blocker appears in ordinary batch -> STOP_BLOCKER_INCLUDED.

Commit deletion-batches.json before STATE_2; after the plan branch is frozen into the preservation generation, do not advance the plan branch.

---

# PHASE F — DEFINE FUTURE DESTRUCTIVE CLEANUP BATCHES

### Task F1: Freeze batch membership and pre-delete predicates

No deletion happens before STATE_6.

## F1 — DIRECT MECHANICAL RETIREMENT

The frozen design currently supports these 24 DIRECT_READY branches, but every head is revalidated at execution time.

### F1a lowest-risk accidental/root aliases

- ___STOP___
- __accidental_unused_branch_do_not_use
- ACTUALLY-LAST
- DO_NOT_USE_5
- DO-NOT-USE-placeholder-2
- evidence-terminal-placeholder
- FINAL-ACCIDENT
- I-AM-STUCK
- last-mistake
- mistake-6
- NEVERMIND
- NO-MORE-BRANCHES
- STOP
- stop-creating-branches
- tmp-noop-do-not-use

### F1b main-reachable audit/docs/reconciliation aliases

- audit/post-astra-six-cycle-refinement
- docs/attempt4-reconciliation-v1
- docs/persistent-index-real-media-reconciliation-v1
- docs/persistent-index-terminal-reconciliation-v1
- reconciliation/post-four-gate-bootstrap-20260913

### F1c main-reachable design/promotion aliases

- design/native-macos-gate0-execution-20260913-main
- design/native-macos-gate0-execution-20260913-v2
- planning/execution-portfolio-policy-promotion-v1
- planning/gate0-rev18-authority-promotion-v1

Per-branch pre-delete predicate:

~~~bash
test "$(git ls-remote --heads origin "$B" | awk '{print $1}')" = "$EXPECTED_HEAD"
git merge-base --is-ancestor "$EXPECTED_HEAD" "$CURRENT_CANONICAL_MAIN"   || git merge-base --is-ancestor "$EXPECTED_HEAD" "$FINAL_ROOT"
~~~

Also require:
- no open PR for B;
- no current operational reference;
- no code/execution blocker;
- exact batch manifest approval.

If any predicate fails, remove B from the current batch; do not broaden or improvise.

## F2 — CONTAINED SUPERSEDED BRANCHES

Current frozen evidence explicitly supports successor containment for these five:

- diagnostic/python314-compat-spike-20260913
- implementation/macos-stage-a-20260913
- implementation/macos-stage-b-app-sandbox-feasibility-20260913
- implementation/macos-stage-b-evidence-closure-20260913
- implementation/macos-stage-b-signed-continuation-20260913

At execution, do not trust old containment. Re-run:

~~~bash
git merge-base --is-ancestor "$B_HEAD" "$T_HEAD"
~~~

and also require either:
- T_HEAD is retained; or
- B_HEAD is ancestor of FINAL_ROOT.

If successor containment fails but FINAL_ROOT coverage succeeds, move the branch to F3 semantics; do not direct-delete from stale F2 classification.

All other superseded branches are runtime-classified by the same exact predicate. Only graph-contained branches enter F2.

## F3 — DIVERGED SUPERSEDED BRANCHES

The following eleven were explicitly revalidated as diverged in the preservation design and therefore require preservation-root coverage before retirement:

- acceptance/real-source-fvs-preflight-20260921
- diagnostic/real-preview-failure-portfolio-v1
- diagnostic/stage-b-signing-identity-root-cause-20260913
- experiment/gate3-builder-a-reuse-v1
- experiment/gate3-challenger-b-v1
- fix/real-preview-exact-interval-v1
- implementation/macos-stage-a-py314-continuation-20260913
- integration/real-source-fvs-integration-v1
- planning/functional-vertical-slice-implementation-plan-v1
- planning/functional-vertical-slice-v1
- planning/macos-stage-b-evidence-closure-20260913

Also included conditionally:
- every HIGH or MEDIUM SUPERSEDED_CHAIN_MEMBER that fails runtime successor containment;
- targetless historical branches reconcile/post-stage-a-pass-20260913, review/chatgpt-a-c-e-v1, review/chatgpt-b-d-v1, review/chatgpt-f-synthesis-v1.

Required predicate before deletion:

~~~bash
git merge-base --is-ancestor "$B_HEAD" "$FINAL_ROOT"
~~~

Exit 0 is mandatory.

## F4 — REFERENCE-MIGRATED HISTORICAL BRANCHES

Exact branch set:

- archive/linux-bwrap-pre-macos-pivot-20260913
- archive/macos-native-pivot-base-20260913
- audit/gate3-functional-acceptance-reconciliation-20260915
- controller/gate0/portfolio-v1
- controller/gate3/portfolio-v1
- design/four-gate-portfolio-orchestration-20260913
- experiment/gate3-authority-protocol-v1
- experiment/gate3-functional-prototype-v1
- experiment/local-semantic-real-pilot-v1
- experiment/persistent-local-semantic-index-v1
- experiment/single-video-semantic-spike-v1
- integration/functional-vertical-slice-v1
- integration/local-semantic-pilot-v1
- planning/gate3-authority-protocol-v1
- planning/persistent-local-semantic-index-v1
- planning/superpowers-orchestration-v2
- portfolio/bootstrap-v1

Before any F4 delete:
1. STATE_4 reference migration commit is present on current canonical main;
2. exact replacement path/SHA exists;
3. old branch head is ancestor of FINAL_ROOT;
4. grep/search of current INDEX/01/02 finds no remaining operational dependency on the branch.

## F5 — GOVERNING ANALYSIS/PLANNING BRANCHES

- planning/branch-hygiene-analysis-v1
- planning/gate1-gate2-convergence-analysis-v1
- planning/branch-preservation-architecture-v1
- planning/branch-hygiene-cleanup-plan-v1

Preconditions:
- the governed cleanup work is complete to the point required by the branch;
- exact frozen head is ancestor of FINAL_ROOT;
- no current authority/handoff depends on the branch ref;
- no further commits were added after the head frozen into the preservation generation.

If the plan branch or another governing branch advanced after the preservation freeze, it is not F5-ready. Retain it or design a later preservation generation; do not delete an uncovered new head.

## F6 — OPEN-PR BRANCH

At planning time:
dependabot/npm_and_yarn/reference-pack/recurser/source/frontend/npm_and_yarn-29cc12f3e6 is OPEN_PR_BLOCKED.

At destructive execution:
- re-query PR state and exact branch head;
- if PR open -> retain;
- if PR merged/closed -> reclassify from graph/reference/product evidence;
- no automatic deletion solely because the PR closed.

## F7 — GATE-1 / GATE-2 / WORKSPACE CONSOLIDATION

Never include in normal historical cleanup:

- controller/gate1/portfolio-v1
- controller/gate2/portfolio-v1
- transition/workspace-consolidation-v2

They need independent execution/code disposition first.

## STATE_5 pre-delete verification

Before asking for destructive authorization, generate an exact deletion-batch manifest containing for every proposed branch:
- branch name;
- expected live head;
- batch class;
- main-ancestor result;
- preservation-root-ancestor result;
- successor and successor-containment result if applicable;
- current-reference scan result;
- PR result;
- blocker state;
- recovery mapping.

Re-fetch immediately before owner review. If any head moved, STATE_5 fails.

## HARD GATE: DESTRUCTIVE_EXECUTION_AUTHORIZATION_REQUIRED

Stop here and present the exact STATE_5 manifest to the owner.

The required owner authorization must explicitly name:
- repository;
- canonical main SHA observed at STATE_5;
- immutable preservation tag and peeled root SHA;
- exact deletion batch or batch IDs authorized;
- confirmation that destructive remote branch deletion is authorized.

Plan approval alone is not sufficient.

### Task F2: Future bounded deletion only after explicit authorization

For each authorized batch:
1. fetch origin;
2. re-run every branch predicate immediately;
3. if any branch fails, skip that branch and record why;
4. delete only branches that still pass.

Destructive command form:

~~~bash
git push origin --delete "$B"
~~~

Never use force-push or bulk wildcard deletion.

After each individual deletion:
- git ls-remote --heads origin "$B" must be empty;
- git merge-base --is-ancestor "$OLD_HEAD" "$CURRENT_CANONICAL_MAIN" or FINAL_ROOT must still succeed.

After each bounded batch, run the full Phase G verification before starting the next batch.

---

# PHASE G — POST-CLEANUP VERIFICATION / RECOVERY

### Task G1: Verify every bounded batch and final graph

**Consumes:**
- population.json
- maximal-preservation-heads.json
- preservation-dag-plan.json
- preservation-recovery.json
- deletion-batches.json
- canonical reference-migration commit
- final preservation tag

**Future creates locally:**
- .orchestration/maintenance/branch-hygiene-cleanup-v1/final-verification.json

- [ ] **Step G1.1 — Re-census branches and detect unauthorized disappearance/movement**

Run:

~~~bash
git fetch --prune origin
git for-each-ref --format='%(refname:strip=3) %(objectname)' refs/remotes/origin/   | grep -v '^HEAD ' | LC_ALL=C sort > /tmp/vip-remote-heads-post.txt
~~~

Compare against:
- original population;
- authorized deleted set;
- explicitly retained set.

Required:
- every authorized deleted branch is absent;
- every unauthorized branch remains;
- every retained branch head equals its last authorized/frozen value unless separately reconciled.

- [ ] **Step G1.2 — Verify immutable preservation root**

Run:

~~~bash
git ls-remote --tags origin 'refs/tags/archive/history/branch-preservation-v1*'
git rev-parse refs/tags/archive/history/branch-preservation-v1^{}
git rev-parse refs/tags/archive/history/branch-preservation-v1^{tree}
~~~

Required:
- remote tag still exists;
- peeled root SHA equals preservation-recovery.json;
- root tree equals frozen neutral tree;
- tag was not moved.

- [ ] **Step G1.3 — Re-prove all preserved ancestry**

For every old head in preservation-recovery.json:
- if coverage class MAIN, prove ancestor of current canonical main;
- if coverage class PRESERVATION_ROOT, prove ancestor of FINAL_ROOT;
- if coverage class RETAINED_HEAD, prove the retained head still exists and, for any branch already deleted, also require root coverage before accepting final cleanup state.

No required history may depend only on a branch that was itself deleted.

- [ ] **Step G1.4 — Verify blockers and KEEP refs remain**

Mandatory:
- Gate-1 branch present unless separately dispositioned outside this plan;
- Gate-2 branch present unless separately dispositioned outside this plan;
- transition/workspace-consolidation-v2 present unless separately dispositioned outside this plan;
- open-PR branch present if PR remains open;
- canonical main present and not force-moved.

- [ ] **Step G1.5 — Verify cleanup did not change product code**

Compare product paths on canonical main against the authorized reference-migration base/commit.

Expected:
- branch deletion/tag creation changes no tree content;
- reference-migration commit changes only current docs/recovery maintenance files explicitly approved;
- no src/, tests/, schemas/, scripts/, experiments/, prototypes/, config/ product/runtime path changed through cleanup.

Stop condition:
- any unauthorized product path change -> STOP_UNAUTHORIZED_PRODUCT_MUTATION.

- [ ] **Step G1.6 — Verify current canonical references resolve**

Search current:
- docs/INDEX.md
- docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md

Required:
- no retired branch remains an operational current dependency;
- Gate-1/Gate-2 refs remain if still operational;
- every replacement path exists;
- every replacement historical SHA remains reachable through main or preservation root.

- [ ] **Step G1.7 — Verify recovery reconstruction procedure**

For every deleted branch B:

~~~bash
OLD_SHA=$(python3 -c 'read the exact old SHA from preservation-recovery.json')
git cat-file -e "$OLD_SHA^{commit}"
git merge-base --is-ancestor "$OLD_SHA" "$FINAL_ROOT"   || git merge-base --is-ancestor "$OLD_SHA" "$CURRENT_CANONICAL_MAIN"
~~~

Recovery, if ever explicitly authorized:

~~~bash
git branch "recovery/<sanitized-original-name>" "$OLD_SHA"
~~~

or remote recreation, only with separate authorization:

~~~bash
git push origin "$OLD_SHA:refs/heads/<original-branch-name>"
~~~

Recovery never requires rewriting the preservation tag.

- [ ] **Step G1.8 — Compute end-state counts without quota enforcement**

Report separately:
- active remote branch count;
- immutable preservation-ref count;
- total long-lived refs;
- branches retained because of unresolved blockers.

Planning estimate remains approximately:
- active branches: 5 if the Dependabot PR is still open; approximately 4 if it is independently resolved before cleanup;
- immutable preservation refs: 5 total = four existing pivot annotated tags + one new branch-history root tag;
- total long-lived refs: approximately 10, or 9 if the PR branch no longer needs retention.

Do not delete anything merely to hit these numbers.

- [ ] **Step G1.9 — Produce final-verification.json**

Include:
- pre/post branch census hashes;
- authorized deletion batches;
- actually deleted branches;
- skipped branches and reasons;
- preservation tag/root/tree;
- ancestry verification results;
- retained blockers;
- reference scan results;
- product-path diff result;
- final counts.

This post-cleanup receipt is not automatically authorized for main. If the owner wants it canonicalized, present its exact bytes/diff for a separate explicit canonical-main maintenance authorization.

---

# Preservation mechanics: explicit non-merge semantics

Synthetic preservation commits are not integration commits in the project sense.

They:
- preserve reachability only;
- select no branch's product tree;
- use the one frozen neutral canonical-main tree;
- do not reconcile code;
- do not resolve conflicts;
- do not upgrade evidence;
- do not alter any branch head;
- do not imply compatibility among parent histories.

A many-parent commit created with git commit-tree is used here as a graph anchor only. Its parent relation says "these histories remain reachable," not "these contents were merged."

# Recovery completeness rule

No future branch deletion batch is valid until all eight recovery inputs exist and verify:

1. frozen pre-cleanup branch census;
2. exact branch -> old head mapping;
3. exact maximal preservation-head set;
4. exact synthetic DAG parent manifest;
5. actual final preservation root commit SHA;
6. immutable remote tag pointing to that root;
7. verified ancestor coverage for every retiring head;
8. exact deletion-batch manifest.

Manifest-only SHA recording is insufficient without retained graph reachability.

An optional git bundle may be produced after graph/tag preservation succeeds as an offline backup, but it is never the primary or sole preservation mechanism and is not required by this plan.

# Six-Cycle cumulative refinement

## CYCLE 1 — AUTHORITY / SCOPE / INPUT FREEZE

PASS criteria:
- exact main/design/analysis heads match;
- live population frozen;
- no destructive action before its authority gate;
- Gate-1/Gate-2/workspace/open-PR blockers isolated.

Refinement:
- if any governing head moves, stop rather than silently regenerate the plan's destructive conclusions.

## CYCLE 2 — PRESERVATION SET MINIMIZATION

PASS criteria:
- identical heads deduplicated;
- main-reachable heads pruned;
- global ancestor pruning completed;
- retained coverage roots handled explicitly;
- every pruned head has a covering SHA;
- MAXIMAL_PRESERVATION_HEADS is runtime-computed, not hard-coded.

## CYCLE 3 — SYNTHETIC DAG CORRECTNESS

PASS criteria:
- fan-in <=12 everywhere;
- deterministic parent ordering;
- every synthetic tree equals neutral tree;
- one final root;
- one new long-lived preservation tag;
- every retiring preservation-dependent head reaches root;
- commit-tree objects explicitly marked REACHABILITY_ONLY / NO_SEMANTIC_MERGE.

## CYCLE 4 — REFERENCE / BLOCKER CORRECTNESS

PASS criteria:
- all 17 mutable references individually covered by the migration matrix;
- historical provenance exceptions left byte-unchanged;
- persistent-index migration does not point to nonexistent canonical-main spec/plan paths;
- Gate-1/Gate-2/workspace/open-PR branches excluded;
- four maintenance branches explicitly dispositioned.

## CYCLE 5 — DESTRUCTIVE BATCH SAFETY

PASS criteria:
- every candidate head revalidated immediately before deletion;
- F1/F2/F3/F4/F5/F6/F7 predicates applied;
- owner authorization names exact batches;
- each deletion individually followed by absence + reachability proof;
- any failed predicate skips/stops rather than widening authority.

## CYCLE 6 — SIMPLICITY / FINAL SURFACE

PASS criteria:
- no per-head preservation-tag swarm;
- no unnecessary archive branches;
- intermediate anchors have no long-lived refs;
- no arbitrary branch-count quota;
- surviving branches are explained by current blockers/operation;
- low long-lived-ref surface achieved only as a consequence of proven safe retirement.

# Plan self-review checklist

Before executing this plan, re-check:

- [ ] Every approved preservation-architecture requirement maps to a Phase A-G task.
- [ ] No TBD, TODO, "similar to", or vague "update references" instruction remains.
- [ ] Every branch readiness category is covered.
- [ ] All 17 mutable current branch references have an explicit row.
- [ ] Gate-1, Gate-2, transition/workspace-consolidation-v2, and open-PR exclusions are explicit.
- [ ] The three authority gates are explicit: preservation objects, canonical reference migration, destructive deletion.
- [ ] No step treats plan approval as branch-deletion authority.
- [ ] The synthetic DAG is deterministic and fan-in bounded.
- [ ] Every future deleted branch has a branch-name -> old SHA -> retained root -> ref-recreation recovery path.
- [ ] No product-code implementation is present.
- [ ] Branch-count reduction is an outcome, not a target.
- [ ] Local worktree deletion remains deferred to separate Goal-0/local convergence.
- [ ] The persistent-index migration correction is present and does not claim absent main files exist.

# Execution handoff

This plan is ready for owner review only after the plan branch and file are independently re-fetched and verified.

Recommended execution style after owner review: **Native / superpowers:executing-plans**, because Git/ref administration must be serialized, the phases are tightly stateful, and parallel writers would add risk without useful concurrency.

Owner review of this plan still does not authorize:
- synthetic preservation commits;
- preservation-tag creation;
- canonical-main mutation;
- branch deletion.

Those actions cross the separate authority gates defined above.
