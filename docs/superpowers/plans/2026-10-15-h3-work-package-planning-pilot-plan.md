# H3 Work-Package Planning Pilot Implementation Plan

> **For agentic workers:** Follow repository-native `NATIVE_PARALLEL_DISPATCH_REQUIRED` for fresh planning roots; use Superpowers `using-git-worktrees`, `dispatching-parallel-agents`, `verification-before-completion`, and `writing-plans` where relevant. Stock `subagent-driven-development` is exceptional under this repository's current policy rather than an automatic mandate. All steps use checkboxes.

**Goal:** Produce a durable, independently reviewed, right-sized B/D-area H3 work-package proposal and cross-area reconciliation, then a safe scaled rollout plan, without starting any product implementation or changing controller/Atlas authority.

**Architecture:** Two fresh project-bound native read-only planning roots investigate B and D in parallel using exact Git evidence; one distinct cross-area arbiter reviews boundaries and produces a frozen pilot decision packet. Existing authoritative task/grant gates remain separate from planning outputs.

**Tech Stack:** Git/GitHub; immutable commit/tree/blob identities; Codex native `list_projects`, `create_thread`, `list_threads`, `send_message_to_thread`, `read_thread`, `wait_threads`; repository Atlas/Portfolio specs and Superpowers skills.

**Spec:** `docs/superpowers/specs/2026-10-15-native-h3-work-package-rolling-orchestration-design.md`

**Status:** Pilot direction owner-approved in chat; concrete execution packets below remain planning-only. Publication of this plan does not activate DAG/task grants or authorize later H3 source work.

## Global constraints

- Current baseline to reverify: canonical `main@1ae60a9b7f0860910b40780016b55ae4372ea874`, tree `c7b8d029a9c5c47135412e4da12285d65c07eae0`.
- Do not overwrite dirty shared checkout; no rebase/reset/clean/worktree removal or force push.
- The historical Remaining Work H3 local-first finished scope and the VIP V2 M0–M5 non-operative DAG are distinct. Never infer new READY status by matching H3 names.
- The pilot is read-only **with respect to source/Atlas/controller**. Durable planning writes, if separately authorized, belong on disjoint isolated planning branch/worktrees and must be independently reviewed, signed when required and safely pushed; never to canonical main.
- For this initial pilot, agents may return their complete versioned Markdown/JSON *in-thread* and exact existing source refs if publication permission or safe worktree binding is unavailable. Do not falsely claim Git-backed persistence of unseen files.
- Preserve Coordinator #1 retirement/F01, #2/#3 E04 historical work and #4/#5 prospect roles; do not assign their writer scopes.
- No provider calls, model downloads, protected/real media, production renders, secret/key access, trust profile/revocation changes, grants or leases, controller CAS, or Gate promotion.
- Never bypass failed mandatory checks. Read-only analytical parallelism is not proof of source-work authority.
- Avoid retrying an ambiguous `create_thread` result with pending `clientThreadId`; no resolver unless current tool schema explicitly establishes one.

## Review focus — five likely failure modes

1. **Wrong authority:** current main Atlas says PLANNED while terminal control-plane says historical H3 VERIFIED. Expected: two-source attribution, not silently revised Atlas.
2. **Duplicate work:** proposed “new” B05/D02 features already implemented. Expected: exact code/blob and accepted-scope delta test before generating H3.
3. **Stale bases:** D05 source branch diverged from main. Expected: ancestry and changed-path inspection before any merge recommendation.
4. **Shared interfaces:** B/D share retrieval adapter/query modality boundaries and C05 consumes B05. Expected: one owner per shared path with explicit consumer contracts.
5. **False parallel success:** two native IDs but sequential work or unverified worktree. Expected: actual timestamps/overlap and correct state labels; blocked evidence when tool cannot bind.

---

## Task 0 — Freeze pilot evidence and authority

**Responsibility:** one temporary planning-controller reader; no source writer.

**Inputs:** governing documents, canonical main, terminal remaining-work control-plane, portfolio manifest, pinned v0.4 DAG and available B/D candidate refs.

- [ ] Read `AGENTS.md` and the canonical handoffs; verify latest remote main and pinned source branches/trees.
- [ ] Record main SHA/tree; identify historical H3 local-first terminal scope and its separate authorizing control-plane branch.
- [ ] Verify draft VIP V2 DAG status and manifest `NON_OPERATIVE_DOCUMENTARY_CONFIGURATION`; keep its `ready_authorized_nodes=[]` unless independently changed by authority.
- [ ] Enumerate B/D and immediate upstream/downstream dependency sources with exact refs; classify missing refs NOT_OBSERVED.
- [ ] Confirm no active write-domain collision with retiring F01 and paused E04 Coordinators.
- [ ] **Check:** report frozen inputs + source provenance + no unverified operational READY claim.

**Output:** `pilot-baseline-receipt` (in-thread or separate authorized planning artifact).

## Task 1 — Prepare two self-contained native planning packets

**Responsibility:** planning Controller only; packets in companion `docs/superpowers/plans/2026-10-15-h3-planning-pilot-packets.md`.

- [ ] Assign unique run IDs and disjoint planning output namespaces to B and D.
- [ ] Specify exactly which immutable refs each reads, including per-branch discrepancies and canonical current sources.
- [ ] Specify zero source-write paths, zero grant/lease/signing scope, current allowed tool set and tiny bounded exceptions for read-only analysis.
- [ ] Require evidence-labeled classifications and right-sized proposed H3 schema from spec §6.
- [ ] **Check:** an agent seeing only one packet can start without any Coordinator conversation history.

