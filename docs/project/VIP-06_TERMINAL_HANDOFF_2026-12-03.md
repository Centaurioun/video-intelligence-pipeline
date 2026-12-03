# VIP-06 Terminal Handoff — 2026-12-03

**Purpose:** Durable continuity for an independent Controller after VIP-06 terminal closure.
**Assignment:** VIP-HANDOFF-01; documentation-only.
**Disposition:** VIP-06 `CLOSED — ACCEPTED_WITH_EXPLICIT_LIMITATIONS` under VIP-06-ADR-019.
**VIP-07:** `NOT_ACTIVATED`; this document does not select its architecture, scope, or implementation.

## 1. Evidence language

This handoff separates evidence by how it was obtained:

- **Repository-verified:** read back from Git refs, commit/tree relationships, or repository files during this documentation task.
- **Architect-verified:** explicitly accepted by the Principal Architect in the recorded terminal disposition.
- **Controller-reported:** preserved in lane receipts and execution evidence but not independently re-performed for this handoff.
- **Inference:** a bounded interpretation of identified evidence, labeled as such.
- **NOT_OBSERVED / NOT_ESTABLISHED:** no qualifying observation or proof exists. These terms are not passes.

The task-local execution receipts remain controller evidence; they are not copied into this repository and are not upgraded by this handoff. No raw host logs, protected media, collection contents, credentials, private filesystem paths, model weights, or generated media are included.

## 2. Product continuity and direction

VIP-01 through VIP-06 delivered and qualified bounded parts of a local-first video discovery system. The exact archival terminal packets for VIP-01 through VIP-03 were not present in the controller’s VIP-05/VIP-06 evidence set; their detailed per-milestone acceptance should be reconciled from the source records before being treated as independently verified. The accepted VIP-04/05/06 record establishes the following continuity:

| Milestone | Durable continuity statement | Evidence boundary |
|---|---|---|
| VIP-01–03 | Earlier product and retrieval foundations are carried forward in the shared codebase, contracts, tests, and historical records. | Per-milestone terminal identities and detailed acceptance matrices were not available in the handoff packet; do not infer missing acceptance from later functionality. |
| VIP-04 | Added a bounded read-only MCP stdio discovery surface using existing trusted discovery handlers and synthetic tests. Final signed/published successor: `89db83a242163bf35ebccde3c79befae48a6977f`. Exact-head hosted synthetic qualification passed after the authorized workflow prerequisite correction. | Controller receipt records local protocol tests, dependency lock, workflow qualification and Architect terminal review. |
| VIP-05 | Delivered visual library/discovery, source attribution, cached preview and durable source-attributed collection behavior. Signed/published successor: `f20e27108572e188321078affb4ff507e66348fa`, parent `89db83a…`; the VIP-05 receipt records the 16-path cumulative candidate and hosted successor qualification. Architect later closed VIP-05. | Carried AC crosswalk is in §8. Playback-active/native timing, configured non-empty desktop recovery, exhaustive keyboard traversal, and integrated native journey remained partial. |
| VIP-06 | Integrated acceptance across desktop, CLI and standalone MCP was assessed at the accepted immutable successor below. Architect closed it with explicit limitations, not full native operator acceptance. | Q06 matrix in §7; candidate and CI qualification in §§3–4. |

Current Owner-approved direction is **AI-first, local-first video and moment discovery** for large performing-arts archives. A shared core serves a dedicated visual desktop and independently runnable MCP service; direct local search remains available without AI. Prioritize useful retrieval, reusable multi-scale representations, incremental indexing and independently cached visual previews, followed by source-native evidence, human inspection and original playback. Automated clipping, montage, rough-cut/Reels creation, edit plans, NLE handoff, rendering, export and output QC remain deferred. The ~400-hour archive is a target, not verified coverage. These directions are summarized in the canonical [Project Charter](00_PROJECT_CHARTER.md) and [2026-12-01 design](../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md); they do not authorize implementation, protected media, model/provider use, production or Gate promotion.

## 3. Accepted candidate and publication state

The immutable VIP-06 accepted candidate is:

- Repository: `Centaurioun/video-intelligence-pipeline`
- Branch: `codex/vip-phase2-continuous-implementation`
- Commit: `8fcae9665f34b6952899a730fd8c4567516f1f2a`
- Tree: `87e5c9b3654ff61d2e4f3d91c9e02e335b36aa23`
- Sole parent: `f20e27108572e188321078affb4ff507e66348fa`
- PR #331: `OPEN / DRAFT / UNMERGED`
- Canonical `main`: `e7377e4219b55f99062c4441858505b6df89ecaa`

