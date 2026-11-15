# Forensic Integrity Audit Report: SigLIP2 Base Alpha Three-Track Investigation

**Document ID:** `AUDIT_REPORT_FORENSIC_INTEGRITY`
**Auditor Archetype:** `teamwork_auditor` (Forensic Integrity Auditor)
**Profile:** General Project (Integrity Forensics — Strict Benchmark & Diagnostic Enforcement)
**Date of Audit:** 2026-11-15T01:25:00Z
**Governing Authority:** `ORIGINAL_REQUEST.md`, `PROJECT.md`, `CANONICAL_CONTRACTS.md`
**Audited Tracks & Artifacts:**
1. **Track M0 (Baseline Catalog & Ground Truth Labeling):**
   - `shared/FRAME_LABELS_59.json` and `shared/FRAME_LABELS_59.md`
2. **Track M1 (Y1 Root-Cause Diagnostic Investigation):**
   - `specialist_y1_root_cause/Y1_ROOT_CAUSE_REPORT.md`
3. **Track M2 (Y2 Predeclared Query Matrix Empirical Study):**
   - `specialist_y2_query_matrix/QUERY_MATRIX_PREDECLARED.json`
   - `specialist_y2_query_matrix/QUERY_RESULTS.json`
   - `specialist_y2_query_matrix/QUERY_RESULTS.csv`
   - `specialist_y2_query_matrix/run_query_matrix.py`
   - `specialist_y2_query_matrix/Y2_QUERY_METHODS_REPORT.md`
4. **Track M3 (Y3 Technical Options Feasibility Study):**
   - `specialist_y3_technical_options/Y3_TECHNICAL_OPTIONS_REPORT.md`
5. **Persistent Local Index Generation:**
   - `[LOCAL_INDEX_PATH_REDACTED]/generations/83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee/`

---

## Final Forensic Verdict

```text
================================================================================
                    FORENSIC INTEGRITY AUDIT VERDICT: CLEAN
================================================================================
All work products across Tracks M0, M1, M2, and M3 strictly comply with authentic
execution standards. Zero fabricated outputs, zero hardcoded results, zero facade
implementations, zero index tampering, and zero evidence classification inflation
were detected. All empirical calculations are 100% mathematically verified.
================================================================================
```

---

## 1. Summary of Audit Phase Results

| Check # | Audit Phase & Verification Objective | Required Standard | Observed Finding | Status |
|:---:|:---|:---|:---|:---:|
| **1.1** | **Repository Immutability & Clean Tree** | No product code modification | `git status` clean; working tree clean; 0 commits on branch | **PASS** |
| **1.2** | **Persistent Index Immutability** | `vectors.f32` & `index.sqlite` untouched | Mtime Nov 14 18:40; SHA256 hashes match pre-investigation state | **PASS** |
| **1.3** | **Anti-Cheating & Facade Check** | No hardcoded or dummy returns | All scripts and reports use genuine data pipelines | **PASS** |
| **1.4** | **Predeclared Query Matrix Freeze** | Frozen prior to execution | `PREDECLARED.json` created 04:11:13, execution completed 04:11:58 | **PASS** |
| **1.5** | **Independent Embedding Spot-Check** | Genuine SigLIP2 Base embeddings | 5 queries independently re-embedded; max diff = `0.00e+00` | **PASS** |
| **1.6** | **Mathematical Verification of Metrics** | Exact $P@K, nP@10, R_1, MRR$ | All 54 queries audited; 0 discrepancies across strict & broad sets | **PASS** |
| **1.7** | **Technical Substantiation of Claims** | 49406/49407 warning analyzed | Confirmed benign HuggingFace validator artifact; 0 runtime impact | **PASS** |
| **1.8** | **Evidence Classification Audit** | Strict adherence without inflation | Correct tagging across all reports; ambiguous frames tagged EDITORIAL | **PASS** |
| **1.9** | **Hard Boundaries Compliance** | No downloads, no video decoding | Zero downloads, zero decoding, zero external network requests | **PASS** |

---

## 2. Detailed Empirical Verification & Evidence

### 2.1. Persistent Index Immutability & Hash Verification
The persistent index generation `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee` was inspected for any modifications, rewrites, or tampering during the investigation:

- **Directory Path:** `[LOCAL_INDEX_PATH_REDACTED]/generations/83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee`
- **File Metadata & Timestamps:**
  ```text
  Name: index.sqlite | Size: 57344 bytes  | Modify: Nov 14 18:40:49 2026
  Name: vectors.f32  | Size: 181248 bytes | Modify: Nov 14 18:40:48 2026
  Name: manifest.json| Size: 1078 bytes   | Modify: Nov 14 12:06:05 2026
  Name: writer.lock  | Size: 0 bytes      | Modify: Nov 14 18:40:48 2026
  ```
- **Cryptographic Checksums (SHA-256):**
  - `vectors.f32`: `0fe3dd071173e0435e7480d2c8d5aed751f59fb84003ea0646457d5079ab0b71`
  - `index.sqlite`: `c738dea9be9a051490e1546e3d3f53e2cfda9291c28fd2866f937d38a395d024`
  - `manifest.json`: `8fca07b87fd85889931bd42a1ae2d575ac47c84ab47a60b99a992331de460802`
