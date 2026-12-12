# VIP-UI-RESEARCH-01B — frozen initial needs catalog (F0)

Date: 2026-12-12. Research baseline: `8b726fdb38835b808deddf6a654b22575abb3889` (canonical main at opening). Status: INITIAL NEEDS FROZEN BEFORE DETAILED GUI SOURCE INSPECTION. Not a product design approval, task grant or implementation certification. Preserve this file unchanged; later reconciliation must use these IDs, record deltas and leave rejected alternatives recoverable.

## Method and source hierarchy

Owner's current assignment (O0) is authoritative for research scope; the recovered conversation excerpts below are retrieval summaries, not authenticated verbatim transcripts. Current Owner-approved product records are stronger than historical AI proposals. No competitor research, parallel 01A assignment/results/PR, UI implementation, Figma artifacts, or outside-source reuse review used to derive F0. Historical product names in approved records have no normative force for visual design. The uploaded historical charter is orientation, superseded for current scope. All repo links use the opening SHA.

- O0: 2026-12-12 current Owner assignment, independent Inside-Out investigation, local/offline, independent AI clients, source-attributed discovery, availability, accessibility, recovery and resource efficiency; no framework selection, no real execution.
- O1: recovered Owner message summary 2026-11-30 22:15:09 UTC: AI-first/MCP-centered, direct Codex use, GUI optional for agent use, offline/local fallback, discovery rather than editing, collections, contact sheets, filmstrips, hover scrubbing. Full original transcript/link not available in retrieval.
- O2: recovered Owner message summary 2026-11-30 22:29:17 UTC: maximum useful retrieval quality over initial indexing time, willing to consider 0.5/0.25/0.1 s sampling and multi-scale indexing, previews independent of embeddings. Illustrations not fixed settings.
- O3: recovered Owner message summary 2026-11-30 22:33:07 UTC: preserve automatic editing/montage/video generation work but defer it out of active scope.
- O4: recovered Owner message summary 2026-11-05 21:46:25 UTC: earlier engineering closure criterion was CLI real video with useful content/time results, not UI/benchmark/optimization. Superseded as *full product* finish line by current dual-surface discovery direction; evidence of preference for practical results over endless engineering.
- O5: recovered Owner message summary 2026-12-01 19:59:21 UTC: interest in EG2, pose evidence, multiple AI clients, and separate fine-tuning experimentation; not standing execution authority or a mandatory UI feature. No raw transcripts or conversation URLs available.
- S1: [Owner-approved consolidated direction](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), §§1–10, especially §§1,3–8.
- S2: [PRODUCT](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/PRODUCT.md), current scope, users, capabilities, success.
- S3: [current charter](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/00_PROJECT_CHARTER.md), mission/invariants/gates.
- S4: [ADR-0004](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md), historical 2026-11-22 outcome and prospective AI-review protocol; superseded only as to current product purpose.
- S5: [handoff](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/01_CURRENT_STATE_AND_HANDOFF.md), terminal R192 and historical records, used for authority boundaries only at this stage.
- S6: [AGENTS](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/AGENTS.md), evidence, timing, custody and authority rules.
- M1: [Superpowers brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md), retrieved blob 742286abdee17f63de7dde95b3e665ab0ebea124; context, goals/non-goals/anti-goals, real alternatives, distinguish human decisions from researcher proposals; research publication is expressly requested, no implementation transition.

