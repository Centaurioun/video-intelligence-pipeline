# VIP — Independent Architecture, Completion and Recovery Audit

**Mission:** VIP-SWARM-RECOVERY-2026-12-18  
**Mode:** Antigravity /swarm with Orchestrator selected  
**Authority:** OWNER-REQUESTED SOURCE/DOCUMENT AUDIT ONLY — NOT PRODUCT IMPLEMENTATION OR OPERATIONAL RELEASE  
**Repository:** Centaurioun/video-intelligence-pipeline (private)  
**Output:** One documentation-only draft PR with a decision-ready independent audit and proposed recovery plan.

## 1. Mission and attitude

You are an independent, adversarially fair audit team. Determine what actually works, why substantial development and verification have not produced a finished user experience, and the shortest credible path to an honest limited release and then the approved discovery product. Examine the entire active architecture: requirements, past and present decisions, implementations and actual callers, tests, operational evidence, source lineages, project management, resource use and the cumulative cost of assurance.

Challenge the previous Architect, Codex, Antigravity, their reports, this brief's historical account and your own assumptions. No ruling or earlier technical design is immune from criticism. Distinguish a recommendation to change a rule from permission to break it. Identify good decisions and reusable work as well as mistakes. Do not flatter the Owner or manufacture defects. If a complex control is necessary, explain the concrete failure/threat it addresses and evidence. If a smaller control is sufficient for the current use case, propose it with its remaining risks.

**Success means an actionable, evidence-led decision, not a rewrite, a large test count, a new management system, a percentage-complete estimate, or using as many tokens as possible.** Prioritize findings that change an engineering or Owner decision.

## 2. Authority and boundaries

The Owner authorized this audit separately. Codex's preceding campaign is paused under VIP-RUL-275; do not resume it.

- Read repository-tracked source, tests, specifications, decisions, commits, PRs and receipts through existing authorized access. Read already available local Git objects non-destructively. Use an isolated audit workspace or read-only Git access, never switch/mutate the Owner's active or paused checkout. Record tool/workspace limitations rather than trying guessed binding methods.
- Treat repository records as technical evidence, not permission to reactivate historical commands. Respect current governing rules and explicit Owner authority; superseded instructions are historical. Do not use a finding or status label as execution authority.
- No source/test/config/dependency edits, model downloads, runtime changes, builds, test-script execution, real/protected media access, FFmpeg/video processing, inference, native app/Bridge/MCP launch, scratch mounts, provider calls, deployment, or Gate promotion. This initial audit is static and evidence-led; propose later focused reproductions but do not run them. Safe read-only Git, source/document queries and static analysis are permitted; no repository runtime execution.
- No reading private Codex evidence or other private home files, media directories, model roots, credentials, or other repos merely because their paths appear in documentation. Review private-only evidence only if the Owner separately supplies a sanitized excerpt or explicitly grants that specific read. Missing evidence is a limitation, not evidence of absence. Do not disclose or commit private media identities/paths, source digests, embeddings, labels, raw private logs, credentials or model assets. Use existing authorized repository access for the audit and its docs PR only; no external service or VIP runtime network access is granted.
- No launch/stop/message of prior Codex workers; no edits to paused worktrees or historical evidence. No reset, clean, force push, pruning, worktree/branch removal, host security changes or canonical-main integration.
- Only your new audit checkpoints/reports in the dedicated output directory and ordinary Git commits/push/one docs PR are permitted writes. Leave historical docs, code, tests, CI, AGENTS.md, governing contracts and other branches unchanged. No merge.
- If part of the evidence is unavailable, continue the independent lanes and record REPORTED_ONLY / NOT_OBSERVED. Escalate only decisions that materially change the audit. No fabricated authorizations, repeat operational attempts or tool-binding loops.

## 3. Product intent and success levels

The current Owner-approved direction (2026-12-01, refined in VIP-FIN-26) is **local-first AI-assisted video/moment discovery**, not automated editing:

