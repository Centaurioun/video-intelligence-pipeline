# Source identity

- Logical id: `indexing_tooling`.
- Observed local research checkout: `external/indexing_tooling`.
- Observed origin: `https://github.com/Centaurioun/Indexing-Tooling.git`.
- Capture date: 2026-09-11. The inspected checkout is detached, sparse, and `blob:none`; it is not project source.
- A standalone reuse license was not observed in the analyzed tree. Do not infer reuse permission.

# Exact analyzed revision

- Default branch recorded by the Phase-0 source configuration: `main`.
- Analyzed commit: `9bff310264ebd466c99a569cba9d111c570de003`.
- The source was inspected statically only; no YouTube download, browser-cookie access, cloud indexing, file deletion, or task execution occurred.

# Purpose

This Streamlit demonstration downloads direct YouTube URLs or channel selections, optionally chunks long videos, and sends files to a TwelveLabs index with progress feedback.

# Why it matters to this project

It contains useful operational warnings and small-scale patterns for bounded batches, per-item failure reporting, provider task polling, progress, and media chunking. Its acquisition and cleanup behavior is not suitable as a future archive-ingestion foundation.

# Relevant architecture

- One `app.py` combines UI, session state, YouTube discovery/download fallbacks, MoviePy chunking, provider indexing, and cleanup.
- It uses `ThreadPoolExecutor` for bounded downloads, then sequentially submits indexing tasks.
- Streamlit `session_state` holds current index, API key, counts, and UI progress; this is in-memory request/UI state, not a durable job ledger.
- `index_video_with_chunking()` selects a 59-minute MoviePy chunk plan when its Pegasus flag is active and polls provider tasks with callbacks.

# Data flow

```text
direct URL or YouTube channel selection
  -> yt-dlp / pytube / youtube-dl download fallbacks
  -> local download path
  -> optional MoviePy chunks (nominally 59 minutes)
  -> TwelveLabs task create + poll + UI progress
  -> source/chunk cleanup
```

The workflow is YouTube- and provider-specific. It does not establish archive inventory, content hashing, durable resume, canonical provenance, or safe source preservation.

# Relevant interfaces

- Streamlit setup/index-selection and URL/channel forms in `app.py`.
- `download_video()`, `chunk_video()`, `process_video_for_pegasus()`, `index_video_with_chunking()`, and `process_videos()` are the key operational seams.
- TwelveLabs task create/wait callbacks provide a useful progress shape, but no stable CLI/API job contract was observed.
- `ADVANCED_DEPLOYMENT_FIXES.md` documents source-known YouTube bot-detection and certificate/cookie complications.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **BENCHMARK ONLY**, and **DO NOT USE** for its downloader/cookie/certificate-bypass/cleanup implementation.

Preserve only bounded-work, visible-progress, and failure-isolation ideas. A future ingestion service must be provider-neutral, durable, provenance-bearing, and non-destructive.

# Key files

- `README.md` — declared scope and supported work modes.
- `app.py` — actual batch, chunking, task-polling, progress, and cleanup implementation.
- `ADVANCED_DEPLOYMENT_FIXES.md` — source-stated deployment risks for automated YouTube downloading.
- `requirements.txt` — dependency snapshot, including historical provider and MoviePy versions.

# What was intentionally omitted from the curated pack

The current selection manifest declares `copy_source: false`. No raw source is committed; omitted material includes the Streamlit app, media/downloader output, browser-cookie paths, logs, temporary/chunk directories, dependency environments, and any API credentials. Review remains available only through `external/indexing_tooling` at the recorded SHA.

# Known limitations / outdated assumptions

- The source pins an old TwelveLabs SDK and names historical models; those APIs/model assumptions are not future architecture facts.
- Download behavior is YouTube-specific and includes browser-cookie and certificate workarounds. It must not be used to acquire the user's archive.
- The active downloader rejects sources over 3,600 seconds before the later 3,540-second chunk path, so its broad long-video/chunking claim is internally inconsistent.
- Progress and state are process/UI-memory based; durable queue ownership, retries with backoff, idempotency keys, source hashes, checkpoints, and resumable job records are not observed.
- The source deletes downloaded originals after successful indexing and removes chunks/directories during failure paths. This conflicts with the project's source-media preservation rule.
- Its MoviePy chunks are operational slices, not semantic segments, provenance-preserving source ranges, or frame-accurate edit boundaries.
- A visible provider task status is not evidence of canonical archive ingestion or verified semantic content.
- Source code includes insecure TLS and browser-cookie extraction approaches; neither must transfer to future ingestion behavior.

# Open architecture questions

- Which durable job/run state model should replace session state while supporting resume, cancellation, backoff, and idempotency?
- How should long-video proxy/chunk work retain original-media identity and PTS/timebase mapping without deleting inputs?
- What bounded-concurrency, cost, and failure policy applies to local, DeepSeek, Gemini, and optional benchmark providers?
- Which source-side progress events are genuinely useful in a provider-neutral CLI/UI contract?

# Verification state

- **VERIFIED:** local origin/SHA, sparse checkout, and static source behavior cited above.
- **PARTIALLY_VERIFIED:** `main` is recorded in the Phase-0 source configuration; upstream/fork ancestry was not established solely by this local checkout.
- **NOT_OBSERVED:** actual downloading, cookie behavior, retry reliability, provider indexing, cleanup outcome, resume behavior, or long-video quality.
- **NOT_APPROVED:** any production ingestion implementation, source-media deletion, YouTube/cookie automation, or migration of its provider settings.