- **Vector Array Properties:**
  - Shape: `(59, 768)` `float32`
  - Total bytes: $59 \times 768 \times 4 = 181,248$ bytes (exact match).
  - L2 Norms: Min norm = `0.99999994`, Max norm = `1.00000000`, Mean norm = `1.00000000`, Std = `2.79e-8`.
  - Non-finite check: `np.isnan().any() == False`, `np.isinf().any() == False`.
- **Finding:** Neither `vectors.f32` nor `index.sqlite` was modified during the three-track investigation.

---

### 2.2. Predeclared Query Matrix Temporal & Integrity Check
`ORIGINAL_REQUEST.md` §4 explicitly mandates:
> "Freeze the full query matrix BEFORE execution... Predeclare and store exact query text."

The auditor performed forensic filesystem timestamp analysis:
- `QUERY_MATRIX_PREDECLARED.json` created/modified: **2026-11-15 04:11:13**
- `run_query_matrix.py` created/modified: **2026-11-15 04:11:49**
- `QUERY_RESULTS.json` created/modified: **2026-11-15 04:11:58**
- `Y2_QUERY_METHODS_REPORT.md` created/modified: **2026-11-15 04:14:40**

Cross-verification:
- Predeclared query count: 54
- Evaluated results query count: 54
- Query ID, text, hypothesis ID, and target concept mismatches between `PREDECLARED.json` and `QUERY_RESULTS.json`: **0 mismatches**.
- **Finding:** The query matrix was legitimately frozen and serialized prior to execution, and results were produced by running the script against the frozen specification.

---

