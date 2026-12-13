# UI-03 Native UI Controller — Technical Handoff

**Prepared:** 2026-12-13
**Source role:** Native UI Controller (UI-03)
**Source thread:** `01a26c47-cd59-7b11-b203-650f3aa95f19`
**State:** `SUSPENDED_PENDING_UNIFIED_HANDOFF`; product implementation held.
**Receiving authority:** the Principal Architect conversation designated by the Owner for this handoff.
**Evidence vocabulary:** `VERIFIED_LOCAL` means directly observed in the local checkout/worktree; `VERIFIED_REMOTE` means observed from origin or a remotely reachable ref; `CONTROLLER_REPORTED` and `REVIEWER_REPORTED` identify earlier reports not independently reproduced here; `ACCEPTED` is an explicit recorded disposition; `PENDING`, `NOT_OBSERVED`, and `BLOCKED` are literal unresolved states. A local Git object is not thereby remotely published.

## 1. Executive state and safe continuation

The UI-03 native presentation lane produced an N4 synthetic candidate and received an explicit `ACCEPTED_SYNTHETIC / FROZEN` disposition. The candidate is preserved locally and remains unpublished. N4 acceptance establishes bounded synthetic state-machine and presentation-model qualification; it does not establish a running application, integrated R279 route, actual-model operation, media playback, accessibility conformance, or product readiness.

This documentation-only branch is based on the remotely published R279 checkpoint `de6a106b973b222d9911b9036b748c42c5fd8a98`, not on the local-only N4 branch. This file is the only permitted change on that branch. Product implementation, N4 source publication, route insertion, adoption, runtime, protected media, and Gate promotion remain held. The minimum safe next step is receiving-Architect adjudication of this record and explicit reconciliation of the N4 freeze/lease with the R279 M5 adapter and any later unified integration authority. No product writer should be activated from this document alone.

## 2. Product intent, Owner constraints, and architecture

The product direction in the current Owner scope is a local-first, source-attributed natural-language video/moment discovery product: a reusable multi-scale local index; AI-first query expansion with local fallback under explicit disclosure/account boundaries; an independent MCP server for Codex; a shared retrieval core; and a visual desktop library and search experience. Preserve immutable source media, source-native PTS/timebase, typed temporal coordinate domains, assertion-level evidence classes, and non-destructive behavior. Local MCP does not mean local inference. Do not bypass provider quotas or conflate discovery with playback authority.

Automated cutting, montages, rough cuts, Reels generation, edit plans/timelines, NLE operations, rendering, media export, and output QC are parked. Historical work is preserved and does not count toward the active product finish line absent a new Owner decision. This handoff grants no archive execution, model download/inference, provider activity, installation, production activation, or Gate promotion.

The UI-03 implementation works within the existing macOS SwiftUI desktop and Python bridge shape. The relevant architectural boundary is UI presentation/state -> existing bridge contracts -> shared VIP core; the independent MCP server consumes shared service contracts rather than becoming a second retrieval implementation. UI models do not mint source identity, provenance, evidence class, temporal coordinates, trust, authorization, or playback locator. N4 did not alter Python bridge source or accepted S1/P1 contracts.

## 3. Research and accepted design inputs

### Earlier research and prototype

`VIP-UI-RESEARCH-01E` is design research, not an implementation mandate. Its local research branch was `research/vip-ui-research-01e-deep-design` at `d0beabba447a63ed10fb6c05e1b008f650e4f750`; the earlier 01D synthesis branch was `research/vip-ui-research-01d-antigravity-mini-swarm` at `7aa46c0e20981cd0a50376e2e61c01bbe72b69ed` (`VERIFIED_LOCAL`, historical research worktrees). 01E synthesized ten specialist domain reports. It considered a four-workspace rail plus persistent inspector, separated semantic discovery from local library filtering, progressive disclosure, orthogonal availability/index/cache/inference/freshness states, and a typed local bridge to the shared core. These were proposals; stack, benchmark and runtime claims remained open. Rejected or conditional alternatives included autonomous layout rearrangement, chatbot-only primary UI, always-on multi-column shells, false precision in timestamps/confidence, and implicit original playback.

The UI-02 synthetic Figma/prototype material (branch `prototype/vip-ui-02-synthetic-interaction`, commit `16f172…`) was used as a design reference, not product evidence. Its fixture explicitly represented synthetic sources and disabled original-media actions. Its editable Figma file was `eHIFbQvyNcGJhKP4lXfD3Q`, saved concept version `2432179065308410772`. The design register compared 13 same-fixture frames; its preferred Adaptive Workspace v0.2 direction was a shared shell with media-first Library, explicit Discovery, contextual Research and compact top navigation; Focus is reversible presentation inside Research; navigation and layout are separate; no implied playback or measured frame coordinates. Inter was used for concept exploration; native typography remained undecided. The prototype was static and did not establish live runtime behavior or complete responsive/accessibility coverage.

### Accepted UI direction

