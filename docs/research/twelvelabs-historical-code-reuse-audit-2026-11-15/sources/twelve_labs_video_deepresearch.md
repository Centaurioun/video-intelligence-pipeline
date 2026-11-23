# TwelveLabs-Video-DeepResearch — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_NAMED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [Hrishikesh332/TwelveLabs-Video-DeepResearch](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch)  
**Historical source revision:** [`07efb1f0c267caa050b5470ca49b60aae9eb1f95`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/commit/07efb1f0c267caa050b5470ca49b60aae9eb1f95)  
**Current upstream branch HEAD:** [`793901a1b071c976bb2da4090bcdceac9e6ff6e0`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/commit/793901a1b071c976bb2da4090bcdceac9e6ff6e0) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** 3 upstream commits from historical pin; current changed Sonar service, TwelveLabs service, routes, dependencies and frontend. See exact GitHub compare.  
**License:** NOT_OBSERVED: no declared license at historical pin.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`backend/routes/api_routes.py::generate_workflow`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/routes/api_routes.py) | analyzed indexed footage is injected into external research query; JSONL progress and citations |
| [`backend/service/sonar_service.py::deep_research`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/service/sonar_service.py) | current implementation uses Perplexity Agent API request with web_search tool; returns reshaped citations |
| [`backend/service/twelvelabs_service.py::analyze_video`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/service/twelvelabs_service.py) | current Pegasus 1.5 analysis requires asset resolution and provider call |
| [`backend/routes/api_routes.py::safe_json_dumps`](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/blob/793901a1b071c976bb2da4090bcdceac9e6ff6e0/backend/routes/api_routes.py) | serialization/error boundary for streaming handoff |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Only a *later*, explicitly opt-in source-observation → external-research enrichment workflow is relevant; not archive indexing or clip retrieval.

**VIP present counterpart(s):** [`src/gate1/contracts/types.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/contracts/types.py); [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py).

**Adoption status:** SOURCE_RESEARCH_ONLY; no provider integration in VIP. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `DEFER; USE_AS_DESIGN_REFERENCE for provenance-separated enrichment stream` · **Priority:** `P3`.

Technical value: Only a *later*, explicitly opt-in source-observation → external-research enrichment workflow is relevant; not archive indexing or clip retrieval.

**Key compatibility/failure risks:** Video and web research sources have different reliability; citation provenance can be lost; cloud provider, network egress and credential/logging hazards.

**Discriminating test, only with new Owner authorization:** Given stub video-analysis record and stub research results, ensure returned citation links cannot be upgraded into MEASURED video facts; only after explicit cloud authorization.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
