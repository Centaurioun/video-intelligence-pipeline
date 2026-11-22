# VIP/ANTIGRAVITY-TEAMWORK-MEGA-GOAL/01 — Owner-directed large engineering portfolio

- **Date:** 2026-11-22
- **Status:** PROPOSED_TEAMWORK_GOAL — AWAITING SENTINEL DESIGN AND OWNER PLAN APPROVAL
- **Repository:** https://github.com/Centaurioun/video-intelligence-pipeline
- **Observed GitHub baseline for drafting:** main@47cd504896d43103bd4d5a83e18f2e67c1bcada3 (PR #307 merged). Reverify before launch.
- **Requested platform:** Google Antigravity App, model selection **Orchestrator — Gemini 4 Argon Medium**, followed by **/teamwork**. Let Antigravity choose actual faster executors dynamically; do not assume a particular model ran without observed metadata.
- **Mode:** One large, bounded, resumable software-engineering Goal spanning genuinely useful, dependency-safe milestones; Teamwork must present a detailed plan for Owner review before code execution.
**This file is the durable Goal request, NOT an already-approved implementation plan, feature authorization, Gate acceptance, or proof of runtime behavior.**

## 0. Primary mission — do not lose the real product outcome

Build out the largest justified **local-first, generated/synthetic-only engineering vertical slice** that moves VIP toward its ultimate Owner-confirmed purpose:

A human asks in natural language for Reels about dance, ballet students, rehearsals, performances, etc. VIP finds relevant moments across multiple source video occurrences in an eventual approximately 400-hour performing-arts archive; it then proposes **several genuinely different, source-attributed and editable multi-source Reels rough cuts** with enough contextual head/tail material for the human editor to trim, re-order, crop, combine and approve inside an appropriate NLE. A requested 30-second Reel does not imply an exact-30-second automated output. The Owner retains final editorial, musical, rights and publication decisions.

An *MP4-only proof* or *list of retrieval hits* is not the goal. An editable, traceable rough-cut proposal workflow is. A source-only/synthetic demonstration is valuable as engineering evidence but is **not** proof that real videos, actual NLE import, 400-hour scaling, or human editorial acceptance already work.

**Owner's immediate request:** Complete as much as is defensibly possible without bringing the Owner into routine scoring, without using authentic/protected/archive media, and without asking ChatGPT or Gemini to evaluate images. Optimize real progress, not token consumption, agent counts, dashboards or process theater.

## 1. Source of truth and bootstrap

1. Work from a **Codex-verified clean local workspace** based on freshly fetched origin/main. Before writing any file, verify remote identity, actual commit/tree SHA, clean status, branch/worktree relationships and relevant existing PRs. If Codex has not supplied the safe-local-sync receipt and clean workspace, **STOP WRITE ACTIONS** and request that prerequisite instead of modifying a dirty checkout. Require an independently validated workspace-specific Python virtual environment or explicit equivalent verified interpreter provenance and reproducible supported test launcher; do not silently depend on a dirty canonical checkout's `.venv`. The 2026-11-22 Codex debugging found inherited `GIT_CONFIG_COUNT` with missing key variables breaking Git subprocesses: check the actual Antigravity terminal environment and apply a process-scoped correction only where needed, without altering global Git settings.
2. Read, in order: AGENTS.md; docs/INDEX.md; docs/project/00_PROJECT_CHARTER.md; docs/project/01_CURRENT_STATE_AND_HANDOFF.md; docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md; docs/project/STATE_MAINTENANCE_PROTOCOL.md; PRODUCT.md; docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md; docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md. Check relevant Gate-specific contracts and actual implementation after that.
3. Repository code + governing specifications override historical handoff shorthand. PR #307 is verified merged at the drafting baseline, but the latest SHA and all mutable facts must be rechecked. Other PR states must be queried rather than assumed.
4. Inspect the existing generated multi-source index/query/occurrence mapping, source-native PTS/VFR evidence, real/synthetic separation, ReviewBundle/editorial plan and preview/QC paths, CLI/operator recipes, and existing tests. In particular inspect: src/vip_fvs/, src/gate3/, experiments/persistent_local_index/, tests/, docs/agent-runs/vip-product-delivery-02/, docs/agent-runs/vip-product-coding-gaps-01/ and the frozen retrieval-quality protocol. **Do not rebuild functionality that current tests and code already prove.**
5. Preserve the original 2026-09-07 product report as history, not a governing implementation contract. Current Owner product intent is recorded in PRODUCT.md and ADR-0004.

## 2. Execution authority boundary — HARD

### Before Owner approves Teamwork's produced plan

Permitted: read-only investigation of eligible code/docs, current repo-state checks, design exploration, risk/dependency analysis, milestone/task proposal, objective acceptance criteria and a precise scoped implementation plan for Owner review. The Teamwork scoping interview/plan is the first deliverable. **Do not begin implementation on the authority of this Goal file alone.**

### After the Owner explicitly approves the actual scoped Teamwork plan

The intended *proposed* engineering envelope is code, tests, contracts **only where compatible with approved higher authority**, docs, generated-only fixtures, deterministic local simulations, synthetic-only FFmpeg/ffprobe where the plan grants it, offline diagnostic analyzers, isolated branches/worktrees, source-only verification and reviewable GitHub PRs. This request does not pre-approve individual new governing architecture changes; obtain a new Owner decision before deviating from frozen contracts.

**Owner-authorized ordinary Python dependency management (bounded):** After approval of the actual Teamwork implementation plan, workers may use ordinary network access to obtain necessary legitimate Python packages from trusted package registries such as PyPI, install them **only into their assigned isolated virtual environments**, and record reproducible dependency declarations/constraints and actual package provenance. Prefer existing pins and packages, check integrity/TLS, avoid untrusted indices and system-wide installs, and run package compatibility plus relevant regressions. This permission does **not** authorize model weights/checkpoints, external AI evaluations, cloud inference, protected/private data transmission, arbitrary downloaded scripts, or unrelated network operations. Package installation cannot itself waive any architecture, security or operation approval gate.

Never infer permission for: authentic or protected archive access; arbitrary source video ingestion; model/checkpoint download, new model weights load or authentic inference; consumer ChatGPT/Gemini conversations, browsers, files or remote evaluation; AI-provider/API calls; cloud/provider egress; external search that transmits private project/media data; real-media edit/render/export; production promotion; Gate 0/1/2/3 acceptance/promotion; automatic posting; paid music acquisition; unauthorized repository main merges; destructive Git, branch/worktree retirement, force-push/reset/clean/prune; secret leakage. Existing social-media permissions do not blanket-authorize third-party AI upload.

On a missing required authority, **isolate and mark that item BLOCKED, continue other genuinely independent approved safe work**; do not counterfeit an approval, use substitute real data, relabel synthetic as authentic, or stall all development needlessly.

### Non-negotiable technical invariants

- Source media immutable; source occurrence, revision, locator, stream, digest and derived artifact identities are not interchangeable.
- Preserve the exactly five evidence classes: MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE; NOT_OBSERVED is a state marker, not evidence class.
- Semantic/model/provider times are nonbinding candidate hints. Real cut boundaries require deterministic **source-native integer PTS / rational timebase / selected stream / frame evidence**. Never map VFR seconds to frame indices by nominal FPS multiplication.
- Keep retrieval proposals, technical measurements, AI storyboard/rough-cut proposals, actual human editorial decisions, versioned eligible plans, render/export permits and QC as distinct status and authority domains.
- Synthetic fixtures and fictional human decisions cannot become a real human approval or production-export eligibility. Historical 59 sampled images × 3 intents = 177 human judgments remain pending under their frozen two-independent-reviewer/adjudication protocol. GOLD_ACCEPTED=false.
- Do not modify historical frozen evaluation/runs or the governing Gate-0 experiment in order to make new experiments pass.
- No new architecture or interface can silently override D02/D24/D25 or the four Gate contracts. If prospective interface changes are necessary, draft an explicit design/ADR, seek Owner approval, then make a separate authorized implementation plan.

## 3. Teamwork operating system

Use Antigravity's selected **Orchestrator Gemini 4 Argon Medium** for high-level planning/critical decisions; permit its native executor routing for routine implementation, but report actual observed model identities rather than asserting Neon/Hydrogen/Argon usage by assumption. Invoke **/teamwork** for the large multi-milestone collaborative project. Teamwork's Sentinel should first return its plan/risks/architecture-impact for **Owner approval**. After plan approval, Project Orchestrator may execute all independently READY items within granted scope without repeated Owner prompts for ordinary tests, refactors, bounded fixes and review.

Use Teamwork role separation (as actually supported by the installed version): project orchestration, implementers, Critic, Challenger, Auditor, Success Auditor. Require independent critical review of completed features before proposing integration. Do not force a fixed number of subagents; maximize progress through real independent work rather than filling agent slots.

- One controlled integration path and **one exclusive writer per shared file/interface**. Different milestones can run simultaneously only when dependency contracts and file ownership do not overlap.
- Prefer isolated clean branches/worktrees bound to exact candidate SHAs. Avoid write-capable agents in the shared primary checkout. If native Teamwork dedicated directory conflicts with repository worktree binding, stop and resolve correctly instead of guessing its ownership.
- TDD for all code behavior changes: RED -> GREEN -> REFACTOR, deterministic focused and relevant broader regressions. Unexpected failures trigger systematic debugging before proposing a fix.
- Reviewer feedback is evaluated against code reality; no cosmetic or ungrounded rewrites to satisfy agent theater.
- Fresh exact-SHA review and verification before each integration candidate; compare worktrees and Git trees, not an agent's success message alone.
- Persist Git-backed progress receipts, SHA-pinned candidate/contract fingerprints, explicit owner and lease, tests/results, blocked tasks and next READY frontier. Preserve worktrees/branches. Avoid irreversible cleanup.
- Schedule independent READY BUILD, VERIFY and REPAIR tasks in a rolling frontier; bounded debugging and re-review rather than endless loops. Use current repository resource lease policy; do not invent concurrency limits or operations.
- PRs may be created after the approved plan explicitly grants that Git workflow. **No automatic merge to protected main.** No agent may call code implemented merely because it exists in an unmerged branch.

## 4. Milestone portfolio — ambitious upper bound, NOT a serial checklist

Teamwork must start with an **exact current-code coverage matrix**: REUSE_VERIFIED, EXTEND_WITH_EVIDENCE, NEW_CONTRACT_REQUIRES_OWNER_APPROVAL, EXTERNAL_BLOCKED, or NOT_OBSERVED for each outcome below. Delete redundant tasks; split incompatible new designs into separate approval dependencies; do not invent features merely to make this Goal large.

### M0 — Existing-code discovery and dependency-safe mega-plan

Produce a verified repository tree/branch/PR state, capability map and concrete failing/absent tests for every genuine gap. Identify which components already work on generated fixtures, which are plans only, which are blocked by actual evidence or Owner authority. Design a finite multi-milestone DAG with file/contract ownership, tests, concurrency, dependencies, stop conditions and clear total completion criteria. Explicitly reconcile frozen Gate 0/3 boundaries before proposing new product-facing interfaces.

**Acceptance:** No unsupported completion claim; each implementation task names exact files/interfaces/tests, target behavior and authorization; Owner sees one coherent plan and can approve/revise it before code writes.

### M1 — Multi-source search usability and candidate quality plumbing

Build on existing generated-fixture multi-source index/query implementations. Where code inspection demonstrates a gap, add deterministic local interfaces for cross-source candidates, provenance, source occurrence diversity, ranking transparency, duplicate/near-duplicate handling in *presentation only* (never source deletion), query formulation comparison and coverage limitations. Keep fake embeddings explicitly labeled synthetic; do not claim semantic quality from fake vectors. Do not bolt in unsupported lexical/semantic fusion, model downloads or global indexing just because they seem attractive.

**Acceptance:** A generated multi-source corpus and several queries yield attributable, reproducible, order-stable candidate lists with configurable diversity handling, explicit nonbinding candidate time/status and no cross-source misattribution; regression tests include same-content different occurrences, missing/unranked source, no-positive, empty query, tie breaks and corrupt index.

### M2 — Source-native temporal refinement and editable-context handles

Reuse existing Gate-3 measurement and typed interval interfaces. For generated VFR/CFR fixtures only, ensure nonbinding candidate points/interval hints cannot accidentally become cut boundaries, and deterministic refinement produces measured exact-source intervals with optional editorial head/tail context constrained to actual source evidence, stream, revision and timebase. Handle duplicate PTS, terminal duration uncertainty, missing stream evidence, out-of-bounds handles, timebase mismatch and incompatible revisions with fail-closed outcomes.

**Acceptance:** Golden synthetic timing/PTS cases and refusal tests prove source native mapping; no seconds-times-nominal-FPS shortcuts. Context handles are measurements or explicitly non-executable suggestions; no fake frame accuracy.

### M3 — Human-editable multi-variant rough-cut proposal engine (product critical path)

Design and, only when authorized by an approved new/compatible interface plan, implement a **nonbinding** proposal engine that assembles from verified eligible candidates in **different source occurrences**. Support target durations such as 30/45/60 seconds without treating target duration as a hard cut-to-fit mandate. Deliberately preserve editorial handles, attribution and predictable candidate selection. Produce **5 genuinely distinct draft variants when fixture diversity permits** (and support 10 in capacity tests); each variant must differ materially in selected clips/order/structure/pace, not merely an ID or randomized label. If insufficient sources exist, return an honest constrained/refusal state, not five copies.

Proposals must be individually versioned, reproducible under pinned seed/input/contracts and traceable to the exact source revision, stream and PTS evidence. They are **NOT** genuine human decisions; existing human-approved final-plan requirements remain intact. Do not publish an automatic edit or fake final authorization.

**Acceptance:** Synthetic full multi-source input -> at least five edit-proposal manifests with detectable diversity, configurable target duration/handles, deterministic replay, clear source attribution, and explicit absence of human/export authority. Test competing clips, one-source-only, unavailable source, duplicate variants, missing evidence and invalidated contracts.

### M4 — Interchange/editable timeline foundation (not an NLE compatibility claim)

Research current local repository interchange code and available installed libraries offline. Prefer a documented, versioned, provider-neutral timeline/interchange representation with separate clip placements and original-source references. A *synthetic-only* OpenTimelineIO (OTIO) adapter or equivalent may be proposed when dependencies/specs are available and independently tested, but do not claim that Premiere or any specific NLE will import it without actual authorized import evidence. No real video render/export or UI wizard is mandated.

**Acceptance:** Generated synthetic multi-source edit proposals round-trip through a clearly defined editable placement representation with reliable original-source references, media time domains, handles, ordering and versioning; corrupt/missing/interchange mismatch fails closed. Any interchange format has a documented independent test and explicit external editor import status NOT_OBSERVED.

### M5 — Offline 5+5 AI relevance-review infrastructure (NO AI calls)

Implement only the deterministic **local scaffolding** for the Owner-approved *future* 5 ChatGPT + 5 Gemini evaluation target: versioned manifest, blind prompt/rubric templates, neutral candidate/intent identifiers, per-session package validation, model-family labels, structured import of externally supplied responses, coverage/integrity/refusal checks, within-family stability, cross-family disagreement and disagreement/uncertainty triage. Include a deterministic random audit of high-consensus cases and queue controls to minimize human effort. Use **simulated response records and generated images only**; do not contact either service, launch browser sessions, read protected thumbnails or download models.

High consensus => AI_CONSENSUS_PROVISIONAL, **never HUMAN_GOLD_ACCEPTED**. 10 AI outputs are dependent repeated judgments, not 10 independent human truths or a calibrated correctness probability. Do not revise the frozen 177-label historical protocol; create a new prospective protocol artifact if/when approved.

**Acceptance:** Import of 10 generated/simulated review files yields complete, family-wise diagnostics and a deterministic review queue; tests cover 10/10 confidently wrong synthetic labels, families with opposed consensus, within-family instability, missing/invalid responses, partial coverage and random high-consensus audit inclusion. No external calls or real-image access.

### M6 — Cohesive generated-only operator journey and resilient restart

Provide the smallest credible local CLI/orchestration entry points and durable artifacts linking **generated multi-source inventory/index/query -> candidate selection -> measurable source-native ranges -> multiple nonbinding edit variants -> inspectable interchange draft and QC diagnostic records**. Reuse existing product interfaces rather than creating another unrelated application. Preserve read-only local operation where possible and explicit synthetic-only receipts. Enable restart/replay from a pinned milestone; avoid requiring a large service, hosted vector database or UI unless demonstrated necessary.

**Acceptance:** A fresh clean local session with documented dependencies can run the exact generated-only end-to-end acceptance recipe and reproduce artifact identities, five distinct edit proposals (where fixture supports them), editable placement representation and explicit synthetic/nonproduction status. Forced interruptions, repeat execution, wrong-source references and corrupt artifacts produce bounded recoverable or explicit refused outcomes.

### M7 — Safety, reliability, evidence, and code health justified by measured gaps

Target contract-compatibility, output path containment, stable type/schema versioning, private/public artifact separation, explicit missingness/error states, source immutability and adjacent known defect regressions. Include code-health corrections **only where directly relevant to this portfolio** and tested; never let a generalized refactoring or speculative 400-hour-scale rewrite consume the critical path. No fake benchmark or performance number.

**Acceptance:** Focused failures have reproducible before/after tests, broader test suite regressions, exact SHA review evidence and status records. Critical/refusal paths are fail-closed, and existing historical traces/versions read back unchanged.

### M8 — Six-cycle adversarial refinement, integrated certification and handoff

Six portfolio-level cycles, NOT six meaningless passes per tiny function:
1. USER VALUE: Does this materially reduce future manual moment search/rough-cut effort?
2. REALITY CHECK: Does it reuse verified existing code, without duplicated implementation?
3. TEMPORAL/AUTHORITY: Are PTS/frame provenance, candidate/proposal/human boundaries and immutable source intact?
4. PARALLELISM: Are file/contract owners exclusive, shared bases current and worktrees safe?
5. INDEPENDENT VERIFICATION: Can a fresh reviewer reproduce the actual generated-only acceptance evidence?
6. RECOVERY AND SCOPE: Can interrupted sessions continue from ledger without deleting history or making unsupported readiness claims?

For every meaningful failed cycle: record exact evidence, apply bounded systematic repair, rerun tests, and preserve failure history rather than silently overwrite it. Produce independent whole-portfolio adversarial review and Success Auditor verdict. No fake green status.

**Acceptance:** All in-scope authorized, dependency-ready deliverables are integrated into reviewed candidate PRs (not automatically main); clear list of PASS / PARTIAL / BLOCKED / NOT_OBSERVED, known limitations, test/CI results, per-feature commits, base SHA, remaining scope and recommended next bounded real-media/NLE/human acceptance step.

## 5. Required synthetic acceptance scenarios (predeclared)

A. Three or more generated source-video occurrences, including two distinct occurrences of identical bytes; source attribution never collapses them.

B. A query finds multiple eligible source occurrences. Five nonbinding Reels variants differ in substantive ordered placements, not just names. If the source pool cannot support this, return insufficiency without fabricating variants.

C. A retrieval result provides only a semantic approximate time. Exact-edit interval or export-eligibility is explicitly refused until source-native evidence exists.

D. Generated VFR fixture has nonuniform timing and duplicate/missing PTS edge cases. No nominal FPS conversion; correct measured intervals or typed refusal.

E. Context handles exceed source start/end, conflict with stream/revision or are unmeasured. The system clips only with proven boundaries or refuses transparently.

F. All generated review records agree on an intentionally incorrect label: AI_CONSENSUS_PROVISIONAL, not ground truth; a reproducible random consensus audit still samples eligible cases.

G. ChatGPT 5/5 and Gemini 5/5 disagree, or a model family splits 3/2: diagnostic labels separate those cases and the human-review queue includes them.

H. NLE edit representation round trips source identity, order, timing and handles on generated material. Actual Adobe/Premiere import remains NOT_OBSERVED.

I. Fresh-process/restart/replay works after interruption with idempotent or clearly versioned derived artifacts and SHA-bound status. No source overwrite and no automatic worktree cleanup.

J. Tests and CI may prove synthetic code behavior only. Final report explicitly distinguishes synthetic PASS from authentic retrieval/editorial/NLE usability.

## 6. Plan presentation requirement BEFORE implementing

Sentinel/Orchestrator must return one substantive plan the Owner can approve or revise, containing:

- Exact remote main SHA, local sync receipt and clean workspace; existing-code REUSE/EXTEND/BLOCKED map.
- A prioritized milestone DAG, with M3 editable Reels proposals on the critical path; genuinely independent tasks may overlap.
- Per-task exact files/interfaces/contracts, test commands, mock/generated fixtures, reviewer ownership, resource leases, and dependency/contract fingerprints.
- Contracts that require an **Owner design amendment** rather than silent changes. Keep those tasks out of the initial write-authorized wave.
- Expected final user-visible, generated-only demo and precise proof of multi-source edit proposal round trip.
- CI and independent review acceptance gates; realistic limits and fallback if an optional dependency is unavailable.
- Explicit separate **NO** lines for real-media, model/provider/cloud, human-label completion, automatic real export, Gate promotion, protected-main merge and destructive cleanup.
- A short list of **only truly Owner-controlled decisions**, not routine coding questions.

Do not reduce this to an open-ended "implement everything remaining." Prefer the largest **finite, testable** engineering portfolio consistent with the constraints. No guaranteed number of hours or subagents.

## 7. Durable Git/Teamwork progress protocol

For the planned execution, each milestone tracks: goal identifier; assigned area/writer; worktree/branch; exact base/head SHA and tree; inputs and contract fingerprints; generated-only or source-only evidence; RED/GREEN/REFACTOR/test log references; independent review and challenge; integration candidate SHA and PR; blocked decisions; next READY frontier.

At interruption, write an independently readable local/branch ledger and one compact RESUME packet identifying **which work was verified, which is only reported, what is still READY, what is blocked**, and the exact safe next action. A new session reads Git + receipts rather than repeating discovery or trusting its predecessor's self-report.

Do not auto-delete any historical, unknown or dirty worktree; no hard reset, git clean, force push, reflog expiry, branch retirement, prune or irreversible repair. Never create duplicate tasks just to keep Teamwork agents busy.

## 8. Definition of done and expected deliverable

The approved, in-scope software Goal is complete ONLY when:

1. Clean code branches/PRs contain all approved reachable milestone outputs, with exact verified SHAs and nonconflicting file ownership.
2. A real test command on **the exact candidate source** independently demonstrates generated-only, multi-source query -> measured intervals -> multiple materially distinct, edit-proposal placements -> an inspectable editable interchange representation, or the report states explicitly why this remains PARTIAL/BLOCKED.
3. Simulated 5+5 family-aware scoring/audit diagnostics operate **offline** and never impersonate human-gold decisions.
4. All required applicable focused/broad tests, type/schema/refusal, security and independent review checks are reported honestly with actual outputs; no silent failures/skips.
5. The Owner receives concise deliverables: what actually works; what is synthetic; what remains NOT_OBSERVED; all PR URLs/SHAs; restart guide; separately approvable next real-video/editor/manual validation steps.
6. No claim of a complete 400-hour archive, authentic retrieval quality, genuine editor import, real social-media-ready footage, user acceptance, Gate promotion or production readiness is made without corresponding future evidence.

**If something essential is blocked by the Owner, missing local capability or a governing contract, STOP ONLY that lane, record why, and keep eligible work progressing. The purpose is to move the engineering frontier as far as the authorized evidence permits.**

## 9. Launch instructions for the Owner

1. First: have Codex independently synchronize or prepare a clean local workspace and produce its evidence-backed local Git synchronization receipt; do not discard dirty worktrees.
2. Verify that this Goal file is present at the declared path on the **current local commit** (after its documentation PR is approved and merged, or by separately verified read-only access to its unmerged exact branch). Do not assume a GitHub PR file is already in local main.
3. In Google Antigravity, choose **Orchestrator Gemini 4 Argon Medium**. Invoke **/teamwork** with the short launch instruction referring to this exact file.
4. Require Teamwork to inspect the code, propose its sizeable milestone plan, present scope/risks/acceptance, and **wait for Owner plan approval**. Do not start actual code implementation before that approval.
5. After approval, let Teamwork continue independently through all authorized READY engineering work, with Git-backed checkpoints and controlled PRs. Human/real-media/AI-provider operations remain future separate authorizations.
