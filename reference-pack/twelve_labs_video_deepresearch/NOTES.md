# Source identity

- Logical id: `twelve_labs_video_deepresearch`.
- Observed local research checkout: `external/twelve_labs_video_deepresearch`.
- Observed origin: `https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch.git`.
- Capture date: 2026-09-11. It is a detached, sparse `blob:none` external reference checkout.
- The Phase-0 workspace contains this upstream checkout; a corresponding `Centaurioun` fork is `NOT_OBSERVED` in the local reference set. This is not a claim about inaccessible/deleted/renamed repositories.
- No standalone license/notice/copying file was observed at the analyzed revision.

# Exact analyzed revision

- Observed remote default branch: `main`.
- Analyzed commit: `07efb1f0c267caa050b5470ca49b60aae9eb1f95`.
- No provider calls, uploads, research queries, citation validation, or streaming response was executed during Phase 0.

# Purpose

This application chains video understanding to external web research: analyze an indexed video with TwelveLabs, insert that result into a research prompt, then send the enriched query to Perplexity Sonar and display its response/citations.

# Why it matters to this project

It is evidence for a possible **optional** downstream enrichment boundary: video-derived observations should be separable from later external research. It is not evidence that external research belongs in the core archive index or that its claimed citations are independently verified.

# Relevant architecture

- A Flask application registers API routes and configures CORS/environment-backed provider settings.
- `TwelveLabsService` wraps indexes, video details, upload/task polling, and analysis requests.
- `SonarService` wraps a Perplexity chat-completions request with a source-configured `sonar` model.
- Route code loads separate video-analysis and research prompt templates, then implements a workflow generator that yields JSON lines through a `text/event-stream` response.
- The architecture is directly coupled to provider IDs, API formats, environmental keys, and a source-specific user flow.

# Data flow

```text
selected provider index + video id + user research query
  -> video details / TwelveLabs analysis
  -> analysis result interpolated into research prompt
  -> Sonar/Perplexity research request
  -> streamed workflow status/results to browser
```

An upload route can save an uploaded file temporarily, submit it to a configured provider index, then delete the temporary file. It is not an archive-preserving ingestion workflow.

# Relevant interfaces

- `backend/routes/api_routes.py` contains routes for indexes/videos, upload, video details, analysis, Sonar research, and `POST /api/workflow` streaming orchestration.
- `backend/service/twelvelabs_service.py` is the video-provider/client seam; `backend/service/sonar_service.py` is the external-research seam.
- `backend/instructions/video_analysis_prompt.md` and `research_prompt.md` make the analysis-to-research handoff explicit.
- `backend/.env.example` is a safe placeholder configuration contract; no actual values are reproduced in this note.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **OPTIONAL**, and **BENCHMARK ONLY**.

Potential future use is a gated, post-retrieval enrichment workflow. Do not make it core archive architecture, reuse its source code, accept user-supplied provider keys through requests, or treat its responses as verified citations without a separate evidence/citation policy.

# Key files

- `README.md` — stated product scope, provider assumptions, and installation topology.
- `backend/app.py` — Flask bootstrap, environment configuration, logging, and CORS setup.
- `backend/routes/api_routes.py` — analysis-to-research orchestration and streaming contract.
- `backend/service/twelvelabs_service.py` — indexed-video/provider task seam.
- `backend/service/sonar_service.py` — downstream research-provider seam.
- `backend/instructions/video_analysis_prompt.md` and `research_prompt.md` — explicit prompt handoff.
- `backend/.env.example` — placeholder-only configuration names.

# What was intentionally omitted from the curated pack

The selection manifest marks this reference `copy_source: false`; no raw third-party source is committed. Omitted material includes backend/frontend code, public/demo media/assets, `__pycache__`, runtime logs, temporary uploads, lock files, provider configuration, and all credentials. Targeted source remains in `external/twelve_labs_video_deepresearch` at the recorded SHA.

# Known limitations / outdated assumptions

- No reusable license declaration was observed.
- The source is provider-specific (TwelveLabs/Pegasus-style analysis and Perplexity Sonar) and does not demonstrate provider neutrality, local inference, archive segmentation, vector retrieval, or canonical source provenance.
- Analysis and research prompts are free text; a structured source schema, evidence labels, citation validation, model/prompt provenance record, and temporal precision contract are not observed.
- A workflow route logs the full request JSON before extracting a client-supplied TwelveLabs key. This can expose supplied credentials in logs; no real key is reproduced or tested here.
- The source accepts/uses API-key values through request or environment paths and has no observed durable user/authz/provenance boundary suitable for production reuse.
- Temporary local upload cleanup conflicts with a source-media-preservation rule if transplanted blindly.
- Claimed citation/research usefulness and provider-version compatibility are unexecuted source assertions; live results, citation correctness, rate/cost behavior, and SSE reliability are `NOT_OBSERVED`.

# Open architecture questions

- Should externally researched context ever be stored with archive segments, and how will it remain clearly separate from measured/observed footage evidence?
- What consent, privacy, citation, cost, and secret-management gates are required before optional cloud research enrichment?
- What normalized handoff schema links a reviewed video observation to a downstream research query without passing raw credentials or unbounded prompts?
- Is an agent/UI streaming interface useful only after provider-neutral archive retrieval exists?

# Verification state

- **VERIFIED:** local origin/default branch/SHA, sparse source paths, prompt handoff, and static route/service/security observations.
- **PARTIALLY_VERIFIED:** absence of a Centaurioun checkout/fork in the current workspace; this does not prove global nonexistence.
- **NOT_OBSERVED:** live video analysis, external research/citations, streaming behavior, upload reliability, provider security, accuracy, or cost.
- **NOT_APPROVED:** core-architecture role, credential/request patterns, source-media cleanup, provider/model choice, or source-code reuse.