**Repository-verified during this task:** fresh remote readback resolved `origin/main` to `e7377e4219b55f99062c4441858505b6df89ecaa` and the integration branch to `8fcae9665f34b6952899a730fd8c4567516f1f2a`. The accepted candidate’s tree and parent identity match its terminal receipt. PR state was not freshly queried through GitHub for this documentation task; the OPEN/DRAFT/UNMERGED state is the latest controller/Architect terminal record and must be independently refreshed by the next reconciler.

VIP-05’s last accepted remote checkpoint was `f20e27108572e188321078affb4ff507e66348fa` (tree `dd69a95c18091465c6744f0816851bc6c0495d72`), parent of the VIP-06 candidate. Do not rewrite either accepted identity or move either branch as part of handoff reconciliation.

## 4. Hosted qualification and candidate identity

The accepted term is `ACCEPTED_SOURCE_HEAD_EQUIVALENT_HOSTED_QUALIFICATION`.

- Workflow metadata identified candidate `8fcae9665f34b6952899a730fd8c4567516f1f2a`.
- The actual GitHub Actions checkout was synthetic PR merge commit `ca0e606e79517bf6d2604e4aa438aff7e136b4df`, with parents canonical `main` (`e7377e4219b55f99062c4441858505b6df89ecaa`) and the candidate.
- ADR-011’s recursive tree review established source-head equivalence for qualification; documentation-only differences existed. Therefore this was **not literal execution on the candidate commit**.
- Five applicable workflows / ten Python jobs were accepted: 6,308 test executions passed, zero failed, 146 skipped. Totals include both Python versions and overlapping suites; they are not unique test counts.
- Canonical-history workflow was skipped by its condition. CodeScene was excluded and not assessed.

The hosted counts and checkout identity are controller evidence accepted by the Architect; the Architect independently reviewed the workflow/tree evidence at VIP-06-ADR-011 and corrected the literal-exact-head wording at ADR-019. No hosted jobs were rerun for this handoff.

## 5. Native build and packaging

Three Owner-executed build attempts are preserved; they are separate outcomes:

1. First attempt stopped before compilation because the script checked an absent compiler path. No compiler invocation or app bundle.
2. Second attempt used Swift 6.3.3 with Xcode 27.2 SDK; compilation failed on unsupported `-target-arch-variant` arguments and cascading framework symbol errors. No accepted artifact.
3. The ADR-015-authorized third attempt used Xcode 27.2, Swift 6.4.2 and SDK 27.2. The six package input hashes passed; SwiftPM compilation/linking exited 0 and emitted the executable. The wrapper’s artifact search failed because it searched lowercase `release` while output was `Release`; the Owner’s visible output reported `EXECUTABLE_COUNT_MISMATCH`. These wrapper results do not negate the separately verified compiler output.

**Controller-reported and accepted at ADR-016:** executable is arm64 Mach-O, SHA-256 `09e8252cee0d212fae32b193644caf767d97011da88b9223459e5a8f5dcd6591`; the isolated app package retained the same binary hash and the exact-base Info.plist identity. Compilation/linking and isolated packaging are accepted as build artifacts only. They do not establish a safe operator launch, playback, accessibility, collection journey, or integrated native acceptance. No rebuild is authorized by this handoff.

## 6. Open isolation incident

`VIP06-PROBLEM-W06-A-001 — Native launch isolation and operator attachment` remains **OPEN**; remediation was deferred by ADR-018 and VIP-06 closed under ADR-019 with this limitation retained.

- **Observed, controller-reported:** the task app and its bridge were launched through Launch Services without the lane environment; eager bridge initialization accessed the host’s default collection database.
- **Not observed:** whether any persistent database modification occurred. No collection rows or contents were inspected.
- **Not established:** cause of a host preference timestamp; reliable process-bound CUA attach and launch isolation.
- **Not observed:** other host filesystem effects.
- Task-owned processes were reported absent after containment. Unrelated pre-existing app/bridge processes were intentionally left alone.
- No further launch, environment investigation, database inspection, cleanup, or remediation is authorized by this handoff. Future native work requiring trusted state needs a separate authorization and a proven startup-bound isolation/attachment path.

Do not expose private host paths or database locations in public documentation. Preserve the original incident record and all artifacts in the task packet without inspecting sensitive contents.

## 7. VIP-06 qualification matrix

The accepted, unweighted distribution is **1 PASS / 4 PARTIAL / 3 BLOCKED**; it is not a readiness percentage.

