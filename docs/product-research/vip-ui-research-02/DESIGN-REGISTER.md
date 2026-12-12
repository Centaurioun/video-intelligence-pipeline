# VIP-UI-02 — T2 editable Figma concept checkpoint v0.1

**State:** T1 fixture frozen; T2 initial static concept comparison delivered; T3 adjudication pending. No implementation or operational qualification.
**Plan:** `EXECUTION-PLAN.md` at 9b14f05501fdcfa3d83b8c68a546e9eef25294b0.
**Fixture:** `FIXTURE-CONTRACT.md` at 1822c0a39b8c27e53c88936aa9a030288cba9a1a, blob 2ed075c87547de74cd3d0b679cb564607a5a222b.
**Figma:** [VIP — Adaptive Workspace / UI-02](https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q), file key eHIFbQvyNcGJhKP4lXfD3Q. Saved Figma version `2432179065308410772` (VIP UI-02 · T2 concept checkpoint v0.1).
**Owner:** Architect inline design lane; no additional agent dispatched.

## Pages and editable foundations

| Page | ID | State |
|---|---|---|
| 00 Brief & References | 0:1 | Editable brief 1:12 |
| 01 Concepts | 1:7 | 13 editable concept frames |
| 02 Foundations & Components | 1:8 | Preliminary component/token library |
| 03 Workspaces | 1:9 | Reserved for converged design |
| 04 States & Flows | 1:10 | Reserved for interaction/failure cases |
| 05 Prototype & Handoff | 1:11 | Reserved |

Nine main components (four aspect/missing-preview media-card variants, full result row, compact result row, navigation, action, sample); component set 2:41. Color variable collection VariableCollectionId:2:2, ten semantic variables, dark exploration mode. Shared instances remain editable. Font Inter, confirmed available and used throughout. SF Pro was listed but font loading was rejected because the Apple agreement was not accepted; failed call rolled back and blank canvas was verified. Ruling: choose Inter for exploration rather than require Owner interaction or accept terms on their behalf. Native typography not decided. No paid image generation, actual archive imagery, proprietary UI-kit import or external asset import. Synthetic swatches deliberately communicate aspect, missing or historical preview, not observed frames.

## Comparable concepts and node register

All frames 1440 × 900. Same fixture and scenario semantics.

| Frame | Node | Scenario |
|---|---|---|
| A Overview | 3:2 | Full catalog, 6 sources, aspect-aware grid |
| A J1 | 5:118 | Metadata-only Stage filter, offline source |
| A J2 | 5:245 | Flat semantic mock hits, visual gallery |
| A J3 | 5:409 | Source grouping with expanded raw ranks |
| A J4 | 5:560 | Denied window, separate source-level overview |
| B J1 | 5:696 | Offline catalog within rail |
| B J2 | 3:89 | Search-first, raw ranked list and selected source preview |
| B J3 | 5:844 | Grouped search list |
| B J4 | 5:1016 | Denied window in discovery layout |
| C J1 | 5:1173 | Catalog with research shortlist |
| C J2 | 5:1313 | Query + ranked shortlist + source context |
| C J3 | 5:1487 | Grouped shortlist + retained source context |
| C J4 | 3:194 | Denied window and six source-level requested sample positions |

Node URLs use https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q?node-id= followed by the node ID with colon replaced by hyphen.

## Verification and correction receipts

- Figma readback: 13/13 frames at 1440×900, 170 component instances, all Inter, all explicitly synthetic. Checked relevant direct panel-child bounds: no detected overflow. This is bounded structural verification, not a general proof of responsive layout or text accessibility.
- Actual rendered screenshots reviewed for all 13 concept frames (A Overview before final selection-outline change; the other frames after creation; B J2, A/B J3 and C J4 after relevant repairs). Screenshots are viewable in the saved design; no transient screenshot URLs or actual media published.
- B J2 last result originally collided with the footer: reduced padding and vertical gaps, verified all six rows visible. Selected source/result outline added. Preview mat geometry corrected to preserve 16:9; 4:3 and portrait examples shown. AI disconnected changed from action-like control to static warning; affected result status colors changed from success-like accent to warning. Verified corrected render.
- Three J1 frames show two title matches, retained offline S02 with cached preview and changed S05 with historical cache. Three J2 presentations retain six ranked hits. Three J3 presentations show four source groups, retain ranks 1/3/5 within S01. Three J4 frames show approximate H03 candidate interval; no measured PTS, original playback or save implied. Coarse source sample positions are requested offsets only. H01 fixture point 02:23.702 is synthetic rational arithmetic.
- No real image retrieval, semantic inference, decoded preview, runtime, keyboard interaction, collection persistence, measured performance, accessibility audit, or live backend use. Controls are static Figma designs, not a runnable or native prototype.
- Scope limitation: J4 shows the unavailable candidate and coarse source overview; candidate-local available sample navigation is not yet demonstrated. J5–J8 distinct state/interaction frames, explicit mode-switch/fallback journey, narrow/wide responsive checks, richer media visual language and prototype behavior are pending. Do not claim T2 comprehensive acceptance or T3 selection is finalized. No separate formal independent reviewer.

## Provisional design reasoning (input to T3, not locked)

A is stronger for visual archive scanning and flat visual search, but its top navigation and persistent inspector reduce useful space on compact windows. B provides a clear deliberate query and raw rank ordering, but a list without a thumbnail per hit underuses the visual medium; left rail plus inspector may be expensive in narrow layouts. C best preserves shortlist and source-level context during research; its library state duplicates list and grid and its 3-column shell is not ideal for simple browsing. Common dark palette deliberately controls visual variation during layout comparison; it is not a final visual identity.

Provisional preference: shared shell and navigation, A's media-first catalog and visual result grid, B's explicit intent/scope and optional ranked list, C's context-oriented research composition, optional collapsible inspector. Do not create three independent applications. Keep the rail/top navigation decision open until the state and width variants are inspected. Promote no optional features or model/cache technology. This is a reversible design judgment under delegated authority.

## Next frontier

T3: compare the remaining J5–J8 state cases, candidate-local requested offsets (versioned fixture amendment if required), compact/wide layout and visual hierarchy; adjudicate one baseline and preserve rejected alternatives. Then T4 shared components and workspace contract. No Codex or additional chat needed for current visual design frontier. No production implementation, real archive, model, provider, Gate promotion, merge or canonical handoff change authorized.

## Publication limitations

Connector-only docs checkpoint on existing draft PR #346. Repository workspace verifier and full secret audit NOT_RUN; no local workspace access. Direct remote readback and bounded document inspection only. The Figma file is a separate editable design artifact; saving its version is not a Git merge or software qualification. Preserve all existing research/engineering refs.
