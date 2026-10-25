# Lane B — SigLIP2 Design/Migration Doc Assertion Inventory and Contradictions

**Lane:** B (documentation-only evidence lane)
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/siglip2-provisional-tokenizer-contract-20261025`
**Base commit (immutable):** `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (== `origin/main`, verified before work).
**Status:** read-only analysis. No model download, no authentic asset inspection, no model load, no inference, no network fetch, no provider call, no protected media, no code/test/schema change.
**Every claim below is doc-derived only.** No external/public-documentation claim is labelled `VERIFIED`; per `M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:171-182` the operational hierarchy is (1) user authorization, (2) governing repo specs/ADRs, (3) frozen local checkpoint bytes/config/runtime, (4) official upstream docs, (5) paper results, (6) third party. Per `M/21_source-receipts.yaml:201-202`, `public_main_is_runtime_identity: false` and `external_claim_is_local_measured_evidence: false`.

**Path legend** (all rows use `LEGEND:line`):
`M/` = `docs/migrations/siglip2-post-completion/`
`S/` = `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md`
`P/` = `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md`
`R/` = `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/`
Full absolute paths are resolvable as `<worktree>/<path>`.

**Provenance classes used:** `LOCAL_MEASURED` (repo-recorded measurement), `OFFICIAL_EXTERNAL` (upstream/public claim, never local proof), `HISTORICAL` (recorded past observation/receipt), `CANDIDATE_ASSUMPTION` (design/planning hypothesis not yet evidenced), `PLANNING` (implementation plan text). `NOT_OBSERVED`/`BLOCKED` are availability states, not evidence classes. Rows whose wording could not be quoted character-exactly are tagged `[paraphrase]`; everything else is a verbatim substring of the cited line.

---

## 1. Assertion inventory

### 1.1 V1 SigLIP baseline assertions

| ID | file:line | verbatim assertion | V1/V2 | provenance | topic |
|---|---|---|---|---|---|
| A01 | M/03_V1_BASELINE_SNAPSHOT.md:20 | "current text preprocessing contract: `padding=max_length`;" | V1 | LOCAL_MEASURED / HISTORICAL | padding |
| A02 | M/03_V1_BASELINE_SNAPSHOT.md:17-19 | "current embedding dimension constant: `768`;" / "current embedding dtype: `float32`;" / "current vector normalization contract: `l2`;" | V1 | LOCAL_MEASURED / HISTORICAL | normalization |
| A03 | M/03_V1_BASELINE_SNAPSHOT.md:16 | "processor digest recorded by the real local pilot: `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`;" | V1 | LOCAL_MEASURED / HISTORICAL | processor class/revision |
| A04 | M/03_V1_BASELINE_SNAPSHOT.md:58-59 | "- `TEXT_PREPROCESSING_CONTRACT = "padding=max_length"`" / "- required processor assets currently include `spiece.model`." | V1 | LOCAL_MEASURED | padding / tokenizer family |
| A05 | M/03_V1_BASELINE_SNAPSHOT.md:78-81 | "- loads `SiglipModel` and `SiglipProcessor`;" … "- uses `padding="max_length"` for text embedding calls." | V1 | HISTORICAL / LOCAL_MEASURED | processor class/revision / padding |
| A06 | M/03_V1_BASELINE_SNAPSHOT.md:122 | "- local SigLIP2 Base runtime is `NOT_OBSERVED`;" | V2 (status) | LOCAL_MEASURED (of absence) | processor class/revision |
| A07 | M/03_V1_BASELINE_SNAPSHOT.md:158 | "Tokenizer-emitted IDs, embedding-table compatibility, and semantic correctness remain `NOT_OBSERVED`." | V1 | HISTORICAL | BOS/EOS |
| A08 | M/05_model-contracts.yaml:32-35 | `contract_string: "padding=max_length"` / `lower_case: "NOT_RECORDED_IN_CURRENT_VIP_CONTRACT"` / `max_length: "NOT_RECORDED_IN_CURRENT_VIP_CONTRACT"` / `truncation: "NOT_RECORDED_IN_CURRENT_VIP_CONTRACT"` | V1 | LOCAL_MEASURED | padding / max length/truncation |
| A09 | M/05_model-contracts.yaml:37-40 | `model_class: "transformers.SiglipModel"` / `processor_class: "transformers.SiglipProcessor"` / `local_files_only: true` / `trust_remote_code: false` | V1 | LOCAL_MEASURED / HISTORICAL | processor class/revision |
| A10 | M/04_MODEL_CONTRACTS.md:29 | "current VIP contract: `padding=max_length`" (matrix cell, V1 column) | V1 | HISTORICAL | padding |
| A11 | M/04_MODEL_CONTRACTS.md:26 | "768 in current VIP contract" (embedding/hidden width, V1 column) | V1 | HISTORICAL | projection |
| A12 | M/04_MODEL_CONTRACTS.md:28 | "L2" (current VIP normalization, V1 column) | V1 | HISTORICAL | normalization |
| A13 | M/06_MODEL_COMPATIBILITY_MATRIX.md:20 | "768 → 768 expected" (embedding width, V1→V2 Base) | V1→V2 | HISTORICAL / CANDIDATE_ASSUMPTION | projection |
| A14 | M/07_MIGRATION_SURFACE_SNAPSHOT.md:87 | "direct V1 model/processor classes: **V2_BASE_CHANGE if reused**;" | V1→V2 | LOCAL_MEASURED | processor class/revision |
| A15 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:16 | "\| H003 \| Current text contract is only `padding=max_length` \|" | V1 | LOCAL_MEASURED | padding |
| A16 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:17 | "\| H004 \| Loader classes are `SiglipModel` / `SiglipProcessor` \|" | V1 | LOCAL_MEASURED | processor class/revision |
| A17 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:18 | "\| H005 \| Processor asset inventory includes V1 `spiece.model` list \|" | V1 | LOCAL_MEASURED | tokenizer family |
| A18 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:25 | "\| H012 \| Existing V1 processor digest logic may be assumed valid for SigLIP2 assets \|" | V1→V2 | CANDIDATE_ASSUMPTION | processor class/revision |
| A19 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:40-44 | "Current V1 identity stores only the contract string:" / "`padding=max_length`" / "Official SigLIP2 documentation describes a richer default text preprocessing behavior including lowercasing, fixed maximum length 64, and truncation." | V1 + V2 | LOCAL_MEASURED + OFFICIAL_EXTERNAL | padding / max length/truncation |
| A20 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:101-105 | "The current V1 implementation hashes `preprocessor_config.json`; future design should preserve equivalent attribution." | V1 | LOCAL_MEASURED | image preprocessing/resolution |
| A21 | M/11_V1_TO_V2_BASE_RUNBOOK.md:15 | "processor digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, preprocessing digest `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`, 768-D float32/L2" | V1 | HISTORICAL | processor class/revision / normalization |
| A22 | M/17_RISK_REGISTER.md:22 | "\| R003 \| V1 text preprocessing carried into SigLIP2 incompletely \| … \| V1 contract only records `padding=max_length`; SigLIP2 adds lowercase/max_length/truncation defaults \|" | V1→V2 | PLANNING | padding / max length/truncation |
| A23 | M/17_RISK_REGISTER.md:23 | "\| R004 \| Processor digest omits SigLIP2 tokenizer assets \| … \| V1 list contains `spiece.model`; SigLIP2 repositories expose `tokenizer.model` \|" | V1→V2 | PLANNING | tokenizer family |
| A24 | M/17_RISK_REGISTER.md:21 | "\| R002 \| So400m 1152-D meets hidden `768 * 4` assumptions \|" | V2 | PLANNING | projection |
| A25 | M/18_STALENESS_AND_REVERIFY_REGISTER.md:70 | "\| V1 text contract shorthand \| SNAPSHOT \| model_space.py \| V1 completion \| inspect final contract \|" | V1 | HISTORICAL | padding |

