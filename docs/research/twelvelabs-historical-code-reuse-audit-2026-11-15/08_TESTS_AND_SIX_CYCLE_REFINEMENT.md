# Distinguishing tests and six-cycle iterative refinement — no execution

No new benchmarks, media files, provider calls, model installations or source code modifications were made. The following describes **future authorization-dependent** tests and adversarial review of research conclusions, not runtime PASS claims.

## Test strategy (separate detection usefulness from PTS truth)

| Candidate | Required discriminating fixtures | Expected outcome / metrics |
|---|---|---|
| RRF multi-modal search | Synthetic per-modality rank lists with same window across 3 modalities, different score distributions, missing transcript, differing window boundaries | RRF ranking deterministic by **canonical window ID**; preserve individual rank, not misjoin on equal start_sec. Evaluate Hit@K, MRR, nDCG, latency if permitted |
| Weighted/dynamic fusion | Independent calibrated scores, query referencing applause but not movement, visually same choreography with different audio | Fixed RRF baseline vs weighted with prespecified calibration; do not claim confidence probability; validate no hidden module weighting |
| Localization metrics | Ground-truth temporal windows: exact match, half overlap, zero overlap, duplicate predictions, rare labels | Known tIoU/AP/F1 values, reviewer disagreement and label firewall; **not** source-frame acceptance |
| Video-to-video and two-up viewer | Same footage transcode / nonzero shift; independent ballet performance with same movement, costume, music | Source-family labels remain distinct; same-time index match cannot silently become global source equivalence |
| Crop-to-query | Image crop outside bounds, aspect/rotation changes, query hash/preset, remote-URL proxy input | Crop geometric provenance, robust query/refusing unsafe fetch, semantic marker clearly non-binding |
| Task state/MCP | Async start, task completed with no source, error after status update, retry/pause/restart | Stable source revision + task ID and durable replay; no secrets/log paths, client-only cache not source authority |
| video2reel render concepts | VFR original with source-native PTS and offset, 9:16 extreme subject at edge | Reject integer-second/nominal FPS cut; crop decision explicit, no generated captions treated as transcript |
| Recurser status loop | Completed zero-confidence score, failed network, canceled request, stale session storage | No uncontrolled polling or score-based QC PASS; preserve human/technical decision separation |
| Massive collections/cloud | Strictly synthetic data, known archive scale, developer-specified resource and egress budgets | No default backend/provider migration without measured need, source preservation and recovery |

## Cycle 1 — Objective integrity

**Changed:** excluded unrelated video generation, brand advertising, web research as mandatory steps. **Removed:** treating every one of fourteen repositories as a product feature. **Retained:** video retrieval, reviewer evidence, source identity, edit/QC and operational boundaries.

## Cycle 2 — Existing code reuse

**Changed:** compared external capabilities to VIP `src/gate0`, `src/gate1`, `src/vip_fvs`, `src/gate3`, `experiments/persistent_local_index`. **Removed:** need to copy Qdrant, Pinecone, arbitrary job storage or existing simple exact ranking. **Retained:** unexplored *multimodal* fusion and reference-image/video inputs as distinct capabilities, not duplicates of current local search.

## Cycle 3 — Architecture compatibility

**Changed:** constrained RRF joins to canonical source revision/window IDs and per-modality ranking provenance, explicitly rejected temporal cut upgrades. **Removed:** external provider seconds, title-derived IDs, SAGE positional alignment and model “confidence” as editorial/MEASURED authority. **Retained:** model-space separation, immutable media, native PTS, evidence classes and gate contracts.

## Cycle 4 — Adversarial source verification

**Changed:** re-opened real original source code for all fourteen and checked branch HEAD against pinned historical SHAs. **Removed:** imagined missing repo updates and README-only claims; named three actual DeepResearch post-baseline commits. **Retained:** verified RRF/score fusion, tIoU/AP/F1, status hooks, crop-to-image query and provider example risks. **Limit:** no runtime execution and not every notebook/dependency asset was exhaustively inspected.

## Cycle 5 — Scope, risk, maintenance

**Changed:** separated technical concept value from source-code legal and deployment constraints; marked copied research snapshots as non-product. **Removed:** unlicensed direct imports, cloud credentials, destructive source cleanup and overbroad MCP/provider default. **Retained:** MIT-snapshot research and safe future independent adapter/interface possibilities.

## Cycle 6 — Decision readiness

**Changed:** formed P2/P3/REJECT matrix, smallest future tests with success/fail and Owner authorization. **Removed:** urgent P0/P1 promises without measured deficit. **Retained:** finish authentic SigLIP2 Base alpha first; future design only if Gate1/2/3 triggers observed.

## Verification limitation

**Source code exists** and historical decisions point to it, but **test execution is NOT_OBSERVED**. Static correctness comparisons (algorithm structure) do not prove the algorithm works in the target archive. This report must not be treated as new Gate evidence.
