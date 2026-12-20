# VIP-COLAB-RESEARCH-01 — Muse Glimmer 1.5 feasibility lab

2026-12-20 | PROPOSED / RESEARCH ONLY / DRAFT | Anchor: `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` (remote main observed via GitHub API). No local checkout or product modification.

## Decision and non-goals

Owner requested a documentation-only draft PR and a separate, disposable Colab notebook (VIP-COLAB-01/02/03). Preserve the [current product](../../PRODUCT.md), [handoff](../project/01_CURRENT_STATE_AND_HANDOFF.md), [R164 completion-first decision](../superpowers/specs/2026-12-08-vip-post-integration-completion-design.md) and [VIP-FIN-26](../superpowers/specs/2026-12-17-vip-discovery-finish-design.md). The current shared local Python core, local generation/index, Swift desktop/Bridge and independent MCP remain authoritative; EG2 and MediaPipe are preferred existing candidates. Gate 0–2 synthetic state and parked Gate 3 are unchanged. This is outside the release critical path; no retrofit, new dependency, provider adoption, model training, index rebuild, real archive egress, production or merge authority. No H3 engineering dispatch or product worktree needed for this remote documentation-only change.

### Options

1. Local M5 Pro 24 GB: favorable custody; model + projector + buffers may exceed usable unified memory. Defer to separate measured comparison.
2. Colab interactive CUDA spike (selected): synthetic clips, bounded cost, independent outputs; no persistent API, reverse tunnel, scheduler or cloud dependency. A loopback server inside an active notebook is only an inference mechanism; shut down after run.
3. TPU port: no verified Glimmer/llama.cpp XLA route; not a drop-in CUDA replacement. Discover and report TPU but stop rather than install/convert.
4. Production cloud worker: rejected for now (custody, reliability, cost, platform policy, completion priority).

## Primary evidence (checked 2026-12-20)

