# Gate-0 offline image-text model and host research

**Date/access date:** 2026-09-13 (Europe/Istanbul)  
**Branch:** `planning/superpowers-orchestration-v2`  
**Authority:** public-web/model-license research only; not Issue #17 activation  
**Research verdict:** `PREFERRED_CANDIDATE_SIGLIP_BASE_PENDING_ACQUISITION_AUDIT`

## Scope and safety boundary

This is a selection package, not an acquisition or execution record. Research
used public primary documentation only. No model or weights were downloaded,
no package/runtime was installed, no host/VM/container was provisioned, no
inference or smoke was run, no protected/archive media was accessed, and no
provider/cloud request was made. Issue #17 remained inactive.

The frozen contract remains unchanged: one local image-and-text encoder in one
shared space; unchanged natural-language queries; immutable revision and
weights/processor digests; deterministic preprocessing; finite fixed-dimensional
vectors; float64 little-endian row-major conversion at the existing seam;
frame L2 normalization, mean-window pooling, pooled-vector L2 normalization,
exact local cosine and deterministic ties; and the literal Linux sandbox with
`/usr/bin/bwrap`, `/usr/bin/python3.11` exactly 3.11.9, `--die-with-parent`,
`--unshare-net`, `--clearenv`, frozen mounts/PATH, and the child-network
sentinel.

## Recommendation

The preferred later acquisition target is **Google `google/siglip-base-patch16-224`**,
at an immutable Hugging Face commit selected during acquisition (the public
model page currently exposes a revisioned repository; the exact commit must be
recorded then). It is the strongest defensible choice because primary sources
establish genuine image/text encoders and shared projected embeddings,
deterministic processor configuration, an Apache-2.0 model-card declaration,
an official Transformers path, Python 3.11-compatible framework documentation,
and local/offline loading controls. This is a recommendation to acquire later,
not evidence that the model is currently present or executable.

The recommendation is conditional on preserving, before any smoke, the exact
revision, complete file manifest, SHA-256 digest(s), processor/tokenizer and
preprocessor files, code/runtime revisions, all license/notice files, and the
final lock. The model page reports approximately 0.2B parameters, 224x224
input, float32 storage, a 768-dimensional projection configuration, and an
813 MB safetensors file within a 1.63 GB repository snapshot. These are sourced
repository facts; peak RSS, total installed footprint, CPU throughput, and the
four-hour indexing gate remain `NOT_ESTABLISHED`.

**Preferred host class:** an already-existing **CPU-only Linux x86_64** host
that already satisfies the frozen literal boundary. CPU is protocol-valid and
is the preferred first-smoke configuration for determinism and minimal host
coupling; its performance is unproven. A local CUDA/ROCm host is a fallback
performance option, not a requirement. Linux arm64 is a possible fallback only
after exact dependency-closure evidence; generic PyTorch arm64 wheels do not
prove the full model stack.

## Tier-A shortlist

| Candidate (exact family/checkpoint) | Shared space / dimension | Runtime and preprocessing | License classification | Main risk | Tier-A disposition |
|---|---|---|---|---|---|
| Google `google/siglip-base-patch16-224` (immutable HF commit to be selected) | SigLIP image and text encoders; projected dimension 768 in the reviewed configuration; 224x224 image input | Transformers `SiglipProcessor`/`SiglipModel`; processor config exposes resize, RGB, rescale/normalize and SentencePiece tokenizer; local path plus `HF_HUB_OFFLINE=1`/`local_files_only=True` pattern | `LICENSE_CLEAR_FOR_GATE0` subject to acquisition-time artifact audit: HF page says Apache-2.0; Big Vision is Apache-2.0 | 1.63 GB repository snapshot; exact lock, RSS, CPU timing, arm64 closure and smoke determinism unobserved | **Preferred** |
| OpenCLIP `ViT-B-32` + `laion2b_s34b_b79k` (exact checkpoint commit required) | Official profile: 512-dim, 224px, about 151M parameters; `encode_image`/`encode_text` | `open_clip` local checkpoint path; transforms/tokenizer supplied by library; current package metadata lists Python 3.11 and dependencies including torch/torchvision/timm | `LICENSE_CONDITIONAL`: MIT implementation, but exact LAION checkpoint/data terms are not established by one authoritative weight grant | Larger dependency surface and exact weight terms/arm64/runtime closure unresolved | Viable alternative |
| EVA02 `EVA02_CLIP_B_psz16_s8B.pt` / OpenCLIP `EVA02-B-16` (exact revision required) | Official profile: 512-dim, 224px, about 149.7M parameters; explicit image/text encoding | Local checkpoint path and transforms; public EVA recipe is Python 3.8/PyTorch 1.12.1/timm 0.5.4, while OpenCLIP loader may reduce coupling | `LICENSE_CONDITIONAL` for this decision: repository/model page is MIT-labelled, but exact weight/third-party notices must be captured | Stale CUDA-oriented recipe, pickle `.pt` artifact, Python 3.11.9 compatibility not established | Viable but materially weaker |