### 1.2 V2 SigLIP2 Base assertions (tokenizer / text)

| ID | file:line | verbatim assertion | V1/V2 | provenance | topic |
|---|---|---|---|---|---|
| B01 | M/04_MODEL_CONTRACTS.md:29 | "official SigLIP2 preprocessing lowercases and uses fixed padding/truncation with `max_length=64`" | V2 Base | OFFICIAL_EXTERNAL | max length/truncation / padding |
| B02 | M/04_MODEL_CONTRACTS.md:83-88 | "For SigLIP2 text inputs, the official Transformers documentation states that the processor defaults include:" / "- lowercasing;" / "- `padding="max_length"`;" / "- `max_length=64`;" / "- `truncation=True`." | V2 Base | OFFICIAL_EXTERNAL | padding / max length/truncation |
| B03 | M/04_MODEL_CONTRACTS.md:90 | "The current public checkpoint uses a compact `config.json` that omits inherited Base geometry." | V2 Base | OFFICIAL_EXTERNAL | processor class/revision |
| B04 | M/04_MODEL_CONTRACTS.md:30 | "`AutoModel` + `AutoProcessor`" (official HF loading examples, V2 column) | V2 | OFFICIAL_EXTERNAL | processor class/revision |
| B05 | M/04_MODEL_CONTRACTS.md:31-32 | "`NOT_OBSERVED` / not yet acquired" (frozen future revision, frozen future weights digest) | V2 | HISTORICAL (of absence) | processor class/revision |
| B06 | M/04_MODEL_CONTRACTS.md:163-174 | "Official SigLIP2 documentation describes FixRes as backwards compatible with SigLIP." … "- proof that the current `SiglipModel` / `SiglipProcessor` loader is the correct future SigLIP2 loader;" … "- proof that current V1 text preprocessing is sufficient for SigLIP2;" | V2 | PLANNING | processor class/revision |
| B07 | M/05_model-contracts.yaml:65-72 | `image_size: 224` / `patch_size: 16` / `embedding_dimension: 768` / `embedding_dimension_status: "OFFICIAL_DOC_DEFAULT_PLUS_OFFICIAL_EXPORT_CONFIG_CROSSCHECK_REVERIFY_FROZEN_CHECKPOINT"` / `normalization: "INTENDED_L2_REQUIRES_MIGRATION_DESIGN_CONFIRMATION"` | V2 Base | OFFICIAL_EXTERNAL + CANDIDATE_ASSUMPTION | image preprocessing/resolution / projection / normalization |
| B08 | M/05_model-contracts.yaml:73-78 | `text_preprocessing:` / `lower_case: true` / `padding: "max_length"` / `max_length: 64` / `truncation: true` / `status: "OFFICIAL_TRANSFORMERS_SIGLIP2_CONTRACT"` | V2 Base | OFFICIAL_EXTERNAL | padding / max length/truncation |
| B09 | M/05_model-contracts.yaml:80-81 | `model_class: "transformers.AutoModel"` / `processor_class: "transformers.AutoProcessor"` | V2 Base | OFFICIAL_EXTERNAL | processor class/revision |
| B10 | M/05_model-contracts.yaml:59-62 | `frozen_revision: "NOT_OBSERVED"` / `weights_sha256: "NOT_OBSERVED"` / `processor_digest: "NOT_OBSERVED"` / `local_runtime_evidence: "NOT_OBSERVED"` | V2 Base | HISTORICAL (of absence) | processor class/revision |
| B11 | M/06_MODEL_COMPATIBILITY_MATRIX.md:23 | "Official SigLIP2 examples use AutoModel/AutoProcessor" | V2 | OFFICIAL_EXTERNAL | processor class/revision |
| B12 | M/06_MODEL_COMPATIBILITY_MATRIX.md:24 | "SigLIP2 docs include lowercase, fixed length 64 and truncation" | V2 | OFFICIAL_EXTERNAL | max length/truncation |
| B13 | M/06_MODEL_COMPATIBILITY_MATRIX.md:25 | "Current V1 digest list includes V1-specific assets" | V1→V2 | PLANNING | processor class/revision |
| B14 | M/08_HARDCODE_AND_ASSUMPTION_REGISTER.md:44 | "Official SigLIP2 documentation describes a richer default text preprocessing behavior including lowercasing, fixed maximum length 64, and truncation." | V2 Base | OFFICIAL_EXTERNAL | max length/truncation |
| B15 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:107-111 | "Must represent the complete behavior relevant to embeddings, not only a partial shorthand." / "For SigLIP2 the official Transformers contract includes lowercasing plus fixed max-length padding/truncation behavior." | V2 | PLANNING | padding / max length/truncation |
| B16 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:95-99 | "The list must be derived from the acquired frozen bundle; do not assume the V1 `PROCESSOR_ASSETS` tuple is correct for SigLIP2." | V2 | PLANNING | processor class/revision |
| B17 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:43-61 | profile fields: `profile_id`, `model_id`, `family`, `frozen_revision`, `weights_sha256`, `processor_asset_names`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `fixed_resolution`, `image_size`, `patch_size`, `embedding_dim`, `dtype`, `normalization`, `loader_kind` | V2 | PLANNING | processor class/revision |
| B18 | M/11_V1_TO_V2_BASE_RUNBOOK.md:17 | "The Transformers warning's configuration-level explanation is recorded, but emitted IDs, embedding-table bounds, and text semantic correctness remain `NOT_OBSERVED`." | V1 (warning) | HISTORICAL | BOS/EOS |
| B19 | M/11_V1_TO_V2_BASE_RUNBOOK.md:19 | "V2 Base revision, checkpoint/processor/preprocessing digests, approved local root, and V2 runtime proof are `BLOCKED`" | V2 Base | HISTORICAL (of absence) | processor class/revision |
| B20 | M/11_V1_TO_V2_BASE_RUNBOOK.md:62-67 | "4. inventory required processor/tokenizer/config assets;" / "5. calculate deterministic processor digest;" / "6. calculate image-preprocessing digest;" … "9. record the exact SigLIP2 text preprocessing contract;" | V2 Base | PLANNING | processor class/revision / image preprocessing/resolution |
| B21 | M/11_V1_TO_V2_BASE_RUNBOOK.md:91-98 | "4. verify weights/processor/revision before and after runtime opening;" / "5. encode complete SigLIP2 text preprocessing;" / "8. validate image/text output width against the profile." | V2 | PLANNING | processor class/revision |
| B22 | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:53-63 | asset list "`config.json`; `model.safetensors`; `preprocessor_config.json`; `special_tokens_map.json`; `tokenizer.json`; `tokenizer.model`; `tokenizer_config.json`." / "This directly demonstrates that the current V1 fixed processor-asset list containing `spiece.model` must not be copied blindly to V2." | V2 Base | OFFICIAL_EXTERNAL | tokenizer family / processor class/revision |
| B23 | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:124-125 | "- tokenizer-related package versions actually imported;" / "- any SentencePiece dependency if actually required by the selected processor path;" | V2 | PLANNING | tokenizer family |
| B24 | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:187 | "- tokenizer implementation materially affecting preprocessing;" (version-change rule) | V2 | PLANNING | tokenizer family |
| B25 | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:222 | "Transformers, tokenizers, and SentencePiece are not installed in this test environment" | V2 (env) | LOCAL_MEASURED | tokenizer family / processor class/revision |
| B26 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:56 | "\| T023 \| V2 text preprocessing matches frozen processor contract \| Required \| Required \| Unit/integration \| exact tokenization parameters/identity \|" | V2 | PLANNING | tokenizer family |
| B27 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:57 | "\| T024 \| image preprocessing matches frozen processor contract \| Required \| Required \| Unit/integration \| exact attributable config \|" | V2 | PLANNING | image preprocessing/resolution |
| B28 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:130 | "\| T023 \| … \| V1 `padding=max_length` fixture tests passed. \| SigLIP2 token IDs, mask, lowercasing, truncation and pooling not observed. \|" | V1→V2 | LOCAL_MEASURED + HISTORICAL | BOS/EOS / attention mask / pooling |
| B29 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:131 | "\| T024 \| … \| V1 synthetic image/text path tests passed. \| V2 processor-owned image preprocessing not implemented or measured. \|" | V2 | HISTORICAL | image preprocessing/resolution |
| B30 | M/18_STALENESS_AND_REVERIFY_REGISTER.md:75 | "\| SigLIP2 text preprocessing defaults \| OFFICIAL_EXTERNAL \| Transformers docs \| before implementation \| re-fetch exact docs/version \|" | V2 | OFFICIAL_EXTERNAL | max length/truncation |
| B31 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:54 | "The V1 shorthand text contract `padding=max_length` is not sufficient as a complete SigLIP2 preprocessing identity." | V1→V2 | PLANNING (from OFFICIAL_EXTERNAL) | padding |
| B32 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:69 | "current repository uses `tokenizer.model`, not the V1 preparation pack's historical `spiece.model` filename" | V2 Base | OFFICIAL_EXTERNAL | tokenizer family |
| B33 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202 | "The refreshed Base and SO400M config pages report text vocab_size=256000; the documentation describes a 32000 Siglip2TextConfig default. Neither source establishes V1 tokenizer behavior or explains the recorded V1 warning." | V1 + V2 | OFFICIAL_EXTERNAL | vocab size |
| B34 | M/21_source-receipts.yaml:27-39 | E02 supports include "Default text preprocessing uses padding=max_length, max_length=64, truncation=True" `[paraphrase of supports list]` | V2 | OFFICIAL_EXTERNAL | padding / max length/truncation |
| B35 | M/21_source-receipts.yaml:41-53 | E03 "Current tokenizer asset filename includes tokenizer.model" `[paraphrase]`; "Public main is mutable and is not the future frozen VIP model revision." | V2 Base | OFFICIAL_EXTERNAL | tokenizer family |
| B36 | M/21_source-receipts.yaml:55-67 | E04 supports include "text vocab_size=256000." | V2 Base | OFFICIAL_EXTERNAL | vocab size |
| B37 | M/21_source-receipts.yaml:175 | "model_type siglip, text_model_type siglip_text_model, text vocab_size 256000 and transformers_version 4.49.0.dev0." | V2 Base | OFFICIAL_EXTERNAL | vocab size |
| B38 | M/21_source-receipts.yaml:200-204 | `global_conclusion:` / `public_main_is_runtime_identity: false` / `external_claim_is_local_measured_evidence: false` / `v2_design_change_supported: false` / `v1_token_warning_explained: false` | V1 + V2 | HISTORICAL | BOS/EOS |
| B39 | S/2026-10-09-vip-v2-siglip2-integration-design.md:69 | "processor identity, actual image preprocessing contract/digest, complete text normalization/lowercasing, pad direction/ID, truncation, max length, attention mask, pooling/special token contract;" | V2 | PLANNING | padding / attention mask / pooling |
| B40 | S/:112 | "SO400M's current diagnostic uses padding=max_length, max_length=64, truncation=True, right padding, explicit attention_mask, but reported BOS/EOS IDs **49406/49407** exceed tokenizer vocabulary range **0..31999**. Model embedding vocabulary may differ; mere non-crash is insufficient." | V2 (SO400M) | HISTORICAL | BOS/EOS / padding / attention mask |
| B41 | S/:114 | "verify pad/bos/eos semantics, special-token placement, attention-mask and **final-sequence-position pooling** against a supported/reference path" | V2 | PLANNING | pooling / BOS/EOS / attention mask |
| B42 | S/:145 | "complete SigLIP2 contract recorded and hashed, lowercasing/truncation/padding/mask/pooling checked, warning root cause explained or explicitly risk-gated" | V2 | PLANNING | tokenizer family / pooling |
| B43 | P/:74 | "`ModelProfile` frozen dataclass (profile_id, upstream model ID/revision, asset identities, image/text contract, width, output dtype, device/backend/precision identity)" | V2 | PLANNING | processor class/revision |
| B44 | P/:126 | "Keep exact selected profile width, float32/L2 outputs, image preprocessing owned by processor, exact token IDs/mask/truncation/pad/pooling identity" | V2 Base | PLANNING | attention mask / pooling / padding |
| B45 | P/:128 | "`test_siglip2_text_special_token_contract_rejects_inconsistent_ids`, `test_siglip2_mask_pad_truncation_pooling_contract`" | V2 | PLANNING | BOS/EOS / attention mask |
| B46 | P/:131 | "Explicitly record tokenizer BOS/EOS 49406/49407 warning discrepancy as unresolved until reference evidence proves behavior; do not claim semantic correctness from numerical test." | V1→V2 | PLANNING | BOS/EOS |
| B47 | P/:188 | "independently explain BOS/EOS 49406/49407 vs tokenizer 0..31999, pad/mask and final-sequence-position pooling behavior; require reference test before treating retrieval semantics as verified. If uncertain, stop at `NOT_VERIFIED`." | V1→V2 | PLANNING | BOS/EOS / pooling |
| B48 | R/step10-step12-assessment.md:18 | "The Transformers token-ID warning is explained as a configuration-field mismatch warning from the recorded loading session; the exact validator, emitted token IDs, embedding-table size, and semantic effect remain `NOT_OBSERVED`." | V1 | HISTORICAL | BOS/EOS |
| B49 | R/step10-step12-assessment.md:28 | "exact token IDs, vocabulary/config and embedding table, padding/truncation, masks, special-token placement, pooling, and paired image/text correspondence" | V2 | PLANNING | tokenizer family / pooling |
| B50 | R/owner-review-packet.md:34 | "The Transformers warning's configuration-level cause is understood, but emitted IDs, embedding-table row count, and semantic validity are `NOT_OBSERVED`." | V1 | HISTORICAL | BOS/EOS |