The UI implementation accepted the adaptive workspace as a presentation model: task-led workspaces and layouts are distinct axes; layout preference must not change retrieval authority; the library has explicit card/list presentation and page-scoped filtering; query context is preserved and stale submissions are invalidated; Research Focus is a reversible presentation of selected research context, not a new route or engine. Navigation and callback ownership remain in the existing desktop composition until an explicit lease change. N4 source acceptance is synthetic only.

## 4. Milestone history and dispositions

UI-02 design research/prototype is a predecessor input, not N1 native implementation. The UI-02 Figma/prototype commit was `16f17218411b6823466ddb47c9659c857d822aa6`, tree `964296a4a226f10cdbd39047fb14c215b5bd4d27` (`VERIFIED_LOCAL`). It is synthetic design evidence only. The ZIP was reported available in the prior controller state; its bytes were not re-read here (`NOT_OBSERVED`).

| Milestone | Candidate / evidence | Disposition and limits |
|---|---|---|
| N1 native Library page state | `085da33616026d9712971a9132d5032dcd9f23d3`, tree `d489225dd033238e5810fe23bc45fae490fd3167`, parent `adc769806f22d392e6102294bb94045053cd5e95` (`VERIFIED_LOCAL`); paths were `LibraryPageState.swift`, `LibraryWorkspaceViews.swift`, `VIPDesktopApp.swift`, `LibraryPageStateTests.swift` | Native library-page state milestone. Exact independent/Architect acceptance record not re-established in this handoff (`NOT_OBSERVED`); do not conflate it with UI-02 prototype acceptance. |
| N2-C accepted preview/presentation identity | `31399cf7b5ff510e4a6185b18e61db51a34ae1a2`, tree `7b8432181731d1c8bb1d7fe3e9cfe849c36303d6`, parent `2959232a034aa235671475533344d4d207e792b8` (`VERIFIED_LOCAL`); five direct paths listed below | Architect acceptance reported at EX-008 (`CONTROLLER_REPORTED`). It binds preview and playback presentation identity. Focused Swift tests were reported green; native runtime behavior remained unobserved. |
| N3 initial native library | `2638fec9c7a207b80701bfb233e1cbe9a072fca2`, tree `f5bb3d0bf219468f4f9374e3da6764c7c3b33dfc` (`CONTROLLER_REPORTED`) | Early review findings included stale loading after invalid stream response and preview-kind/request binding; N3 was refined through separate query-context, research-focus and preview-repair work. |
| N4-A Query Context | First candidate `5aed919f72096a5f3000bb8bc64ef6a9800c40ec` (`CONTROLLER_REPORTED`); successor `1dfcb54e4c28a70f92fd3b1798d5ac3bb2ad8463`, tree `650af4ce86b57c45b7a665191cd27347712dbfa5` | First independent review `NEEDS_WORK`: an old submission could become valid again after context/mode changed away and back. Successor targeted re-review EX-017 `ACCEPT`; Architect closed N4-A at this accepted query-context input. |
| N4-B Research Focus | `ba4e8a25eac3ab2d63ef64e9793cb082b2f2acd6` (`CONTROLLER_REPORTED`) | Review `NEEDS_WORK`: focus presentation had no application call sites. It was later wired into the N4 workspace candidate; do not treat the standalone candidate as integrated. |
| N3-R Preview Repair | `c86aab067b79636cdcf107ec6e1156b044fc08a3`, tree `7238081e15808a7bce920ac291fa940d1eb85c00` (`CONTROLLER_REPORTED`) | Scoped independent review `ACCEPT`: preview response must match current requested kind/stream/image/metadata; current invalid response ends loading as unavailable; stale responses ignored. Architect accepted N3-R as scoped assembly input. Review test command reportedly used Xcode Swift 6.4.2 and passed 17 tests; PATH Swift 6.3.3 had a target-architecture-variant error. No native runtime observation. |
| N4 initial candidate | `71782c720fe44ea960d771073bbb9fa25004e5e7`, tree `45be4de595f740e83748406bd439b8483ffb78f0` (`CONTROLLER_REPORTED`) | Same independent reviewer `NEEDS_WORK` F01–F04. F01 was missing submitted-query origin for VIDEO_WINDOW results; F02 cleared accepted similarity provenance while retaining old results; F03 was the operational drain defect (invalidation released busy ownership before the dispatched operation actually drained); F04 was a bounded preview decoding/late-response coverage concern. The explicit second-similarity-attempt test was a later narrow qualification gap, not original F03. EX-027 records an actual assertion RED on the preserved pre-remediation parent for mode invalidation/busy ownership as executor-reported chronological evidence, not independently rerun. The review distinguished that report from source-level reasoning. |
| N4 remediation candidate | `6b7de7a8eaafc48b094f3ebdf4710d500c5363b9`, tree `c68ab9985a9e2eabf04b951330f3f82c5fe4b33b`, parent `71782c…` (`VERIFIED_LOCAL`) | Same reviewer `NEEDS_WORK`: F01–F03 were judged closed in source; the later narrow gap was that a second similarity attempt while the first owned busy state had not been directly exercised. This is qualification evidence, separate from the operational drain defect F03. |
| N4 frozen successor | `d4cc470c3e4b9d4f56d98393b1052f75ae6dad4f`, tree `02cbe87c8dbee32882dd0cb3512f84b2433af0c5`, parent `6b7de7…` (`VERIFIED_LOCAL`) | Same reviewer final `ACCEPT` for exact candidate; Architect later set `ACCEPTED_SYNTHETIC / FROZEN` (EX-031 and continued in latest handoff directive). This successor adds the direct second-similarity-admission rejection assertion while an operation owns the request and checks prior selection/candidates/query/origin/status remain unchanged. Reviewer did not rerun the prior broad suite; acceptance was targeted read-only. |

