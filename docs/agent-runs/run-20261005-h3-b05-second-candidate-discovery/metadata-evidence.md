# Metadata Evidence: B05 Second Candidate Discovery

**Task:** `H3-B05-OPTION-B-SECOND-CANDIDATE-METADATA-DISCOVERY`  
**Protocol Head:** `b5e2b680cb34d931cc20f79e2be80c12a46cfd73`  
**Date:** 2026-10-05  
**Harness:** Top-level Codex / Antigravity  
**Execution Mode:** READ-ONLY PUBLIC OFFICIAL METADATA LOOKUP  
**Model Weights Download:** FALSE (0 bytes downloaded)  
**Model Execution:** FALSE (no weights loaded or run)  

---

## 1. Executive Summary

The B05 model selection benchmark protocol (`docs/superpowers/specs/2026-10-05-h3-b05-model-selection-benchmark.md`, registered in `run-20261005-h3-b05-model-benchmark-protocol/`) requires at least **two admitted candidates** before an empirical benchmark selection can be conducted. The historical candidate `google/siglip-base-patch16-224` (`@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`) is recorded only as historical context and is not yet admitted.

Under the explicit read-only network authorization granted by the owner, this task conducted an exhaustive inspection of official upstream metadata on the Hugging Face Hub under the official `google` organization namespace. Four plausible alternative candidates conforming to the strict 768-dimensional SigLIP architecture requirements were identified, each with an immutable 40-character commit SHA, verified file inventory, parameter counts, and Apache-2.0 license declarations.

---

## 2. Benchmark Protocol Compatibility Requirements

To qualify as a candidate for the B05 semantic space and evaluation runner, a candidate must satisfy:
1. **Architecture:** Native `SiglipModel` supporting joint text and vision embeddings.
2. **Embedding Dimension:** Exactly 768 float32 dimensions (`dim=768`).
3. **Normalization:** L2 unit norm (`l2`).
4. **Text Preprocessing Contract:** `padding="max_length"`, sequence length 64.
5. **Processor Asset Inventory:** Exact closed set including `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, and SentencePiece model `spiece.model`.
6. **Execution Target:** Local offline CPU execution (`device="cpu"`, threads <= 4, peak RSS <= 8 GiB).
7. **Revision Immutability:** Full 40-hex Git commit SHA; mutable pointers (`main`, `latest`) are disqualified.

---

## 3. Discovered Candidate Profiles

### Candidate 1: `google/siglip-base-patch16-256` (Top Recommendation)

- **Model Identity:** `google/siglip-base-patch16-256`
- **Immutable Revision (40-hex):** `b078df89e446d623010d890864d4207fe6399f61`
- **Architecture:** `SiglipModel` (Text: `SiglipTextModel`, Vision: `SiglipVisionModel`)
- **Embedding Dimension:** 768 float32 (L2 normalized)
- **Image Resolution:** 256x256, patch size 16x16 (256 visual tokens)
- **Text Contract:** `padding="max_length"`, `vocab_size=32000`, `max_position_embeddings=64`
- **Parameters:** 203,202,050 (~203M parameters)
- **Safetensors Checkpoint:** `model.safetensors` (812,856,640 bytes, LFS SHA-256: `f0cee7c815135c44a515eff72ab3040499744920442bc25567cd04efc93f8f65`)
- **Required Asset Files:**
  - `config.json` (322 bytes, git blob `009ce0e88995b067258075377d282171a698a73c`)
  - `preprocessor_config.json` (368 bytes, git blob `21779230ae34e244075fa49420fa7cc0d70ed359`)
  - `tokenizer.json` (2,399,357 bytes, git blob `6d6fd0bd6cc263099dc98e4fa383f90c9baa3521`)
  - `tokenizer_config.json` (711 bytes, git blob `70741c5c1f6d21423ebf51ee77ef2fce868c33f2`)
  - `special_tokens_map.json` (409 bytes, git blob `6555f2261d409dea394d6b6973129a53b8725803`)
  - `spiece.model` (798,330 bytes, LFS SHA-256: `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec`)
  - `model.safetensors` (812,856,640 bytes)
- **License Metadata:** `apache-2.0` (declared in official card metadata and repository tags)
- **Expected Resource Class:** `MEDIUM_CPU_RAM` (Peak RSS estimated at 2.5–3.5 GiB, well below 8 GiB ceiling; wall time per 120 queries easily meets 30m limit)
- **Official References:**
  - API endpoint: `https://huggingface.co/api/models/google/siglip-base-patch16-256?blobs=true`
  - Model card: `https://huggingface.co/google/siglip-base-patch16-256`
- **Compatibility Confidence:** `HIGH_COMPATIBLE`. Perfectly mirrors the architecture and tokenization of the historical 224 variant while offering slightly higher visual fidelity (256x256).

---

### Candidate 2: `google/siglip-base-patch16-384`

- **Model Identity:** `google/siglip-base-patch16-384`
- **Immutable Revision (40-hex):** `41aec1c83b32e0a6fca20ad88ba058aa5b5ea394`
- **Architecture:** `SiglipModel`
- **Embedding Dimension:** 768 float32 (L2 normalized)
- **Image Resolution:** 384x384, patch size 16x16 (576 visual tokens)
- **Parameters:** 203,447,810
- **Safetensors Checkpoint:** `model.safetensors` (813,839,680 bytes, LFS SHA-256: `f273e98edc393ec5ffea71518b0c9ab4b0e8dd2be43affb22d49ff659fb28605`)
- **Required Asset Files:**
  - `config.json` (322 bytes)
  - `preprocessor_config.json` (368 bytes)
  - `tokenizer.json` (2,399,357 bytes)
  - `tokenizer_config.json` (711 bytes)
  - `special_tokens_map.json` (409 bytes)
  - `spiece.model` (798,330 bytes, LFS SHA-256: `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec`)
  - `model.safetensors` (813,839,680 bytes)
