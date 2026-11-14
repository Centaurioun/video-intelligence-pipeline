# Antigravity Teamwork — One Alpha Campaign, Review-First Launch Packet

**Campaign ID:** `SIGLIP2_BASE_SINGLE_VIDEO_ALPHA_20261114`  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Documentation-integrated canonical base:** `main@7d906c92993a51592d60467db7bfd3d215d1b3d9`  
**Dedicated campaign branch:** `alpha/siglip2-base-single-video-20261114` (resolve and pin **live** branch HEAD, never guess)  
**Current state:** `PREFLIGHT_AND_PROPOSAL_ONLY — NOT_BUILD_AUTHORIZED`. This one packet covers all A00–A06 but authorizes only local sync and **read-only review** before Owner approves execution.  
**Required review documents:** 
1. `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`.
2. `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`.
3. `docs/superpowers/specs/2026-11-14-siglip2-base-single-video-alpha-design.md`.
4. `docs/superpowers/plans/2026-11-14-siglip2-base-alpha-A00-A06-implementation-plan.md`.
5. `docs/project/STATE_MAINTENANCE_PROTOCOL.md` plus current `AGENTS.md`, `docs/INDEX.md`, canonical handoffs, ADR-0002, legacy migration plan/WBS.

## 0. OWNER-REQUIRED FIRST ACTION: safe local/remote synchronization

Do **not** assume an Antigravity worktree is the local canonical repository or that existing worktrees are clean. Confirm actual path, repository, remote, git status, current SHA and attached worktrees. The following commands are **examples to run at the verified canonical repository**, not permission to overwrite any checkout.

```bash
pwd
git rev-parse --show-toplevel
git remote -v
git status --porcelain=v1 -uall
git branch -vv
git worktree list --porcelain
git rev-parse HEAD
git fetch origin main alpha/siglip2-base-single-video-20261114
git rev-parse origin/main
git rev-parse origin/alpha/siglip2-base-single-video-20261114
```

Expected newly integrated main starts at `7d906c92993a51592d60467db7bfd3d215d1b3d9`; if newer, stop and reconcile before proceeding. Verify the canonical origin URL is the correct repo; do not update a different project. In a **verified clean, nondiverged local main checkout only**, `git pull --ff-only origin main` is allowed. If dirty/untracked relevant files, detached, diverged, or branch already exists locally at a different SHA: **STOP and report**, no `reset --hard`, `git clean`, forced switch, automatic stash or ref pruning. Do not touch local user data.

For Teamwork review, open an already safe/clean campaign worktree or create a **new isolated worktree from the verified remote campaign branch** using the repository's using-git-worktrees policy; inspect the existing worktree map first. Verify `git status`, `HEAD`, `origin/main`, `origin/alpha/...` identities after binding. Do not install models, read protected videos or run real inference during synchronization.

## 1. Strict purpose and no-feature pledge

A single deliverable: **authentic SigLIP2 Base, one authorized video, persistent index, fresh-process requery, source-native PTS and known-moment validity, reproducible Owner CLI handoff**. The single alpha is **not** a web UI, beta, archive crawler, multi-video full indexing, SO400M, three-arm benchmark, precise edit-cut tool, video renderer, ASR or provider/cloud product. Historical SigLIP1 V1 code is preserved and not rebuilt. No new product feature can be adopted because an agent thinks it is 'nice to have'; Owner explicitly froze features.

Approve *documentation of* alternatives and suggestions, not their implementation. `D01–D09` are **prior committed/deferred work**, `S01–S04` are **suggestions not granted for build**. GitGuardian's old false positive stays advisory/nonblocking; CodeScene PR #266 one-time exception is historical only. New actual security defects that block AC-06 are investigated as MUST, with independent evidence.

## 2. Teamwork preflight / A00 review (allowed now)

Controller reads current repo source and tests; does not trust stale handoffs or PR summaries. Produce a compact **exact-SHA A00 audit matrix**, for each A00..A06 and AC-01..AC-07:

- `ALREADY_COMPLETE` = exact current code and tests prove full required behavior.
- `PARTIAL` = existing artifact/seam but missing genuine production acceptance.
- `MISSING` = no code/evidence for mandatory behavior.
- `OWNER_BLOCKED_MUST` = would require actual new authority or changed frozen contract.
- `NOT_OBSERVED` = runtime/host/model/media unavailable; never claim PASS.

Check existing `siglip2_native.py` source-only refusal, frozen `ModelProfile`, profile-specific storage/query geometry, actual CLI `index-local`, `query-local`, `analyze-local --real-mode` and whether the latter can be used for requery **without** reindex (likely not). Compare with legacy V2 Task 4/5/6 and PR #266 real V1 only. Preserve `Gate B=NO_GO_BLOCKED`; identify minimum amendment if required before authentic Base execution. Do not manufacture approval or run model/media.

## 3. Proposed Teamwork execution after a LATER explicit Owner GO (NOT NOW)

One controller / one integration owner, dependency-safe rolling frontier:

```text
A00 repo+authority reconciliation [READ-ONLY FIRST, STOP FOR OWNER]
  └─ A01 exact local Base checkpoint/processor/runtime readiness [AUTHORIZED ONLY]
      └─ A02 real native Base image/text adapter and semantic correctness
          └─ A03 minimally wire current VIP index/query CLI to checked Base runtime
              └─ A04 one authorized cold index + exit + fresh-process persisted query
                  └─ A05 meaningful known-moment check, PTS and fail-closed verification
                      └─ A06 complete review, Owner runnable CLI recipe, alpha receipt
```

Independent read-only contract inspection, tests or QA may overlap while waiting on true dependencies. Never create a fixed subagent quota; **only independent ready work and exclusive writers**. Read the project's Superpowers `brainstorming`, `writing-plans`, `using-git-worktrees`, `dispatching-parallel-agents`, `test-driven-development`, `systematic-debugging`, `requesting-code-review`, `verification-before-completion` when triggered. Preserve immutable SHAs and stale-base checks. No agent automatically merges or promotes a Gate.

**Technical directions:** existing native session is intentionally synthetic-only; true Base loader must have a distinct reviewed authenticated construction path. Preserve V1 historical loader/default and semantic-space separation. Reuse SQLite committed generations and `PersistentLocalSemanticIndexEngine`; do not build another vector DB. Query in **different process** without source sampling/re-embedding. Preserve source-native integer PTS/timebase and `POINT`, no fabricated edit intervals. Validate exact tokenizer/processor/pooling against the actual pinned model and known moments; no numeric-only or fake-only acceptance.

## 4. Discoveries, decisions, and scope defense

For each newly found item, use the template in `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`, maintaining task-branch ledger `docs/alpha/2026-11-14_ALPHA_DISCOVERY_LEDGER.md` once verified.

- `MUST_FOR_ALPHA`: precise current `AC-*` failure, causal necessity, minimal fix and TDD, under existing exact authority; may be added without new feature approval.
- `OWNER_BLOCKED_MUST`: mandatory, but model/download, real media/inference, contract/ruleset/Gate or new owner permissions needed. STOP that path and prepare exact decision request; never bypass.
- `DEFERRED_COMMITTED`: prior approved scope, excluded from alpha.
- `SUGGESTED_NOT_APPROVED`: idea accepted as a *record*, not as an implementation.
- `REJECTED_OUT_OF_SCOPE`: reject duplicate or unrelated expansion.

Never convert optional work into MUST by alleging 'best practice' or to occupy agents. Preserve append-only historic evidence. No destructive Git, no unapproved network, models or media.

## 5. Six-cycle Teamwork proposal refinement

1. **Need:** explain which one-video Owner operation proves alpha and its failure criteria.
2. **Reuse:** verify what exists rather than implementing duplicate V1/storage/query/PTS code.
3. **Dependencies:** map A01–A06 and name exact hard dependencies; optimize wall clock safely.
4. **Adversarial:** challenge fake-vs-real, source-first authorization, model-space mismatch, tokenizer semantic mistakes, index reuse and PTS provenance.
5. **Scope veto:** test every proposed task against AC-01..07; move beta/optional work out.
6. **Deliverability:** executable Owner offline steps, real exact-SHA receipts, no hidden permissions, stop after alpha.

If refinements reveal an existing frozen-spec conflict, show at most two or three scoped choices with risk/impact and your recommendation; await the Owner, not auto-adopt.

## 6. REQUIRED PRE-BUILD RESPONSE — stop here

Return a short **Owner Review Proposal**, not a claimed completion, containing:

```text
LOCAL_SYNC_STATUS: VERIFIED | BLOCKED [exact SHA/path/dirty state]
REMOTE_MAIN_SHA:
CAMPAIGN_BRANCH_SHA:
CURRENT_CODE_A00_A06_GAP_MATRIX:
AC_01_TO_07_EXISTING_EVIDENCE:
PROPOSED_SINGLE_ALPHA_DELIVERABLE:
PROPOSED_TEAMWORK_LANES_EXCLUSIVE_WRITERS:
DEPENDENCY_SAFE_PARALLELISM:
EXACT_FILE_AND_TEST_PLAN_DELTAS:
MUST_DISCOVERIES:
OWNER_BLOCKED_DECISIONS_AND_PROPOSED_MINIMAL_RULINGS:
DEFERRED_AND_SUGGESTIONS_UNCHANGED:
SIX_CYCLE_REFINEMENT_FINDINGS:
QUESTIONS_FOR_OWNER: [only materially missing decisions]
READY_FOR_OWNER_PLAN_REVIEW: YES | NO
IMPLEMENTATION_STARTED: NO
MODEL_OR_MEDIA_OPERATIONS: NONE
```

**STOP after producing the proposal.** The Owner intends to revise/approve it before any BUILD, model asset acquisition/load/inference, real-media processing, cloud calls, branch integration or Gate change. This packet grants none of those operations.
