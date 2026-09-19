# Klipa GUI Reuse — Refined Brainstorm v2

**Date:** 2026-09-19  
**Project branch:** planning/editorial-reels-quality-v1  
**Status:** BRAINSTORMING / REFINEMENT / NOT AN APPROVED DESIGN / NO IMPLEMENTATION AUTHORIZATION  
**Supersedes:** nothing. This file does not replace or edit the earlier Klipa analysis.  
**Preserved earlier analysis:** docs/brainstorms/2026-09-19-klipa-deep-reuse-analysis.md  
**Earlier analysis commit:** e748941393d1da84ccec45256d61c77a480c2c5d  
**Klipa repository:** https://github.com/Centaurioun/klipa  
**Verified Klipa head during this refinement:** 887ad5ea8334cc58a2f1b19b5d702efd4cc05bc9  
**Verified Video Intelligence Pipeline main during this refinement:** d2af2486e666c101d256cbc59a0f528446a19e25

---

## 0. Why this second document exists

The first Klipa analysis intentionally explored both GUI reuse and the broader product concepts suggested by the repository.

The owner has now clarified the original motivation more narrowly:

- Klipa itself did not perform useful video work when tried locally.
- The attraction was primarily that a ready-made GUI already exists.
- The owner does not need Klipa's imagined backend, SaaS product model, providers, pricing, authentication, or marketing system.
- The useful question is therefore not "How much of Klipa can become our product?" but:
  **"Which parts of this existing GUI can save us time when we eventually expose the real Video Intelligence Pipeline to a human editor?"**

This refinement re-runs the analysis under that narrower intent.

Nothing from the first analysis is deleted. Where this document narrows or changes emphasis, the earlier document remains historical brainstorming evidence.

---

# 1. Brainstorming classification and shared understanding

This is an **architectural brainstorming/refinement task**, not an implementation task.

It affects a future subsystem boundary between:

1. the existing Video Intelligence Pipeline engine; and
2. a possible human-facing editorial GUI derived from Klipa.

The current requested outcome is only a better decision record. No product code, dependency installation, cloud integration, real-media work, or Gate change is authorized.

### Owner intent as now understood

The desired value of Klipa is:

> Avoid spending time rebuilding generic web-app/editorial GUI scaffolding if an existing shell can be selectively reused and reshaped around our own backend.

The GUI is useful only insofar as it reduces implementation effort without distorting the architecture.

### Success criteria for reuse

A Klipa-derived GUI would be successful if it:

- makes the real local pipeline easier to use;
- exposes archive search, candidate review, project/edit state, indexing jobs and exports clearly;
- preserves source identity and exact-time authority in the backend;
- does not force the pipeline into Klipa's fake SaaS/provider assumptions;
- can be developed/tested against synthetic fixtures before any real-media authorization;
- remains replaceable: the engine must not depend on the GUI implementation.

### Explicit non-goal

We are **not** trying to turn Klipa into a real version of its advertised SaaS product.

That would add work we do not need.

---

# 2. Current verified Klipa reality

At the verified head, Klipa remains exactly the same initial-commit frontend inspected in the first analysis.

The meaningful implementation is primarily:

- Next.js 16 / React 19 / TypeScript;
- Tailwind v4 theme;
- reusable UI components;
- application shell;
- bilingual TR/EN state;
- demo dashboard;
- clip-grid/card UI;
- caption-style UI;
- settings/integration status UI;
- marketing/auth demo screens.

The advertised AI/video workflow remains demo behavior rather than a working engine.

This matters because the reuse decision can be much cleaner:

> We do not need to untangle a competing backend. We can treat Klipa almost entirely as a frontend donor/reference.

---

# 3. Refined high-level recommendation

## Recommended approach: selective GUI transplant, not a full Klipa fork

There are three reasonable reuse strategies.

### Approach A — Full fork and progressively replace the fake backend

Advantages:
- fastest way to get something visually complete on screen;
- all existing routes and styling remain available;
- minimal initial restructuring.

Disadvantages:
- carries marketing, auth, pricing, fake integrations, fake analytics and product assumptions we do not need;
- risks hidden coupling to demo data and SaaS language;
- encourages "replace everything later" debt;
- makes it easier to accidentally treat demo concepts as architecture.

**Current view:** not recommended.

### Approach B — Selectively transplant the reusable workbench shell and components

Take only:

- theme;
- UI primitives;
- layout shell;
- sidebar/topbar;
- i18n;
- candidate card patterns;
- table/chart patterns;
- queue/progress visual patterns;
- caption UI later if justified.

