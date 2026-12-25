# 02 — Final requirements catalog and user journeys

Status: research recommendations, **not Owner sign-off or implementation plan**. Read [F0](00-FROZEN-INITIAL-NEEDS.md) and [evidence register](01-REPOSITORY-EVIDENCE.md). IDs remain traceable to F0; R46 records the Dec 8 completion-first policy without rewriting F0. Requirement origin and implementation maturity are independent axes.

## 1. Prioritization and maturity legend

Origin: E explicit Owner (current statement or retrieved historical summary); A recorded Owner-approved direction; I inference; P proposed opportunity; X invariant/prohibited action; D deferred; H historical. E+A does not mean every implementation detail was spoken verbatim. Requirements in F0 retain their original origin; no inferred or proposed item is promoted to Owner requirement. All presentation placement and acceptance criteria below are researcher recommendations unless the approved documents specify the outcome.

Maturity at inspected snapshots: C = source-verified canonical component; S = source-verified engineering implementation (not merged); Q = relevant previous synthetic qualification or acceptance recorded, not independently rerun; P = partial implementation/coverage; U = unavailable in inspected product route; B = held/blocked by evidence or authority; N = NOT_OBSERVED; D = intentionally deferred. C/S/Q may coexist; none proves a real qualified end-user experience. U means a specific audited capability missing/explicitly unavailable, not exhaustive proof no code exists anywhere. Operational acceptance is unestablished for the full product. No UI framework selected.

Placement: everyday (E), contextual (C), settings (S), advanced diagnostics (A), internal (I), defer/reject (D). Priorities: M = necessary existing approved journey/invariant, or inferred direct consequence with specific observed gap; K = conditional/needs Owner confirmation or measured deficit; D = deferred/rejected. No new work authorized by M. For every row below, acceptance still to be demonstrated unless explicitly limited to source evidence.

## 2. Final matrix — every frozen ID reconciled

