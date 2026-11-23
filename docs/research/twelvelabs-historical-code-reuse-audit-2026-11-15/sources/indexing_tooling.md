# Indexing-Tooling — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [Hrishikesh332/Indexing-Tooling](https://github.com/Hrishikesh332/Indexing-Tooling)  
**Historical source revision:** [`9bff310264ebd466c99a569cba9d111c570de003`](https://github.com/Hrishikesh332/Indexing-Tooling/commit/9bff310264ebd466c99a569cba9d111c570de003)  
**Current upstream branch HEAD:** [`9bff310264ebd466c99a569cba9d111c570de003`](https://github.com/Hrishikesh332/Indexing-Tooling/commit/9bff310264ebd466c99a569cba9d111c570de003) (2026-11-15)  
**Owner fork:** [Centaurioun/Indexing-Tooling](https://github.com/Centaurioun/Indexing-Tooling)  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** Standalone license NOT_OBSERVED.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`app.py::download_video`](https://github.com/Hrishikesh332/Indexing-Tooling/blob/9bff310264ebd466c99a569cba9d111c570de003/app.py) | yt-dlp/pytube download fallback with cookie handling and file rename |
| [`app.py::index_video`](https://github.com/Hrishikesh332/Indexing-Tooling/blob/9bff310264ebd466c99a569cba9d111c570de003/app.py) | provider task and on_task_update callback |
| [`app.py::index_video_with_chunking`](https://github.com/Hrishikesh332/Indexing-Tooling/blob/9bff310264ebd466c99a569cba9d111c570de003/app.py) | 59-minute chunk plan conditioned on provider settings |
| [`app.py::process_videos`](https://github.com/Hrishikesh332/Indexing-Tooling/blob/9bff310264ebd466c99a569cba9d111c570de003/app.py) | progress and per-file status, bounded downloads |
| [`app.py::delete_file`](https://github.com/Hrishikesh332/Indexing-Tooling/blob/9bff310264ebd466c99a569cba9d111c570de003/app.py) | explicit cleanup/deletion of local downloaded media |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** User-visible progress, bounded batches and nonfatal per-file failure reports; actual cleanup and source downloader are unsuitable for private archive.

**VIP present counterpart(s):** [`src/vip_fvs/multi_source_recovery.py::start_or_resume`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py); [`src/vip_fvs/multi_source_index.py::index_multi_source_manifest`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_index.py).

**Adoption status:** Historical map-only; VIP independent multi-source journal exists. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `REJECT ingest source; USE_AS_DESIGN_REFERENCE only for UI progress` · **Priority:** `REJECT`.

Technical value: User-visible progress, bounded batches and nonfatal per-file failure reports; actual cleanup and source downloader are unsuitable for private archive.

**Key compatibility/failure risks:** YouTube-specific acquisition/cookie/cert workarounds, non-durable Streamlit state, inconsistent max length vs chunking, deletion on success, no content revision.

**Discriminating test, only with new Owner authorization:** VIP current multi-source retry/recovery against interrupted index; no downloader functionality or original-file deletion.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
