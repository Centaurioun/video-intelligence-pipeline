# VIDEO INTELLIGENCE PIPELINE — UPSTREAM CODE REUSE & MISSED CAPABILITIES DECISION REPORT

**Date:** 2026-11-15 · **Classification:** documentation-only independent static audit · **Owner disposition:** none sought or implied.  
**VIP canonical base:** `7d906c92993a51592d60467db7bfd3d215d1b3d9` · **PR #269:** open/unmerged at observation · **VDF historically inspected:** `657605427548d37f4b49402cd57b152588671c0a` (2026-09-11) · **VDF current:** `4ab0e821e941acebffefcc18484e9e1ca406e6cb`.

## Executive verdict

**The major source was not forgotten; its implementation was intentionally kept external.** The first-generation VIP research register explicitly tracked original upstream [0x90d/videoduplicatefinder](https://github.com/0x90d/videoduplicatefinder) through the Owner fork, pinned its commit, mapped code and rejected automatically canonicalizing/deleting matches. [September reference note](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/videoduplicatefinder/NOTES.md) and [ASTRA D12–D13](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/architecture/ASTRA_DECISION_REGISTER.md) settle *historical consideration*, not whether every valuable algorithm was later implemented.

**VIP has no evidenced equivalent of VDF's complete cross-video perceptual and partial-copy relation detector within the inspected current modules.** VDF implements grayscale and pHash frame comparisons, optional DINOv2 ONNX frame embeddings, Chromaprint-based sliding audio matches, independent dense frame/time-offset agreement, visual verification, cache/checkpoint/retry safeguards and manual group comparison. This is a genuine *potential* future source-family capability gap, not proof of a current retrieval failure. See [VDF source audit](03_VIDEO_DUPLICATE_FINDER_DEEP_SOURCE_AUDIT.md).

**Critical correction:** at 2026-11-15 original `0x90d/videoduplicatefinder` `master` and `Centaurioun/videoduplicatefinder` `master` both resolve to `4ab0e821e941acebffefcc18484e9e1ca406e6cb`. No current master-branch fork lag was observed. **Thirty-five upstream commits** separate the *historically evaluated revision* `657605427548d37f4b49402cd57b152588671c0a` and current head; these are not 35 missing fork commits or PRs. [Exact compare](https://github.com/0x90d/videoduplicatefinder/compare/657605427548d37f4b49402cd57b152588671c0a...4ab0e821e941acebffefcc18484e9e1ca406e6cb).

**VIP already independently solves higher-integrity problems that VDF does not:** canonical source revisions and digest provenance; source-native PTS/timebase and fail-closed VFR handling; explicitly classified evidence; generation/embedding-space identity; source snapshot and temporal authority; human-bound editorial decisions; synthetic render/QC contract. Replacing these with VDF's run-scoped GroupId, path-keyed cache or integer-second partial offset would be a regression. [Canonical contracts](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/architecture/CANONICAL_CONTRACTS.md), [VIP inventory](07_CURRENT_VIP_CAPABILITY_MAP.md).

**The highest-value current upstream fixes** are a partial-match visual-gate correctness repair (including fall-through to alternative candidate source), native display-rotation correctness, persistent failed-decode negative caching, CLI output order invariance, and fail-closed ONNX runtime selection. None has been independently runtime-tested inside VIP. [Change index](04_UPSTREAM_CHANGES_SINCE_BASELINE.md).

**Google AI Studio source is recovered** at [`prototypes/google-video-analyzer/`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/prototypes/google-video-analyzer/). It is a browser Gemini video-analysis and clickable semantic marker prototype, **not** an archive semantic index or PTS editor. Its seek/inspection interaction is a future UX reference; browser-bundled Gemini API credentials and provider-generated time strings disqualify wholesale reuse. [Prototype audit](06_GOOGLE_AI_STUDIO_TRACEABILITY.md).

## Questions and decisions (scope-sensitive)

| Stop-condition question | Evidence-grounded answer |
|---|---|
| 1. Which repositories? | 15 confirmed historically captured sources, precisely listed in [register](02_HISTORICAL_EXTERNAL_REPOSITORY_DISCOVERY_REGISTER.md); later discoveries are distinct. |
| 2. Which actually used? | Selected permissive reference snapshots, source/UX/evaluation concepts, and independent VIP code; **no direct VDF source incorporation** established by the 2026-09 reference manifest. Full across-history copying is NOT_OBSERVED. |
| 3. Forgotten/underused? | VDF source relation mechanism is **deferred/underexploited**, not forgotten; Google UX and some matching/evaluation/operational patterns have not been promoted. |
| 4. What changed? | VDF +35 commits; TwelveLabs Video DeepResearch +3; 13 other monitored original upstream branch heads match historical captured SHA. [Matrix](04_UPSTREAM_CHANGES_SINCE_BASELINE.md). |
| 5. Existing replacement implementations? | Optional **VDF CLI relation reports** could avoid rebuilding perceptual/partial dedupe, subject to benchmark, safe read-only wrapper, output/schema/licensing checks. Do **not** replace VIP PTS, identity, index or QC. |
| 6. Are we rebuilding solved capabilities? | For exact duplicate-by-content and semantic index **no evidence of wasteful duplication**; for cross-encoding/partial relation detection, implementation from scratch before testing VDF would risk reinventing its mature mechanisms. |
| 7. Realistic reuse? | VDF CLI JSON/CSV interface, matching algorithm designs, crash journal/negative-cache patterns, metadata comparator UX; code copy not recommended. |
| 8. Which independent? | Canonical inventory, source digest/occurrence/revision identities, PTS/refinement, evidence ledger, model-space IDs, human decisions, plans, renderer/QC. |
| 9. Archive-scale relation policy? | Inventory immutable originals; derive separate match edges with method/uncertainty/version/offset; review ambiguous matches; optionally diversify retrieval **only under reviewed, benchmarked policy**. |
| 10. Roadmap impact? | **Record** optional post-alpha dedupe/relation decision point and discriminating hard-negative tests. No immediate critical-path expansion. |
| 11. Implement first? | **Nothing from this audit before authentic SigLIP2 Base one-video alpha.** If later authorized, smallest experiment is offline/read-only VDF result import against synthetic authorized fixtures vs baseline, not a new subsystem. |
| 12. Additional approval? | Any real archive scan, VDF/model download or execution, provider/network calls, benchmark, new source implementation, media edits, Gate promotion and licensing-dependent distribution. |

## Priority and freeze

The [2026-11-14 Owner alpha feature freeze](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md) controls scheduling. Authentic SigLIP2 Base single-video indexing, fresh-process requery, honest POINT candidates and receipt form the only current product alpha exit. Cross-video dedupe is not an alpha MUST. Hence **no new P0 product feature identified**, even though some VDF upstream correctness fixes are important *inside VDF*. See [matrix](11_PRIORITIZED_INTEGRATION_MATRIX.md) and [smallest experiments](16_RECOMMENDED_SMALLEST_NEXT_EXPERIMENTS.md).

## Evidence integrity and boundaries

- **VERIFIED (static):** original/upstream refs, 15-source September manifest, exact Git compare, named VDF/VIP modules and the preserved Google app. Source tests exist.
- **NOT_OBSERVED:** actual performance/accuracy on 130 ballet videos or intended full archive; FFmpeg/.NET/macOS compatibility in a current run; runtime execution of external repositories; original implementation copied by unexamined historical branches; all source licenses; third-party API success.
- **NOT AUTHORIZED:** any application change, model download/inference, private/protected archive scan, render/export, Gate disposition/promotion.
- **Publication:** this is an *audit proposal* in a new docs-only PR, not an architecture approval. PR #269 is left untouched.

**Recommendation:** preserve VIP's independent canonical architecture; keep VDF as a bounded, read-only external relation-evidence candidate after alpha; falsify its value on explicitly authorized fixtures before implementing or importing any duplicate/provenance stack.