1. Bring a permitted small performing-arts library into a reusable, versioned catalog and index.
2. Ask a natural-language question; obtain relevant source-attributable videos and candidate moments, with honest empty/unavailable/failed states.
3. Inspect visual evidence/previews, seek and play the original when permitted and available.
4. Save an attributable selection, close and reopen it.
5. Independently retrieve through a supported MCP client with GUI closed, using the same admitted generation and shared core. Preserve direct local search without AI assistance.
6. Establish real retrieval usefulness via appropriately designed evaluation and distinguish limited workload from archive-scale claims.

Nonnegotiable current invariants: immutable originals; stable source occurrence/revision/stream identity; source provenance; source-native integer PTS and rational timebase (never nominal-FPS arithmetic for VFR frame identity); honest uncertainty, missingness and availability; semantic timestamps are candidate evidence, not exact temporal boundaries; privacy/local-first handling; separately granted sensitive operations. Automated cutting, Reels, montage, NLE, render/export and output QC are deferred, not deleted (Gate 3 parked). Preserve historical work. The approximately 400-hour archive is a future target, not demonstrated supported size.

Distinguish four outcomes:
- **First usable slice:** witnessed repeatable desktop discovery plus a separate compatible MCP journey on a small admitted library.
- **Useful pilot:** genuine relevance decision on frozen queries and authorized human evidence; negative/inconclusive is a legitimate experimental result.
- **Discovery v1:** approved claims supported by actual versioned operation, recovery, documented size and first-user acceptance.
- **Archive target / deferred research:** measured expanded workload and experimental models/modalities, not automatic blockers for an honest limited release.

## 4. Reconstruct the evidence baseline

Canonical main and the accepted F23 branch/commit and acceptance document were read directly from GitHub by the commissioning Architect on 2026-12-18. The other listed starting refs are cited in those verified records; check them independently. Recheck ref/tree and exact access before making mutable-state claims. These anchors do not establish local worktree, private runtime or actual test results.

| Anchor | Ref |
|---|---|
| Canonical documentation main, VIP-FIN-26 plan | 4dda87bdc4e90d2b30cfb23280e91827d7b2ae50 |
| Accepted integrated F23 evidence successor, NOT canonical main | 78246b60a6dfa66eeadee02918872b866e5f2568; branch codex/vip-fin-26-f23-rul233-doc-remediation |
| Reviewed F23 product candidate | 50589cf5bd56f240ad3303724a958ee94f9c6858 |
| F23 acceptance record, read at accepted successor | docs/agent-runs/2026-12-17-vip-fin-26/F23/ACCEPTANCE.md |
| Earlier engineering anchor in official plan | f0f2238a063a93f9da214907b0abcf28aef00896 |
| Historical qualification anchor in official plan | 0061c8c6b23f9a16175d309344f4d0d24f4a9b0b |

F23 acceptance explicitly covers integrated composition/evidence closure only, not native startup, protected model execution, real-media qualification, production readiness, Gate promotion or main integration. **Auditing only main would miss accepted engineering changes.** Pin each reviewed commit/tree, distinguish product vs docs-only successors and compare consumed blobs where material. Inspect related lineages by immutable ref; never merge them merely to examine them.

Read at the appropriate refs:
1. AGENTS.md, PRODUCT.md, docs/INDEX.md.
2. docs/project/00_PROJECT_CHARTER.md, 01_CURRENT_STATE_AND_HANDOFF.md, 02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md, STATE_MAINTENANCE_PROTOCOL.md (all under docs/project).
3. docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md and 2026-12-17-vip-discovery-finish-design.md.
4. docs/superpowers/plans/2026-12-17-vip-discovery-finish.md and 2026-12-17-vip-discovery-packets.md; follow referenced dependency and portfolio registers.
5. F23 ACCEPTANCE.md, COMPOSITION-MANIFEST.md, REVIEW-PROCEDURE.md, SIX_CYCLE_REFINEMENT.md and linked reviews/receipts. Trace component acceptance to exact source and acceptance SHAs.
6. Relevant product source/consumers/tests, agent-run receipts, decision records and any accessible historical positive runtime evidence. Read docs/architecture/ASTRA_DECISION_REGISTER.md, CANONICAL_CONTRACTS.md, THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md, CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md and the active resource policy when relevant to the findings.
7. For Six-Cycle Iterative Refinement, use docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md §2 as methodology, not a current denominator.