| ID / origin | Final user-facing need or invariant | Evidence / current status | Priority / placement | Smallest remaining acceptance gap / decision |
|---|---|---|---|---|
| N01 E+A | Open-vocabulary natural-language video/moment discovery | C B06; S E01/U01; Q limited synthetic; B real utility | M E | Authorized representative real task finds useful source and moment; not only label lookup |
| N02 E+A | AI-assisted primary mode, clearly distinguished from local retrieval | A B01; S E03/E05; P/U U03 in-app agent/account | M E | Supported client can reason over grounded local results; clarify in-app requirement O-D2 |
| N03 E+A | Local direct search independent of cloud/account | C B06; S U01; B R03/R04 current actual runtime | M E | Same local index in qualified offline session; no forced cloud |
| N04 E+A | Independent MCP with GUI closed | S E03; Q R02 conditional synthetic stdio | M C/S | Supported external client setup and real-qualified bounded read-only workflow; no GUI dependency |
| N05 A | Shared discovery core / identity semantics | S E01/E03/E04; Q T01 assertions + B04/B05 recorded acceptance | M I | Parity on exact generation/config for same comparable query; not duplicate client ranking implementations |
| N06 A | Original input and French/Turkish alias/ambiguity handling | S E05; P U03 hybrid metadata | M E/C | User can confirm ambiguity without losing intent; unknown terms searchable; expert catalog validation separate |
| N07 A | Bounded agent query reformulation and provenance | S E05 max fanout, lineage; P actual AI integration | M I/C | Preserve original and strict constraints, show explanation when expanded; no mandatory translation/embedding averaging |
| N08 A | Useful, diverse ranking and clear uncertainty/abstention | S E01/E05; P U01/U04; N real quality | M E | Rank utility and duplicate-window burden measured; do not claim probability or exhaustive recall |
| N09 A | Source-attributed visual candidate and human-readable location | C B06; S E01/U02/U06; P raw IDs and absent actions | M E/C | Recognizable local source label, candidate point/range, evidence basis, available inspection; exact identity on demand |
| N10 X | Typed native time; semantic candidate not exact boundary | C B06; S E01/U02; U exact playback mapping | M I/C | Rational PTS/stream retained, candidate display vs exact seek explicitly distinct; VFR cases |
| N11 A | Browse visual library without AI | S E02/U05; P manifest list and manual preview | M E | Browse known and unknown footage with meaningful display names/visual overview, filters; not raw revision list |
| N12 E+A | Whole-video duration-spread contact sheet | S E07/U05; P synthetic six offsets only | M C | Representative overview of entire source, correct aspect, truthful sample timing; separately qualified cache |
| N13 E+A | Chronological whole-source/match filmstrip | S E07/U02; P synthetic 6x1 static tile | M C | Ordered frames/time labels and useful match context; no continuous observation claim |
| N14 E+A | Cached hover scrub with keyboard equivalent | U in U03–U06 audited views; E07 cache foundation | M E/C | Cached frame traversal without live decode, touch/keyboard equivalence; measure responsiveness |
| N15 A | Original playback/seek at candidate where available | S U02 inspection-only; U U06; B W06/B3 | M C | Safe authorized playback with occurrence/revision continuity; candidate seek when evidence supports, unavailable otherwise |
| N16 A | Browse offline-source catalog/cache, not forced hydration | S E02/E07/U05; P/N real detachment journey | M E | Disk absent but cached evidence still browseable; same original revalidated on return |
| N17 A | Independently distinguish source, cache, index, identity availability | S E01/E02; P U05 no fully clear state matrix | M E/C | Missing source vs preview vs stale identity separately legible; no delete inference |
| N18 E+A | Durable saved source-attributed moments | S E08/E02/U05; Q assertions T02; P hybrid/video unsupported | M E/C | Reopen saved item with preserved evidence; available visual inspection or precise reason; no silent rebinding |
| N19 A | Add/select/watch folders and new/changed status | C B07; P E02 compares current manifest to itself; U end-user folder/watch journey | M C/S | Explicit root selection, truthful planned delta, no unintended indexing/deletion; watch mode details O-D5 |
| N20 E+A | Quality-first measured indexing, reuse rather than maximum compute | A B01; C B06; S E05/E06; B R03/R04 | M I/S | Measure useful search quality before selecting profile; cost/quality tradeoff visible on setup, not fixed density |
| N21 E+A | Versioned multi-scale representations, compatible spaces | C B06; S E01/E05/E06; Q synthetic scope; P/N actual optimal profile | M I/A | Correct identity, compatible profiles, no mixing or forced reindex; exact profile evidence decision |
| N22 E+A | Independent preview vs analysis policies | S E07, C index foundation; P real preview generation | M I | Preview can regenerate without changing semantic generation; visual policy bound and separately measured |
| N23 A | Incremental reuse and resumable indexing | C B07; S E02 gated synthetic reconciliation; P real workflow | M C/I | Interrupted authorized job resumes safely; unchanged source reused; only affected artifacts regenerated |
| N24 A | Honest coverage/progress/error states | S E01/E02/U05; P first-page source_count and same-manifest preview | M E/C | Distinct source count, indexed coverage, current generation and unknown/stale; actionable recovery, not false complete |
| N25 A | Supported AI connection with independent local fallback | A B01; U account settings in U03; B provider authorization | M S/C | User sees connected/disabled/offline/limit states; local search remains available without account; no unsupported subscription claim |
| N26 X | Read-only default MCP; privileged writes separately authorized | S E03/E04/E06; Q R02 synthetic disclosure checks; B production | M I/S | Least privilege and clear data/write scope; no arbitrary shell/filesystem/credentials |
| N27 X | Local custody, no implicit external media/metadata egress | A B01; S E09/E06; Q R02 synthetic; N real disclosure/rights | M I/C | Consent/grant at point of disclosure; redacted structured answer; no silent upload/materialization |
| N28 X | Immutable source and distinct occurrence/revision/byte identity | C B06/B07; S E01/E02/E08; Q T02 assertions | M I | Rename/change/offline and duplicates never silently delete or substitute |
| N29 X | Evidence classes and missingness are distinct | C B06; S E01/U06; P terminology in everyday UI | M I/C | MATCHED location/relevance distinct; NOT_OBSERVED is state; no misleading labels or inferred observation |
| N30 A | Accessible focus, keyboard-only search, preview/scrub, media actions | S U03/U04/U05 some native semantics/labels; N full accessibility | M E/C | Complete keyboard journey, focus retention, text/icon states, non-hover and screen-reader equivalent |
| N31 I | Responsiveness, bounded IO and background tasks | S U01 detached tasks; P single isWorking; risk E02 per-source hash; N measured | M I/C for actual usability gap; K optimization | Measure representative cold/warm browse/query/startup and cancellation, avoid weakening identity to speed up |
| N32 I | Preserve query and context across inspection | P U01 clears selected metadata on mode change; no history/restore observed | K E | Keep query/selection/scroll where safe; stale evidence never usable; persistent history optional |
| N33 I (A filter capability) | Useful metadata filters and unknown coverage | S E01/E05; U U03/U05 filter controls | M E/C | Apply intended source scope; unknown metadata distinct from no match; field vocabulary O-D4 |
| N34 I | Practical recovery instructions | P U02/U05 show failure/config text; B W06 and real jobs | M C | Explain offline, permission, stale index, unavailable runtime and retry path without unsafe action |
| N35 P | Related moments/videos; image reference when supported | S E03/E04; P U02 point similarity; image UI not observed; Q limited scopes | K C | Existing routes may be retained; surface only useful admitted modalities; no new modality blocker by default |
| N36 P | Video-reference search | S E03/E04/E06; Q R02 synthetic stdio; U current desktop reference input; B real | K/D C only when qualified | Preserve accepted route; real reference UX not mandatory before basic discovery unless Owner confirms |
| N37 P | Optional pose/geometry supporting evidence | A B01 reuse candidate; N actual shared desktop support not verified | K C/A | Show only admitted relevant supporting evidence, visibility limits and uncertainty; no movement label claim |
| N38 I | Progressive disclosure of technical identifiers/scores | S U03/U04/U06 expose internals; P everyday simplification | M A/I | User can understand match and time without reading hashes/PTS; exact evidence accessible on demand |
| N39 P | Portable result-data handoff, not media output | A B01 distinguishes data handoff; N durable manifest export UI | K C | Decide whether external client structured results sufficient; no edited media |
| N40 D E+A | Clipping, montage, rough cuts, Reels, edit plans, NLE/export/QC | D B01/B02/B04; historical code preserved | D | Never make current completion depend on them; explicit Owner reopen only |
| N41 D A | Training/new models/providers | D/B B01/B04/R04; prior experimental interest not grant | D | Reopen only on measured deficit and separate scope/rights/runtime grant |
| N42 X | No automatic deletion/egress/quota bypass | X B01/B02; S E03/E09; N production assurance | M I/D | Refuse unsafe action; no destructive UI shortcut or hidden automatic upload |
| N43 P | Resource preferences, cache quota and pause/restart | C B07 recovery; P E02; N quota/workload need | K S/C | Measure actual resource/cancel deficit; configure limits if useful, no new scheduler by default |
| N44 I (A success) | Real useful retrieval and practical user acceptance | B B05/R03/R04, R01 protocol; synthetic Q only | M validation | Rights-cleared bounded pilot, independently frozen queries and judgments, valid denominator, actual user journey |
| N45 H | Historic CLI-only completion and Reels goal | B03/B01 supersession; legacy C | D | Preserve historical evidence and don't reintroduce previous denominator |
| R46 A (new post-F0 authority) | Completion-first; no optional expansion as blocker | B04 adopted direction | M I | Every proposed change must cite approved journey and observed gap or be deferred |