Build project-native pages and data adapters around those pieces.

Advantages:
- preserves most of the useful visual work;
- avoids importing irrelevant product baggage;
- keeps the engine/UI boundary clean;
- easier to test and evolve.

Disadvantages:
- requires some extraction/refactoring up front;
- not quite as instant as running Klipa unchanged.

**Current view:** favored.

### Approach C — Use Klipa only as visual reference and rewrite all code

Advantages:
- cleanest licensing/provenance and architecture;
- complete control over component boundaries.

Disadvantages:
- throws away working UI code;
- duplicates commodity frontend work;
- likely slower.

**Current view:** fallback if code-reuse rights or implementation quality become problematic.

---

# 4. Important new refinement: code-reuse rights are not yet verified

Klipa's tree does not contain a LICENSE file at the analyzed commit.

The repository also contains MADE-BY.md identifying the application as part of a GoatStarter collection by DOA.

Therefore:

**VERIFIED**
- the user controls the GitHub repository;
- the code identifies an upstream/template origin;
- no repository-level software license was observed.

**NOT OBSERVED**
- the original GoatStarter/DOA license or purchase terms;
- whether those terms permit copying the code into another repository, redistribution, or future productization.

This does not make Klipa unusable as a visual/reference source.

But before literal source-code transplantation into Video Intelligence Pipeline, reuse rights should be checked.

If rights are unclear, Approach C remains available: reproduce the useful interaction patterns without copying protected implementation.

This is an important reason not to merge Klipa wholesale today.

---

# 5. Six-cycle iterative refinement

## Cycle 1 — Strip the problem back to the owner's actual need

Initial broad framing:
"Could Klipa provide GUI, processing concepts, publishing, analytics and product infrastructure?"

Refinement:
The owner primarily needs an interface for our own engine.

Therefore remove from the primary scope:

- SaaS landing page;
- pricing;
- subscription concepts;
- public signup/login;
- Stripe;
- direct social publishing;
- provider onboarding;
- "virality" marketing language;
- fake creator testimonials;
- generic SaaS deployment flow.

**Result:** Klipa becomes a potential internal/editorial workbench shell.

---

## Cycle 2 — Separate visual assets from domain assumptions

Some Klipa code is generic:

- buttons;
- badges;
- cards;
- theme tokens;
- layout;
- sidebar/topbar;
- language toggle;
- generic tables/charts.

Other code embeds Klipa-specific domain assumptions:

- virality score;
- creator analytics;
- social publishing;
- podcast/webinar examples;
- hard-coded clips;
- caption-marketing language.

Refinement:
Reuse generic visual infrastructure directly where permitted.
Reuse domain screens only as layout references unless they map cleanly onto our project.

**Result:** avoid bringing demo semantics into backend contracts.

---

## Cycle 3 — Identify the smallest useful frontend product

The first analysis proposed many possible future screens.

That is useful exploration, but it risks overbuilding.

A minimal internal workbench can start with only:

1. **Overview**
2. **Archive**
3. **Search**
4. **Projects**
5. **Jobs**
6. **Settings**

Candidate inspection can initially live in drawers/modals within Search and Projects rather than requiring many separate navigation areas.

Captions, analytics, source-family administration, benchmarks and detailed QC can be added only when real use justifies them.

**Result:** YAGNI applied to the GUI.

---

## Cycle 4 — Make the GUI consume an adapter, not pipeline internals

A major risk would be allowing React pages to know SQLite schema details, PTS tables, embedding internals, or filesystem layout.

Refinement:
Define a narrow presentation/read-model boundary later.

Conceptually:

    GUI
      |
      v
    Editorial Data Adapter
      |
      +--> archive/source read models
      +--> search/candidate read models
      +--> project/edit-plan read models
      +--> job status read models
      +--> render/export commands
      |
      v
    Video Intelligence Pipeline authority

The adapter may eventually be:

- a local HTTP API;
- a process bridge;
- or a direct local library/artifact reader.

That transport is not decided here.

**Result:** frontend can change without rewriting the engine.

---

## Cycle 5 — Preserve temporal/evidence discipline through the GUI

Friendly UI must not weaken exactness.

The GUI may display:

    00:42.6 – 00:47.2

but backend identity remains:

- source SHA-256;
- stream identity;
- measured PTS;
- timebase;
- refinement provenance;
- edit-plan revision.

Likewise, UI badges such as:

- "children";
- "instructor";
- "clean cut";
- "same footage";

