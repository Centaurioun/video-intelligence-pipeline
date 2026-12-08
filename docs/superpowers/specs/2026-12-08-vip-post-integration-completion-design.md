# R164 — Post-Integration Architecture & Next-Phase Planning

**Date:** 2026-12-08 (Europe/Istanbul)  
**Owner direction:** OWNER_APPROVED_COMPLETION_FIRST / NEW_FEATURES_DEFERRED_BY_DEFAULT  
**Phase:** POST_INTEGRATION_ARCHITECTURE_AND_NEXT_PHASE_PLANNING  
**Status:** Binding prospective scope and planning policy; proposed completion architecture for evidence-based reconciliation. Not an executable implementation plan or operational grant.  
**Canonical pre-publication anchor:** `92788977033515770c58444592dbcc65fde31ae6`  
**Technical execution baseline:** `6dbdc3c4c76ee40780fd6a221624e6d33708caa3` (engineering branch, not main).

## 1. Owner decision and active product finish line

On 2026-12-08, following R163 controller release, the Owner agreed to the completion-first direction: finish what exists; do not pursue new features unless demonstrably necessary, and consider optional additions later according to actual need. The Owner requested Superpowers brainstorming, six-cycle iterative refinement, durable publication on canonical main and direct Architect/Codex collaboration for the next phase.

This is a change of prospective priority, not of the product mission. The approved [AI-first local-first discovery design](2026-12-01-vip-ai-first-mcp-retrieval-design.md) remains controlling: useful source-attributed video/moment search in the performing-arts archive, one shared core, AI-assisted discovery and direct local fallback, independently usable MCP and the visual desktop library/inspection/playback workflow. The approximately 400-hour archive is a target, not qualified coverage. Automated editing, montage, Reels, timelines, NLE interchange, render/export and output QC remain deferred/preserved. Do not reopen Gate 3.

### Completion-first exception rule

- Reuse an accepted implementation, test, representation, environment or contract before proposing replacement.
- A necessary completion item is an existing approved user journey that cannot meet a specified acceptance criterion without the change; a reproduced correctness, custody, security or reliability defect; or the smallest missing dependency for a bounded approved evaluation/operation. Record the observed gap, exact evidence, impact, smallest alternative, owner, acceptance test and stop condition. A feature proposal alone is not a gap.
- Do not add a new capability, modality, model, provider, fusion strategy, pose reranker, fine-tuning, framework, datastore, redesign, broad refactor, new audit infrastructure, or speculative scale mechanism merely because it could improve the system. Park it with a specific reconsideration trigger and do not make it a blocker for the current finish line. A necessary exception that materially changes approved scope requires explicit Owner approval; an ordinary bounded repair still requires a specific task grant and Architect adjudication.
- Do not equate feature completion with synthetic test success, or model similarity with meaningful movement recognition. Do not repeat accepted certification campaigns merely to generate more counts. Run focused changed/dependent checks and a justified integration check when evidence changes.
- Preserve existing implementations, branches, worktrees, receipts, rejected alternatives and deferred capabilities. No destructive cleanup, force push, or history rewrite.

## 2. Reconciled baseline and evidence

The Architect verified R163 terminal GitHub refs and ledger diff; R164 rechecked current engineering, main and terminal-ledger refs before drafting. Repository state controls over older handoff entries.

| Anchor | Immutable identity / disposition |
| --- | --- |
| Engineering target | `antigravity/vip07-shared-product-retrieval-recovery-20261206` at `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`, tree `797fabc186cd3df571aaaa84e3d5c7151dfe259e` |
| Tested portfolio merge | `2841d323120cbf80826a69ad84f4419ab9806ccf`, tree `d2113b61ff809b9078442cbdb07679f08fcf83a3` |
| Accepted P4-VIDEO input | `b587a7df6ec99c9bbdadce5e917763c7d364668b` |
| Accepted P6 input | `5465dddfdd6404d73923d84638eeda94e668c50a` |
| Independent portfolio review | `6c36d91dba2b25b0fc1c280f822042f2dc4d57f7` |
| Successor terminal ledger | `dd615ca25469816892bacdc02d1bd33bc963328c`, tree `31a1ff5147a88a31f676c6e791ca542f3eb90865` |
| Old controller | `P4_P6_PORTFOLIO_ENGINEERING_INTEGRATION_CLOSED`, RELEASED by R163 |
| Main | pre-publication `92788977033515770c58444592dbcc65fde31ae6`; R164 main change is documentation only, not engineering code integration |

