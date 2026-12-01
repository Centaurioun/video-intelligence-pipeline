# Integration opportunities — next-session reading and conditional backlog

Date 2026-12-01. All rows are proposed study/implementation-planning candidates unless already covered by current approved design. Do not dispatch implementation, install or execute models, access protected archive or call providers from this register. The active product remains discovery, not editing. Read [report](CAPABILITY_REPORT.md), [fine-tuning research](FINE_TUNING_RESEARCH.md) and [sources](SOURCES.md). Priorities describe value/sequence, not authority. Existing code should be reused before inventing new interfaces.

| ID / priority | Capability / code lesson | Reuse surface and smallest conditional test | Blocker or success signal |
|---|---|---|---|
| O01 P1 | Exact EG2 model/processor identity | Spike model.py, processor_receipt; reconcile pinned installed checkpoint, prompt mapping, finite norm and sampling with canonical generation contract | Same-space identity and reproducible receipts; mismatch fail closed |
| O02 P1 | Terminology/aliases + natural-language expansion | Existing query path, French canonical terms, TR typo/phonetic aliases, English descriptions; compare single query vs 2–4 bounded distinct variants | Independent P@k, no mandatory mean embedding |
| O03 P1 | Simple Visual RAG | Existing candidate result + evidence/preview retrieval through shared core; direct search still works | Grounded response with inspected evidence IDs and unknowns; no new Gemma 4 |
| O04 P1 | Dense+sparse RRF | Adapt FTS5/Unicode61 and RRF from hybrid notebook; existing exact score path retained; test diacritics, literal query, absent text, ties, inactive rows | Better useful ranks; no fake vector/canned fallback |
| O05 P1 | Image-reference search | Add modality adapter around exact model.encode image input; existing compatible video windows query-only | Held-out cross-modal matches; no same-source leakage |
| O06 P1 | Video-reference search | Reuse ordered embed_video, exact source-native frame manifest; different source/event positives | Dynamic retrieval vs static resemblance; no frame-from-fps arithmetic |
| O07 P1 | Agentic Visual RAG | Existing Codex/Claude supported MCP; bounded tools, search/inspect/refine/stop; typed responses | Evidence-grounded answer, budget, permissions, offline fallback |
| O08 P1R | Controlled EG2 fine-tuning | Existing spike WP5 + official multimodal trainer; FT0 smoke, FT1 independent image triplets, FT2 actual video collator smoke | Separate data/model/CU grant and human labels; isolated checkpoints |
| O09 P2 | Mixed multimodal query | Interleaved text+image vs separate ranks; test textual condition and visual reference tradeoffs | Same-space proof, independent condition judgment |
| O10 P2 | Multi-scale / phase/overlap | Existing profiles and historical MR01 ablation; freeze candidate windows and labels | Quality vs indexing/time/preview cost, no rank change = quality assumption |
| O11 P2 | Pose-derived ROI and group ROI | MediaPipe existing evidence; frozen full vs crop comparison, preserve crop transform and context | Blinded ROI test; retain full frame, handle occlusion and identity ambiguity |
| O12 P2 | Variable detail/processor budget | Image notebook token counting concepts + actual spike processor receipts | Retained frames and actual tokens; no nominal token arithmetic as evidence |
| O13 P2 | Selected visual review | Multi-image/ordered frames via authorized client; visual observations linked to actual images | Independent rubric, abstention, no continuous video claim |
| O14 P2 | Temporal follow-up | Candidate parent + narrower PTS windows via existing deterministic decode | Source-native evidence and uncertainty, not event/edit boundaries |
| O15 P2 | OCR/caption text sidecars | Selected previews, structured derived text with source and model/prompt fingerprint | No unreviewed metadata overwrite; prompt injection and privacy checks |
| O16 P2 | Audio-semantic search | EG2 audio encoder, separate representation and observed stream availability | Audio retrieval independent test; not ASR/music tempo |
| O17 P2 | Clustering, category suggestions | Inference notebook task prompts; source-diverse exploratory navigation | No labels, no exclusion/deletion, user discovery value |
| O18 P2 | MRL candidate generation | Full 768 oracle; truncate/normalize 512/256/128; short shortlist, exact rerank | Shortlist recall and measured speed/memory; no incompatible mixing |
| O19 P2 | Frozen-vector relevance reranker | WP5 synthetic feasibility; actual query/candidate interaction, label-controlled training | Independent retrieval gain vs B1; no archive re-embed if base vectors fixed |
| O20 P2 | Local edge runtime | LiteRT RAG source, compare only if MPS/cold-load/packaging gap measured | Exact text/image/video parity, rights, package compatibility |
| O21 P2 | Cached previews, provenance and incremental generation | Existing approved UI/core design; generation keys, source revision, PTS, rights | Cache validity, no source mutation, no duplicate expensive decoding |
| O22 P2 | Human feedback/relevance review | Local explicit judgments, review unknowns and disagreement; dataset export separate | Verified label quality, split leakage safeguards |
| O23 P3 | Text-only model adaptation | Official EG2 contrastive text notebook | Only if alias baseline insufficient; crossmodal regression and separate checkpoint |
| O24 P3 | Gemma 4 generative SFT/QLoRA | Notebook reference for general multimodal collators/label masking | No new generative model; revisit only if supported agent gap warrants |
| O25 P3 | TPU trainer adaptation | Archived Torch/XLA, Keras/JAX distribution, JAX TPU inference | Verified current backend gradient smoke, actual cost comparison; GPU first |
| O26 P3 | Delegation/audit patterns | Function calling and HDP sources; existing policy and MCP contracts | No new HDP/ADK framework; test fail-closed scope expiry |
| O27 P3 | ANN/vector services | Existing exact index evidence; consider only real workload deficit | Measured bottleneck, exact-oracle recall, migration/recovery/cost |
| O28 P3 | Domain-specific training data expansion | Active learning/hard-negative mining from real failures; licensed adult/public references | Human-confirmed labels, rights, source-family split, no unapproved archive use |