Build and share one evidence index. Use targeted searches, inventory, exact refs/diffs, caller and test inspection; do not dump long historical records into every worker context. Cover every active subsystem and user journey. Examine older/deferred code where a shared dependency or past decision is material; do not spend unlimited tokens on obsolete branches, generated/vendor files or unrelated deferred export workflows. State actual coverage and omissions; do not claim exhaustive line-by-line coverage.

### Incident context to investigate, not predetermined findings

These are summaries of prior Codex/Architect checkpoints, some recorded only locally. They are REPORTED_ONLY until independently matched to accessible evidence. Use as search leads, not authority or proof.
- A/B/C/D/E/F generated-only components have reported scoped acceptance: batch consent and actual synthetic resume/reopen/search; saved source-native seek/refresh; Direct/MCP consistency, and composition F23. Check exact scope and actual consumption. Component acceptance is not actual hardware or end-to-end operation.
- B12: first reported consumed operation encountered a native failure associated with early MPS driver-memory telemetry initialization; later containment/startup successor reached runtime preflight but exited 1, without retained child stderr or completed preflight, observed model construction or inference. Do not treat exit 1 as a recurrence of the earlier SIGSEGV. The exact later exception is not established. Seek earlier reported positive EG2 synthetic qualification (including historical P1.3) in the repository; prove its exact context and whether transferable, not merely whether it exists.
- RUL273 diagnostic successor was reported frozen with 58 generated tests passing and an independent PASS. Subsequent audit found an unresolved material issue: synchronous diagnostic filesystem calls can stall past between-call deadline checks, and capture can consume the full teardown reserve instead of preserving detach time. Candidate NOT ACCEPTED. Fresh proposed attempt inert/unconsumed, earlier consumed attempts preserved. No protected operation, retry or new code authorized.
- F12 original app run reportedly reached a generated Workspace fake-embedder query with three results, followed by clean shutdown, but omitted required refusal observation. Supplemental attempt was consumed without readiness, Bridge, query or refusal. Reported operator sequence/config omissions and a separately discovered startup incompatibility are not proof of a product bug. Proposed Personal Local source-identity refusal is a different operation/identity pair from Workspace candidate-ref playback; existing Personal Local consumer reportedly requires a model-bound route. Determine intrinsic vs chosen proof dependencies. A model-free route investigation was closed; you may propose a differently scoped future decision, not reopen or execute it.
- C11 reported exactly eight admitted local videos; no real indexing or relevance study occurred. C12 reportedly frozen, human truth and second judge pending, scoring held. D23 generated fixture/admission preparation reportedly accepted only in synthetic scope, native use not established. F23 composition verified in narrow documented scope.
- Last reported pause: no active writer, B12 successor not accepted, VB12 unsatisfied, F12 model-bound recovery deferred pending VB12, A22/D23 held, no main integration. Never reactivate old work from a dated status paragraph.

## 5. Swarm organization and resource policy

Use real Swarm coordination with named lanes and the shared board. Recommended model setup: Orchestrator = Gemini 4 Neon Medium; Executor = Gemini 4 Hydrogen Low. No Carbon, new billing, account/plan changes, or quota workaround. Record actual applied models/efforts when observable; don't assume a worker inherits the executor model merely because Orchestrator is selected. Prefer Neon Medium for complex architecture/runtime/critical-path reasoning and final verification. Hydrogen Low is useful for mechanical inventory, source/ref lookup and report formatting; route causality or difficult cross-contract judgments to Neon. Selectively use higher effort only if the Owner's non-Carbon policy and remaining quota permit it. Don't assign an additional agent for every finding.

Eight distinct responsibilities follow. Names are suggestions; combine compatible scopes if quota is tight. Begin with 4–6 useful lanes (architecture, runtime, one or more active product lanes, delivery); roll into remaining scopes as capacity frees. No artificial wave barrier. Each lane returns evidence-linked findings as soon as useful. One independent verifier (prefer Neon Medium; no Carbon) challenges material findings/synthesis; the coordinator is the sole report writer and publisher. Use Hydrogen for mechanical work on behalf of the reasoning-heavy lanes; do not silently downgrade their final conclusions to a mechanical scan.

