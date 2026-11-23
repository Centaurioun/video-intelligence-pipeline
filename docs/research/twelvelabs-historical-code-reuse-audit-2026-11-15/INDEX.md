# VIP historical TwelveLabs and adjacent original upstreams — focused code reuse audit

**2026-11-15 • documentation-only follow-up to [PR #271](https://github.com/Centaurioun/video-intelligence-pipeline/pull/271)**  
**Canonical main base:** `7d906c92993a51592d60467db7bfd3d215d1b3d9` · **Historical register:** [September 11 `reference-pack/manifest.yaml`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/manifest.yaml).  
**Publication path:** independent from unmerged PR #269 evidence registry and PR #271 VDF-led audit. **No code/Gate changes.**

## Start here

1. [Executive decision and original repository names](01_EXECUTIVE_FINDINGS.md)
2. [How “we used it” differs from “we imported its code”](02_HISTORICAL_PROVENANCE_AND_FORKS.md)
3. [Official TwelveLabs repositories — source comparison](03_OFFICIAL_TWELVELABS_SOURCE_COMPARISON.md)
4. [Community TwelveLabs and related applications](04_COMMUNITY_AND_ADJACENT_REPOSITORIES.md)
5. [Actual VIP code adoption versus historical research](05_VIP_ADOPTION_VS_RESEARCH.md)
6. [Current upstream updates since September](06_UPSTREAM_CHANGE_INTELLIGENCE.md)
7. [Prioritized integration choices and architecture alternatives](07_REUSE_OPTIONS_AND_DECISION_MATRIX.md)
8. [Future discriminating tests and six-cycle refinement](08_TESTS_AND_SIX_CYCLE_REFINEMENT.md)
9. [Licenses, boundaries and intentionally rejected imports](09_SECURITY_LICENSING_AND_STOP_CONDITIONS.md)
10. [Known gaps, unknowns, and owner decision triggers](10_NOT_OBSERVED_AND_NEXT_DECISIONS.md)

## Fourteen individually pinned direct-source dossiers

| Original upstream | Dossier |
|---|---|
| Hrishikesh332/Twelve-Labs-Content-Recommendation | [Read](sources/twelve_labs_content_recommendation.md) |
| Hrishikesh332/Twelve-Labs-Content-Intelligence | [Read](sources/twelve_labs_content_intelligence.md) |
| Hrishikesh332/TwelveLabs-Video-DeepResearch | [Read](sources/twelve_labs_video_deepresearch.md) |
| twelvelabs-io/twelve-labs-claude-code-plugin | [Read](sources/twelve_labs_claude_plugin.md) |
| twelvelabs-io/multi-modal-video-search | [Read](sources/multi_modal_video_search.md) |
| twelvelabs-io/video-embeddings-evaluation-framework | [Read](sources/video_embeddings_evaluation_framework.md) |
| twelvelabs-io/tl-marengo-bedrock-s3 | [Read](sources/tl_marengo_bedrock_s3.md) |
| Hrishikesh332/video2reel | [Read](sources/video2reel.md) |
| Hrishikesh332/Indexing-Tooling | [Read](sources/indexing_tooling.md) |
| aahilshaikh-twlbs/SAGE | [Read](sources/sage.md) |
| mrnkim/crop-seek | [Read](sources/crop_seek.md) |
| mrnkim/creator-discovery | [Read](sources/creator_discovery.md) |
| mrnkim/brand-integration-assistant-public | [Read](sources/brand_integration_assistant.md) |
| aahilshaikh-twlbs/Recurser | [Read](sources/recurser.md) |

## Machine-readable evidence

- [`upstream-register.json`](upstream-register.json): full historical/current 40-character SHAs, fork where observed, provenance class and technical references.
- [`priority-matrix.csv`](priority-matrix.csv): 17 decision fields including value, risk, tests, Gate and action, one row for each of 14.
- [`verification-receipt.json`](verification-receipt.json): static source publication check and explicit absence of runtime/benchmark tests.

## Decision boundary

This report traces **what was historically investigated** and **what is present in current VIP**. It does not claim that a referenced algorithm was copied. Three historical `reference-pack/*/source/` snapshots carry **34 selected third-party research files** (12 plugin + 10 metrics + 12 Recurser), but this is not a product integration. Current repository code is a separately verified implementation of independent source identity, source-native PTS, local index, deterministic ranking, review and QC contracts.

**Headline:** In addition to VDF, the Sept source collection contains **14 TwelveLabs-related projects**. Their highest-value future algorithm is modality-specific fusion/RRF (not provider/cloud architecture); highest-value experimental methodology is tIoU/AP/F1 metrics; highest-value user interface lessons are paired video comparison, crop-to-query, clip preview and task status. No new alpha-critical capability or provider authorization follows.
