# VIP-UI-04 / D1 — Unified product brainstorming and decision register

**Date:** 2026-12-15. **Disposition:** D1_DESIGN_DIRECTION_RECONCILED / D2_FEASIBILITY_READY / FINAL_DESIGN_PENDING.  
**Authority:** Owner approved the Figma-first, continuously source-informed process and directed the Architect to begin. The ordinary reversible design recommendations below are Architect proposals; not individually confirmed Owner requirements. No implementation or operational release. Prior unified campaign remains stopped. Design PR #378 remains draft.

## 1. Source basis and truth

Read the [D0 baseline](https://github.com/Centaurioun/video-intelligence-pipeline/blob/49964b0cb8a418b5895d30d9e8abd4763fce03ff/docs/product-research/vip-ui-04/2026-12-15-VISUAL-MEDIA-EXPERIENCE-BASELINE-AND-DESIGN-PLAN.md). Live branch readback for main, final evidence, governance, and design PR head matched D0. Native source authority is frozen 2318ab0978d3137244e4f340daa6498453a07a7e, not main. Product and historical Figma/prototype unchanged.

Reopened original:
- [Frozen needs N01–N45](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/00-FROZEN-INITIAL-NEEDS.md), [final N01–N45 + R46 and inside-out journeys](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/02-FINAL-REQUIREMENTS-AND-JOURNEYS.md), and [C1–C9 / O-D1–O-D11](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/03-REFINEMENT-ACCEPTANCE-AND-OWNER-DECISIONS.md).
- [Frozen outside-in findings](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/01-INDEPENDENT-FINDINGS.md) and [revision/reuse ledger](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/02-SOURCE-EVIDENCE-AND-REUSE.md), [A–E adjudication](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8d01d53deb6760a5f33293f4996585f9fd328c77/docs/product-research/vip-ui-research-01/03-synthesis/CONSOLIDATED-A-E-ADJUDICATION-AND-QUALIFICATION.md) especially sections 5–7.
- [Original synthetic fixture journeys](https://github.com/Centaurioun/video-intelligence-pipeline/blob/1822c0a39b8c27e53c88936aa9a030288cba9a1a/docs/product-research/vip-ui-research-02/FIXTURE-CONTRACT.md#L716-L727), [v0.2 component handoff](https://github.com/Centaurioun/video-intelligence-pipeline/blob/ce9bd14eda03dd69fab67f48211870e4f8fdd20f/docs/product-research/vip-ui-research-02/COMPONENT-HANDOFF.md), [final operational receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/3c914d2e760be46a855ce36c493197def2b53920/docs/agent-runs/2026-12-14-vip-prob-g03-aggregate-loader-contract-001/FINAL-G03-D03-CLOSEOUT.md).
- Reopened final candidate PersonalLocalDiscoveryViews.swift 1–120, AdaptiveWorkspaceViews.swift 107–168, WorkspacePresentation.swift 151–187, preview_catalog.py 23–98, desktop_workspace.py 134–182. Verified text-first hit card, playback disable predicate, source thumbnail gap, existing layout/density limitations, six-offset synthetic preview, manifest/page scope and per-row digest check. This is static source evidence, not new runtime observation. Prior real indexing/search and 1/5/4 relevance spot-check remain executor-reported; not model quality certification.
- Superpowers brainstorming at 522986dabe61efd8bee711a6ffe30df679cf6195 reviewed. This document closes product brainstorming scope, not final design or implementation. D0 approved approach comparison retained. No independent reviewer dispatched. Builder perspective self-review included below.

## 2. Product promise, users and boundaries

Primary user is the Owner researching a large dance/ballet/music/performing-arts archive. Three daily jobs: **Browse** unfamiliar footage visually, **Discover** by natural-language description, **Inspect** the found moment and surrounding/source context to make a human decision. Collections retain references; maintenance keeps the catalog useful. No assumption of additional paying users, teams, online sync or multi-host deployment. Independent MCP clients are a first-class access path, not a competing application.

Goal: on an admitted corpus, user can locate recognizable video/moment candidates, see actual associated imagery, navigate temporally meaningful cached samples, distinguish a source from a moment, inspect safely and retain an attributable reference. An offline archive remains useful when cached material exists. Technical evidence remains accessible but not primary visual content. A model hit is not a guarantee of a correctly performed movement.

Anti-goals: attractive placeholder cards treated as finished media; automatic model inference on scrolling or hover; browse/search UI that shows only hashes; misleading full coverage, percentages or exact-cut labels; hidden provider fallback; invisible loss of selection or ranking; repeated indexing purely for thumbnails; edit timeline or media export. N40/N41/N45 remain parked; no new UI phase becomes a proxy for Gate promotion. H03 remains optional/unreleased.

## 3. Approaches and design decisions

D0 approach C (Figma-first, continuous technical feedback, no source implementation until approval) is Owner-selected. Preserve SwiftUI and Python shared core. No rewrite, duplicate controller, new database/model or renderer without demonstrated need.

Within that approach compare the historic designs:
- Catalog-only light table: excellent rapid recognition and offline browsing; weak for explicit search intent and fine inspection if used alone.
- Search-only discovery desk: strong AI/local query workflow; weak for open-ended browsing without query and longer contextual review.
- Always-visible research dashboard: strong selected-item context but crowds every other job, especially small windows.
- **Selected design direction (Architect proposal):** shared native shell, three task-led compositions (Gallery/Library, Discovery, Research), reversible Focus within Research. Preserve v0.2's separate destination, layout and presentation axes, optional inspector, and one active primary visual context. Top navigation retained as starting hypothesis, not immutable pixel layout. User controls workspace; AI never rearranges the interface. Reconsider only if actual Figma review demonstrates a task/navigation or space deficit.

### Decision ledger

| ID | Decision for D2/D3 | Reason and reconsideration |
|---|---|---|
| V01 | Media-first Library and Discover; real admitted thumbnail for available source/moment; explicit no-image fallback | Actual GUI results lacked visuals; don't make source thumbnail masquerade as result evidence |
| V02 | Source overview separate from candidate-local context | Whole-video samples answer what is in this recording; candidate samples answer what the result depicts. Neither implies continuous observation |
| V03 | Cover grid, chronological filmstrip and contact sheet as useful modes, not all simultaneously visible on every card | Compare scanability and density in Figma. Filmstrip scrolling/hover share sample semantics; distinct layouts for visual browsing vs inspecting. No fixed count yet |
| V04 | Hover scrubs cached ordered samples, not live decoding or automatic playback | Pointer entry is reversible presentation state. Keyboard focus/step equivalent, stable selected item, no hover audio or inference. Missing sample is not guessed/interpolated frame |
| V05 | Candidate cards carry recognizable source title, readable candidate interval, relevant preview and short action/status; detailed source/revision/PTS/score on demand | No similarity-score probability; no exact edit implication. Unavailable metadata not manufactured |
| V06 | Retain flat backend rank default for initial discovery exploration; reversible grouping by verified occurrence/revision, expand every raw hit | No reranking/merging distinct occurrences; transparent counts and stable selection. Test repeated choreography/long recordings before selecting permanent default |
| V07 | Research has selected visual, candidate strip, source overview and optional shortlist/inspector; compact view hides optional context behind explicit control | Reuse components and query snapshot; no parallel player per result or editing timeline. Compare side panel vs expanded canvas in Figma; static comparison optional |
| V08 | Explicit source viewing vs candidate inspection/seek; play only where separately eligible | Current binding_eligible=false blocks mounted Personal Local action. Do not weaken it. D2 designs a truthful source inspection and later measured-location path; no exact semantic seek or auto-open |
| V09 | Save local attributable reference only; preserve original result context and freshness | Existing POINT collection contract does not prove VIDEO_WINDOW save support. Design candidate-window reference requirements without minting POINT or exact edit selection |
| V10 | Last valid safe presentation restored where supported; otherwise Discover with Library immediately available; system theme starting default, explore dark/light and density | v0.2 preference. No automatic semantic submit, account restore/authorization or playback. Startup journey remains a visual test |
| V11 | Library metadata filter, direct local query, AI-assisted intent distinct | Explicit submit for expensive search. Turkish/French aliases and original query preserved. User sees effective intent/route if expanded. Keep AI-assisted priority and independent headless MCP, not a mandatory embedded chatbot or cloud requirement |
| V12 | Independent source presence, identity, index coverage/freshness, cache, runtime, AI/disclosure and per-action eligibility | A disconnected volume can still have useful images and results. No fake playback, hidden hydration, false complete counts, silent rebind/delete. Explain reason + safe next action |
| V13 | Guided root/catalog/index status, new/changed sources and restart/recovery; keep configuration contextual | Basic daily use needed; no watch daemon, full archive scan, job manager rewrite or new scheduler just for Figma |
| V14 | Separate derivative and semantic lifecycles; reuse existing prepared images only when admitted and mapped | D2 investigates retained frames, existing cache resolver, metadata, byte/pixel bounds, identity, cancellation. No per-card full hash/decode/model work; don't weaken verification at use |
| V15 | Keyboard-first equivalents, aspect fit, readable status independent of color, focus retention, motion controls | Existing labels not full accessibility evidence; design visible failure/empty/loading/stale cases and later test real journeys |
| V16 | Related moments, reference image/video, pose/audio, rich annotations/history, multi-source comparison remain conditional; no new required models | Preserve previously qualified routes; promote only concrete user benefit, compatible contract and separate approval |
| V17 | Keep existing raw exact evidence accessible in contextual Inspector/diagnostics; friendly daily navigation | Avoid diagnostic-first UI, no loss of evidence, separate visual rendering and inference from trust boundaries |
| V18 | User-facing acceptance based on completed jobs rather than package counts | First useful visual result, contextual inspection, retained selection, offline/error recovery and readable source evidence; later measured performance and genuine human usefulness. No invented pass thresholds |

V01–V18 are design decisions/recommendations, not 18 implementation tickets or proof of features. Final layout, sampling density, preview transport/cache format, model, pixel dimensions and implementation ownership remain open for D2–D5.

## 4. Complete historical requirement reconciliation

All 45 original needs plus R46 retained. Original priority/classification remains in immutable 01B. These new labels concern **this design work**, not removal of previously mandatory product outcomes:
- V = directly design visible experience in UI-04.
- F = preserve required foundation or qualification; reflect its states and trace feasibility, not automatically implement or rerun now.
- C = conditional/optional visible feature; only promote if justified.
- P = parked/historical/excluded (X constraints always preserved).
Status is a coarse static/receipt-informed assessment, not test result. D2 supplies exact producer/contract, cost and implementation disposition for required gaps.

| Need | D1 disposition | Current implication and target |
|---|---|---|
| N01 natural language | V | Real local query demonstrated as reported; visual candidates and recognizable moment evidence, not proof of useful relevance |
| N02 AI-assisted primary | F/V | Preserve supported external-agent path and explicit AI-assisted mode/availability; in-app chat not mandatory by default; no actual connection claimed |
| N03 local fallback | F/V | Existing actual local route demonstrated; UI and catalog remain usable without cloud/account when respective capabilities available |
| N04 independent MCP | F | Synthetic scope accepted; real capture missing. Keep GUI-independent access, not a duplicate UI; later qualified actual client journey |
| N05 shared core | F | Retain shared identity/query/index semantics and single native owner |
| N06 French/Turkish aliases | V/F | Preserve original intent, recognizable ambiguity/effective query; evidence of actual supported vocabulary to D2, no new translation/provider requirement |
| N07 query reformulation | F/V | Bounded expansion and provenance where available; no implicit expansion/extra query on hover or filtering |
| N08 ranking/diversity | V/F | Flat raw ranks plus reversible groups; no fake confidence or hidden dedup; real quality evaluation separate |
| N09 attributable candidate | V | Actual hit identity fields present; friendly label, image, readable time and exact details needed |
| N10 native timing | F | Non-negotiable rational PTS/stream, semantic candidate versus measured sample and exact edit distinct |
| N11 visual library | V | Card placeholder and manifest catalog exist; real source thumbnails, metadata and overview required |
| N12 contact sheet | V | Existing synthetic 3x2 six-offset derivative, not whole-source coverage; design duration-spread admitted overview |
| N13 filmstrip | V | Existing static 6x1 composite; ordered source and candidate-local strips needed |
| N14 cached hover | V | No demonstrated per-hit cached scrub contract; explicit step/keyboard and bounded sample retrieval |
| N15 original playback/seek | V/F | Current aggregate deny, prior actual playback unqualified; separate identity/eligibility/source viewing and verified navigation |
| N16 offline browsing | V | Independent cache/source states exist; actual real disconnected-volume UX unqualified; design source absent/cache present/missing |
| N17 independent availability | V/F | Truthful state matrix and safe disabled reasons; no inferred deletion |
| N18 durable moments | V/F | Existing collection/POINT path; design attributable candidate references without falsely upgrading window save authority |
| N19 roots/new/changed | V/F | Catalog and status only/synthetic management; guided local root/explicit scan design, no daemon decision |
| N20 quality-first indexing | F | Preserve separate quality-first search evaluation; no fixed sample density or new model |
| N21 versioned multi-scale | F | Compatibility and generation invariants; no mixed profiles or broad rebuild for visual UX |
| N22 preview/analysis separate | V/F | Existing synthetic derivative foundation; independent real image lifecycle and admitted sample mapping |
| N23 reuse/resume | F/V | Existing bounded reuse evidence; show actual progress/recovery, do not claim full incremental workflow |
| N24 coverage/progress | V | Current page/manifest counts must not represent archive-wide coverage; clear pending/stale/failure |
| N25 supported AI connection | V/F | Status/local fallback design; actual supported account/client/provider and disclosure grant separately resolved |
| N26 read-only agent authority | F | No external arbitrary media/file/shell/write, preserve bounded MCP contracts |
| N27 custody | F | No private frame/path/metadata disclosure by default; local-first, explicit external permission |
| N28 immutable source | F | Distinguish occurrence/revision/byte identity from path/labels; no automatic mutation |
| N29 evidence vs availability | F/V | Match score and evidence classes not semantic certainty; missing preview not negative match |
| N30 accessibility | V | Keyboard/focus/status/readable labels, reduced motion and non-hover controls; actual VoiceOver later |
| N31 responsive bounded work | F/V | Static per-row digest/serialized transport risk; evaluate lazy/cached and cancellation, measure later not invented promise |
| N32 return context | V | Preserve query, result origin, selection, scroll and focus safely; durable search history optional |
| N33 metadata/filter scope | V | Page-local filter not archive-wide search; admitted fields/known unknown counts required |
| N34 recovery | V | Actionable reason and retained work, not developer-only configuration or unsafe retry |
| N35 related/image search | C | Preserve existing compatible routes; no unsupported UI affordance, new modality nonblocking |
| N36 reference-video | C | Historical conditional route; not a visual completion prerequisite |
| N37 pose/geometry | C | Supporting evidence only when admitted and useful; no fabricated movement classification |
| N38 progressive disclosure | V | Move technical labels from dominant card to details while retaining actual evidence |
| N39 portable result-data | C | Independent client and local collections first; potential scoped import/export of references only, no media |
| N40 editing/export/QC | P | Explicitly deferred by Owner; preserve code/history |
| N41 model/training/providers | P | Separate measured need and authorization, not design dependency |
| N42 destructive/egress bypass | F | Hard prohibitions remain, no hidden uploads/deletes/quota bypass |
| N43 resource controls | C/F | Internal safe bounds required; user-facing quota/advanced pause/resume only useful measured need |
| N44 real usefulness | F | Required product acceptance later; current qualitative results insufficient; rights/criteria/judgments separate |
| N45 historical CLI/Reels | P | Superseded as current finish line; no new denominator |
| R46 completion-first | F | No optional expansion as blocker; explicit user job + evidence for each change |

## 5. Matched user journeys and Figma exploration brief

Historical inside-out J1–J6 and synthetic fixture J1–J8 are different ID namespaces; do not overwrite either. Use IO-J and F-J below. New journey IDs are design reference labels, not execution packages.

| UI04 journey | User goal and expected behavior | Historical coverage / key needs |
|---|---|---|
| U1 Visual browse | Library source cards, recognizable name/duration where admitted, cover/grid, alternate filmstrip/contact sheet, metadata filter, select and inspect overview. Scrolling or filtering is not inference. Cache offline still works if available | IO-J2 / F-J1; N11–14,16–17,22,30–33,38 |
| U2 Find moment | Explicit query, supported local/AI-assisted route and scope, visual ranked moment cards. One query can have multiple windows in one source. Group/ungroup without changing raw rank; missing preview retains truthful metadata | IO-J1 / F-J2,J3,J8; N01–10,25,29,32 |
| U3 Inspect moment/source | Selected candidate large visual and local ordered samples, source overview and neighboring context. Pointer/keyboard scrub; original playback and measured seek only if eligible; explain unavailable action | IO-J1,J2 / F-J4,J7; N09–17,22,30,38 |
| U4 Save and return | Eligible durable source-attributed reference to named local collection; reopen with context, return to original query/rank/selection. Stale action does not erase historical reference | IO-J5 / F-J5; N18,28–29,32 |
| U5 Archive lifecycle | Select scope, see known sources/index/preview independent counts, new/changed/pending/failure, resume where admitted. Disk disconnected/reattached distinct from delete | IO-J4,J6 / F-J1,J6; N16–17,19–24,28,34 |
| U6 Independent AI | Client may search with GUI closed where qualified; supported read-only connection and disclosure status. Desktop remains useful if AI disconnected. No hidden provider or media upload | IO-J3,J6 / F-J8; N02–07,25–27 |
| U7 Recover/access | No result vs partial scope, pending image, stale/corrupt/no cache, changed identity, runtime absent, unsupported playback, keyboard-only, focus, small window, reduced motion, accessible reasons; retain prior valid context safely | IO-J6 / F-J6,J7,J8; N17,24,29–34 |

### Proposed visible hierarchy to explore, not a final visual specification

- Shared top navigation remains Library / Discover / Collections / Index & System / Settings. Navigation chooses job, not retrieval authority. Layout choice Gallery / Discovery / Research and optional Focus controls composition; no artificial second application.
- Library: filter, view mode, density and count scope; visible source thumbnails or selected cover/strip; optional source Inspector. Long and short videos, portrait/4:3/16:9, blackouts, repeated choreography and missing images.
- Discover: deliberate query and route/scope; status and flat/group control; visual result grid or compact visual list; source label and readable candidate range, no fake match percentage. Selected hit opens Research/Inspector without another search.
- Research: result shortlist (collapsible), selected image/eligible source viewing, candidate-local sample strip with step and horizontal scroll, whole-source overview with selected region marker only if mapping available, contextual details/save. Compact and Focus variants keep necessary eligibility/status reachable. Read-only context bar, not trim/track/edit/export timeline.
- Collections and Index/System: visual references where available, truthful lifecycle and actionable state; settings for local roots and supported connection. No dev-only form required for everyday task by design. Exact source identity/policy/diagnostics accessible in context, not foreground chrome.

Use coherent synthetic fixtures: same fictional sources, candidate identities and order across alternatives, no real archive upload. Reuse prior fixture-v1.1 where suitable; create a separately labeled additive scenario set only if necessary. Synthetic media appearance must be explicitly synthetic; no fake measured frame evidence. Design actual attractive visual content, not only abstract swatches, subject to available authorized assets. Do not create a second browser prototype unless it resolves a material interaction question that static Figma cannot.

## 6. Reuse conclusions and unresolved choices

Outside-in findings retained as historical evidence, not rebenchmarked today. Video Hub App: offline cover/gallery, ordered frames and cached pointer scrub; NeoFinder: source disconnected and cached catalog; TwelveLabs/Jumper: visual candidate-to-source drill-down, not cloud/default or timestamp precision; Premiere: reusable analysis and useful source context, not editor or proprietary representation adoption; FiftyOne: bounded visible image lifecycle; Mosaic: cancellable derivatives and geometry; VideoSeek/VDF: grouping/cache behavior as reference, license constraints; FrameScout: explicit query conditions/evidence, not timing arithmetic. Verify actual upstream licenses/dependencies before any code reuse. No source import this turn.

| Historical unresolved decision | D1 treatment |
|---|---|
| O-D1 practical usefulness | Use U1–U7 to design; later representative tasks, corpus rights, independent judgments and tolerance require explicit qualified protocol |
| O-D2 AI client vs in-app | Keep AI-assisted and direct local, independent external workflow first; no mandatory embedded conversational UI, account/provider claim or change |
| O-D3 storage/host | Design existing macOS native and offline volumes; topology and actual archive inventory unverified; no new cross-platform target |
| O-D4 fields/granularity/language | Propose recognizable labels, measured duration/geometry where admitted, metadata scope and raw/grouped toggles, preserve original query/aliases. Field producer unresolved |
| O-D5 sampling/indexing/resource | D2 compares independent derivatives and existing retained frames; no fixed sample count, cache budget, watch daemon or measured latency threshold |
| O-D6 playback | Preserve EX-152 prior bounded ordinary macOS disposition without extending it; new actual playback/seek needs exact route, identity and authority; source-viewing vs candidate eligibility distinct |
| O-D7 client disclosure | Default no private media and minimal permitted structured projection; external policy remains separate |
| O-D8 collections | Simple local durable source-attributed references first; optional notes/tags/export later; exact window contract unresolved |
| O-D9 modalities | Conditional, no new mandatory model or modality |
| O-D10 framework | Existing native implementation preferred; targeted measured replacement only, no rewrite |
| O-D11 accessibility/latency | Keyboard-equivalent, visible focus, system preferences; actual latency/memory thresholds later with baseline and workload |

No additional Owner question is essential for starting D2 and reversible Figma exploration; Owner can correct all proposals, and final D5 approval remains required. This does not resolve unknown local assets, rights or performance by assumption.

## 7. Six-pass D1 self-review and next evidence

1. Scope: N11–N18 already required; do not reframe visual discovery as optional polish. Preserve required dual access, quality and indexing outcomes without restarting their operational campaign.
2. Truth: static source shows missing image presentation and real data contracts; historical GUI output not current screenshot; exact 46-ID and two journey namespaces preserved.
3. Alternatives: choose combined adaptive shell over isolated single-task UI or permanently dense research; retain reversible grouping and user choice. Final layout remains design exploration.
4. Dependencies: candidate previews are distinct from source cache; thumbnails not same as embeddings. Treat current 40 KiB composite and 65,536-byte Bridge constraint as design inputs, not expanded budgets. D2 tests feasibility by source readback; no unverified local frame reuse.
5. Failure/access: retain query, stale/busy ownership, unavailable source/cache/runtime, and independent play/save eligibility. Prevent visual UX from upgrading trust or temporal evidence; keyboard equivalent.
6. Executability: U1–U7 + V01–V18 and 46-ID crosswalk produce D2 trace and D3 brief, not final specs or source tasks. Preserve v0.2 and prior campaign. No fake independent reviewer or Figma execution claimed. Builder perspective: primary missing pieces are concrete metadata/preview contract, usable cache path, source/window action semantics, full scope counts and lifecycle constraints; do not freeze pixel design as if these were solved.

**D2 next:** read-only contract map for source label/duration/aspect and scope, retained frame/derivative identity and provenance, thumbnail/contact sheet/filmstrip/scrub data path, independent cache/semantic lifecycles, image byte/pixel budgets and visible-item requests, selection/identity/stale response ownership, source inspection/play and collections, preferences/accessibility. Compare minimal additive routes versus existing cache reuse; mark unknown local facts NOT_OBSERVED. D2 minimum viable feasibility findings unlock D3 visual design; no need to wait for speculative implementation architecture or rerun previous model tests.

Publication via private connector-only docs PR #378. No local workspace verifier, Gitleaks, native execution or independent reviewer in this turn; verify document blob, commit parent/diff, branch/PR parity and unchanged main/product after write. No product source, Figma, model, media, Gate or operational changes. This is a design requirements register, not final D5 approval and not a Codex packet.

```yaml
phase: VIP-UI-04
D0: COMPLETED_REMOTE_DOCS
D1: RECONCILED_DESIGN_DIRECTION
D2: NEXT
D3: PENDING_MINIMUM_FEASIBILITY
D4: PENDING_ACTUAL_DESIGN_REFINEMENT
final_design_approval: PENDING
implementation_authorized: false
codex_activation: HELD
new_queries: 0
figma_edit: false
main_merge: false
```
