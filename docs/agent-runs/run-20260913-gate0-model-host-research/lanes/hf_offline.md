# Lane memo: Hugging Face offline/revision/runtime controls

- Run: `run-20260913-gate0-model-host-research`
- Lane: `hf_offline`
- Base SHA: `283b003daf6c2e27931d4f957791f104026fa105`
- Mode: `REVIEW_ONLY`; no model, weights, package, runtime, host, inference, or media access was performed.
- Research date: 2026-09-13 (URLs below accessed 2026-09-13).

## Findings

### Offline and cache controls

1. The official Transformers installation guide says offline use requires model files to be downloaded and cached in advance. It documents `HF_HUB_OFFLINE=1` to prevent HTTP calls when loading and `local_files_only=True` in `from_pretrained()` as an alternative that only loads cached files. This is directly compatible with the Gate-0 no-egress boundary, but it is a loader control, not a substitute for the sandbox network sentinel. Source: <https://huggingface.co/docs/transformers/main/installation> (offline mode section, accessed 2026-09-13).
2. The official Hub environment-variable reference states that `HF_HUB_OFFLINE=1` makes no HTTP calls to the Hub; only cached files are accessed, and a missing cache file raises an error. It also states that `HfApi` calls raise `OfflineModeIsEnabled`. Set this before importing `huggingface_hub`, because environment variables are read at import time. Source: <https://huggingface.co/docs/huggingface_hub/main/package_reference/environment_variables> (accessed 2026-09-13).
3. `local_files_only=True` is an explicit parameter on `hf_hub_download` and `snapshot_download`; the file-download reference says it avoids downloading and returns the local cached file when present. Source: <https://huggingface.co/docs/huggingface_hub/package_reference/file_download> (accessed 2026-09-13).
4. Hub cache layout records refs, blobs, and `snapshots/<commit>` directories. A later acquisition should resolve a specific revision and preserve the resulting snapshot plus per-file digests; execution should load from an explicit local snapshot path with `local_files_only=True`, and also set `HF_HUB_OFFLINE=1`. Source: <https://huggingface.co/docs/huggingface_hub/package_reference/file_download> (cache-layout section, accessed 2026-09-13).
5. `HF_HUB_DISABLE_TELEMETRY=1` is documented as a global switch for telemetry emitted by Hugging Face libraries. It is useful defense-in-depth, but it does not prove arbitrary model/runtime code has no network behavior. Source: <https://huggingface.co/docs/huggingface_hub/main/package_reference/environment_variables> (accessed 2026-09-13).

### Revision pinning and remote code

6. The Hub download API documents `revision` as accepting a branch, tag, or commit hash. Gate-0 should use an immutable commit hash rather than `main`/a moving tag, and record the resolved repo revision and local weights/config/processor digests during the later authorized acquisition. Source: <https://huggingface.co/docs/huggingface_hub/package_reference/file_download> (API signature, accessed 2026-09-13).
7. Transformers Auto classes document `trust_remote_code=False` by default and warn that setting it to `True` executes code from the Hub on the local machine. For the frozen Gate-0 seam, prefer model families supported by built-in Transformers classes with `trust_remote_code=False`; a candidate requiring custom modeling/processing code should be treated as materially higher risk and needs explicit source/revision review. Source: <https://huggingface.co/docs/transformers/model_doc/auto> (Auto class parameter docs, accessed 2026-09-13).
8. The same Auto documentation exposes `code_revision` for repositories whose code is separate from model artifacts. If remote code is ever considered, both model `revision` and `code_revision` would need immutable pins and the code itself would need to be included in acquisition evidence; however, this lane recommends avoiding that path for Gate 0. Source: <https://huggingface.co/docs/transformers/model_doc/auto> (accessed 2026-09-13).

### Processor reproducibility and image-text candidates

