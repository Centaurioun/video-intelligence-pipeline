# Gate-0 host/runtime envelope research — host_envelopes lane

## Preflight

```text
repository_root=/Users/yusuf/Repos/vip-host_envelopes
worktree_path=/Users/yusuf/Repos/vip-host_envelopes
branch=agent/run-20260913-gate0-model-host-research/host_envelopes
base_sha=283b003daf6c2e27931d4f957791f104026fa105
head_sha=283b003daf6c2e27931d4f957791f104026fa105
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate0-model-host-research/lanes/host_envelopes.md
```

## Scope and method

This lane reviewed public, primary documentation on 2026-09-13. It did not
install packages, download weights, execute inference, access protected media,
or provision a host. The host boundary remains the frozen Gate-0 boundary:
Linux, `/usr/bin/bwrap`, `/usr/bin/python3.11` exactly Python 3.11.9,
`--die-with-parent`, `--unshare-net`, `--clearenv`, frozen mounts/PATH, and
current repository bindings. “Compatible” below means publicly plausible for a
later locked local acquisition; it is not runtime validation.

## Primary runtime evidence

### PyTorch base runtime

* PyTorch's official Linux installation page says supported Linux distributions
  use glibc >= 2.28; its Python guidance says Python 3.10–3.14 is generally
  installed on supported Linux distributions and its pip selector offers CPU,
  CUDA, and ROCm builds. It explicitly describes CPU-only use as supported and
  GPU use as optional ([PyTorch Get Started](https://pytorch.org/get-started/locally/),
  accessed 2026-09-13). Therefore Python **3.11.9 is inside the documented
  major/minor support range**, but the exact patch version and the frozen
  `/usr/bin/python3.11` ABI still require acquisition-time verification.
* The official wheel index is direct evidence that CPython 3.11 Linux CPU
  wheels have existed for both `linux_x86_64`/manylinux and
  `linux_aarch64` (for example torch 2.10.0+cpu cp311 entries), and that
  Linux aarch64 CUDA variants are published for current releases
  ([official torch wheel index](https://download.pytorch.org/whl/torch/),
  accessed 2026-09-13). This establishes a plausible arm64 envelope for
  PyTorch-based candidates, not a guarantee that every transitive package has
  matching arm64 wheels.
* PyTorch's official release note calls Linux AArch64 binaries experimental in
  2.6 and states that later 2.9 enabled Linux aarch64 binary wheel builds
  across supported CUDA versions ([2.6 release note](https://pytorch.org/blog/pytorch2-6/);
  [2.9 release note](https://pytorch.org/blog/pytorch-2-9/), accessed
  2026-09-13). This is a support-risk signal for arm64: CPU wheel availability
  is established, while accelerator/extension parity must be checked for the
  exact locked stack.

### Hugging Face Transformers path (CLIP/SigLIP)

* The official Transformers installation documentation says the library is
  tested on Python 3.9+ and PyTorch 2.0+ for the versioned v4.50.0 page, and
  documents a CPU-only install path (`transformers[torch]`) plus GPU drivers as
  optional ([Transformers installation v4.50.0](https://huggingface.co/docs/transformers/v4.50.0/installation),
  accessed 2026-09-13). Thus a Python 3.11.9 CPU execution path is documented
  at the library level for both CLIP and SigLIP model implementations.
* The official Transformers SigLIP model documentation describes separate image
  and text encoders, `image_embeds` and `text_embeds`, and a fixed output
  dimension in the model output. It also documents processor use and the
  `padding="max_length"` requirement for text preprocessing
  ([SigLIP model docs](https://huggingface.co/docs/transformers/model_doc/siglip),
  accessed 2026-09-13). This is useful for reproducibility, but the example's
  `from_pretrained` defaults may fetch remotely; later Gate-0 acquisition must
  materialize all files and use local-only loading.
* Transformers' offline guidance documents local cache control and offline
  operation in its installation documentation, including `HF_HUB_OFFLINE=1`
  and local files usage in the associated docs (same documentation family;
  [Transformers installation v4.50.0](https://huggingface.co/docs/transformers/v4.50.0/installation)).
  The frozen sandbox's no-egress sentinel remains the stronger acceptance test;
  an environment variable is not proof that a specific processor or library
  will never attempt a lookup.

### OpenCLIP path

* The official OpenCLIP README documents local checkpoint loading by passing a
  filesystem path to `pretrained=`, alongside a model-name/pretrained-tag
  interface and explicit `device` support including CPU in the factory source
  ([OpenCLIP README](https://github.com/mlfoundations/open_clip/blob/main/README.md);
  [OpenCLIP factory](https://github.com/mlfoundations/open_clip/blob/main/src/open_clip/factory.py),
  accessed 2026-09-13). This is a good fit for no-egress operation if all
  config, tokenizer, transforms, and weights are pre-materialized; the README
  alone does not promise no implicit network activity when a tag or HF schema
  is used.
* OpenCLIP's README states that models using Transformers tokenizers need
  `transformers`, and models using timm image encoders need `timm`. This makes
  the dependency surface larger than the minimal OpenAI CLIP path and means
  arm64 support must be checked for the exact `timm`/tokenizer release rather
  than inferred from PyTorch alone.

## Candidate-family host envelope

The following records platform facts relevant to the serious small/base
families likely to be considered. It intentionally avoids claiming a measured
RAM threshold or throughput.

| Candidate family / illustrative immutable checkpoint | Framework path | Python 3.11.9 + Linux x86_64 | Linux arm64 | CPU protocol validity | Accelerator | Resource facts | Host conclusion |
|---|---|---|---|---|---|---|---|
| OpenAI CLIP ViT-B/32 (`openai/clip-vit-base-patch32`, or an exact local OpenAI checkpoint) | PyTorch; either official `openai/CLIP` or Transformers | **Documented plausible**: PyTorch Linux/Python range and official CLIP PyTorch implementation. Exact package pins NOT_ESTABLISHED. | **Framework plausible, full stack NOT_ESTABLISHED**: PyTorch cp311 aarch64 CPU wheels exist; official OpenAI CLIP does not state arm64 support and its transitive torchvision/runtime combination needs checking. | **Yes in principle**: image/text encoders and local CPU PyTorch path are documented; ≤4-hour indexing is NOT_ESTABLISHED. | CUDA/ROCm optional through PyTorch; no model-level accelerator requirement documented. | HF card shows 512 projection dimension, 224 image size, 32 patch, 12 vision layers; exact RAM/peak working-set and source checkpoint byte size are NOT_ESTABLISHED in the primary pages reviewed. | Minimum reasonable later smoke host: CPU Linux x86_64 with documented PyTorch CPU wheel. Arm64 is a fallback only after exact dependency closure is verified. |
| Google SigLIP base patch16/224 (`google/siglip-base-patch16-224`, pin later) | Transformers + PyTorch + processor/tokenizer | **Documented plausible**: Transformers tested Python 3.9+ / PyTorch 2.0+; PyTorch Linux CPU. Exact Transformers/PyTorch versions still to lock. | **Framework plausible, model-stack NOT_ESTABLISHED**: PyTorch cp311 aarch64 CPU wheels exist, but Transformers/tokens/image dependencies need exact arm64 wheel verification. | **Yes in principle**: official docs state separate image/text encoders and image/text embeddings; CPU support is offered by Transformers/PyTorch docs. Performance/≤4-hour indexing NOT_ESTABLISHED. | Optional CUDA/ROCm via PyTorch; docs show `device_map="auto"` as an option, not a requirement. | HF model card says 0.2B params, F32, 1.63 GB repository, 813 MB model safetensors, and 768 hidden size in config; peak RAM and storage headroom beyond files are NOT_ESTABLISHED. | CPU x86_64 is the safest first smoke envelope. Arm64 remains possible but higher dependency-risk. A modest local accelerator is an optional performance path, not protocol requirement. |
| LAION OpenCLIP ViT-B/32 (`laion/CLIP-ViT-B-32-laion2B-s34B-b79K`, immutable commit required) | OpenCLIP + PyTorch; likely timm/tokenizer/safetensors | **Documented plausible**: OpenCLIP exposes CPU/device and local-path loading; PyTorch Linux/Python range. Exact OpenCLIP/timm/tokenizer pins NOT_ESTABLISHED. | **Framework plausible but materially weaker**: PyTorch arm64 wheels are documented; OpenCLIP's multi-package (`timm`, optional Transformers tokenizer) arm64 closure NOT_ESTABLISHED. | **Yes in principle**: local path and image/text CLIP model are documented. CPU speed and indexing deadline NOT_ESTABLISHED. | Optional CUDA/ROCm through PyTorch; no mandatory accelerator in docs. | HF page shows 605 MB safetensors file and 2.42 GB repo; exact projection dimension, peak RAM, and total cache footprint for the selected revision must be read from immutable config/artifacts at acquisition. | CPU x86_64 is the preferred initial host if this family is selected. Arm64 should be treated as fallback pending all transitive wheels and deterministic transform verification. |

### Resource-envelope interpretation

* “Documented requirement”: PyTorch's supported Linux/glibc and Python range,
  official CPU install path, published wheel tags, model-card file sizes and
  parameter/config facts cited above.
* “Evidence-based estimate”: loading a 0.2B F32 SigLIP checkpoint or ~605 MB
  CLIP checkpoint will require materially more RAM than the raw weight file for
  Python/PyTorch process state, transformed batches, and temporary buffers. No
  primary source reviewed provides a Gate-0 peak-RAM number, so a numeric RAM
  minimum must **not** be assigned here.
* “NOT_ESTABLISHED”: exact Python 3.11.9 patch-level wheel compatibility for
  every dependency, `/usr/bin/bwrap` interaction, decoder availability in the
  sandbox PATH, peak RSS, throughput, ≤4-hour indexing, CPU thermal/runtime
  behavior, and arm64 closure for OpenCLIP/timm/tokenizer packages.

## Host pairing recommendation (research-only)

For any Tier-A candidate that survives license and representation review:

1. **Preferred first smoke host:** Linux x86_64 CPU, with Python 3.11.9 and a
   local, pre-frozen PyTorch/Transformers or OpenCLIP dependency closure. This
   is protocol-valid in principle for all three families and minimizes arm64
   wheel/extension uncertainty. It does not establish the Gate-0 four-hour
   indexing target.
2. **Fallback:** Linux arm64 CPU only after acquisition-time verification of
   every wheel and native dependency. PyTorch itself has CPython 3.11 arm64
   CPU wheels, but candidate-level support is not thereby proven.
3. **Accelerated host:** local NVIDIA CUDA or AMD ROCm is an optional
   performance configuration supported by PyTorch's official install matrix.
   It is not necessary to satisfy the semantic representation contract and
   should not be selected as the default before CPU smoke evidence exists.

CPU-only therefore remains a viable first-smoke configuration **as a protocol
and determinism choice**, subject to the later empirical smoke proving finite
vectors, stable preprocessing, no-egress behavior, and acceptable runtime.

## Host-specific open questions / required later evidence

* Exact Python 3.11.9-compatible versions and hashes for torch, torchvision
  (if used), Transformers or OpenCLIP, timm/tokenizers, safetensors, Pillow,
  and native libraries must be frozen later; no lock was produced here.
* The exact model revision, processor files, tokenizer files, and weight digest
  must be acquired and recorded before any runtime claim becomes verified.
* The sandbox must prove `PATH=/usr/bin:/bin` decoder resolution and child
  network sentinel behavior with the selected stack. Public docs do not verify
  `/usr/bin/bwrap` or repository bindings.
* Peak RSS, CPU throughput, and the ≤4-hour indexing criterion are
  **NOT_ESTABLISHED** for every family. A CPU candidate can be protocol-valid
  while still failing the operational time budget.
* PyTorch's published arm64 wheel does not establish arm64 support for all
  Python/native dependencies, nor does it establish accelerator-driver access
  inside the frozen sandbox.

## Verdict

All three small/base families are realistically compatible with the frozen
host boundary at the **public-documentation/plausibility** level. Linux
x86_64 CPU is the defensible common first-smoke host class. Linux arm64 CPU is
possible for the PyTorch core but remains a candidate-stack verification task.
No candidate should be acquired or executed on the strength of this memo alone.

## Source ledger

| URL | Access date | Source type | Assertions supported |
|---|---|---|---|
| https://pytorch.org/get-started/locally/ | 2026-09-13 | Official PyTorch install docs | Linux/glibc, Python 3.10–3.14 guidance, CPU/CUDA/ROCm paths |
| https://download.pytorch.org/whl/torch/ | 2026-09-13 | Official PyTorch wheel index | cp311 Linux x86_64 and aarch64 wheel existence; CPU/accelerator tags |
| https://pytorch.org/blog/pytorch2-6/ | 2026-09-13 | Official release note | Linux AArch64 binary status in 2.6 |
| https://pytorch.org/blog/pytorch-2-9/ | 2026-09-13 | Official release note | Linux aarch64 CUDA wheel enablement in 2.9 |
| https://huggingface.co/docs/transformers/v4.50.0/installation | 2026-09-13 | Official Transformers docs | Python 3.9+, PyTorch 2.0+, CPU path, GPU optional |
| https://huggingface.co/docs/transformers/model_doc/siglip | 2026-09-13 | Official Transformers model docs | Separate encoders, image/text embeddings, processor/padding behavior |
| https://github.com/openai/CLIP | 2026-09-13 | Official OpenAI repository | Local CLIP implementation context |
| https://github.com/openai/CLIP/blob/main/LICENSE | 2026-09-13 | Official license text | OpenAI CLIP code MIT terms (weights require separate review) |
| https://github.com/mlfoundations/open_clip/blob/main/README.md | 2026-09-13 | Official OpenCLIP repository | Local path loading, dependency and tokenizer/timm notes |
| https://github.com/mlfoundations/open_clip/blob/main/src/open_clip/factory.py | 2026-09-13 | Official OpenCLIP source | CPU device and local checkpoint loading interface |
| https://huggingface.co/openai/clip-vit-base-patch32 | 2026-09-13 | Publisher/HF model card | CLIP checkpoint identity; see config for 512 projection/224 input |
| https://huggingface.co/openai/clip-vit-base-patch32/blob/main/config.json | 2026-09-13 | Model config | CLIP projection dimension and vision configuration |
| https://huggingface.co/google/siglip-base-patch16-224 | 2026-09-13 | HF model card | SigLIP identity, 0.2B params, F32, repository/model file size, Apache-2.0 label |
| https://huggingface.co/google/siglip-base-patch16-224/blob/main/config.json | 2026-09-13 | Model config | SigLIP architecture and configuration fields |
| https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K | 2026-09-13 | Publisher/HF model card | OpenCLIP local loading and checkpoint identity |
| https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/blob/main/model.safetensors | 2026-09-13 | Model artifact metadata | 605 MB file and SHA256 metadata |

## Handoff

STATUS: COMPLETE
RUN/LANE: run-20260913-gate0-model-host-research/host_envelopes
BRANCH: agent/run-20260913-gate0-model-host-research/host_envelopes
BASE_SHA: 283b003daf6c2e27931d4f957791f104026fa105
CHANGED_PATHS: docs/agent-runs/run-20260913-gate0-model-host-research/lanes/host_envelopes.md
VERDICT: Linux x86_64 CPU is the defensible common first-smoke host; arm64 is plausible for PyTorch but not established for each full dependency closure; exact resource and timing limits remain NOT_ESTABLISHED.
BLOCKERS: NONE
DETAILS_PERSISTED: YES