There are 45 preserved F0 IDs plus R46 (a governance refinement, not an additional feature). Implementation source existence is not a feature-completion score; statuses intentionally overlap. P and N cannot be counted as failed or passed user acceptance. N35–N37, N39, N43 remain opportunities, even where implementation already exists; existing capability need not receive a visible control. N32 is a likely practical UX need, not confirmed Owner mandate. N31/N33/N34/N38 are inferred or derived practical consequences of approved journeys; require proportional evidence, not automatic large redesign.

## 3. Task-led workflow contracts

### J1 — Ask, inspect, decide, save

User query: e.g. “find a dancer holding an extended leg to the rear on stage,” or a French ballet term with Turkish spelling; examples are researcher-created, not actual private benchmark queries. Enter once, optionally constrain archive/date/program if metadata exists. AI-assisted route normally helps interpret and fan out bounded local searches; direct route uses same local index. Show what was searched and what was not. First usable result must identify a recognizable source, candidate range/point, a preview or explicit unavailable state, a concise reason grounded in available evidence and an inspect/open/save path. Do not use scores as truth. User inspects neighboring context, then original when available. Save a durable selection tied to occurrence/revision/native coordinates, not session ref. Return to original query and result context; if index changes, invalidate stale action authority without erasing saved references.

Alternate flows: no results with complete known scope → adjust query; no results with partial coverage → state partial coverage, not negative truth; ambiguous term → alternatives/confirmation while preserving text; missing preview → textual/source evidence still visible; missing original → cached inspection only; unavailable runtime → catalog still available, retry/repair only authorized; hybrid/video route unavailable for actions → disclose and retain result, don't substitute another source.

