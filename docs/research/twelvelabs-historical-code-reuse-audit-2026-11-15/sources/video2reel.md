# video2reel — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [Hrishikesh332/video2reel](https://github.com/Hrishikesh332/video2reel)  
**Historical source revision:** [`08ec16911dae1d1b2986c82c96b2cb64a20e677a`](https://github.com/Hrishikesh332/video2reel/commit/08ec16911dae1d1b2986c82c96b2cb64a20e677a)  
**Current upstream branch HEAD:** [`08ec16911dae1d1b2986c82c96b2cb64a20e677a`](https://github.com/Hrishikesh332/video2reel/commit/08ec16911dae1d1b2986c82c96b2cb64a20e677a) (2026-11-15)  
**Owner fork:** [Centaurioun/video2reel](https://github.com/Centaurioun/video2reel)  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** No actual reusable source license observed in Phase-0 note.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`backend/service/twelvelabs_service.py::generate_highlights`](https://github.com/Hrishikesh332/video2reel/blob/08ec16911dae1d1b2986c82c96b2cb64a20e677a/backend/service/twelvelabs_service.py) | provider proposes engaging highlights in prose |
| [`backend/service/twelvelabs_service.py::_parse_highlights_from_analysis`](https://github.com/Hrishikesh332/video2reel/blob/08ec16911dae1d1b2986c82c96b2cb64a20e677a/backend/service/twelvelabs_service.py) | regex parses integer-second text patterns, not source PTS |
| [`backend/service/video_editor_service.py::extract_clip`](https://github.com/Hrishikesh332/video2reel/blob/08ec16911dae1d1b2986c82c96b2cb64a20e677a/backend/service/video_editor_service.py) | MoviePy range clipping from approximate seconds |
| [`backend/service/video_editor_service.py::resize_to_portrait`](https://github.com/Hrishikesh332/video2reel/blob/08ec16911dae1d1b2986c82c96b2cb64a20e677a/backend/service/video_editor_service.py) | center-crop or fit 9:16 transform, not subject tracking |
| [`backend/service/video_editor_service.py::process_highlight_to_reel`](https://github.com/Hrishikesh332/video2reel/blob/08ec16911dae1d1b2986c82c96b2cb64a20e677a/backend/service/video_editor_service.py) | caption composition and individual MP4 render |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** The reviewed-candidate→proposed-range→crop/caption→render UX grammar is useful for future Gate3 UI; cannot replace VIP source-native edit plan and per-frame QC.

**VIP present counterpart(s):** [`src/gate3/refinement.py::refine`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/refinement.py); [`src/gate3/render_adapter.py::render_synthetic`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/render_adapter.py); [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py).

**Adoption status:** Map-only; independent VIP plan/render contracts not sourced by import. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `USE_AS_DESIGN_REFERENCE; KEEP_CURRENT_VIP_IMPLEMENTATION for editing` · **Priority:** `P3`.

Technical value: The reviewed-candidate→proposed-range→crop/caption→render UX grammar is useful for future Gate3 UI; cannot replace VIP source-native edit plan and per-frame QC.

**Key compatibility/failure risks:** Unverified historical license, video download from HLS, forced 30fps render, no multi-source timeline or immutable original guarantee, integer-second cut.

**Discriminating test, only with new Owner authorization:** Future authorized VFR/CFR edits must show correct source PTS, explicit crop region and edit-plan source digest; reject direct MoviePy cut based on model prose.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
