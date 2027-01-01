# M3 Single-Video Real Acceptance Reconciliation — 2026-11-13

**Disposition:** `M3_SIGLIP_V1_REAL_SINGLE_VIDEO_ACCEPTANCE = PASS_WITH_LIMITATIONS`

**Machine-readable receipt:** [2026-11-13-m3-siglip-v1-real-acceptance-receipt.json](https://github.com/Centaurioun/video-intelligence-pipeline/blob/952b7ff1c45e093ddba2e5593d40c04bfa02cb4c/docs/experiments/2026-11-13-m3-siglip-v1-real-acceptance-receipt.json)

## 1. Scope and Verified Code Baseline

This reconciliation records the bounded single-video, offline, local SigLIP v1 acceptance run for `QUERY_DRIVEN_SEMANTIC_REPORT_V1` (`vip_fvs.cli analyze-local --real-mode`) executed on the product-completion campaign branch before M4 PR review.

- **Repository / Branch:** `Centaurioun/video-intelligence-pipeline` / `antigravity/teamwork-product-completion-20261113`
- **Canonical `main` base:** `3bfcc2ba221b36df6773e630b44479ec961d630a`
- **Verified code HEAD under test:** `5e5006f628569a79bbef6a972f2e8ffe77e3a6c3`
- **GitHub Actions CI (`workflow_dispatch`, Python 3.11 & 3.14):** Run [`43439606573`](https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/43439606573) -> `success`
- **Exact-SHA Code Review (`5e5006f628569a79bbef6a972f2e8ffe77e3a6c3`):** `PASS`

## 2. Authorization, Timing, and Fail-Closed Execution Trace

- **Authorization ID:** `pilot-auth-m3-20261113-01`
- **Record / Policy / Scope / Index Digests:**
  - `record_digest`: `8c315010526bcc0b5a9196a21a5b3117993a03a5222f7820a2edffa9224b7f56`
  - `policy_digest`: `2aef9a3739cf87a85f98a725b5e3a3037c08dc6d85f25c3113161d77ed96d6f4`
  - `scope_digest`: `28144ccdd431da872167561658f9d813af805ad38ae97a0098f0f55afdaddd26`
  - `index_digest`: `78287fa326571e16ec1ea5b06ed22399e9dca3698d0a5d1b245dc32185494ee8`
- **Expiration:** `2026-11-13T16:32:33Z` (`revoked: false`). Note that structural `PilotAuthorization` validation does not by itself constitute a cryptographic external Owner signature (`NOT_OBSERVED`); authorization derives from the explicit Repository Owner M3 GO directives.
- **Execution History (UTC):**
  - **Attempt 1 (`2026-11-13T14:32:43Z`):** Passed Gate 1 (`preflight_query_analysis_authorization`) and Gate 2 (`_validate_real_model_space` + `require_query_analysis_authorization`), then refused fail-closed at Gate 3 (`exit_code = 2`, `SNAPSHOT_STORE_PERMISSIONS_UNSAFE`) because the pre-created snapshot directory had mode `0o755` rather than `0o700`. No source bytes were captured, probed, loaded into the model, or indexed.
  - **Attempt 2 (Owner-authorized one-time retry after `chmod 0700` on snapshot directory):** Started at `2026-11-13T14:44:36Z` and completed at `2026-11-13T14:50:05Z` (`snapshot` mtime `14:44:39Z`, `probe` mtime `14:49:09Z`, `index` manifest mtime `14:50:03Z`, `report.json` mtime `14:50:05Z`), strictly before `expires_at = 2026-11-13T16:32:33Z`. Offline environment variables `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` were set on `device = mps`.

## 3. Canonical Source, Model, Snapshot, Probe, and Report Identities

- **Source Revision ID:** `real-source-acceptance:kolaj-1-uzun:3834a376ecdb0358`
- **Source SHA-256 & Size:** `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139` (`841,521,389` bytes)
- **Model (SigLIP v1):** `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
  - `weights_sha256`: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` (`812,672,320` bytes)
  - `processor_digest`: `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`
  - `image_preprocessing_digest`: `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`
  - `semantic_space_id`: `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`
- **Snapshot:** `snapshot_id = 130ed4eb6b4f4fdba8821ae0919cd918`, `manifest_sha256 = 3685a5a6a58b4a312d0cfaa38cba917677d4def5ea23353df53d92c116910a38` (`evidence_state = REAL_SNAPSHOT_VERIFIED`)
- **Probe & Timing:** `probe_digest = 349836edb218ef114cf2c8a2678b22c5fb727c24e8bf2ee1f26377518e27baa6`, `stream_index = 0`, `timebase = 1/600`
- **Generation:** `generation_id = 648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508`, `manifest_digest = ad03716e65c9a80a24d6839d849e9119296d664c8833cbcdb42119150ca10067`, `source_sample_count = 59`, `committed_vector_bytes = 181248`
- **Query:** `"a line of ballet students standing in a dance studio"` (`digest = 432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d`, `top_k = 5`)
- **Report:** `attempt_id = m3-real-accept-01`, `report_kind = vip_fvs.query_driven_semantic_report.v1`, file SHA-256 `27441de41f5eed2cd72acd81208bcaada447afd4a285709e33d7b1b4c366ffe9`, canonical `report_digest = 876dacda1c87dd037eee78c1a68b1f66a88600100101db53d302d4339590e3ef`

## 4. Top-5 Results and 2026-09-21 Q2 Pilot Parity

All five candidates carry `POINT` semantic locations (`time_domain = semantic_seconds`, `window_width_seconds = NOT_OBSERVED`), `relevance.evidence_class = MATCHED` (`binding_eligible = false`), and `timing.evidence_class = MEASURED` (`timebase = 1/600`). Rankings, `row_id`s, and `source_pts` match [normalized-results.json](https://github.com/Centaurioun/video-intelligence-pipeline/blob/952b7ff1c45e093ddba2e5593d40c04bfa02cb4c/docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json) 100%:

| Rank | `row_id` | `source_pts` (`1/600`) | `POINT` (s) | M3 Score | 2026-09-21 Q2 Score | `\|Δ\|` |
|---:|---:|---:|---|---:|---:|---:|
| 1 | 13 | 35110 | `3511/60` | 0.15959518 | 0.15959513 | `4.66e-08` |
| 2 | 18 | 48620 | `2431/30` | 0.15234974 | 0.15234974 | `2.67e-10` |
| 3 | 14 | 37810 | `3781/60` | 0.15101352 | 0.15101351 | `1.33e-08` |
| 4 | 31 | 83730 | `2791/20` | 0.13515897 | 0.13515894 | `3.10e-08` |
| 5 | 29 | 78330 | `2611/20` | 0.13404837 | 0.13404834 | `3.25e-08` |

## 5. Evidence Distinction and Non-Claims

- **`MEASURED`:** Report file SHA-256, canonical `report_digest`, index/snapshot manifest SHA-256 digests, probe canonical SHA-256, SQLite `generation_state` (`59` active samples), and `source_pts` in `1/600` timebase.
- **`MATCHED`:** Top-5 semantic similarity candidates (`binding_eligible: false`) and 100% `row_id`/`source_pts` parity with the 2026-09-21 Q2 pilot.
- **`AGENT_REPORTED`:** Prior execution-turn `exit_code = 0` / MPS inference observation and post-run source/weights SHA-256 immutability checks (the raw video and model weights were not re-opened or re-hashed during the subsequent read-only independent audit).
- **`NOT_OBSERVED`:** `total_eligible` (`top_k = 5` saturated), `cryptographic external owner signature`, `semantic event bounds`, `editorial suitability`, `VISUALLY_OBSERVED` visual review, SigLIP2 execution, full-archive scale, real edit cut boundaries, and Gate promotion.

**Non-claims:** This single-video SigLIP v1 acceptance does **not** establish SigLIP2 readiness, full-archive scale, visual correctness, real edit cut boundaries, production render/export eligibility, or Gate promotion.
