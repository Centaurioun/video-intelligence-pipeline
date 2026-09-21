# TASK PACKET — Real-Source FVS Integration Design v1

**Packet ID:** `VIP-REAL-SOURCE-FVS-DESIGN-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Mode:** architectural design only; no product implementation  
**Planning branch:** `planning/real-source-fvs-integration-v1`  
**Canonical main authority:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`  
**Latest real-pilot evidence branch:** `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`  
**Local-semantic implementation branch:** `integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`  
**Functional vertical-slice branch:** `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

---

## 1. Objective

Design the next product milestone after the successful bounded real local semantic pilot.

Target product outcome:

```
explicitly authorized developer-local real media
-> measured real source inventory/probe
-> frozen local SigLIP semantic retrieval
-> ranked NON-BINDING candidate
-> source-native measured PTS refinement
-> persisted review bundle
-> AWAITING_EDITORIAL_DECISION
-> explicit human decision artifact
-> versioned REAL edit-plan revision
-> non-production local preview
-> verifier + technical QC
-> digest-bound receipt
```

The architecture must preserve the separation between:

- model retrieval evidence;
- measured temporal authority;
- human editorial authority;
- non-production preview;
- production/export authority.

This Goal writes the architecture spec only.

Do NOT write production code or an implementation plan in this Goal.

---

## 2. Product intent

The next useful user-facing capability is not another isolated retrieval demo.

The user should be able to start from one explicitly authorized real local video and a natural-language query, obtain ranked candidate moments, deterministically refine a chosen candidate against the named source bytes, inspect that evidence, make an explicit human decision, obtain a versioned edit plan, and optionally produce a **non-production preview** that can be verified and QC'd.

The system must never silently turn:

- a model Top-1 result into a human editorial decision;
- a semantic timestamp into an exact edit boundary;
- a bare human string into production/export authority;
- a preview render into production export;
- a real-media authorization for one file into archive-wide authorization.

---

## 3. Verified starting evidence

### 3.1 Functional vertical slice

`integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

Existing local/synthetic chain already covers:

- source inventory;
- semantic retrieval adapter;
- source-native deterministic refinement;
- explicit editorial-decision bridge;
- versioned Gate-3 plan model;
- synthetic render adapter;
- verifier;
- technical QC;
- receipt.

### 3.2 Real local semantic implementation

`integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`

Existing real/local capability includes:

- frozen local SigLIP loading;
- explicit semantic-space identity;
- persistent local index/search;
- offline/local-only controls;
- explicit real-media authorization boundary;
- fail-closed no-auth behavior.

### 3.3 Exact real-media pilot

`experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`

The bounded authorized pilot demonstrated:

- exact source SHA unchanged before/after;
- 59 real index rows at 4.5 s sampling;
- 52.55 s index wall time;
- seven frozen queries;
- two same-shape query invocations byte-identical;
- frozen anchor rubric: 7 STRONG / 0 USEFUL / 0 WEAK / 0 MISS;
- 7/7 Top-1 source-native refinements binding-eligible;
- no provider/cloud activity observed;
- no model download.

See:

- `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`
- `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`

### 3.4 Pilot-discovered real-source fixes

Do not design from the pre-pilot local-semantic implementation tip alone.

The pilot added tested real-source fixes at:

`0a1c1a0218643b05d6c3652d1d08ac6d201d7094`

Changed paths:

- `src/gate3/container.py`
- `experiments/persistent_local_index/local_model.py`

The design must explicitly preserve/integrate these fixes.

---

## 4. Known architectural gap

The current public `vip_fvs` service is still primarily synthetic.

Current problems to resolve in the design:

1. `SyntheticVerticalSliceServices` materializes synthetic source-native media rather than consuming the actual authorized real source as refinement authority.
2. `source_adapter.inventory_source()` still uses a synthetic probe seam and therefore is not yet the correct real-media inventory/probe boundary.
3. The current coordinator can accept local semantic runtime configuration, but there is no complete real-source service composing real inventory/probe -> real retrieval -> real measured refinement -> review pause -> decision resume.
4. The current synthetic editorial path uses `SYNTHETIC_HUMAN`; real editorial flow must not auto-promote a model choice.
5. Current `SyntheticRenderAdapter` explicitly refuses production/REAL scope. It must not be weakened to accept real media.
6. A non-production real-source preview capability, if designed, must be a distinct adapter with explicit non-production semantics.
7. Receipt/QC logic must not claim production/export authority merely because a REAL plan exists.
8. Current Gate-3 `EditorialDecision.principal_authority_evidence` remains unavailable; a bare human principal can support a REAL plan structure but not production export authority.

---

