# Product

<!-- impeccable:product-schema 1 -->

> **Status: PROPOSED DESIGN CONTEXT — NOT AN APPROVED UI SPECIFICATION.** This file describes the Video Intelligence Pipeline product mission and a potential operator-facing design surface. It neither grants development/execution authority nor supersedes the current GitHub repository's charter, canonical contracts, gate protocols, or owner decisions.

## Platform

web

**Interpretation:** `web` is the *proposed target for a future desktop-width, locally served operator interface*, not a claim that the Video Intelligence Pipeline is presently a web application or that a UI build has been approved. The underlying product is local-first, Python-centric, and selectively hybrid only where separately authorized. The final UI delivery model (browser UI, native desktop, or no dedicated UI yet) is an **OPEN OWNER DECISION**.

## Users

**Domain established by the project charter:** people working with large performing-arts video archives, particularly ballet, dance, music, rehearsals, performances, and related material.

**Working role hypotheses — not validated through user research:**

- **Editorial researcher / assistant editor:** needs to find and compare useful moments quickly without mistaking a semantic match for an exact cut.
- **Human editor / editorial decision-maker:** needs original-source context, evidence, uncertainty, and clear controls for approving or rejecting proposed excerpts.
- **Archive custodian / authorized operator:** needs source-identity, policy, custody, retention, and immutable-media safeguards.
- **Technical reviewer / QC operator:** needs attributable render evidence and separately observed technical, visual/editorial, and audio QC status.

The **primary user, permission model, division of responsibilities, work environment, and accessibility needs have not been confirmed**. Do not infer an existing user base or validated workflow from these hypotheses. One person may occupy several roles, but that does not collapse distinct authorization or evidence requirements.

## Product Purpose

Help a person discover **useful review candidates** in large performing-arts archives, verify their original source and uncertainty, and eventually hand selected candidates through deterministic source-native temporal refinement to a human editorial decision and a versioned, auditable edit plan.

**Long-term intended workflow (not a statement of current completion):**

Immutable source/archive → authorized deterministic inventory and provenance → useful-moment retrieval → candidate review → source-native PTS/timebase/frame refinement → measured temporal evidence → human editorial decision → versioned edit plan → separately authorized render/export → technical and editorial QC.

Success is **not** “AI automatically edits a video.” Success means an editor can find candidate footage, understand *why it was retrieved*, know *what is and is not proven*, and make an attributable decision without losing source identity or confusing approximate model timing with exact source timing.

## Positioning

**An evidence-preserving editorial discovery and handoff system for performing-arts archives**, not a generic video-chat tool, autonomous reel generator, duplicate-deletion application, or all-in-one nonlinear editor.

Differentiation sought (hypothesis, not established market superiority):

- **Source-first:** archive occurrences and revisions remain distinguishable, including multiple occurrences of identical bytes.
- **Evidence-literate:** a semantic suggestion, technical measurement, human judgment, and QC observation have different meanings and statuses.
- **Human-in-control:** editorial selection, consent, approval, and release cannot be manufactured by a model or inferred from a green software test.
- **Auditable:** derived claims retain provenance, original source references, configuration/tool/model identities, evidence states, and applicable policy decisions.

No performance, time-savings, search-quality, customer-satisfaction, or commercial claims may be made without the corresponding real measurement.

## Operating Context

The repository is the authoritative technical source of truth; design documents and synthetic LAB demonstrations are not substitutes for current source and verified results. The current architecture has four evidence gates:

- **Gate 0 — Diagnostic retrieval:** a bounded, local semantic visual-retrieval comparison against a transparent metadata baseline; not exact editing or a production UI.
- **Gate 1 — Representation/capability:** which representation, modality, model, or provider capability deserves further evaluation.
- **Gate 2 — Reliability/scale:** introduce persistence, scheduling, indexing, or recovery mechanisms only when supported by measured workload/failure evidence.
- **Gate 3 — Editing/QC:** deterministic temporal refinement, genuine editorial decisions, versioned plans, render provenance, and separately observed QC.

Gate outcomes are not generic product feature flags. Reversible preparatory work may overlap where authorized, but no gate promotion is implicit.

**Design stage today:** a conceptual operator experience may be explored without executing real archive operations, changing canonical code, or asserting that the UI is a committed deliverable. Candidate screens and sample data must be clearly labeled as prototypes/synthetic demonstrations.

## Capabilities and Constraints

### Product-wide non-negotiable constraints