Earlier `NEEDS_WORK` records remain historical. N4 acceptance applies only to the exact frozen successor. PR #346's governing directive referenced in EX-027 is historical review authority, not permission for source publication.

## 5. Exact local candidate, branch and signature

| Fact | Observed value |
|---|---|
| Repository | `Centaurioun/video-intelligence-pipeline`, canonical checkout `/Users/yusuf/Repos/video-intelligence-pipeline` (`VERIFIED_LOCAL`) |
| N4 worktree | `/Users/yusuf/.codex/worktrees/vip-ui-03-native-presentation/video-intelligence-pipeline` (`VERIFIED_LOCAL`) |
| Branch / HEAD | `codex/vip-ui-03-native-presentation` / `d4cc470c3e4b9d4f56d98393b1052f75ae6dad4f` (`VERIFIED_LOCAL`) |
| Tree / parent | `02cbe87c8dbee32882dd0cb3512f84b2433af0c5` / `6b7de7a8eaafc48b094f3ebdf4710d500c5363b9` (`VERIFIED_LOCAL`) |
| Signature | `git verify-commit d4cc470…` succeeded; Git reported a good RSA signature for the configured Centaurioun noreply identity (`VERIFIED_LOCAL`). Key material is intentionally not reproduced. |
| Worktree state | Clean at verification; canonical checkout separately clean on `codex/vip07-evidence-first-discovery`, HEAD `7c94502fd168e903217728c5e89d5d772d238172`, tree `a1903b8d9583bc5cca3a1395cfdff9da0dbee2bc` (`VERIFIED_LOCAL`). |
| N4 remote ref | `git ls-remote` returned no `refs/heads/codex/vip-ui-03-native-presentation` entry (`VERIFIED_REMOTE` at observation). N4 source publication is `HELD`; candidate is not shown as remotely published. |
| Candidate direct-parent delta | Exactly `apps/macos/VIPDesktop/Tests/VIPDesktopTests/WorkspacePresentationTests.swift`; 10 insertions, 0 deletions; patch 1,730 bytes; patch SHA-256 `59dbdad50ffdacb87bd7980fc06d9611551787bb2b95df928d73e744d27de30e` (`VERIFIED_LOCAL`). |
| Candidate checks | `scripts/verify-workspace.sh --feature-worktree --expected-head d4cc470…` passed; an unrelated external reference-pack source/map integrity check was skipped/not observed. Secret scan found no high-confidence matches; tracked env files none; `git diff --check` passed (`VERIFIED_LOCAL`). |

The frozen candidate and earlier history remain intact in the existing UI worktree. No rebase, rewrite, reset, cleanup, or deletion was performed for this handoff.

## 6. Complete three-tree adoption comparison

The comparison is between the reported common ancestor and exact N4/R279 checkpoints. Common ancestor `adc769806f22d392e6102294bb94045053cd5e95` was verified as `git merge-base(d4cc470…, de6a106…)` (`VERIFIED_LOCAL`). N4 tree is `02cbe87c8dbee32882dd0cb3512f84b2433af0c5`. R279 checkpoint `de6a106b973b222d9911b9036b748c42c5fd8a98` has tree `bfc6883d5a401b0da1c5435b81438a48b59e7b36`; it is contained in the remotely published R279 handoff branch observed at `origin/docs/vip-unified-handoff-r279-20261213` (`VERIFIED_REMOTE`). This inventory does not authorize source adoption.

Classification: **N4 addition** means absent at common base and present in N4; **N4 replacement** means present at base with a different N4 blob; **R279 unchanged** means R279 blob equals base; **overlap** means both branches changed that path relative to base. There are nine N4 additions, two N4 replacements, zero changed-path overlaps, and zero R279 modifications among these 11 paths.

