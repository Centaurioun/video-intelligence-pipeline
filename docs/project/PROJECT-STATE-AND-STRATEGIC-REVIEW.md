# VIP Project State and Strategic Review

**Snapshot:** 2026-12-16, during the RUL-125 controlled pause

**Disposition:** `CONTROLLED_PAUSE / NEW_IMPLEMENTATION_HELD / STATE_RECONCILIATION_RELEASED`

**Purpose:** Reconcile the whole project and identify the shortest credible route to a usable discovery product. This is an evidence-based review, not a new product decision, Gate decision, code acceptance, or execution grant.

## Executive assessment

VIP is building a local-first video discovery product: a shared retrieval core, an independently runnable MCP service, and a visual desktop library. That product direction is clear. A substantial codebase and synthetic workflow evidence exist, including Python CLI/MCP/Bridge surfaces and a native macOS application. Some native search, media-presentation, collection, and Bridge components have been integrated and tested at component level.

The evidence does **not** yet establish a usable end-to-end product on an Owner-authorized representative archive. Search usefulness and human acceptance on representative video, archive coverage, source-rights clearance, and ordinary native GUI operation on real user data remain unestablished. Synthetic tests prove bounded software behavior; they do not prove retrieval quality, product acceptance, or production readiness.

The immediate engineering issue that triggered RUL-124 was real and user-facing: desktop Library filtering ran only over the currently loaded 50-row page, even though the existing backend catalog projection can filter before pagination. The backend implementation candidate is published but awaits Architect adjudication. A native implementation on the same frozen base has 192 focused tests reported passing before two final test-only edits; those last edits were not rerun. The native candidate is still uncommitted and must not be treated as accepted.

The major current qualification obstacle is also real but narrower than a general engineering stop: a trustworthy mounted macOS qualification route has not established both startup media authority and enforceable host/application-state isolation. This blocks the held mounted synthetic qualification. It does not invalidate previously accepted code work or prevent reversible metadata-only component development. RUL-125 now intentionally holds all new implementation while the Owner reviews the project strategy.

### Strategic answers

- **How far from a useful first version?** The core software surfaces exist, but a usable product claim is premature. The critical missing evidence is a representative, rights-cleared retrieval evaluation and a coherent end-to-end user workflow that can be exercised on an authorized setup. No supported calendar estimate is available.
- **What can be used today?** Source code, test harnesses, and synthetic component workflows exist. The December 6 Stage C record reports a bounded synthetic CLI/MCP/Bridge workflow. The current metadata-filter implementation is not accepted: its backend candidate is pending adjudication and its native work is paused, dirty, and partially unverified. Do not infer ordinary-user readiness from these facts.
- **Is qualification work disproportionate?** The protections around immutable source media, exact source identity and source-native timing, rights, retention, and external disclosure are necessary. The repeated attempts to turn host-specific GUI isolation and startup authority into an immediate prerequisite for every code integration have consumed effort without delivering equivalent user value. Keep those controls at the operation that needs them; do not make them global engineering gates. Prefer the existing test seams and the smallest decision-ready qualification contract over another qualification framework.
- **Which remaining work delivers user value?** Full-catalog metadata filtering and accurate counts; source-attributed search results; an understandable visual preview and original-source playback path; saved source-attributed selections; and useful retrieval demonstrated with independent human judgments on an authorized representative workload.
- **Which decisions merit reconsideration?** Revisit the sequencing that put extensive native operational qualification ahead of independently useful metadata and browsing work. Revisit the amount of custom authority/qualification machinery required for a personal local archive, while retaining at-use source and rights safeguards. Do not reopen decisions already accepted by RUL-074 or supersede binding D6 contracts in this report.
- **Shortest dependency-safe route after the pause:** obtain the Owner’s strategic decision; adjudicate the preserved RUL-124 backend/native candidates together; integrate only if the Architect accepts the exact candidates; then prioritize the smallest user-facing discovery slice and its component tests. Separately define one proportionate, authorized evaluation workload and native qualification route. Keep real media, model, provider, and production activity behind their respective rights and authority gates.

