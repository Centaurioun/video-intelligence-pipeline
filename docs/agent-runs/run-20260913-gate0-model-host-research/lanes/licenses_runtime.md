# Lane memo: licenses_runtime

Run: `run-20260913-gate0-model-host-research`  
Lane: `licenses_runtime`  
Base: `283b003daf6c2e27931d4f957791f104026fa105`  
Mode: review-only; public-web evidence only; no acquisition, installation, or inference  
Access date: 2026-09-13 (Europe/Istanbul)

## Scope and decision rule

This memo compares licensing risk for concrete local image/text embedding candidates. It treats the model weights/checkpoint, model code, processor/tokenizer, and training-data terms as separate objects. A repository's permissive software license is not assumed to license pretrained weights. Classifications use the requested conservative scale:

- `LICENSE_CLEAR_FOR_GATE0`: primary publisher/model-card evidence identifies the checkpoint license and it permits the bounded internal/research Gate-0 use, subject to ordinary notices.
- `LICENSE_CONDITIONAL`: usable only under explicit non-commercial/research or other material restrictions.
- `LICENSE_UNCLEAR`: relevant checkpoint/weights terms are not established by primary evidence, even if code is permissively licensed.
- `LICENSE_INCOMPATIBLE`: documented terms conflict with the intended use.

This is a project-risk classification, not legal advice.

## Comparison

| Candidate/checkpoint | Weights | Code/runtime | Processor/tokenizer | Data/use caveats | Classification | Gate-0 implication |
|---|---|---|---|---|---|---|
| Google `google/siglip-base-patch16-224` (immutable HF revision to be selected later) | HF model page declares `apache-2.0`; the official Google Big Vision repository says models/code are Apache 2 unless otherwise noted. Exact file-level license provenance and any separately licensed artifacts still need to be captured at acquisition. | Official `google-research/big_vision` is Apache-2.0. A Transformers-based implementation would additionally carry the Transformers/runtime licenses. | Model repository includes processor/tokenizer artifacts; their individual upstream terms should be recorded at acquisition. SentencePiece/tokenizers/Transformers are generally permissive, but this memo does not treat that as a substitute for the exact lockfile audit. | Training-data provenance/rights and any use restrictions beyond the model-card license are `NOT_ESTABLISHED` from the reviewed primary pages. No model-card acceptable-use clause was found. | **`LICENSE_CLEAR_FOR_GATE0` (with acquisition-time artifact audit)** | Strongest licensing baseline among reviewed candidates for a non-commercial/internal diagnostic, provided the exact revision, all files, notices, and license metadata are preserved. Do not call this “Apache” for every artifact until the acquisition audit is complete. |
| OpenCLIP CLIPA, e.g. `CLIPA-B/16` checkpoint (exact release/revision later) | Official OpenCLIP `docs/PRETRAINED.md` explicitly says CLIPA models are licensed under Apache 2.0. The exact checkpoint file/release and any attached notices must still be pinned later. | `mlfoundations/open_clip` package declares MIT; its dependency stack has independent licenses. | OpenCLIP's own processor/model code is MIT; tokenizer dependencies and model-specific preprocessing remain separately attributable. | CLIPA training on LAION-400M is documented, but dataset/source-image rights and downstream-use restrictions are not established by the reviewed primary sources. | **`LICENSE_CLEAR_FOR_GATE0` (checkpoint provenance must be pinned)** | Permissive model statement and local-path loading make it a plausible Tier-A/B option. Do not generalize the Apache statement to all OpenCLIP checkpoints: the same table contains models with different license links. |
| OpenAI `openai/clip-vit-base-patch32` / original OpenAI CLIP ViT-B/32 | The official OpenAI repository's MIT text clearly covers the software repository, but does not clearly state that externally downloaded pretrained weights are MIT. OpenAI's own issue tracker records the unresolved question that repository MIT does not establish weight licensing. HF model card declares research intent but does not provide a complete separate weights license in the reviewed page. | Official OpenAI CLIP repo MIT. | OpenAI repo includes tokenizer/preprocessing implementation under repo MIT; downstream Transformers/tokenizer artifacts carry their own licenses. | Official model card describes research output and warns it was not developed for general deployment; training-data rights and an explicit weights grant are not established here. | **`LICENSE_UNCLEAR`** | Scientifically attractive and lightweight, but should not be the preferred acquisition target without an authoritative weights-license statement or a separately licensed mirrored checkpoint. |
| Apple MobileCLIP (e.g. MobileCLIP-S2/S3/S4; exact checkpoint later) | `LICENSE_MODELS` defines model, trained weights, parameters, checkpoints and related materials, but grants a personal, non-transferable, revocable license **exclusively for Research Purposes**; it excludes commercial exploitation/product development and requires deleting copies on termination. | Official repository software `LICENSE` is MIT, with separate model/data terms and third-party acknowledgements. | Repository-level code is MIT; dependencies/acknowledgements remain separate. | `LICENSE_DATA` is CC BY-NC-ND 4.0: non-commercial sharing only, no sharing adapted material, attribution and license-link requirements. | **`LICENSE_CONDITIONAL`** | Potentially acceptable only if Gate-0 is strictly non-commercial scientific/internal research and redistribution is avoided. Materially weaker for a durable project baseline because model terms are revocable/research-only and data terms are NC-ND. |

## Primary evidence notes

### SigLIP