Read [integration receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/6dbdc3c4c76ee40780fd6a221624e6d33708caa3/docs/agent-runs/2026-12-08-p4-p6-portfolio-integration-r161/RECEIPT.md), [independent review](https://github.com/Centaurioun/video-intelligence-pipeline/blob/6c36d91dba2b25b0fc1c280f822042f2dc4d57f7/docs/agent-runs/2026-12-08-p4-p6-portfolio-review-r161/REVIEW.md), and [terminal ledger](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dd615ca25469816892bacdc02d1bd33bc963328c/docs/agent-runs/2026-12-08-successor-lead-controller/LEDGER.md). Reported integrated checks: P4 95, P6 233, P3/shared 595 passing executions, no reported failures/skips; total 923 is not deduplicated. Runtime evidence attaches to the tested merge, not a newly executed run on receipt-only successors. Review was static, no independent suite rerun at portfolio level. Prior receipt commits' GitHub `no_user` metadata discrepancy retains R162's nonblocking disposition; preserve them. Final secret scan reported 45 non-merge commits, complete comparison has 53 commits including eight merges. Workspace verifier reported exit 0 with external reference integrity SKIPPED/NOT_OBSERVED and development source auth DISABLED_BY_OWNER; neither grants permission. No new tests or operational checks were executed for this documentation-only decision.

Current closure: P1/P2/P3/P4-POINT/P4-VIDEO/P5-POINT accepted in their respective synthetic scopes; P6 Tasks 1–8 accepted model-free contracts, NOT final route-dependent evaluation. Do not infer P5-VIDEO full operational qualification from P4-VIDEO acceptance. **P6 route-dependent qualification HELD; original P6-T4 NOT ACTIVATED; P7 BLOCKED.** Original P6-T4 campaign must not be confused with completed numbered Task 4 of the later contract-closure implementation plan. Gate 0/1/2 retain M3_SYNTHETIC_READY; Gate 3 M1_CONTRACTED parked. No Gate promotion. Existing historical bounded real/spike evidence may inform design, not qualify this exact integrated tree.

Remaining NOT_OBSERVED for the integrated scope: external reference-pack integrity, real archive/model/provider performance, ranking usefulness, live VIDEO-reference MCP stdio and actual image-byte validation, archive-scale reliability and production trust. Legacy native GUI isolation problem `VIP06-PROBLEM-W06-A-001` is OPEN in the historical handoff; reverify its precise current state before any GUI launch/attachment, do not infer it was fixed or claim persistent effects. P7 additionally requires explicit dataset rights and Owner execution authorization.

## 3. Brainstorming and alternatives

A. Continue feature/capability expansion and optimize before measuring usefulness. Rejected: no current evidence that it is necessary; delays the finish line. Reconsider only after an approved pilot exposes a material diagnosed gap.

B. Treat the engineering integration as operationally complete and immediately index/use the whole archive. Rejected: synthetic/model-free evidence does not establish actual relevance, trust, isolation or scale. Reconsider bounded operation only after independently qualified prerequisites and explicit authorization.

C. Completion-first evidence-driven vertical slices. Selected as Owner-approved direction; the concrete sequencing and acceptance framework below are Architect proposals for focused repository reconciliation. Close only missing essential acceptance evidence, reuse existing code and already qualified paths, obtain a bounded useful-retrieval pilot and user workflow acceptance, then scale according to measured evidence. Allow dependency-safe parallel preparations but keep actual activation/authority gates hard.

## 4. Six-cycle iterative refinement

| Cycle | Stress test and resulting decision |
| --- | --- |
| 1 — Goal, authority, evidence | Define success as the existing AI-first discovery workflow actually usable and useful, not more packages or a larger test count. Separate Owner scope approval, engineering closure, design approval, execution and operational grants. R164 is planning-only. |
| 2 — Alternatives and reconsideration | Reject unlimited feature expansion and premature full archive deployment. Maintain a deferred register with explicit reconsideration evidence; use the smallest existing path before any proposed addition. |
| 3 — Identity and time | Preserve authoritative source/index/query/occurrence/representation identity; source-native integer PTS plus rational timebase for temporal claims. Semantic/model times are candidates, never exact cuts; never use seconds times nominal FPS for VFR. Source immutable. Compare four approved pure-dense arms only through common movement-instance/partition authority. |
| 4 — Executable acceptance and ownership | Define acceptance evidence for each remaining package below, pin the exact base and contracts, require exclusive writers and name the dependency/release conditions. Reuse past test evidence unless a new composition or changed path invalidates it. |
| 5 — Adversarial failure and concurrency | Challenge synthetic false confidence, shared-source leakage, missing/failed queries, forged candidate provenance, reconnect/expiry, artifact disclosure, native DB isolation, provider/network/installation authority and scaling assumptions. Fail closed; parallelize independent read-only preparation rather than duplicate reviews or invent tasks. |
| 6 — Refine/freeze/verify | Freeze the Owner priority, technical anchors, preserved scope, and phase entry/exit. A bounded code-evidence gap inventory and proposed minimal design are the immediate Codex output; implementation planning follows approval, no speculative build. Independent Architect readback required before activation. |

**Builder check:** no independent builder subagent is available in this ChatGPT turn. Architect performed a self-check as a prospective builder: exact missing route coverage, current GUI isolation status, available cached environments, pilot rights/corpus and precommitted acceptance thresholds are intentionally unresolved, not assumed. The first two are repository reconciliation questions; rights, actual media/model execution and final acceptance criteria must be separately authorized. No build or implementation-plan approval inferred from this document.

## 5. Proposed completion architecture and critical path

### A — Close minimum route-to-evaluation evidence gap (first implementation-design priority, not released)

Reconcile actual accepted product entry points with the evaluation contract. Inspect the accepted [NT5 historical design](https://github.com/Centaurioun/video-intelligence-pipeline/blob/6dbdc3c4c76ee40780fd6a221624e6d33708caa3/docs/superpowers/specs/2026-12-06-vip-wp-nt5-real-reference-retrieval-design.md), R68 amendments, [P6 contract closure plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/af183bb5f9bde03a5c09452488fd36bb90a602af/docs/superpowers/plans/2026-12-08-vip-wp-nt5-p6-contract-closure-plan.md) and [R119 execution addendum](https://github.com/Centaurioun/video-intelligence-pipeline/blob/289e129be6139dd7578714b6f8fefd5913369d54/docs/superpowers/plans/2026-12-08-vip-wp-nt5-p6-ruling-119-execution-addendum.md), final P4 receipt and accepted P6 receipts. Use R68/later rulings over obsolete six-arm text. Four arms only: Text->POINT, Text->VIDEO_WINDOW, Image->POINT, Video->VIDEO_WINDOW. No new cross-representation fallback, public raw vector interface, fusion or new ranker.

Exit evidence (proposed, requires approved scoped execution): actual existing route outcomes, initially synthetic/model-free where appropriate, mapped to existing versioned P6 input/result/metric contracts; independent committed partition, query/arm/judgment/pool/report authority and exact movement-instance/source crosswalk; preserved candidate ordering/identity, native PTS/timebase, query vs candidate attribution, typed refusal/FAILED/UNEXECUTED/NOT_OBSERVED and supported-prefix/exhaustion rules. No synthetic success interpreted as real utility. Prove one bounded composed vertical slice per necessary route, not redundant transport copies unless they are required for an approved user journey. Determine what is already implemented before proposing any adapter; a thin internal conversion, if truly necessary, is preferred over a new evaluation framework. Keep P6-T4 campaign inactive until an explicit separate ruling after route-dependent evidence; no hidden activation by naming an internal smoke run a benchmark.

### B — Close minimum product-entry and custody gaps (parallel read-only preparation)

Reuse P5-POINT and P4-VIDEO evidence; determine whether the approved video-reference user journey still needs P5-VIDEO-style real transport/inspection qualification. Reconcile live MCP stdio, normal independently trusted startup with disabled default, artifact bytes/digest and disclosure, native UI/shared-core identity and original-source playback/seek, W06 isolation, and source custody. Historical bounded observations must not be generalized. If code changes are required, propose only the minimum fixes and focused acceptance tests.

Exit evidence for the eventual existing user journey: authorized supported MCP client and desktop/fallback operations reach the same shared core, source-attributed hits remain interpretable, original source can be inspected and played/seeked on native coordinates, no host/default collection DB access or unauthorized state mutation/disclosure; unavailable capability fails closed and is shown accurately. No GUI launch, live transport launch, source IO, external pack retrieval, or provider/model call is authorized by the R164 planning task.

### C — Prepare a bounded real-usefulness pilot (parallel design only)

Reuse existing dataset workbench, rights and labeling protocols, available authorized model/index profiles, and historical pilot evidence. Prepare the smallest justified representative archive subset and fixed query/negative/label plan; no arbitrary sample size or threshold before feasibility, judgment resources and Owner acceptance are known. Precommit corpus/source identities, partition leakage rules (including occurrence/performer/source), query population, metric and comparison definitions, primary and challenge partitions, excluded/unknown states, and resource limits. Reuse Track E for exploratory diagnostics; Track C confirmatory only with frozen human-qualified judgments and independent evidence. Human judgment availability is not a global blocker for unrelated read-only preparation. AI labels do not become gold. Include ranking usefulness, latency and resource measurements; distinguish quality from indexing speed. A pilot must have a specific Owner-approved rights/authorization grant, exact local media list/scope, model/runtime and resource authorization, disclosure/retention policy and approved protocol before execution. No new model downloads, network egress or provider activity inferred.

### D — Product acceptance and scale (later conditional)

After bounded pilot evidence, decide if the existing system is good enough for the approved product journey or needs a small root-cause-specific correction. Demonstrate actual source-attributed discovery, independent MCP/local fallback and visual desktop user workflow with human acceptance; quantify cost, recoverability and bounded scale before larger batches. Reuse incremental indexing, caching and recovery contracts; do not design new infrastructure without workload/failure evidence. A full archive build, production trust, canonical product integration or Gate promotion requires distinct decision/authority. Editing/export remains parked. P7 evaluation may be released only when its qualified route, evaluation, corpus-rights and Owner grant prerequisites are verified.

### Dependencies and stop conditions

A/B/C evidence inventory and design work may overlap if genuinely independent. No A implementation, B operational probe, C real-data run or D activation is implied. First deliver a minimal dependency graph with exact source evidence, accepted evidence to reuse, material gaps, bounded proposed closure, independent path/authority ownership, and executable acceptance criteria. Mark READY only for authorized work; mark HELD/BLOCKED/NOT_OBSERVED explicitly. Do not manufacture a task for every old package or force serial gates when independent planning is available. Prefer one controlled portfolio integration path and fresh immutable verification only for new changes. Stop/escalate if a necessary action would widen scope, require new data/model/provider trust, weaken an evidence contract, or touch shared-core design materially.

## 6. Next controller assignment — planning only

Suggested Goal: `VIP07-R164-POST-INTEGRATION-COMPLETION-PLANNING`. Reuse the existing Codex conversation as the coordinator if its context and in-app browser access remain usable; this is a **new bounded Goal** after R163 release, not revival of its old execution grant or worktree leases. If unavailable, a fresh controller starts from this spec and the frozen anchors. Owner will provide the active Architect conversation link if a fresh Codex needs it; do not invent a link. Communicate directly with the Architect via Codex InApp Browser using the existing active ChatGPT conversation; do not create an unrelated chat or use the Owner as routine message relay. Never claim browser communication succeeded unless observed. If browser unavailable, return compact durable packet and report blocker.

1. Sync current main and engineering refs non-destructively at start/end; verify this R164 publication, exact engineering base, terminal ledger, AGENTS.md and state maintenance protocol. Do not merge main into engineering merely to import docs.
2. Read existing code/contracts and receipts selectively for A/B/C. Use genuinely independent read-only native lanes when helpful and available, not speculative worker count. No writer, no source/test change or new dependency. Do not rerun 923 accepted executions. Narrow read-only inspection and existing repository Git access are authorized; no operational or external-media/model access.
3. Return one compact decision-ready gap matrix with path/line and immutable evidence, candidate smallest closure, dependencies, eligibility and acceptance tests; include rejected optional work and reconsideration triggers. Propose the smallest executable-plan target and identify only decisions materially needing Owner input. No artificial new report or review loops. If persisting a planning memo, use a separate authorized planning branch, docs-only; no canonical-main change by the controller.
4. Send Architect `READY_FOR_R164_COMPLETION_DESIGN_ADJUDICATION` or a concrete blocker. Upon design approval use Superpowers writing-plans; implementation follows an approved bounded plan and task grants. Ordinary execution/review decisions belong to Architect/controller within that authority; no repetitive Owner approval for already granted work.

## 7. Binding invariants

Existing authority order and Superpowers trigger-based workflows remain; systematic debugging before fixes, TDD for behavior changes, scoped code review, verification before success, exclusive ownership, immutable candidate SHAs, stale-base checks, and adaptive useful parallelism. Evidence classes MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE stay assertion-level; NOT_OBSERVED is a state, not a class. No real/protected archive execution, model download/inference, provider/cloud call, unapproved network egress, dependency acquisition, production provisioning, Gate promotion, real-media editing/export, destructive cleanup, or canonical-main product-code integration without explicit current grant. Repository Git publication here is expressly authorized for this policy/documentation only. Main protection and ordinary repository controls must not be bypassed.

This policy supersedes conflicting older prospective next-action or feature-expansion instructions, not their historical evidence or narrower authority. Preserve the charter's mission; revisit optional features only after the existing product reaches its accepted finish line or a necessary exception is explicitly justified. Do not assign a fabricated completion percentage.