Classification: E = explicit Owner statement recovered/current instruction, corroborated where possible; A = Owner-approved repository direction (not necessarily Owner's verbatim choice of implementation detail); I = inferred user need; P = proposed opportunity; H = historical/superseded; X = prohibited by governing invariant; D = deferred. Separate future implementation status axis (not assigned at F0). Prior AI-generated plans/specs do not independently establish Owner approval of each detail.

## User and jobs before screens

Confirmed first user: Owner, editorial researcher searching a large dance/ballet/music/performing-arts archive, target ~400 hours (not observed deployed coverage). Adjacent roles (archive custodian, another researcher/editor) hypotheses only. The Owner wants to find actual useful moments rather than manually watch hours, inspect enough surrounding context to decide whether to use them, recover the original source and location, and keep selected references. AI is normally the research partner, not the custodian or final judge. Without AI, the local catalog/search remains useful. A second mode is browsing without a known query. A third is maintenance when files arrive/change or storage disappears. The headless client should work even if no desktop is open. A job is successful when the user can locate a useful moment, assess it, and get back to the source; producing media is not necessary.

## F0 catalog

Placement codes are provisional research recommendations, not Owner-approved screen layouts: Everyday (EVD), Context (CTX), Settings (SET), Advanced diagnostics (ADV), Internal (INT), Deferred/rejected (DEF). P0 = candidate practical completion requirement; P1 = important but scope/order requires confirmation; P2 = optional future opportunity. H/X/D rows are excluded from completion. Every acceptance statement is a proposed observable outcome, not a performed test.

| ID | Class / sources | User outcome / need | Candidate priority / placement | Observable acceptance |
|---|---|---|---|---|
| N01 | E+A O1 S1§1 S2 | Describe a scene, movement, formation, object, setting or useful moment in open natural language | P0 EVD | Useful video and moment results, beyond predefined labels |
| N02 | E+A O1 S1§3–4 | AI-assisted research primary when available | P0 EVD | Intent and constraints preserved; grounded result, uncertainty |
| N03 | E+A O1 S1§1,3 | Direct local search without AI/account/network | P0 EVD | Same local index accessible in an offline/disconnected-AI session |
| N04 | E+A O1 S1§3 | Independent headless MCP access for Codex/compatible clients | P0 CTX/SET | Search works with GUI closed; bounded read-only result |
| N05 | A S1§3 S2 | One shared authoritative discovery core | P0 INT | Same query/profile/snapshot semantics across surfaces |
| N06 | A S1§4 | French terms and Turkish/phonetic aliases; accent/case tolerance | P0 EVD/CTX | Original input retained, ambiguous terms not silently substituted |
| N07 | A S1§4 | AI may reformulate into descriptive English, bounded complementary queries | P0 INT/CTX | Strict intent not silently broadened; query lineage inspectable |
| N08 | A S1§4 | Useful ranking, diversity, uncertainty and abstention | P0 EVD | Deduplication does not hide distinct useful occurrences; no fake precision |
| N09 | A S1§4,7–8 S3 | Each result attributable to original source and temporal candidate | P0 EVD/CTX | Stable source occurrence/revision, range and basis retrievable |
| N10 | X S1§8 S3 S6 | Native temporal truth; do not promote semantic timestamps or nominal-FPS arithmetic | P0 INT/CTX | Candidate and measured location distinct, including VFR |
| N11 | A S1§7 S2 | Browse visual library without AI | P0 EVD | Find known/unknown footage visually and through metadata |
| N12 | E+A O1 S1§6 | Whole-video contact sheet overview | P0 CTX | Compact chronological duration-spread samples, not continuous-motion claim |
| N13 | E+A O1 S1§6 | Whole-source/match filmstrip | P0 CTX | Ordered frames and meaningful time labels |
| N14 | E+A O1 S1§6 | Cached hover scrubbing | P0 EVD/CTX | Available cached preview responds without live decode; keyboard equivalent |
| N15 | A S1§7 | Play/seek original at candidate | P0 CTX | Correct source/revision, seek semantics explicit; unavailable states honest |
| N16 | A S1§6–7 | Offline source-disk browsing from cache and index | P0 EVD | Detach disk: index/cached visuals remain; no delete inference |
| N17 | A S1§7 | Missing preview and missing source separately visible | P0 EVD/CTX | Indexed evidence survives; no fabricated visual or playback |
| N18 | E+A O1 S1§7 | Save source-attributed moments in collections | P0 EVD | Reopen later with same source reference and candidate evidence |
| N19 | A S1§7 | Select/watch folders and discover new/changed files | P0 CTX/SET | Explicit scan scope, changed/new status, no unintended media work |
| N20 | E+A O2 S1§5 | Favor measured search quality over initial build speed | P0 INT/SET | Candidate profile utility demonstrated; elapsed time not sole optimization |
| N21 | E+A O2 S1§5 | Multi-scale, independently versioned representations | P0 INT/ADV | Coexisting compatible profiles; no silent cross-space mixing |
| N22 | E+A O2 S1§6 | Separate analysis and preview sampling | P0 INT | Overview independent of analysis density; cache provenance |
| N23 | A S1§5–7 | Incremental reuse and resumable jobs | P0 CTX/INT | Unchanged sources reused; interruption/restart does not duplicate or corrupt |
| N24 | A S1§7 | Visible index coverage/status and actionable failures | P0 EVD/CTX | Partial/stale index distinguished from complete; next recovery action |
| N25 | A S1§3,7 | Supported AI account connection and explicit fallback | P0 SET/CTX | Disconnected/limit/error identified; direct search remains available |
| N26 | X S1§3,8 S6 | Bounded read-only agents; separate mutation authority | P0 INT/SET | No arbitrary shell/filesystem, path or credential exposure |
| N27 | X S1§3,8 S6 | Local custody, no implicit protected-data egress | P0 INT/CTX | Specific disclosure grant; no silent upload/materialization |
| N28 | X S3 S6 | Immutable original, identity distinct from path/provider IDs | P0 INT | Rename/move/offline cannot authorize deletion or stale binding |
| N29 | X S3 S6 | Evidence classes/availability distinct | P0 INT/CTX | Measured location does not mean semantic truth; no fake observed claim |
| N30 | A S1§7 O0 | Keyboard equivalent, focus, non-color-only state, accessible media controls | P0 EVD/CTX | Essential workflow works without mouse/hover |
| N31 | I O0 S1§5–7 | Fast responsive browsing/search with bounded background work | P0 INT/CTX | Cold/warm responsiveness and memory/disk measured separately; cancellation |
| N32 | I O0 S1§7 | Return to search context when inspecting a result | P1 EVD | Query, selection and scroll survive back-navigation |
| N33 | I S1§3–4,7 | Structured metadata filters and explainable coverage | P0 EVD/CTX | Filters apply to intended scope; unknown metadata distinct from negative |
| N34 | I O0 S1§3,7 | Clear recovery guidance for offline volume, stale index, failed job | P0 CTX | Retry/reconnect/rebuild options proportionate; no destructive default |
| N35 | P S1§3 | Similar moment/video or reference-image search | P1 CTX | Evidence-backed compatible modality; explicit unsupported state |
| N36 | P S1§3 | Reference-video search | P2 DEF until qualified | Real temporal relevance and capability qualified |
| N37 | P S1§3–4 | Supporting pose/geometry detail where useful | P1 CTX/ADV | Visibility/limitations and uncertainty, not definitive dance labels |
| N38 | I S1§4–5,7 | Hide raw scores, model IDs, PTS internals unless needed | P0 ADV/INT | Everyday evidence is legible; inspect exact details on demand |
| N39 | P O0 S1§1,8 | Portable source-attributed result handoff (data, not media export) | P1 CTX | Reopenable reference manifest; no edited media creation |
| N40 | D E+A O3 S1§1 S4 | Automated clipping, montage, rough cuts, Reels, timeline/edit plans, NLE/export/QC | DEF | Preserved but excluded; reopen only via explicit Owner decision |
| N41 | D A S1§1,5 O5 | Model training/acquisition/provider experiments | DEF | Separate measured deficit, rights and grant; not necessary to ship discovery |
| N42 | X S1§3,6,8 | No automatic source deletion, provider sharing or quota bypass | DEF/INT | Fail closed; no destructive shortcut |
| N43 | P O0 S1§5–7 | Resource preferences, preview cache quota, pause/restart | P1 SET/CTX | Measured resource use; safe bounded recovery without evicting canonical data |
| N44 | I S1§8 S3 | Real useful retrieval is required for product completion, not synthetic pass alone | P0 validation | Authorized representative user tasks, honest denominator/uncertainty |
| N45 | H O4 S4 | Historic CLI closure and human-editable Reels objective | DEF as current finish line | Retain old evidence, do not revive old denominator |

## Workflow sketches (no layout commitment)

A. Natural-language question → choose local or AI-assisted route (AI normally) → ranked moment/source results → inspect cached context → original playback if present → save/continue research. B. Browse library → filter → inspect overview/filmstrip → choose moment → save reference. C. Independent client → bounded local tools → source-attributed structured findings → optional local inspection; GUI closed is valid. D. Disk absent → continue cached research → reconnect/revalidate original before playback; no destructive action. E. Add/change sources → preview index coverage → controlled indexing with progress/recovery → search new generation. F. Failure → clear reason and retained work → local fallback or explicitly authorized remedy.

## Approaches and hypotheses, not design rulings

1. Task-led discovery workspace with direct search/browse and context-sensitive inspection (preferred research hypothesis).
2. Separate equal-weight surfaces for archive, search, collections and index management (can be useful if maintenance frequency warrants; avoid exposing pipeline complexity).
3. Agent-only interface: insufficient for required independent visual browsing. Desktop-only: violates independent headless access. Cloud-only: violates local fallback/custody. Universal engineering console: burdens the Owner with mechanisms rather than outcomes. Editing-first: superseded.
No selection of toolkit, specific layout, model profile, preview density, authentication transport, database, or product implementation. Owner decision after evidence reconciliation; no writing-plans or implementation.

## F0 open questions

Primary host OS(s), archive storage topology and actual inventory size; preferred in-app vs external AI balance, supported accounts and remote data policy; expected result granularity and default grouped/diverse view; language/aliases and relevant search examples; collections persistence/share/export data; preview density/storage budget and keyboard needs; actual minimum quality/latency/coverage targets, rights-cleared representative corpus and evaluation authority. Do not invent answers. No current GUI code examined in detail; F0 remains immutable even if later evidence contradicts feasibility.
