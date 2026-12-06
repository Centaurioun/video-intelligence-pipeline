# VIP Dataset Workbench (`FT1-SILVER`, `WP-NT-1A/1B/1C`) — Completion Report

**Branch:** `dataset_workbench_research`  
**Base Commit:** `38fb035e7646756b7d41593994852bee3f7256e5` (Tree: `4b30f33f6ebef3d6f65155c592137ab687983938`)  
**Status:** Complete, Verified, and Published (isolated research branch; zero edits to canonical `src/vip_fvs/*`, `apps/`, `tests/gate*`, `tests/vip_fvs/`, or `codex/*`).

---

## 1. Executive Summary

The **VIP Dataset Workbench (`FT1-SILVER`)** is a local-first, API-key-free, zero-new-install multimodal dataset curation and evaluation utility built under `experiments/dataset_workbench/`. It supports bulk image intake into an immutable `0o444` custody vault, 4-tier lineage-preserving deduplication, FR/EN/TR FTS5 gallery search, `4/6/9/12` blind contact sheets with per-session tile permutation, zero-leakage prompts, strict sheet and full-resolution follow-up JSON import, model-family-aware consensus, configurable anatomical rules with optional fail-closed MediaPipe geometry advisories, a 5-tier follow-up queue with seeded `15–20%` random audits, 7-axis leakage-safe dataset splitting (`FT1-SILVER ∩ FT1-GOLD = ∅`), MNRL-safe triplet mining and packing, and EG2-compatible `DatasetBundle` exports with 6 typed silver sidecars.

**Epistemic Firewall (`GOLD_ACCEPTED=false`):** Every exported bundle enforces `human_gold_accepted=False` and `dataset_tier="SILVER_EXPLORATORY"`. `thresholds_validated_on_human_gold` is explicitly `False`. AI consensus (`AI_CONSENSUS_PROVISIONAL`) never substitutes for human-expert gold labels (`FT1-GOLD`) and fails closed in `eval_harness.compare_arms` (`accepted_efficacy_claim=False`).

---

## 2. Task Acceptance Matrix (`WP-NT-1A / 1B / 1C`)

| Task | Scope | Status | Primary Modules |
|---|---|---|---|
| **Task 1 (`WP-NT-1A` slice)** | SQLite WAL+FTS5 custody DB, `0o444` `ast_<32hex>` vault, 4-flag rights, `ballet_v2` profile | **DONE** | `schema.py`, `media_io.py`, `vault.py`, `profiles.py` |
| **Task 2 (`WP-NT-1B` slice)** | Blind `4/6/9/12` contact sheets, zero-leakage prompts, strict JSON importer | **DONE** | `contact_sheet.py`, `blind_prompt.py`, `review_ingest.py` |
| **Task 3 (Vertical slice)** | `1+1` → `eval_only` `DatasetBundle` (`GOLD_ACCEPTED=false`), CLI, minimal loopback UI | **DONE** | `export_eg2.py`, `cli.py`, `server.py`, `static/*` |
| **Task 4 (`WP-NT-1A`)** | 4-tier exact/pixel/perceptual dedup preserving original lineage | **DONE** | `dedup.py` |
| **Task 5 (`WP-NT-1A`)** | FTS5 `unicode61` FR/EN/TR gallery, `arabesk` ambiguity warning, custom profiles | **DONE** | `gallery.py`, `profiles.py` |
| **Task 6 (`WP-NT-1B`)** | Permuted sheets, `PARTIAL_RECOVERED` JSON import, blind full-res follow-up packets | **DONE** | `followup.py`, `contact_sheet.py`, `review_ingest.py` |
| **Task 7 (`WP-NT-1B`)** | Hardened `127.0.0.1` HTTP server (`Host`/`Origin`/CSP/`X-Workbench-Token`/`O_NOFOLLOW`) | **DONE** | `server.py`, `static/{index.html,styles.css,app.js}` |
| **Task 8 (`WP-NT-1C`)** | Adaptive `1+1` / `3+3` / `5+5` family-aware consensus ($\kappa, \alpha, \text{PABAK}+\text{PI}/\text{BI}$) | **DONE** | `consensus.py` |
| **Task 9 (`WP-NT-1C`)** | Anatomical rules, optional fail-closed MediaPipe, 5-tier queue, seeded `15–20%` audit | **DONE** | `rules_engine.py`, `mediapipe_adapter.py`, `queue.py` |
| **Task 10 (`WP-NT-1C`)** | 7-axis transitive split, `FT1-SILVER ∩ FT1-GOLD = ∅`, MNRL-safe mining & packing | **DONE** | `splitting.py`, `curation.py`, additive `contracts.py`/`eval_harness.py` |
| **Task 11 (Convergence)** | Live stats, 6 silver sidecars, 5-screen UI, Turkish guide, 60-image synthetic E2E | **DONE** | `stats.py`, `README_TR.md`, `launch_workbench.sh` |

---

## 3. 13-Step Browser-Driven Synthetic Acceptance Matrix