| Worker | Remit and checks |
|---|---|
| @architecture | Requirements and decision archaeology; actual component architecture, modules, entry points, contracts, ownership, trust boundaries, duplicate/paralleled implementations; governing vs obsolete decisions; justified complexity vs avoidable complexity. Trace rationale, alternatives and consequences. |
| @runtime | EG2 eligibility, Mac/MPS/Python/model/profile/processor compatibility, imports and startup order, environment locks, telemetry, scratch/containment, supervision, deadlines, lifecycle and diagnostic retention. Separate each B12 failure and its actual last proven step. Compare historic positive EG2 evidence with the active route; identify shortest discriminating future test and proportionate control alternatives. |
| @media | FFmpeg/ffprobe contracts, immutable inventory and revision/occurrence/stream identity, native PTS/timebase/VFR, previews and cached assets, missing/stale/offline sources. Trace native evidence into result and seek; challenge lossy frame conversions and mutable-path identity. Ignore deferred editing/export except consumed seams. |
| @retrieval | Library build, admission, resume, versioned/ incremental index, persistent reopen, data schemas, intent/embedding, ranking and empty/error states, offline availability, direct/AI-assisted fallback, multilingual ballet queries. Trace active code from source identity to hit and saved state. Audit evaluation and representation decisions without generating labels or running inference. |
| @desktop | SwiftUI entrypoint/settings/startup mode, Bridge and app lifecycle, catalog/search/preview actual routes, source playback/refusal, source-native seek, persistence and reopen. Trace exact reachable UI actions/arguments, compare Workspace and Personal Local, reconcile F12/D23/D24 proof obligations. Distinguish injected tests from witnessed app journey. |
| @mcp | Independent MCP startup/stdio, discovery/tools/schema/serialization, actual client and local fallback, query/result/source/timebase parity against shared library/index/profile, error/refusal. Determine which dependencies require qualified model vs native UI; distinguish protocol test and real client interaction. |
| @evidence | Test/CI scope, exact candidates, actual user acceptance selectors, fake/injected seams, false-green/missing negative cases, history of test/review corrections, failure evidence retention and duplicated verification. Inspect rather than run tests. Identify where PASS did not prove a critical real behavior. |
| @delivery | Portfolio, 31 H3 packets, prior decisions/worktree/ref/evidence history, approvals and interruption/late-defect loops. Rebuild the minimum critical path; separate hard data/code/resource/authority edges from selected qualification/process dependencies. Identify accepted work to reuse, remaining true blockers, merge/replace/park/reorder candidates, and where coordination consumes more than it saves. |

Coordinate across lanes: @runtime shares route/identity facts with @desktop, @retrieval, @mcp; @media shares source/time invariants; @evidence checks the actual claimed proof; @architecture and @delivery reconcile technical vs policy causes. One lead per finding, cross-link duplicates. Keep board updates concise, not repeated whole-repo dumps. The independent verifier tests the strongest allegations, counterevidence and proposed shortcuts, not every mechanical lookup again.

### Five-hour and weekly quota behavior

The Owner wishes to use the expiring allowance for a high-quality audit. Exact token prices, remaining quotas, reset times and durations are not established unless observed in supported UI. Optimize information gained, not token spending. Prioritize P0/P1 and real user journeys before optional low-priority coverage; checkpoint coherent findings early and at lane transitions, not only in chat. When quota pauses a worker, record its partial findings, unread scope and next pointer, keep independently eligible work going without recreating it. Do not assume quota refresh automatically resumes the worker. Continue the same durable checkpoint once the user/natively authorized mechanism resumes it. If interrupted, return the best honest partial report. Do not use alternate accounts, API billing, or a bypass.

## 6. Audit questions and method

Use Superpowers brainstorming for alternative recovery designs, systematic-debugging principles for failure reconstruction and verification-before-completion for evidence. TDD/implementation/refactoring are not activated; propose a future smallest reproduction and acceptance check instead. Apply the project's Six-Cycle Iterative Refinement to synthesis, not six duplicative full scans (section 8).

### A. Architecture and requirements

