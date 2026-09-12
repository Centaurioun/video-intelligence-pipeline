# Source identity

- Logical id: `video2reel`.
- Observed local research checkout: `external/video2reel`.
- Observed origin: `https://github.com/Centaurioun/video2reel.git`.
- Capture date: 2026-09-11. This is a clean detached, sparse `blob:none` checkout used only for targeted source inspection.
- No actual project license was observed in the analyzed Git tree. A frontend README contains a placeholder license label; it is not a license grant.

# Exact analyzed revision

- A `master` ref and `origin/master` point at the analyzed snapshot, but the remote host's configured default branch was not independently observed.
- Analyzed commit: `08ec16911dae1d1b2986c82c96b2cb64a20e677a` (`Stable 3`).
- No provider request, video download, render, or source-media mutation was run.

# Purpose

This is a single-video, provider-backed highlight-to-portrait-reel demonstration. It combines semantic highlight proposal, source-range extraction, captions, and MP4 rendering.

# Why it matters to this project

It is useful evidence for the *shape* of a future candidate-to-edit workflow: semantic candidates require an explicit source range, a visual crop decision, caption handling, and a render boundary. It is not evidence for a provider-neutral, provenance-rich, frame-accurate, or multi-source Reel system.

# Relevant architecture

- Flask routes orchestrate a `TwelveLabsService` and `VideoEditorService`.
- `TwelveLabsService` requests prose highlights, parses timestamp-looking strings with regex, fetches transcript/HLS details, and mixes SDK and direct REST calls.
- `VideoEditorService` downloads HLS with FFmpeg or HTTP media with `requests`, extracts MoviePy subclips, makes a 9:16 transform, composites captions, and writes MP4 output.
- The frontend loads one selected session video, triggers analysis/highlight generation, and invokes a select-and-process route.

# Data flow

```text
one indexed/provider video
  -> free-text analysis / highlight response
  -> regex-parsed candidate seconds + optional transcript data
  -> HLS/HTTP download
  -> MoviePy subclip
  -> center crop or resize + captions
  -> one MP4 per selected highlight
```

`process_multiple_highlights` loops ranges from one source video. A multi-source montage, OTIO/Premiere export, canonical source map, and frame/PTS refinement were not observed.

# Relevant interfaces

- `backend/routes/api_routes.py` is the source-to-highlight-to-render HTTP orchestration boundary.
- `TwelveLabsService.generate_highlights()` and `get_video_transcription()` in `backend/service/twelvelabs_service.py` are provider seams.
- `VideoEditorService.extract_clip()`, `resize_to_portrait()`, `add_captions()`, and `process_highlight_to_reel()` in `backend/service/video_editor_service.py` are editing seams.
- The source parses highlight times as integer-second patterns; its UI displays floored seconds. These are semantic/provider candidates, not deterministic cut points.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **OPTIONAL**, and **BENCHMARK ONLY**.

Retain only the conceptual candidate-review → source-range → portrait/caption-render flow. Do not wrap the application as a core service or reuse its source code until license, security, provider-version, and output-precision questions are resolved.

# Key files

- `backend/routes/api_routes.py` — API orchestration and render requests.
- `backend/service/twelvelabs_service.py` — highlight/transcript/HLS provider seam and timestamp parser.
- `backend/service/video_editor_service.py` — download, range extraction, 9:16, captions, and MP4 render behavior.
- `backend/requirements.txt` — TwelveLabs/MoviePy dependency snapshot.
- `frontend/app/analyze/page.tsx` — candidate-review and render-trigger UX.

# What was intentionally omitted from the curated pack

The current selection manifest sets `copy_source: false`, so no raw source snapshot is committed. This intentionally omits backend/frontend source, placeholder documentation, build/dependency artifacts, media, renders, temporary downloads, and UI assets pending license clarity and because they would add low-signal context. Targeted code remains in `external/video2reel` at the recorded SHA.

# Known limitations / outdated assumptions

- No usable license declaration was observed.
- Highlight parsing accepts narrow, integer-second prose formats; it lacks observed duration-bound, overlap-resolution, sub-second, PTS, or frame-boundary validation.
- The default 9:16 mode is center crop; no subject/motion/face-aware crop trajectory is observed. The documented `fit` behavior does not demonstrate composited padding, and a frontend `pad` value does not match the backend's observed modes.
- Rendering uses MoviePy and forces a 30 fps output; it is not a deterministic source-frame refinement pipeline.
- The source is strongly coupled to historical TwelveLabs SDK/REST contracts. Demo captions may be fabricated when transcript data is absent and are not transcript evidence.
- One input source produces separate highlight renders; multi-source montage, OTIO, Premiere, durable job state, retry/idempotency, and canonical provenance are not observed.
- Input URL/path handling and permissive demo-server posture require a security review before any adaptation.

# Open architecture questions

- What provider-neutral candidate schema distinguishes `VISUALLY_OBSERVED` semantic windows from measured PTS/frame cut bounds?
- How should a future edit plan represent source identity, crop trajectory/safe area, captions and transcript provenance, and multiple source clips?
- Which future renderer should own proxy rendering versus final FFmpeg/Premiere/OTIO export?
- What validation, review, retry, and cleanup policies prevent invalid ranges, source-media loss, and cross-highlight output misassociation?

# Verification state

- **VERIFIED:** local checkout origin/SHA, sparse source paths, and the static architecture/interface claims above.
- **PARTIALLY_VERIFIED:** `master` refs exist locally; the host-level default branch and upstream ancestry were not independently verified from this checkout.
- **NOT_OBSERVED:** live provider results, actual transcript fidelity, render quality, timing accuracy, security posture under deployment, and performance.
- **NOT_APPROVED:** source-code reuse, a production reel pipeline, provider coupling, or a final renderer choice.