| UI adoption path | Base blob | N4 blob | R279 blob | Classification |
|---|---|---|---|---|
| `apps/macos/VIPDesktop/Sources/AdaptiveWorkspaceViews.swift` | absent | `f8bfd0c245230c9637fac292d87860d16e666cfd` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/DiscoveryQueryPresentation.swift` | absent | `00be1cec6eb2d5238faf72ee92250f0c791c9a87` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/LibraryPageState.swift` | absent | `c6395fb1712730f9f5768b4ee272c669100f527e` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift` | `01f0d542b22266cbb6fb4b5a85ae7ff7e176538e` | `2edcf0be179e39e290639d1c0632f70afd5cadbd` | `01f0d542b22266cbb6fb4b5a85ae7ff7e176538e` | N4 replacement; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/ResearchFocusPresentation.swift` | absent | `bb048464798fba80fd0ff9f18326bb8f7a133f6e` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` | `9d01d1a291c2f98a70c27066c1c927fd03771705` | `187f98ad66808585278ac72831bff8d13c9fcd04` | `9d01d1a291c2f98a70c27066c1c927fd03771705` | N4 replacement; R279 unchanged |
| `apps/macos/VIPDesktop/Sources/WorkspacePresentation.swift` | absent | `bdddfd743567e3f2a897fa38ba01be139047b0e7` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/DiscoveryQueryPresentationTests.swift` | absent | `d8eef7e95d431245bf58693c5f80e8925524ebbc` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/LibraryPageStateTests.swift` | absent | `c8a6976d84de8ae753990474eb66a59f9fe706a4` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/ResearchFocusPresentationTests.swift` | absent | `dd15916bdc8603d4451eae7009974f6f83643d99` | absent | N4 addition; R279 unchanged |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/WorkspacePresentationTests.swift` | absent | `8dafe0d0dc23645c86ebeb2bc40ccf94e5708a39` | absent | N4 addition; R279 unchanged |

No UI path overlap exists relative to `adc769…`. This does not establish API compatibility or a clean merge; those require a later authorized, contract-pinned review. **Excluded from UI adoption:** all R279 Python/shared-core, bridge, CLI, MCP, M1/M2/M3, and M5 paths; specifically `src/vip_fvs/bridge.py`, its Python tests, and R279-only `PersonalLocalDiscoveryModel.swift`, `PersonalLocalDiscoveryViews.swift`, and `PersonalLocalDiscoveryTests.swift`. No source patch or N4 source body is reproduced here.

## 7. Accepted behavior and presentation contracts

### Adaptive workspace and library

- Layout and workspace/task destination are separate presentation dimensions; choosing card/list or split presentation does not grant retrieval authority.
- The adaptive workspace exposes explicit layout/presentation controls and bounded leading-content/inspection-detail regions. Selection and source context remain stable as presentation changes.
- Library pagination state is explicit: page contents, offset/limit and page navigation are distinct from filtering; local filters disclose that they apply only to the currently loaded page. Empty-page and no-filter-match states are distinct. No total count is implied if the service does not provide one.
- Library rows/cards expose source identity and safe metadata; availability, indexing and preview are separate facts. Working state disables identity-changing controls where required.

### Query context and Research Focus

- Discovery submission captures a token, query, retrieval mode and context identity. Responses/failures are accepted only for the still-current token/mode/context; context changes invalidate pending work so an old response cannot become current merely by switching back.
- Result context is tied to submitted query rather than mutable input text. Mode changes and submission invalidation preserve attribution and prevent stale result acceptance.
- Research Focus is a reversible projection of selected research context. It is not a retrieval engine or route and creates no source/playback authority. Focus state is distinct from navigation/layout.

### Preview, callback and player lifecycle

- Preview state binds request identity and requested kind to accepted response metadata, stream and image; stale responses are ignored. A malformed/current wrong-kind response ends loading as unavailable rather than retaining a misleading active state.
- Startup-context changes invalidate preview request identity. Selection identity is stable and scoped; late callbacks must not overwrite a new selection/context.
- A single playback presentation owner arbitrates between existing `AVPlayer` and `VideoPlayer` surfaces so only one presentation owns active playback at a time. This is a presentation policy, not proof of media playback.
- N4's accepted second-similarity busy-state assertion protects the existing operation-owned request state against overlapping admission; it verifies prior selection, candidates, submitted query, origin and status stay intact.

### Existing application ownership map

- `DiscoveryModel` in `VIPDesktopApp.swift` is the `@MainActor` observable application-state coordinator. It owns workspace/library/query presentation state, request/context identities, `isWorking`, result origin, selection and callback acceptance.
- `PythonBridge` in the same source file owns local child-process pipes and serial bridge I/O; requests have operation names/arguments, request IDs, bounded response handling and response matching. The bridge serial queue protects individual bridge calls; it is not itself the UI's async-operation drain/admission owner.
- Library page and preview state are projected through `LibraryPagePresentation` and `LibraryPreviewPresentation`; stable source presentation identity binds preview requests and callbacks. `WorkspacePresentation` carries layout/display choice and policy for identity-changing interaction during work.
- `PlaybackPresentationOwner` plus model `bindPlayer`/`clearPlayer` logic records the active owner and pauses/replaces the current `AVPlayer`. Existing SwiftUI `VideoPlayer` and AppKit `AVPlayerView` presentation surfaces are not proof of a single integrated native playback runtime; preserve the one-owner policy at convergence.

These are code/model and focused synthetic-test contracts. Native callback timing, actual player integration, audio/video output and GUI lifecycle were not runtime-observed.

## 8. Existing ownership, M5 compatibility, and proposed convergence

### UI-03 lease and current freeze

Distinguish the **five-path continuing UI Lead lease** from the six additional paths protected as frozen accepted N4 history. The five-path lease is the exact N2-C presentation bundle: `AdaptiveWorkspaceViews.swift`, `LibraryWorkspaceViews.swift`, `VIPDesktopApp.swift`, `WorkspacePresentation.swift`, and `WorkspacePresentationTests.swift` (verified from N2-C's direct commit delta). The six other N4 paths are `LibraryPageState.swift`, `DiscoveryQueryPresentation.swift`, `ResearchFocusPresentation.swift`, `LibraryPageStateTests.swift`, `DiscoveryQueryPresentationTests.swift`, and `ResearchFocusPresentationTests.swift`; these remain preserved/frozen accepted work but are not an active six-path writer lease. Protection of all eleven paths does not mean an active eleven-path write grant. `VIPDesktopApp.swift` remains specifically protected by the continuing five-path lease. Product-writing activity is `SUSPENDED_PENDING_UNIFIED_HANDOFF`.

**Proposed formal release record, for receiving-Architect adjudication only:**

> UI-03 Controller preserves N4 candidate `d4cc470c…` locally as `ACCEPTED_SYNTHETIC / FROZEN`. Upon explicit acceptance of this handoff and an explicit ownership decision, UI-03 may release its exclusive lease over the five-path lease listed above. The six additional accepted paths stay frozen/protected; no broader active writer grant is implied. Until that decision is recorded, UI-03 retains the five-path lease, especially for `VIPDesktopApp.swift`; no route insertion, convergence edit, publication or adoption is authorized.

### M5 adapter compatibility boundary

The exact accepted P1/S1 single-revision session interface remains `search(query, top_k=top_k)` and `close()`. The aggregate `PersonalLocalLibrarySearchSession` is M2-owned; the authorized executor implementation is M3-owned. Its consumed query method is `execute_authorized_query(query, *, top_k, executor)` plus `close()`; it is not the S1 interface and does not carry S1 authority semantics. M5 must consume its accepted aggregate contract without widening source scope, conflating authorization domains, changing source attribution/evidence/timebase, or inferring playback locators from discovery hits. The desktop side must preserve backend-authoritative identity/provenance and the separately accepted source-safe playback mapping.

The seven EX-027 concerns are adjudicated against the exact accepted R279 desktop adapter source at `de6a106…` as follows. (1) Separate P3 `isWorking`: `OPEN` for unified ownership; acceptable within isolated adapter. (2) Separate `AVPlayer` and `VideoPlayer`: `OPEN` for native convergence. (3) Missing leading busy guard in `search(using:)`: `SUPERSEDED`; guard exists at source line 118. (4) Independently scheduled `onSubmit`: local admission is guarded; global operation admission remains pending. (5) Shared operation-drain and callback ownership: `OPEN` for native convergence. (6) Submitted-query provenance: captured query and exact UTF-8 digest validation are present; unified context binding remains pending. (7) One active playback owner: `OPEN` for native convergence. These are integration responsibilities and do not invalidate accepted synthetic M5 work. The durable Architect adjudication is in the receiving conversation and PR #346 record; no accepted adapter work should be reopened indiscriminately.

### Convergence proposal (not a lease)

If later authorized, perform a contract-pinned adoption review against a specifically accepted R279 checkpoint and accepted M5 contract; compare exact blob identities, call sites, ownership and callback/admission invariants; resolve the 11 paths as an explicit merge/adoption plan; and qualify a synthetic end-to-end desktop-to-adapter path in an isolated candidate. Keep route insertion and `VIPDesktopApp.swift` edits behind explicit lease transfer. This is a proposal only, not an active implementation assignment.

## 9. Qualification and evidence limits

The six historically reported focused selections totaled 52 executions at `6b7de7a8…` (chronological evidence: the pre-remediation parent assertion RED was reported first; these six post-remediation selected suites/case were then reported green): `WorkspacePresentationTests` 26, `DiscoveryQueryPresentationTests` 7, `ResearchFocusPresentationTests` 4, `LibraryPageStateTests` 11, `SharedRetrievalTests` 3, and one selected `BridgeEnvelopeTests` case (`testLibraryAndCollectionResponsesKeepAvailabilitySeparateFromSavedIdentity`). Thus the four UI suites total 48 and the additional 3+1 selections reconcile to 52. This arithmetic and selection are pinned by EX-027; original command transcript/output remain controller-attributed, not independently reconstructed. Do not label 52 as a fresh run on `d4cc470…`. The N4 successor's separate final test report is one amended test and `WorkspacePresentationTests` 26/26, under Xcode 27.2 / Swift 6.4.2; these overlap and are not additive to the historical 52. EX-030 same-reviewer `ACCEPT` is targeted and read-only and did not rerun tests.

N3-R test evidence was reported as: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ui-03-n3-review-xcode-20261213 --filter WorkspacePresentationTests`, 17 passed under Xcode Swift 6.4.2; a separate PATH Swift 6.3.3 attempt failed on `-target-arch-variant`. This is N3-R evidence, not N4 qualification.