## 5. Selected architecture hypothesis

Use this as the preferred hypothesis unless repository evidence strongly falsifies it:

### Two-phase real-source FVS service

Phase 1:

```
authorized real source
-> measured real inventory/probe
-> real local semantic retrieval
-> source-native measured refinement
-> ReviewBundle
-> AWAITING_EDITORIAL_DECISION
```

Phase 2:

```
ReviewBundle
+ explicit HumanDecisionArtifact
-> REAL EditPlanRevision
-> export_eligible = false
-> optional separately-authorized non-production preview
-> verifier/QC
-> digest-bound receipt
```

The model never auto-accepts its own Top-1 result.

The pause/resume boundary is a durable artifact boundary, not only an in-memory callback.

---

## 6. Alternatives that must be compared

Compare at least these approaches:

### A — Two-phase real-source service with durable ReviewBundle
Recommended hypothesis.

Pros:
- explicit human authority boundary;
- resumable;
- inspectable;
- preserves exact refinement evidence;
- minimizes accidental model->editorial promotion.

Cons:
- introduces one additional persisted artifact and resume step.

### B — One-shot real FVS command that auto-selects Top-1
Must be treated skeptically.

Evaluate why this risks collapsing model inference into editorial authority.

### C — Keep retrieval/refinement and editorial/render as separate manual CLIs connected only by filenames
Evaluate whether this is simpler or whether it leaves provenance/resume too fragile.

### D — Generic workflow/orchestration framework first
Evaluate and reject unless there is strong evidence it is already justified.

Prefer YAGNI and the smallest explicit service boundary.

---

## 7. Required parallel design-investigation lanes

Use approximately 10–16 genuinely independent read-only lanes where useful.

### Lane A — real-source inventory/probe seam
Inspect current Gate-0 inventory/probe contracts.

Determine the smallest real-media probe path that can replace the synthetic `_synthetic_probe()` seam without introducing provider/cloud or archive discovery.

Answer:
- exact source of ffprobe/stream/timebase evidence;
- selected-stream identity;
- source digest/revision handling;
- whether new Gate-0 code is needed or existing code can be reused.

### Lane B — current FVS coordinator decomposition
Inspect current `vip_fvs.coordinator`.

Map:
- what is reusable;
- what is synthetic-only;
- which responsibilities should move into a new `RealSourceVerticalSliceServices`;
- whether the stage-order abstraction is worth preserving.

### Lane C — real retrieval/refinement bridge
Inspect the successful real-pilot code/evidence.

Design the exact interface from:
- `SearchHit`
to:
- measured real source;
- selected stream;
- exact measured PTS table;
- `refine_retrieval_candidate`;
- binding refinement record.

Do not introduce seconds/FPS arithmetic.

### Lane D — ReviewBundle
Design a versioned durable artifact containing at minimum:
- run ID;
- source revision ID;
- source SHA;
- policy/authorization ref;
- query;
- generation ID;
- semantic-space ID;
- candidate hit data;
- binding refinement ID;
- refinement evidence digest;
- human-readable temporal presentation only as derived display;
- review status;
- no decision yet.

Determine whether it should be JSON schema-backed.

### Lane E — explicit human decision artifact
Design exact decision artifact requirements.

It must bind:
- review bundle digest;
- refinement ID;
- refinement evidence digest;
- source revision;
- plan revision target;
- human principal reference;
- decision class;
- rationale;
- optional accepted sub-interval/requested modification.

It must not be creatable by the model path.

### Lane F — plan construction
Inspect `vip_fvs.editorial_plan`, `gate3.editorial`, `gate3.plan`.

Determine:
- how a real human decision can create a REAL plan;
- what remains structurally valid but non-exportable;
- how plan revisioning/supersedes should work;
- how source/evidence digests stay pinned.

### Lane G — timeline placement/mapping
Inspect Gate-3 placement/timeline code.

Design the minimum placement for a single accepted refined interval:
- timeline domain;
- timeline start/end;
- source interval reference;
- decision ref;
- mapping artifact ref.

Avoid inventing multi-track editing features.

### Lane H — non-production real preview adapter
Design a **distinct** adapter.

Must:
- never reuse/relax `SyntheticRenderAdapter`;
- accept only an explicit non-production preview scope;
- produce local preview bytes;
- attribute exact source, plan revision, mapping/placement, output digest;
- remain production/export ineligible;
- fail closed when given production/export request.

Evaluate whether FFmpeg-based local preview is the minimal mechanism.

Do not implement or execute real-media preview in this design Goal.

### Lane I — verifier/QC/receipt seam
Inspect existing Gate-3 verifier/QC/receipt code.