| ID | Final disposition | Evidence and limit |
|---|---|---|
| Q06-01 Active native playback | `BLOCKED / NOT_OBSERVED` | No safe attributable native operator session or active moving playback. |
| Q06-02 Native temporal navigation | `BLOCKED / NOT_OBSERVED` | No measured play/seek boundaries; no player-relative to source-PTS mapping claim. |
| Q06-03 Recovery | `PARTIAL` | Synthetic service interruption/resume passed with one completed and one pending operation; native desktop dispatch was not observed. |
| Q06-04 Keyboard accessibility | `BLOCKED / NOT_OBSERVED` | No complete native keyboard-only traversal. |
| Q06-05 Live MCP epoch invalidation | `PASS` (controller-reported) | Same live stdio process crossed activation epoch 1→2; old reference was refused and fresh search/detail succeeded. |
| Q06-06 Cross-surface parity | `PARTIAL` | Bounded CLI/MCP comparisons exist, but opaque occurrence/revision references are not safely mapped; no three-surface native comparison. |
| Q06-07 Collection/source lifecycle | `PARTIAL` | Service-level persistence, disconnect, changed revision and restoration passed; native UI/restart journey was not observed. |
| Q06-08 Fail-closed behavior | `PARTIAL` | Synthetic changed-byte and stale-evidence refusal checks passed. A strict xfail for duration/tail inconsistency remains; native behavior and terminal extent are not established. |

Service, protocol, build, and packaging results do not upgrade missing native predicates. Temporal evidence in fixtures is source-native synthetic evidence; preview-request times and nominal FPS do not prove displayed frame identity or source PTS.

## 8. VIP-05 AC-01–AC-15 carry-forward

This is the accepted VIP-05 crosswalk as carried into VIP-06. VIP-06 did not reopen accepted VIP-05 work, and absence of a new journey is not a retroactive failure.

| ID | VIP-05 criterion | Accepted VIP-05 disposition / retained limit |
|---|---|---|
| AC-01 | Existing search and similarity | `PASS` regression evidence. |
| AC-02 | Browse library without semantic search | `PASS`. |
| AC-03 | Correct source attribution and cached previews | `PASS` automated; cached preview GUI observed. Requested preview offsets are not source-native PTS. |
| AC-04 | Original-source playback and native timing | `PARTIAL`; player opened and duration shown, but active playback/native timing not observed. |
| AC-05 | Save source-attributed moment | `PASS`. |
| AC-06 | Collection persistence across restart | `PASS` in automated and GUI journey. |
| AC-07 | Missing/changed/stale source without silent rebinding | `PASS`. |
| AC-08 | Remove collection membership without source mutation | `PASS`. |
| AC-09 | Accurate inventory, representation and activation state | `PASS` for prior read-only native journey; mutation authorization remained fail-closed. |
| AC-10 | Synthetic incremental/recovery operations | Backend service `QUALIFIED`; desktop integration `PARTIALLY_QUALIFIED`; non-empty native desktop mutation `NOT_OBSERVED`. |
| AC-11 | Honest unavailable-source and missing-cache states | `PASS`. |
| AC-12 | Keyboard navigation and equivalent preview interaction | `PARTIAL`; short traversal sampled, full traversal not certified. |
| AC-13 | Native build and representative operator journeys | `PARTIAL`; build/tests and selected synthetic journeys, but playback-active and configured recovery unobserved. |
| AC-14 | CLI/bridge/MCP/frozen-contract preservation | `PASS` for affected local regression/frozen aggregate; hosted exact source-head-associated qualification completed later under VIP-05 ADRs. |
| AC-15 | Independent review and publication preparation | Focused review pass and publication completed; terminal admission/closure later accepted by Architect. |

## 9. ADR-003 through ADR-019 decision register

The register records the consequence that survives terminal closure. Some early ADR message bodies were not included in the durable packet available to this handoff; those entries are explicitly marked so the Architect can reconcile them from the conversation before relying on their exact wording.

