# Original-upstream changes since pinned historical revisions

**Method:** compare public original upstream branch refs to September 11 baseline at observation 2026-11-15, not Owner-fork PR counts. Compare source/file tests where impact matters. No binaries/builds executed.

## VDF: historical `657605427548d37f4b49402cd57b152588671c0a` → current `4ab0e821e941acebffefcc18484e9e1ca406e6cb`

[Authoritative exact 35-commit GitHub compare](https://github.com/0x90d/videoduplicatefinder/compare/657605427548d37f4b49402cd57b152588671c0a...4ab0e821e941acebffefcc18484e9e1ca406e6cb): **ahead_by=35, behind_by=0**. The current Owner fork `Centaurioun/videoduplicatefinder` `master` also resolves to `4ab0e821e941acebffefcc18484e9e1ca406e6cb`, so master presently has **zero observed missing upstream commits**.

| Upstream commit | Verified changed source and effect | VIP relevance |
|---|---|---|
| [`84e89e0`](https://github.com/0x90d/videoduplicatefinder/commit/84e89e01599ad53c9f34639fd22f739fbd86be72) | `VDF.Core/ScanEngine.cs`, `VDF.Core.Tests/PartialClipVisualGateTests.cs`: no overlapping visual samples must fail visual gate; rejected longest candidate falls through to next source | **Highest correctness lesson**; review match chains and negative evidence, not automatic source family |
| [`4f86fc9`](https://github.com/0x90d/videoduplicatefinder/commit/4f86fc96e733d8a9473cc135381a17fe6d9bd4fe) | `FFmpegNative/FrameOrientation.cs`, `VideoStreamDecoder.cs`: display matrix rotation/mirror for native decoded frames | Test upright/transcoded match parity, but do not import native decoder to replace VIP PTS |
| [`63233ca`](https://github.com/0x90d/videoduplicatefinder/commit/63233ca2d0306805a356b0caf058b1dc55abd2ed) | `AI/DenseEmbeddingStore.cs`, tests: store failed decode marker keyed to unchanged file and avoid repeat | Gate 2 recoverability/cost pattern; must distinguish transient failure |
| [`2b05a0a`](https://github.com/0x90d/videoduplicatefinder/commit/2b05a0a0d473d9a45446db72cabbb895aaea95c6) | `CLI/Output/ResultFormatter.cs`, tests: shared JSON/CSV/text grouping and stable ordering | Easier deterministic adapter normalization; group IDs still run scoped |
| [`4735082`](https://github.com/0x90d/videoduplicatefinder/commit/4735082d7aa3055a94f086c9b1da64f4e5c1cc4f) | `ScanEngine_TrackLanguages.cs`, `ResultFormatter.cs` etc: tracks' audio/subtitle languages in outputs | Archive metadata review enhancement, not semantic evidence |
| [`7582532`](https://github.com/0x90d/videoduplicatefinder/commit/75825325cef14ed30884b9fe44ffdb8dfb65676c) | `Utils/FileMetadata.cs`, `MetadataCompareVM.cs`: side-by-side metadata comparison | Human source-family review inspiration |
| [`f99eb97`](https://github.com/0x90d/videoduplicatefinder/commit/f99eb976ba57bb3b9ddc34b8642b31515b22acee) | `VDF.GUI` results AI-contribution group filter and tests | Inspect which method found relation; provenance UI pattern |
| [`21ec967`](https://github.com/0x90d/videoduplicatefinder/commit/21ec967e2e108bb9a2f09f937be000fb1e2c3615) | `.github/workflows/releases.yml`: immutable version-tag release workflow | Pin static binaries and verify digest if later approved |
| [`4ab0e82`](https://github.com/0x90d/videoduplicatefinder/commit/4ab0e821e941acebffefcc18484e9e1ca406e6cb) | `AI/AiComponents.cs`, `OnnxEmbedder.cs`, tests: failed configured ONNX native runtime must **not** fall back to unintended Windows runtime | Fail-closed runtime identity, highly compatible principle |

More Sep20 UX/accessibility commits affect presentation, not the core provenance engine; see complete 35-commit compare for exhaustive changed-file history. This table is a **selected correctness/reuse matrix**, not all 35 detailed commits. Merge labels must not be inferred from commit subjects.

**PR state discipline:** original upstream [PR #916](https://github.com/0x90d/videoduplicatefinder/pull/916) “Persist result grouping in VDF.CLI” and [PR #921](https://github.com/0x90d/videoduplicatefinder/pull/921) “nightly + versioned release workflow” were **unmerged** at inspection. Related functionality can independently appear in master; do not attribute commits to these unmerged PRs. Older merged PRs #904, #913, #914 predate the historical baseline.

**Release discipline:** [v4.1.1](https://github.com/0x90d/videoduplicatefinder/releases/tag/v4.1.1) is immutable-tag release built from `21ec967e2e108bb9a2f09f937be000fb1e2c3615`; the rolling `4.1.x` release reports build `4ab0e82` but its assets are **mutable**, not reproducible by tag name alone. Current source `master@4ab0e82` includes post-v4.1.1 fixes. Current original release doesn't prove macOS install/run quality.

## Other 14 historical original upstreams

| Repo | September pinned commit versus 2026-11-15 branch HEAD | Change determination |
|---|---|---|
| video2reel | `08ec169=08ec169` | No upstream branch-head delta |
| Indexing-Tooling | `9bff310=9bff310` | None |
| Twelve-Labs-Content-Recommendation | `3747cf1=3747cf1` | None |
| Twelve-Labs-Content-Intelligence | `21f5fa5=21f5fa5` | None |
| SAGE | `fe6facc=fe6facc` | None |
| **TwelveLabs-Video-DeepResearch** | `07efb1f` → `793901a` | **3 commits ahead, 0 behind**; changes `backend/service/sonar_service.py`, `twelvelabs_service.py`, routes/requirements/frontend/README. Current `SonarService.deep_research` uses Perplexity Agent API with `web_search` tool/citation parsing. API compatibility and live behavior NOT_OBSERVED. |
| twelve-labs-claude-code-plugin | `c9d4936=c9d4936` | None |
| multi-modal-video-search | `9f6dc2e=9f6dc2e` | None |
| video-embeddings-evaluation-framework | `4efffd3=4efffd3` | None |
| tl-marengo-bedrock-s3 | `b30fdf7=b30fdf7` | None |
| crop-seek | `b57bdbc=b57bdbc` | None |
| creator-discovery | `80a61f8=80a61f8` | None |
| brand-integration-assistant-public | `88431c9=88431c9` | None |
| Recurser | `9cda1a2=9cda1a2` | None |

[DeepResearch exact compare](https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch/compare/07efb1f0c267caa050b5470ca49b60aae9eb1f95...793901a1b071c976bb2da4090bcdceac9e6ff6e0). Equality here is **branch HEAD equality**, not exhaustive security or external SDK/dependency stability. A matching head does not make a provider-backed demo operational in 2026.

**NOT_OBSERVED:** unvisited source branches/tags, exact dependency-release drift across all projects, runtime regressions, benchmark improvements, fork timelines between observations, all private PR discussion context.