### 1.3 V2 SigLIP2 image preprocessing / resolution assertions

| ID | file:line | verbatim assertion | V1/V2 | provenance | topic |
|---|---|---|---|---|---|
| C01 | M/04_MODEL_CONTRACTS.md:75-79 | "- image size 224 × 224;" / "- normalization enabled;" / "- resize enabled;" / "- image mean `[0.5, 0.5, 0.5]`;" / "- image std `[0.5, 0.5, 0.5]`." | V2 Base | OFFICIAL_EXTERNAL | image preprocessing/resolution |
| C02 | M/04_MODEL_CONTRACTS.md:24 | "224 × 224" (V2 Base) / "384 × 384" (V2 So400m) | V2 | OFFICIAL_EXTERNAL | image preprocessing/resolution |
| C03 | M/05_model-contracts.yaml:69 | `image_size_status: "OFFICIAL_PREPROCESSOR_CONFIG_224_REVERIFY_FROZEN_CHECKPOINT"` | V2 Base | OFFICIAL_EXTERNAL | image preprocessing/resolution |
| C04 | M/06_MODEL_COMPATIBILITY_MATRIX.md:16-17 | image size "224 → 224 \| **224 → 384**"; patch "16 → 16 \| **16 → 14**" `[paraphrase of row cells]` | V2 | PLANNING | image preprocessing/resolution |
| C05 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:121-123 | "| V1 Base \| 224 \| 16 \| 768 \|" / "| V2 Base \| 224 \| 16 \| 768 expected; verify frozen checkpoint \|" / "| V2 So400m \| 384 \| 14 \| 1152 \|" | V2 | PLANNING | image preprocessing/resolution / projection |
| C06 | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:36-44 | "4. inventory/hash processor assets;" / "5. hash image preprocessing;" … "7. confirm 384 image size;" / "8. confirm patch size 14;" / "9. confirm 1152-dimensional retrieval output;" | V2 So400M | PLANNING | image preprocessing/resolution / projection |
| C07 | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:88-92 | "expected fixed input size 384 × 384;" / "processor digest/asset inventory matches the frozen bundle;" / "preprocessing identity differs appropriately from V2 Base;" / "no manual resize path bypasses the processor contract." | V2 So400M | PLANNING | image preprocessing/resolution |
| C08 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:151-154 | "fixed image preprocessing size 224 × 224;" / "normalization and rescaling are enabled;" / "image mean/std are each `[0.5, 0.5, 0.5]`;" / "the current public processor asset identifies `SiglipImageProcessor` / `SiglipProcessor`." | V2 Base | OFFICIAL_EXTERNAL | image preprocessing/resolution / processor class/revision |
| C09 | M/21_source-receipts.yaml:128-131 | "Image preprocessing size is 224x224." / "Normalization and rescaling are enabled." / "Image mean and std are each [0.5, 0.5, 0.5]." / "Current public processor metadata identifies SiglipImageProcessor / SiglipProcessor." | V2 Base | OFFICIAL_EXTERNAL | image preprocessing/resolution |
| C10 | M/21_source-receipts.yaml:195 | "224 sizing, resize/rescale, normalization and 0.5 mean/std remain; rescale factor is 1/255." | V2 Base | OFFICIAL_EXTERNAL | image preprocessing/resolution |
| C11 | M/18_STALENESS_AND_REVERIFY_REGISTER.md:74 | "\| SigLIP2 Base upstream file inventory \| OFFICIAL_EXTERNAL \| HF repo \| before acquisition \| re-fetch \|" | V2 Base | OFFICIAL_EXTERNAL | processor class/revision |
| C12 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:131 | "V2 processor-owned image preprocessing not implemented or measured." `[from T024 status row at :131]` | V2 | HISTORICAL | image preprocessing/resolution |