- **Source immutability.** Search matches, clusters, duplicate suggestions, and export actions must never silently mutate, delete, demote, exclude, or overwrite source media.
- **Identity fidelity.** Keep occurrence, revision, content hash, locator, selected stream, processing attempt, derived artifact, query, and editorial decision identities distinct. Equal hashes do not imply one occurrence.
- **Assertion evidence.** Preserve exactly the canonical classes `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a state/availability marker, **not** an additional evidence class.
- **Temporal honesty.** Model/provider timestamps denote candidate regions only. Exact cuts require deterministic source-native PTS, rational timebase, selected stream, and frame evidence. Do not derive VFR frame identity with seconds × nominal FPS.
- **Human editorial authority.** A model, metadata ranking, or technical temporal refinement cannot approve a human editorial decision. A genuine human decision is separate from a technical measurement and precedes any authorized edit-plan consumption.
- **Policy boundary.** A visible UI action, user-entered approval label, cached declaration, or synthetic fixture cannot create processing, provider egress, retention, human-approval, or production-export authority. Backend policy enforcement remains authoritative.
- **Failure visibility.** Missing sources, unresolved duplicate PTS, stream-namespace ambiguity (A-7), terminal-tail uncertainty (IT-6), expired permission, incomplete coverage, and absent QC must be displayed as refusals/pending evidence, not concealed or shown as success.
- **Provider neutrality.** Specific local models and remote providers are candidates for separately authorized studies, not fixed production dependencies.
- **No synthetic promotion.** Synthetic test PASS, hosted CI success, a preview, and a signed/approved real-world outcome are distinct claims. Never silently upgrade one to another.

### Candidate interaction requirements — proposed, not implemented

- Show retrieval results as **candidates for human review**, with source occurrence/revision, query context, retrieval method, and evidence/coverage limitations.
- Visually distinguish **semantic candidate time** from **source-native measured edit boundaries**. If measurement is absent, show *“Not measured — exact cut unavailable”* rather than a precise-looking timecode or draggable definitive cut handle.
- Present the source context before allowing a user to make an editorial selection.
- Display provenance and policy/refusal context adjacent to consequential actions, not buried in settings.
- Make the progression **candidate → technical refinement → human decision → edit plan → authorized render → QC** explicit; do not use one generic “Approved/Ready” status for all stages.
- Keep export disabled/refused when source measurements, human editorial decision, policy authority, or required QC evidence are missing.
- Show concise explanations for blocked actions and a route to their missing prerequisites without fabricating the missing evidence.

### Non-goals and prohibited assumptions

- No default full-archive indexing, automatic editing, duplicate deletion, cloud upload, ASR/transcript search, motion tracking, automatic crop/reel generation, or production export.
- No implied model download, provider API call, video ingestion, FFmpeg/FFprobe run, human approval, real-media experiment, or Gate promotion.
- No assumption that a “three-arm” LAB simulation represents an authorized Gate-0 experiment; Gate-0 has a separately frozen one-semantic-arm diagnostic protocol, while broader representation comparisons belong to Gate-1.
- No implied commitment to a web-stack framework or frontend technology simply because this design-context file has `Platform: web`.

## Evidence on Hand

**Verified source types:** current repository charter, live governing contracts and gate specifications, source code, audited synthetic LAB implementations, documented Git history, and version-specific GitHub CI receipts.

**Not yet established by this product-context file:** production UI, real user-testing findings, observed editor time savings, authentic Gate-0 outcome, real-archive operational reliability, real native-PTS editorial throughput, human acceptance, production render/export, or observed visual/audio QC.

Do not cite a stale handoff or generated demo as live product evidence. For mutable project facts, re-check canonical GitHub `main`; for LAB-specific features, independently check LAB commits and CI.

## Product Principles

1. **Show candidates, not conclusions.** The interface must distinguish possible relevance from demonstrated source-native facts.
2. **Truth over visual optimism.** Display `NOT_OBSERVED`, blocked, refused, pending, and uncertain states accurately. Never decorate a missing observation into an approved status.
3. **Make original footage accountable.** Every derived view should lead back to the exact source occurrence/revision and its custody context.
4. **Editorial judgment belongs to humans.** Preserve the reviewer's agency, source context, and the identity of the decision actually made.
5. **Make dangerous actions visibly gated.** No magic one-click export, policy override, source deletion, or implied cloud dispatch.
6. **Treat temporal precision as an earned capability.** Exact editing controls are unavailable without native source evidence; visual scrubbing alone is not proof.
7. **Use the smallest useful interface.** Prioritize one clear reviewer task over dashboards, decorative charts, cards, or invented collaboration features.
8. **Respect local-first privacy.** Explain where data resides, when bytes could leave a machine, and which approval would govern that transfer.
9. **Prefer semantic clarity over visual spectacle.** Hierarchy, typography, spacing, restrained color, and deliberate interaction states should support difficult evidence decisions.
10. **Keep product claims falsifiable.** Show what was executed, what was synthetic, what was merely proposed, and what has not been observed.

## Proposed First Design Surface

**Concept only — not an approved implementation:** a desktop-width **Candidate Review & Evidence Workspace**. Its principal task is to help an editorial researcher inspect a retrieved moment and prepare a defensible handoff. Prioritize:

- the selected candidate and enough surrounding original-source context to make sense of it;
- its source occurrence/revision identity and retrieval provenance;
- separate candidate-vs-measured timing and uncertainty indicators;
- the clear next action (request technical refinement or prepare a human review), not automatic export;
- an explicit blocked/requires-evidence state for anything that would otherwise imply authentic measurement, editorial approval, or production authority.

Avoid a generic control-room dashboard, unnecessary KPIs, autoplay decoration, and cards nested inside cards. This screen is a **future UI design hypothesis**, not a finished Gate-0 deliverable or evidence of existing frontend routes.

## Accessibility & Inclusion

**Proposed design standard, not a verified claim:** target WCAG 2.2 AA for any future web interface. Support keyboard-only review, obvious focus indicators, readable typography, non-color-only evidence status, motion reduction, descriptive media controls, and clear error/refusal text. Never communicate critical timing or authority solely through color, waveform shape, or hover. Validate with real users before claiming accessibility or usability success.

## Open Product Decisions

- Who is the first accountable primary user: archive custodian, editorial researcher, assistant editor, or final human editor?
- Is the first operator-facing surface a local browser UI, native desktop tool, existing NLE integration, or primarily CLI with exportable evidence reports?
- Which workflow should be validated first with users: useful-moment discovery, evidence review, temporal refinement handoff, or render/QC review?
- What real permission and identity provider will authenticate human decisions and processing authority?
- What retention, privacy, offline operation, accessibility, and source-preview constraints apply to the actual archive?

**Approval boundary:** this file can guide design exploration and critique. It does not authorize a new UI subsystem or change the approved Gate architecture. A new frontend or cross-service interface requires explicit owner-approved design and a separately scoped implementation plan.
