# VIP — Upstream Technology, Code Reuse & Missed Capabilities Audit

**Date:** 2026-11-15 · **Publication:** separate docs-only research branch, not canonical main decision.  
**Pinned VIP main:** `7d906c92993a51592d60467db7bfd3d215d1b3d9`; **VDF historical:** `657605427548d37f4b49402cd57b152588671c0a`; **VDF current:** `4ab0e821e941acebffefcc18484e9e1ca406e6cb`. PR #269 remained open/unmerged when the publication location was selected. Original media and application code untouched.

## Executive entry points

- **[01 — Executive Decision Report](01_EXECUTIVE_DECISION_REPORT.md)** — explicit answers to the 12 stop-condition questions.
- **[02 — Historical External Repository Discovery Register](02_HISTORICAL_EXTERNAL_REPOSITORY_DISCOVERY_REGISTER.md)** — 15 tracked original upstreams + fork provenance and separately recovered Google app.
- **[03 — Video Duplicate Finder Deep Source Audit](03_VIDEO_DUPLICATE_FINDER_DEEP_SOURCE_AUDIT.md)** — classic/AI/audio/partial mechanisms, failure and review.
- **[04 — Upstream Changes Since Historical Baseline](04_UPSTREAM_CHANGES_SINCE_BASELINE.md)** — 35 VDF commits, 3 DeepResearch commits, other 13 unchanged.
- **[05 — Other External Repository Audits](05_OTHER_EXTERNAL_REPOSITORY_AUDITS.md)** — fourteen scoped assessments and later radar.
- **[06 — Google AI Studio Application Traceability](06_GOOGLE_AI_STUDIO_TRACEABILITY.md)** — preserved React/Gemini app and unsafe boundaries.
- **[07 — Current VIP Capability Map](07_CURRENT_VIP_CAPABILITY_MAP.md)** — exact modules, symbols, static maturity, independent verification limits.
- **[08 — External-to-VIP Code Mapping](08_EXTERNAL_TO_VIP_CODE_MAPPING.md)** — exact source ↔ VIP interfaces and reuse classifications.
- **[09 — Missed Capabilities Register](09_MISSED_CAPABILITIES_REGISTER.md)** — missing versus deferred versus solved.
- **[10 — Duplicate/Provenance Architecture Alternatives](10_DUPLICATE_PROVENANCE_ARCHITECTURE_ALTERNATIVES.md)** — six competing approaches and nonbinding recommendation.
- **[11 — Prioritized Integration Matrix](11_PRIORITIZED_INTEGRATION_MATRIX.md)** — evidence-weighted P2/P3/REJECT decisions.
- **[12 — Test and Verification Strategy](12_TEST_AND_VERIFICATION_STRATEGY.md)** — discriminating fixtures, expected classes and metrics.
- **[13 — Six-Cycle Iterative Refinement](13_SIX_CYCLE_ITERATIVE_REFINEMENT.md)** — changed/removed/retained for each pass.
- **[14 — Rejected Alternatives & Reconsideration Triggers](14_REJECTED_ALTERNATIVES_AND_RECONSIDERATION_TRIGGERS.md)** — licensing, safety and maintenance.
- **[15 — Exact GitHub Source/Commit Reference Index](15_EXACT_GITHUB_SOURCE_AND_COMMIT_REFERENCE_INDEX.md)** — pinned original upstream and VIP paths.
- **[16 — Recommended Smallest Next Experiments](16_RECOMMENDED_SMALLEST_NEXT_EXPERIMENTS.md)** — conditional, not approved test packets.
- **[17 — Open Questions & NOT_OBSERVED](17_OPEN_QUESTIONS_AND_NOT_OBSERVED_FACTS.md)** — explicit unproven runtime/historical assertions.

## Machine-readable artifacts

- [source-registry.json](source-registry.json) — all 15 original upstream full SHAs, forks and provenance labels.
- [priority-matrix.csv](priority-matrix.csv) — required 17-column row-by-row integration recommendation.
- [verification-receipt.json](verification-receipt.json) — static evidence and expressly unexecuted operations.

## Key decisions and integrity caveats

1. The original VDF upstream was **historically considered**, and a detached fork commit was pinned in Sept; it was **not copied into VIP**.
2. Owner fork `master` and original upstream `master` **currently match at `4ab0e821e941acebffefcc18484e9e1ca406e6cb`**; the 35 commits compare September inspected SHA to present.
3. VDF candidate similarities and integer-second matched offsets cannot replace digest identity, source-native PTS, model-space separation, human editorial decision or QC.
4. An optional read-only VDF CLI relation report is a **P2 future trial**, not approved adoption. The Owner's Nov14 authentic SigLIP2 Base one-video alpha freeze remains the scheduling authority.
5. **No protected media scanned, no inference/provider call, no model weight downloaded, no source edit and no Gate promotion.** Code/tests were inspected statically; no runtime test PASS is claimed.

[Historical source registry](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/reference-pack/manifest.yaml) · [Owner alpha freeze](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md) · [VDF source delta](https://github.com/0x90d/videoduplicatefinder/compare/657605427548d37f4b49402cd57b152588671c0a...4ab0e821e941acebffefcc18484e9e1ca406e6cb).