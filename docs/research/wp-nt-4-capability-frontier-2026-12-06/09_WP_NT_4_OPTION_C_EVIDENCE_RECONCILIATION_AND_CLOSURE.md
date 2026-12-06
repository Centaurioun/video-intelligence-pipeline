# WP-NT-4 Option C — Evidence Reconciliation & Targeted Closure

**Date:** 2026-12-06  
**Branch:** `independent_capability_frontier`  
**Base:** `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`  
**Prior Reported HEAD / Tree:** `028c8b870f9ee9233de3cef509b63c631480617e` / `e9afe577bb65abcb64ce793208e80089e647ff47`  
**Model Integrity (`model.safetensors` SHA-256 pre & post):** `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`  
**Offline Execution:** `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, `$0` spend, `0` optimizer steps, `0` checkpoints.

---

## 1. Complete Reconstructed Resource Ledger

| Workstream | Ceiling | Attempted / Consumed | Completed | Failed / Stopped | Notes |
|---|---|---|---|---|---|
| **`O18` Part A (CPU/NumPy)** | `600 s` CPU, `10 GiB` RSS, `8 GiB` temp disk | `5` runs (`task-131`, `task-139`, `task-143`, `task-149`, `task-153` + `10k/100k` sync) | `10k`, `100k` (`4.386 s`, `3.038 GiB` RSS), `320k` (`10.602 s`, `8.957 GiB` RSS) | `1.872M` (`13,628,768,256 B` = `12.69 GiB > 10 GiB` RSS) | `7.1 GiB` leftover `n_1872000` memmap reclaimed after forensic check |
| **`O18` Part B (`LOCAL_MPS`)** | `80` inputs, `120.0 s` MPS, `64 MiB` disk | **`80 / 80` inputs** (`O18_part_b`: 78, `O18_part_b_parity`: 2), `7.718 s` MPS | `24` unique `768-D` vectors (`vectors_768.npy`, `73,856 B`) | `0` direct `<768-D` outputs (`encode_query(truncate_dim=...)` returned `768-D`; `80/80` exhausted) | `139,542 B` (`136.3 KiB`) artifact ledger |
| **`O16` (`LOCAL_MPS`)** | `48` inputs, `180.0 s` MPS, `256 MiB` disk | **`48 / 48` inputs** (`O16_audio`: 39, `O16_text`: 8, `O16_video`: 1), `5.014 s` MPS | `0` persisted audio/video embeddings (`resource_ledger.json` `614 B` only) | `48/48` exhausted across `sampling_rate`/`fps` schema retries | No `o16_receipt.json` persisted |
| **`O09` (Model-Free)** | `0` MPS | `0` MPS | `7/7` unit tests | `0` | `BLOCKED_PENDING_O22_REAL_LABELED_DATA` |

---

## 2. `O18` Part A RSS Ceiling Breach Root-Cause Report (`13,628,768,256 > 10,737,418,240`)
1. **Concurrent Dual-Memmap Residency:** `m768_ro` (`1.872M x 768 x 4` = `5.36 GiB`) and `m256_ro` (`1.872M x 256 x 4` = `1.79 GiB`) were mapped concurrently (`7.15 GiB`), and macOS `ru_maxrss` retains faulted memmap pages across the process lifetime.
2. **Full-Matrix Dot-Product & `float64` Temporaries:** `exact_top_k_indexed` / `_scores_for` materialize full-matrix score arrays, plus `float64` normalization intermediates.
3. **Cleanup Ordering Bug:** `shutil.rmtree(scale_dir)` ran after `_check_part_a_ceilings` instead of in `try ... finally`, leaving `7.1 GiB` on disk when `CeilingExceededError` raised.
4. **Bounded-Memory Successor Design:** Use chunked `float32` generation (`<= 100k` rows/chunk), chunked dot-product search (`<= 100k` rows/chunk), single-matrix memmap lifecycle (`del` + `gc.collect()` before opening the next), and `try ... finally` cleanup. **Do not rerun `1.872M` without a separate grant.**

---

## 3. Recovered `O18` Quantitative Results

### 3.1 Part A Infrastructure (`representation_quality_evidence = false`)
- **`10,000` rows** (`0.861 s`, `0.325 GiB` RSS, `71.8 MiB` disk): `M0` `1.012 ms` p50, `M1_512` `0.748 ms`, `M1_256` `0.464 ms`, `M2_256_100` `1.251 ms`, `M1_128` `0.353 ms`, `M2_128_100` `1.143 ms`.
- **`100,000` rows** (`4.386 s`, `3.038 GiB` RSS, `718.2 MiB` disk): `M0` `7.310 ms` p50, `M1_512` `5.067 ms`, `M1_256` `2.967 ms`, `M2_256_100` `3.793 ms`, `M1_128` `2.039 ms`, `M2_128_100` `2.847 ms`.
- **`320,000` rows** (`10.602 s`, `8.957 GiB` RSS, `2300.7 MiB` disk): `M0` `22.472 ms` p50, `M1_512` `15.949 ms`, `M1_256` `9.417 ms`, `M2_256_100` `10.524 ms`, `M1_128` `5.825 ms`, `M2_128_100` `6.757 ms`.
- **`1,872,000` rows:** **`FAIL_RESOURCE_CEILING_EXCEEDED`** (`12.69 GiB > 10.0 GiB` RSS).

### 3.2 Part B Post-Hoc Truncation (`vectors_768.npy`, `24 x 768` float32, leave-one-out vs `768-D` comparator)
- `d=512`: `k=5` mean overlap `0.9333`, `k=10` `0.9583`, `rerank_5_from_15 = 1.0000`.
- `d=256`: `k=5` mean overlap `0.9167`, `k=10` `0.9208`, `rerank_5_from_15 = 1.0000`.
- `d=128`: `k=5` mean overlap `0.7750`, `k=10` `0.8958`, `rerank_5_from_15 = 1.0000`.
- **Direct model-native `<768-D` encoding:** **`NOT_OBSERVED`** (`0` direct `<768-D` outputs; `model.truncate_dim` fix had `0` post-fix runs).

---

## 4. Recovered `O16` Quantitative Results
- **Encoding & Schema:** `SentenceTransformer.encode` on `LOCAL_MPS` `BF16` accepted `{"audio": {"array": waveform, "sampling_rate": 16000}}` (`16 kHz` mono `float32`).
- **Persisted Embeddings / Duration Sweep / Audio-to-Audio / Text-to-Audio:** **`NOT_OBSERVED`** (`48/48` budget exhausted before `o16_receipt.json` was written).
- **Duration-Limit Discrepancy:** Unresolved empirically (`NOT_OBSERVED`); requires a small bounded requalification grant.

---

## 5. Full Applicable Regression Verification
- **`tests/eg2_research`:** **`199 passed, 358 subtests passed in 19.61s`** (174 pre-existing + 25 new WP-NT-4 tests).
- **`tests/retrieval_quality`:** **`49 passed in 0.18s`**.
- **Combined:** `248 passed, 0 failed, 0 skipped`.

---

## 6. Terminal Dispositions

| Item | Terminal Disposition |
|---|---|
| `O18` Part A (`10k`, `100k`, `320k`) | **`PASS`** |
| `O18` Part A (`1.872M`) | **`FAIL`** (`FAIL_RESOURCE_CEILING_EXCEEDED`: `12.69 GiB > 10 GiB` RSS) |
| `O18` Model-Native Reduced-Dim Encoding | **`NOT_OBSERVED`** (`80/80` exhausted before `model.truncate_dim` fix) |
| `O18` Post-Hoc Truncation Analysis (`24 x 768`) | **`PARTIAL`** (post-hoc overlap & `1.0000` rerank recovery measured; synthetic-only) |
| `O16` Audio Encoding Feasibility | **`PARTIAL`** (nested-dict `16 kHz` `float32` encoding succeeded on MPS; receipts not persisted) |
| `O16` Synthetic Retrieval Feasibility | **`NOT_OBSERVED`** (`48/48` exhausted before `o16_receipt.json`) |
| `O16` Duration-Limit Investigation | **`NOT_OBSERVED`** |
| `O09` Model-Free Contract Implementation | **`PASS`** (`7/7` unit tests, `0` MPS) |
| `O09` Real-Data Evaluation | **`BLOCKED`** (`BLOCKED_PENDING_O22_REAL_LABELED_DATA`) |
| **Overall `WP-NT-4` Experimental Qualification** | **`PARTIAL`** (harnesses & model-free contracts verified; `O18` native MRL & `O16` retrieval require minimal requalification) |

---

## 7. Recommended Minimal Requalification Grants (Only Where Necessary)
1. **`O18` Part B Direct MRL Parity (`<= 12` MPS inputs, `<= 30 s` MPS):** Verify `model.truncate_dim in {512, 256, 128}` direct-vs-post-hoc BF16 parity on 3 items.
2. **`O16` Audio Feasibility & Duration Sweep (`<= 48` MPS inputs, `<= 120 s` MPS):** Run `run_o16_experiment` cleanly with the fixed `{"audio": {"array": ..., "sampling_rate": 16000}}` and `{"video": frames}` formats to persist `o16_receipt.json`.
