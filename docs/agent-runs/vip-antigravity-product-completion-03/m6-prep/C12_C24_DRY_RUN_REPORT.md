# `C12 / C21–C24` Small-Gallery & `query_answerability` Dry-Run Report

**Status:** `PREPARED_ONLY — SYNTHETIC_FAKE_FIXTURE_DRY_RUN`  
**Gold / Study Authority:** `GOLD_ACCEPTED=false` · `human_gold_accepted=false` · `STUDY_EXECUTION=NOT_AUTHORIZED`  
**Script:** `scripts/vip_prep/c12_dry_run_prep.py`  
**Frozen R09-B Scorer Files Unmodified:** `src/vip_fvs/retrieval_study_run.py` & `src/vip_fvs/retrieval_study_adapter.py` kept **READ-ONLY**.

---

## 1. Execution Command & Scope

```bash
PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  scripts/vip_prep/c12_dry_run_prep.py
```

- **Synthetic Intent Universe:** `28` queries (`C12-Q01`..`C12-Q28`, within `[24, 30]` band): `CTX=6`, `MOV=7`, `PAR=5`, `AMB=5`, `NEG=5`.
- **Synthetic Gallery Size:** `|G| = 5` (`syn-vid-01`..`syn-vid-05`, C11 minimum eligibility).
- **Arms:** `semantic` (`PRIMARY`), `metadata` (`PRIMARY`, `MATCHES_ONLY`), `metadata_forced_top_k_sensitivity` (`SENSITIVITY`, `FORCED_TOP_K`), yielding `28 x 3 = 84` pairs.
- **Artifact Digest (28-query `StudyRunResult`):** `471fa5581431434070d98fd9e5afcb88f3998559cda20c1d332fdf6dc8a59b70` (`230` public judgment bundles).

---

## 2. `C12` §2.2 Gap Verification Results

| Gap Check | Verification Result | Observed Evidence |
|---|---|---|
| **(a) Exhaustive `query_answerability` validation** | **PASS (Verified)** | All `28` queries explicitly mapped: `ANSWERABLE=22`, `CONFIRMED_NO_MATCH=5`, `UNKNOWN_OR_NOT_EVALUABLE=1` (`C12-Q23` occluded/unjudgeable). `query_answerability_complete=True`. Negative probe omitting 1 slot with `require_complete_query_answerability=True` failed closed with `INCOMPLETE_QUERY_ANSWERABILITY`. |
| **(b) `Top-1` / `Top-3` small-gallery diagnostics alongside `primary_metrics_k5`/`k10`** | **PASS (Verified)** | `recompute_metrics(top_k=1/3/5/10, ...)` called directly over sealed `private_rankings` matched `StudyRunResult.secondary_metrics_k1`, `secondary_metrics_k3`, `primary_metrics_k5`, and `primary_metrics_k10` identically, preserving `gallery_size=5` and per-query returned video/moment counts. |
| **(c) Independent `(Judge A, Judge B)` video & moment agreement** | **PASS (Verified)** | Both `video_ordinal_agreement` and `moment_ordinal_agreement` computed with `judgeability_agreement`, `ordinal_exact_agreement`, 3×3 contingency matrix, `LINEAR` (primary) and `QUADRATIC` (sensitivity) weighted kappas (exact values in §3). |
| **(d) Zero-score-leakage blind-bundle check** | **PASS (Verified)** | All `230` rows in `public_judgments` matched exact allowlist `{"judge_id", "query_id", "query", "kind", "video_label", "moment_label"}`; zero `arm_id`, `rank`, `score`, `video_id`, `source_occurrence_id`, `source_revision_id`, `locator`, `start_pts`, `end_pts_exclusive`, or `run_seed` leakage (`run_seed.hex() not in repr(study)`). |

---

## 3. Observed Synthetic Diagnostics (`|G| = 5`, `28` Queries)

### 3.1 Small-Gallery `Top-1` / `Top-3` / `Top-5` / `Top-10` Diagnostics

