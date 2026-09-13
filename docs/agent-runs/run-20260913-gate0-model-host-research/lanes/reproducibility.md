# Lane memo — reproducibility of offline image/text encoders

**Run:** `run-20260913-gate0-model-host-research`  
**Lane:** `reproducibility`  
**Base:** `283b003daf6c2e27931d4f957791f104026fa105`  
**Mode:** REVIEW_ONLY; public-web evidence only; no acquisition, installation, model load, inference, or media access  
**Access date:** 2026-09-13 (Europe/Istanbul)

## Scope and conclusion

This lane compared reproducibility risks for three concrete, non-generative image/text families that are plausible Gate-0 candidates: OpenAI `openai/clip-vit-base-patch32` through Transformers, Google `google/siglip-base-patch16-224` through Transformers, and LAION `CLIP-ViT-B-32-laion2B-s34B-b79K` through OpenCLIP. All expose image and text feature paths in a common learned image/text space according to their official model documentation. None is fully proven against the frozen Gate-0 host, exact Python `3.11.9`, exact local dependency lock, or deterministic repeatability without the separately authorized smoke.

For reproducibility alone, the strongest implementation pattern is a locally materialized, revision-pinned Transformers model directory with processor/tokenizer files and weights digests, `HF_HUB_OFFLINE=1`, and `local_files_only=True`. SigLIP has the clearest published fixed preprocessing facts (224×224, RGB mean/std 0.5, text padding to 64 tokens), but its exact model/processor/config/weights dimensions and runtime behavior still require acquisition-time verification. OpenAI CLIP has a mature, simple image/text feature API, but its model card explicitly scopes use to research and warns against untested deployment. LAION OpenCLIP is technically viable and documents local checkpoint loading, yet adds a second model factory/tokenizer/preprocessing stack plus checkpoint-specific activation (`quickgelu`) choices that increase identity drift risk.

This is a reproducibility ranking, not a quality ranking. It does not select a winner or establish any host sizing.

## Candidate findings

### OpenAI CLIP ViT-B/32 — `openai/clip-vit-base-patch32`

* **Shared space/API:** The official card describes a ViT-B/32 image encoder and masked-self-attention text encoder trained to maximize image/text similarity. Transformers documents `CLIPModel.get_image_features` and `get_text_features`, each returning projected feature tensors. This fits the Gate-0 seam conceptually.
* **Preprocessing/tokenizer:** `CLIPProcessor` wraps `CLIPImageProcessor` and `CLIPTokenizer`; the processor object and all tokenizer/image-processor JSON files should be retained and digested. The docs identify `pixel_values` as processor output and token IDs/attention masks as tokenizer output, but the page does not provide every interpolation/crop implementation detail in a compact immutable recipe. Freeze the exact processor files and call arguments rather than relying on library defaults.
* **Dimension:** The official pages consulted here do not state a dimension in prose; treat `output_dim` as `NOT_ESTABLISHED` until the acquired config and one media-free smoke observe and record it. Do not infer it from the family name.
* **Determinism:** Use `model.eval()` and `torch.inference_mode()`, fixed batch/order, one CPU thread (and fixed BLAS settings), explicit dtype/device, and explicit post-model float64 conversion. PyTorch warns that exact reproducibility is not guaranteed across releases, platforms, or CPU versus GPU; GPU use therefore creates a distinct frozen space/configuration.
* **License/use risk:** The model page did not expose a clear weights license in the consulted evidence. Its card says the model is a research output, deployment is out of scope, and the model should be limited to English. This is a material governance risk for a diagnostic internal experiment; classify weights/use terms conservatively until the upstream OpenAI repository and exact checkpoint license evidence are preserved.
* **Reproducibility verdict:** technically simple and likely CPU-capable, but license/use wording and exact preprocessing/config evidence remain unresolved. `LICENSE_CONDITIONAL` or `LICENSE_UNCLEAR` pending primary license inspection, not clear-for-use from the model card alone.

### Google SigLIP base/patch16/224 — `google/siglip-base-patch16-224`