- **License Metadata:** `apache-2.0`
- **Expected Resource Class:** `MEDIUM_CPU_RAM` (Requires ~3–4 GiB RSS; 576 visual tokens increases vision inference CPU latency roughly 2.5x compared to 224 variant, but remains well within resource ceilings)
- **Official References:**
  - API endpoint: `https://huggingface.co/api/models/google/siglip-base-patch16-384?blobs=true`
  - Model card: `https://huggingface.co/google/siglip-base-patch16-384`
- **Compatibility Confidence:** `HIGH_COMPATIBLE`.

---

### Candidate 3: `google/siglip-base-patch16-512`

- **Model Identity:** `google/siglip-base-patch16-512`
- **Immutable Revision (40-hex):** `753a949581523b60257d93e18391e8c27f72eb22`
- **Architecture:** `SiglipModel`
- **Embedding Dimension:** 768 float32 (L2 normalized)
- **Image Resolution:** 512x512, patch size 16x16 (1024 visual tokens)
- **Parameters:** 203,791,874
- **Safetensors Checkpoint:** `model.safetensors` (815,215,944 bytes, LFS SHA-256: `4ef724068f6b603c8f15937d9b93b36bbda92677e747b599dd950b6b74721ca7`)
- **Required Asset Files:** Same 7 closed files (identical `spiece.model` SHA-256: `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec`).
- **License Metadata:** `apache-2.0`
- **Expected Resource Class:** `HEAVY_CPU_RAM` (1024 patches leads to ~5x computational load per image frame; risk of exceeding the 30-minute wall clock benchmark threshold if running on constrained CPU hardware).
- **Official References:**
  - API endpoint: `https://huggingface.co/api/models/google/siglip-base-patch16-512?blobs=true`
- **Compatibility Confidence:** `HIGH_COMPATIBLE_RESOURCE_STRESSED`.

---

### Candidate 4: `google/siglip-base-patch16-256-multilingual`

- **Model Identity:** `google/siglip-base-patch16-256-multilingual`
- **Immutable Revision (40-hex):** `8952a4eafcde3cb7ab46b1dd629b33f8784ca9c6`
- **Architecture:** `SiglipModel`
- **Embedding Dimension:** 768 float32 (L2 normalized)
- **Image Resolution:** 256x256, patch size 16x16
- **Vocabulary Size:** 250,000 (multilingual SentencePiece tokenizer)
- **Parameters:** 370,626,050 (~371M parameters due to 250k embedding matrix)
- **Safetensors Checkpoint:** `model.safetensors` (1,482,553,200 bytes, LFS SHA-256: `00df88d823790b34a4d2d0047803ffabd47497ae724fd6659b1533dd793255be`)
- **Required Asset Files:**
  - `config.json` (348 bytes)
  - `preprocessor_config.json` (368 bytes)
  - `tokenizer.json` (16,350,281 bytes, LFS SHA-256: `babbf9fed5f505ac6b28fd820b5108ca6882332ce6b921c8d33f8ff69bf841d9`)
  - `tokenizer_config.json` (711 bytes)
  - `special_tokens_map.json` (409 bytes)
  - `spiece.model` (4,309,802 bytes, LFS SHA-256: `ef78f86560d809067d12bac6c09f19a462cb3af3f54d2b8acbba26e1433125d6`)
  - `model.safetensors` (1,482,553,200 bytes)
- **License Metadata:** `apache-2.0`
- **Expected Resource Class:** `MEDIUM_CPU_RAM` (~1.48 GiB weights, peak RSS ~4–5 GiB, comfortably under 8 GiB).
- **Official References:**
  - API endpoint: `https://huggingface.co/api/models/google/siglip-base-patch16-256-multilingual?blobs=true`
- **Compatibility Confidence:** `HIGH_COMPATIBLE`. High interest for multilingual query evaluation.

---

## 4. Incompatible Surveyed Models

The following models were investigated to determine if they could serve as alternatives, but were rejected due to hard specification incompatibilities:

1. **`google/siglip-so400m-patch14-384`** (`@9fdffc58afc957d1a03a25b10dba0329ab15c2a3`):
   - Incompatible dimension: `hidden_size = 1152` (does not match frozen 768-dim requirement).
   - Compute size: 878M parameters, ~3.5 GiB weights.
2. **`google/siglip-large-patch16-256`** (`@d0da9f876e7d66b4e250cd2450c3ba2ce735e447`):
   - Incompatible dimension: `hidden_size = 1024` (violates 768-dim requirement).
3. **`google/siglip2-base-patch16-224`** (`@75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`):
   - Different tokenizer structure: Uses `tokenizer.model` rather than `spiece.model`, differing processor configuration contracts and architecture features not yet supported by frozen Gate-0/B05 loaders.
4. **`openai/clip-vit-base-patch16`** (`@57c216476eefef5ab752ec549e440a49ae4ae5f3`):
   - Incompatible dimension: `projection_dim = 512`.
   - Incompatible architecture: `CLIPModel` with BPE tokenizer (`merges.txt`, `vocab.json`), incompatible text preprocessing and pooler output.

---

## 5. Verification of Non-Execution and Non-Download Invariants

In strict adherence to the task instructions and repository resource policies:
- **No model weights were downloaded** (`model.safetensors` or `.bin`).
- **No model snapshot was downloaded**.
- **No model execution was performed** (no imports of models or execution of forward passes).
- **No credentials or inference APIs were called**.
- All data was acquired solely through read-only queries to public repository metadata endpoints on Hugging Face Hub.
