# VIP — EmbeddingGemma 2 Cookbook capability and fine-tuning research pack

**Date:** 2026-12-01 · **Status:** OWNER_REQUESTED DOCUMENTATION / RESEARCH PREPARATION ONLY  
**Canonical review base:** `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`  
**Private spike reviewed at:** `78a34995af8521955924200ae314b7d474107b02`  
**Google Cookbook pinned at:** `39627b14abf983c1493770e7ac93e6dec83e6731`

**Read this on the first opportunity before the next EmbeddingGemma 2 + MediaPipe spike or canonical retrieval planning session.** The Owner requests that useful Cookbook code and previously missed capabilities be retained, assessed and considered for the current AI-first discovery product, and wants a real bounded fine-tuning experiment rather than indefinite deferral. This is not a product implementation plan, a dataset grant or permission to execute training. The current [AI-first product design](../../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [handoff](../../project/01_CURRENT_STATE_AND_HANDOFF.md), [next-plan routing](../../project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md) and repository authority continue to govern.

## Decisions in one minute

- Use local **EmbeddingGemma 2** as preferred retrieval representation candidate; keep existing MediaPipe as complementary geometric evidence. Owner no longer wants SigLIP 2 pursued as the active alternative; preserve historical SigLIP work and Gate evidence. Not a comparative superiority certification or Gate promotion.
- Do **not** add a separate Gemma 4 generative model to replicate Google demos. Use existing supported Codex/Claude/compatible AI client through VIP's independent MCP and shared local core; image/video review requires verified client capability and separate disclosure authorization. Direct local search works without an AI client.
- First useful opportunities: existing index + Simple Visual RAG; bounded multi-query and lexical/dense rank fusion; agent-assisted candidate/evidence review; image/video reference retrieval. No all-archive reindex required merely to test query-side improvements.
- Parallel, independent **research** opportunity: controlled image-to-text contrastive fine-tuning and later video training smoke test with authorized data. Keep base checkpoint/index intact; compare isolated adapted spaces on independent event/source/dancer-group holdout. Colab BF16 GPU first, TPU separately assessed, not assumed plug-and-play.
- ROI, variable visual detail, optional captions/audio/OCR, MRL and edge runtimes merit selective ablation, not wholesale adoption. Gate 3 editing/export remains parked.

## Start here

| File | Purpose |
|---|---|
| [CAPABILITY_REPORT.md](CAPABILITY_REPORT.md) | Full brainstorming, source-specific reuse assessment, examples, architecture and failure analysis. |
| [FINE_TUNING_RESEARCH.md](FINE_TUNING_RESEARCH.md) | Proposed experiment protocol, dataset/labels, Colab preflight, control arms and promotion/stop conditions. |
| [INTEGRATION_OPPORTUNITIES.md](INTEGRATION_OPPORTUNITIES.md) | Actionable prioritized backlog, dependency/reuse mapping, smallest conditional trials and future-agent continuation note. |
| [SIX_CYCLE_REFINEMENT.md](SIX_CYCLE_REFINEMENT.md) | Six explicit adversarial refinement passes; rejected alternatives and reopen triggers. |
| [SOURCES.md](SOURCES.md) | All selected source, archive and direct Colab links; reading order; license and modification notes. |
| [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) | Full upstream notebook path screen, selected source/copy blob identities and dispositions. |
| [notebooks/](notebooks/) | 18 source-only .ipynb files organized by original upstream paths (11 originally requested, seven additional). |
| [LICENSE.txt](LICENSE.txt) | Original upstream Apache 2.0 license. |

## Execution boundary

Read, reconcile and plan; this pack does not authorize installs, model downloads, model inference or training, protected archive access, uploading frames or derivatives, provider calls, full re-index, product implementation, branch destruction, production promotion or Gate changes. Examples are proposed and illustrative, not measured results. User authorization to publish this research to main is distinct from authorization to run it. Independent reviewer/subagent and local workspace verifier availability are recorded as limitations, not fictional signoffs. No separate spike repository write is needed now: future Codex should read this canonical pack, compare it against its exact live branch, then seek the relevant execution grant and approved plan.