Determine:
- what can be reused unchanged;
- what evidence a real-source preview must provide;
- whether current receipt semantics can truthfully represent non-production preview;
- how to avoid synthetic-specific NOT_OBSERVED labels being misapplied to real source execution.

### Lane J — authorization model
Design authorization separation for:
1. retrieval/refinement;
2. human-decision processing;
3. non-production preview execution;
4. production export.

The previous real-pilot authorization must not automatically authorize preview/render.

### Lane K — CLI / UX flow
Design the smallest developer-facing interface.

Candidate:

```
vip-fvs real prepare ...
# emits review bundle and exits AWAITING_EDITORIAL_DECISION

vip-fvs real decide --review <bundle> --decision-file <json> ...
# emits versioned plan; no preview unless separately authorized

vip-fvs real preview --plan <plan> --preview-authorization <json> ...
# optional; non-production only
```

Compare against one command with `--decision-file`.

### Lane L — resume/idempotency
Design:
- rerunning prepare;
- replaying same decision;
- changing decision;
- new plan revision;
- stale review bundle after source/model/index change;
- receipt/run directory identity.

### Lane M — evidence classes
Map each artifact/claim to:
- MEASURED
- MATCHED
- VISUALLY_OBSERVED
- AUDIO_OBSERVED
- EDITORIAL_INFERENCE

Preserve `NOT_OBSERVED` only as state marker.

### Lane N — security/offline boundary
Ensure design preserves:
- explicit absolute local model root;
- exact model digest/revision;
- structural local-only model loading;
- no hidden provider fallback;
- OS-level egress denial remains optional/not-observed unless separately implemented.

### Lane O — testing strategy
Design synthetic/injected tests that can prove the implementation without needing a newly authorized real-media preview.

Include:
- real-service orchestration with synthetic container fixtures;
- pause at editorial boundary;
- decision digest mismatch;
- stale bundle;
- plan non-exportability;
- preview adapter refusal of production scope;
- receipt/QC contradictions;
- VFR PTS preservation.

### Lane P — architecture critique
Challenge whether a new real-source service is genuinely needed or whether existing components can be composed with a smaller adapter.

Reject unnecessary frameworks.

---

## 8. Hard design decisions to answer

The spec must answer concretely:

1. What exact new public service/module owns the real-source path?
2. Does real Gate-0 inventory/probe require a new adapter or only composition of existing code?
3. What is the exact `ReviewBundle` schema?
4. What is the exact terminal state before human input?
5. How is an explicit human decision provided and validated?
6. Can a REAL plan be created without production/export authority? Explain precisely.
7. What is the minimum timeline placement model for a single accepted clip?
8. Is a new `LocalPreviewAdapter` needed?
9. If yes, what exact non-production scope and refusal rules does it enforce?
10. Does preview execution require a new explicit owner authorization? Expected answer: yes.
11. What existing Gate-3 verifier/QC/receipt pieces can remain unchanged?
12. What synthetic-specific code must never be reused for real claims?
13. What is the CLI/API flow?
14. What artifacts make the flow resumable?
15. What invalidates a review bundle?
16. What invalidates an editorial decision?
17. What invalidates a plan?
18. What future step still requires explicit owner authorization?
19. Which pilot-discovered fixes must be integrated into the future implementation base?
20. What is explicitly out of scope?

---

## 9. Required invariants

The design must preserve all of these:

- source media immutable;
- exact source SHA checked at load-bearing boundaries;
- one explicit selected stream;
- real probe evidence is measured, not synthetic;
- semantic retrieval evidence is MATCHED and NON-BINDING;
- semantic timestamps never become exact edit boundaries;
- exact temporal work uses source-native integer PTS/timebase;
- never VFR seconds × nominal FPS;
- refinement must rebind to named original source bytes;
- model cannot make editorial decision;
- human decision must bind exact refinement evidence;
- plan revisions are versioned/digest-addressed;
- bare human principal does not create production export authority;
- REAL plan may exist while `export_eligible=False`;
- synthetic renderer remains synthetic-only;
- non-production preview, if introduced, is a distinct capability;
- real preview execution requires separate explicit current authorization;
- production render/export remains unauthorized;
- protected/archive media remains unauthorized;
- provider/cloud/model download remains unauthorized;
- no Gate promotion;
- no Gate-1 winner claim;
- no Gate-2 scale promotion.

---

## 10. Implementation-base decision

The future implementation plan must NOT silently start from:

`integration/local-semantic-pilot-v1@ca3e1785...`

if that would lose the real-pilot fixes.

The spec must choose one of:

### Preferred
Base future implementation on:

`experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`

if that branch is a clean descendant and contains only acceptable pilot fixes/evidence.