### 1.4 V2 SO400M geometry / projection / vocab / normalization assertions

| ID | file:line | verbatim assertion | V1/V2 | provenance | topic |
|---|---|---|---|---|---|
| D01 | M/04_MODEL_CONTRACTS.md:116-129 | "The official checkpoint `config.json` records:" … "- text projection size: 1152;" / "- text vocabulary size: 256000;" / "- vision image size: 384;" / "- vision patch size: 14." | V2 So400m | OFFICIAL_EXTERNAL | projection / vocab size / image preprocessing/resolution |
| D02 | M/04_MODEL_CONTRACTS.md:122-123 | "- text projection size: 1152;" / "- text vocabulary size: 256000;" | V2 So400m | OFFICIAL_EXTERNAL | projection / vocab size |
| D03 | M/05_model-contracts.yaml:112-127 | `image_size: 384` / `patch_size: 14` / `embedding_dimension: 1152` / `text_hidden_size: 1152` / `text_projection_size: 1152` / `text_vocab_size: 256000` / `normalization: "INTENDED_L2_REQUIRES_MIGRATION_DESIGN_CONFIRMATION"` | V2 So400m | OFFICIAL_EXTERNAL + CANDIDATE_ASSUMPTION | projection / vocab size / normalization |
| D04 | M/05_model-contracts.yaml:128-133 | `text_preprocessing:` / `lower_case: true` / `padding: "max_length"` / `max_length: 64` / `truncation: true` / `status: "OFFICIAL_TRANSFORMERS_SIGLIP2_CONTRACT"` | V2 So400m | OFFICIAL_EXTERNAL | padding / max length/truncation |
| D05 | M/05_model-contracts.yaml:135-136 | `model_class: "transformers.AutoModel"` / `processor_class: "transformers.AutoProcessor"` | V2 So400m | OFFICIAL_EXTERNAL | processor class/revision |
| D06 | M/05_model-contracts.yaml:107-110 | `frozen_revision: "NOT_OBSERVED"` / `weights_sha256: "NOT_OBSERVED"` / `processor_digest: "NOT_OBSERVED"` / `local_runtime_evidence: "NOT_OBSERVED"` | V2 So400m | HISTORICAL (of absence) | processor class/revision |
| D07 | M/06_MODEL_COMPATIBILITY_MATRIX.md:20 | "**768 → 1152**" | V2 So400m | PLANNING | projection |
| D08 | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:13 | "V2 Base is also expected to be 768-D but must have a distinct frozen identity and index. SO400M is the separate 1152-D profile." | V2 | PLANNING | projection |
| D09 | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:15 | "`google/siglip2-so400m-patch14-384`, pinned source revision `c65677ac77ca25276518923f7c58cbf5d81ea602`, checkpoint SHA-256 `9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2`, 384-pixel input, patch size 14, and 1152-D output." | V2 So400m | PLANNING | projection / image preprocessing/resolution |
| D10 | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:17 | "current public SO400M config reports vocabulary size 256000, while the historical warning reported 0..31999. Exact checkpoint tokenizer output, special-token mapping, attention mask, pooling position, and text embedding-table size remain unobserved." | V2 So400m | HISTORICAL | vocab size / BOS/EOS / attention mask / pooling |
| D11 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:116 | "- text vocabulary 256000." | V2 So400m | OFFICIAL_EXTERNAL | vocab size |
| D12 | M/21_source-receipts.yaml:95 | "text vocab_size=256000." | V2 So400m | OFFICIAL_EXTERNAL | vocab size |
| D13 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:143-152 | "row_width_bytes = embedding_dim * bytes_per_element(dtype)" … "- 768-D → 3072 bytes;" / "- 1152-D → 4608 bytes." | V1 + V2 | PLANNING | projection |
| D14 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:43-44 | "\| T010 \| … width equals profile width …"; "\| T011 \| … row width … 3072/4608 …" `[paraphrase]` | V2 | PLANNING | projection |
| D15 | S/:20 | "normalized **1152-D float32 output**" / "**Q8 runtime NOT_VERIFIED.**" | V2 So400m | HISTORICAL / PLANNING | projection / normalization |
| D16 | S/:21 | "Finite normalized embeddings do **not** prove correct text semantics; BOS/EOS tokenizer warning remains unresolved." | V2 So400m | HISTORICAL | BOS/EOS |
| D17 | P/:25 | "Float32/L2 index values only, with precisely **3072 bytes per 768-D row** and **4608 bytes per 1152-D row**." | V1 + V2 | PLANNING | projection / normalization |
| D18 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:189-197 | "- local path must be explicit;" / "- weights/revision/processor bytes validated before runtime use;" / "- remote fallback prohibited;" / "`trust_remote_code=False`" / "- requested MPS must not silently fall back to CPU;" / "- session output width must equal profile width;" | V2 | PLANNING | processor class/revision |