All three can emit lower-precision tensors. Gate-0 does not require native
float64: the seam may convert finite output to the frozen float64 row-major
representation, with dtype conversion recorded separately from model identity.

## Tier-B shortlist

| Candidate | Why viable | Material disadvantage |
|---|---|---|
| OpenAI CLIP `ViT-B/32` | Genuine paired encoders, 512-dim/224px family, explicit CPU fallback, local checkpoint path and embedded SHA-256 verification | `LICENSE_UNCLEAR` for weights: the MIT repository license does not establish terms for externally downloaded pretrained weights; requirements are unpinned and Python 3.11.9 closure is unobserved |
| Apple MobileCLIP / MobileCLIP-S0 or S2 | Small, efficient image-text family with official local implementation | `LICENSE_CONDITIONAL`: model license is personal, revocable and research-only/non-commercial; data terms are CC BY-NC-ND; exact Linux/Python runtime and dimensions for a selected checkpoint need evidence |
| OpenCLIP CLIPA-B/16 (exact checkpoint required) | Official OpenCLIP documentation states CLIPA models are Apache-2.0 and the family is retrieval-suitable | Exact small checkpoint identity, processor, weights manifest, runtime and arm64/CPU evidence were not sufficiently established in this pass |

## Rejected or deferred candidates

- **MetaCLIP and NLLB-CLIP:** official OpenCLIP documentation marks these
  models CC-BY-NC; defer unless the project explicitly accepts that restriction
  and the exact checkpoint terms are preserved.
- **Large EVA02-L/EVA01-g/EVA02-E variants:** genuine shared-space candidates,
  but their documented 856 MB to multi-GB checkpoints and larger parameter
  counts add footprint/host risk without being needed for a diagnostic baseline.
  Reconsider only if the B/16 or SigLIP diagnostic fails for a model-attributable
  reason.
- **Any hosted/API embedding or generative VLM:** rejected by the frozen local,
  no-egress, fixed image-text encoder contract.

## Comparative decision matrix

| Criterion | SigLIP base | OpenCLIP ViT-B/32 | EVA02-B/16 | OpenAI CLIP B/32 | MobileCLIP |
|---|---|---|---|---|---|
| Protocol fit | Strong; separate encoders and projected embeddings documented | Strong | Strong | Strong | Strong in principle |
| Licensing clarity | Best; Apache declaration, audit still required | Conditional | Conditional | Unclear for weights | Conditional/research-only |
| Offline/no-egress | Local snapshot + HF offline controls; sandbox remains decisive | Local path capable; tag/HF paths may fetch | Local path capable | Local path + SHA; default loader fetches | Local implementation, exact Linux path less established |
| Deterministic preprocessing | Processor config and tokenizer artifacts are explicit | Library transforms must be frozen | Transforms must be frozen from selected revision | Explicit resize/crop/RGB/normalization and tokenizer context | Must be frozen from selected implementation |
| Python 3.11.9/Linux x86_64 | Publicly plausible/documented at framework level | Package metadata supports 3.11; exact lock unobserved | Exact runtime not established | Exact runtime not established | Not established |
| CPU validity | Yes in principle; speed unobserved | Yes in principle; speed unobserved | Yes in principle; speed unobserved | Yes in principle; speed unobserved | Likely, but Linux evidence thinner |
| Arm64 | PyTorch core plausible; full stack unobserved | Full stack unobserved | Unobserved | Unobserved | Unobserved |
| Resource risk | Medium: 813 MB weights plus runtime overhead | Medium/high: broader dependency stack | Medium: 300 MB checkpoint but pickle/stale stack | Low/medium footprint, but provenance risk | Low footprint, license/runtime risk |
| Hidden network/cache risk | Manageable with local snapshot, offline flags, no-egress sentinel | Higher if pretrained tags/HF path used | Local path reduces risk | High default-loader risk; must use local path | Must verify |
| Scientific defensibility | Strong diagnostic baseline | Strong | Strong | Strong but license uncertainty | Strong conceptually, less established |