`VERIFIED_LOCAL`: exact current N4 ref/tree/parent, signature, cleanliness, direct-parent path/patch digest, worktree verifier/secret-scan result, three-tree base/N4/R279 blobs, merge base, and R279 checkpoint tree. `REVIEWER_REPORTED`: final same-reviewer N4 acceptance. `ACCEPTED`: Architect EX-030 N4 `ACCEPTED_SYNTHETIC / IMMUTABLE_N4_CHECKPOINT` (frozen). `NOT_OBSERVED`: GUI launch/render, native visual review of N4, live bridge behavior, keyboard/VoiceOver, actual accessibility, performance, real-media access, actual-model inference, playback, and complete rerun of N4's reported 52 tests. No actual media or model was accessed for this handoff.

## 10. Risks, defects, deferred work and future UI/UX objectives

- **Historical execution evidence:** the six selections reconcile to 52 executions at `6b7de7a8…`; exact original command/output remain controller-attributed. Do not rerun without a concrete need or attribute those executions to `d4cc470…`.
- **M5 convergence work:** the seven EX-027 concerns have the bounded exact-revision dispositions in §8. Open items concern unified native ownership/admission/callback/player convergence; they are not product defects that reopen accepted isolated adapter work.
- **No runtime proof:** synthetic state tests do not establish native UI, bridge, callback scheduling, rendering performance, accessibility, or actual playback.
- **Pagination contract:** UI disclosure is page-scoped, but service total/continuation behavior and error cases must remain consistent with accepted backend contracts.
- **Evidence/media semantics:** no false precision, raw similarity-as-confidence, inferred authorization, deletion based on duplicate results, or playback inferred from hit metadata.
- **Research proposals remain proposals:** 01E rail/inspector/native collection/atlas/benchmark proposals are not accepted implementation requirements. Measure before adopting performance alternatives.
- **Parked scope:** editing/export/rendering remains outside active UI scope absent new Owner direction.
- **Future objectives after authorization:** validate Library/Discovery/Research tasks with users; test narrow/wide layouts, keyboard and VoiceOver; define offline/stale/partial-index/failure presentation against accepted service contracts; evaluate truthful query-plan/source attribution; benchmark only under an authorized representative synthetic workload; retain theme and native typography as explicit Owner decisions. Historical design handoffs also preserve filmstrip/hover scrubbing, grouping, reference-video and image search, pose and multimodal exploration, and advanced research/library workflows as future candidates; these are not implementation grants. Editing/export stays parked under current Owner scope.