* **Shared space/API:** The official card describes SigLIP as a CLIP-family multimodal image/text model for image-text retrieval and documents `AutoModel` plus `get_image_features`; Transformers’ SigLIP documentation separately documents `get_text_features` and `get_image_features`.
* **Preprocessing/tokenizer:** The model card explicitly states 224×224 image resolution, RGB normalization mean `(0.5, 0.5, 0.5)` and standard deviation `(0.5, 0.5, 0.5)`, and text tokenization/padding to 64 tokens. The official Transformers example explicitly says `padding="max_length"` is important because that is how the model was trained. These facts make a deterministic preprocessing manifest easier to write than for candidates whose card omits details. Still freeze the exact `SiglipProcessor` files, tokenizer version, truncation/padding arguments, and image processor call.
* **Dimension/weights:** The model page reports `0.2B` parameters and F32 tensors, but the consulted official prose does not state the projected embedding dimension or exact serialized weight byte size. Both are `NOT_ESTABLISHED` until config/files are acquired and hashed.
* **Determinism:** The same PyTorch controls apply. SigLIP’s padding behavior is a particularly important identity field: omitting `padding="max_length"` or allowing batch-dependent padding would silently change text vectors. Use explicit single-query or fixed-batch padding and record tokenizer inputs/IDs in the smoke ledger.
* **Offline/network:** Transformers/Hugging Face Hub officially document `HF_HUB_OFFLINE=1` and `local_files_only=True`; with a complete local snapshot, missing files fail locally rather than fetching. This is a workable no-egress mechanism but must be combined with the sandbox network sentinel, because the setting alone is not proof that every native dependency is network-free.
* **Reproducibility verdict:** best documented preprocessing of this comparison and clean local API. Exact license scope is shown as Apache-2.0 on the model page, but code/runtime and upstream training-data terms still need separate acquisition evidence; classify weights as provisionally `LICENSE_CLEAR_FOR_GATE0` only after preserving the exact license file and processor/runtime notices.

### LAION OpenCLIP ViT-B/32 — `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`

* **Shared space/API:** The official model page identifies OpenCLIP and gives `create_model_and_transforms` plus `get_tokenizer`; the OpenCLIP README demonstrates `encode_image` and `encode_text` followed by normalization and cosine-like dot product.
* **Preprocessing/tokenizer:** `create_model_and_transforms` returns preprocessing, and the README warns that pretrained checkpoints can require the `-quickgelu` model definition. The README also states that models using Transformers tokenizers require the `transformers` package. Therefore the model name, checkpoint tag/revision, tokenizer implementation, transform config, and QuickGELU/native GELU selection must all be bound in `space_id`; a generic “OpenCLIP ViT-B/32” label is insufficient.
* **Local loading:** OpenCLIP officially documents passing a local checkpoint path to avoid the model loader’s remote source. This is compatible with a no-egress sandbox only after every checkpoint/config/tokenizer asset is already present and all library auto-download paths are disabled or intercepted.
* **Dimension:** The consulted official pages do not state projected dimension in prose; treat as `NOT_ESTABLISHED` until config and smoke observation. Weight/checkpoint digest is mandatory because the LAION tag names a training recipe, not a content digest.
* **Determinism:** More identity knobs than the Transformers candidates (model schema, pretrained tag/path, `quickgelu`, tokenizer selection, transform config, precision). OpenCLIP documents `model.eval()` because train mode can leave BatchNorm/stochastic-depth active. Pin `fp32` for the first smoke; OpenCLIP supports fp16/bf16 options, but changing precision/device is a distinct representation identity and can alter values/ranking.
* **License/use risk:** The model page displays MIT, but that page’s exact coverage of weights, tokenizer, runtime, and LAION training-data restrictions must be retained separately. Treat the aggregate candidate as `LICENSE_CONDITIONAL` until those boundaries are documented; do not summarize the entire stack as “MIT”.
* **Reproducibility verdict:** viable fallback with strong local-checkpoint ergonomics, but higher implementation and identity complexity than a pinned Transformers snapshot.

## Cross-candidate Gate-0 implications

