# Source identity

- Logical id: `sage`.
- Observed local research checkout: `external/sage`.
- Observed origin: `https://github.com/Centaurioun/SAGE.git`.
- Capture date: 2026-09-11. The checkout is a detached, sparse `blob:none` reference clone.
- The checked README states that the project is MIT-licensed, but no standalone license file was observed in the analyzed tree. This is source-declared licensing context, not a completed legal assessment.

# Exact analyzed revision

- Observed remote default branch: `main`.
- Analyzed commit: `fe6facc507fb7b65e806adc45224b971aca3fc1e`.
- No S3 upload, provider embedding, comparison, browser session, or deployment was executed; all behavior below is static-source evidence.

# Purpose

SAGE is a two-video, clip-embedding comparison application. It uploads a pair of videos, obtains provider embeddings, compares corresponding temporal segments, and visualizes detected distance intervals in synchronized playback.

# Why it matters to this project

It is high-value evidence for clip-level temporal comparison, paired-player/timeline UX, validation of derived segment coverage, and the separation of numeric comparison intervals from a later narrative interpretation. It is not an archive semantic-search or production security reference.

# Relevant architecture

- A FastAPI backend streams uploads to S3 multipart storage, creates TwelveLabs embedding tasks with `video_clip_length=2` and clip/video scopes, polls task status, validates segments, and keeps job/embedding state in process memory.
- It compares segment `i` of one video directly with segment `i` of the other and emits `{start_sec, end_sec, distance}` intervals above a threshold.
- The Next.js frontend has upload/job states, paired playback with shared seek, difference markers, a threshold control, and a separate optional narrative-analysis action.
- The source uses S3, TwelveLabs, and OpenAI-specific paths; it is not a provider-neutral abstraction.

# Data flow

```text
two uploaded files
  -> streamed S3 multipart objects
  -> presigned provider access URLs
  -> fixed two-second clip/video embedding task
  -> in-memory embedding/job state + coverage validation
  -> ordinal segment-pair distance comparison
  -> thresholded time intervals
  -> synchronized timeline / optional narrative display
```

The emitted seconds represent provider clip intervals in a two-video comparison. They are not demonstrated as source PTS, frame-accurate cuts, archive-search hits, or robust temporal alignment across edited sources.

# Relevant interfaces

- Backend routes include API-key validation, upload-and-generate-embeddings, job status/cancellation, pair comparison, presigned playback, and optional narrative analysis in `backend/app.py`.
- `DifferenceSegment` carries `start_sec`, `end_sec`, and `distance`; `frontend/src/lib/api.ts` provides typed browser contracts for upload/status/compare/playback.
- `frontend/src/app/page.tsx` exposes queued/processing/ready/error/cancelled UX; `frontend/src/app/analysis/page.tsx` provides the paired timeline and thresholded differences.
- `docs/LARGE_VIDEO_HANDLING.md` and `docs/UPLOAD_PROCESS.md` document source-intended validation/transport behavior. They are documentation evidence, not measured performance proof.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **OPTIONAL**, and **BENCHMARK ONLY**.

Useful concepts are immutable-media-aware transport, explicit job states, segment coverage checks, typed interval results, and a timeline that keeps measured distances separate from narrative interpretation. Do not adapt the raw application, provider coupling, or credential handling into product code.

# Key files

- `README.md` — project scope and stated limitations/licensing.
- `backend/app.py` — upload, embedding, in-memory lifecycle, interval comparison, and security-sensitive behavior.
- `frontend/src/lib/api.ts` — typed browser/API boundary.
- `frontend/src/app/page.tsx` — upload/job-state UX.
- `frontend/src/app/analysis/page.tsx` — paired playback, interval timeline, threshold, and narrative display.
- `docs/LARGE_VIDEO_HANDLING.md` — coverage/task-validation ideas for long media.
- `docs/UPLOAD_PROCESS.md` — multipart upload/immutable-media intent.
- `docs/DEVELOPER_GUIDE.md` — documented architecture assumptions.

# What was intentionally omitted from the curated pack

The current selection manifest marks SAGE `copy_source: false`; raw third-party code is not committed. Omitted material includes backend/frontend implementation, potentially large repository assets, dependency/build products, uploads, local SQLite state, caches, provider configuration, media, and generated artifacts. Targeted source remains only in `external/sage` at the recorded SHA.

# Known limitations / outdated assumptions

- The source assumes two videos and compares corresponding segment positions; general archive retrieval, cross-video temporal alignment, vector-store search, and duplicate provenance are not observed.
- The fixed two-second clip request is a source setting, not a validated general segment strategy. It does not establish adaptive windows, overlap, VFR/PTS mapping, or frame accuracy.
- Job and embedding state are in memory, so durable resume/idempotency/provenance across restarts are not observed.
- Documentation's stated duration/large-video properties were not executed or independently measured.
- Serious security/coupling risks are directly visible: browser `localStorage` key handling, backend persistence of raw API keys in SQLite, presigned playback URLs, and provider-shaped S3/TwelveLabs/OpenAI routes. Authentication/authorization sufficiency is not established by the inspected source.
- The source's timeline distances are comparison evidence, not semantic event descriptions. Optional narrative output must not overwrite measured interval evidence.

# Open architecture questions

- Which comparison modes merit a future provider-neutral adapter: same-time comparison, offset-aware similarity, duplicate candidate validation, or video-to-video retrieval?
- What canonical job/run model persists source identity, segment definitions, provider/model/settings, evidence class, and validation outcomes safely?
- How should a future system preserve source media and use signed access without browser-held credentials or raw-key persistence?
- What benchmark can determine clip/window duration, alignment policy, temporal localization quality, and false-difference thresholds?

# Verification state

- **VERIFIED:** local origin, remote default branch, pinned SHA, sparse source paths, and cited static source architecture/security facts.
- **PARTIALLY_VERIFIED:** README's MIT statement is observed; formal license packaging and upstream/fork ancestry were not separately established here.
- **NOT_OBSERVED:** provider API success, S3 behavior, upload resume, comparison quality, long-video reliability, performance, and production auth/security.
- **NOT_APPROVED:** a fixed two-second policy, provider topology, raw credential handling, general archive-search role, or source-code reuse.