- Produce an as-built map from source/catalog through representation/index, search/results, visual UI/Bridge and independent MCP to saved/reopened state. Identify real endpoints/consumers, artifacts, runtime inputs, shared identity/profile and trust boundaries, error states. Mark real product code vs generated injection vs historical/deferred paths.
- Trace at least one complete intended desktop and one independent MCP path from user request to final identity/evidence, including their first missing step and actual then proposed acceptance observation. Identify shared-code divergence or duplicate logic only when a current consumer or material maintenance cost makes it relevant.
- Trace product evolution, especially December's discovery-first decision replacing Reels. Identify obsolete constraints/dependencies that may survive in current execution; retain historical rationale. Determine which requirements are user needs, correctness invariants, risk controls, engineering policy choices or platform/tool/authority constraints.
- Assess scalability/maintainability/performance only from applicable evidence; do not default to broad rewrites, speculative model migrations, optional new infrastructure or architecture for the 400-hour target before the small-library outcome.

### B. Why delivery stalled

Produce a selective causal timeline from material decisions and failed attempts, not a dump of all rulings. For each: contemporaneous objective, choice and alternative if recorded, observed outcome, evidence/ref, causal confidence, impacted descendants and cost only if evidenced, counterfactual. Distinguish direct cause, contributor, symptom and unknown. Address:
- Two B12 consumed operations separately; activation/schema mistakes, early MPS telemetry, contained runtime preflight, lost failure diagnostics, safe time-bounded capture/teardown, compatibility vs control failure, and reusable historic positive evidence. No invented exact later preflight exception.
- F12 partial real generated UI evidence vs missing refusal proof; supplemental operator/config and route mismatch, exact source-identity vs candidate-ref request, and intrinsic vs avoidable model dependency. Do not eliminate a necessary behavior just to pass a smoke.
- F23 versus main and other branches; graph of actual first-user prerequisites; accepted components vs verified operational product. Examine missing prerequisites, late defects, stale-context/tool-binding issues, authority gates, duplicated certification and repeated design/implementation loops. Separate useful risk reduction from disproportionate process load. Do not assign blame solely from reports.
- Rank the *true* blockers: technical defect, unavailable evidence/environment, decision/authority, unreasonable proof obligation, or other. Which items would remain necessary under a simpler Owner-approved local pilot? Which can be deferred without overstating acceptance?

### C. Recovery alternatives, no predetermined conclusion

Compare at least:
1. Continue existing VIP-FIN-26 with bounded fixes, reuse verified evidence, keep warranted gates.
2. Simplified product-first qualification: preserve provenance/privacy and justified controls; separate smallest generated runtime capability, diagnosis and operational proof from generalized assurance infrastructure. Verify existing supported execution routes; compare safer proportional variants and actual required changes.
3. Staged limited delivery: demonstrate an honest generated or small admitted-library desktop/headless/MCP slice with explicit limits, then complete parity, utility study, recovery and measured scale. A partial demonstration must not be labeled Discovery v1.
4. Include a different narrow existing alternative only if a real supported source route can be traced; no speculative framework replacement, model switch or provider bypass.

For each: reusable components, guarantees retained, changed/removed proof obligations and justification, permissions, necessary work and real blockers, user value, tradeoffs, residual risk, failure/rollback, effort bands and uncertainty. State what would falsify the recommendation; challenge both excessive assurance and unsafe shortcuts. Clearly distinguish proposed changeable project policy from current binding controls/external/legal obligations. Recommend one route, with rejected alternatives and specific reconsideration triggers.

## 7. Evidence and finding format

Every consequential assertion needs an exact Git ref + file path + line/symbol/test or attributable receipt with its scope. Distinguish review of an existing record from a fresh measurement. For private context, label Owner/controller-reported without disclosing private paths. Where applicable use canonical evidence classes MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE. NOT_OBSERVED is an availability/state marker, not a sixth class.

Use audit claim states VERIFIED_SOURCE, VERIFIED_RECEIPT_SCOPE, REPORTED_ONLY, NOT_OBSERVED, BLOCKED, CONTRADICTED, HYPOTHESIS (not replacement project evidence classes). Include confidence high/medium/low with basis, counterevidence and gaps. Use priorities:
- P0: prevents first usable outcome, or material integrity/privacy/provenance defect.
- P1: material correctness/reliability/full-release blocker.
- P2: meaningful follow-up improvement.
- P3: optional/deferred.
Tie severity and urgency to the affected milestone; a pending human study need not block an honestly labeled limited demonstration.