Executed interactively in Chrome against `http://127.0.0.1:8769/` on an isolated synthetic workspace (`/tmp/vip_wb_browser_acceptance`):

| Step | Browser Workflow Action | Result | Observed Evidence |
|---|---|---|---|
| 1 | Open Workbench & verify startup | **PASS** | HTTP 200, `data-workbench-ready="true"`, `0` JS errors |
| 2 | Import synthetic image folder via Screen 1 | **PASS** | `POST /api/import` HTTP 200 (`ingested_count=5`, `skipped_existing=1` exact dup) |
| 3 | Browse, search & filter gallery (Screen 1) | **PASS** | Search `synth_pose_02` → 1 card; `synth` → 5 cards; Inspector rendered `320x320` |
| 4 | Inspect duplicate groups (Screen 1) | **PASS** | `Run Dedup` HTTP 200; cluster `dup_a86fe72e65e470916aded29fd9102612` visible |
| 5 | Generate numbered contact sheet (Screen 2) | **PASS** | 6-up sheet `sht_3f7a30ca878e46d6332375884b164914` (`T01`–`T05`) after 4-flag rights |
| 6 | Copy/retrieve blind-review prompt (Screen 2) | **PASS** | `Copy Prompt` succeeded for `openai_chatgpt` and `google_gemini` |
| 7 | Import simulated ChatGPT & Gemini JSONs (Screen 3) | **PASS** | Both `COMMITTED` (`rev_78cfa44b...`, `rev_b12d904b...`) with deliberate `T01` disagreement |
| 8 | Inspect consensus & disagreement (Screen 4) | **PASS** | `Priority Queue Items (18)`, led by `T01` `P1 OPPOSED_FAMILY_CONSENSUS` |
| 9 | Generate full-res follow-up packet (Screen 3/4) | **PASS** | `POST /api/followup` HTTP 200 (`fup_6e88045279453e227b157139497895fb`) |
| 10 | Inspect positive & hard-negative candidates (Screen 5) | **PASS** | `Mine & Pack MNRL Triplets` HTTP 200 (`triplets=0` under `eval_only` guard) |
| 11 | Preview dataset splitting (Screen 5) | **PASS** | `eval_only` `split_eval_only_573f89725e2a` (`test=5`, `leakage_verified=true`) |
| 12 | Export exploratory silver dataset (Screen 5) | **PASS** | `ft1-silver-preview-v1` (`valid=true`, `human_gold_accepted=false`, 6 sidecars) |
| 13 | Restart server & confirm persistent state | **PASS** | Reloaded after restart: 5 assets, 18 queue items, `PABAK=0.7500`, `ft1-silver-preview-v1` persisted |

---

## 4. Verification, Independent Review & Challenger Dispositions

- **Automated Test Suites (`-W error`):**
  - `tests/dataset_workbench`: All unit, integration, security, adversarial, launch-script, and 60-image synthetic E2E tests pass with zero warnings and zero skips.
  - `tests/eg2_research`: `174` tests pass (`OK`) — zero regressions.
  - `tests/retrieval_quality`: `49` tests pass — zero regressions.
- **Independent Code Reviews (`APPROVED` ×2):** All 11 initial review findings (prompt leakage, full-res follow-up roundtrip, `"FAIL"` rule escalation & audit stop-trigger, gallery split filtering, and Screen 2/4 UI) were resolved and verified on `HEAD`.
- **Empirical Challenger (`17 PASS, 2 BUG_FOUND` → Fixed):** Both discovered bugs (`null`→`"None"` string coercion in `license_or_grant_ref`, and `WorkbenchHTTPServer.request_queue_size=5` dropping ≥8 concurrent connections) were fixed with regression tests in `tests/dataset_workbench/test_challenger_adversarial.py`.

---

## 5. Turkish User Guide & Launch Instructions

- **Turkish User Guide:** `experiments/dataset_workbench/README_TR.md`
- **Single-Command macOS Launch (from `<REPO_ROOT>`):**
  ```bash
  ./experiments/dataset_workbench/launch_workbench.sh
  ```
- **Synthetic Demo Workspace (isolated from real data):**
  ```bash
  ./experiments/dataset_workbench/launch_workbench.sh --demo
  ```
- **Local Browser URL:** `http://127.0.0.1:8765/`

---

## 6. Known Limitations & First Real-Data Pilot Prerequisites

- **Known Limitations:** `human_gold_accepted=False` (`SILVER_EXPLORATORY`), `thresholds_validated_on_human_gold=False`, zero real media processed, zero external AI API calls, zero model downloads/inference/training, zero dependency installations, and zero `src/vip_fvs/*` edits.
- **First 50–100-Image Real-Data Pilot Prerequisites:**
  1. Separate Owner authorization for real-media intake and stripped third-party VLM submissions.
  2. Off-Git curated image folder with verified `source_domain`, `minors_excluded`, and `license_or_grant_ref`.
  3. Adaptive `1+1` → `3+3`/`5+5` + `P1–P5` calibration on the real pilot before any `WP-NT-2..5` or training grant.