### J2 — Browse rather than ask

Open library even without AI. Browse by useful display label, date/program/other known metadata and preview; unknown metadata remains visible as unknown. Whole-video overview answers “what is in this file?”; chronological filmstrip answers “what happens around this location?”; cached scrub enables rapid triage. Use compact aspect-correct visuals and bounded paging/loading. Source disk absent: search and cached browsing remain valid; playback disabled with a reason. Reconnection and source changes require identity revalidation before action. UI need not run a full SHA-256 over every large file at every scroll to show a provisional availability indicator; do not relax verified identity at use. Cache retention and display density are choices to measure, not predetermined.

### J3 — Independent AI client

Client setup obtains only supported authorized local connection, no GUI required. Default read-only bounded search/inspect; query and returned evidence scopes recorded. A remote AI service may receive only allowed projection; user sees what data leaves local custody, if any. Client gets stable source-attributed result data and clear unavailable/unknown states, not local private filesystem paths or arbitrary shell. Optional richer visual evidence requires separately admitted artifact/context and policy. Reuse existing core and authorized handler semantics; no duplicate cloud-only index. Agent-generated description is inference unless supported by observed evidence, and local tools do not guarantee local inference.

### J4 — Keep archive current

Select explicit local folder/volume and review scope; current manifest/catalog can show existing indexed vs pending/new/changed/unverified sources. Initial build may be long but measurable retrieval-quality benefit is the goal. Show progress/coverage, last successful checkpoint, pending/skipped/failed reason and safe resume. Distinguish disk disconnected from deliberate removal; no automatic source deletion or expensive blind rebuild. Version index/preview separately, avoid re-embedding unchanged content. Present only meaningful choices (selected root, resource cap where justified, stop/resume), not every internal lifecycle flag. Current index manager is a synthetic status/recovery slice, not this finished journey.

### J5 — Collections

Create a named collection or save to existing one from a result. A collection is a set of source-attributed references, not a timeline or edit plan. Reopen with human-readable context and availability; preserve original selected evidence if source/revision/index changes, and never silently substitute. Removing a collection item affects the reference only. Tags/notes, ordering, portable result-data manifests and shared collections are optional and need explicit value/authority; no multi-user server implied.

### J6 — Recover gracefully

Explain the minimum actionable condition, not internal jargon. A failed search does not erase prior durable selections. Failure modes: no AI/limit; missing disk; missing/corrupt preview; stale incompatible generation; stale session ref; unsupported playback codec; permission denied; interrupted indexing; unqualified modality; worker/runtime failure. Separate recoverable user action (reconnect volume, retry after local readiness, choose known local mode) from blocked unsafe/unauthorized action (actual model, provider egress, native isolation, source mutation). Do not tell the user to bypass policy or edit digests/config to make a blocked state green.

## 4. Information placement and interaction model (framework-neutral)