For each distinct finding: ID; domain (code/architecture/runtime/test/operations/process/authority/docs/research); observed facts vs inference; exact anchors; affected user step; confidence and root-cause status; competing explanations; dependency; minimum remedy or decision; proposed future acceptance check; relative effort small/medium/large/unknown with assumptions; approval needed. Mark duplicates and rejected hypotheses. Report strongest reusable positive evidence. Top 5–10 findings if supported, fewer if not. No forced number of findings, inflated defect count, accumulated overlapping test totals, or unsupported completion percentage.

## 8. Six-Cycle Iterative Refinement of synthesis

Use the six documented axes (WBS §2). Iterate on one evolving result, not six standalone repository scans. For each pass record initial position, evidence/challenge, concrete revision or reason retained, and remaining uncertainty:
1. Product scope: tie blockers to current discovery goal and separate first slice, useful pilot, full v1, archive and parked work.
2. Repository evidence: reconcile main/F23, exact source/test/receipt anchors, inaccessible private evidence and stale claims; verify cited facts and counterevidence.
3. Dependencies: rebuild a minimal DAG, classify real technical/data/resource/authority vs chosen proof-policy edges; inspect B12/F12 coupling, required controls and effects of decoupling.
4. Parallelism: propose only meaningful independent tasks, exclusive ownership/shared contracts/resources and one convergence point; avoid duplicate work, excessive orchestration and repetitive certification.
5. Failure/safety: challenge proposed recovery against identity drift, source mutation, stale/unauthorized data, partial runtime failures, missing evidence, deadlines and actual security/privacy risks. Retain mandatory invariants, explicit stops, rollback, risk/approval and least sufficient safeguards.
6. Execution simulation: paper-walk from safe pause to first witnessed user step and full acceptance; simulate the important failed joins, interrupted work, quota, held human decisions and clean resume. Every future task has observable exit and bounded failure disposition. No real operation.

Independent verifier checks high-impact source claims, contrary evidence, proposed shortcut risks, actual reachability, priority and coverage. Confirm no fabricated evidence or hidden scope/authority expansion. Record disagreement and resolve from evidence or leave it explicitly open. Coordinator performs one focused correction pass rather than repeated ceremonial review loops.

## 9. Reports, verification and durable publication

Write in English under docs/audits/2026-12-18-vip-swarm-recovery/results/. Use one executive index linking the evidence rather than repeating it. Depth belongs in the analysis; prioritize a clear decision and actionable next steps. Produce these seven files (in a partial run, clearly mark unfinished sections and continue from the same checkpoint):

1. PROJECT_REALITY_AUDIT.md — executive decision, one-page plain-language summary, as-built architecture, reviewed refs, strongest reusable evidence, first unmet user step, ranked material findings, key causal chronology, unknowns, limitations and next Owner decision.
2. ARCHITECTURAL_SIMPLIFICATION.md — decision archaeology, required invariants, competing architecture/process alternatives and comparative matrix, keep/retire/defer/replace with rationale, risks, rejected options and reconsideration triggers.
3. ROOT_CAUSE_REGISTER.md — section 7 finding schema, supported causes vs hypotheses, especially B12/F12 incident boundaries and transferability of positive prior evidence. Prioritize by actual user impact.
4. CRITICAL_PATH.md — reconcile all 31 current H3 packets without treating previous historical WBS/Atlas counts as additional scope. Map actual critical dependency classes, accepted/partial/blocked/not observed/parked tasks, parallelizable work, earliest eligible prerequisites and minimal slice vs full v1. Show effect of alternatives, reuse, technical vs decision blockers. No invented calendar estimate.
5. FEATURE_COMPLETENESS_MATRIX.md — requirement, actual reachable route/ref, existing test/generated/actual user evidence separately, status DEMONSTRATED/PARTIAL/BLOCKED/NOT_OBSERVED/PARKED, gap and future acceptance. Include catalog/index/resume/reopen; local and AI-assisted query/ranking; UI settings, library/previews/seek/play, saved state; offline/refusal/uncertainty; independent MCP and parity; utility and measured scale. No misleading percent complete.
6. RECOVERY_AND_COMPLETION_PLAN.md — PROPOSED_NON_EXECUTABLE plan; smallest necessary next decision and bounded milestones. For each future packet: owner, hard predecessors, parallel eligibility, affected paths/interfaces where established, existing evidence to reuse, minimal actual change/decision, targeted acceptance and negative check, allowed future inputs/approvals, stop/rollback, effort band/confidence, deliverable and integrator. Identify which difficult diagnosis might use Boost (one defined problem), which approved milestones suit Teamwork, which are Owner-only decisions. Include all six synthesis refinements and verifier disposition. No automatic continuation or operational release.
7. EVIDENCE_INDEX_AND_COVERAGE.md — evidence anchors and verified refs/trees, lane/model/effort records where observed, paths/receipts inspected, claim origin, gaps/omissions and why, rejected/duplicate hypotheses, any applicable publication checks, remaining limitations and resumable per-lane checkpoints.

