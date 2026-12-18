# VIP — Targeted Boost Recovery Campaign

**Status:** OWNER-REQUESTED STATIC ANALYSIS ONLY; proposals are not operational releases.
**Date:** 2026-12-18
**Repository:** Centaurioun/video-intelligence-pipeline

## Purpose and scheduling

The broad Swarm audit is finished. Do not run another whole-project audit. Use Boost for the few hard decisions where additional reasoning can prevent expensive implementation and qualification loops. Deliver concrete, implementation-ready *proposals* with explicit proof and approval gates, not more general recommendations.

Run separately, in this priority order:
1. BOOST-01-B12-RUNTIME-RECOVERY.md — highest priority: identify the shortest trustworthy real-model qualification recovery.
2. BOOST-02-CANONICAL-SEARCH-JOURNEY.md — select and specify a single real product journey across the retrieval core, Desktop/Bridge and MCP.
3. BOOST-03-SOURCE-CUSTODY-AND-IO.md — optional, only if quota remains and its conclusions would change the first-slice engineering plan.

The first two are independent static analysis missions; neither requires B12 execution. Start one at a time by default to avoid exhausting the shared rolling quota simultaneously. The third does not block the first two. Keep deterministic integration tasks, such as restoring a missing MCP entrypoint, for later authorized Teamwork/Codex execution rather than spending a separate Boost on them.

## Immutable reference points

- Canonical main at campaign preparation: 4dda87bdc4e90d2b30cfb23280e91827d7b2ae50.
- Swarm result PR #383, head 2c724b8ff031b154d626f8ad6e7c3015c1661a06 (documentation only; not merged).
- F23 accepted composition: 78246b60a6dfa66eeadee02918872b866e5f2568; underlying product composition 50589cf5bd56f240ad3303724a958ee94f9c6858.
- Earlier engineering reference f0f2238a063a93f9da214907b0abcf28aef00896 contains an MCP server implementation. Do not assume it is identical to E11.
- Read the seven Swarm reports in docs/audits/2026-12-18-vip-swarm-recovery/results/ at the pinned Swarm ref. Read governing product spec, discovery packets, architecture decisions and relevant acceptance receipts at their exact source refs, not mutable worktrees. The brief branch is not the product source of truth.

The Owner previously paused Codex under VIP-RUL-275. The new authorization permits this bounded analysis and documentation publication ONLY. Codex stays paused. No operational holds are lifted. Do not restart workers, alter product source/configuration, run tests/builds, invoke protected runtime/interpreter/model/MPS, mount images, access real videos or private home/Codex paths, call providers, download assets, enable network egress for the product, or change host/dependency configuration. Git repository access and publication of approved text reports are the only external work in scope. No secrets, private paths, media names/digests or raw private logs in published reports. No main merge, force push, cleanup, worktree deletion or auto-implementation.

Read repository AGENTS.md and applicable higher-priority rules. Reconcile obsolete instruction pointers with frozen documents rather than silently superseding authority. If a source or receipt is inaccessible, mark it NOT_OBSERVED or REPORTED_ONLY with exact impact and smallest follow-up request. Do not fabricate authority or treat a static PASS as live qualification.

## Corrections to carry forward

The audit is valuable but not self-certifying:
- Missing src/vip_fvs/mcp_server.py at both F23 refs is independently source-supported. Earlier remote code exists; the exact E11 branch/SHA cited by Swarm was not retrievable from GitHub during follow-up. The precise omitted test set and accepted E11 provenance need reconciliation. The shared retrieval test contains an MCP-install skip; passing unrelated tests cannot certify MCP.
- Bridge media-presentation startup rejects a supplied configuration without authority; this is a specific fail-closed optional route, not proof of every Desktop invocation crashing. Preserve the authorization boundary.
- The Workspace launch can select fake embedding. Separately, Swift passes Personal Local startup configuration, and the Personal Local Bridge consumer requires a real direct-modality identity/runtime. "Always fake" is overbroad; see BOOST-02.
- Historical Git qualification timers are not evidence about the newer private B12 supervisor. See BOOST-01 for reported actual attempt history.
- C11's exact eight-video local corpus admission and C12's protocol freeze were previously reported accepted in private pause history. Git absence does not reopen them. Source truth/judges/scoring remain held. Do not inspect those videos or request redundant admission.
- F23 scoped acceptance, D21/D22 source-native timing and other scoped receipts are not revoked by this audit. Report missing end-to-end capability separately from a regression. F11 historical qualification scope and F12's later Route B are not interchangeable with Stage 2. Replacing a proof-policy edge requires explicit Owner decision.

## Evidence and reporting contract

Every key claim must give exact ref:path:line/symbol, evidence scope and confidence. Distinguish VERIFIED_SOURCE, VERIFIED_RECEIPT_SCOPE, REPORTED_ONLY, NOT_OBSERVED and inference. Use the project's canonical assertion-level evidence classes (MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE) only where applicable; NOT_OBSERVED is a state. Separate defect, deliberate scope exclusion, missing evidence and proposed new capability. Do not count tests as product success or sum overlapping suites.

Use Boost's available analytical workflow to challenge the strongest alternative. One focused independent challenge/reconciliation pass is sufficient unless a material unresolved contradiction survives. Do not spend quota on agents reiterating the same source inventory or repeat whole-project scans. For each decision record six short refinement passes: product scope, repository evidence, dependencies, parallelism, failure/safety, execution simulation. Record what changed and surviving uncertainty, not six copies of the analysis.

Required output structure (one focused report per mission):
- Executive decision, alternatives and rejection/reconsideration triggers.
- Claim/evidence table including corrections to Swarm.
- Minimal proposed engineering work packets: dependency, exact path/symbol ownership, changed contract, acceptance/negative test, rollback/stop, separate authorization and evidence to capture; estimated effort bands, not invented dates.
- One explicit critical path and parallelizable non-overlapping work.
- Remaining decision requested from Owner and minimal evidence still missing.
- Six-cycle refinement summary; independent challenge disposition; limits.

## Publication

Read this campaign document and only the assigned mission at the exact brief commit specified by the Owner. Create one new isolated result branch from that exact brief commit: audit/vip-boost-01-20261218-results, audit/vip-boost-02-20261218-results or audit/vip-boost-03-20261218-results, respectively. If a branch already exists, stop and reconcile; never overwrite. Exclusive writer for the assigned Markdown report under docs/audits/2026-12-18-vip-swarm-recovery/boost/results/. Publish one documentation-only draft PR targeting audit/vip-boost-recovery-20261218-brief (stacked on the unmerged Swarm audit; no changes to PR #383). Preserve root main. Verify exact branch HEAD, parent/base, changed path(s), no product/runtime changes, no sensitive data, and remote readback. If PR tooling is unavailable, publish only authorized docs on its isolated branch and report the blocker honestly. If quota approaches exhaustion, save the partial report with incomplete scope and verified claims; never claim completion or start a new mission.

Return PR URL, exact report commit, recommended decision, principal findings and remaining blockers. Stop after the assigned report; await Owner. No automatic continuation.
