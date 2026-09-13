
# Lane memo: OpenAI CLIP / OpenCLIP candidates

Run: `run-20260913-gate0-model-host-research`  
Lane: `clip_siglip`  
Base SHA: `283b003daf6c2e27931d4f957791f104026fa105`  
Mode: REVIEW_ONLY; public web only; access date: 2026-09-13 (UTC/Türkiye date)

## Bottom line

The strongest low-risk candidate in this lane is the original OpenAI CLIP
`ViT-B/32` checkpoint, identified by the official repository URL and SHA-256
path component. It has an explicitly shared image/text contrastive space,
fixed 512-dimensional output, deterministic published preprocessing/tokenizer,
CPU selection, and a small MIT-licensed codebase. The official loader is
network-capable by default and has no `local_files_only` switch; therefore a
later acquisition step must place the checkpoint at a local path and invoke
the local-path branch, with network disabled by the Gate-0 sandbox. The model
card's research-only/out-of-scope deployment language should be retained as a
project-use caveat. This is a recommendation for later acquisition, not an
authorization to acquire or run it.

OpenCLIP `ViT-B-32` is technically attractive and its package declares Python
3.11, but a concrete pretrained checkpoint has a separate weights/data license
that is not established by the repository's MIT code license. Treat the
generic OpenCLIP package as `LICENSE_CONDITIONAL` until the exact checkpoint
card and weight license are captured. Current `main` also has a moving,
post-refactor stack and a `torch>=2.6` dependency, increasing freeze effort;
pin a release/tag and exact checkpoint if pursued.

## Candidate evidence

### OpenAI CLIP `ViT-B/32` (preferred Tier-A candidate)

- Publisher/maintainer: OpenAI, official `openai/CLIP`; model date January
  2021. The model card states image and masked-transformer text encoders are
  trained to maximize image/text similarity via contrastive loss, and lists
  ViT-B/32 among released versions.
- Exact revision/checkpoint identity: official loader maps `ViT-B/32` to
  `https://openaipublic.azureedge.net/clip/models/40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af/ViT-B-32.pt`.
  The loader verifies SHA-256 against that path component; preserve the URL,
  filename, and digest at acquisition. No download was performed here.
- Shared space/dimension: model code has one `embed_dim` passed to both the
  visual projection and text projection; official profile/architecture facts
  and the ViT-B/32 configuration identify the standard output as 512. The
  official API exposes `encode_image` and `encode_text`; its forward path
  normalizes each and computes cosine similarity.
- Image preprocessing: official `_transform` does resize to model resolution,
  bicubic interpolation, center crop, RGB conversion, tensor conversion, and
  mean/std normalization `(0.48145466, 0.4578275, 0.40821073)` /
  `(0.26862954, 0.26130258, 0.27577711)`. Text uses the bundled BPE
  `SimpleTokenizer`, context length 77; overlong input errors unless explicit
  truncation is requested. This is sufficiently deterministic to freeze as
  processor identity.
- Protocol fit: finite fixed-dimensional image/text outputs can be converted
  to the Gate-0 float64 row-major representation; native outputs are not
  float64 (the loader uses model dtype and explicitly calls `.float()` on CPU),
  but this conversion does not change semantic model identity. Gate-0 can then
  perform its required L2 normalization, mean pooling, second L2 normalization,
  exact local cosine, and tie policy.
- Runtime: official requirements are `torch`, `torchvision`, `ftfy`,
  `packaging`, `regex`, and `tqdm`; README says PyTorch 1.7.1 or later,
  explicitly documents `cpuonly`, and selects CPU when CUDA is unavailable.
  This is strong evidence of CPU/Linux feasibility, but exact Python 3.11.9,
  x86_64 and arm64 wheel compatibility is `NOT_ESTABLISHED` from these
  sources and must be checked during later installation planning.
- Offline behavior: `clip.load` downloads when given a model name, with a
  default `~/.cache/clip`; it accepts a local checkpoint path. The loader has
  SHA-256 verification but no `local_files_only` flag. Therefore protocol-valid
  offline use requires acquisition outside the run, local-path invocation,
  predeclared cache/mount policy, and the existing child-network sentinel.
  No telemetry behavior is documented in the cited official sources;
  `NOT_ESTABLISHED`.