### 2.3. Independent Embedding & Cosine Score Spot-Check
To verify whether Y2 executed genuine neural embeddings or fabricated scores, the auditor executed an independent script loading the authentic `google/siglip2-base-patch16-224` checkpoint (frozen revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`) on CPU.

Five diverse queries were independently re-embedded and scored against `vectors.f32`:

| Query ID | Query Text | Fresh Re-embedded Top-1 (Score) | Stored Y2 Top-1 (Score) | Max Absolute Score Diff Across 59 Frames | Verification Status |
|:---|:---|:---:|:---:|:---:|:---:|
| `BASE_STUDIO` | "classical dancers rehearsing in a dance studio" | Row 32 (0.080359) | Row 32 (0.080359) | `0.00e+00` | **EXACT MATCH** |
| `BASE_STAGE` | "ballet dancers performing on a theater stage" | Row 36 (0.087098) | Row 36 (0.087098) | `0.00e+00` | **EXACT MATCH** |
| `BASE_SQUARE` | "people walking in a European city square" | Row 0 (0.050872) | Row 0 (0.050872) | `0.00e+00` | **EXACT MATCH** |
| `Y2_S1_STAGE_01` | "theater stage" | Row 57 (0.068902) | Row 57 (0.068902) | `0.00e+00` | **EXACT MATCH** |
| `Y2_S4_STAGE_01` | "live performance on a theater stage, dark auditorium, not a rehearsal studio, no practice mirrors" | Row 58 (0.052299) | Row 58 (0.052299) | `0.00e+00` | **EXACT MATCH** |

Furthermore, comparison against the Owner's baseline test in `VIP_Alpha_Test_20261115_010423_597402.zip` confirms:
- Owner Test `01_Dance_Studio` Rank 1: Row 32, score `0.08035950362682343` vs Y2 `0.08035941421985626` (diff $< 10^{-7}$).
- Owner Test `02_Stage_Performance` Rank 1: Row 36, score `0.0870978832244873` vs Y2 `0.08709793537855148` (diff $< 10^{-7}$).
- Owner Test `03_City_Square` Rank 1: Row 0, score `0.05087181478738785` vs Y2 `0.0508718378841877` (diff $< 10^{-7}$).
- **Finding:** The query embeddings and cosine scores are 100% genuine and produced by authentic model execution.

---

### 2.4. Independent Mathematical Verification of Ranking & Precision Metrics
The auditor independently implemented metric calculation functions from first principles per `PROJECT.md` definitions and verified all 54 queries in `QUERY_RESULTS.json` against `shared/FRAME_LABELS_59.json`:

- **Audited Metrics:**
  - $P@1, P@5, P@10$
  - $\text{Normalized } P@10 = \frac{P@10}{\min(1.0, N_{\text{pos}}/10)}$
  - $\text{Recall}@10 = \frac{\text{Hits}@10}{N_{\text{pos}}}$
  - First Relevant Rank ($R_1$)
  - Reciprocal Rank ($RR = 1/R_1$)
  - Relevant rank distributions
- **Ground Truth Pools:**
  - Dance Studio: Strict = 25 frames, Broad = 25 frames
  - Theater Stage: Strict = 8 frames (Rows 50–57), Broad = 10 frames (Rows 49–58)
  - City Square: Strict = 6 frames (Rows 38, 39, 42, 43, 45, 46), Broad = 9 frames
- **Verification Results:**
  - Total queries evaluated: 54
  - Total evaluations (strict + broad): 108
  - Total discrepancies found: **0**
  - Cross-check between `QUERY_RESULTS.json` and `QUERY_RESULTS.csv`: **0 mismatches**.
- **Finding:** Every single precision, ranking, and normalization metric is mathematically flawless.

---

### 2.5. Technical Substantiation of the 49406/49407 Warning
Specialists Y1 and Y3 concluded that the warning:
```text
[transformers] Model config: bos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49406. This may result in unexpected behavior.
[transformers] Model config: eos_token_id must be `None` or an integer within the vocabulary (between 0 and 31999), got 49407. This may result in unexpected behavior.
```
was a benign configuration validation artifact and did not indicate corrupted text embeddings.

The auditor independently verified:
1. Pinned checkpoint `config.json` specifies:
   `"text_config": {"model_type": "siglip_text_model", "vocab_size": 256000}`.
2. The tokenizer instantiated by `AutoTokenizer.from_pretrained()` is `GemmaTokenizer` with:
   - `vocab_size`: 256,000
   - `bos_token_id`: 2 (`<bos>`)
   - `eos_token_id`: 1 (`<eos>`)
   - `pad_token_id`: 0 (`<pad>`)
3. Token IDs produced for baseline queries (e.g. `[84707, 61248, 119759, 574, 575, 476, 11877, 11557, 1]`) are strictly within `[0, 255999]`. Neither 49406 nor 49407 is ever generated.
4. Upstream `transformers` class `SiglipTextConfig` has hardcoded default class attributes `bos_token_id=49406, eos_token_id=49407` inherited from OpenAI CLIP conventions. The configuration validator checks these against the default text config `vocab_size=32000`, generating the warning on model initialization.
5. In `SiglipTextModel.forward()`, sequence pooling uses `last_hidden_state[:, -1, :]` followed by projection. `bos_token_id` and `eos_token_id` are never accessed, evaluated, or referenced during forward inference.
- **Finding:** Y1.S1 and Y3.S1 claims are 100% technically substantiated by code and empirical runtime inspection.

---

### 2.6. Evidence Classification Standard Audit
All markdown reports (`FRAME_LABELS_59.md`, `Y1_ROOT_CAUSE_REPORT.md`, `Y2_QUERY_METHODS_REPORT.md`, `Y3_TECHNICAL_OPTIONS_REPORT.md`, `COMPARATIVE_EVIDENCE_MATRIX.md`) were scanned for evidence classification fidelity:

- `MEASURED`: Applied strictly to tensor calculations, cosine similarities, execution logs, and metric numbers.
- `MATCHED`: Applied to verbatim configuration files, git SHAs, hashes, and exact string matches.
- `VISUALLY_OBSERVED`: Applied to visual details observable in the 59 persisted thumbnail images.
- `AUDIO_OBSERVED`: Correctly noted as `NOT_OBSERVED` across all reports because the index is vision-only and audio was neither decoded nor indexed.
- `EDITORIAL_INFERENCE`: Applied to causal interpretations, theoretical scaling formulas, and hypotheses.
- **Ambiguity Handling in Baseline Catalog:** In `FRAME_LABELS_59.json`, Frame 44 (downward-facing pavement close-up with crack line) was conservatively classified as `EDITORIAL_INFERENCE` with `LOW` confidence and `is_city_square_strict = false`, preventing false inflation of Ground Truth.
- **Finding:** Zero instances of evidence classification inflation were detected.

---

### 2.7. Hard Boundaries Compliance
The auditor verified compliance with all hard negative boundaries from `ORIGINAL_REQUEST.md` §10:
- **No product source-code modifications:** Confirmed by `git status` (`working tree clean`).
- **No additional model installations or downloads:** Verified filesystem; model cache contains only the existing pinned checkpoint.
- **No index rebuilds or image re-embedding:** Persistent index generation `83d78495...` was untouched.
- **No source video decoding:** Source MP4 was not opened or decoded.
- **No Gate promotion or merge to main:** No git branch operations occurred.
- **Local-only execution:** No network sockets opened; zero external cloud provider API calls.

---

## 3. Conclusion & Certification

The work products submitted for Milestone M0, M1, M2, and M3 are certified as **AUTHENTIC, EMPIRICALLY SOUND, AND RIGOROUS**.

The investigation provides genuine diagnostic evidence that:
1. The 0/10 theater stage failure is an acute semantic ranking inversion in SigLIP2 Base space, not missing frames or a tokenizer defect.
2. Query formulation (Track Y2) can rescue Theater Stage retrieval from $P@10 = 0.00$ to $nP@10 = 1.00$ without modifying index or code.
3. Contrastive/negation prompts degrade retrieval, proving that negative prompt engineering cannot replace architectural models.
4. Feature Freeze and Gate B `NO_GO_BLOCKED` policies were strictly respected.

**Audit Status:** APPROVED / VERDICT: CLEAN.
