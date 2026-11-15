# Missed, underused and not-missed capabilities

**Scope note:** “missed” requires evidence that a relevant source has functioning code, VIP lacks that functionality *in applicable current scope*, and an opportunity was not evaluated. Historical deferral is **not** forgetting; planned work is not a functioning implementation.

| ID | Capability | Historically known? | VIP current position | Correct finding | Immediate next action |
|---|---|---|---|---|---|
| M01 | Same-footage re-encoded/resolution-variant matching | **YES**: VDF 2026-09-11 pinned | No inspected dedicated cross-video perceptual relation classifier | **UNDERUSED / DEFERRED**, not forgotten; archive relevance plausible but unmeasured | P2, freeze; test on future authorized fixtures |
| M02 | Shortened/shifted-source audio matching with visual verification | **YES**: VDF Chromaprint+sliding window | No same-purpose code observed | **UNDERUSED** for future archive-scale occurrence/lineage relations; current 130 samples reported all distinct | P2; independent positive/negative fixtures |
| M03 | Silence-/redub-tolerant visual temporal offset matching | **YES**: VDF AI DINOv2/ONNX | SigLIP exact search answers semantic text↔frame, not aligned same-footage search | **MISSING capability**, not proven currently needed | P2; conditional external adapter |
| M04 | Failed-decode cache and crash-suspect quarantine | **YES** in current VDF; older historical baseline had related retry/cache | VIP has durable recovery/index-tail reconcile, but crash quarantine for native decoder workload not separately confirmed | **PARTIALLY SOLVED differently**; possible Gate2 improvement | P2, only measured repeated-failure trigger |
| M05 | Per-drive HDD/SSD scan concurrency | **YES** VDF source | VIP has bounded multi-source, no comparable physical-drive policy independently checked | **DIFFERENT / deferred**, no measured problem | P3 |
| M06 | Two-up duplicate group review, visual algorithm badge, metadata comparison | **YES** original VDF GUI; richer since Sep | VIP has review artifact contracts, not rich broad duplicate UI | **FUTURE UX PATTERN**, not alpha | P2 |
| M07 | Google timecoded browse/seek UX | **YES** preserved prototype source | No equivalent turnkey alpha UI; CLI is approved | **INTENTIONALLY NOT REQUIRED** by alpha | P3 |
| M08 | Provider-specific image/video search, multimodal RRF | **YES** references | Single model-space exact retrieval, broader modalities Gate1 | **DEFERRED** not forgotten | P3 pending Gate1 |
| M09 | Rebuildable vector backend, ANN, persistence | **YES** externally; Qdrant/LanceDB radar | VIP already has `vectors.f32`+SQLite+mmap exact; prior simulated 320k report | **DO NOT REBUILD NOW** | KEEP_CURRENT_VIP_IMPLEMENTATION |
| M10 | Exact PTS/VFR, immutable identity, evidence and edit plan | VDF does not establish these at VIP fidelity | VIP has native robust implementations/contracts | **NOT MISSED — VIP ADVANTAGE** | KEEP_CURRENT_VIP_IMPLEMENTATION |
| M11 | OTIO / third-party QC fidelity / audio MIR | 2026-09-26 radar; not confirmed Phase0 cloned source baseline | Optional future Gate1/3 | **NEWLY_DISCOVERED_CANDIDATE** / not currently approved | P3/defer |
| M12 | Same-source family graph and provenance-aware retrieval diversity | VIP architecture concept, VDF may contribute matches | No complete source family graph confirmed in current code | **DESIGNED, NOT PROVEN NECESSARY** | P2 hypothesis only |

## WHAT WE SHOULD HAVE REUSED BUT DID NOT

**Not proven in the strong past-tense sense.** There is insufficient evidence that adopting VDF earlier would have improved the current *single-video* useful-moment alpha. The defensible narrower claim is: **we should preserve and later test its existing duplicate relation engine instead of starting a fresh one**, because the original design already captured VDF and no competing dedicated VIP detector was found in inspected current modules. Likewise, UI and negative-cache patterns merit references, not wholesale import.

## WHAT VIP ALREADY DOES BETTER

VIP's [source digest and revision tracking](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/indexer.py), [source-native PTS](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/media.py), [rational temporal authority](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/refinement.py), [multi-source restartable journal](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py), [index geometry and generation control](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/experiments/persistent_local_index/storage.py), and [QC evidence constraints](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/gate3/qc.py) are **architecturally stronger for provenance and edit correctness** than exporting VDF run-local groups/approximate offsets. This is domain-relative, *not* a runtime ranking or blanket correctness superiority.

## WHAT CHANGED UPSTREAM SINCE OUR ORIGINAL DESIGN

35 verified VDF commits: **partial visual gate / next candidate fallback, native autorotation, negative cache, CLI output order, metadata/difference review, ONNX fail-closed loading**. DeepResearch example +3 commits with provider API changes. All other 13 monitored originals match Sept pinned head. Exact links in [04](04_UPSTREAM_CHANGES_SINCE_BASELINE.md).

## WHAT WE SHOULD NOT IMPORT

No VDF delete/move/quality-best action, VDF `GroupId` as source-family ID, rounded partial offsets as cuts, model auto-download, unverifiable cache as canonical content, unlicensed demo code, provider/browser keys, unbounded remote URL/yt-dlp download, source cleanup routines, MoviePy second×fps cuts, or ANN without corpus-specific utility evidence.