## 11. Thread and worktree inventory

The status terms below are native Codex `list_threads` metadata observed during this handoff: `active`, `idle`, and `notLoaded`. `notLoaded` means the thread is not loaded in the current app runtime; it is not evidence that the worker is currently executing or formally closed. Worktree and commit identities come from local `git worktree list --porcelain`. No worktree was removed.

| UI-03 thread / lane | Native thread ID and metadata | Worktree / checkpoint | Disposition |
|---|---|---|---|
| UI-03 Controller | `01a26c47-cd59-7b11-b203-650f3aa95f19`, `active` | N4 worktree `/Users/yusuf/.codex/worktrees/vip-ui-03-native-presentation/video-intelligence-pipeline`; branch `codex/vip-ui-03-native-presentation`, HEAD `d4cc470…` | This controller; documentation-only correction/publish. Product writer is suspended; N4 frozen. |
| N4 independent reviewer | `01a26d33-0c34-7100-9d57-cded1e3d941c`, `notLoaded` | Read-only review, no unique worktree reported in metadata | Completed final `ACCEPT` on exact N4 candidate (EX-030); no test rerun. |
| N3 preview repair worker | `01a26cdb-acd1-7c91-8a7a-216360fe652b`, `notLoaded` | `/Users/yusuf/.codex/worktrees/194c/video-intelligence-pipeline`; branch `codex/vip-ui-03-n3-preview-repair`, HEAD `c86aab…` | Scoped candidate accepted as assembly input; historical worker preserved. |
| N3 independent reviewer | `01a26cd4-d899-7a20-a53e-ebda959cc892`, `notLoaded` | `/Users/yusuf/.codex/worktrees/7d65/video-intelligence-pipeline`; branch `codex/vip-ui-03-n3-review`, HEAD `2638fec…` | Historical review lane; read-only. |
| N3-R reviewer | `01a26ce1-1071-7a40-b281-d90ff44c4bfd`, `notLoaded` | `/Users/yusuf/.codex/worktrees/bb0c/video-intelligence-pipeline`; detached at `c86aab…` | Historical read-only N3-R review. |
| N4-A Query Context worker | `01a26cd4-d2d5-7100-af7a-6750e44c74f8`, `notLoaded` | `/Users/yusuf/.codex/worktrees/5ed1/video-intelligence-pipeline`; branch `codex/vip-ui-03-n4-query-context`, HEAD `1dfcb54…` | Accepted/closed query-context input; worktree retained. |
| N4-A reviewer | `01a26ce1-9120-7f20-937f-1b63ca99a0fb`, `notLoaded` | `/Users/yusuf/.codex/worktrees/ee05/video-intelligence-pipeline`; detached at `5aed919…` | Historical read-only review; initial candidate was `NEEDS_WORK`; successor accepted. |
| N4-B reviewer | `01a26ce1-8c60-7761-9ef5-5ac5970651b5`, `notLoaded` | `/Users/yusuf/.codex/worktrees/e7d5/video-intelligence-pipeline`; detached at `ba4e8a…` | Historical read-only review; standalone Research Focus candidate `NEEDS_WORK` for missing call sites; later integrated in N4. |
| N4-B worker | Exact thread ID `NOT_OBSERVED` in available native thread metadata | Candidate `ba4e8a…` preserved in Git; no separate current worktree observed | Historical lane; do not infer its thread is closed from `notLoaded` reviewer status. |
| R279 Controller | `01a26c87-7a22-7c81-90af-86d718f7cc36`, `idle` in observed metadata | Separate R279 checkout/worktrees; R279 milestone checkpoint used here `de6a106…` | No message sent under this assignment. Its R279 work and ownership are separate; no transfer or stop instruction from UI-03. |
| R279 M4 feature reviewer | `01a26e7f-0d06-7af3-97dc-156f5513b394`, `notLoaded` | `/Users/yusuf/.codex/worktrees/3291/video-intelligence-pipeline` | Separate R279 lane; no UI task or ownership change inferred. |
| R279 M3 reviewer | `01a26e59-fc7d-7b91-b8f1-032262c82672`, `notLoaded` | `/Users/yusuf/.codex/worktrees/a991/video-intelligence-pipeline` | Separate R279 lane. |
| R279 M3 read-only preparation | `01a26d43-4810-7bc1-b626-0ef97484fac3`, `notLoaded` | `/Users/yusuf/.codex/worktrees/87dc/video-intelligence-pipeline` | Separate multi-source retrieval preparation lane. |
| R279 P1 persistent search worker / review | `01a26ca1-a612-7681-8262-3aa0406b5ee2` / `01a26d22-69af-7720-a218-23b301a85625`, both `notLoaded` | `/Users/yusuf/.codex/worktrees/07d2/video-intelligence-pipeline` / `/Users/yusuf/.codex/worktrees/a744/video-intelligence-pipeline` | Separate P1 worker and review lanes. |
| R279 P2 focused plan / implementation | `01a26ce4-ca7c-7452-bee9-3b6f388ce7dd` / `01a26d16-dc57-7f23-bb2f-c8af5575095c`, both `notLoaded` | `/Users/yusuf/.codex/worktrees/5f82/video-intelligence-pipeline` / `/Users/yusuf/.codex/worktrees/7449/video-intelligence-pipeline` | Separate P2 planning and implementation lanes. |
| R279 P2 candidate reviews | `01a26d29-5c0f-7001-af2b-ef0a212a78fa`, `01a26d28-d8cb-7620-856d-3b45341fbd66`, and `01a26d28-01e8-7541-a7d6-b756e28f698f`, all `notLoaded` | `/Users/yusuf/.codex/worktrees/bbec/video-intelligence-pipeline`, `/Users/yusuf/.codex/worktrees/eae4/video-intelligence-pipeline`, and canonical checkout `/Users/yusuf/Repos/video-intelligence-pipeline` | Separate P2 review instances; status means not loaded now, not a completion claim. |
| R279 P3 focused plan / implementation | `01a26ce4-c3c8-7df0-b1f0-1b26e25c3cbb` / `01a26d16-ddab-7be3-a1d7-5f9213296ec9`, both `notLoaded` | `/Users/yusuf/.codex/worktrees/8c0d/video-intelligence-pipeline` / `/Users/yusuf/.codex/worktrees/6c76/video-intelligence-pipeline` | Separate P3 planning and implementation lanes. |
| R279 P3 reviews and playback repair review | `01a26d29-5c27-7f81-91a1-3deaf2826bfd`, `01a26d28-d996-7df0-a6f3-e81641579dbd`, `01a26d28-05da-7eb3-9814-70c53b7e5db8`, and `01a26d2f-9408-74f3-9ce1-fdbf0f2f2cdd`, all `notLoaded` | `/Users/yusuf/.codex/worktrees/d6fd/video-intelligence-pipeline`, `/Users/yusuf/.codex/worktrees/7bf9/video-intelligence-pipeline`, canonical checkout, and `/Users/yusuf/.codex/worktrees/9879/video-intelligence-pipeline` | Separate P3 candidate/playback review instances. |
| R279 A/B/C frontier threads | `01a26c8d-0c69-77f1-aea5-d6f50ea2f964`, `01a26c8d-0ebd-72a3-b232-273924ba3dd5`, `01a26c8d-0ec3-7b90-a5ab-577a8b093b61`, all `notLoaded` | `/Users/yusuf/.codex/worktrees/efdf/video-intelligence-pipeline`, `/Users/yusuf/.codex/worktrees/cea3/video-intelligence-pipeline`, `/Users/yusuf/.codex/worktrees/1095/video-intelligence-pipeline` | Separate R279 core/runtime, integration/acceptance, and product-access/workflow threads. |
| R279 M3 implementation | Thread ID not present in the current 50-entry native thread result | `/Users/yusuf/.codex/worktrees/vip-r279-m3-library-search-20261213/video-intelligence-pipeline`, branch `codex/vip-r279-m3-library-search-20261213`, HEAD `a518c75…` at the recorded inventory | Separate R279 lane; no UI modifications or ownership change. |
| UI-02 prototype and 01E research | Prototype commit `16f172…`; 01E worktree under Antigravity workspace | Historical prototype/research worktrees retained | Design evidence only; no current product-writing authority inferred. |