## License comparison

| Candidate | Weights/model terms | Code/runtime terms | Classification |
|---|---|---|---|
| SigLIP base | HF model page declares Apache-2.0; exact revision/file-level notices and training-data restrictions remain to be captured | Google Big Vision Apache-2.0; Transformers and dependencies retain their own licenses | `LICENSE_CLEAR_FOR_GATE0` (conditional on acquisition audit) |
| OpenCLIP ViT-B/32 LAION | Exact checkpoint weight/data grant not established | `open_clip` implementation MIT; dependencies separate | `LICENSE_CONDITIONAL` |
| EVA02-B/16 | MIT label at publisher model repository, but exact checkpoint/third-party notices must be retained | EVA/OpenCLIP code MIT, dependencies separate | `LICENSE_CONDITIONAL` |
| OpenAI CLIP B/32 | External pretrained weights have no clear grant in reviewed primary evidence | Repository code MIT | `LICENSE_UNCLEAR` |
| MobileCLIP | Apple model license covers weights/checkpoints but is personal, revocable, research-only/non-commercial; data is CC BY-NC-ND | Repository code MIT; acknowledgements/dependencies separate | `LICENSE_CONDITIONAL` |

No candidate may be described simply as “Apache/MIT” until the exact weights,
processor/tokenizer, runtime and notice files are captured. Training-data
rights and acceptable-use terms are `NOT_ESTABLISHED` where the primary source
does not state them.

## Runtime and host envelope

The likely SigLIP runtime family is PyTorch + Transformers + Hugging Face
tokenizers/SentencePiece + safetensors + Pillow (plus the repository's native
image/decoder bindings). Transformers documents Python 3.10+ (current docs)
and a CPU-only PyTorch path; PyTorch documents Linux CPU/CUDA/ROCm paths and
Python 3.10–3.14 guidance. These establish plausibility for Python 3.11.9,
not the exact patch-level lock. Official PyTorch wheel indexes show CPython
3.11 Linux x86_64 and aarch64 builds, but full arm64 closure for Transformers,
tokenizers, Pillow and native dependencies remains `NOT_ESTABLISHED`.

For all candidates, the later lock must pin framework, model library,
tokenizer/processor, safetensors or checkpoint loader, Pillow/image stack,
native libraries, device, precision, BLAS/OpenMP thread count, cache paths and
telemetry settings. The sandbox must set `HF_HUB_OFFLINE=1` where applicable,
use `local_files_only=True` or an equivalent local-path loader, and prove zero
egress with the existing sentinel. A cache environment variable alone is not
proof of offline behavior.

Host pairing is therefore:

| Host class | Protocol status | Research conclusion |
|---|---|---|
| CPU-only Linux x86_64 | Valid in principle for SigLIP/OpenCLIP/EVA/CLIP | Minimum reasonable first-smoke class; exact RSS, indexing time and decoder behavior remain empirical |
| CPU-only Linux arm64 | PyTorch core plausible; candidate closure unverified | Fallback only after exact wheel/dependency evidence |
| Local NVIDIA CUDA or AMD ROCm | Optional acceleration | Not required for semantic validity; use only as a later performance configuration |

No arbitrary RAM/storage minimum is assigned. Sourced facts are the SigLIP
813 MB safetensors/1.63 GB repository snapshot and EVA B 300 MB checkpoint;
working-set headroom and timing are evidence-based estimates to be made only
after acquisition. CPU-only remains a viable first smoke configuration, but
the ≤4-hour indexing and ≤80%-of-installed-RAM gates are `NOT_ESTABLISHED`.

## Acquisition-time evidence checklist

Before any model is acquired, preserve:

1. exact model/revision and publisher URL;
2. complete file manifest and SHA-256 digest for weights and every processor,
   tokenizer, config and code artifact;
3. exact license/notice files and a separate weights-versus-code assessment;
4. framework/runtime versions and wheel hashes compatible with `/usr/bin/python3.11`
   reporting exactly 3.11.9 on the selected Linux host;
5. processor/preprocessing specification and digest;
6. local-only loading path, cache root, offline flags, remote-code policy and
   network/telemetry settings;
7. expected representation dimension and post-model float64 conversion rule.

The smallest next authorization is **model acquisition only** for the named
SigLIP revision and the evidence bundle above. Runtime installation and
media-free smoke require separate authorizations; host provisioning is not yet
justified.

## Source ledger

All sources below were accessed 2026-09-13 and are primary publisher/project,
official framework, exact license, or official model-card sources.

| URL | Source type | Assertions supported |
|---|---|---|
| https://huggingface.co/google/siglip-base-patch16-224 | Google HF model card/repository | SigLIP identity, Apache-2.0 label, Transformers loading, repository files/size |
| https://huggingface.co/google/siglip-base-patch16-224/blob/main/config.json | Exact model config | SigLIP architecture, float32, hidden/projection configuration |
| https://huggingface.co/docs/transformers/model_doc/siglip | Official framework model docs | Separate image/text embeddings, projection size, processor/text padding |
| https://huggingface.co/docs/transformers/installation | Official framework install/offline docs | Python support, CPU install, `HF_HUB_OFFLINE=1`, `local_files_only=True`, cache behavior |
| https://github.com/google-research/big_vision | Official Google Research repository | Apache-2.0 code/model default and SigLIP maintainer context |
| https://raw.githubusercontent.com/google-research/big_vision/main/LICENSE | Exact Apache-2.0 license | Notice/redistribution/patent terms |
| https://github.com/mlfoundations/open_clip/blob/main/README.md | Official OpenCLIP README | Local checkpoint loading, image/text encode API, dependencies |
| https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md | Official OpenCLIP model table | CLIPA/EVA/SigLIP family statements and license distinctions |
| https://raw.githubusercontent.com/mlfoundations/open_clip/main/docs/model_profile.csv | Official model profile | B/32 and EVA02-B/16 dimensions, input size, parameter counts |
| https://raw.githubusercontent.com/mlfoundations/open_clip/main/pyproject.toml | Official package metadata | MIT code, Python 3.11 classifier and dependencies |
| https://github.com/baaivision/EVA/blob/master/EVA-CLIP/README.md | Official EVA project/model card | EVA checkpoint sizes, usage, stale runtime recipe |
| https://huggingface.co/QuanSun/EVA-CLIP | Publisher EVA model repository | Checkpoint/repository identity and license label |
| https://github.com/openai/CLIP | Official OpenAI project | Paired encoders, CPU fallback, local path and SHA behavior |
| https://github.com/openai/CLIP/blob/main/LICENSE | Exact OpenAI code license | MIT applies to repository software |
| https://github.com/openai/CLIP/issues/203 | Official issue tracker | Unresolved pretrained-weight licensing question |
| https://github.com/apple/ml-mobileclip | Official Apple repository | MobileCLIP family, separate license files |
| https://raw.githubusercontent.com/apple/ml-mobileclip/main/LICENSE_MODELS | Exact Apple model license | Research-only/non-commercial/revocable model terms |
| https://raw.githubusercontent.com/apple/ml-mobileclip/main/LICENSE_DATA | Exact Apple data license | CC BY-NC-ND restrictions |
| https://pytorch.org/get-started/locally/ | Official PyTorch install docs | Linux/Python/CPU/accelerator support envelope |
| https://download.pytorch.org/whl/torch/ | Official PyTorch wheel index | CPython 3.11 Linux x86_64/aarch64 wheel existence |

## Final research disposition

`google/siglip-base-patch16-224` is the single preferred candidate, pending
the acquisition-time audit. Linux x86_64 CPU is the preferred host class and
CPU-only remains protocol-valid for the first smoke. Exact weights digest,
final revision, complete license coverage, locked dependency versions,
arm64 closure, peak RSS, throughput, deterministic repeatability and sandbox
behavior all remain `NOT_ESTABLISHED` until separately authorized work.
