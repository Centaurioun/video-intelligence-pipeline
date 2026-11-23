# Recurser — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [aahilshaikh-twlbs/Recurser](https://github.com/aahilshaikh-twlbs/Recurser)  
**Historical source revision:** [`9cda1a291e6aa08eb293d8d93e4b1458e68faa64`](https://github.com/aahilshaikh-twlbs/Recurser/commit/9cda1a291e6aa08eb293d8d93e4b1458e68faa64)  
**Current upstream branch HEAD:** [`9cda1a291e6aa08eb293d8d93e4b1458e68faa64`](https://github.com/aahilshaikh-twlbs/Recurser/commit/9cda1a291e6aa08eb293d8d93e4b1458e68faa64) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** MIT declared at historical pin and 12 selected source snapshots in VIP reference-pack.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`frontend/src/components/ProjectStatus.tsx::pollStatus`](https://github.com/aahilshaikh-twlbs/Recurser/blob/9cda1a291e6aa08eb293d8d93e4b1458e68faa64/frontend/src/components/ProjectStatus.tsx) | client periodically fetches job status/logs and handles terminal states |
| [`frontend/src/components/VideoGenerationForm.tsx`](https://github.com/aahilshaikh-twlbs/Recurser/blob/9cda1a291e6aa08eb293d8d93e4b1458e68faa64/frontend/src/components/VideoGenerationForm.tsx) | confidence threshold and maximum iterations user input |
| [`frontend/src/components/VideoUploadForm.tsx`](https://github.com/aahilshaikh-twlbs/Recurser/blob/9cda1a291e6aa08eb293d8d93e4b1458e68faa64/frontend/src/components/VideoUploadForm.tsx) | provider generation/analysis request shape |
| [`frontend/src/app/api/[...path]/route.ts`](https://github.com/aahilshaikh-twlbs/Recurser/blob/9cda1a291e6aa08eb293d8d93e4b1458e68faa64/frontend/src/app/api/[...path]/route.ts) | generic frontend↔FastAPI proxy |
| [`docs/ARCHITECTURE.md`](https://github.com/aahilshaikh-twlbs/Recurser/blob/9cda1a291e6aa08eb293d8d93e4b1458e68faa64/docs/ARCHITECTURE.md) | generation→analysis→revision loop described; full backend not safely curated |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Bounded and human-visible job/quality loop UI could inform future render→technical QC→human revision feedback; only process idea, not scoring thresholds.

**VIP present counterpart(s):** [`src/gate3/qc.py::QCReport`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/qc.py); [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py).

**Adoption status:** 12 selected source files copied to reference-pack only, no product import. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `USE_AS_DESIGN_REFERENCE only; DEFER runtime adoption` · **Priority:** `P3`.

Technical value: Bounded and human-visible job/quality loop UI could inform future render→technical QC→human revision feedback; only process idea, not scoring thresholds.

**Key compatibility/failure risks:** AI video generation is outside retrieval mission; provider-specific confidence not technical/evidence QC; original backend excluded due credential-shaped literals; source cleanup unsupported.

**Discriminating test, only with new Owner authorization:** Simulate a failed QC and ensure revisions remain bounded and cannot modify sources; UI terminal states must not depend on arbitrary confidence >0.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