| Decision | Recorded consequence |
|---|---|
| VIP-06-ADR-003 | Accepted the integrated qualification packet with binding crosswalk corrections and lane isolation controls. Synthetic `reviewer_identity=synthetic-fixture` was allowed only as a non-human placeholder in `SYNTHETIC_ONLY`; authenticity remained `NOT_ESTABLISHED`. No trust extension to real users or production. |
| VIP-06-ADR-004 | Continued bounded independent qualification; preserved the strict sandbox. Prohibited repeating failed build routes. Recorded same-fixture CLI/MCP comparison and build environment blocker; no source change from this decision. |
| VIP-06-ADR-005 | **Exact ruling text not present in the retained local packet.** Its operative successor state is represented by ADR-006 and later accepted candidate; recover the original message before asserting any additional grant. |
| VIP-06-ADR-006 | Bounded W06-F diagnosis/remediation path emerged; initial attribution-only explanation was tested and rejected. The evidence showed fail-closed profile mismatch, not general MCP failure. |
| VIP-06-ADR-007 | **Exact ruling text not present in the retained local packet.** No independent additional grant is inferred here. Reconcile from Architect conversation before relying on it. |
| VIP-06-ADR-008 | Authorized exactly two MCP source paths for startup-local synthetic model-profile selection using existing validation; kept fake embedder mandatory and request runtime overrides forbidden. |
| VIP-06-ADR-009 | Authorized a single Owner-run native build procedure after the blocked strict-sandbox route; did not authorize relaunch or imply integrated acceptance. |
| VIP-06-ADR-010 | Updated publication/hosted qualification state for the accepted MCP remediation; source write remained bounded; native qualification continued separately. |
| VIP-06-ADR-011 | Accepted and independently verified published candidate `8fcae966…` and hosted qualification; closed W06-B only for tested synthetic startup-profile binding and ended ADR-008 source-write authority. |
| VIP-06-ADR-012 | Corrected one build-script compiler-path preflight after the first attempt; exact one-line change only. Replacement was not run until authorized. |
| VIP-06-ADR-013 | Authorized one replacement build attempt using the corrected preflight; Swift 6.3.3/SDK mismatch failed. No product source correction. |
| VIP-06-ADR-014 | Accepted toolchain compatibility diagnosis and proposed a bounded replacement using Xcode-bundled Swift; no build run or source edit by this ruling alone. |
| VIP-06-ADR-015 | Authorized one Owner-executed Xcode 27.2 / Swift 6.4.2 build; explicitly accepted expected temporary Xcode cache writes only, not sandbox modification or broader host writes. |
| VIP-06-ADR-016 | Accepted compiler/link success and isolated app packaging as separate artifact facts; wrapper discovery failure did not invalidate the independently verified executable. Authorized native qualification, but no operator predicate was thereby passed. |
| VIP-06-ADR-017 | Reconciled the mistaken Launch Services app/bridge run: database access occurred, persistent write was `NOT_OBSERVED`, preference cause `NOT_ESTABLISHED`; no safe PID-bound attach was established. |
| VIP-06-ADR-018 | Final integrated disposition moved to Architect adjudication with explicit limits; prohibited further launch/environment remediation and deferred the open isolation incident. |
| VIP-06-ADR-019 | Closed VIP-06 `ACCEPTED_WITH_EXPLICIT_LIMITATIONS`; corrected hosted terminology to source-head-equivalent merge-checkout qualification; retained Q06 limitations, open incident, PR #331 state and VIP-07 `NOT_ACTIVATED`. All VIP-06 execution grants terminated. |

**Contradictions/source gap:** The early decision sequence has exact text only for ADR-003/004 and later 008 onward in the available evidence. ADR-005 and ADR-007 are not reconstructed. ADR-006’s concise entry is inferred from downstream causal records; Architect should confirm exact wording. The earlier integrated review contained “exact candidate head” phrasing; ADR-019 is controlling and supersedes it. Do not reinstate literal-exact-head CI language.

## 10. Worktree and artifact preservation

- Preserve accepted candidate `8fcae966…`, VIP-05 parent `f20e271…`, their refs, PR #331, canonical main, all lane worktrees and all task-local evidence.
- Do not reset, clean, prune, delete or repurpose the existing VIP worktrees. Do not delete generated build products, failed attempts, package caches, scripts, lane receipts, fixture manifests or recovery journals. The prior Controller recorded the W06-A/W06-D pre-existing `.trail/.gitignore` as unrelated preserved state.
- The active worktrees reported at closure were W06-A and W06-D on base `f20e271…`, W06-C on the same base, and W06-B/W06-F on candidate `8fcae966…`; no source changes were made in those qualification lanes. Recheck before use; this is controller-reported historical state, not a fresh local-host inventory.
- Synthetic fixtures and task-local derived indexes remain in the restricted execution evidence area. Do not publish media or media-derived artifacts/hashes/manifests, collections, local paths, or raw logs.

## 11. Authorization boundary after closure