---

## 2. Contradiction register

| ID | Assertion 1 (citation) | Assertion 2 (citation) | Exact incompatibility |
|---|---|---|---|
| X01 | M/04_MODEL_CONTRACTS.md:83-88: "the official Transformers documentation states that the processor defaults include: … `max_length=64`; `truncation=True`" | M/21_source-receipts.yaml:167: "Siglip2TextConfig defaults are not checkpoint-specific." | The docs simultaneously treat the 64/truncation defaults as the V2 contract value (`05_model-contracts.yaml:73-78` labels them `status: "OFFICIAL_TRANSFORMERS_SIGLIP2_CONTRACT"`) and admit they are library class defaults, not the frozen checkpoint's `tokenizer_config.json` values. No record ever reads the checkpoint's own `max_length`/`truncation` fields. |
| X02 | M/04_MODEL_CONTRACTS.md:123; M/05_model-contracts.yaml:121; M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:83,116: "text vocabulary size is 256000" | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202: "the documentation describes a 32000 Siglip2TextConfig default"; S/:112 and M/12_V2_BASE_TO_SO400M_RUNBOOK.md:17: "tokenizer vocabulary range **0..31999**" | Three mutually exclusive vocabulary sizes are in play (256000 checkpoint config, 32000 class default, 0..31999 warning range). No record assigns a measured vocab size to either frozen tokenizer asset (`tokenizer.model`, `tokenizer.json`), and no record states which of the three the 49406/49407 IDs were validated against. |
| X03 | S/:112: "reported BOS/EOS IDs **49406/49407** exceed tokenizer vocabulary range **0..31999**" | M/12_V2_BASE_TO_SO400M_RUNBOOK.md:17: "The shared BOS/EOS warning does not establish a shared cause: current public SO400M config reports vocabulary size 256000, while the historical warning reported 0..31999." | 49406/49407 cannot be emitted by a tokenizer whose vocabulary is 0..31999, so the recorded pair (IDs, range) describes two different tokenizer/config objects in one sentence. The docs never state whether the IDs came from the tokenizer and the range from the model config, or vice versa — i.e. the "shared cause" is not only unestablished, the two numbers are incompatible under one tokenizer. |
| X04 | R/step10-step12-assessment.md:18: "The Transformers token-ID warning is explained as a configuration-field mismatch warning from the recorded loading session" | M/21_source-receipts.yaml:204: `v1_token_warning_explained: false`; R/owner-review-packet.md:34: "configuration-level cause is understood" but "emitted IDs … NOT_OBSERVED"; M/12…:17: "does not establish a shared cause" | Four records give three different statuses for the same warning: explained-as-config-mismatch, cause-understood-but-unobserved, and not-explainable/not-shared. No record is authoritative over the others, and `v1_token_warning_explained: false` directly contradicts "is explained". |
| X05 | S/:112: warning is located in "SO400M's current diagnostic" (V2 SO400M) | M/11_V1_TO_V2_BASE_RUNBOOK.md:17, R/step10:18, M/21:204: the same warning is called "The Transformers warning"/"The Transformers token-ID warning"/"the recorded V1 warning" (V1/Base) | The warning is attributed to two different model sessions/checkpoints by different records; no document records which session actually emitted it, so V1 and V2 SO400M provenance is conflated (see §3). |
| X06 | S/:69: profile must include "pad direction/ID, truncation, max length, attention mask, pooling/special token contract" | M/10_TARGET_MODEL_PROFILE_DESIGN.md:43-61: proposed `ModelProfile` has only `text_preprocessing_contract` (one blob) and no pad-ID, pad-direction, attention-mask, pooling or special-token fields | The two design docs specify incompatible profile schemas. A single opaque `text_preprocessing_contract` string cannot represent the fields S/:69 (and P/:126 "exact token IDs/mask/truncation/pad/pooling identity") require, so the "complete contract" cannot be validated field-by-field as designed. |
| X07 | M/05_model-contracts.yaml:73-78: V2 Base `text_preprocessing` fields with `status: "OFFICIAL_TRANSFORMERS_SIGLIP2_CONTRACT"` | M/05_model-contracts.yaml:128-133: V2 SO400M has byte-identical text-preprocessing values and the same status, but the SO400M evidence receipts are only `E02`, `E05`, `E06` (`:102-105`) and no SO400M-specific preprocessing source exists in 20/21 | SO400M text preprocessing is asserted as an official contract without any SO400M-specific receipt; it is a V2-Base fact replicated to SO400M (see §3 X09). |
| X08 | M/04_MODEL_CONTRACTS.md:29: "same SigLIP2 preprocessing family" (SO400M text preprocessing) | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:145-156 (E09) documents mean/std/rescale for `siglip2-base-patch16-224` only; no SO400M preprocessor source exists; M/12…:90 requires "preprocessing identity differs appropriately from V2 Base" | The matrix claims SO400M preprocessing is the "same family" while the runbook requires it to differ; the only concrete image-preprocessing evidence is Base-only, so "same family" is an unevidenced extension. |
| X09 | M/05_model-contracts.yaml:68: `embedding_dimension_status: "OFFICIAL_DOC_DEFAULT_PLUS_OFFICIAL_EXPORT_CONFIG_CROSSCHECK_REVERIFY_FROZEN_CHECKPOINT"` | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202: "The public SigLIP2 documentation's class defaults are not a substitute for serialized checkpoint configuration." | The status string advertises a cross-check that the same evidence pack says cannot substitute for the frozen checkpoint; the V2 Base 768 width rests on class defaults + an ONNX export config (`04:90`), not the checkpoint's `text_projection_size`. |
| X10 | M/14_TEST_AND_ACCEPTANCE_MATRIX.md:130: "V1 `padding=max_length` fixture tests passed." | Same row, same line: "SigLIP2 token IDs, mask, lowercasing, truncation and pooling not observed."; M/11…:17: emitted IDs "remain `NOT_OBSERVED`" | T023 is marked "Required" and its state cell begins with a "passed" claim for a V1 fixture that the same cell says does not establish any SigLIP2 tokenizer contract. The status conflates V1 fixture pass with V2 contract evidence. |
| X11 | M/21_source-receipts.yaml:203: `v2_design_change_supported: false` | R/step10-step12-assessment.md (Step 12) and M/18_STALENESS_AND_REVERIFY_REGISTER.md:140-141: refresh disposition `PASS_RETAIN_DESIGN_RECOMMENDATION`, "tokenizer semantic uncertainty and the overall `NO_GO_BLOCKED` disposition remain" | Global receipt says the external evidence does not support a v2 design change while the refresh disposition retains the design as recommended. Both may be intended (evidence insufficient / design retained anyway), but the docs never reconcile the two, so a reader cannot tell whether the design is evidence-supported. |
| X12 | M/18_STALENESS_AND_REVERIFY_REGISTER.md:70: "V1 text contract shorthand | SNAPSHOT | model_space.py" | M/03_V1_BASELINE_SNAPSHOT.md:20 / M/05_model-contracts.yaml:32: the shorthand is recorded as the V1 *contract* (LOCAL_MEASURED), not merely a snapshot of one file | The same V1 text identity is classified as a code snapshot (driftable) in one register and as the measured V1 contract in another. This matters because the contract is the thing SigLIP2 must differ from. |
| X13 | M/17_RISK_REGISTER.md:22: mitigation "freeze full SigLIP2 contract and bind to semantic identity" | S/:69 vs M/10:43-61 (see X06) | The mitigation is undefined: no document defines the field set of "full SigLIP2 contract", and the only two candidate schemas disagree. |
| X14 | M/03_V1_BASELINE_SNAPSHOT.md:58-59: "`TEXT_PREPROCESSING_CONTRACT = "padding=max_length"`" / "required processor assets currently include `spiece.model`" | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:53-63: V2 Base asset list includes `tokenizer.model` and the doc says the V1 `spiece.model` list "must not be copied blindly to V2" | Both files describe a tokenizer asset named `*.model` (SentencePiece container) but no record states whether `spiece.model` and `tokenizer.model` are the same asset under different names, the same format/different vocabulary, or different formats. The V1→V2 tokenizer-family question is therefore open, not answered. |

