# Twelve-Labs-Content-Intelligence — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_NAMED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [Hrishikesh332/Twelve-Labs-Content-Intelligence](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence)  
**Historical source revision:** [`21f5fa5f970bb7908a4e8043ca17d244a66d9470`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/commit/21f5fa5f970bb7908a4e8043ca17d244a66d9470)  
**Current upstream branch HEAD:** [`21f5fa5f970bb7908a4e8043ca17d244a66d9470`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/commit/21f5fa5f970bb7908a4e8043ca17d244a66d9470) (2026-11-15)  
**Owner fork:** [Centaurioun/Twelve-Labs-Content-Intelligence](https://github.com/Centaurioun/Twelve-Labs-Content-Intelligence)  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** NOT_OBSERVED: no license grant in historical record.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`app.py::create_index`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/blob/21f5fa5f970bb7908a4e8043ca17d244a66d9470/app.py) | one new provider index per uploaded video |
| [`app.py::upload_video`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/blob/21f5fa5f970bb7908a4e8043ca17d244a66d9470/app.py) | sequential provider indexing job and session video identity |
| [`app.py::analyze`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/blob/21f5fa5f970bb7908a4e8043ca17d244a66d9470/app.py) | prompt-shaped moderation JSON; model time is generic seconds |
| [`static/js/main.js`](https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence/blob/21f5fa5f970bb7908a4e8043ca17d244a66d9470/static/js/main.js) | renders returned moderation report in browser |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Structured output presentation could inform human review results; no generic moderation or compliance taxonomy should be inserted in dance retrieval.

**VIP present counterpart(s):** [`src/vip_fvs/review_bundle.py::_validate_payload`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/review_bundle.py); [`src/gate3/qc.py::QCReport`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/qc.py).

**Adoption status:** SOURCE_RESEARCH_ONLY; map-only external. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `REJECT core; USE_AS_DESIGN_REFERENCE for typed analysis/result UI` · **Priority:** `P3`.

Technical value: Structured output presentation could inform human review results; no generic moderation or compliance taxonomy should be inserted in dance retrieval.

**Key compatibility/failure risks:** Prompt JSON not hard-validated; parsing failure can appear as low-risk empty report per historic assessment; session-only state, source deletion patterns, untrustworthy time values.

**Discriminating test, only with new Owner authorization:** Schema violation must fail closed: malformed provider JSON cannot become a PASS or a measured frame assertion.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