## 1. Product objective and scope

The current Owner-approved objective is a local-first, AI-assisted video/moment discovery and archive-exploration product for performing-arts video. Direct local search remains available without AI. A shared core serves a dedicated visual desktop and an independently runnable MCP service. The intended flow is immutable source inventory and provenance, reusable quality-first indexing, natural-language retrieval, source-native temporal evidence, visual inspection, and human inspection or original-source playback. The approximately 400-hour archive is a target, not a claim about current indexed coverage.

Automated clipping, Reels, montage, rough cuts, edit plans/timelines, NLE interchange, rendering, export, and output QC are deferred and preserved. Gate 3 is parked. Discovery candidates are not frame-accurate boundaries; semantic/model timing must remain separate from source-native PTS, rational timebase, stream, and frame identity.

**Primary references:** [PRODUCT.md](../../PRODUCT.md), [project charter](00_PROJECT_CHARTER.md), [AI-first MCP retrieval design](../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md).

## 2. Current project capabilities and evidence

The table separates implementation and test evidence from runtime, representative-data, and product evidence. Statuses below reflect the cited records and current RUL-124 checkout; they are not a fresh full-project test campaign.

| Area | What exists | Evidence and current limit |
| --- | --- | --- |
| Shared retrieval and provenance core | Python packages for inventory, indexing, retrieval, source identity, temporal evidence, local CLI, Bridge, and MCP surfaces | Large existing codebase with extensive unit/integration evidence. Synthetic test success is not measured retrieval usefulness on representative media. |
| CLI/MCP/Bridge | Independent server and adapters exist; Stage C receipt reports a bounded synthetic CLI/MCP/Bridge flow | Synthetic integration receipt exists at [`2026-12-06-stage-c-qualified-product-run`](../agent-runs/2026-12-06-stage-c-qualified-product-run/). Real archive search, supported-client first-use, rights-cleared representative quality, and production operation remain unestablished. |
| Desktop search and media presentation | SwiftUI desktop, serialized PythonBridge, typed result/temporal contracts, media presentation and bounded cache components exist in the accepted D6/T8 lineage | Component XCTest evidence exists. The held mounted qualification is not equivalent to product failure; actual mounted end-to-end synthetic qualification remains `NOT_OBSERVED`. |
| Library browsing | Existing backend `media_catalog` projection filters a declared catalog before bounded pagination. RUL-124 backend candidate enables the metadata operation independently of media-presentation authority | Candidate `9372788f130214cf0998a26fdd2a0fc0e481a36d` (tree `3511c0e2110f602c549e28c15d3fadef7148523d`) is signed and published on `codex/vip-ui04-d6-rul124-backend-20261216`, but awaits Architect adjudication. It has not been integrated. |
| Native full-catalog filtering | The native dirty candidate requests `media_catalog`, retains exact stream-aware `SourceKey`, makes ambiguous rows non-actionable, exposes page/count state, and has stale-request tests | Branch `codex/vip-ui04-d6-rul124-native-20261216`, base/HEAD `b72afd3820d4c739a567d8fecb5c9ec543a4a1b1`; four modified paths; 192 focused tests passed before the last two test-only edits, which were not rerun. No commit, app launch, UI observation, or acceptance. |
| Collections and saved selection | T8 code is recorded as integrated/verified in the RUL-058 successor state | Code-level and test evidence only; this pause report does not claim everyday GUI use, real-source rights, durable user acceptance, or product-level completion. |
| Indexing and scale | Versioned/local indexing, restart/recovery and synthetic reliability mechanisms exist | Gate-2 synthetic evidence does not establish real archive-scale throughput, reliability need, or production readiness. A full-corpus operational claim is `NOT_OBSERVED`. |
| Retrieval usefulness | Prior exploratory/synthetic studies and retrieval components exist | Independent accepted human judgments and representative corpus performance sufficient to claim useful search remain unestablished in current records. AI-generated labels are not human gold. |
| Original-source playback | Native playback-related paths exist in code | This report has no fresh, rights-cleared mounted runtime observation. Playback capability on the Owner’s media is `NOT_OBSERVED`. |