## Task 2 — Dispatch fresh B/D native read-only planning roots

**Responsibility:** designated temporary pilot Controller; no execution H3 dispatch.

- [ ] Inspect current Codex `list_projects`, `list_threads`, `create_thread`, `read_thread`, `send_message_to_thread`, `wait_threads` schemas and model policy.
- [ ] If available, use two `create_thread` calls with project ID from current `list_projects`, unique titles and isolated-worktree targets, first turns read-only, before waiting.
- [ ] Verify actual native `threadId` (not `clientThreadId`), project/host/worktree/branch/base identity; if unresolved, hold that lane and report, do not create duplicate.
- [ ] Dispatch B and D concurrently; `wait_threads`/read with bounded cursor-based monitoring. Do not claim automated persistence beyond active Controller turn.
- [ ] **Check:** return `NATIVE_THREAD_IDS`, `WORKTREE_BINDING_EVIDENCE`, `OVERLAP_OBSERVED` with timestamps or `NOT_OBSERVED` plus precise blocker.
- [ ] If current runtime has no native tools, present the self-contained B/D packets for explicit manual launch; label `MANUAL` rather than claiming coordinator dispatch.

## Task 3 — B-area evidence-backed decomposition (one planning root)

- [ ] Read historical B04/B05 states and exact current canonical source; inspect published `execution/ag-b05-03-candidate-reconciliation@e40cb22412ca2b7af5b9bc185b6407f2afc699b7` as evidence, not acceptance.
- [ ] Identify the accepted-scope B04→B05 lineage, current delta, C05 consumer and shared interface paths.
- [ ] Draft no more H3s than actual independent deltas justify; fold micro-rechecks into neighboring packages.
- [ ] Attach frozen refs, dependencies (SOFT/HARD/INDEPENDENT), exact test/review gates and conflicts for each proposed package.
- [ ] **Check:** B packet contains no invented source-writing grant, no duplicate historical acceptance and at least one explicit “do not redo” identity or evidence-supported absence.

## Task 4 — D-area evidence-backed decomposition (one planning root)

- [ ] Read canonical D02/D05 implementation/tests and published `candidate/ag-d02-07-query-contracts@f85ab74ef470d559d069d84de7730ea03ca6dfb0` and `execution/ag-d05-08-readiness-20261015@2da9ae79f34494091c3ccaecc14431be3d72d4b7`.
- [ ] Capture stale-base/ancestry hazards for D05; recommend an isolated minimal delta reconciliation, not direct merge.
- [ ] Draft bounded H3s for actual D deltas only; identify B/C consumers and Gate-1 contract implications.
- [ ] Attach exact regression tests, independent review conditions, resources, source-exclusive path proposals and dependencies.
- [ ] **Check:** D output explicitly separates existing source and new proposed work; no D05 merge acceptance is asserted.

## Task 5 — Independent cross-area reconciliation

**Responsibility:** distinct reviewer/arbiter, not B or D package author when practical.

- [ ] Compare B and D packet IDs, source refs, delivered functionality, boundaries and produced/consumed contract fingerprints.
- [ ] Build a path/contract ownership matrix: no overlapping prospective source writer; shared surface gets single owner and consumer tests.
- [ ] Reconcile SOFT dependencies that enable parallel BUILD without crossing HARD_VERIFY; show at least one concrete unlock/critical-path rationale, else document none.
- [ ] Assign provisional size scores MICRO/MEDIUM/LARGE and a reason for each split/merge.
- [ ] Reclassify any proposed package that duplicates accepted code as SATISFIED/REUSABLE, not fresh BUILD.
- [ ] **Check:** any contradiction is a specific finding with action and owner, not a vague “blocked by authorization.”

## Task 6 — Pilot independent review and owner disposition

- [ ] Conduct skeptical exact-artifact review of design, packets and B/D plans; check all five review-focus failure modes.
- [ ] Revise documentary proposals once from findings with identity change recorded; preserve rejected alternatives.
- [ ] Present a concise owner packet: proposed B/D H3 count, per-package dependencies/path owner, evidence gap, executable next task, measured overlap evidence and current authority status.
- [ ] **Check:** owner can approve/scope/revise next execution wave without searching old chats.
- [ ] No planning acceptance grants live task approval or schema/Gate promotion.

## Task 7 — Scaled remaining-area rollout (after pilot review)

- [ ] Recompute *remaining* H1 areas from source and terminal-historical records: A,C,E,F,G and any B/D cross-area spillover, not an invented fixed number.
- [ ] Assign one planning root per **meaningful** area; combine small areas when needed; let H4 analysis helpers parallelize independent source/docs/test inspections.
- [ ] Run independent planning analyses with the same packet contract; integrate only one portfolio-wide DAG proposal after cross-area contract arbitration.
- [ ] Seek new exact owner disposition for operational worker grants, leases, frozen successor contracts and any Atlas/registry promotion before source dispatch.
- [ ] **Check:** demonstrate how to maintain rolling READY/VERIFY/REPAIR, real concurrent capacity and compact Git-backed receipts, without claiming an active unattended scheduler.

## Finish-line and stop conditions

Pilot **DONE_FOR_PLANNING** iff Task 0–6 receipts meet evidence, disjointness, overlap, review and zero-mutation constraints and the owner has received a coherent decision packet. A blocked communication tool may produce **PLAN_COMPLETE_DISPATCH_NOT_OBSERVED**, not false native success.

Do not launch real H3 code workers or activate the draft VIP V2 portfolio from planning permission. No direct canonical main mutation or new trust-root framework. Publication of this plan branch is durability, not adoption.