1. **Float64 seam:** None of these models needs to emit float64. Model output may be F32 (the SigLIP card explicitly reports F32 tensors) and can be converted only after checking finite, positive dimension. The seam should record source dtype, device, cast operation, endianness/row-major encoding, vector length, and digest. Cast does not make CPU and GPU model executions semantically identical; those are separate frozen runtime/device/precision identities.
2. **Frame/window normalization:** Preserve model-projected vectors as the frame representation, then cast to float64, reject non-finite/zero vectors, L2-normalize each frame, mean the declared target slots, L2-normalize the pooled window, and score with exact local cosine. Do not use a model’s probability/logit head or SigLIP sigmoid probabilities as the embedding.
3. **Text input:** Gate-0 requires unchanged natural-language queries. No class prompts, generated captions, or task-specific templates should be introduced. For SigLIP specifically, freeze `padding="max_length"`; for CLIP/OpenCLIP freeze tokenizer vocabulary/merges, BOS/EOS/pad IDs, truncation and max length. Store processor/tokenizer identity and digest.
4. **Offline boundary:** `HF_HUB_OFFLINE=1` and `local_files_only=True` are useful defense-in-depth controls, not substitutes for `/usr/bin/bwrap --unshare-net`, child-network sentinel, and a preflight proving all files are local. OpenCLIP local checkpoint loading must similarly be tested for hidden config/tokenizer resolution.
5. **Precision/device:** PyTorch’s reproducibility documentation explicitly cautions that bitwise matching is not guaranteed between releases, platforms, or CPU and GPU. The initial reproducibility smoke should therefore be CPU fp32, fixed thread counts, `model.eval()`, inference mode, and deterministic algorithms where supported. An accelerator result is a new `space_id`/configuration unless equality is empirically demonstrated and policy permits treating it as equivalent.
6. **Deterministic preprocessing:** Image decode/color conversion and resize interpolation are outside model cards’ complete guarantees. Record library versions, decoded RGB byte digest (for synthetic smoke), image dimensions, resize/crop parameters, interpolation enum, channel order/range, and processor config digest. The contract’s fixed 2 FPS sampling remains independent of model choice.

## Host pairing observations (reproducibility only)

* CPU-only Linux x86_64 is the least ambiguous first-smoke class for all three because it avoids CPU/GPU numerical divergence; runtime speed and the ≤4-hour index budget remain `NOT_ESTABLISHED`.
* Linux arm64 compatibility is not established by the model pages. Transformers documents Python 3.10+ and PyTorch 2.5+ in its current installation page and provides a CPU installation path, but it does not certify this exact repository’s Python `3.11.9`, wheel set, or arm64 host. OpenCLIP’s README does not establish arm64 support. Record arm64 as `NOT_ESTABLISHED` until official wheel/runtime evidence is preserved.
* No candidate has a documented Gate-0 RAM or storage minimum in the consulted primary pages. Do not assign numeric host sizes; classify future sizing as an evidence-based estimate after local asset metadata and smoke.

## Source ledger

| URL | Access date | Type | Assertions used |
|---|---|---|---|
| https://huggingface.co/docs/transformers/model_doc/clip | 2026-09-13 | official Transformers docs | CLIPProcessor composition; image/text feature methods; tensor inputs and model API |
| https://huggingface.co/docs/transformers/model_doc/siglip | 2026-09-13 | official Transformers docs | SigLIP feature methods; fixed-padding warning; processor API |
| https://huggingface.co/openai/clip-vit-base-patch32 | 2026-09-13 | official model card mirror | CLIP architecture, research/out-of-scope wording, English limitation, intended use |
| https://huggingface.co/google/siglip-base-patch16-224 | 2026-09-13 | official model repository/card | shared image/text purpose, Apache-2.0 label, 224/RGB normalization/64-token preprocessing, 0.2B/F32 metadata |
| https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K | 2026-09-13 | official model repository/card | OpenCLIP API, MIT label, checkpoint identity |
| https://github.com/mlfoundations/open_clip | 2026-09-13 | official project repository | local checkpoint loading, encode_image/text, eval requirement, QuickGELU caveat, tokenizer/runtime dependency |
| https://huggingface.co/docs/huggingface_hub/main/package_reference/file_download | 2026-09-13 | official Hub docs | `local_files_only=True` semantics |
| https://huggingface.co/docs/huggingface_hub/main/package_reference/utilities | 2026-09-13 | official Hub docs | `HF_HUB_OFFLINE=1`, local-only failure behavior |
| https://huggingface.co/docs/transformers/main/installation | 2026-09-13 | official Transformers docs | currently documented Python 3.10+ / PyTorch 2.5+ compatibility and CPU install path; not exact 3.11.9 certification |
| https://docs.pytorch.org/docs/stable/notes/randomness.html | 2026-09-13 | official PyTorch docs | CPU/GPU and release reproducibility caveats, deterministic algorithm controls, precision/backend caveats |

## Lane disposition

`REVIEW_ONLY`; no repository product/runtime files changed. This memo does not recommend acquisition, host provisioning, package installation, or inference. Candidate selection still requires exact license-boundary review, revision/config/weight digest evidence, and a separately authorized media-free smoke.