---

## 3. V1/V2 conflation register

| ID | location | conflation | why it matters |
|---|---|---|---|
| Y01 | S/:112 | A SO400M diagnostic observation ("SO400M's current diagnostic uses …") is immediately paired with a 0..31999 vocabulary range that no SO400M source in 20/21 supports (SO400M config is recorded as vocab 256000 at `M/04:123`, `M/20:116`). | A V2-SO400M runtime claim and a 32k-config range are fused in one sentence; the sentence is the single most-cited tokenizer evidence in the whole doc set. |
| Y02 | S/:112 vs M/11:17 / R/step10:18 | The same warning is labelled "SO400M's current diagnostic" in the spec and "The Transformers warning"/"the recorded V1 warning" in 11/21/step10. | V1-baseline warning vs V2-SO400M warning cannot both be true for one warning; provenance of the 49406/49407 observation is undecided. |
| Y03 | M/04_MODEL_CONTRACTS.md:29 | Matrix cell for V2 So400m says "same SigLIP2 preprocessing family", extending a Base-derived statement to SO400M. | No SO400M-specific text-preprocessing receipt exists (`M/05:102-105` lists E02/E05/E06 only). |
| Y04 | M/06_MODEL_COMPATIBILITY_MATRIX.md:24 | "same SigLIP2 family" in the SO400M column for text preprocessing. | Same as Y03; matrix hides the missing SO400M receipt. |
| Y05 | M/13_DEPENDENCY_RUNTIME_COMPATIBILITY.md:53-63 | The upstream asset list is demonstrated for `google/siglip2-base-patch16-224` only, yet it is the only asset inventory in the doc set and `M/11:62` / `M/12:39` require "inventory required processor/tokenizer/config assets" for both profiles. | SO400M asset inventory does not exist anywhere; the Base list is the de-facto (uncited) SO400M list. |
| Y06 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:145-156 + M/21_source-receipts.yaml:122-133 | E09 mean/std/rescale are Base-only, but `M/04:29` and `M/05:128-133` carry "same SigLIP2 preprocessing family" / identical values to SO400M. | SO400M image mean/std/rescale are asserted nowhere and implied everywhere. |
| Y07 | M/10_TARGET_MODEL_PROFILE_DESIGN.md:119-123 | The geometry table mixes a measured V1 row (224/16/768) with a candidate V2 Base row ("768 expected; verify frozen checkpoint") and a source-config So400M row (384/14/1152) inside one "profile" table. | Readers cannot tell which cells are frozen facts and which are expectations; the table is quoted downstream (`14` T010/T011) as if it were a single contract. |
| Y08 | M/03_V1_BASELINE_SNAPSHOT.md:58-59 vs M/13:53-63 | V1 `spiece.model` asset is recorded next to V2 `tokenizer.model` with no statement of relationship. | Any "same tokenizer family" inference is unsupported; SigLIP1 vs SigLIP2 tokenizer identity is exactly the unresolved question. |
| Y09 | M/02 / `M/03:122-124` statuses | "local SigLIP2 Base runtime is `NOT_OBSERVED`" and "local SigLIP2 So400m runtime is `NOT_OBSERVED`" sit beside V1 *measured* runtime facts; the V1 warning is described as if it were evidence about SigLIP2 runtime. | A V1-session warning is used as a V2 blocker without a record showing the same tokenizer/config pair in V2. |
| Y10 | M/17_RISK_REGISTER.md:22-23 | R003/R004 frame V1 preprocessing and V1 asset list as the active inputs ("carried into", "omits") while the docs simultaneously state V1 contract is incomplete and V2 assets were never inspected. | The risk register models V1-copy risk accurately but the same framing is later cited as if V2 contract values were known. |
| Y11 | M/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:171-182 + M/21:201-202 | Evidence-hierarchy discipline is stated correctly (external ≠ measured), but `M/05:78` assigns the external doc default the status `OFFICIAL_TRANSFORMERS_SIGLIP2_CONTRACT` inside a frozen-contract record. | Class-promotion: an OFFICIAL_EXTERNAL statement becomes a contract field value without an intervening acquisition/measurement step. |

---

## 4. Per-profile contract candidate fields (DOC-DERIVED CANDIDATE, NOT VERIFIED)

Every value below is what the docs currently *imply*. Nothing here is measured on authentic bytes. `NOT_RECORDED` = no repository record states the field for that profile.

### 4.1 `google/siglip2-base-patch16-224` — DOC-DERIVED CANDIDATE, NOT VERIFIED