9. Transformers' processor documentation defines multimodal processors as wrappers that group tokenizers and image processors, with save/load support through `ProcessorMixin`. This supports preserving the processor files/configuration as part of the immutable candidate identity rather than treating preprocessing as an undocumented implementation detail. Source: <https://huggingface.co/docs/transformers/en/main_classes/processors> (accessed 2026-09-13).
10. The official CLIP docs state that CLIP has separate image and text encoders whose projected features share a latent space and can be compared by dot product. `CLIPProcessor` wraps `CLIPImageProcessor` and `CLIPTokenizer`; the image processor documents RGB conversion, resize/crop, resampling, rescaling, and normalization parameters. This is a strong seam fit for the unchanged natural-language query and local cosine representation, subject to later empirical verification of finite outputs and exact dimensions. Source: <https://huggingface.co/docs/transformers/model_doc/clip> (accessed 2026-09-13).
11. The official `openai/clip-vit-base-patch32` model page identifies a ViT-B/32 image encoder and masked-self-attention text encoder trained to maximize image-text similarity, and gives the standard `CLIPModel`/`CLIPProcessor` loading path. The page does not establish a license label in the visible model metadata; do not classify its weights as permissively licensed without preserving and reviewing the exact model/repository license terms during acquisition. Source: <https://huggingface.co/openai/clip-vit-base-patch32> (accessed 2026-09-13).
12. The official `google/siglip-base-patch16-224` page labels the model `apache-2.0`, documents image-text retrieval as an intended use, 224x224 RGB normalization with mean/std `(0.5,0.5,0.5)`, 64-token text padding, `AutoProcessor`/`AutoModel` usage, and a 0.2B parameter count. The page explicitly describes SigLIP as a multimodal CLIP-like model and provides a built-in Transformers loading path. This makes it a plausible Tier-A/Tier-B candidate, but the page does not by itself establish the exact projected embedding dimension, Python 3.11.9 support, CPU throughput, arm64 support, or complete local cache footprint. Source: <https://huggingface.co/google/siglip-base-patch16-224> (accessed 2026-09-13).

## Implications for Gate-0 selection

- HF offline flags are necessary but not sufficient: the frozen `/usr/bin/bwrap --unshare-net` sandbox and child-network sentinel remain the authoritative zero-egress controls. Runtime dependencies outside the Hub (tokenizer libraries, image decoders, native libraries, PyTorch) must also be present in the frozen local environment; an offline Hub cache cannot prevent those components from attempting unrelated network access.
- Prefer a built-in Transformers architecture and local model directory. The later install/acquisition record should include model repo ID, immutable commit hash, every loaded file's digest, processor/tokenizer files and digest, Transformers/PyTorch versions, device/precision/thread settings, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, and explicit `local_files_only=True` on model and processor loads.
- `float64` need not be native to CLIP/SigLIP. Their model outputs are ordinarily lower-precision tensors; the existing Gate-0 seam can convert finite fixed-dimensional embeddings to float64 before row-major storage, then apply the frozen L2/pooling rules. This conversion is an implementation concern and must be checked in the later smoke; it does not alter the model's semantic identity.
- `openai/clip-vit-base-patch32` has strong documented protocol fit but unresolved weights-license classification from the model page; `google/siglip-base-patch16-224` has clearer visible Apache-2.0 metadata and explicit retrieval intent, but still requires acquisition-time verification of exact revision, dimensions, runtime support, and weights/processor artifacts.

## Not established by this lane

The following must remain `NOT_ESTABLISHED` until primary evidence is collected during the later, authorized acquisition/runtime work: exact candidate commit hash, complete weights and cache size, all-file SHA-256 manifest, Python 3.11.9 wheel compatibility for the selected exact dependency set, Linux x86_64/arm64 support for that set, CPU indexing time, RAM peak, deterministic cross-device numerics, telemetry behavior of non-HF dependencies, and whether any candidate-specific processor invokes custom code.

## Source ledger

| URL | Access date | Source type | Assertions supported |
|---|---|---|---|
| https://huggingface.co/docs/transformers/main/installation | 2026-09-13 | Official Transformers documentation | Offline requires pre-cached files; `HF_HUB_OFFLINE=1`; `local_files_only=True`; cache location |
| https://huggingface.co/docs/huggingface_hub/main/package_reference/environment_variables | 2026-09-13 | Official Hub API documentation | No-HTTP semantics; import-time env vars; telemetry disable |
| https://huggingface.co/docs/huggingface_hub/package_reference/file_download | 2026-09-13 | Official Hub API documentation | `revision`; `local_files_only`; cache snapshot/blob/ref layout |
| https://huggingface.co/docs/transformers/model_doc/auto | 2026-09-13 | Official Transformers API documentation | `trust_remote_code`; `code_revision` and execution risk |
| https://huggingface.co/docs/transformers/en/main_classes/processors | 2026-09-13 | Official Transformers API documentation | Processor composition and save/load semantics |
| https://huggingface.co/docs/transformers/model_doc/clip | 2026-09-13 | Official Transformers model documentation | CLIP shared image/text space; processor/image preprocessing |
| https://huggingface.co/openai/clip-vit-base-patch32 | 2026-09-13 | Official Hub model page/model card | CLIP architecture, loading path, intended research use, license metadata gap |
| https://huggingface.co/google/siglip-base-patch16-224 | 2026-09-13 | Official Hub model page/model card | Apache-2.0 label, retrieval intent, preprocessing, 0.2B params, loading path |

## Handoff

This is evidence for the main agent's synthesis only. No candidate is selected by this lane, no license is legally adjudicated, and no acquisition or execution is authorized by this memo.
