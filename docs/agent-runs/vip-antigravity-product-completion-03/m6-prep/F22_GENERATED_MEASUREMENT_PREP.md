# `F22` Bounded Generated Workload & Instrumentation Prep

**Status:** `GENERATED_INSTRUMENTATION_PREP_ONLY`  
**Preserved Baseline:** `docs/agent-runs/vip-codex-product-completion-02/R09-C-BOUNDED-MEASUREMENT.json`  
**Script:** `scripts/vip_prep/f22_bounded_generated_prep.py`  
**JSON Output:** `docs/agent-runs/vip-antigravity-product-completion-03/m6-prep/F22_GENERATED_MEASUREMENT_PREP.json`

---

## 1. Scope & Explicit Non-Extrapolation Disclaimers

- **Synthetic Workload Only:** `3` tiny generated `64x48 @ 2fps` H.264 clips (`1.5s`, `1.5s`, `2.0s`; `5.0s` total) generated via `ffmpeg` inside an ephemeral temporary directory, indexed with `local_semantic.fake_runtime()` (`explicit_deterministic_fake_runtime`, `fake_embedder_used=true`).
- **Held Boundaries:** Zero real media, zero real model weights, zero MPS execution, zero stress/concurrency workloads, and zero archive-scale (`~400h`) extrapolation.
- **Fake-Embedder Limitation:** Observed timings measure local SQLite, `manifest.json`, `vectors.f32` memmap, `ffmpeg` sampling, and `MultiSourceRunJournal` overhead only. They **DO NOT** represent real EmbeddingGemma-2 MPS model load, inference latency, memory footprint, or archive-scale behavior.

---

## 2. Observed Measurements (Filling `R09-C` `NOT_OBSERVED` Instrumentation Gaps)

Command run:
```bash
PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  scripts/vip_prep/f22_bounded_generated_prep.py \
  --json-out docs/agent-runs/vip-antigravity-product-completion-03/m6-prep/F22_GENERATED_MEASUREMENT_PREP.json
```

### 2.1 Workload Build & Environment
- **Platform / Runtime:** `macOS-27.0.1-arm64-arm-64bit-Mach-O`, `Python 3.13.18`, sampled RSS `45,383,680` bytes (`43.28 MiB`).
- **3-Clip Build (`PersistentLocalSemanticIndexEngine.index_source`):** `235.0159 ms` wall time, `3` indexed rows, `generation_id = 15e303867e3c820eecacc0c4b74f531abc80a24f19173389c2a6e0bf3a25f8be`.

### 2.2 Cold Index-Open vs. Retrieval Split (`NOT_OBSERVED` in `R09-C`)
Measured over `n = 5` fresh `open_generation_for_query(index_root, spec)` handles followed by `text_embedder` + `_scores_for` + `exact_top_k_indexed` + `fetch_sample_metadata` (`top_k = 3`, hit parity verified against `engine.query`):

| Phase | `n` | `min_ms` | `p50_ms` | `p95_ms` | `max_ms` |
|---|---:|---:|---:|---:|---:|
| **Index Open (`open_generation_for_query`)** | `5` | `4.5065` | `4.8852` | `5.2702` | `5.3105` |
| **Retrieval (`embed_text` + `exact_top_k_indexed` + metadata)** | `5` | `0.5195` | `0.5888` | `0.6294` | `0.6365` |
| **Combined (`open + retrieval`)** | `5` | `5.0856` | `5.5217` | `5.8452` | `5.8993` |

*(Warm in-process `open + retrieval` is dominated by `open_generation_for_query` manifest/SQLite/memmap validation at `~88.5%` of combined wall time on this 3-row generated index.)*

### 2.3 Interrupted-Build Recovery Timing (`NOT_OBSERVED` in `R09-C`)
Measured using `MultiSourceRunJournal` (`vip_fvs.multi_source_recovery.start_or_resume`) + `PersistentLocalSemanticIndexEngine`:
1. **Initial Baseline:** `2` generated clips (`red.mp4` unchanged, `changed.mp4` v1) indexed (`2` committed rows).
2. **Interrupted Reconciliation:** Reconciled to manifest with `red.mp4` (unchanged), `changed.mp4` (v2), `green.mp4` (added), and `disconnected.mp4` (missing on disk). Simulated crash (`SystemExit`) right before `green.mp4`:
   - **Interrupted Run Wall Time:** `76.1062 ms`
   - **Committed Rows at Interrupt:** `3` (`red.mp4` unchanged + `changed.mp4` v2 committed; `green.mp4` `PENDING`; `disconnected.mp4` `FAILED`).
3. **Resume Execution:** Re-opened journal via `start_or_resume` and ran recovery:
   - **Resume Wall Time:** `74.2905 ms`
   - **Committed Rows After Resume:** `4` (`green.mp4` indexed; `red.mp4` & `changed.mp4` **not** re-indexed).
   - **Recovery Counters:** `reused_unchanged_or_prior_complete = 2` (`red.mp4`, `changed.mp4`), `reindexed_on_resume = 1` (`green.mp4`), `skipped_or_failed_disconnected = 1` (`disconnected.mp4`, `FileNotFoundError`).