The Google-hosted HF page for `google/siglip-base-patch16-224` labels the model `License: apache-2.0` and identifies it as SigLIP with a Transformers loading path. The official `google-research/big_vision` README states that, unless otherwise noted, everything in the codebase (including models and colabs) is Apache-2. The repository's license is the full Apache License 2.0. These are strong positive signals for code/checkpoint use, but the acquisition task must preserve the exact HF revision and inspect every downloaded artifact rather than assume one SPDX tag covers every file.

### CLIPA/OpenCLIP

The official OpenCLIP pretrained-model documentation explicitly states “CLIPA models are licensed under Apache 2.0” and provides the CLIPA citation. Separately, `open_clip`'s `pyproject.toml` declares the implementation package MIT and lists Python 3.11 among classifiers. This is a favorable split (Apache checkpoint statement, MIT implementation), but OpenCLIP is a catalog containing many checkpoints with different licenses; a later acquisition must select a named CLIPA release and retain its exact license/notice files.

### OpenAI CLIP

The official repository LICENSE is MIT and grants broad rights for the “Software.” However, the official issue tracker contains the direct question that pretrained weights are downloaded from an external source and asks whether repository MIT applies to those weights; it remains unresolved in the reviewed issue. Thus the conservative classification is `LICENSE_UNCLEAR`, not MIT. The HF model card confirms genuine image and text encoders trained for image/text similarity and states research-oriented intended use, but that does not cure the missing weights grant.

### MobileCLIP

Apple separates software (`LICENSE`, MIT), model weights (`LICENSE_MODELS`, Apple Machine Learning Research Model License), and data (`LICENSE_DATA`, CC BY-NC-ND 4.0). The model license expressly defines trained weights/checkpoints as covered, limits use to non-commercial scientific research/academic development, prohibits commercial product use, requires an attribution notice for redistribution, and allows termination with deletion. The data license adds non-commercial/no-derivatives and attribution/URI obligations. This is a clear and important restriction, not an ambiguous “Apple/MIT” label.

## Conservative selection consequence

On licensing alone, `google/siglip-base-patch16-224` is the cleanest reviewed candidate for later Gate-0 acquisition, with CLIPA as a viable alternative. Neither should be acquired until the exact checkpoint revision, complete file manifest, license files, and source notices are captured. OpenAI CLIP should not be selected as the default where a clear checkpoint license is a hard prerequisite. MobileCLIP is suitable only under an explicitly documented non-commercial research posture and is therefore weaker.

No reviewed source establishes a universal training-data license or removes third-party rights in the source image/text corpus. Those facts remain `NOT_ESTABLISHED` and must not be converted into an affirmative commercial-use conclusion.

## Source ledger

| ID | Primary URL | Source type/version | Assertions supported |
|---|---|---|---|
| S1 | https://huggingface.co/google/siglip-base-patch16-224 | Official publisher HF model card/repository; accessed 2026-09-13 | SigLIP checkpoint identity; `apache-2.0` declaration; local Transformers loading artifacts and repository contents |
| S2 | https://github.com/google-research/big_vision | Official Google Research repository README; accessed 2026-09-13 | Big Vision/SigLIP code-and-model Apache-2 default statement; official maintainer |
| S3 | https://raw.githubusercontent.com/google-research/big_vision/main/LICENSE | Exact official Apache-2.0 text; accessed 2026-09-13 | Apache permissions/notice/patent/redistribution conditions for repository work |
| S4 | https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md | Official OpenCLIP pretrained documentation; accessed 2026-09-13 | CLIPA model Apache-2.0 statement and citation; warning not to generalize across catalog |
| S5 | https://github.com/mlfoundations/open_clip/blob/main/pyproject.toml | Official package metadata; accessed 2026-09-13 | `open_clip` MIT package declaration; Python 3.11 classifier; dependency names |
| S6 | https://github.com/openai/CLIP/blob/main/LICENSE | Official OpenAI repository license; accessed 2026-09-13 | MIT terms for repository software |
| S7 | https://github.com/openai/CLIP/issues/203 | Official OpenAI repository issue; accessed 2026-09-13 | Explicit unresolved question whether externally downloaded pretrained weights inherit repository MIT |
| S8 | https://huggingface.co/openai/clip-vit-base-patch32 | OpenAI-owned HF model card; accessed 2026-09-13 | ViT-B/32 image/text encoder, similarity objective, research-oriented model-use language |
| S9 | https://raw.githubusercontent.com/apple/ml-mobileclip/main/LICENSE_MODELS | Official Apple model-weight license; accessed 2026-09-13 | Coverage of weights/checkpoints; research-only/non-commercial restriction; revocation/deletion; attribution and redistribution terms |
| S10 | https://raw.githubusercontent.com/apple/ml-mobileclip/main/LICENSE | Official Apple software license; accessed 2026-09-13 | MIT code license; separation of model/data terms |
| S11 | https://raw.githubusercontent.com/apple/ml-mobileclip/main/LICENSE_DATA | Official Apple data license; accessed 2026-09-13 | CC BY-NC-ND 4.0 terms, non-commercial/no-derivatives, attribution/URI conditions |
| S12 | https://github.com/apple/ml-mobileclip | Official Apple repository; accessed 2026-09-13 | Separate LICENSE, LICENSE_DATA, LICENSE_MODELS and acknowledgements; MobileCLIP maintainer |

## Handoff

Status: complete, review-only. No files other than this lane memo were intentionally changed. No model, weights, package, runtime, host, media, or protected archive was accessed. Main-agent integration should preserve this memo as evidence and make the final recommendation only after the other lanes' runtime/host and protocol-fit evidence are reconciled.
