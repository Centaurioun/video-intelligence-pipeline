# Proposed bounded fine-tuning research — VIP EmbeddingGemma 2

Date 2026-12-01. Owner has expressed intent to **try** fine-tuning even if it fails. This document preserves an executable-in-principle experiment design and decision questions, not an authorization to start compute, acquire models, upload files, train on protected data or promote an adapted checkpoint. Before execution, reconcile exact current spike/main, obtain specific dataset/compute/network/model/artifact grants and approve a proportionate plan. Primary source: [multimodal notebook](notebooks/docs/embeddinggemma/fine-tuning-multimodal-embeddinggemma-with-sentence-transformers.ipynb) and [official guide](https://gemma.ai/models/embeddinggemma/fine-tuning-multimodal/).

## 1. Research questions and hypotheses

H1: contrastive text-image adaptation improves strict retrieval of visually similar ballet positions on independent holdout relative to unmodified EG2 and a terminology-aware baseline. H2: improvement transfers to short ordered video windows without degradation on broad scene/motion queries. H3: direct text-video contrastive adaptation may further improve actual dynamic discrimination; model/trainer support needs verification. Null/negative result is useful. Lower training loss or a single better rank is not proof of transfer. Dataset rights and label quality are hard boundaries, not technical afterthoughts. Compare small frozen-vector reranker as lower-cost alternative; WP5's synthetic 32-vector classifier did not establish relevance.

## 2. Proposed staged experiments

| Arm | Training | Purpose | Admission |
|---|---|---|---|
| B0 | None, original model/processor | Locked baseline | Exact fingerprints, original index read-only |
| B1 | None, descriptive queries/alias lexicon and bounded rank fusion | Strong non-training comparison | Same candidates and split |
| R0 | Tiny frozen-vector pairwise/linear reranker | Lower cost reference; query–candidate interaction, pose optional | Verified reviewed triplets, no base model changes |
| FT0 | Tutorial reproduction with independently cleared public/synthetic assets | Verify trainer, column prompt, finite gradients, checkpoint roundtrip | Separate model download/compute/network grant |
| FT1 | Text-image contrastive adaptation | Statics and visual concepts | Reviewed image triplets, split frozen before training |
| FT2 | Text-video contrastive smoke then pilot | Dynamic movement | Actual video collator/forward/gradient/save/reload; PTS-aware provenance |
| FT3 | Mixed image+video or constrained parameter adaptation | Transfer and regression trade-offs | Only after FT1/FT2 outcomes justify, separate design |

A model can learn identity, costume or location shortcuts rather than movement. Separate query expansion benefits from representation learning. Do not re-index all archive media for research. If FT1/FT2 pass, re-encode just frozen benchmark candidates with the adapted checkpoint, and compute adapted queries independently. Keep baseline and adapted semantic spaces separate. Score fusion is rank-level after independent retrieval, not raw vector mixing.

## 3. Concepts and evidence design

Initial scope proposal: six static visually distinguishable concepts, plus later four dynamic concepts. Expert confirms definitions, school-specific variants, overlap and ambiguity before labeling; examples are not authoritative ballet scoring or diagnoses.

| Static concept | Potential strict visual criterion | Hard negative to inspect |
|---|---|---|
| Arabesque | Extended working leg behind, straight knee, visible support and orientation | Attitude derrière; ambiguous oblique pose |
| Attitude derrière | Raised bent working leg behind, visible knee/hip | Arabesque, bent leg obscured |
| Retiré position | Working foot near supporting knee in an appropriate static position | Other knee lifts, occluded foot |
| Plié position | Visible knee flexion and appropriate support/stance | Straight-leg stance or unrelated squat |
| Tendu position | Extended leg, foot/ground relation visible | Dégagé airborne foot or occluded contact |
| Pointe/demi-pointe supported posture | Visible foot/support geometry, distinguish from flat-foot | Flat-foot stance or occluded heels |

Do not label passé (movement through a position) or relevé (movement into rise) as fully confirmed from one still merely because a relevant position is visible. Dynamic examples later: développé vs grand battement (unfolding sequence vs dynamic lift), pirouette vs unrelated turn (ordered rotation), sauté/jump vs raised limb (takeoff and landing), transition between specified positions. Define strict vs broad before collecting. If foot/support, orientation or phase obscured, mark unknown or broad-only per rubric; never force negative from missing evidence. An individual image may be relevant to multiple concepts; avoid false hard negatives.

### Dataset strategy

Pilot suggestion only: about 180 distinct static images (6 x 30) from genuinely distinct sources/performer/event/camera groups; numbers are resource-bounded, not power calculation. Stratified group split target ~60/20/20 (108/36/36 images) may differ to keep groups disjoint; if insufficient independent groups, shrink concept scope or acquire more authorized references rather than split adjacent frames. Count independent groups and distinct source assets, not only frames/triplets. Separate optional dynamic pilot (e.g. 4 concepts x 15–30 distinct short windows) only after actual video-training smoke and labeling viability. Small data may be useful for smoke but wide confidence intervals prohibit production claims.

Sources in priority order: owner-created/commissioned adult demonstrators with explicit training and applicable cloud-transfer rights; openly licensed material whose actual asset-specific license and model-training/derivative use permit this use; synthetic technical fixtures for tooling only. Publicly viewable does not mean reusable/training-cleared. Avoid children, minors, private archives, unknown consents, biometric identity labels and unauthorized external downloads. Do not assume web image search or AI-generated pictures are accurate ballet examples. If use synthetic motion/images, mark domain shift and source type; no fake gold. Existing private spike search and AI suggestions can help candidate mining only after specific authority; human ballet-informed validation needed. No existing evaluator output promoted into training labels; preserved prior 5+5 protocol optional and unchanged.

Record rights, asset digest, source family/opaque group ID, timebase/frame PTS for videos, data version and label audit. Grouped split by underlying performance/source family, performer identity when available/appropriate without acquiring biometric profiles, and near-duplicate camera/session context. Split before mining or tuning; train hard negatives from train only, validation threshold selection only, test untouched until frozen checkpoint. Keep data local/ignored, encrypted or access-controlled as appropriate; no source paths, identifiable manifests, images or vectors in Git. Only cleared subset may enter approved cloud workspace. Deletion/retention and artifact export rights verified first.

### Example private manifest (schema sketch; synthetic IDs only)

```json
{"sample_id":"fixture-image-001","asset_ref":"opaque-fixture-a","group_id":"fixture-event-a","modality":"image","concepts":["arabesque"],"label":"STRICT","split":"train","review":{"status":"human_verified","rubric_version":"proposed-v1"},"rights":{"training":"required_verified","cloud_transfer":"required_verified"}}
```

Actual label acceptance must include traceable human reviewer/rubric, ambiguity/adjudication and provenance; sample fields above are not assertions. Positive/negative pairs derive from reviewed concepts; query text can be canonical French name and independent English visual formulations, Turkish aliases as augmentation; never duplicate test wording via templating leakage. Include negatives that share similar pose/background/costume, and positives diverse by performer, viewpoint, scale, lighting and attire. Do not use “not observed” as an irrelevant label. Review true positives that resemble hard negatives; in-batch negatives can be false negatives when multiple samples share a concept. For MNRL freeze batch strategy, use no-duplicate or concept-aware batching and verify explicit negative handling in actual installed version. A singleton batch with explicit hard negative still needs actual gradient verification; do not assume larger batch improves quality.

### Triplets (illustrative, no media attached)

```python
# Future authorized dataset adapter: inputs are already cleared and reviewed.
triplets = [
    {"anchor": "arabesque", "positive": approved_arabesque_image,
     "negative": approved_attitude_image},
    {"anchor": "retire position with working foot near support knee",
     "positive": approved_retire_image, "negative": approved_other_leg_lift},
]
# Dataset.from_list(triplets), with actual image/video column features verified.
```

For video, input rows represent short source-derived sequences with ordered native PTS, not arbitrary paths that silently trigger sampler/decoder downloads. Notebook says video paths are supported, but validate trainer collation with exact backend/processor receipt. Frames and windows must preserve order, frame identities, timebase and available phases. Never use seconds * nominal FPS for VFR.

## 4. Colab / runtime plan

Official EG2 multimodal training example recommends BF16-capable NVIDIA L4/A100. Its `SentenceTransformer` loads with audio_config disabled; preserve complete base model capability in deployment and evaluate modality retention. Use GPU first because it follows upstream trainer and PyTorch stack. The Owner reports 100 monthly units; Google public AI Pro help currently advertises 200 CCUs, account may differ. Do not assume credit balance, pricing, accelerator type or runtime duration. Check actual account UI, permitted data handling and displayed CU/hour; set an Owner-approved stop budget. 100 units are not 100 GPU hours. No auto-buy, no persistent background execution claim. Cost estimate only after observed dry-run duration and rate: hours = units / live CU/hour; total run includes preprocessing, training, eval and checkpoint save. Local Mac MPS inference remains baseline; local training feasibility can be measured separately with synthetic fixtures if approved.

TPU lane is conditional and independent: source Torch/XLA example targets generative Gemma 2 with older pinned versions, and Keras/JAX notebooks use different stack; current EG2 multimodal SentenceTransformerTrainer compatibility is NOT_OBSERVED. Verify exact Torch/XLA runtime, BF16, collator, device placement, unsupported operations, compilation/shape variability, gradients and checkpoint portability on tiny cleared fixture before spending compute. Do not infer that TPU is faster/cheaper. Avoid porting to JAX simply to consume credits.

Preflight: record model snapshot revision/checksum, tokenizer/processor/config/prompt registry, packages and device, BF16 support, local/cloud policy, reproducible seed, dataset manifest/split digests, budget, output dir, training surface, actual encoder/trainable parameters, gradient accumulation, checkpoint/restore, logging and egress disabled except specifically allowed dependencies. Test on single batch (forward loss finite, nonzero finite grads in intended trainable parameters, optimizer step updates, fixed candidate output changes, saved checkpoint loads, base model untouched). `encode()` is inference-only in spike; gradients through Trainer/model.forward. No source data in logs. Disable push_to_hub, external telemetry, public share, Drive mount unless separately authorized; inspect every upstream cell. Do not train with FP16. Video training smoke separately uses actual ordered native frame evidence and records actual retained frames/tokens. Stop on missing rights, nonfinite loss, incompatible collator, OOM, unexpected egress, budget exceeded, frozen params changed or checkpoint reload failure.

### Upstream demo adaptation (not executed)

```python
from sentence_transformers import SentenceTransformerTrainer, SentenceTransformerTrainingArguments
from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss
# model is a separately authorized base checkpoint loaded in BF16.
# task_name is checked against actual model.prompts; no blind rename.
args = SentenceTransformerTrainingArguments(
    output_dir="isolated-ft1-checkpoint",
    prompts={"anchor": model.prompts[task_name]},
    num_train_epochs=5, per_device_train_batch_size=1,
    learning_rate=2e-5, bf16=True, fp16=False,
    report_to="none", push_to_hub=False,
)
trainer = SentenceTransformerTrainer(
    model=model, args=args, train_dataset=authorized_train_dataset,
    loss=MultipleNegativesRankingLoss(model),
)
# After separate authority, smoke -> train -> validation -> local save/reload.
# No hub push. Do not run this snippet as a full notebook.
```

The upstream demo settings are reference starting values, not optimized VIP hyperparameters. Compare baseline and small bounded variants (e.g. lower learning rate, fewer steps or selective freeze) on validation only, predeclare search budget/seeds, early stop. Verify checkpoint includes intended encoders, no silent audio/video removal, and separate model-space fingerprint. If adaptation can be limited to query-side transform, prove compatibility with fixed candidate vectors rather than assume. For full/partial base adaptation re-embed both test candidates and queries using same checkpoint. LoRA/QLoRA generative SFT examples are not directly applicable; test actual supported EG2 trainable modules and contrastive loss.

## 5. Evaluation and success/stop criteria

Freeze independent test corpus and queries before training. Evaluate all arms over same eligible source groups with blind human labels and fixed profiles. Compare text-to-image and text-to-video separately, static and dynamic concepts, French term/English visual description/Turkish variants, broad scene/setting and negative/unknown controls, same-source leakage check. For every metric record counts, missing labels, query-level results and uncertainty. Proposed primary P@5(strict) and nDCG@10, secondary MRR/strict first hit/time to first useful result, broad-only fraction, hard-negative confusion, source diversity, modality regression, latency/memory. Recall only when denominator known. Pre-register practically meaningful improvement and noninferiority limits before test (illustrative planning discussion: +0.10 absolute P@5 on target concepts, broad-scene degradation no worse than 0.05; not accepted thresholds). Report group-bootstrap or paired uncertainty when adequate groups; exploratory if underpowered. Training loss not selection metric. Include qualitative false positives (costume/identity/angle), exact sample coverage, reviewer disagreement. No general superiority from one successful example.

If FT1 helps still images but not videos, keep it a narrow image-retrieval research candidate; do not replace video model. If dynamic FT2 fails, inspect collator/temporal limitations and stop rather than escalate training compute blindly. If base is better or regression severe, preserve negative results and original model. If measurable gain survives held-out test, assess cost of separate representation and full reindex; only then propose bounded product integration, separate Owner approval and Gate 1 decision. No trained weights in Git; local/artifact store with explicit custody, checksums, base revision, experiment config, dataset/rights digest, model card and rollback. Training and checkpoint creation do not constitute production/Gate promotion.

## 6. Future research execution packet prerequisites

Required before any execution: explicit owner decision on data source/right scope and exact cloud subset; exact model/runtime download/inference/training authorization, live CU cap and accelerator; reviewed labels or cleared smoke fixture; frozen split and rubric; separate output/checkpoint location; current spike and canonical code compatibility; approved minimal plan and test strategy. Build derived executable notebook only after those gates, with defaults fail-closed, no external publishing. Current task ends at documentation, not training.
