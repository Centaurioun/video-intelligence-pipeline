# OpenCLIP / EVA-CLIP lane memo

run_id=run-20260913-gate0-model-host-research
lane_id=openclip_eva
task=Official-source research for OpenCLIP/EVA-CLIP local image-text embedding candidates
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/vip-openclip_eva
worktree_path=/Users/yusuf/Repos/vip-openclip_eva
branch=agent/run-20260913-gate0-model-host-research/openclip_eva
base_sha=283b003daf6c2e27931d4f957791f104026fa105
head_sha=283b003daf6c2e27931d4f957791f104026fa105
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate0-model-host-research/lanes/openclip_eva.md

## Scope and safety

Research-only lane. No model/weights download, package installation, host provisioning, inference, archive/media access, or provider/API use was performed.

## Findings

### Candidate 1: OpenCLIP `ViT-B-32` + `laion2b_s34b_b79k`

Concrete identity for later acquisition: OpenCLIP model definition `ViT-B-32`, pretrained tag `laion2b_s34b_b79k`, with the OpenCLIP source and checkpoint revision to be frozen at acquisition. The official OpenCLIP README documents local checkpoint paths and `create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k')`; its source also exposes `model.encode_image` and `model.encode_text`, followed by L2 normalization. OpenCLIP's model profile reports 224px input, 512-dimensional shared projection, and 151.28M parameters (87.85M image tower, 63.43M text tower). The official pretrained table describes this as a LAION-2B ViT-B/32 model and reports 66.6% ImageNet top-1 for the second B/32 iteration.

Protocol fit is strong: genuine image/text encoders, natural-language tokenizer, fixed output dimension, local feature extraction, explicit preprocessing returned by the library, and direct local checkpoint-path loading. Converting model output to finite float64 row-major vectors at the Gate-0 seam is technically straightforward; native output dtype is not itself a protocol requirement. The README's example uses autocast on CUDA, but OpenCLIP's model API also accepts ordinary CPU tensors; CPU performance and exact determinism under the frozen host remain empirical (`NOT_ESTABLISHED`).

Offline suitability is possible but must be enforced by acquisition/runtime configuration: the README says `pretrained` accepts a local path, while the Hugging Face convenience route can fetch. Later code must use a local path, pre-populated cache, `local_files_only`/equivalent where applicable, and a no-network sandbox. OpenCLIP's current `pyproject.toml` declares Python `>=3.9`, Python 3.11 classifier, MIT code license, and dependencies `torch>=2.6`, `torchvision`, `regex`, `ftfy`, `tqdm`, `huggingface-hub`, `safetensors`, and `timm>=1.0.29`; this is direct evidence that Python 3.11 is supported by the package metadata. It does not establish a particular PyTorch 3.11.9 Linux wheel or arm64 build. Linux x86_64, CPU viability, exact RAM, and arm64 compatibility are `NOT_ESTABLISHED` by the cited OpenCLIP sources. Current package metadata establishes no mandatory remote API and does not require custom/remote model code for this standard model, but dependency behavior and telemetry under the frozen sandbox remain to be checked.

License classification: `LICENSE_CONDITIONAL`. OpenCLIP code is MIT, and the OpenCLIP pretrained table says LAION models are available, but the cited official material does not provide a single explicit weights license for this exact LAION-2B checkpoint nor resolve training-data restrictions. Do not summarize the complete artifact as simply MIT. Attribution should preserve OpenCLIP/LAION citation and MIT notices; exact checkpoint card/license and any dataset restrictions must be captured at acquisition.

### Candidate 2: EVA02 `EVA02_CLIP_B_psz16_s8B` (OpenCLIP `EVA02-B-16`)

Concrete checkpoint: `EVA02_CLIP_B_psz16_s8B.pt`, official HF repository `QuanSun/EVA-CLIP`, with the repository revision to be frozen later (the public main history identifies commit `119b2e667414a547bb29c918989920f35e6b7557` as a known snapshot). The official EVA-CLIP model card reports 149M parameters and a 300MB checkpoint; OpenCLIP's model profile reports `EVA02-B-16`, 224px input, 512-dimensional output, and 149.69M parameters. The EVA code example calls `encode_image` and `encode_text`, then L2-normalizes both, confirming shared-space retrieval behavior. The model card specifies the image/text initialization and Merged-2B training data; citation is EVA-CLIP (Sun et al., 2023).

Protocol fit is strong at the representation level and the B model is a practical diagnostic size. The official EVA usage accepts an explicit local checkpoint path, and the public HF repository labels the repository MIT. However, the official EVA setup is materially stale/complex: it creates Python 3.8 and pins PyTorch 1.12.1+cu116, torchvision 0.13.1/0.13.0, timm 0.5.4, DeepSpeed 0.6.5, plus Apex and xFormers. This is not evidence of incompatibility with Python 3.11.9, but it means Python 3.11.9 support for the exact EVA runtime is `NOT_ESTABLISHED`; custom package adaptation or a compatible OpenCLIP loader would require later validation. The official example defaults to CUDA when available but also selects CPU when CUDA is unavailable; CPU protocol validity is plausible but CPU performance and deterministic behavior are `NOT_ESTABLISHED`.