| Cutoff `K` | `gallery_size` | `semantic` mean returned (videos / moments) | `metadata` mean returned videos | `semantic` video discovery (`28` q) | `metadata` video discovery (`28` q) | `paired_video_difference` (`[lower, upper]`) | `CONFIRMED_NO_MATCH` (`5` q) `any_result` / `judged_useful` / `abstention` |
|---|---:|---:|---:|---:|---:|---:|---|
| **`Top-1` (`k=1`)** | `5` | `0.86 / 0.86` | `0.75` | `22/28` (`0.7857`) | `4/28` (`0.1429`) | `+18/28` (`+0.6429`, `[+18, +19]`) | `1/5` (`0.20`) / `0/5` (`0.00`) / `4/5` (`0.80`) |
| **`Top-3` (`k=3`)** | `5` | `2.43 / 2.43` | `2.04` | `22/28` (`0.7857`) | `11/28` (`0.3929`) | `+11/28` (`+0.3929`, `[+11, +12]`) | `1/5` (`0.20`) / `0/15` (`0.00`) / `4/5` (`0.80`) |
| **`Top-5` (`k=5`, Primary)** | `5` | `2.43 / 3.21` | `3.18` | `22/28` (`0.7857`) | `15/28` (`0.5357`) | `+7/28` (`+0.2500`, `[+7, +8]`) | `1/5` (`0.20`) / `0/25` (`0.00`) / `4/5` (`0.80`) |
| **`Top-10` (`k=10`)** | `5` | `2.43 / 3.21` | `3.18` | `22/28` (`0.7857`) | `15/28` (`0.5357`) | `+7/28` (`+0.2500`, `[+7, +8]`) | `1/5` (`0.20`) / `0/50` (`0.00`) / `4/5` (`0.80`) |

- **Sensitivity (`semantic` vs `metadata_forced_top_k_sensitivity` at `k=5`):** `0/28` (`0.00`, `[−5, +1]`) because forcing all `5` gallery videos into `Top-5` saturates `|G|=5` — illustrating why `C12` §2.2 preregisters `Top-1` and `Top-3` secondary diagnostics alongside `Top-5` primary without switching the primary endpoint post hoc.

### 3.2 Independent `(Judge A, Judge B)` Agreement (Both Video & Moment Levels)

| Level | `judgeability_agreement` | `valid_pair_count` / `excluded` | `ordinal_exact_agreement` | `LINEAR` Weighted Kappa (Primary) | `QUADRATIC` Weighted Kappa (Sensitivity) |
|---|---:|---:|---:|---:|---:|
| **Video (`video_ordinal_agreement`)** | `140/140` (`1.0000`) | `135` / `5` (`CANNOT_JUDGE`) | `104/135` (`0.7704`) | `344/499` (`0.6894`) | `4564/5959` (`0.7659`) |
| **Moment (`moment_ordinal_agreement`)** | `90/90` (`1.0000`) | `89` / `1` (`CANNOT_JUDGE`) | `65/89` (`0.7303`) | `1447/1981` (`0.7304`) | `1447/1714` (`0.8442`) |

---

## 4. Pre-`C22` Scorer Readiness Finding (Logged Non-Invasively)

- **Location:** `src/vip_fvs/retrieval_study_adapter.py:745-785` (`recompute_metrics`, `pooled_video_labels`).
- **Observed Behavior:** `recompute_metrics()` keys `pooled_video_labels` by `(video_id, source_revision_id)` rather than `(query_id, video_id, source_revision_id)`.
- **Impact on `C22`:** When scoring multiple queries against a shared `5–10` video gallery (`|G| = 5`), the same `(video_id, source_revision_id)` receives `USEFUL` for one query and `NOT_USEFUL` for another, causing `run_study()` to raise `ValueError("CONFLICTING_POOLED_VIDEO_LABELS")` (reproduced and asserted in `c12_dry_run_prep.py`).
- **Disposition:** Closed `R09-B` files (`retrieval_study_run.py`, `retrieval_study_adapter.py`) were kept strictly **READ-ONLY**. In `c12_dry_run_prep.py`, per-query `run_study()` runs on shared revisions and query-scoped revision IDs on the combined 28-query run demonstrate both the failure and the full 28-query behavior. Before `C22` execution, a bounded scorer fix should key `pooled_video_labels` by `(query_id, video_id, source_revision_id)` under separate authorization.

---

## 5. Boundaries

- `GOLD_ACCEPTED = false` · `human_gold_accepted = false` · `STUDY_EXECUTION = NOT_AUTHORIZED`
- Zero real media, zero real models, zero MPS, zero human-judge staffing.
