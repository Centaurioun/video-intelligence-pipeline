# Upstream License Comparison and Forensics

## Target Identification
- **Model:** `google/siglip-base-patch16-224`
- **Revision:** `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- **Local Staging Root:** `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- **Investigated File:** `BIG_VISION_LICENSE.txt`

---

## 1. Local Forensic Measurements
- **Local File Path:** `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/BIG_VISION_LICENSE.txt`
- **Observed File Size:** `11,356 bytes`
- **Computed SHA-256 Digest:** `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`
- **Computed Git Blob OID:** `f49a4e16e68b128803cc2dcea614603632b04eac`
- **File Format & Structure:** UTF-8 / ASCII text, 201 lines, standard LF line endings (`\n`), no CRLF, no CR, no null bytes, no truncation.
- **Content Verification:** Standard full text of the Apache License Version 2.0 (January 2004), beginning with `Apache License / Version 2.0, January 2004` and ending with `See the License for the specific language governing permissions and / limitations under the License.`

---

## 2. Historical Manifest Analysis
- **Manifest Document:** `docs/model-acquisition/gate0/siglip-base-patch16-224/artifact-manifest.json` (committed at `fd72fe2a` on 2026-09-13).
- **Manifest Recorded File Size:** `18,673 bytes`
- **Manifest Recorded SHA-256 Digest:** `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`
- **Manifest Recorded Source:** `https://raw.githubusercontent.com/google-research/big_vision/main/LICENSE`
- **Aggregate Byte Arithmetic Proof:**
  - Acquired Hugging Face runtime files total:
    - `README.md`: 4,116 bytes
    - `config.json`: 432 bytes
    - `model.safetensors`: 812,672,320 bytes
    - `preprocessor_config.json`: 368 bytes
    - `special_tokens_map.json`: 409 bytes
    - `spiece.model`: 798,330 bytes
    - `tokenizer.json`: 2,399,357 bytes
    - `tokenizer_config.json`: 711 bytes
    - **Sum of HF files:** `815,876,043 bytes`
  - Historical manifest aggregate field `acquired_total_bytes`: `815,887,399 bytes`
  - Difference: `815,887,399 - 815,876,043 = 11,356 bytes`
  - **Deduction:** The aggregate sum recorded in the historical manifest (`815,887,399`) mathematically includes `BIG_VISION_LICENSE.txt` as **exactly 11,356 bytes**. The value `18,673` in the `size` field was an isolated field-value erratum.

---

## 3. Upstream Comparison Evidence
- **Upstream Source:** `https://raw.githubusercontent.com/google-research/big_vision/main/LICENSE`
- **Upstream Query Date:** 2026-10-05
- **Upstream File Size:** `11,356 bytes`
- **Upstream SHA-256 Digest:** `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1`
- **Upstream Git Blob OID:** `f49a4e16e68b128803cc2dcea614603632b04eac` (verified via GitHub Contents API for `google-research/big_vision`)
- **Upstream Commit History:** The file `LICENSE` in `google-research/big_vision` was created on 2022-05-03 (commit `95ccb1594a`) and has never been modified.
- **Byte-for-Byte Comparison:**
  `local_bytes == upstream_bytes`: **`True`** (exact 1:1 match).

---

## 4. Root Cause and Integrity Classification
- **Truncation / Corruption:** Negative. The file has 201 lines, valid structure, and matches upstream bit-for-bit.
- **Line Ending / Encoding Difference:** Negative. Both local and upstream use standard ASCII/UTF-8 with Unix LF line breaks.
- **Wrong File Substituted:** Negative. The file is identical to the canonical Google Research Big Vision Apache 2.0 license.
- **Upstream Revision Drift:** Negative. The upstream file has had only one commit in its entire history.
- **Root Cause Determination:** **Stale / erroneous size field in historical manifest**. The file was acquired correctly (11,356 bytes) and its actual SHA-256 (`43070e...`) and actual size (11,356 bytes) were factored into `acquired_total_bytes` (815,887,399). Only the scalar field `"size": 18673` in the JSON entry was recorded incorrectly.

---

## 5. Non-Actions & Prohibitions Enforced
- **Model weights loaded:** False
- **Model downloads performed:** False
- **Provider calls executed:** False
- **Production admission granted:** False
- **Legal determination:** None made (factual evidence classification only).