N1/N2 exact commit lineage is preserved in Git; a separate live worker thread identity for those older milestones was not established from the current native thread page (`NOT_OBSERVED`). R279's unrelated P1/P2/P3 review and implementation threads were visible in the same native listing; they remain separate, and this UI controller did not communicate with them for the handoff. No worker/thread was launched, recreated, reassigned, deleted, or implicitly closed. The original UI-03 writer lease remains five paths, as specified in §8; the six other N4 accepted paths are frozen/protected without an active write lease.

## 12. Publication authority, chronology and current state

1. **Original explicit hold:** the UI lane had a hold on N4 source publication and no source publication authority in its ordinary execution state.
2. **Conflicting R279 publication directive:** a later R279-side instruction relayed an Architect directive to publish the frozen N4 checkpoint. That conflicted with the then-current hold. The subsequent instruction withdrew/retracted that R279 publication request; it must not be treated as continuing authority.
3. **Reported Owner authorization transmission:** the Owner reports having explicitly transmitted a limited publication authorization in the earlier exchange. The current controller can record that report but does not elevate it over later instructions.
4. **Later global pause:** the Owner then paused product implementation and ordered knowledge/authority transfer. The current task expressly supersedes any earlier N4 publication authorization: source publication remains held and only this single documentation file on its dedicated branch may be published.
5. Current source publication state: N4 ref absent at origin when checked; local branch/worktree remains clean and signed; no source push was performed in this task. N4 remains `HELD_DURING_HANDOFF` and `ACCEPTED_SYNTHETIC / FROZEN`.
6. Current docs publication authority is explicit and narrow: create one Markdown file on `docs/vip-unified-handoff-ui03-20261213` from remotely published R279 checkpoint `de6a106…`; sign the docs commit; run scope, secret and repository checks; push normally; verify exact remote parity. No PR or merge.

