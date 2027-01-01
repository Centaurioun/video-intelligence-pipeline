# Six-cycle iterative refinement — adversarial research ledger

Date 2026-12-01. Applied the repository's prior six-cycle method ([historical source-reuse audit](https://github.com/Centaurioun/video-intelligence-pipeline/blob/952b7ff1c45e093ddba2e5593d40c04bfa02cb4c/docs/research/upstream-source-reuse-audit-2026-11-15/13_SIX_CYCLE_ITERATIVE_REFINEMENT.md)) to this documentation pack. Superpowers brainstorming, verification-before-completion and requesting-code-review guidance were read. Owner explicitly delegated the research/documentation choices and canonical publication; no product implementation design approval, writing-plans execution, TDD, worktree implementation, agent spawning or model operations were invoked. No independent subagent/reviewer capability was available; these are six distinct self-review passes, not independent reviewers or experimental results.

| Cycle | Challenge / observed finding | Correction and retained decision |
|---|---|---|
| 1 — Product/authority | Previous conversation mixed EG2, Gemma 4, cloud Gemini and historical SigLIP migration. Current owner intent discovery and existing AI agent, not new generative model or editing. | Separate embedding/reasoning/geometry roles. Retain EG2 preference, historic SigLIP/Gate records; Gemma 4 examples are patterns, not dependencies. FT priority is research preparation only. |
| 2 — Exact source and code reuse | Earlier focus was user links only; full pinned upstream tree revealed LiteRT and hybrid SQLite. Hybrid demo uses MiniLM/random fallback and canned generation failure answer; Agentic demo uses Jina/Qdrant/Opik cloud, not EG2. | Archive 18 relevant source-only notebooks, catalog 5 inspected link-only and full path inventory. Extract FTS5/RRF and tool orchestration, not demo stacks, fake fallbacks or storage replacement. |
| 3 — Architecture/provenance | Spike small SQLite search fetches all rows; historical optimized persistent exact index showed metadata materialization bottleneck. Shared vector length not space identity. | Reuse shared core, active mask, deterministic ties, PTS rational, versioned representation; query-side experiments first. MRL/edge/ROI/audio/captions conditional. Explicit source revision and policy. |
| 4 — Falsification/evaluation | MR01 rank shifts unjudged, ROI blocked; three-artwork fine-tuning demo evaluates training images; WP5 synthetic projection not model training. Static image doesn't prove motion. | Freeze group-disjoint splits/queries, human rubric, B0/B1/R0 controls, image then video gradient smoke, regression and uncertainty. Negative results retained. Do not claim EG2 better than SigLIP by these results. |
| 5 — Operational/legal | Colab credits account-specific; public AI Pro page says 200 CCUs while Owner reports 100. GPU notebook BF16, TPU sources different model/framework; source-only notebooks may contain upload/install commands. | GPU-first, TPU conditional. No assumption of runtime, model availability or cost. Separate rights, egress/compute/model grants, no hub push. Strip outputs, attachments/metadata and one embedded Markdown image; retain notices. HDP link-only due missing local license header. |
| 6 — Handoff and convergence | Large report alone can disappear in future sessions; parallel FT product overlap could drift into implementation. Need exact pinned source and entrypoint. | README + source manifest + notebook tree + capability and experiment docs + opportunity register; index/handoff/next-plan pointers. No product code or Gate change. Explicit smallest conditional trials, stop rules and future-session note. |

## Rejected assumptions

- “RAG requires Gemma 4”: false; retrieval/context plus existing supported AI client suffices when authorized.
- “Every notebook is an integration dependency”: false; selected code patterns only; older generative/accelerator examples are background.
- “More frames/tokens or a higher similarity is better”: unjudged rank shifts cannot establish relevance.
- “Text/image/video with the same dimension can always share any index”: false; checkpoint, modality, prompt, preprocessing and space identity matter.
- “Train on nearby frames and random split”: leakage; group by independent source/event/performer families and freeze prior to mining.
- “A low loss proves useful movement retrieval”: no, independent retrieval and modality regression required.
- “TPU credits imply plug-and-play EG2 training”: not verified; GPU reference first.
- “AI-generated classifications, boxes or consensus are gold”: no; retain provisional evidence and human adjudication.
- “Public image means training/cloud rights”: no; asset-specific rights and consent required.
- “Local MCP means no egress”: false; client-side processing/disclosure must be governed.
- “Docs merged implies capability or Gate accepted”: false. Docs-only status.

## Verification posture

Static source and archive checks: pinned main/spike/upstream SHAs, source tree and selected blob identities, notebook JSON parsing and source parity at archive creation, upstream license byte identity, scoped high-confidence literal credential/media pattern scan. One source image was recovered from pinned Git blob after contents endpoint omission; uploaded file independently matched original blob. Original code and Markdown source cells preserved except disclosed inline image removal from Agentic RAG markdown cell 39. No notebook execution; no training, model download, archive access, inference or provider calls. Full local workspace verifier, hosted CI and independent reviewer results must not be reported as passing without actual evidence. Final integration uses protected-main normal PR route and exact remote tree comparison/readback; no bypass. See source manifest for archive identities.