### Alternative
Create a clean integration base from the implementation branch and explicitly cherry-pick/reimplement the tested fixes from:

`0a1c1a0218643b05d6c3652d1d08ac6d201d7094`

The spec must justify the choice.

Do not rewrite historical experiment evidence.

---

## 11. Design output

Write exactly one durable spec:

`docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md`

Target roughly 2,500–4,000 words.

Required sections:

1. `Purpose and User Workflow`
2. `Verified Starting State`
3. `Selected Architecture`
4. `Alternatives Considered`
5. `Implementation Base and Pilot-Fix Preservation`
6. `Real Source Inventory / Probe Boundary`
7. `Real Retrieval and Measured Refinement`
8. `ReviewBundle and Pause/Resume Contract`
9. `Human Editorial Decision Contract`
10. `REAL Edit Plan and Timeline Placement`
11. `Non-Production Preview Architecture`
12. `Verifier / QC / Receipt Flow`
13. `Authorization Boundaries`
14. `Developer CLI / API`
15. `Evidence Semantics`
16. `Failure / Staleness / Idempotency Rules`
17. `Testing Strategy`
18. `Implementation Units`
19. `Explicitly Deferred / Out of Scope`
20. `Risks and Reconsideration Triggers`
21. `Owner Review Gate`

---

## 12. Implementation-unit shape

Identify approximately 6–9 future implementation units, but do NOT write the detailed implementation plan yet.

Likely units may include:

- real Gate-0 probe/inventory adapter;
- real-source service/coordinator;
- ReviewBundle schema/persistence;
- human decision artifact validation;
- real plan/placement bridge;
- non-production preview adapter;
- verifier/QC/receipt integration;
- CLI/resume/idempotency tests.

Each unit should state:
- purpose;
- primary owned paths;
- dependencies;
- acceptance condition.

Do not inflate into dozens of plan tasks.

---

## 13. Design self-review

Before committing:

- scan for TODO/TBD/placeholders;
- verify every referenced SHA/path;
- verify the proposed base retains pilot-discovered fixes;
- ensure no synthetic probe is used as real evidence;
- ensure no synthetic renderer is relaxed to accept real media;
- ensure no model auto-decision path exists;
- ensure a human decision cannot create export authority by declaration alone;
- ensure real preview remains separately authorized;
- ensure production export remains out of scope;
- ensure no provider/model download is implied;
- ensure no hidden Gate promotion;
- ensure the architecture remains small enough for one implementation plan;
- remove unnecessary generic abstractions.

No certification wave.

---

## 14. Orchestration / remote durability

Read and follow:

- `AGENTS.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`

Main and all children use GPT-5.6 Luna / Medium.

Main = scheduler / adjudicator / synthesizer / verifier.

Use clean-context read-only children and file-backed detailed scratch.

At Goal start:

1. `git fetch --prune origin`;
2. verify canonical `main`;
3. synchronize `planning/real-source-fvs-integration-v1`;
4. record exact starting SHAs;
5. preserve unknown dirty state.

At Goal end:

1. commit the design spec;
2. push planning branch;
3. fetch again;
4. require local planning HEAD == remote planning HEAD;
5. verify canonical main remained unchanged.

Do not implement product code.

---

## 15. Terminal envelope

Return only:

```
REAL_SOURCE_FVS_DESIGN_DISPOSITION=<READY_FOR_OWNER_REVIEW|BLOCKED>
DESIGN_BRANCH=planning/real-source-fvs-integration-v1
DESIGN_COMMIT=<sha or NONE>
DESIGN_PATH=docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md
SELECTED_ARCHITECTURE=<compact phrase>
IMPLEMENTATION_BASE=<exact sha/ref or unresolved>
PILOT_FIXES_PRESERVED=<YES|NO|UNRESOLVED>
REAL_SOURCE_PROBE_DESIGN=<compact phrase>
REVIEW_BUNDLE=<YES|NO>
EDITORIAL_PAUSE=<YES|NO>
MODEL_AUTO_DECISION_ALLOWED=NO
REAL_PLAN_EXPORT_ELIGIBLE=NO
NON_PRODUCTION_PREVIEW_ADAPTER=<YES|NO|UNRESOLVED>
REAL_PREVIEW_AUTH_REQUIRED=YES
PRODUCTION_EXPORT_AUTHORIZED=NO
IMPLEMENTATION_UNIT_COUNT=<n or unknown>
GATE1_REQUIRED=NO
GATE2_REQUIRED=NO
TOP_BLOCKERS=<none or concise list>
NEXT_STEP=Owner reviews the pushed written spec before implementation planning.
```

Do not paste the full spec or child reports into chat.