The docs branch/worktree is `/Users/yusuf/.codex/worktrees/vip-unified-handoff-ui03-20261213/video-intelligence-pipeline`, created from exact `de6a106…`; its initial tree is `bfc6883d5a401b0da1c5435b81438a48b59e7b36`. This isolated checkout does not contain N4-only source history. Branch ancestry and one-file scope must be rechecked immediately before publication.

## 13. Six-cycle handoff refinement

This is the substantive refinement record for this handoff, not a claim that product code underwent six new implementation cycles.

1. **Evidence completeness:** exact N4 and R279 identities, ancestry, signature, remote visibility and 11-path blob comparison are separated into local and remote predicates. Historical test counts are reconciled to six selections; original raw output and unavailable thread/runtime observations remain explicitly attributed/not observed.
2. **Accepted behavior:** workspace, library, query-context, Research Focus, preview callback and player-owner behavior is bounded to source/model contracts and synthetic evidence; no runtime conclusion is promoted.
3. **Ownership:** N4 lease, `VIPDesktopApp.swift` protection, freeze, suspension state, and proposed release wording are explicit. This file grants no lease transfer.
4. **Compatibility:** P1/S1 single-revision API is distinguished from aggregate M3 session API; backend-owned provenance and playback mapping remain separate; seven EX-027 concerns are classified by the receiving Architect for the exact accepted adapter revision.
5. **Risks and omissions:** preserved historical test execution evidence is distinguished from the N4 final successor; unobserved GUI/accessibility/runtime, integration responsibilities and research-vs-accepted decisions are stated without speculative repair.
6. **Transfer readiness:** source and docs branches are separate; source remains held; the receiving Architect gets a bounded evidence packet and the minimum safe continuation is an explicit adjudication/lease decision before any convergence writer.

## 14. Transfer-readiness conclusion

**Ready for Architect adjudication as a documentation handoff; not ready for product continuation or source adoption.** Exact frozen source candidate, reviewer and Architect dispositions, path/blob adoption matrix, R279 checkpoint ancestry, compatibility boundaries, lease protection and publication chronology are recorded. Remaining adjudication items are the exact five-path UI-03 lease disposition/release, preservation status of the six other frozen accepted paths, and a new scoped authority before source publication or convergence. The seven EX-027 concerns have the bounded dispositions recorded in §8; the historical 52 executions reconcile via six selections, while raw execution output remains controller-attributed. The Owner's product pause remains controlling until expressly changed.