must retain underlying evidence/provenance distinctions.

Refinement:
Keep simple UI presentation, but never replace canonical evidence with display strings.

**Result:** Klipa improves usability without becoming a source of truth.

---

## Cycle 6 — Check operational, maintenance and legal cost

Selective reuse is only valuable if maintaining it is cheaper than rebuilding it.

The review identifies several maintenance concerns:

- some major Klipa pages are monolithic;
- demo data is deeply embedded in page-level rendering;
- app.config.ts mixes product marketing, navigation and integrations;
- many buttons are cosmetic;
- the declared Videos navigation route lacks a corresponding page in the analyzed tree;
- authentication is a demo bypass;
- code-reuse licensing is not established.

Refinement:
Do not copy whole pages blindly.
Extract only stable visual units and rebuild project pages around our own data model.

**Result:** favored path remains selective reuse, with license verification before literal copying.

---

# 6. File-level salvage map

This section is intentionally more concrete than the first analysis.

## Tier A — Strong reusable candidates

Subject to reuse-right verification.

### app/globals.css

Useful:
- color/theme system;
- dark/light variables;
- typography helpers;
- common shadows/glow;
- reduced-motion handling;
- general visual identity.

Adaptation:
- remove Klipa-specific branding comments/names;
- simplify unused marketing animations if not needed;
- retain accessible reduced-motion behavior.

### components/theme-provider.tsx

Generic and reusable.

### components/i18n/language-provider.tsx

Strong reuse candidate.

It already provides:
- TR/EN;
- local persistence;
- live toggle;
- small API.

Possible later extension:
- keep UI bilingual while allowing search input in either language.

### lib/i18n/config.ts and lib/i18n/dict.ts

Useful pattern.
The dictionary itself must be rewritten for our workbench.

### components/ui/*

Strongest commodity reuse area:
- badge;
- button;
- card;
- input;
- icon;
- language toggle;
- logo structure;
- theme toggle.

These should be evaluated as a small reusable component kit rather than copied page-by-page.

### components/app/sidebar.tsx
### components/app/topbar.tsx
### app/(app)/layout.tsx

Useful shell pattern.

Major adaptation:
- navigation becomes project-native;
- remove fake user/account assumptions if not needed;
- search box becomes real or is removed until real.

---

# 7. Tier B — Reuse after refactoring

## components/app/clip-card.tsx

Visually valuable, but not ready as our final candidate card.

Current limitations:
- gradient placeholder rather than real image/video;
- single opaque score;
- source stored as display text;
- no provenance/evidence;
- no alternate/source-family state.

Recommended transformation:
"ClipCard" -> "CandidateCard"

Keep:
- vertical aspect;
- compact metadata;
- score badge;
- hover affordance;
- status footer.

Replace/add:
- real thumbnail/proxy;
- semantic/edit score;
- source-family count;
- warning badges;
- favorite/accept/reject;
- candidate id tied to backend;
- detail drawer action.

## components/app/data-table.tsx

Generic enough to reuse after:
- domain-independent status mapping;
- better typed cell values if needed.

## components/app/kpi-card.tsx
## components/app/trend-chart.tsx

Useful generic presentation components.

Do not initially populate with fake social metrics.

Use real internal metrics such as:
- archive indexed hours;
- jobs running;
- sources blocked;
- candidate count;
- edit projects;
- QC failures.

## app/(app)/captions/page.tsx

Good interaction prototype, but postpone.

Reuse only when:
- a real transcript/caption data path exists; and
- caption work is part of the current editorial workflow.

Do not let it become a first-phase dependency.

---

# 8. Tier C — Layout/reference only, not direct page reuse

## app/(app)/dashboard/page.tsx

Visually rich, but too Klipa-specific and too large to transplant wholesale.

Useful references:
- large hero status panel;
- queue display;
- KPI tiles;
- recent candidate grid;
- source list;
- compact performance tables.

Recommended:
build a smaller project dashboard from these ideas.

Avoid:
copying all demo sections and then deleting half later.

## app/(app)/clips/page.tsx

Good reference for:
- candidate grid;
- filters;
- highlighted detail;
- action buttons.

Recommended transformation:
Search results / candidate library.

Do not retain:
- fake publish/download actions;
- virality-only sorting;
- social status vocabulary unless later needed.

## components/app/settings-client.tsx
## app/(app)/settings/page.tsx

Useful visual reference for capability status.

Our settings could show:
- index root;
- model/capability readiness;
- storage locations;
- optional adapters;
- render/export availability.

