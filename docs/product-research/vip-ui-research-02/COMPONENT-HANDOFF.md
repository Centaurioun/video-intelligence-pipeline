# VIP-UI-02 — v0.2 design adjudication and component handoff

**Status:** T3 baseline selected under Owner's delegated reversible design authority; T4 static component and layout handoff ready for a bounded synthetic prototype. T5–T8 PENDING. This is not product or operational acceptance.
**Prior immutable checkpoints:** [plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/9b14f05501fdcfa3d83b8c68a546e9eef25294b0/docs/product-research/vip-ui-research-02/EXECUTION-PLAN.md), [fixture-v1](https://github.com/Centaurioun/video-intelligence-pipeline/blob/1822c0a39b8c27e53c88936aa9a030288cba9a1a/docs/product-research/vip-ui-research-02/FIXTURE-CONTRACT.md), [T2 register](https://github.com/Centaurioun/video-intelligence-pipeline/blob/340ad0899a30798c8cd0c686de36dd812c10adbf/docs/product-research/vip-ui-research-02/DESIGN-REGISTER.md).
**Figma:** https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q ; saved v0.2 version `2432183248610343945`. v0.1 saved version 2432179065308410772 and all 13 original concept frames retained. All work on the existing docs-only PR #346; no canonical or engineering integration.

## 1. T3 — design selection and rejected alternatives

Assessment method: compare T2's actual rendered concept frames for J1–J4, inspect converged static J1–J8 cases and three logical window sizes. Author review only; no independent users, measured task times, runtime outcomes or performance scores.

| Criterion | Observed / design inference | Decision |
|---|---|---|
| Scannability | A's media grid provides spatial/aspect cues not present in B's text list. Real imagery is absent, so visual discovery utility is unobserved. | Gallery and visual ranked cards default; retain optional ranked list. |
| Intent and scope | B makes explicit query, original/effective query and rank more prominent than a library-first shell. | Explicit semantic query bar, separate mode choice, distinct catalog-only filter. |
| Context continuity | C shows selected moment, shortlist and source-level samples together. It duplicates a list/grid in library state and consumes space when task does not need it. | Research composition only when inspecting; one shared navigation, never duplicate full application state. |
| Width and navigation | A/C top navigation preserves horizontal room, B rail consumes 192 points before inspector; v0.2 wide/compact renders show viable top navigation at 1280–1920 logical widths. | Compact top destination navigation; optional contextual inspector and task shortlist. Revisit rail only if actual tasks or added destinations prove top navigation insufficient. |
| Evidence and trust | All concepts label synthetic data; v0.2 makes H03 unavailable actions, offline cache, unknown totals and no automatic fallback visible. | Hard deny before design preference; no UI-local grant. |
| Theme and focus | Actual light and dark library renders distinguish text and preview geometry; compact research retains context without inspector, Focus hides shortlist/inspector. | System default follows host in future implementation, dark/light selectable; Focus is independent of layout and route. |
| Complexity | Shared component instance inventory demonstrates reuse at design level, not runtime efficiency. | One shell, one state projection, no arbitrary docking/plugin host or duplicated engines. |

Selected baseline: **Adaptive Workspace v0.2**, media-first gallery, explicit discovery, contextual research, compact horizontal destination navigation. Startup recommendation: restore last valid presentation preference if safe; otherwise Discovery with explicit query entry and easy Library entry. No restored provider connection, authorization profile, implicit query execution or original playback. Navigation destination and layout selector are separate axes. Gallery / Discovery / Research are initial presets, not separately implemented applications. Focus is a reversible presentation toggle within Research, not fourth engine or route. Cards vs list, group projection, density, theme and inspector visibility are independent preferences. Keep default fit; opt-in crop only if later evidence justifies it and source aspect remains available. No automatic editing, render or export.

Rejected/conditional: persistent left rail on all widths; all-three-column shell always visible; chat-only primary UI; arbitrary docking; percentage confidence; exact timestamp from semantic window; broad multi-player comparison; forced thumbnail crop; automatically opening original media. Static two-source comparison is only a design example (conditional implementation). No technology replacement decision or performance claim.

## 2. Versioned synthetic fixture addendum — fixture-v1.1

Preserve fixture-v1 exactly. Add five **requested-offset** records for H01 only, around the already frozen synthetic point at 143.702 seconds. They are not actual cached/decoded frames and carry no measured PTS. H03 VIDEO_WINDOW never receives local candidate samples. These are design/prototype-only placeholders; generated mock cache availability does not qualify a source route.

```json
{
  "extends": "fixture-v1",
  "version": "fixture-v1.1",
  "localRequestedSamples": [
    {
      "id": "H01-L1",
      "sourceId": "S01",
      "candidateId": "H01",
      "requestedMilliseconds": 139702,
      "basis": "synthetic requested sample offset; no decoded or measured frame"
    },
    {
      "id": "H01-L2",
      "sourceId": "S01",
      "candidateId": "H01",
      "requestedMilliseconds": 141702,
      "basis": "synthetic requested sample offset; no decoded or measured frame"
    },
    {
      "id": "H01-L3",
      "sourceId": "S01",
      "candidateId": "H01",
      "requestedMilliseconds": 143702,
      "basis": "synthetic requested sample offset; no decoded or measured frame"
    },
    {
      "id": "H01-L4",
      "sourceId": "S01",
      "candidateId": "H01",
      "requestedMilliseconds": 145702,
      "basis": "synthetic requested sample offset; no decoded or measured frame"
    },
    {
      "id": "H01-L5",
      "sourceId": "S01",
      "candidateId": "H01",
      "requestedMilliseconds": 147702,
      "basis": "synthetic requested sample offset; no decoded or measured frame"
    }
  ],
  "initialSampleId": "H01-L3",
  "selectionInvariant": "Sample stepping never rewrites selected candidate or its bound reference",
  "freshnessIllustration": {
    "S01": "mock current",
    "S02": "historical",
    "S03": "mock current",
    "S04": "unknown",
    "S05": "stale",
    "S06": "unknown"
  },
  "presentationPreferences": {
    "destination": "Discover",
    "layout": "Discovery",
    "focusMode": false,
    "display": "cards",
    "grouped": false,
    "theme": "system",
    "density": "comfortable",
    "inspectorOpen": true,
    "reducedMotion": false
  }
}
```

Executed fixture-addendum static consistency checks: idsUnique=PASS; ordered=PASS; centerMatchesFixture=PASS; bounded=PASS. No change to original 6 sources, 6 hits, raw ranks, source occurrence/revision, H01 PTS 12933180 × 1/90000, 24 coarse requested offsets or capability decisions. New total 29 synthetic request records (24 coarse + 5 local). H01-L3 may equal point time arithmetically but must not inherit native point evidence. All originals denied in mock; H01 only mock save allowed, no real persistence. H02 original/save denied, H03 preview/playback/similarity/save denied, H06 stale actions denied. Source-level historical cache separate from candidate actions. No real data or digests.

## 3. Figma node register — v0.2 selected design

Node URL = https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q?node-id= + ID with colon replaced by hyphen. Do not depend on temporary screenshot URLs.

| Workspace frame (page 1:9) | Node | Logical size |
|---|---|---|
| Library / comfortable / dark | 9:2 | 1440×900 |
| Discover / raw visual ranking | 9:98 | 1440×900 |
| Research / wide / local samples | 9:197 | 1920×1080 |
| Research / compact / inspector hidden | 9:326 | 1280×800 |
| Focus / cached context | 9:409 | 1440×900 |
| Research / static comparison | 9:492 | 1440×900 |
| Library / light / inspector hidden | 9:536 | 1440×900 |
| Discover / compact ranked list | 10:1662 | 1440×900 |

| State/flow frame (page 1:10) | Node | Journey |
|---|---|---|
| Offline metadata filter | 10:2 | J1 |
| Source grouping | 10:150 | J3 |
| Ineligible VIDEO_WINDOW | 10:303 | J4 |
| Mock retained collection reference | 10:483 | J5 |
| Return to retained discovery | 10:627 | J5 |
| Independent availability | 10:780 | J6 |
| Both semantic routes unavailable | 10:959 | J8 |
| Loading/empty/error/stale gallery | 10:1081 | J6/J8 |
| Settings and keyboard contract | 10:1206 | J7 |

All state frames 1440×900; 17 new frames, 297 instances, historical 13 frames intact as separate design concepts. Page 1:11 reserved, no click-through or code prototype created. Links refer to current editable nodes and saved version above, not a flattened design.

## 4. Shared component and token contract

Foundations page 1:8. 18 component families, 24 main components including variants; 20 variables in two collections. Existing exploration components reused where appropriate. Component names and properties are actual returned Figma names/IDs; target code names below are proposed mock roles, not existing production API.

| Role | Figma component or composition | Properties / state and reuse |
|---|---|---|
| NavigationShell | Shared NavigationShell frame within each root; NavItem 2:49 | Label; active destination, same five destinations accessible from layouts; state projection, no route side effects |
| WorkspaceSelector | 8:16 Navigation / Workspace selector | Workspace text; separate layout, display and mode selectors; selection changes only matching state axis |
| QueryBar | 8:18 | Mode, Query, Context; explicit submit; retain original/effective and scope/generation |
| CatalogFilter | 8:22 | Label, Value; local metadata filter only; no semantic submit |
| MediaCard | set 2:41: 2:13, 2:20, 2:27, 2:34 | Aspect=16:9/4:3/9:16/Missing; Preview label, Title, Metadata, Status; same card for source/point/window with candidate vs source status explicit; preserve fit |
| RankedRow | 2:42; compact 2:56 | Rank, Title, Metadata, Status / Title, Metadata; source-group vs flat separate; old full row reused for compact list |
| ResultGroup | 8:37 | Title, Ranks; expansion composition keeps raw rank and immutable candidate ID |
| SampleTile | 8:56 | Sample, Time; fixed height, inner mat FILL; previous exploration tile 2:53 remains historical |
| ContactSheet | source overview strip composition, e.g. 9:197 | repeated SampleTile instances; source-level requested positions only; dynamic item count in code |
| Filmstrip | candidate-local strip composition, e.g. 9:197 | repeated SampleTile + selectedSampleId, explicit step controls; no actual seek or PTS inference |
| TemporalContext | 8:40 | Kind, Time, Basis; exact fixture point vs approximate window, unknown if absent |
| Inspector | 8:60 header + TemporalContext + capability action/state detail composition | Kind, Title, Metadata, Status; independent availability and identity; optional open/close, hide technical diagnostics unless context requires |
| CapabilityAction | set 8:36: 8:32, 8:34; 2:51 secondary action | State=Allowed/Unavailable, Label; deny default, disabled is noninteractive; recheck at invocation |
| StateBadge | set 8:31: 8:25, 8:27, 8:29 | Tone=Neutral/Warning/Ready, Label; color secondary, not confidence |
| CollectionRow | 8:44 | Title, Reference, Status; stable occurrence/revision/stream/fixture native point; mock session only |
| CoverageSummary | 8:48 | Label, Value, Detail; unknown not zero or all-covered |
| EmptyOrErrorState | 8:52 | Label, Title, Detail; scope/generation-specific loading, empty, error, stale, unavailable |
| Focus and comparison | shared shell composition 9:409, 9:492 | focus independent flag; static side-by-side source context only; no new player or engine |

Use composition rather than fixed-cardinality component for dynamic strips/sheets and inspector. Main components and editable instances are not implementation code. Some token bindings are intentionally partial (fixed geometry and older exploration elements); no claim of full code-connected library, automatic responsive engine or accessibility conformance. No paid AI asset generation; abstract media remains a fidelity limitation.

Tokens: color collection VariableCollectionId:2:2; dark mode 2:0, light 8:0. Twelve color variables canvas, panel, raised, border, text, muted, accent, onAccent, warning, mat, mediaInk, focus. Eight float tokens in VariableCollectionId:8:4 Base: space/8, space/12, space/16, space/24, radius/8, radius/12, density/comfortable=228, density/compact=66. These density dimensions are design reference values, not runtime tuning. Inter remains exploration typeface (Apple agreement not accepted; no license acceptance performed). Three local text styles VIP / Heading 24 semi bold, Body 14 regular, Caption 12 medium; selectively applied to matching text in workspace frames. Light and dark reviewed visually, host system theme and reduced motion remain implementation requirements, not observed behavior. Media ink stays light on synthetic dark swatches.

## 5. State and event boundaries for T5

- **Authoritative mock session:** originalQuery, effectiveQuery, scope, selected search mode, generation, rawRankedIds, selectedCandidateId, capability projection, in-memory collection refs. A view preference is never an authority field. On a query change, current generation advances explicitly; responses from older generation cannot overwrite current results, selection or ranks. While loading/error retain last valid context with truthful state. Empty scoped response != absence.
- **Presentation:** destination, layout, display(cards/list), grouping, density, theme, inspectorOpen, focusMode, reducedMotion, scroll anchor and logical focus per view. Switching layout or navigation cannot run a query, change mode/profile, revoke durable references or grant an action. Restore selection only by stable ID.
- **Samples:** separate sourceSampleId and candidateLocalSampleId; local samples for H01 only in fixture-v1.1; step or hover moves requested-sample selection, not candidate coordinate or collection identity. On compact display make source overview accessible by explicit control, not silently unavailable. Keyboard arrow focus depends on grid vs sample control; Esc restores focus. Focus ring distinct from selection.
- **Collection:** save H01 idempotently in memory, retain occurrence/revision/stream/PTS/timebase and original query generation; return to prior Discovery with G1 and H01. H02/H03/H06 deny. No real collection DB, path, source bytes, provider/model or file-system operations.
- **Route availability:** explicit mode selection and submit; catalog filter never calls semantic logic. Disconnected AI and unavailable local mock cannot silently switch to another route; UI presents allowed choice. No provider calls, authorization change, actual account connection or model download. Original play all denied; denied controls not wired as active buttons.
- **Independent statuses:** presence, identity, coverage, preview, freshness, runtime/media route, AI/disclosure, action eligibility. Unknown total stays null. Historical source cache may be shown explicitly even when candidate stale. Keep technical evidence/provenance contextual; no confidence percent or result-wide evidence badge.
- **Rendering / lifecycle:** one active main canvas, shared cache and capability projection; no per-workspace decoders/models. Pure presentation changes must not rerank, duplicate process, or discard durable collection. Implementation tests and measured resource lifecycle still pending.

## 6. J1–J8 verification matrix and corrections

All eight journey intents represented by static design, none is interaction-qualified. Observations refer to screenshots and Figma readback, not a user study or prototype run.

| Journey | Visual evidence | Runtime / interaction |
|---|---|---|
| J1 | 10:2 two title matches, S02 offline/cache, original/save denied, S05 historical; no semantic request | NOT_OBSERVED |
| J2 | 9:98/10:1662 Turkish original, effective fouetté, explicit local mock mode and scope, 6 raw ranks | NOT_OBSERVED |
| J3 | 10:150 four groups; raw 1/3/5 in S01, others 2/4/6; selected H01 | NOT_OBSERVED |
| J4 | 9:197 local requested offsets + coarse source positions; 10:303 H03 approximate interval, separate overview and denied operations | NOT_OBSERVED; original held |
| J5 | 10:483→10:627 static before/return representation, one mock ref with native fixture fields | NOT_OBSERVED; no persistence |
| J6 | 10:780 independent statuses and 50 shown/unknown total; 10:1081 stale/loading/error/empty | NOT_OBSERVED |
| J7 | 9:326 visible distinct dashed focus vs selected sample; previous/next and settings 10:1206 | NOT_OBSERVED; keyboard/VoiceOver not qualified |
| J8 | 10:959 two denied semantic routes, explicit catalog option, no automatic fallback; 10:1081 | NOT_OBSERVED |

Fresh final Figma structure readback: 17/17 new frames present with one common navigation shell and five destinations; 297 component instances; all Inter; 17/17 synthetic and no-provider labels; scoped H03, retained G1/H01, unknown-total, no-fallback and focus-label checks passed; no overflow detected by bounded direct auto-layout child bounds check. Rendered all 17 new compositions at 1280–1440 screenshot max dimension and inspected. Verified native frame sizes 1280×800, 1440×900, 1920×1080. Not exhaustive across window sizes or all nested text. Prior 13 concept frames retained; new library mode and ink binding changes preserve old dark appearance intent, old frames not all rerendered after token additions.

Observed issues repaired: light selected navigation had dark inherited/overridden fill with dark text; use light-mode bound fill with correct fallback, reread screenshot; explicit layout label separates destination vs preset; Focus not a fourth layout and explicit exit; inspect/hide/show controls visible; narrow J4 sample mat initially overlapped adjacent cells, child FILL repair verified by screenshot; compact Next sample focus used mint stroke on mint button and was indistinct, changed to contrasting dashed outline and rechecked; offline inspector state changed from success accent to warning; saved/return layout kept Discovery rather than implicit Research. No production code or tests.

## 7. T5 recommendation and exact frontier

**Decision:** code prototype justified, because static Figma links cannot reliably demonstrate reducer state invariants, stale generation rejection, idempotent mock save, or keyboard behavior. A single isolated fixture-only HTML/CSS/JS prototype is the next task, based on v0.2 nodes and fixture-v1.1; no duplicate full click-through build. Reverify actual runtime, isolated branch/worktree, current repo instructions, dependency availability, exact allowed paths and controller isolation before code. No dependency installation, no real media or provider, no public deployment. Follow TDD for state behavior and plan T5 tests, add sample-step invariant, compact layout/state projection, explicit mode unavailability and route default-deny tests. Use actual browser if available for J1–J8 and fidelity; native UI qualification separate. Product Design full workflow requires Work/Codex host and has not been invoked/executed here. Native Figma links can be added only if they reduce needed prototype work. No new Codex root or user-side action for this design checkpoint. If mandatory local checks or actual browser unavailable, report exact blocker and request only the bounded executor task required.

**Open / deferred:** realistic synthetic media artwork and rich visual polish require a subsequent design or fixture asset decision; no actual frame thumbnails, hover decoding, reference image/video search or semantic performance claims. Full light-theme parity across every screen, density switching, fit/crop, arbitrary responsive sizing, real accessibility, persistence, resource measurements and protected routes not qualified. Aesthetic direction is a reversible prototype baseline, not final production sign-off. Conditional compare, additional renderer/cache/IPC, provider integration and editing remain held under prior authority. No license terms accepted or paid generation performed.

**Rulings:** use current Figma local components rather than another Product Design ideation campaign (preserves evidence; trade-off no independent design review); top nav over permanent rail (space advantage in current frames; reconsider if more destinations require it); five additive requested samples rather than invent measured local frames; choose dark and light design modes with system intent (full mode parity remains open); use text-based static controls, abstract mock swatches, no paid assets; select a reversible v0.2 baseline now (may require polish from actual prototype feedback). No repository product changes or scope expansion.

**Publication:** docs-only connector branch, remote readback required. Local worktree/sync, repository workspace verifier, Gitleaks, browser, runtime tests and independent reviewer NOT_RUN. Do not infer local certification from remote publication. Keep PR draft and all research/engineering branches unchanged. Next READY T5 after actual preflight.
