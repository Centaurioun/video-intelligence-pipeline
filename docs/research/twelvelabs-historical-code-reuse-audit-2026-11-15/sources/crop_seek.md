# crop-seek — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** COMMUNITY_TWELVELABS_INTEGRATED · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [mrnkim/crop-seek](https://github.com/mrnkim/crop-seek)  
**Historical source revision:** [`b57bdbc3e9408f24462dec9f2e9e99fc488bb43d`](https://github.com/mrnkim/crop-seek/commit/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d)  
**Current upstream branch HEAD:** [`b57bdbc3e9408f24462dec9f2e9e99fc488bb43d`](https://github.com/mrnkim/crop-seek/commit/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** No declared source reuse license verified.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`components/ImageCropArea.js::getCroppedImage`](https://github.com/mrnkim/crop-seek/blob/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d/components/ImageCropArea.js) | browser canvas crop query, image file created for search |
| [`app/api/imgSearch/route.js::POST`](https://github.com/mrnkim/crop-seek/blob/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d/app/api/imgSearch/route.js) | server forwards image query to provider search with visual mode/confidence flags |
| [`app/api/textSearch/route.js::POST`](https://github.com/mrnkim/crop-seek/blob/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d/app/api/textSearch/route.js) | text query across provider visual/audio retrieval modes |
| [`components/SearchResultList.js`](https://github.com/mrnkim/crop-seek/blob/b57bdbc3e9408f24462dec9f2e9e99fc488bb43d/components/SearchResultList.js) | bounded provider clip/HLS preview and result pages |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Future user-supplied reference image crop→query→preview flow, with explicit query image hash and crop geometry to be added.

**VIP present counterpart(s):** [`src/gate1/contracts/types.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate1/contracts/types.py); [`src/vip_fvs/multi_source_retrieval.py::retrieve_multi_source`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_retrieval.py).

**Adoption status:** Historical map-only; no current VIP image-reference interface acceptance. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `REIMPLEMENT_BEHAVIOR only after Gate1 image-reference work approved` · **Priority:** `P3`.

Technical value: Future user-supplied reference image crop→query→preview flow, with explicit query image hash and crop geometry to be added.

**Key compatibility/failure risks:** Unlicensed upstream, no canonical source/query revision, provider HLS semantic seconds rounded for seek, unrestricted remote-image proxy pattern in adjacent source.

**Discriminating test, only with new Owner authorization:** Crop/query resize identity and query provenance; reject unsafe URL fetch; separate semantic preview timestamps from edit cut evidence.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