Do not preserve:
"environment variable exists = integration connected" as a sufficient capability test.

---

# 9. Tier D — Do not carry into the internal workbench

Unless productization becomes a new explicit objective.

- app/(marketing)/*
- app/(auth)/*
- pricing data
- testimonials
- marketing comparison tables
- SaaS FAQ
- public signup/login flow
- setup-guide/*
- guided branding workflow
- Stripe deployment instructions
- fake social proof
- direct-publishing marketing
- Kie.ai onboarding
- Anthropic onboarding
- Supabase onboarding
- "no editor required" positioning

These are unrelated to the current archive/editorial problem.

---

# 10. app.config.ts should not be transplanted unchanged

The file is useful as a pattern but currently mixes:

- product brand;
- marketing page;
- pricing;
- FAQ;
- application navigation;
- external integrations.

That is too many responsibilities for our internal tool.

A future workbench should separate, conceptually:

### workbench config
- app title;
- navigation;
- UI defaults;
- feature flags.

### engine capability state
Read from real pipeline/runtime evidence, not frontend configuration.

### marketing/product material
Absent unless later needed.

This is a good example of selective reuse being better than a full fork.

---

# 11. Refined first-use navigation

The earlier analysis listed many possible sections.
This version reduces the initial set.

## 1. Overview

Purpose:
"What is happening right now?"

Show:
- archive/index readiness;
- current jobs;
- recent projects;
- blocked sources;
- recent candidate/edit activity.

## 2. Archive

Purpose:
"What media do I have and what state is it in?"

Show:
- source list/grid;
- thumbnail;
- duration;
- orientation/resolution;
- indexing readiness;
- source-family indicator;
- warnings;
- tags/notes later.

## 3. Search

Purpose:
"Find useful moments."

Show:
- natural-language query;
- later reference image/video;
- target ratio/style optional;
- candidate groups;
- quick previews;
- add-to-project.

This is likely the central daily screen.

## 4. Projects

Purpose:
"Turn candidates into an edit."

Show:
- editorial brief;
- target duration/format;
- selected sequence;
- alternates;
- slot replacement;
- preview;
- export state.

## 5. Jobs

Purpose:
"Understand long-running processing."

Show:
- batch/source;
- stage;
- progress;
- pause/resume when supported;
- retry/block state;
- error detail.

## 6. Settings

Purpose:
"Configure local workbench behavior."

Avoid turning this into provider-account administration unless later required.

---

# 12. What should remain hidden from the normal editor

The UI must not dump engineering internals into every card.

Normal view:
- thumbnail;
- source name;
- time range;
- score;
- useful tags;
- warnings;
- alternatives;
- actions.

Advanced/details drawer:
- SHA-256;
- PTS;
- timebase;
- shot id;
- representation/model version;
- refinement method;
- evidence provenance;
- source-family relation;
- edit-plan revision.

This keeps the workbench usable without sacrificing auditability.

---

# 13. Minimal candidate interaction model

Before building a full timeline editor, a candidate only needs a few actions:

- Preview
- Add
- Reject
- More like this
- Show alternatives
- Open in source
- Details

For candidates already placed in a project:

- Accept/lock
- Replace
- Shorten/extend later
- Remove

This is enough to validate whether the GUI genuinely reduces editor effort.

---

# 14. Do not build a Premiere replacement

The first analysis correctly identified a future lightweight timeline as useful.

This refinement adds a stronger boundary:

> Klipa-derived UI should assemble and revise an AI-generated rough/fine cut, not become a full NLE.

Do not initially build:
- arbitrary multi-track compositing;
- keyframe animation editor;
- full color-grading suite;
- effect graph;
- professional audio mixer;
- general-purpose transition editor.

Those features would consume the project.

The workbench should instead optimize:
- finding;
- comparing;
- selecting;
- replacing;
- ordering;
- trimming within validated handles;
- previewing;
- exporting to a real NLE.

---

# 15. Source-family integration should be subtle

VDF/source-family intelligence is valuable, but it does not need its own main screen initially.

Candidate card:
"Same footage: 4 variants"

Detail drawer:
- master;
- 1080 export;
- vertical derivative;
- partial published derivative.

Archive row:
"Family: 4"

That may be sufficient.

A dedicated Source Families page should only be added if daily usage proves it useful.

---

# 16. Captions should remain optional phase-two GUI

Klipa makes captions look central because it is designed around Shorts/Reels creators.

Our archive workflow is more visual.

Therefore:

Phase-one GUI should not depend on captions.

Add caption tools when:
- speech/instructor clips matter;
- word-level timing exists;
- caption editing saves real external-editor work.

Until then, keep the existing Klipa caption screen as a useful reference rather than a required module.

---

# 17. Social analytics should not be a first-phase feature

The original Klipa dashboard heavily emphasizes:
- views;
- retention;
- platforms;
- publishing.

For our current problem, better first metrics are:

- sources indexed;
- hours indexed;
- jobs pending;
- blocked sources;
- candidate count;
- source-family duplicates collapsed;
- projects awaiting review;
- editor replacements;
- render/QC state.

Platform analytics may be added later if publishing feedback becomes part of the research loop.

---

# 18. Real GUI value should be measured by editor effort, not visual polish

A beautiful interface is not automatically useful.

When eventually implemented, success should be tested against tasks such as:

1. Find candidate footage for a real editorial brief.
2. Preview top options.
3. Replace one bad timeline slot.
4. Inspect source context.
5. Export an editable handoff.
6. Recover after an indexing failure.

Measure:
- clicks/steps;
- elapsed editor time;
- number of times user must leave the workbench;
- number of manual source searches;
- number of corrections after export.

If Klipa-derived design does not reduce those, visual reuse is not enough.

---

# 19. Proposed data boundary — refined and intentionally minimal

No transport decision is made here.

The frontend should eventually receive read models such as:

### SourceSummary
- id
- display name
- duration
- thumbnail/proxy
- orientation
- readiness
- warning count
- family count

### CandidateSummary
- candidate id
- source id
- preview
- display in/out
- duration
- overall score
- key score dimensions
- tags
- warning flags
- alternate count

### ProjectSummary
- project id
- brief
- target duration
- target format
- review status
- sequence variants

### JobSummary
- job id
- source/batch
- stage
- progress
- state
- failure summary

Advanced endpoints/artifacts can expose canonical provenance.

The GUI should never need direct embedding vectors or raw database implementation details.

---

# 20. Demo-mode refinement

Klipa's demo-first design is useful and should be preserved conceptually.

But fixtures need stronger labeling.

Recommended fixture mode:

- SYNTHETIC DEMO banner;
- synthetic source/candidate ids;
- impossible to export into production edit plans;
- separate fixture adapter;
- tests can run entirely against fixture data.

This gives us a safe way to build/refine the GUI before protected media is authorized.

---

# 21. Specific code-quality cautions

These are not reasons to reject Klipa. They are reasons to transplant selectively.

### Large page components

The marketing page is very large and unsuitable as a model for maintainable internal pages.

The dashboard page also contains many independent visual responsibilities.

Refinement:
split future pages into bounded components such as:
- JobQueuePanel;
- ArchiveReadinessPanel;
- CandidateGrid;
- CandidateDetailDrawer;
- ProjectSequencePanel.

### Demo domain mixed with components

lib/demo/data.ts is convenient for the demo but should become an adapter/fixture boundary rather than the domain authority.

### Cosmetic controls

Several controls look functional but are not wired.

Future workbench must not render actions that the engine cannot execute.

Disabled/pending capabilities should be explicit.

---

# 22. What we should NOT infer from Klipa

Klipa does not prove:

- that "virality scoring" is useful for our footage;
- that Kie.ai should be used;
- that Anthropic should be used;
- that Supabase is needed;
- that direct platform publishing is valuable;
- that social metrics should drive aesthetic selection;
- that 9:16 must be the only output;
- that the human editor can be removed.

Those are product assumptions from a different target market.

---

# 23. Reconsideration triggers

The favored selective-transplant decision should be reconsidered if any of the following becomes true.

### Trigger A — Licensing is clean and full-fork maintenance is demonstrably cheaper

Then a fuller fork could become rational.

### Trigger B — Klipa's component code proves harder to decouple than rewriting

Then shift toward visual-reference-only reuse.

### Trigger C — The pipeline gains a desktop-native GUI stack

For example, if a desktop runtime materially improves local media playback, filesystem integration or NLE handoff, Klipa's web components may become only a visual reference.

### Trigger D — Users beyond the owner become a real product requirement

Then auth, multi-user state, cloud storage and deployment can be reconsidered deliberately.

### Trigger E — Caption-heavy workflows dominate

Then the existing caption UI moves earlier in priority.

### Trigger F — Social publishing/analytics becomes a measured bottleneck

Then restore platform adapters and analytics surfaces.

### Trigger G — Workbench starts accumulating general-NLE features

Stop and re-evaluate scope rather than gradually rebuilding Premiere.

---

# 24. Refined take / adapt / reference / reject matrix

| Klipa area | Refined disposition | Notes |
|---|---|---|
| Theme/CSS tokens | TAKE | Strong commodity value |
| UI primitives | TAKE | Subject to reuse rights |
| TR/EN i18n | TAKE | Directly useful |
| Sidebar/topbar/layout | TAKE + ADAPT | New navigation/domain |
| ClipCard | TAKE + REBUILD DOMAIN | Good visual skeleton |
| Generic table/chart/KPI | TAKE | Feed real internal metrics |
| Dashboard page | REFERENCE + PARTIAL EXTRACTION | Too domain-heavy/large wholesale |
| Clips page | REFERENCE + ADAPT | Candidate grid pattern |
| Captions page | DEFERRED ADAPT | Useful later |
| Settings page | REFERENCE | Capability state must be real |
| Demo data layer | KEEP AS FIXTURE PATTERN | Never authority |
| Marketing page | REJECT FOR INTERNAL TOOL | Not current objective |
| Auth demo | REJECT | Fake auth |
| Pricing/subscriptions | REJECT | Irrelevant |
| Kie.ai declaration | REJECT AS EVIDENCE | No implementation |
| Anthropic declaration | REJECT AS EVIDENCE | No implementation |
| Supabase declaration | DEFER | Not justified now |
| Direct publishing | DEFER | Not current hard problem |
| Social analytics | DEFER | Later feedback loop |
| Virality score | REPLACE | Use task-specific editorial scoring |
| Fake analyze/waveform | REPLACE | Real pipeline data only |

---

# 25. Refined architectural statement

The cleanest future relationship is:

    Immutable Archive
          |
          v
    Video Intelligence Pipeline
    - inventory/provenance
    - scene/shot structure
    - representations
    - source-family evidence
    - retrieval
    - scoring
    - measured refinement
    - edit plans
    - render/QC
          |
          v
    Presentation / Editorial Adapter
          |
          v
    Klipa-derived Workbench
    - Overview
    - Archive
    - Search
    - Projects
    - Jobs
    - Settings
          |
          v
    Human editorial decision / NLE handoff

Klipa is not a pipeline stage.

It is a client of the pipeline.

That distinction should remain hard.

---

# 26. What this refinement changes relative to the first analysis

The first analysis remains valid as broad opportunity discovery.

This second pass narrows the actionable interpretation in five ways:

1. **GUI reuse is now the primary reason Klipa matters.**
2. **Selective transplant is favored over turning Klipa itself into the product.**
3. **Initial GUI scope is reduced to six core areas.**
4. **SaaS/provider/social features are explicitly de-prioritized rather than merely "later."**
5. **Unverified template licensing is recorded as a real pre-copy checkpoint.**

It also makes a stronger YAGNI decision:

> We do not need every good idea from Klipa in the first workbench iteration.

---

# 27. Current disposition

**VERIFIED**
- Klipa head is unchanged at 887ad5ea8334cc58a2f1b19b5d702efd4cc05bc9.
- It remains principally a functioning frontend/demo.
- The earlier Klipa analysis remains preserved at its own commit.
- Video Intelligence Pipeline canonical main remains separate from this planning branch.

**FAVORED BRAINSTORM DIRECTION**
- Reuse Klipa selectively as an editor/workbench GUI donor.
- Keep Video Intelligence Pipeline as backend/evidence authority.
- Start from the smallest useful internal workbench.
- Prefer reusable components/shell over full-page/full-repo copying.
- Verify source-code reuse rights before literal transplantation.

**PENDING**
- owner approval of any future actual GUI design;
- license/terms verification if code is to be copied;
- decision on GUI-to-engine transport;
- decision on packaging/runtime;
- actual workbench spec.

**NOT AUTHORIZED**
- copying Klipa code into Video Intelligence Pipeline;
- implementation/scaffolding;
- dependency installation;
- provider/cloud activation;
- real/protected archive use;
- model downloads;
- Gate promotion;
- production deployment.

---

## 28. Bottom line

Klipa should not be treated as "a failed clip generator."

For this project, its most valuable asset is simpler:

> It is a partially finished visual shell that can save us from rebuilding generic editorial-web-app UI from zero.

The right move is not to rescue its fake backend.

The right move, if and when implementation is authorized, is to **salvage the useful shell, discard the product baggage, and connect a much smaller workbench to the real pipeline through a strict adapter boundary.**

That is the refined conclusion after the second six-cycle pass.
