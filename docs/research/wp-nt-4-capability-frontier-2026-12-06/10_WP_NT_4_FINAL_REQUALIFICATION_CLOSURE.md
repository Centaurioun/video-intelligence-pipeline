# WP-NT-4 Final Bounded Requalification — Closure Report

**Date:** 2026-12-06  
**Branch:** `independent_capability_frontier`  
**Base:** `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`  
**Prior HEAD / Tree:** `80705c2c2a5351cd6e2b8097604720e4c237b6f2` / `398a8e6c2d60eeb00013c911e14b95f27c5921bb`  
**Model Integrity (`model.safetensors` SHA-256 pre & post):** `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`  
**Offline Execution:** `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `network_egress=false`, `$0` spend, `0` optimizer steps, `0` checkpoints.

---

## 1. Requalification Resource Ledgers (Separate from Exhausted Original Grant)

| Grant | Ceiling | Used | MPS Time | Artifacts |
|---|---|---|---|---|
| **Requal `O18` (`o18_requal`)** | `12` inputs, `30.0 s`, `64 MiB` | **`12 / 12`** | `0.51847 s` | `24,203 B` (`23.6 KiB`) |
| **Requal `O16` (`o16_requal`)** | `48` inputs, `120.0 s`, `256 MiB` | **`27 / 48`** (`1` pre-fix + `2` B1 + `18` B2 + `6` B3) | `1.546106 s` | `87,508 B` (`85.5 KiB`) |
| **Combined Requal Total** | `60` inputs, `150.0 s`, `320 MiB` | **`39 / 60`** | **`2.064576 s`** | **`111,711 B` (`109.1 KiB`)** |
| **Historical Original Grant (Exhausted)** | `128` inputs, `300.0 s`, `320 MiB` | `128 / 128` (`80` O18 + `48` O16) | `12.732113 s` | `140,156 B` (`136.9 KiB`) |

- **Prior `7.1 GiB` `n_1872000` Memmap Cleanup:** Removed during forensic reconciliation (`rm -rf .../o18_part_a/n_1872000`) after recording its exact `7.1 GiB` footprint and `PART_A_RSS_CEILING_EXCEEDED: 13628768256 > 10737418240` (`FAIL_RESOURCE_CEILING_EXCEEDED`).

---

## 2. `O18` Native Reduced-Dimension Requalification Results (`12 / 12` Inputs)
3 deterministic synthetic texts encoded at `{768, 512, 256, 128}` via `model.truncate_dim` (`bfloat16` -> `float64` L2 re-norm -> `float32`):
- **All 9/9 `(item, dim in {512, 256, 128})` pairs PASSED `BF16` direct-vs-post-hoc parity:**
  - `cosine_similarity`: `0.99999999` to `1.00000001`
  - `max_cosine_distance`: `2.22e-16` to `1.55e-15` (ceiling `<= 1e-4`)
  - `max_l2_distance`: `2.998e-8` to `6.312e-8` (ceiling `<= 5e-3`)
- `256-D` + full-dimensional reranking remains an **unvalidated integration candidate** (not a production selection).

---

## 3. `O16` Staged Audio Feasibility & Duration Resolution (`27 / 48` Inputs)
- **Stage B1 (Smoke):** `aud_tonal_cmaj_sustained` + `"pure musical tone"` persisted (`768-D`), reloaded cleanly, `cos_sim = 0.6721`.
- **Stage B2 (Core Synthetic Retrieval & Repeatability):**
  - **Repeatability (3 encodings of `aud_tonal_cmaj_sustained`):** `bitwise_equal = True`, `max_coordinate_delta = 0.0`, `max_cosine_distance = 0.0`.
  - **Text-to-Audio:** `aud_noise_white` acted as a hub (`top-1` for 5/6 queries, `0.632–0.6821`), while `q_major_chord` ranked `aud_tonal_amin_sustained` (`0.6354`), `aud_tonal_dissonant` (`0.6322`), `aud_tonal_cmaj_sustained` (`0.6291`) top-3. Synthetic text-to-audio discrimination is **weak/inconclusive** (preserved honestly).
- **Stage B3 (Duration-Limit Discrepancy RESOLVED):**
  - `5.0 s`: `[1, 499, 128]`, `125` tokens (`OK`)
  - `11.0 s`: `[1, 1099, 128]`, `275` tokens (`OK`)
  - `11.2 s`: `[1, 1119, 128]`, `280` tokens (`OK`)
  - `15.0 s`: `[1, 1499, 128]`, `375` tokens (`OK` — NOT truncated at `11.2 s`)
  - `30.0 s`: `[1, 2999, 128]`, `750` tokens (`OK`)
  - `35.0 s`: `[1, 2999, 128]`, `750` tokens (`OK`, `cos_sim(30s, 35s) = 1.0` — **clamped at `30.0 s` / `2999` frames / `750` audio tokens**).

---

## 4. Terminal Dispositions (All 9 Required Items)

| Item | Terminal Disposition |
|---|---|
| `O18` native reduced-dimensional encoding | **`PASS`** (`9/9` pairs at `512/256/128` via `model.truncate_dim`) |
| `O18` direct-vs-post-hoc parity | **`PASS`** (`max_cosine_distance <= 1.55e-15`, `max_l2_distance <= 6.31e-8`) |
| `O18` shortlist retrieval evidence | **`PARTIAL`** (`24 x 768` synthetic post-hoc `rerank_5_from_15 = 1.0000`; real-archive `P@5` awaits `O22`) |
| `O18` large-scale infrastructure limitation | **`FAIL`** (`1.872M` `FAIL_RESOURCE_CEILING_EXCEEDED`: `12.69 GiB > 10 GiB` RSS; `10k/100k/320k` `PASS`) |
| `O16` audio encoding | **`PASS`** (`768-D` `16 kHz` `float32` nested-dict encoding + `bitwise_equal` repeatability) |
| `O16` synthetic audio retrieval | **`PARTIAL`** (encoding & repeatability `PASS`; synthetic text-to-audio discrimination weak/inconclusive) |
| `O16` duration behavior | **`PASS`** (discrepancy resolved: clamped at `30.0 s` / `2999` frames / `750` audio tokens) |
| `O09` model-free contracts | **`PASS`** (`7/7` unit tests, `0` MPS) |
| `O09` real-data-dependent evaluation | **`BLOCKED`** (`BLOCKED_PENDING_O22_REAL_LABELED_DATA`) |

---

## 5. Regression Verification
- **`tests/eg2_research`:** `199 passed, 358 subtests passed in 19.61s`
- **`tests/retrieval_quality`:** `49 passed in 0.18s`