Image preprocessing is returned by `create_model_and_transforms`; exact transform contents should be frozen from the chosen revision at acquisition. Tokenizer identity and exact processor files likewise must be preserved. The public checkpoint is a PyTorch pickle `.pt` artifact (HF safety scan reports pickle imports), increasing supply-chain/reproducibility review burden versus a safetensors-only artifact. Exact weights digest, RAM requirement, Linux x86_64/arm64 support, and hidden network behavior are `NOT_ESTABLISHED` by primary evidence. No mandatory remote API is documented. License classification: `LICENSE_CLEAR_FOR_GATE0` for the published code/repository and HF model repository as currently labeled MIT, subject to preserving the exact license files and checking any third-party/base tokenizer notices; the model card's public license label is the strongest available weights evidence, but acquisition must archive the exact license text and revision.

### Candidate 3: OpenAI CLIP `ViT-B/32`

Concrete identity: OpenAI CLIP repository revision to be frozen at acquisition, model key `ViT-B/32`, official SHA-256-addressed URL ending `40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af/ViT-B-32.pt`. Official code documents `encode_image`/`encode_text`, CPU fallback, local-path loading, SHA-256 verification, 224px resize/center-crop/RGB conversion, and normalization with the published mean/std. The tokenizer has fixed context length 77. OpenAI's model card confirms paired image and text encoders trained for image/text similarity. OpenCLIP's profile gives the equivalent ViT-B/32 architecture as 512-dimensional, 151.28M parameters.

This is the lowest-complexity baseline and the strongest offline/reproducibility story once the URL artifact is acquired and supplied as a local path: the code verifies the embedded SHA-256 and can load a path, and CPU handling explicitly converts to float. But the default `clip.load('ViT-B/32')` performs network/cache download; Gate 0 must never call that path. Use a local checkpoint path only. OpenAI code's requirements are unpinned (`torch`, `torchvision`, `ftfy`, `packaging`, `regex`, `tqdm`), and official metadata only recommends PyTorch >=1.7.1; exact Python 3.11.9, Linux x86_64/arm64, and deterministic runtime compatibility are `NOT_ESTABLISHED`. License classification: `LICENSE_CONDITIONAL`: repository code is MIT, but the cited model card does not state a separate weights license or commercial-use grant. Preserve the code MIT notice and obtain exact checkpoint terms before selection.

## Comparison and tier recommendation

| Candidate | Protocol | License | Python 3.11.9 | Offline/no-egress | CPU | Main risk |
|---|---|---|---|---|---|---|
| OpenCLIP ViT-B/32 + LAION-2B tag | strong | LICENSE_CONDITIONAL | package metadata supports 3.11; exact stack NOT_ESTABLISHED | local-path capable; freeze cache/network | plausible, unproven timing | exact weights terms and revision/digest |
| EVA02 B/16 | strong | LICENSE_CLEAR_FOR_GATE0 (MIT labels; preserve exact files) | NOT_ESTABLISHED; official recipe is Python 3.8/PyTorch 1.12.1 | local-path capable | plausible, unproven timing | stale custom stack, pickle checkpoint |
| OpenAI ViT-B/32 | strong | LICENSE_CONDITIONAL | NOT_ESTABLISHED | local-path + SHA-256; default loader downloads | explicit CPU path | unpinned stack and unspecified weights terms |

For the parent package, EVA02-B/16 is the strongest *model artifact* candidate on the cited evidence because it is small (300MB), 512-dimensional, explicitly MIT-labeled at the model repository, and has a direct local-checkpoint API. OpenCLIP ViT-B/32 is the strongest *runtime-maintainability* candidate because current package metadata explicitly supports Python 3.11 and has a clean MIT implementation, but its exact LAION checkpoint licensing and local runtime behavior need evidence at acquisition. OpenAI ViT-B/32 is the simplest fallback, not a clear winner because its model weights terms are not explicit and default loading is networked.

Accordingly, this lane does **not** justify a sole preferred model under the strict recommendation rule. Verdict: `MODEL_SELECTION_REQUIRES_FURTHER_EVIDENCE`. At most, place OpenCLIP ViT-B/32 and EVA02-B/16 in Tier A pending exact checkpoint-license and Python-3.11 runtime evidence; place OpenAI ViT-B/32 in Tier B as a low-complexity fallback.

## Host/model envelope (no provisioning)