- License: repository code is MIT (copyright OpenAI 2021; attribution/notice
  must be retained). The cited official repository does not provide a
  separate, explicit weights license in the sources reviewed; classify the
  weights status as `NOT_ESTABLISHED`, hence overall `LICENSE_CONDITIONAL`,
  pending exact checkpoint terms. The model card says research output and
  describes any deployed use as out of scope; it also says the training data
  will not be released and is not intended as the basis for commercial or
  deployed models. These are material project-risk constraints even though
  they are not a conventional SPDX weights license.
- Footprint: 512-dimensional output and ViT-B/32 architecture are established;
  exact parameter count, checkpoint byte size, peak RAM, and cache footprint
  are `NOT_ESTABLISHED` in reviewed primary sources. Do not invent host RAM.
- Reproducibility caveat: official code supports optional JIT loading; use
  non-JIT local state-dict/model construction where possible because the code
  path otherwise accepts TorchScript archives. Freeze PyTorch/torchvision,
  CPU device, thread settings, model digest, tokenizer source, and transform
  constants later. Device/precision bitwise determinism across CPUs is
  `NOT_ESTABLISHED` and requires smoke testing.

### OpenCLIP `ViT-B-32` with an exact checkpoint (Tier-B)

- OpenCLIP is an open implementation of CLIP and exposes `encode_image`,
  `encode_text`, tokenizer, transforms, and local checkpoint paths. Its model
  profile gives `ViT-B-32`: 224px image input, 512-dimensional embedding,
  151.28M parameters (87.85M image / 63.43M text), and 5.96 text / 8.82 image
  GFLOPs. These are model-profile estimates, not measured Gate-0 resources.
- The repository's current `pyproject.toml` declares MIT code, Python
  `>=3.9`, classifiers for 3.9–3.12 (including 3.11), and dependencies
  `torch>=2.6`, torchvision, regex, ftfy, tqdm, huggingface-hub, safetensors,
  and timm. This establishes declared Python 3.11 support, but not a specific
  PyTorch 3.11.9 Linux wheel matrix. x86_64 is plausible; arm64 and CPU
  performance are `NOT_ESTABLISHED` by official package metadata reviewed.
- README documents `pretrained` as either a model key or local path, and
  recommends pinning the `v3` branch/latest 3.x release for release-stable
  training API because `main` is a moving post-refactor stack. For Gate-0,
  pinning an immutable release/tag and exact checkpoint is mandatory.
- Preprocessing varies by checkpoint: the official pretrained documentation
  explicitly notes some LAION ViT-L weights use `[0.5,0.5,0.5]` mean/std rather
  than OpenAI normalization. Thus processor identity must be captured from
  the exact model card/config, not inferred from family name.
- Licensing: OpenCLIP code MIT, but the repository's pretrained table assigns
  different licenses to families (e.g., MetaCLIP CC-BY-NC, NLLB-CLIP CC-BY-NC,
  CLIPA Apache-2.0, SigLIP Apache-2, EVA-CLIP MIT) and points to checkpoint
  specific terms. A generic `ViT-B-32`/LAION checkpoint's exact weights,
  dataset, tokenizer, and acceptable-use terms are `NOT_ESTABLISHED` here;
  classify candidate `LICENSE_CONDITIONAL`, not “MIT”.
- Hidden-network risk is higher than OpenAI local loading because current
  OpenCLIP integrates Hugging Face Hub and the README describes hosted model
  loading. Local path loading is documented, but exact offline/cache controls,
  telemetry, and all transitive network behavior are `NOT_ESTABLISHED`.

## Tiering and host envelope

Tier A: OpenAI CLIP ViT-B/32 (preferred; closest to a low-complexity,
scientifically defensible diagnostic baseline, subject to weights-license
clarification). A CPU-only Linux x86_64 host is protocol-valid in principle
because the official README documents `cpuonly`; performance and the project's
time bound are unproven. Linux arm64 CPU is `NOT_ESTABLISHED`; do not claim it
without a verified wheel/runtime matrix. A local accelerator is optional, not
protocol-required.