| Field | Doc-implied candidate value | Citations | Class of the implication |
|---|---|---|---|
| tokenizer family/implementation | `tokenizer.model` (SentencePiece-style asset filename); family never named; `tokenizer.json` also listed | M/13:53-63; M/20:69 | OFFICIAL_EXTERNAL (filename only) |
| vocab size | 256000 (public main config) vs 32000 (class default) — unresolved | M/04:123; M/20:83,202; M/21:63 | OFFICIAL_EXTERNAL, contradictory |
| pad token ID | NOT_RECORDED | — | — |
| padding side/direction | NOT_RECORDED (V1 diagnostic used "right padding" but only for SO400M, S/:112) | S/:112 | HISTORICAL, other profile |
| attention mask | NOT_RECORDED as a contract value (only "explicit attention_mask" in a diagnostic) | S/:112; M/14:130 | HISTORICAL |
| BOS/EOS IDs | NOT_RECORDED / unestablished (49406/49407 appear only in warning text) | S/:112; P/:131; M/12:17 | HISTORICAL, provenance unassigned |
| max length | 64 (processor doc default) | M/04:87; M/05:76 | OFFICIAL_EXTERNAL |
| truncation | True (processor doc default) | M/04:88; M/05:77 | OFFICIAL_EXTERNAL |
| lowercasing | True (processor doc default) | M/04:85; M/05:74 | OFFICIAL_EXTERNAL |
| pooling | "final-sequence-position pooling" as a *verification target* only | S/:114; P/:188; M/14:130 | PLANNING, not a recorded value |
| output normalization | L2 intended, "INTENDED_L2_REQUIRES_MIGRATION_DESIGN_CONFIRMATION" | M/05:72; M/04:28 | CANDIDATE_ASSUMPTION |
| embedding/projection width | 768 expected (doc default + ONNX export cross-check) | M/04:26,90; M/05:67-68 | OFFICIAL_EXTERNAL + CANDIDATE_ASSUMPTION |
| image size / resolution | 224 × 224 fixed | M/04:24,75; M/05:65 | OFFICIAL_EXTERNAL |
| patch size | 16 | M/04:25; M/05:66 | OFFICIAL_EXTERNAL |
| image mean | `[0.5, 0.5, 0.5]` | M/04:78; M/20:152 | OFFICIAL_EXTERNAL |
| image std | `[0.5, 0.5, 0.5]` | M/04:79; M/20:152 | OFFICIAL_EXTERNAL |
| rescale factor | 1/255 | M/21:195 | OFFICIAL_EXTERNAL |
| resize/normalization enable flags | resize enabled; normalization enabled | M/04:76-77 | OFFICIAL_EXTERNAL |
| interpolation / crop / antialias | NOT_RECORDED | — | — |
| processor class | `AutoProcessor` / `AutoModel` (official loading example, not the VIP runtime class) | M/04:30; M/05:80-81; M/06:23 | OFFICIAL_EXTERNAL |
| processor revision / tokenizer asset digest | NOT_OBSERVED / BLOCKED | M/05:59-62; M/11:19 | HISTORICAL (absence) |
| loader kind | `AutoModel`/`AutoProcessor`, `local_files_only=True`, `trust_remote_code=False` required | M/05:80-81; M/10:189-197 | PLANNING |

### 4.2 `google/siglip2-so400m-patch14-384` — DOC-DERIVED CANDIDATE, NOT VERIFIED

| Field | Doc-implied candidate value | Citations | Class of the implication |
|---|---|---|---|
| tokenizer family/implementation | NOT_RECORDED (no SO400M asset inventory exists) | M/13:53-63 is Base-only; M/05:102-105 receipts E02/E05/E06 | — |
| vocab size | 256000 (SO400M public config) | M/04:123; M/05:121; M/20:116; M/21:95 | OFFICIAL_EXTERNAL |
| pad token ID | NOT_RECORDED | — | — |
| padding side/direction | "right padding" only as a diagnostic observation | S/:112 | HISTORICAL |
| attention mask | NOT_RECORDED as a value ("explicit attention_mask" diagnostic only) | S/:112; M/12:17 | HISTORICAL |
| BOS/EOS IDs | NOT_RECORDED; warning IDs unassigned | S/:112; M/12:17 | HISTORICAL |
| max length / truncation / lowercasing | 64 / True / True — copied from Base row, no SO400M receipt | M/05:128-133; M/04:29 | CANDIDATE_ASSUMPTION (mis-classed as OFFICIAL) |
| pooling | NOT_RECORDED; "pooling position … unobserved" | M/12:17; S/:114 | HISTORICAL |
| output normalization | L2 intended | M/05:127 | CANDIDATE_ASSUMPTION |
| text projection width | 1152 | M/04:122; M/05:120 | OFFICIAL_EXTERNAL |
| retrieval width | 1152 | M/04:123-125; M/12:15 | OFFICIAL_EXTERNAL + PLANNING pin |
| image size / resolution | 384 × 384 fixed | M/04:24,125; M/12:15 | OFFICIAL_EXTERNAL |
| patch size | 14 | M/04:129; M/12:15 | OFFICIAL_EXTERNAL |
| image mean / std / rescale | NOT_RECORDED for SO400M (only Base E09; "same SigLIP2 preprocessing family" implied) | M/04:29; M/20:145-156 | CANDIDATE_ASSUMPTION |
| processor class | `AutoProcessor`/`AutoModel` (loading example) | M/05:135-136; M/06:23 | OFFICIAL_EXTERNAL |
| revision / weights SHA-256 | Pinned *planning* revision `c65677ac77ca25276518923f7c58cbf5d81ea602` and checkpoint SHA-256 `9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2`; local `frozen_revision: "NOT_OBSERVED"` | M/12:15; M/05:107-110 | PLANNING pin / HISTORICAL absence |
| processor digest | NOT_OBSERVED | M/05:109 | HISTORICAL (absence) |
| loader kind | `AutoModel`/`AutoProcessor`, local-only, no CPU fallback | M/05:135-136; M/10:189-197; P/:170-177 | PLANNING |

---

## 5. What the docs never state

Fields required for a complete tokenizer/processor/pooling contract that **no repository record addresses** (verified by reading 03–14, 17–22, S, P, R):

1. **Which tokenizer implementation/family** each SigLIP2 profile uses (SentencePiece vs HF `tokenizers`; whether `tokenizer.model` is the same artifact class as V1 `spiece.model`). M/13:53-63 names files only.
2. **A measured vocabulary size** for either frozen tokenizer asset. Every 256000/32000/0..31999 number is external or a warning string.
3. **`pad_token_id`** (value, and whether padding uses a real token or a masked dummy).
4. **Padding side/direction as a contract field.** Only the SO400M diagnostic mentions "right padding" (S/:112); it is absent from 03/04/05/10/11/12.
5. **BOS/EOS token IDs with assigned provenance**, and the resolved meaning of the 49406/49407 vs 0..31999 warning. M/21:204 records `v1_token_warning_explained: false`.
6. **`special_tokens_map.json` / `tokenizer_config.json` contents.** M/13:53-63 lists filenames; contents are never recorded.
7. **Attention-mask construction** (which positions are masked, whether max-length pad positions are masked).
8. **Pooling as a recorded fact.** Only "verify … final-sequence-position pooling" (S/:114, P/:188) appears; no document states the mechanism as the checkpoint's behavior.
9. **Whether the processor or the caller applies padding/truncation/lowercasing** for SigLIP2 (V1 is caller-side `padding="max_length"`; S/:114 requires an "explicit attention_mask", implying caller-side handling, but no record decides it).
10. **Image interpolation, antialias, `do_center_crop`, and resize method** for either profile.
11. **SO400M image mean/std/rescale** (Base-only E09; no SO400M preprocessor source).
12. **A processor/tokenizer library version pin** for the frozen SigLIP2 bundles. `transformers_version: 4.49.0.dev0` (M/20:85, M/21:175) is checkpoint metadata, not the VIP runtime; M/13:112-134 requires a runtime receipt that does not yet exist.
13. **Definition of the SigLIP2 `image_preprocessing_digest`** (V1 hashes `preprocessor_config.json`, M/10:105; the SigLIP2 digest asset set is `unresolved_until_authorized_acquisition`, M/05:140-149).
14. **A SO400M processor asset inventory** of any kind.
15. **Text embedding-table row count / matrix shape** for either profile ("embedding-table row count … NOT_OBSERVED", R/owner-review:34; "text embedding-table size remain unobserved", M/12:17).
16. **Base text projection width** (SO400M records 1152 at M/04:122; Base records only hidden width 768 from a doc default).
17. **The frozen checkpoint's own `max_length`** (only the 64 processor default).
18. **The exact inputs to the V2 semantic-space identity**: S/:69 lists fields, M/10:43-61 supplies one blob, P/:73 lists "image/text contract"; no record says which tokenizer fields are hashed into `SemanticSpace`.
19. **Tokenizer asset digest as a first-class profile field.** M/10:43-61 has `processor_digest` but no separate tokenizer digest; M/13:133 folds it into "processor/tokenizer asset inventory and digest".
20. **Whether `SiglipImageProcessor`/`SiglipProcessor` (public metadata) is the class the frozen bundle will load**, vs `AutoProcessor` resolving to a different class/version.
21. **A pass/fail threshold for the "paired image/text correspondence" check** (S/:114, S/:145) — no fixture, query set, or similarity threshold is defined.
22. **Which specific tokenizer/config object produced 49406/49407** (session, checkpoint, revision, asset hash).