### Git publication contract

- Brief is on branch audit/vip-swarm-recovery-20261218-brief; resolve and record its immutable commit and confirm this exact file. Read main and all product/source anchors independently. Create a separate results branch (suggested audit/vip-swarm-recovery-20261218-results) from the brief commit, NOT F23 or any paused checkout. Read F23/history by ref; do not import product patches into the PR.
- Coordinator alone writes results. Workers use board or own isolated scratch for findings; no competing writes. Checkpoint coherent reports early, especially when a quota window nears its limit. Only the mission already in the base and new results docs may appear in the final PR; no product/test/CI/config/AGENTS/old-doc delta.
- Before publication, recheck current main/ref and full intended diff. Ensure only mission/reports, no private media paths/digests/logs, credentials, large artifacts, unrelated commits or changed historical evidence. Apply governing documentation-only publication and scoped secret checks using existing safely applicable tools. If a required check cannot be performed within this grant, report the exact limitation and retain the reports checkpoint instead of bypassing it. Do not run product test/build scripts just to publish Markdown.
- Push normally (fast-forward, no force) and open ONE documentation-only draft PR against main. Include scope, audited exact refs, top findings, pending decisions, coverage limitations and statement "Not accepted or executable; RUL275 pause and operational holds unchanged." Do not merge or modify branch protection; no public destination. If a partial PR already exists, update it rather than create a duplicate. If main advanced and the PR includes unrelated changes, stop and propose a safe docs-only publication method; no reset/force.
- Return the PR URL/number, exact report commit, audited refs, strongest findings and positive evidence, first recommended decision, limitations, and AUDIT_COMPLETE / AUDIT_PARTIAL / AUDIT_BLOCKED. If quota limits you, make the valuable completed subset durable, mark incomplete work explicitly, return a resumable checkpoint. Review and explicit authorization are required before any new engineering, Boost operation or Teamwork execution.

## 10. Commissioning refinement record (brief author, not audit findings)

Brainstorming compared: (A) direct Teamwork on the old plan, which risks repeating the same bottleneck; (B) a single deep Boost on B12, which may miss architectural and procedural contributors; (C) broad independent Swarm now, followed only by evidence-driven focused investigations and an approved revised plan. The Owner selected C and requested this single repository-backed mission. No product design or implementation is approved here.

The brief was refined against the six project axes in WBS §2:
1. Product scope: replaced generic bug hunting with first usable discovery vs full v1/scale; retained parked editing/export.
2. Repository evidence: checked main and the F23 branch/acceptance; named exact refs while separating private reported history from independently accessible evidence.
3. Dependencies: distinguished hard technical and chosen proof-policy edges; split B12 failures and F12 route/proof limitations instead of presupposing root causes.
4. Parallelism: eight distinct responsibilities; rolling capacity, shared evidence index, one independent verifier and report writer rather than duplicate full scans.
5. Failure/safety: preserved pause, source/media/privacy and explicit authority; static-only scope; required adversarial counterevidence and proportionate risk controls.
6. Execution simulation: defined incremental result/checkpoint handoff, reports-only branch and PR checks, bounded verification and an explicit approval boundary before further execution.

The audit team must independently test this framing, perform its own six-cycle synthesis and publish honest evidence. Neither this brief nor the audit PR changes product scope or existing operational holds.