For source assertions, preserve the evidence classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a state, not an evidence class. Do not upgrade synthetic or static evidence into real operation or product acceptance.

## 3. Architecture and proportionality

The implementation is organized around Python shared-core functions with CLI, MCP, and local Bridge interfaces, plus a SwiftUI macOS client. The Bridge serializes requests to a Python child. The product design calls for shared search/index identity rather than separate search implementations for UI and MCP. Local indexes and cached previews are intended to work without implying local AI inference or cloud access.

### Necessary boundaries

- Keep source bytes immutable and preserve occurrence, revision, digest, stream, and source-native PTS/timebase identity.
- Keep candidate timestamps distinct from exact source-frame evidence.
- Validate rights, permitted roots, retention, and derivative use at the relevant media operation; a UI choice or caller-supplied digest is not rights authority.
- Keep external provider disclosure, model execution, protected-source access, production operation, and Gate promotion separately controlled.
- Preserve bounded responses, strict parsing, no-follow access where applicable, and explicit missing/unknown state. These protect user data and evidence integrity.

### Complexity that should be challenged

The repository has accumulated a large qualification and orchestration surface: many task-specific authority objects, startup profiles, candidate receipts, review rounds, and host qualification prerequisites. Some are evidence-driven and necessary for higher-risk operations; others have become coupled to routine integration work that does not access media. RUL-074 canceled the VM route and released reversible code recovery, explicitly separating code integration from operational qualification. The RUL-124 metadata catalog change follows that separation. Preserve those decisions.

The present evidence does not justify replacing all authority contracts, dropping all checks, or building a new generalized authorization service. It does justify a strategic review of whether any check is duplicated, whether it guards an actual sensitive operation, and whether metadata-only functionality can be verified without media authority. Future architecture should prefer existing validators and operation-specific capability boundaries over new daemons, IPC, and framework layers.

## 4. Gate 0–3 state

These are the latest state labels found in the project’s durable handoff, with their record limitations. RUL-125 did not authorize Gate advancement or a new Gate audit.

| Gate | Durable state in project records | Remaining distinction |
| --- | --- | --- |
| Gate 0 — Diagnostic Retrieval | `M3_SYNTHETIC_READY`; Stage-B macOS sandbox feasibility remains `NEEDS_WORK`; revised C² plan and later task authority are not satisfied by synthetic readiness | No Gate-0 outcome promotion, real representative retrieval claim, or new execution follows from this pause report. Confirm exact mutable Gate-local state before any future Gate work. |
| Gate 1 — Representation/Capability | `M3_SYNTHETIC_READY`; real benchmark/model/provider winner evidence is `NOT_OBSERVED`; frontier is parked on a valid Gate-0 terminal receipt | Synthetic fixture scores do not choose a real model or establish real search utility. |
| Gate 2 — Reliability/Scale | `M3_SYNTHETIC_READY`; the cited candidate passed its recorded synthetic criteria and refused M4; real reliability/scale deficit and justification for added mechanisms are `NOT_OBSERVED` | Do not interpret synthetic readiness as archive-scale or production readiness. Further Gate-2 work has its own authorization boundary. |
| Gate 3 — Editing/QC | Owner parked it on 2026-12-01; maturity remains `M1_CONTRACTED`; an independently accepted local synthetic functional prototype is preserved | No new editing/export/QC work or promotion; this is outside the current product objective. |

