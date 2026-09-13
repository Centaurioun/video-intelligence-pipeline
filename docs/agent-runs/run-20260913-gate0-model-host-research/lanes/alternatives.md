# Gate-0 model/host research — alternatives lane

## Run and preflight

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/vip-alternatives
branch=agent/run-20260913-gate0-model-host-research/alternatives
base_sha=283b003daf6c2e27931d4f957791f104026fa105
head_sha=283b003daf6c2e27931d4f957791f104026fa105 (at preflight)
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate0-model-host-research/lanes/alternatives.md
```

Run/lane: `run-20260913-gate0-model-host-research/alternatives`
Effective model/reasoning: `gpt-5.6-luna`, medium (per spawn contract).
Research date/access date: 2026-09-13.

Scope was public-web, primary-source research only. No checkpoints were
downloaded; no package was installed; no inference or media access occurred.

## Executive disposition

The strongest non-famous-family alternatives are:

* **SigLIP B/16 224** (`google/siglip-base-patch16-224`, immutable HF commit
  to be selected at acquisition) — **Tier A / candidate for main shortlist**.
  It is a genuine two-tower image/text model with a clearly declared Apache-2.0
  model-card license, explicit deterministic 224x224 preprocessing, and a
  standard Transformers/PyTorch local path. It is the cleanest alternative in
  this lane, subject to acquisition-time verification of the exact commit,
  processor/tokenizer files, and full-file digests.
* **MobileCLIP2-S0** (`apple/MobileCLIP2-S0`, exact HF revision to be selected
  later) — **Tier B / technically attractive but license-conditional**. Apple
  publishes a small shared-space image/text encoder (11.4M image + 63.4M text
  parameters in its table), but model weights are under Apple ML Research Model
  TOU, limited to non-commercial research, revocable, and not an OSI-style
  permissive license. Official setup pins Python 3.10 rather than 3.11.9,
  and its batchnorm/reparameterization path adds reproducibility complexity.
* **CLIPA ViT-B/32 or ViT-L/14** (OpenCLIP/`UCSC-VLAA/CLIPA`) — **Tier B**.
  OpenCLIP documents Apache-2.0 model licensing and standard CLIP extraction,
  but this lane did not find a primary, exact checkpoint card documenting all
  required processor/runtime/architecture support details. Treat exact
  dimension, weight size, Python 3.11.9, CPU, arm64, and offline cache behavior
  as `NOT_ESTABLISHED` until acquisition evidence is gathered.

No alternative can be promoted as the sole project winner from this lane alone:
the exact immutable revision/weights digest, local dependency lock, and
runtime smoke remain unperformed. SigLIP is a defensible *research shortlist*
recommendation, not authorization to acquire or execute.

## Candidate evidence and fit

### SigLIP B/16 224 — Tier A

**Identity/publication.** Google model `google/siglip-base-patch16-224`; the
official HF card links the SigLIP paper (arXiv:2303.15343) and labels the model
`Transformers`, `PyTorch`, `Safetensors`, and `apache-2.0`. The official Google
Big Vision repository identifies the project and states that, unless explicitly
noted otherwise, code/models/colabs are Apache-2.0. The OpenCLIP primary
pretrained registry also identifies SigLIP and its Apache-2.0 model license.

**Shared-space/protocol fit.** The model card uses `AutoProcessor` plus
`AutoModelForZeroShotImageClassification`; this is an image-text model, and
Google's Big Vision implementation exposes the two-tower image-text checkpoint
family. The exact Gate-0 use should call the model's image and text projection
outputs, then perform the required float64 conversion, frame L2 normalization,
mean pooling, pooled L2 normalization, and local cosine. Float64 need not be a
native model dtype: converting finite fixed-dimensional outputs at the seam is
protocol-valid if the model/revision/processor/runtime config is frozen.

**Preprocessing/tokenization.** The official HF `preprocessor_config.json`
records `SiglipImageProcessor`, `SiglipProcessor`, resize 224x224, rescale
1/255, RGB mean/std `[0.5,0.5,0.5]`, and bicubic resampling (`resample: 3`).
Tokenizer files and text truncation/max length should be copied and digested at
acquisition; this lane does not assert their exact values. This is materially
more reproducible than opaque hosted embeddings.

**Size/dimension/resources.** HF shows repository size 1.63 GB and a
`model.safetensors` file of about 813 MB; exact final storage includes processor
and tokenizer files and must be measured after acquisition. The model-card page
does not expose a complete parameter count or projected embedding dimension in
the evidence retrieved here; record both as `NOT_ESTABLISHED` pending the
immutable config/revision. RAM is therefore `NOT_ESTABLISHED`; a practical
working-set estimate would be an estimate only and must not be represented as a
documented requirement.

**Runtime/host.** Official HF Transformers installation documentation says
current Transformers is tested on Python 3.10+ and PyTorch 2.4+ and documents a
CPU-only PyTorch installation path. This establishes a plausible Python 3.11.9
CPU runtime family, but not a tested exact wheel/architecture combination. Linux
x86_64 CPU is the most defensible first host class; Linux arm64 and accelerator
support are `NOT_ESTABLISHED` from the cited model card. PyTorch may provide
platform wheels, but current host compatibility must be checked at installation
time. A subprocess under `/usr/bin/bwrap --unshare-net --clearenv` can be made
offline only after all model/processor/tokenizer artifacts are pre-staged and
`local_files_only`/equivalent is verified; the model card's convenience example
does not itself prove no implicit network access.

**Risks/open facts.** Transformers and model loading can attempt Hub resolution
unless local-only settings and a pre-populated cache/path are used. No telemetry
claim was found in the primary sources. Exact commit, safetensors digest,
tokenizer/processor identity, projection output field, finite-output behavior,
thread/device/precision determinism, Python 3.11.9 wheel set, arm64 support,
and CPU performance are all acquisition/smoke questions. The model is therefore
Tier A on protocol/licensing shape, not yet `LICENSE_CLEAR_FOR_GATE0` as an
acquired artifact.

### MobileCLIP2-S0 — Tier B (license/runtime caveats)

**Identity/publication.** Apple's official `ml-mobileclip` repository documents
MobileCLIP2 (TMLR 2025) and MobileCLIP (CVPR 2024), provides inference code, and
lists `MobileCLIP2-S0` as 11.4M image + 63.4M text parameters. Its example calls
`model.encode_image` and `model.encode_text`, explicitly normalizes each output,
and uses a fixed local checkpoint path. This is a direct, genuine shared-space
fit for Gate-0.

**Preprocessing/determinism.** The official example exposes a concrete
`preprocess` object and tokenizer and requires `model.eval()` because of
batchnorm; it recommends `reparameterize_model` for inference/export. That is
strong evidence of a freezeable local path, but the additional eval and
reparameterization requirements are a reproducibility/implementation burden.
The README notes a special zero mean/std override for most MobileCLIP2 variants;
the exact S0 processor/config must be preserved rather than inferred from the
snippet.

**License.** Code is MIT, but model weights are not MIT: the official
`LICENSE_MODELS` grants a personal, non-exclusive, non-transferable, revocable,
limited license exclusively for non-commercial scientific research; derivative
models remain research-only; redistribution requires the agreement and Apple
attribution notice. This is **`LICENSE_CONDITIONAL`** for Gate-0 research and
would be a blocker for any later commercial/internal product interpretation.
The repository also labels data CC-BY-NC-ND. Code/runtime dependencies carry
their own notices in `ACKNOWLEDGEMENTS`.

**Runtime/host/resources.** Official setup explicitly creates a Python 3.10
environment and installs the repository plus OpenCLIP and `pytorch-image-models`;
there is no primary evidence here for Python 3.11.9, Linux arm64, or CPU
support/performance. The small parameter count makes CPU plausibly viable, but
that is an evidence-based expectation, not a sourced requirement. The
checkpoint byte size and resulting RAM working set are `NOT_ESTABLISHED` in the
reviewed primary sources. Linux x86_64 CPU is a reasonable fallback *only after*
3.11.9 dependency validation; an accelerator is not shown as mandatory, though
the example uses CUDA autocast.

### CLIPA — Tier B (evidence incomplete)

OpenCLIP's official pretrained registry identifies CLIPA and CLIPA-v2 papers,
links the UCSC-VLAA/CLIPA repository, and states that CLIPA models are Apache
2.0. The OpenCLIP implementation provides standard CLIP model creation and
preprocessing, making image/text shared-space extraction conceptually suitable.
However, the reviewed primary registry does not establish one exact preferred
checkpoint for this protocol, its immutable embedding dimension/weights size,
processor/tokenizer identity, Python 3.11.9 compatibility, Linux arm64 support,
CPU viability, or offline-only loading controls. Therefore it is not a
preferred candidate until a subsequent evidence pass identifies an exact model
card and revision. Classification: **`LICENSE_CONDITIONAL` pending exact
checkpoint/weights license verification**, despite the registry's Apache-2.0
family statement; do not summarize a chosen artifact as Apache without that
artifact's own license evidence.

### EVA-CLIP / DataComp OpenCLIP families — considered, not shortlisted

OpenCLIP's official registry lists EVA-CLIP and states MIT licensing, and lists
DataComp/CommonPool checkpoints with exact names and ViT-L/14 scale. They are
genuine CLIP-like image/text models and could fit the seam. They were not
shortlisted because this review did not establish a smallest defensible exact
checkpoint with complete weight/license, processor, dimension, storage, Python
3.11.9, CPU, arm64, and offline-cache evidence. DataComp's ViT-L/14 scale is
also a materially larger host envelope than the diagnostic baseline needs. Revisit
if the project needs a higher-capacity retrieval comparator and can preserve
checkpoint-specific licensing evidence.

## Comparative matrix (evidence status)

| Candidate | Protocol/shared space | License | Offline/no-egress | Python 3.11.9/Linux | CPU/arm64 | Footprint/complexity | Disposition |
|---|---|---|---|---|---|---|---|
| SigLIP B/16 224 | Strong; two-tower HF/Google path | Apache-2.0 family/card; exact artifact still to verify | Local path possible; local-only loading must be enforced | Transformers docs tested Python 3.10+; exact 3.11.9/x86_64 needs install-time check | CPU path documented by Transformers; arm64 not established | ~813 MB safetensors; dimension/RAM not established; moderate | Tier A |
| MobileCLIP2-S0 | Strong; explicit encode_image/encode_text | **Conditional** Apple research-only weights | Explicit local checkpoint path; no-egress still must be enforced | Official setup Python 3.10; 3.11.9 not established | CPU plausible, arm64 not established | 74.8M combined params sourced; reparameterization/batchnorm complexity | Tier B |
| CLIPA exact checkpoint | Conceptually strong via OpenCLIP | Family Apache-2.0 statement; exact artifact incomplete | OpenCLIP local checkpoint possible; controls not established | Not established from reviewed primary evidence | Not established | Exact size/dim/preprocessing not established | Tier B pending evidence |
| EVA-CLIP/DataComp | Conceptually strong | Family MIT / checkpoint-specific evidence needed | Local OpenCLIP path possible | Not established | Not established | Large/ambiguous selection | Rejected for now |

## Host/model pairing conclusions

* **CPU-only Linux x86_64:** protocol-valid first smoke candidate for SigLIP
  and likely MobileCLIP2-S0/CLIPA, but ≤4-hour indexing is not empirically
  established for any. SigLIP has the clearest official CPU installation path
  through Transformers; MobileCLIP2 is smaller but its Python 3.10 setup and
  Apple weight terms are material risks.
* **CPU-only Linux arm64:** `NOT_ESTABLISHED` for all candidates in this lane.
  Do not infer support from generic Python/PyTorch availability.
* **Local accelerator:** optional performance path for SigLIP and CLIPA; not a
  Gate-0 protocol requirement established by these sources. MobileCLIP2's README
  example uses CUDA autocast but does not establish accelerator necessity.
* **Frozen host boundary:** none of these sources authorizes weakening the
  literal `/usr/bin/bwrap`, `/usr/bin/python3.11`, `--die-with-parent`,
  `--unshare-net`, `--clearenv`, mount, PATH, sentinel, or zero-egress rules.
  The host remains a later provisioning/installation task.

## License decision table

| Candidate | Code/runtime evidence | Weights evidence | Gate-0 classification | Project implication |
|---|---|---|---|---|
| SigLIP B/16 224 | Big Vision Apache-2.0; HF ecosystem packages separately licensed | HF card says Apache-2.0; exact revision and processor artifacts must be retained | `LICENSE_CLEAR_FOR_GATE0` provisionally; final artifact check required | Best licensing shape among this lane; preserve notices and exact license files |
| MobileCLIP2-S0 | Repository MIT, plus third-party notices | Apple ML Research Model TOU: non-commercial research only, revocable, attribution/agreement on redistribution | `LICENSE_CONDITIONAL` | Accept only for narrowly scoped non-commercial research; no commercial-use inference |
| CLIPA | OpenCLIP code license/repository terms | Registry says models Apache-2.0, but exact chosen checkpoint evidence not captured | `LICENSE_CONDITIONAL` pending exact artifact | Must inspect exact model card/license before acquisition |
| EVA-CLIP/DataComp | OpenCLIP MIT/Apache ecosystem varies | Family/checkpoint terms require exact card review | `LICENSE_UNCLEAR` for this lane | Not suitable for selection without artifact-specific evidence |

## Source ledger

All URLs below were accessed 2026-09-13 and are primary official repositories,
model cards, or official documentation.

| URL | Source type | Assertions supported |
|---|---|---|
| https://huggingface.co/google/siglip-base-patch16-224/tree/main | official model card/repository | publisher, paper links, Apache-2.0 label, Transformers/PyTorch/Safetensors tags, 1.63 GB repo, ~813 MB safetensors, local loading example |
| https://huggingface.co/google/siglip-base-patch16-224/raw/main/preprocessor_config.json | exact processor config | resize 224x224, rescale, mean/std, processor class, bicubic resampling |
| https://github.com/google-research/big_vision | official project repository | SigLIP project, Apache-2.0 code/model default, runtime caveat that project is research-oriented |
| https://github.com/google-research/big_vision/blob/main/big_vision/models/proj/image_text/two_towers.py | official implementation | canonical SigLIP/SigLIP2 two-tower checkpoint names and local checkpoint paths |
| https://github.com/mlfoundations/open_clip/blob/main/docs/PRETRAINED.md | official OpenCLIP registry | SigLIP, CLIPA, EVA-CLIP, DataComp families, papers, family license statements |
| https://github.com/apple-aiml-research/ml-mobileclip | official Apple repository | MobileCLIP/MobileCLIP2 publications, local inference code, parameter table, preprocessing/eval/reparameterization, Python 3.10 setup, code/model/data licenses |
| https://raw.githubusercontent.com/apple-aiml-research/ml-mobileclip/main/LICENSE_MODELS | exact Apple weights license | research-only scope, revocability, redistribution attribution/agreement, no implicit rights |
| https://huggingface.co/docs/transformers/installation | official runtime documentation | Transformers tested Python 3.10+, PyTorch 2.4+, CPU-only installation path |
| https://arxiv.org/abs/2303.15343 | original SigLIP paper | publication identity and method reference |
| https://arxiv.org/abs/2311.17049 | original MobileCLIP paper | publication identity and method reference |
| https://arxiv.org/abs/2508.20691 | original MobileCLIP2 paper | publication identity and method reference |

## Unresolved evidence / next authorization

`NOT_ESTABLISHED` in this lane: exact immutable revisions and SHA-256 digests;
full embedding dimensions and parameter configs for SigLIP/CLIPA; exact
processor/tokenizer files and text truncation; RAM and full cache footprint;
Python 3.11.9 exact wheels; Linux x86_64 and arm64 support at the selected
versions; CPU throughput and ≤4-hour indexing; accelerator determinism;
telemetry behavior; and proof that all model/cache reads can be forced local
under the sandbox. These are not reasons to weaken Gate 0.

The smallest next authorization is **model acquisition only**, after selecting
one candidate and preserving model-card/license/revision metadata; runtime
installation and host provisioning should remain separate authorizations. No
inference or protected-media access is needed for that acquisition step.

## Checks and final verdict

Commands run: `git status --short --branch`; read-only inspection of
`SUBAGENT_LANE_PROTOCOL.md` and `CANONICAL_CONTRACTS.md`; public-web retrieval
of the source ledger above. No repository tests were applicable to a review-only
memo. The final lane verdict is **SigLIP B/16 224 is the strongest alternative
shortlist candidate; MobileCLIP2-S0 is a useful small but license-conditional
fallback; CLIPA remains evidence-incomplete; EVA-CLIP/DataComp are deferred**.

No canonical/product files were changed.