* CPU-only Linux x86_64: protocol-valid in principle for all three because official APIs expose CPU/device fallback or ordinary PyTorch device selection, but indexing duration, peak RAM, and exact deterministic outputs are `NOT_ESTABLISHED`. EVA's official recipe's CUDA-specific pins make it higher implementation risk.
* CPU-only Linux arm64: `NOT_ESTABLISHED` for all three from the cited primary sources. Do not claim support based on generic PyTorch availability.
* Local accelerator: likely beneficial for all, but no candidate is proven to *require* an accelerator for protocol validity. EVA's published training/evaluation context is GPU-heavy, not a runtime minimum. Exact driver/CUDA/ROCm compatibility is `NOT_ESTABLISHED`.
* RAM/storage: only sourced checkpoint sizes are EVA B 300MB and EVA L 856MB; OpenAI/OpenCLIP exact checkpoint sizes were not established here. Runtime RAM is not a sourced requirement. Do not assign arbitrary host capacities; preserve these as `NOT_ESTABLISHED` or later evidence-based estimates.

All candidates can emit lower-precision tensors during inference; the Gate-0 seam may convert finite outputs to float64 row-major before normalization/scoring. This conversion does not make the model natively float64 and must be recorded separately from model identity.

## Rejected / defer triggers

* EVA02-L/EVA01-g/EVA02-E: genuine candidates but deferred for Gate 0 due to 856MB–9.4GB+ checkpoints and substantially larger parameter counts (official EVA card); reconsider if B/16 fails semantic retrieval or CPU timing.
* MetaCLIP and NLLB-CLIP OpenCLIP families: not advanced in this lane because OpenCLIP's official table explicitly marks them CC-BY-NC; reconsider only if non-commercial research use is explicitly accepted and exact checkpoint terms are preserved.
* CLIPA: OpenCLIP documents Apache-2.0, but no concrete small checkpoint/runtime evidence was collected in this lane; reconsider after exact model-card and Python 3.11 evidence.

## Required later evidence before acquisition/selection

1. Capture exact checkpoint revision, file SHA-256/weights digest, config, processor/preprocessor, tokenizer files, code revision, and complete license/notice files.
2. Confirm exact artifact license versus code license, including commercial/internal-research terms, attribution, redistribution, dataset restrictions, and acceptable-use clauses.
3. Resolve Python 3.11.9-compatible framework wheels and Linux x86_64 runtime for the chosen candidate; arm64 remains optional and unestablished.
4. Freeze local-only loading and prove no implicit download/telemetry under the Gate-0 sandbox in the separately authorized smoke; this lane did not run it.

## Source ledger (accessed 2026-09-13)

| URL | source type | assertions supported |
|---|---|---|
| https://github.com/mlfoundations/open_clip/blob/main/README.md | official project README | local checkpoint loading; encode_image/encode_text; normalization; dependency notes; preprocessing/runtime caveats |
| https://raw.githubusercontent.com/mlfoundations/open_clip/main/pyproject.toml | official package metadata | MIT code license; Python >=3.9 and Python 3.11 classifier; torch/timm/runtime dependencies |
| https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md | official model table | LAION-2B B/32 identity/performance; EVA-CLIP MIT statement; CLIPA/MetaCLIP license comparison |
| https://raw.githubusercontent.com/mlfoundations/open_clip/main/docs/model_profile.csv | official model profile | dimensions, input sizes, parameter counts for ViT-B-32 and EVA02-B-16 |
| https://github.com/baaivision/EVA/blob/master/EVA-CLIP/README.md | official project/model card | EVA checkpoints, dimensions/parameter counts/file sizes, usage, Python 3.8/PyTorch 1.12.1/timm 0.5.4 recipe, citation |
| https://github.com/baaivision/EVA | official project repository | repository MIT license and EVA-CLIP project scope |
| https://huggingface.co/QuanSun/EVA-CLIP/tree/119b2e667414a547bb29c918989920f35e6b7557 | publisher model repository at immutable revision | checkpoint file identities/sizes, repository MIT label, pickle-artifact warning |
| https://github.com/openai/CLIP/blob/main/model-card.md | official model card | OpenAI CLIP paired encoders, released variants, intended research use |
| https://raw.githubusercontent.com/openai/CLIP/main/clip/clip.py | official implementation | SHA-256-addressed model URL; local path loading; CPU fallback; exact image preprocessing; tokenizer context 77; default cache/network behavior |
| https://github.com/openai/CLIP/blob/main/LICENSE | official code license | OpenAI CLIP MIT code terms |
| https://raw.githubusercontent.com/openai/CLIP/main/requirements.txt | official dependency file | unpinned runtime dependency list |

## Checks and disposition

No code/runtime checks were run because this is public-web research only. The memo itself is the only changed path. All unsupported claims above are explicitly marked `NOT_ESTABLISHED`; no inference, model acquisition, package installation, or host work occurred.