## Minimal examples of useful combined queries

- “Find this pose but with an ensemble rather than a solo” → image reference + descriptive text arm + group context inspection; don't assume the interleaved representation enforces all clauses.
- “Türkçe: arabeskten attitude'a geçiş” → preserve original, canonical terms arabesque/attitude and English descriptive sequence; ACTION candidate; FINE/source-native follow-up only where authorized; no static inference of transition.
- “Show moments where a dancer turns and lands from a jump” → retrieve candidate video sequence, pose where available, inspect ordered phases; sparse frames may only support broad relevance.
- “Find Nutcracker rehearsal with applause” → lexical event metadata, visual rehearsal arm, audio semantic arm if stream indexed; no claim of actual applause without audio evidence.
- “Find similar opening formations across different events” → reference video query, source-family diversity, no duplicate collapse/deletion; original source playback.

## Dependency-safe two-lane continuation

**Lane A product planning:** reconcile canonical and spike compatibility before code; preserve one shared core. Choose the smallest useful direct search/visual evidence/MCP path and bounded rank fusion/reference query studies. No agent framework/cloud/vector-store migration. **Lane B research planning:** clear small dataset and compute grant, freeze protocol, FT0/FT1 and separate FT2 smoke, preserve results including failures. Work can overlap when ownership/resources genuinely independent; no duplicate work or speculative concurrency. Neither lane automatically authorizes the other, blocks on optional unrelated work or promotes a Gate.

## Copy-ready continuation note (for next spike/Codex conversation; not an execution prompt)

Read canonical main at current verified SHA, docs/project handoff and the current AI-first design, then this package. Read current spike model/profile/index/evidence and compare to canonical contract. The Owner wants to keep EG2 + MediaPipe, use existing compatible Codex/Claude-style AI reasoning instead of a new Gemma 4 generator, investigate useful Cookbook code, and actually plan a bounded fine-tuning experiment. Prioritize Simple Visual RAG, bounded agentic retrieval, hybrid RRF and image/video reference search, not a blanket rewrite. Use the pinned official notebooks as read-only source references, not Run all. Produce a brief current-state/reuse delta and proposed smallest independent trials with success/stop conditions, actual costs and precise authorization needs. Surface FT research as an immediate planning opportunity and the product lane's next useful feature selection. Ask for the needed scope grants/approved implementation design before media/model/provider/training/installation or product code changes. Retain exact SHA, provenance, evidence classes, immutable source and PTS/timebase. Do not reopen Gate 3 or historical SigLIP migration. No execution authority is conveyed by this note.

## Reconsideration triggers

Escalate to more complex model/runtime, tracker/segmentation, fine-tuned additional index, ANN or distributed processing only when an observed quality/coverage/latency/scale failure remains after simpler alternatives, and a controlled comparison demonstrates useful net benefit. Preserve failed/negative results. If source rights/consent, model availability, adapter support or label quality are blocked, use safe fixture research or park the affected trial, not the entire product.
