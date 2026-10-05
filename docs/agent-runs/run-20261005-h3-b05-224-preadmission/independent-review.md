# Independent Code and Artifact Review: H3-B05-HISTORICAL-224-PREADMISSION-INTEGRITY

**Date:** 2026-10-05  
**Reviewer:** Independent Review Subagent (Codex / Superpowers Protocol)  
**Target:** Local Candidate Artifact Pre-admission for `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`  
**Location:** `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

---

## 1. Scope & Objective

The objective of this evaluation is to verify whether the locally preserved model artifact bundle for `google/siglip-base-patch16-224` (revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`) satisfies pre-admission integrity criteria for subsequent offline output-contract testing.

**Strict Bounds Enforced:**
- READ-ONLY local artifact verification.
- NO model execution or inference.
- NO model deserialization or `transformers` load.
- NO downloads or network egress.
- Mathematical digest and filesystem metadata verification only.

---

## 2. Verification Findings

### 2.1 File Set & Symlink Escape Check
- **Path Resolution:** The directory resolves strictly to `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` (`os.path.realpath` matches without traversal).
- **Symlink Check:** All 9 entries in the directory were checked via `lstat`. Exactly 0 symlinks exist (`is_symlink = False` for all files).
- **Permissions:** All regular files exhibit standard `0644` permissions owned by `yusuf:staff`. The directory permissions are `0755`.
- **Runtime File Completeness:** All 7 required runtime files are present:
  1. `config.json` (432 bytes)
  2. `model.safetensors` (812,672,320 bytes)
  3. `preprocessor_config.json` (368 bytes)
  4. `special_tokens_map.json` (409 bytes)
  5. `spiece.model` (798,330 bytes)
  6. `tokenizer.json` (2,399,357 bytes)
  7. `tokenizer_config.json` (711 bytes)
- **Auxiliary Files:** 2 auxiliary files are present:
  1. `BIG_VISION_LICENSE.txt` (11,356 bytes)
  2. `README.md` (4,116 bytes)
- **Deliberate Exclusions:** `.gitattributes` and duplicate `pytorch_model.bin` are absent as intended in the frozen Gate-0 acquisition policy.

### 2.2 Byte Count and Digest Verification
All files were SHA256 hashed locally in chunked streams without loading model weights into memory. Every hash was compared against authoritative upstream Git OIDs, LFS metadata, and historical acquisition manifests:
- `model.safetensors`: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` (**MATCH**)
- `config.json`: `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` (**MATCH**)
- `preprocessor_config.json`: `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` (**MATCH**)
- `special_tokens_map.json`: `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` (**MATCH**)
- `spiece.model`: `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` (**MATCH**)
- `tokenizer.json`: `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` (**MATCH**)
- `tokenizer_config.json`: `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` (**MATCH**)
- `README.md`: `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3` (**MATCH**)
- `BIG_VISION_LICENSE.txt`: `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1` (**MATCH**)

### 2.3 Configuration & Metadata Compatibility
- **SigLIP Architecture:** `config.json` declares `"model_type": "siglip"` and architecture `["SiglipModel"]`.
- **Dimensionality:** Text model declares `hidden_size: 768`. Non-deserializing header inspection of `model.safetensors` verifies 408 tensors with 768-dimensional vision probe (`shape: [1, 1, 768]`), vision layernorm/projections (`[768, 768]`, `[768, 3072]`), and text projection head (`[768, 768]`).
- **Preprocessor Configuration:** Explicitly defines 224x224 input sizing (`SiglipImageProcessor`), standard mean/std `[0.5, 0.5, 0.5]`, rescale factor `1/255`.
- **Padding Compatibility:** `tokenizer_config.json` specifies `model_max_length: 64` and `padding="max_length"` compatibility matching standard SigLIP inference contracts.
- **Remote Code:** No `auto_map` or arbitrary Python code execution scripts are present in the artifact directory (`REMOTE_CODE_NOT_REQUIRED`).

### 2.4 License Reconciliation
- Historical manifest recorded `size: 18673` for `BIG_VISION_LICENSE.txt`.
- On-disk file size is `11356` bytes, sha256 is `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`.
- The historical manifest's `acquired_total_bytes` of `815,887,399` corresponds to `815,876,043 + 11,356`.
- The manifest recorded size was erroneous; the file on disk is the genuine upstream Big Vision Apache-2.0 license file and matches the recorded sha256 digest exactly.
- Disposition: `ARTIFACT_MANIFEST_STALE` reconciled without rewriting historical manifest.

---

## 3. Status Determination

All criteria for pre-admission byte and metadata verification are satisfied.

- **Status Awarded:** `ARTIFACT_BYTES_PREVERIFIED`
- **Explicit Limitations:**
  - This status does **NOT** constitute `MODEL_SELECTED`.
  - This status does **NOT** constitute `MODEL_ADMITTED`.
  - This status does **NOT** constitute `PRODUCTION_APPROVED`.
  - The model has not been executed, loaded, or bench-tested.
  - Next authorized action: offline output-contract smoke only after pre-admission PASS.

---

## 4. Assessment

**Assessment: READY TO PROCEED**
No critical, important, or minor blocking issues detected. Artifact integrity is verified at the byte level.
