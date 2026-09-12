# Source identity

- Logical id: `twelve_labs_content_intelligence`.
- Observed local research checkout: `external/twelve_labs_content_intelligence`.
- Observed origin: `https://github.com/Centaurioun/Twelve-Labs-Content-Intelligence.git`.
- Capture date: 2026-09-11. The checked source is a clean detached, sparse `blob:none` snapshot.
- Its README links to `Hrishikesh332/Twelve-Labs-Content-Intelligence`; that is a documentation provenance cue, not a locally proven fork relationship.
- No standalone license/notice/copying file was observed in the analyzed tree. Reuse permission is `NOT_OBSERVED`.

# Exact analyzed revision

- Observed remote default branch: `main`.
- Analyzed commit: `21f5fa5f970bb7908a4e8043ca17d244a66d9470`.
- Source inspection was static; no upload, provider index/task, generated report, HLS playback, or credential validation was run.

# Purpose

This is a small Flask video-content moderation demo. It uploads one video, creates a new TwelveLabs index, asks a provider for a moderation-shaped JSON report, and presents its fields in a browser.

# Why it matters to this project

It is evidence for the idea of a structured, human-readable analysis record and candidate-review UI. Its moderation taxonomy, one-index-per-upload design, inferred timestamps, and security model are not suitable as future archive architecture.

# Relevant architecture

- Flask supplies `/`, `/upload`, and `/analyze`; browser JavaScript POSTs upload then analysis sequentially.
- Every upload calls `create_index()` with an observed `pegasus1.2` visual/audio configuration, then stores only the current `index_id` and `video_id` in Flask session state.
- The analysis route retrieves an HLS URL and passes a prose JSON prompt to `client.generate.text`.
- Returned provider content is `json.loads`-parsed opportunistically; JSON parse failure becomes a source-defined low-risk/empty fallback object rather than a validation error.

# Data flow

```text
one browser upload
  -> local uploads/ file
  -> newly created TwelveLabs index + synchronous task wait
  -> current video/index in session
  -> provider-generated moderation JSON prompt
  -> parsed report or fallback object + HLS URL
  -> browser display
  -> local upload deletion in finally
```

The source does not persist a reusable archive index, history, canonical source identity, segment vectors, or a review ledger.

# Relevant interfaces

- `POST /upload` accepts a limited set of video extensions, creates a new index, blocks for task readiness, and returns `video_id`.
- `POST /analyze` uses the current session video/index and returns `{success, video_url, analysis, timestamp}`.
- Requested report fields include summary, duration, violation count/risk, violations with a generic seconds timestamp, policy categories, and recommendations.
- `static/js/main.js` renders HLS and report fields. Its formatting of a reported timestamp is presentation only; no click-to-seek, PTS, or frame mapping is observed.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **OPTIONAL**, and **DO NOT USE** for its raw implementation/security model.

Only the concept of a schema-versioned structured analysis and candidate-QC display is potentially useful. Future schemas need evidence labels, validation, provenance, known/unknown fields, and a distinction between semantic timestamps and deterministic edit evidence.

# Key files

- `README.md` — declared moderation use case and version inconsistencies.
- `app.py` — Flask routes, provider index/task flow, JSON prompt, fallback object, and local cleanup.
- `static/js/main.js` — browser upload/result contract and time presentation.
- `templates/index.html` — report/UI context.
- `requirements.txt` — pinned historical SDK/dependency context.

# What was intentionally omitted from the curated pack

The selection manifest marks this reference `copy_source: false`, so no third-party source is committed. Omitted material includes all application code, UI styling/assets, upload directory, media, environment files, dependencies, and generated browser artifacts. The limited source above remains available only at `external/twelve_labs_content_intelligence` and the recorded SHA.

# Known limitations / outdated assumptions

- No reusable license declaration was observed.
- It is moderation-specific: violence, hate-speech, adult-content, harassment, dangerous-acts, and misinformation categories must not become default archive semantics.
- One provider index is created for every upload and only a single session's latest video/index is retained. Archive retrieval, index reuse, history, durable job state, and candidate ranking are not observed.
- Requested JSON is not a validated schema. Parse failure silently supplies default low-risk/empty fields, so a displayed report is not proof of structured provider output.
- A generic provider timestamp in seconds is neither source-frame nor sub-second evidence; the UI floors it for display. The README's frame-by-frame language is not substantiated by a frame/PTS pipeline in the inspected code.
- Source behavior deletes the temporary local upload after request completion, conflicting with the project requirement to preserve source media.
- Security issues are source-observed: literal default Flask secret, debug server mode, session-only state, and an `uploads/` runtime directory not visibly ignored. The UI advertises a larger limit than the Flask request cap.
- README/provider model claims are internally inconsistent, and the source pins a historical `twelvelabs==0.2.10` while using direct v1.3 REST.

# Open architecture questions

- Which provider-neutral analysis schema should carry structured observations, evidence classes, model/prompt versions, confidence/validation, and human review decisions?
- How should semantic candidate time ranges link to measured frame/PTS refinement without being conflated?
- What archive-level index reuse, durable jobs, and provenance model replace the one-upload/one-session flow?
- What security boundary prevents browser/session credential handling and preserves source media?

# Verification state

- **VERIFIED:** local origin/default branch/SHA, sparse checkout, and static route/schema/UI behavior.
- **PARTIALLY_VERIFIED:** the README's different repository link is observed but does not establish ancestry.
- **NOT_OBSERVED:** live task/index success, actual model JSON, HLS availability, moderation accuracy, timestamps, performance, and deployment security.
- **NOT_APPROVED:** moderation taxonomy as core schema, per-video index topology, automatic source deletion, fallback low-risk behavior, or source-code reuse.