---

## 6. Fail-closed acceptance checks in the docs

### 6.1 Already specified (deterministic or explicitly blocking)

| Check | Citation | Strength |
|---|---|---|
| Tokenizer special-token inconsistency must be rejected: `test_siglip2_text_special_token_contract_rejects_inconsistent_ids` | P/:128, P/:37 ("must fail validation even if a vector has unit norm") | Named test, fail-closed |
| Mask/pad/truncation/pooling contract test: `test_siglip2_mask_pad_truncation_pooling_contract` | P/:128 | Named test |
| Reject mutable/wrong model bundle; disallow remote/remote-code: `test_siglip2_rejects_mutable_or_wrong_model_bundle`, `test_siglip2_disallows_remote_or_remote_code` | P/:128; M/10:189-197; M/05:80-81 | Named tests |
| Record the 49406/49407 discrepancy as unresolved until reference evidence proves behavior; do not claim semantic correctness from numeric tests | P/:131; M/11:17; M/12:17 | Explicit prohibition |
| If BOS/EOS/token semantics unresolved, disposition `BLOCKED_SEMANTIC_CORRECTNESS`, not PASS | P/:162 | Named disposition |
| If uncertain about tokenizer semantics, stop at `NOT_VERIFIED` | P/:188 | Named disposition |
| T023 "V2 text preprocessing matches frozen processor contract" required for both profiles | M/14:56 | Gate row, no expected values |
| T024 "image preprocessing matches frozen processor contract" required for both profiles | M/14:57 | Gate row |
| T025 "local model identity is revalidated after open" (mutation fails closed) | M/14:58 | Gate row |
| V2 Base gate: "full SigLIP2 preprocessing contract is attributable" | M/14:61-80 (item 4) | Gate item |
| SO400M gate: profile records 384/patch14/1152 from frozen checkpoint; no generic path stays coupled to `768 * 4` | M/14:82-98 (items 3,5) | Gate items |
| Fail closed on semantic mismatch; do not rewrite IDs/padding/pooling/scores by intuition | S/:114 | Prohibition |
| Semantic-correctness gate row: "BOS/EOS issue is explained and bounded tests prove semantics, or failures need new design" | S/:131 | Gate row |
| Tokenizer acceptance: complete contract recorded and hashed; lowercasing/truncation/padding/mask/pooling checked; warning root cause explained or explicitly risk-gated; matched image/text test (not norm alone) | S/:145 | Gate paragraph |
| Weights/revision/processor validated before runtime use; remote fallback prohibited; MPS must not silently fall back; output width must equal profile width | M/10:189-197 | Contract requirements |
| Probes: load with `local_files_only=True`, remote-code trust disabled, assets resolve locally; widths/finite/L2 outputs | M/13:140-160 `[paraphrase]` | Probe definitions |
| Preserve the existing fail-closed semantic-validation gate; do not rewrite token IDs by inference | M/12:17 | Prohibition |
| No cross-space vector/score reuse (A5/A6) | M/22:56-60, M/22:64-72 | Design prohibition |

### 6.2 Named but unspecified (no defined pass condition or evidence value)

| Named check | Where | What is missing |
|---|---|---|
| "complete SigLIP2 preprocessing contract" | S/:145; M/11:67 | Field schema; X06 shows the two design docs disagree. No record defines what "complete" hashes. |
| "exact tokenization parameters/identity" | M/14:56 | Expected values; the row is "Required" but has no assertion set. |
| "reference test" / "supported/reference path" | S/:114; P/:188 | No reference implementation, revision, or fixture is pinned; no authorization exists to fetch one. |
| "warning root cause explained or explicitly risk-gated" | S/:145 | No risk-gate record or owner; `v1_token_warning_explained: false` (M/21:204) means the gate cannot currently pass. |
| "paired image/text correspondence" | S/:114, S/:145; P/:161 `[paraphrase "proven paired text/image reference behavior"]` | No query/image pair, threshold, or metric defined. |
| "special-token placement" | S/:114; R/step10:28 | No expected placement rule (prefix/suffix, one or two special tokens). |
| "attention-mask" check | P/:126, P/:161; S/:114 | No mask contract or expected mask values. |
| "pooling position" verification | M/12:17; S/:114 | Pooling algorithm not stated as a fact (see §5 N08). |
| Tokenizer package versions "actually imported" | M/13:124-125 | Requires a runtime receipt that is `NOT_OBSERVED` (M/13:208-216); no gate currently binds it. |
| "exact local asset inventory" | M/05:140-149 | Listed as unresolved; no schema for the inventory. |
| Processed `preprocessor_config.json` field set | M/10:105; M/13:133 | Which fields must match byte-for-byte vs semantically. |

---

## 7. Load-bearing one-line summary (for the Lead's matrix)

1. Every SigLIP2 tokenizer *value* in the repo is OFFICIAL_EXTERNAL or PLANNING; none is LOCAL_MEASURED (`M/20:171-182`, `M/21:201-202`).
2. The three vocab numbers (256000 / 32000 / 0..31999) never resolve to one asset (`M/04:123`, `M/20:202`, `S/:112`).
3. 49406/49407 vs 0..31999 is internally impossible under one tokenizer and the docs never assign it a session (`S/:112`, `M/12:17`).
4. The warning status is four-way contradictory: explained / understood / unexplained / not-shared (`R/step10:18`, `R/owner-review:34`, `M/21:204`, `M/12:17`).
5. The profile schema is split: `S/:69` requires pad direction/ID, mask, pooling fields; `M/10:43-61` has none of them.
6. `max_length=64` and `truncation=True` are library doc defaults, explicitly not checkpoint config (`M/20:202`, `M/04:83-88`, `M/05:73-78`).
7. SO400M text/image preprocessing is asserted by copying Base (`M/05:128-133`, `M/04:29`) with no SO400M receipt (`M/05:102-105`).
8. V1 `spiece.model` vs V2 `tokenizer.model` relationship is never stated (`M/03:58-59`, `M/13:53-63`).
9. No record states pooling, attention mask, pad ID, or BOS/EOS as facts — only as things to verify (`S/:114`, `M/12:17`, `M/14:130`).
10. The fail-closed gate names exist (T023/T024/T025, `BLOCKED_SEMANTIC_CORRECTNESS`, `NOT_VERIFIED`) but carry no expected values, so they cannot yet be executed deterministically (`M/14:56-58`, `P/:128-162`).