Sources: [current-state Gate record](01_CURRENT_STATE_AND_HANDOFF.md#4-gate-controller-refs--states), [charter](00_PROJECT_CHARTER.md#3-gate-architecture), and the superseding [current product scope](../../PRODUCT.md). Historical Gate documents remain snapshots. Reconcile against each Gate’s owning current ledger before any future decision.

## 5. Native desktop versus operational qualification

Code-level integration and component tests are not the same state as mounted synthetic qualification, real operation, or product acceptance. The current D6 records distinguish:

1. `CODE_INTEGRATED` — source changes are part of a controlled candidate or integrated baseline.
2. `COMPONENT_VERIFIED` — unit/contract/integration tests pass for named components.
3. `NATIVE_SYNTHETIC_QUALIFIED` — the actual consuming native process displays/uses admitted synthetic data under the approved qualification contract.
4. `REAL_OPERATION_QUALIFIED` — an exact permitted real workload and runtime has been exercised.
5. `PRODUCT_ACCEPTED` — the intended user outcome is demonstrated and accepted.

Earlier D6/T8 code has accepted/integrated checkpoints and component tests. RUL-124’s four-file native filtering delta is still dirty and unaccepted. Its 192-test result is component evidence; the last two test edits are not covered. No screen observation, mounted actual Bridge+SwiftUI qualification, real media, model, or product acceptance is claimed here.

RUL-122 established that ordinary macOS application state and Bridge child behavior did not have an evidenced enforceable host sandbox; temporary environment variables are not isolation. Startup media authority also lacks an ordinary production composition path. These remain the precise mounted media qualification blockers, not a reason to hold metadata-only code work or to resume the cancelled VM route.

## 6. MCP status and limitations

An independent MCP service is part of the current product architecture. The repository contains MCP tools and a synthetic Stage C integration receipt covering a bounded CLI/MCP/Bridge path. The project has not established that the service provides high-quality natural-language retrieval over a representative, rights-cleared archive, that an ordinary supported Codex/client setup is product-ready, or that a human user accepts its results. A standalone MCP server’s existence and synthetic request handling do not establish those outcomes.

Keep direct local fallback, supported account integration, and disclosure controls. Do not assume that MCP implies local inference, that a supported provider may receive media without source-specific clearance, or that historical synthetic protocols authorize new runs.

## 7. Remaining work by user value

This is a strategic ordering for a future Owner decision, not an execution release.

### Core product work

- Adjudicate RUL-124’s published metadata backend and preserved native filtering changes on exact commits; integrate only if accepted. Do not rerun the full test suite or mounted qualification merely because the Architect conversation changed.
- Close the metadata browsing loop: display-label filter semantics, full-scope counts, bounded paging, unknown states, exact identity continuity, and no media authority use for metadata-only browsing.
- Deliver a simple source-attributed discovery path: query, ranked results, understandable visual evidence, exact identity/time attribution, failure/missing-source disclosure, and original playback where authorized.
- Finish the minimum saved-selection/collection workflow needed to preserve a result for later human review.
- Evaluate useful retrieval using a frozen query set, independent human judgments, group-disjoint corpus splits, and rights-cleared media under an explicitly admitted local runtime. This is the evidence needed to know whether the product solves the user’s problem.

### Desirable follow-on work

- Multilingual aliases and query expansion, agentic multi-query and reranking, and retrieval improvements selected from measured useful-search results.
- Incremental/reusable multi-scale index profiles, larger workload and resource limits, offline cached previews, and additional responsiveness work when measurement shows a need.
- Better onboarding, indexing progress, coverage explanations, and search feedback after representative first-use evidence.

### Deferred / preserved

- Gate 3 cutting, edit plans, Reels, NLE, rendering, export, and QC.
- Model downloads/training, broad provider comparison, protected/full archive access, production rollout, and Gate promotion absent their separate decisions.

## 8. Blockers and their scope

| Blocker | What it actually prevents | What it does not imply |
| --- | --- | --- |
| No established macOS host isolation for mounted fixture operation | The held actual-app synthetic qualification involving filesystem, network/system services, and disposable app state | A reason to cancel ordinary metadata-only implementation or to claim prior code decisions are reversed. VM investigation is canceled. |
| No ordinary startup media-authority composition path | Mounted media presentation using the current production Bridge entry point | Metadata-only catalog access cannot be implemented independently, as RUL-124’s backend candidate demonstrates. |
| Representative workload rights/custody/human judgments not established in this snapshot | Real retrieval evaluation and a product-level search-quality claim | That the product code is absent or that synthetic tests are invalid. |
| RUL-124 native candidate is uncommitted; final two added tests not rerun | Candidate adjudication and confidence in the final exact dirty tree | That the earlier 192 test executions failed; their result applies to the pre-final-test-edit tree. |
| Owner requested strategic pause | Any further implementation until the Owner’s later decision | A global technical freeze or cancellation of preserved work. |

RUL-059/060 remain unresolved historical execution incidents. This review does not infer either protected-data harm or proven absence of historical side effects, and does not restart historical forensics without a concrete lead.

## 9. Development efficiency and lessons

- The metadata pagination gap identified in RUL-123 was an actual product limitation. RUL-124 correctly allowed its reversible implementation independently of the unrelated mounted qualification hold.
- The backend candidate used an existing projection and changed only two paths. It reported a behavioral RED and 26 focused passing tests, then passed an exact-scope independent review and was published non-force. Architect adjudication remains pending.
- The native candidate now has 192 focused passing test executions reported, but the last two test-only additions were made afterward and remain unverified. A transient DTO compile mismatch was diagnosed and corrected before the 192-test regression run. The initial deterministic RED remains valid evidence against the frozen base.
- Several hours across prior work focused on native authority and isolation. The underlying controls are real for media operations, but repeatedly treating them as blockers to all reversible code integration was inefficient. The accepted RUL-074 correction is to separate code integration, component verification, native qualification, real operation, and product acceptance.
- The project should keep precise evidence, but reduce repetitive ceremony: one coherent acceptance matrix per milestone, one focused test set per change, and one bounded independent review at the actual candidate frontier. Do not rerun broad suites without a specific reason.
- Existing branches, worktrees, cache artifacts, signed candidates, and historical evidence are preserved. No cleanup or history rewrite was performed for this pause.

## 10. Exact pause state and recovery manifest

### Canonical and Orchestrator state

- Repository: `Centaurioun/video-intelligence-pipeline`.
- Canonical `main` and `origin/main`: `8b726fdb38835b808deddf6a654b22575abb3889` (equal on fresh fetch; unchanged).
- Orchestrator worktree: `/Users/yusuf/.codex/worktrees/vip-ui04-d6-integration/video-intelligence-pipeline`.
- Execution branch: `codex/vip-ui-04-native-visual-media-20261215`.
- Local HEAD/tree: `a8a99ad652b13cb375bb680c9268a03e5eb8c232` / `c39489ddc031331408fd15975eef9abd8d1ca7fd`.
- Direct remote execution ref at the pause: `origin/codex/vip-ui-04-native-visual-media-20261215 = b72afd3820d4c739a567d8fecb5c9ec543a4a1b1`. Local documentation branch was four commits ahead of this ref when reconciled. The four commits are RUL-124 release/binding/candidate/RED documentation records; they do not contain product source. The report is being published as the authorized documentation checkpoint.
- Existing dirty Goal/Problem records are preserved and excluded from this report commit: modified `activation.json`, `handoff.json`, `UI04-D6-T4-CANCELLATION-001.json`; untracked `RUL061-CHECKPOINT.md`, `UI04-D6-T2-CATALOG-CONCURRENCY-001.json`, `UI04-D6-T2-REVIEW-001.json`, `UI04-D6-T5-SIGNING-001.json`, `UI04-D6-T5-TRACEABILITY-001.json`, and `UI04-D6-T6-P3-EMPTY-ABA-STATUS.json` under `.orchestration/goals/VIP-UI04-D6-20261215/` and `.orchestration/problems/VIP-UI04-D6-20261215/`.

### RUL-124 native worker

- Native thread: `01a278b6-c6b4-7d93-89e0-07d4ea58cdd4`; native inventory reports `idle` after explicit stop, model `gpt-6-luna`, reasoning `medium`.
- Worktree: `/Users/yusuf/.codex/worktrees/aca6/video-intelligence-pipeline`.
- Branch: `codex/vip-ui04-d6-rul124-native-20261216`.
- HEAD/tree/base: `b72afd3820d4c739a567d8fecb5c9ec543a4a1b1` / `7bbac2306a17015e6f65f0ba12afbe94f346cbaa` / same frozen base; no commit created.
- Exactly four unstaged modified leased paths: `apps/macos/VIPDesktop/Sources/LibraryPageState.swift`, `LibraryWorkspaceViews.swift`, `VIPDesktopApp.swift`, and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`. No untracked paths. Eleven ignored Python cache directories were present and left in place.
- A patch copy of the dirty diff is at `/private/tmp/vip-ui04-rul124-native-paused.patch`, SHA-256 `3eab9988e2516be4b5a5df6e71b13d1d7f18f91b073ec17201733f8c91361837`. It supplements, but does not replace, the original dirty worker worktree.
- Last completed command: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip-ui04-rul124-regressions --filter 'BridgeEnvelopeTests|MediaBridgeContractTests|MediaWorkspaceIntegrationTests|LibraryPageStateTests'`; 132 + 14 + 7 + 39 = 192 passed, 0 failures. Two final test-only edits were made later and have not been rerun. No source writes, builds, tests, app launches, Bridge processes, or media operations are active.

### RUL-124 backend worker and candidate

- Backend thread: `01a27a2d-6931-7660-95fc-c35a8fb22af2`; inventory reports `idle`, terminal for RUL-124, no lease.
- Worktree: `/Users/yusuf/.codex/worktrees/4a6f/video-intelligence-pipeline`; branch `codex/vip-ui04-d6-rul124-backend-20261216`.
- Published candidate: `9372788f130214cf0998a26fdd2a0fc0e481a36d`, tree `3511c0e2110f602c549e28c15d3fadef7148523d`, direct parent frozen base `b72afd3820d4c739a567d8fecb5c9ec543a4a1b1`. Exact changes: `src/vip_fvs/bridge.py` and `tests/vip_fvs/integration/test_media_daily_use_bridge.py`. It is signed, exact-scope reviewed PASS by the Orchestrator, conditionally published and directly read back from its remote milestone branch. Architect adjudication is pending; it is not integrated.
- Worker-reported focused tests: 26 passed; feature verifier and scoped secret scan passed with reference-pack source/map integrity `SKIPPED / NOT_OBSERVED` and source-auth enforcement `DISABLED_BY_OWNER`. No process remains active in the worktree.

### Process and worktree preservation

Native inventory reports the RUL-124 native and backend threads idle. Process inspection found no `swift test`, `swift build`, VIPDesktop app, Python Bridge, or BridgeServer process. The Orchestrator remains the active coordinator for the documentation-only RUL-125 report. Historical worktrees, candidate refs, caches, and dirty Goal/Problem files were not deleted or cleaned. Unrelated historical worktrees were not exhaustively re-investigated.

## 11. Resume instructions

Do not resume implementation automatically after this report. A later Owner decision is required.

When explicitly resumed:

1. Fetch and verify canonical and execution refs; keep canonical main untouched absent separate authority.
2. Re-read this report, the RUL-124 entry in the Goal ledger, and the current Architect disposition.
3. Preserve the native branch/worktree. Inspect the exact four-file diff and recovery patch. Do not rerun 192 tests as a batch solely because time or conversation changed; first reconcile the two unverified final test additions and identify the minimal affected tests.
4. Reconcile and adjudicate the exact backend and native candidates before any integration. Their base is the same frozen `b72afd3…` commit, but they are separate branches and neither is accepted by this report.
5. Keep mounted synthetic qualification held until its exact authority and host-state isolation prerequisites are satisfied by an approved route. Do not investigate the canceled Parallels path.
6. Any real-video workload, human evaluation, model/provider operation, source-rights decision, production activation, canonical-main change, and Gate decision requires its own applicable authority.

**No Owner action is required to preserve work or accept this report. The only future action that changes the execution frontier is the Owner’s explicit post-review decision.**