| Layer | User-facing content | Why / exclusions |
|---|---|---|
| Everyday | Query entry, AI/local availability, library/search, recognizable source labels, small visual previews, human-readable candidate times, match/unknown explanation, scope/filters, selection, save to collection, short index coverage/status | supports core user jobs; raw representation dropdown and hashes are not primary controls |
| Contextual | Source/moment inspector, chronological filmstrip, whole overview, original playback/seek where qualified, nearby context, similar if supported, explain intent expansion, disabled action reason, source identity summary, missing disk/cache recovery, selected collection, job progress | appears when useful; no forced diagnostic panels or false playable placeholders |
| Settings | Local archive roots/cache placement, supported AI account/connection status and privacy preferences, local fallback, local service/client setup, resource/index/preview choices only if meaningful | guided setup rather than manual interpreter/attestation/manifest fields; preserve secure startup config internally |
| Advanced Diagnostics | raw PTS/timebase/stream, occurrence/revision/digest, representation/profile/generation, query expansion/ranks/scores, policy/refusal codes, index journal and resource logs, artifact/cache provenance | accessible/copyable with redaction; not a license to weaken trust |
| Internal | source immutability, generation activation, reference leases, verified binding, cache admission, runtime/model identity, filesystem/trust policies, bounded query fanout and deduplication, transaction/recovery/validation | expose outcomes, not knobs; no unrestricted agent APIs |
| Deferred/rejected | automated editing/export/QC, training/model acquisitions, provider upload by default, distributed infrastructure, universal engineering console, separate client index, automatic duplicate deletion, broad redesign without measured need | preserve historical implementation; separate authorization and evidence triggers |

No prescribed navigation order, panel layout, typography, visual style, widget toolkit or host-OS expansion. Existing five capability surfaces are approved direction, not a mandate to reproduce present UI hierarchy. A simple task-led workspace and separate library/maintenance surfaces can both satisfy requirements. Use familiar labels (“Source missing”, “Preview not available”, “Candidate around 01:23”, “Local search”) and put raw state code in details. Exact display of time must preserve coordinate-domain distinction; never assert a measured cut. Suggested statuses are human-facing presentation proposals, not canonical enums.

## 5. Availability is a product concept, not one boolean

| Condition | What remains usable | What must not happen |
|---|---|---|
| AI disconnected/limit/network absent | qualified local search, library, existing cached previews/collections | block app behind account, silently upload or auto-fallback to other provider |
| Original disk absent, cache present | cached overview/strip and index evidence, saved references | claim playback or source deletion |
| Disk absent, cache missing | catalog and previously indexed candidate evidence with scope | fabricate image/time or hydrate automatically |
| Source present but identity unverified/changed | display provisional availability and old saved reference; request permitted revalidation | bind old result to new bytes; use raw path as identity |
| Index stale/incompatible/partial | library plus clearly labeled available prior evidence where safe | present stale results as current or cross-space scores as comparable |
| Candidate reference expired | durable saved identity and new authorized search/detail resolution | reuse invalid session reference or silently map to a different occurrence |
| Local runtime not qualified/absent | catalog, cache and collections where independently available | claim semantic fallback operational or force new model acquisition |
| Media format unsupported | index/cache evidence, informative failure | invent frame-accurate player time or transcode/export without permission |
| External visual disclosure denied | allowed metadata or refusal | send image bytes based on mere query history |
| W06/B3 held | safe unavailable route and retained evidence | retry native launch/attach or claim secure playback |

Source availability, verified identity, preview availability, index coverage and representation qualification must remain separate states. Show reason + next safe action; NOT_OBSERVED is availability, not negative relevance. No new canonical enums requested.

## 6. Accessibility and performance acceptance hypotheses

Keyboard equivalent to hover (focusable preview and step controls), visible focus and logical order, keyboard-operable search, result selection, source inspection/player, save/remove and recovery; screen-reader names include source, candidate time and availability; status not solely color; avoid automatic playback/audio on hover; support reduced motion where applicable. Preserve focus when loading pages or previewing; empty and failed states announce appropriately. These are proposed acceptance checks, not audited compliance; no accessibility framework selection.

Measure time to first useful result, time to first visible page, preview request latency and interaction responsiveness separately from index-build throughput. Measure cold/warm retrieval, startup, peak RSS, disk/cache footprint, bytes read, failure/restart and incremental work on representative authorized archive-shaped data. Use result paging/lazy decode, bounded image memory and coalesced background work only where necessary. Long indexing acceptable when useful retrieval improves; no unmeasured promise of “instant” or fixed 0.1 s sampling. No hard latency/quality target invented. Set thresholds with Owner and a measured baseline. The per-source hash-on-listing risk E02 should be tested with authorized synthetic/representative workload before redesigning checks. A single UI busy flag is safe but may hinder cancellation; evidence-first minimal remedy, not new parallel architecture.