- [Meta announcement](https://research.meta.ai/blog/muse-glimmer-1-5) and [original model card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B): ~30B dense model with native text/image/video input, text output, no audio modality. Original INT4 QAD/NVFP4 packages are distinct from community GGUF; NVFP4 acceleration targets Blackwell. Manufacturer benchmarks are not local evidence.
- [ggml-org GGUF card](https://huggingface.co/ggml-org/Muse-Glimmer-1.5-30B-GGUF) and [file listing](https://huggingface.co/ggml-org/Muse-Glimmer-1.5-30B-GGUF/tree/main), revision prefix 4d7120d. Q4_K_M 19.2 GB, Q8_0 29.6 GB, BF16 55.7 GB; matching Q8 projector 2.06 GB / BF16 3.85 GB, decimal file sizes not peak VRAM. Use matching 1.5 projector; avoid draft model.
- [llama.cpp #35153](https://github.com/ggml-org/llama.cpp/pull/35153) introduced support; [#35170](https://github.com/ggml-org/llama.cpp/pull/35170) fixed sampling; [b13515 build lineage](https://github.com/ggml-org/llama.cpp/actions/workflows/update-ops-docs.yml) includes sampling fix b13509 and BF16 accumulation b13514. Pin b13515, capture resolved commit. Source-inspected [server-common.cpp](https://github.com/ggml-org/llama.cpp/blob/b13515/tools/server/server-common.cpp) accepts video_url.url or input_video.data; [mtmd CMake](https://github.com/ggml-org/llama.cpp/blob/b13515/tools/mtmd/CMakeLists.txt) requires FFmpeg and LLAMA_SUBPROCESS for MTMD_VIDEO. Native MP4 request via localhost; no separate-image fallback masquerading as video. Runtime still untested.
- [Google One benefits](https://support.google.com/googleone/answer/14534406?hl=en) lists 200 CCUs, excludes trial memberships; actual student entitlement, remaining CCU and rates must be checked in account UI. [Colab FAQ](https://research.google.com/colaboratory/faq.html): dynamic limits, no guaranteed hardware, interactive use; no quota evasion or permanent service.

## Notebook implementation and acceptance plan

All cells outside VIP tree. Safe default CPU self-test with no downloads, Drive mount, or GPU use. Live run explicitly enabled only in user's Colab after checking entitlement, usage policies and budget. Only generated moving shapes by default; private media isn't authorized by this research record.

| Phase | Experiment | Required evidence |
|---|---|---|
| 01 | Discover GPU model, total/free VRAM (MiB), CUDA, host RAM/disk, TPU signals, tool versions. Profile based on measured capacity. | L4 near 24GB: Q4_K_M + Q8 projector, conservative 4096 context, one task, partial offload / CPU projector if needed; A100 40: Q4 first, optional Q8; A100 80: Q4 first, Q8/BF16 optional. T4 and TPU stop. |
| 02 | User-set available CCU and current rate; cap first experiment at 10 CCU, manual dashboard recheck. Download exact model/projector from pinned HF revision, compile pinned llama-server CUDA + mtmd video. | Record full revision, filenames, sizes, build commit, GPU, parameters; start loopback only; text health and actual MP4 request required. Build/download time also consumes budget. A timeout/deadline is advisory, not billing enforcement. |
| 03 | Generated 4/10/30/60s clips with changing shapes and known temporal order. Start short; longer cases optional. Single cold server, record startup and per-case latency, sampled whole-device peak VRAM, prompt/output tokens when returned, real-time factor, failures, expected order and manual judging. | Valid JSON structured response or explicit failed/invalid status; no automatic retry on OOM; record raw response separately from validation; capture provenance (content digest, config digest, source duration, synthetic evidence), atomic checkpoints + CSV/JSON, repeat only incomplete/new config tasks. No exact PTS claims from model. |

CCU estimate = elapsed connected GPU hours × user-entered current CCU/h; remaining budget = min(200, actual remainder, experiment cap). Manual input required, do not imply automatic Google billing or auto-disconnection. Stop server on error/finish; user disconnects runtime. Local file outputs first; optional private Google Drive checkpoint only with explicit consent; no media, access tokens or paths in Git.

## Potential value and acceptance boundary

Glimmer is a possible candidate caption/rerank enrichment for moments: scene descriptions, actions, formations, movement order, shot composition. It is not a qualified embedding encoder, ballet classifier, PTS annotator, ASR engine or source of human gold. Later approval would compare same admitted frozen corpus and queries with existing EG2/MediaPipe baseline, judged independently, no label leakage. Measure top-K utility and false positives, abstentions/coverage, incremental compute/CCU, latency and storage; compare uncertainty and source/interval attribution. No replacement until demonstrated incremental benefit; no claims of 400-hour coverage. Model descriptions are provisional; current canonical evidence classes unchanged, semantic interval not exact source-native PTS. Preserve immutable originals and occurrence/revision identities. Don't auto-import research JSON into canonical generation.

## Six-cycle iterative refinement

| Cycle | Challenge and applied correction | Gate |
|---|---|---|
| 1 scope | Rejected cloud-first pipeline; separate synthetic notebook and docs only, preserve FIN-26. | Diff contains only this Markdown. |
| 2 provenance | Rejected b13489-only assumption; sampling fix + later pin, model and matching projector costs independently. | Exact runtime/model pins and source readback. |
| 3 resource | 21.26 GB files != measured VRAM; L4 partial offload and short context, A100 quality ladder, explicit TPU refusal. | No unsupported profile silently selected. |
| 4 inference | Reject frame-only proxy as native video; pass actual MP4 data URI, require valid response, retain failures. | CPU payload test; live visual temporal test pending. |
| 5 budget/custody | Reject 200 hours and permanent server; explicit manual rate, cap, deadlines and loopback cleanup; synthetic-only default. | Budget refusal, no downloads in dry-run, explicit Drive consent. |
| 6 durability/utility | Identity-keyed atomic checkpoints, failed cases retained, baseline/human gold before adoption. | Resume, schema and failure tests; independent GPU and utility evidence pending. |

## Status

Source/design review only. Notebook is a separate artifact, not committed here. No real GPU tests, actual billing, model downloads, private media, production integration or Gates observed. Next: owner opens notebook in Colab, starts small synthetic experiment, supplies receipt; decide whether to stop/defer or request separately scoped evaluation. Do not activate this on existing product frontier.
