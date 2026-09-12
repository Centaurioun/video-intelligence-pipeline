# Source identity

- **Logical ID:** `recurser`
- **Repository:** [aahilshaikh-twlbs/Recurser](https://github.com/aahilshaikh-twlbs/Recurser)
- **Source URL / local checkout:** `https://github.com/aahilshaikh-twlbs/Recurser.git` / `external/recurser`
- **Relationship:** upstream public repository (`isFork: false`, no GitHub parent observed). **No Centaurioun fork was observed** in the visible namespace lookup on 2026-09-11; this source is therefore the upstream repository, not a user fork.
- **Default branch:** `main`; GitHub-reported repository size: about 848 KB; observed sparse checkout: about 336 KB including Git metadata.
- **Capture date:** 2026-09-11. The checkout is shallow and sparse.

# Exact analyzed revision

- **Commit:** `9cda1a291e6aa08eb293d8d93e4b1458e68faa64`
- **Observed commit subject/date:** `SAFE: update font weights and sizes 2` / 2025-12-15.
- **Sparse scope observed:** README/architecture documentation, dependency snapshots, frontend API proxy/status/UI loop surfaces, and selected UI initiation forms.

# Purpose

Recurser is a video-generation validator that documents an iterative `create -> analyze -> score -> revise` loop. It combines generated or uploaded video, provider analysis/search, a quality score, prompt revision, and a bounded number of further generations.

# Why it matters to this project

Only the feedback-loop topology is relevant here. It is a conceptual reference for a future `edit -> render -> QC -> revise` loop, including explicit status, thresholds, retry limits, logs, and human-visible progress. It is not a reel editor, archive retriever, deterministic QC system, or approved generation stack.

# Relevant architecture

The documented architecture is `Next.js frontend -> Next API proxy -> FastAPI backend -> provider services -> SQLite/status logs -> polling UI`. Documentation describes an analysis/enhancement cycle involving TwelveLabs analysis/search, Google video generation, and prompt enhancement. The selected frontend confirms that generate/upload/playground forms send a confidence threshold and bounded iteration count through an API proxy; status and log views poll backend-derived state.

The full backend implementation is intentionally not in the curated corpus, so detailed backend execution claims remain documentation-derived unless separately marked.

# Data flow

1. A user initiates a generated, uploaded, or existing-video workflow with a threshold and maximum iterations.
2. The browser posts through the generic API proxy to a backend service.
3. The documented backend indexes/analyzes video, calculates a quality/confidence result, and either completes or derives a revised generation prompt.
4. The UI polls status/log endpoints and renders iteration count, confidence, completion/failure, and recent logs.
5. Conceptual adaptation for this project is: `edit -> render -> QC evidence -> constrained revision proposal -> human/automation gate`.

# Relevant interfaces

- `frontend/src/app/api/[...path]/route.ts` — browser/backend proxy for GET/POST/PUT/DELETE requests and upload forwarding.
- `frontend/src/lib/api.ts` — request wrapper, upload helper, and generation/upload endpoint use.
- `frontend/src/components/VideoGenerationForm.tsx`, `VideoUploadForm.tsx`, `PlaygroundEnhanceForm.tsx` — loop initiation, threshold, and retry/iteration inputs.
- `frontend/src/components/ProjectStatus.tsx` and `frontend/src/app/status/page.tsx` — polling-based loop observability and terminal state UI.
- `docs/ARCHITECTURE.md` and `README.md` — claimed provider roles, database/status topology, and loop narrative.

# Reuse hypothesis

**PRELIMINARY CLASSIFICATION: REIMPLEMENT CONCEPT / OPTIONAL.**

Reimplement only the bounded, observable feedback-loop concept after the architecture audit. Do not wrap or copy the provider-specific generation/detection system. Any future render-QC loop must preserve originals, retain reproducible measured/observed evidence, control cost/retries, and require the architecture-approved decision boundaries.

# Key files

Twelve compact source files are selected for `reference-pack/recurser/source/`:

- `LICENSE.md`, `README.md`, `docs/ARCHITECTURE.md` — declared MIT license, stated workflow, and component topology.
- `backend/requirements.txt`, `frontend/package.json` — dependency snapshots and likely-version-drift context.
- `frontend/src/app/api/[...path]/route.ts`, `frontend/src/lib/api.ts` — proxy/request boundaries.
- `frontend/src/app/status/page.tsx`, `components/ProjectStatus.tsx` — status handoff and polling observations.
- `components/VideoGenerationForm.tsx`, `VideoUploadForm.tsx`, `PlaygroundEnhanceForm.tsx` — three loop-entry modes and bounded iteration inputs.

# What was intentionally omitted from the curated pack

- **`backend/app.py` and `frontend/src/lib/config.ts` are deliberately omitted because pre-curation screening observed credential-shaped literals.** Their contents were not copied into the reference pack or reproduced in this note.
- Other backend source, generated/uploaded videos, SQLite data, logs, caches, frontend dependencies, and full Git history.
- `docs/FEATURES.md` and redundant frontend components were inspected only as needed; they are not copied because the selected architecture/status files cover the relevant loop evidence.

# Known limitations / outdated assumptions

- The feedback loop is tailored to AI-video generation and provider-specific artifact scoring, not to source-preserving editorial QC.
- Documentation is internally inconsistent about prompt-enhancement provider(s), and dependency snapshots indicate older provider/client/runtime assumptions. Treat the exact provider/model claims as **PARTIALLY_VERIFIED** documentation, not current facts.
- The selected UI includes deployment-specific operational identifiers; do not propagate such values into future configuration or source control.
- Documentation mentions automatic temporary-file cleanup; no future adaptation may delete original media or use cleanup logic without explicit, scoped policy.
- Quality/confidence is an application-specific heuristic, not a measured evidence class, a human creative judgment, or a deterministic frame-quality guarantee.
- No backend/server/provider execution occurred in Phase 0, so end-to-end loop, retries, scores, and security claims are **NOT_OBSERVED**.

# Open architecture questions

1. What QC evidence can be measured deterministically versus visually observed or editorially inferred?
2. Which render/QC failures may trigger an automated proposal, and which require human approval?
3. How should revision history, source ranges, outputs, prompts, provider/model versions, and costs be recorded without deleting media?
4. What bounded retry/cost/timeout rules prevent a QC loop from becoming an uncontrolled generation workflow?
5. Is a QC loop part of the minimum PoC or explicitly deferred until retrieval/edit-export is proven?

# Verification state

| Item | State | Evidence |
|---|---|---|
| Source identity and upstream status | VERIFIED | GitHub metadata and origin remote were inspected; upstream reports `isFork: false`. |
| Default branch and pinned analyzed SHA | VERIFIED | `main` and `9cda1a29...aa64` were read from the sparse checkout. |
| Centaurioun fork | NOT_OBSERVED | Direct `Centaurioun/Recurser` lookup and visible-namespace search found no matching fork. |
| Credential-risk exclusions | VERIFIED | Git tree paths were confirmed and pre-curation screening required `backend/app.py` and `frontend/src/lib/config.ts` to remain omitted. |
| Curated source snapshots | VERIFIED | Scoped `build-reference-pack.py --check` verified all 12 selected snapshots. |
| Frontend proxy/status-loop surfaces | VERIFIED | Selected frontend/docs files were inspected statically. |
| Backend/provider runtime behavior, scores, and security claims | NOT_OBSERVED | No backend source execution, API key, media, or provider call was used. |