Tier B: OpenCLIP ViT-B-32 with a checkpoint whose exact weight license,
revision, processor config, and local-cache behavior are captured. CPU is
architecturally plausible but performance is unproven; accelerator is optional
for protocol validity. Larger OpenCLIP variants (ViT-L/H/g) are not preferred
for Gate 0 due to materially higher documented parameter/GFLOP footprint.

No candidate in this lane can be certified against the literal `/usr/bin/bwrap`,
`/usr/bin/python3.11` exactly 3.11.9, mount policy, decoder PATH, or current
repository bindings from public model sources; those host-specific facts remain
`NOT_ESTABLISHED` and must be verified later without weakening the boundary.

## Rejected / not shortlisted

- OpenCLIP MetaCLIP/NLLB-CLIP: technically possible shared-space families but
  current official table states CC-BY-NC; reject for a default candidate unless
  the project's intended internal/research use and exact checkpoint terms are
  explicitly cleared. Reconsider only with exact card/license evidence.
- OpenCLIP large variants (ViT-L/14, ViT-H/14, ViT-g/14): reject for the
  diagnostic baseline because documented profiles show 427.6M–986.1M parameters
  and substantially higher GFLOPs; reconsider only if ViT-B/32 fails the smoke
  quality/coverage question and resources are authorized.
- SigLIP/OpenCLIP SigLIP families: not rejected as scientifically valid
  image-text embedding models, but outside this lane's strongest evidence
  because exact checkpoint license/processor/runtime and Gate-0 seam details
  were not fully established. Reconsider with a checkpoint-specific primary
  card and license ledger.

## Decision and unresolved facts

This lane supports a provisional recommendation of OpenAI CLIP `ViT-B/32`,
conditional on preserving exact weights terms and later verifying the runtime
envelope. It does not justify acquisition or execution. CPU-only remains a
viable first smoke *configuration in principle*, not a verified throughput or
four-hour indexing result.

Still `NOT_ESTABLISHED`: explicit weights license and redistribution terms;
exact checkpoint bytes/size and peak RAM; Python 3.11.9-compatible pinned
PyTorch/torchvision wheels; Linux x86_64/arm64 wheel evidence; exact bwrap host
bindings; telemetry/network behavior; bitwise determinism/thread behavior;
Gate-0 indexing throughput; and whether the model's research-only/out-of-scope
language is acceptable for the intended diagnostic use.

## Source ledger (all accessed 2026-09-13)

1. OpenAI CLIP repository README, official project/code/runtime/API/CPU/local
   checkpoint claims: https://github.com/openai/CLIP
2. OpenAI official loader `clip.py`, checkpoint URLs/SHA-256, preprocessing,
   tokenizer, CPU float conversion and download behavior:
   https://raw.githubusercontent.com/openai/CLIP/main/clip/clip.py
3. OpenAI official model implementation, shared `embed_dim`, image/text
   encoders, normalization/cosine path:
   https://raw.githubusercontent.com/openai/CLIP/main/clip/model.py
4. OpenAI official MIT code license:
   https://raw.githubusercontent.com/openai/CLIP/main/LICENSE
5. OpenAI official model card, model versions, research intent, deployment and
   data-use caveats: https://github.com/openai/CLIP/blob/main/model-card.md
6. OpenAI official requirements/setup (runtime dependency claims):
   https://raw.githubusercontent.com/openai/CLIP/main/requirements.txt and
   https://raw.githubusercontent.com/openai/CLIP/main/setup.py
7. OpenCLIP official README, local checkpoint loading, API, release-stability
   warning, offline-relevant integration and model families:
   https://raw.githubusercontent.com/mlfoundations/open_clip/main/README.md
8. OpenCLIP official `pyproject.toml`, MIT code license declaration and Python
   3.9–3.12 classifiers/dependencies:
   https://github.com/mlfoundations/open_clip/blob/main/pyproject.toml
9. OpenCLIP official model profile (dimensions/params/GFLOPs):
   https://raw.githubusercontent.com/mlfoundations/open_clip/main/docs/model_profile.csv
10. OpenCLIP official pretrained documentation (family-specific license and
    preprocessing caveats):
    https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md

No model, weights, package, runtime, host, inference, protected media, or
networked model service was accessed by this lane.