VIP-06 execution authority ended at ADR-019. This documentation-only assignment authorizes only this sanitized handoff and its dedicated documentation branch. It does not reopen product source changes, MCP remediation, native build or launch, data inspection, process management, environment work, dependency acquisition, hosted workflows, PR edits, merge, canonical-main mutation, Gate promotion, production deployment, real/protected media, model downloads/inference/training, provider calls, or CodeScene.

VIP-07 remains inactive. The Architect has not yet authorized VIP-07 Brainstorming, an implementation plan, or execution. Do not infer any such authorization from the product direction, this handoff, or the future questions below.

## 12. Fresh Controller bootstrap

A new Controller should:

1. Read `AGENTS.md`, `docs/INDEX.md`, `docs/project/00_PROJECT_CHARTER.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`, and `docs/project/STATE_MAINTENANCE_PROTOCOL.md` in that order.
2. Read this terminal handoff and refresh all mutable GitHub facts (canonical `main`, integration candidate, PR #331 and checkouts) before acting.
3. Treat VIP-06 as closed, all its execution grants as terminated, and this document as continuity evidence rather than a new execution authorization.
4. Preserve the open W06-A incident and the explicit evidence limits. Do not inspect protected/local collection content or repeat the prior native launch attempt.
5. Wait for independent Architect reconciliation of this handoff and a distinct authorization before any VIP-07 activity.

The protocol assigns global `01_CURRENT_STATE_AND_HANDOFF.md` reconciliation to an independent agent. This execution handoff does not modify that global file and makes no self-attested canonical-state update.

## 13. Decisions for a future VIP-07 Brainstorming session

These are open questions, not recommendations or architectural decisions:

- Which user workflow and outcome should VIP-07 target, given the current AI-first discovery direction and the separate EmbeddingGemma 2 research spike?
- Which prior acceptance gaps materially block that target, and which can remain bounded without reopening VIP-06?
- What source, evidence, privacy, rights, compute, model/provider and human-review constraints apply to a proposed trial?
- Which supported desktop, CLI and MCP surfaces must be treated as one acceptance contract, and what identity fields are required for comparable evidence?
- Is native launch/attachment isolation required for the chosen work, and what independent control would prove safe isolation before use?
- What measurable acceptance criteria distinguish a small useful experiment from archive-scale claims?
- Which work is research-only, which needs design approval, and what separate execution grants would be required?

No answers are selected here. The next session should use the approved brainstorming/refinement process and return architectural choices for Architect/Owner review.

## 14. Relevant repository references

- [Project Charter](00_PROJECT_CHARTER.md)
- [Current State and Handoff](01_CURRENT_STATE_AND_HANDOFF.md) — intentionally not edited by this Controller
- [Orchestration Design and Next Plan](02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md) — historical/global summary; independently refresh after reconciliation
- [State Maintenance Protocol](STATE_MAINTENANCE_PROTOCOL.md)
- [VIP AI-first MCP retrieval design](../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md)
- [VIP-05/06 integration candidate](https://github.com/Centaurioun/video-intelligence-pipeline/tree/codex/vip-phase2-continuous-implementation)
- [PR #331](https://github.com/Centaurioun/video-intelligence-pipeline/pull/331)
- [Canonical main](https://github.com/Centaurioun/video-intelligence-pipeline/tree/main)

Task-local receipts are preserved outside this repository. The terminal review digest is `49bebc3f45ddf2550ae19be519c8c48383358c90d3f26441d185144c4090470d`; evidence-ledger digest is `b1229bfeea6deb3f163732635a82bd4c3a7ac965142588e204efcec7efaeaab7`; closure-receipt digest is `af1c633263ee83dc2ab41c0ad729a0f27da1c7315d837edac4b21e93b77b92cf`. These are provenance identifiers reported by the controller, not artifacts published with this handoff.

## 15. Proportionate six-cycle refinement record

1. **Scope:** kept this assignment documentation-only and excluded the global state file.
2. **Source inventory:** read repository governance, state protocol, charter, current handoff, orchestration summary and terminal packet receipts.
3. **Evidence separation:** classified Git/ref observations separately from Architect decisions and controller runtime reports.
4. **Completeness:** added milestone continuity, candidate/CI identity, build/package, incident, Q06 and AC matrices, grants, artifacts and bootstrap.
5. **Contradiction review:** made ADR-019’s merge-checkout correction controlling; preserved earlier contradictory language only as superseded history; disclosed ADR-005/007 source gap.
6. **Publication check:** verify links, hashes/refs, documentation-only diff, whitespace, remote advancement and branch push before reporting.
