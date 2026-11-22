# Prospective 5+5 AI-Assisted Retrieval Relevance Panel Protocol

**Status:** `PROSPECTIVE_AI_ASSISTED_DIAGNOSTIC` (`GOLD_ACCEPTED=false`, `human_gold_accepted=false`)  
**Governing Decisions:** `docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md`, `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md` (§3.1–3.8, §6.2), `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` (frozen historical reference)  
**Execution Boundary:** Offline diagnostic specification and simulated fixture scaffolding ONLY. This document grants **zero** authority for external ChatGPT/Gemini API calls, browser automation, real or protected archive media access, model/weight downloads, SigLIP2 fine-tuning, Gate promotion, or production export.

---

## 1. Purpose, Non-Retroactivity, and Authority Separation

1. **`AI_ASSISTED_DIAGNOSTIC` vs. `HUMAN_GOLD_BENCHMARK`:**  
   This protocol specifies a prospective, offline-verifiable **5+5 AI-assisted diagnostic panel** (5 blind simulated or externally collected ChatGPT sessions + 5 blind simulated or externally collected Gemini sessions) to evaluate retrieval candidate relevance, measure within-family variance and cross-family disagreement, and route high-risk and randomly audited cases to human review without forcing a single human Owner to label hundreds of cells upfront.
2. **Non-Retroactive Preservation of Frozen Historical Protocol:**  
   `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` (12 queries `Q-I01-F01`–`Q-I03-F04`, 59 sampled frames × 3 intents = 177 cells, `GOLD_ACCEPTED=false`, two independent human reviewers + third adjudicator) and its accompanying historical artifacts (`RESULTS_SUMMARY.md`, `experiments/retrieval_quality/metrics.py`, `experiments/retrieval_quality/review_input.py`, `experiments/retrieval_quality/REVIEW_FIXTURE_PROTOCOL.md`) are **strictly frozen and unmodified**. Results produced under this prospective 5+5 AI panel protocol **never** retroactively satisfy, rewrite, or complete the historical 177-cell human benchmark.
3. **Hard Prohibition on Human-Authority Impersonation:**  
   AI panel agreement is **never** human ground truth. Every output MUST carry `human_gold_accepted=false` and `gold_accepted=false`. Emitting `HUMAN_GOLD_ACCEPTED`, `accuracy_probability`, `"overall AI accuracy"`, or `"human review complete"` from AI majority votes is strictly prohibited.
4. **No Automatic Training or Gate Promotion:**  
   Diagnostic findings may inform future separately authorized research plans, but do **not** automatically fine-tune SigLIP2, alter Gate 0–3 contracts, or authorize production rendering/export.

---

## 2. Blind Evaluation Packet Structure and Restricted Source Bridge

All 10 panel runs MUST evaluate an **identical, frozen, digest-pinned blind evaluation packet** containing zero source paths, retrieval ranks, retrieval scores, gold labels, or peer AI votes.

### 2.1 Blind Packet Files
1. `manifest.json`:
   - `schema_version`: `"vip_fvs.ai_panel_packet.v1"`
   - `eval_id`, `synthetic_fixture_id` (`"synthetic-fixture-..."` for synthetic runs)
   - `rubric_version`, `presentation_seed`
   - Neutral opaque `candidate_id` list (e.g., `cand_<hex>`) and safe image descriptors (no source paths, filenames, ranks, scores, or occurrence/revision IDs)
   - Declared 5+5 session manifest (5 `chatgpt` + 5 `gemini` `run_id`s) and deterministic per-run randomized candidate presentation permutations (`presentation_permutations`)
   - Canonical SHA-256 digests: `intents_digest`, `rubric_digest`, `schema_digest`, `manifest_digest`, `packet_digest`, and optional `bridge_digest`
2. `intents.json`:
   - Intent IDs, human-facing intent labels, strict/broad/negative/uncertain criteria, and `PRIOR_KNOWN` / `UNSEEN` status.
   - Exact sensitive query strings and private corpus metadata are excluded from public artifacts and stored only under restricted access control.
3. `instructions.md`:
   - Blind visual-evidence-only judging instructions; explicitly forbids lookup, ranking inference, or cross-session reference.
4. `response.schema.json`:
   - Closed 12-field JSON schema required for every `(candidate_id, intent_id, run_id)` judgment record.
5. `images/` (including `images/descriptors.json` in offline packets):
   - Safe, authorized synthetic or authorized-resolution image descriptors/derivatives only.
   - Historical low-resolution thumbnails (e.g., `90×160`) MUST NOT be upscaled to simulate detail; insufficient resolution MUST be recorded as `NOT_ASSESSED`.
   - `file_opened` or upload acknowledgment alone does **not** prove all images were inspected; every declared `(candidate_id, intent_id)` cell must appear explicitly in validated responses.

### 2.2 Separate Restricted Source Bridge
Mapping `candidate_id -> {frame_id, source_id, source_revision_sha256, occurrence_id, selected_stream_index, integer_pts, timebase, thumbnail_provenance}` MUST live in a **separate local access-controlled bridge** (`CandidateBridgeEntry`) bound to the blind packet only via `bridge_digest`. Bridge fields MUST NEVER leak into `manifest.json`, `intents.json`, `instructions.md`, or AI-facing prompts.

---

## 3. 5+5 Panel Composition, Session Isolation, and Epistemic Limits

1. **Panel Composition:**  
   Each complete panel run declares exactly **10 sessions**: 5 `chatgpt` sessions (`provider_family="chatgpt"`) and 5 `gemini` sessions (`provider_family="gemini"`), each with a unique `run_id`.
2. **Epistemic Non-Independence Warning:**  
   **Ten AI sessions are NOT ten independent human experts.** For example, 177 cells × 10 runs = 1,770 run-level decisions are *repeated correlated evaluations of 177 cells*, not 1,770 independent statistical samples. Repeated sampling measures within-family stochastic variability and cross-family divergence; it cannot eliminate shared correlated mistakes (e.g., 10/10 confidently wrong labels).
3. **Blind Isolation & Presentation Randomization:**  
   - Sessions have zero visibility into retrieval ranks, similarity scores, source identities, gold labels, or other sessions' outputs.
   - Each `run_id` receives an independent deterministic permutation of `candidate_id`s derived from `(eval_id, run_id, presentation_seed)`, verified as a strict bijection.
4. **Model Version / Plan Drift Tracking:**  
   Every response record MUST record `model_id_if_observed` (or `None` / `"NOT_OBSERVED"` when hidden). Within-family model version differences across the 5 runs (e.g., `gpt-5-a` vs `gpt-5-b`) MUST be detected and surfaced (`model_drift_detected=true`) rather than silently pooled as homogeneous repeats.
5. **Evaluation Budget & Smoke Boundaries:**  
   Panel repeat counts (`5+5`) are governed by a versioned `evaluation budget` (compute, time, and session limits); any future live session workflow requires a separate bounded synthetic smoke test (verifying file readability, JSON completeness, and egress policy) rather than assuming unlimited automation.

---

## 4. Relevance Grades, Canonical Evidence `basis`, and Visual-Criteria Rules

### 4.1 Six Allowed `grade` Values
1. `STRICT`: Direct, unambiguous visual match to the intent's defining criteria.
2. `BROAD_ONLY`: Defensible partial or contextual match useful for retrieval (broad relevance axis = `STRICT ∪ BROAD_ONLY`), not meeting all strict criteria.
3. `IRRELEVANT`: Clearly does not match the intent criteria.
4. `UNCERTAIN`: Image was observed (`image_observed=true`), but visual evidence is ambiguous or borderline; requires non-empty `uncertainty` explanation.
5. `UNJUDGED`: Cell was missing, refused, timed out, or unrecoverable in partial-diagnostic inspection.
6. `NOT_ASSESSED`: Image was unavailable, unreadable, occluded at packet level, or insufficient resolution (`image_observed=false`).

### 4.2 Canonical `basis` Alignment
Consistent with `ADR-0004` Decision C and `QUERY_AND_LABEL_PROTOCOL.md`, the five canonical evidence classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`, while `NOT_OBSERVED` is an availability/status marker (never an evidence class). For blind visual frame evaluation:
- When `grade` is `NOT_ASSESSED` or `UNJUDGED`: `basis` MUST be `"NOT_OBSERVED"`.
- When `grade` is `STRICT`, `BROAD_ONLY`, or `IRRELEVANT`: `image_observed` MUST be `true`, and `basis` MUST be `"VISUALLY_OBSERVED"` or `"EDITORIAL_INFERENCE"`.
- When `grade` is `UNCERTAIN`: `basis` MUST be `"VISUALLY_OBSERVED"` or `"EDITORIAL_INFERENCE"` when `image_observed=true`, or `"NOT_OBSERVED"` when `image_observed=false`.
- `MEASURED`, `MATCHED`, and `AUDIO_OBSERVED` are rejected for blind single-frame visual AI responses.
- Any numeric self-reported confidence (if ever recorded outside the closed 12-field envelope) is an uncalibrated producer self-report and MUST NEVER be averaged into `accuracy_probability`.

### 4.3 `image_observed` Consistency Invariants
- `image_observed` MUST be a strict JSON boolean (`true` or `false`; integers `0`/`1` and strings `"true"`/`"false"` are rejected).
- `image_observed == false` **forbids** definitive grades (`STRICT`, `BROAD_ONLY`, `IRRELEVANT`).
- `image_observed == true` **forbids** `NOT_ASSESSED`.
- Packet descriptors with `readable == false` **forbid** `image_observed == true` and all assessed grades (`STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNCERTAIN`), failing closed with `UNREADABLE_IMAGE_GRADED`; unreadable candidates MUST be recorded as `NOT_ASSESSED` (or `UNJUDGED` under partial coverage).

### 4.4 Broad `'çocuklar'` / `children` Visual-Criteria Rule
When evaluating intents using broad user vocabulary such as `'çocuklar'` / `'children'` (e.g., dance/ballet students across age ranges):
- Do **not** treat the user word as a requirement to infer exact chronological age from a single frame.
- Ground judgments in directly visible domain cues (`students`, `dancers`, `class`, `barre`, `stage`, `costume`, `rehearsal`, etc.).
- Do **not** assert unverified `teacher` or `audience` roles unless visually unambiguous in the frame; record ambiguity via `UNCERTAIN` and explicit `uncertainty`.

---

## 5. Exact 12-Field Response Schema & Fail-Closed Import Rules

Every imported `(candidate_id, intent_id, run_id)` JSON record MUST contain **exactly** the following 12 scalar fields (no missing fields, no extra fields):

| # | Field | Type & Constraints |
|---|---|---|
| 1 | `eval_id` | Non-empty `str`; must match frozen packet `eval_id` |
| 2 | `run_id` | Non-empty `str`; must be declared in frozen 5+5 session manifest |
| 3 | `provider_family` | `"chatgpt"` or `"gemini"`; must match `run_id` declaration |
| 4 | `model_id_if_observed` | Non-empty `str` or `null` (excluded from within-family drift sets when `null` or `"NOT_OBSERVED"`) |
| 5 | `candidate_id` | Non-empty `str`; must exist in frozen packet `candidates` |
| 6 | `intent_id` | Non-empty `str`; must exist in frozen packet `intents` |
| 7 | `grade` | Exact enum: `STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNCERTAIN`, `UNJUDGED`, `NOT_ASSESSED` |
| 8 | `basis` | Exact enum: `VISUALLY_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED` |
| 9 | `rationale` | `str`; mandatory non-empty for assessed grades; leakage/injection checked |
| 10 | `uncertainty` | `str` or finite number in `[0.0, 1.0]`; mandatory non-empty `str` when `grade == "UNCERTAIN"` |
| 11 | `image_observed` | Strict `bool` |
| 12 | `response_hash` | Lowercase 64-hex SHA-256 matching canonical JSON digest of the 11 content fields |

### Fail-Closed Validation & Raw Immutability
1. **Strict JSON Parsing:** Decode bytes with strict UTF-8 (`errors="strict"`), reject lone UTF-16 surrogates (`\ud800`–`\udfff`), reject NUL/disallowed control bytes, reject duplicate keys (`object_pairs_hook`), reject `NaN`/`Infinity`/`-Infinity` (`parse_constant`) and non-finite float overflow (`parse_float`, e.g., `1e500`), and reject nested `dict`/`list` injection inside any of the 12 scalar fields.
2. **Identity & Grid Integrity:** Fail closed on `eval_id` mismatch, `packet_digest` mismatch, undeclared `run_id`/`candidate_id`/`intent_id`, duplicate `intent_id`, `provider_family` mismatch, duplicate `(candidate_id, intent_id, run_id)` cells, schema drift, or text/rank/score/`source_id` leakage.
3. **Partial Coverage:** By default (`allow_partial_coverage=false`), any missing `(candidate_id, intent_id, run_id)` cell fails closed (`INCOMPLETE_PANEL_COVERAGE`). In explicit diagnostic partial mode (`allow_partial_coverage=true`), missing cells are materialized explicitly as `UNJUDGED` (`basis="NOT_OBSERVED"`), flagged `PARTIAL_COVERAGE`, and blocked from `AI_CONSENSUS_PROVISIONAL`.
4. **Raw Response Immutability:** Record `raw_bytes_sha256 = sha256(raw_bytes)` on import, walk parent directories via `os.lstat` to reject symlinked parents even when `root=None`, read files with `O_RDONLY | O_NOFOLLOW` (`S_ISREG`, `st_nlink == 1`, path containment), and write immutable artifacts exclusively via `O_CREAT | O_EXCL | O_NOFOLLOW` so raw response files can **never** be overwritten.

---

## 6. Honest Missingness, Family-Aware Diagnostics, and Statistical Caveats

1. **Honest Missingness:**  
   `NOT_ASSESSED`, `UNJUDGED`, and missing cells are **never** coerced to `IRRELEVANT` or `0` and **never** silently dropped from denominators. Every family summary reports `expected_runs = 5`, `assessed_count`, `not_assessed_count`, `unjudged_count`, `missing_count`, and `coverage_rate = assessed_count / 5`. Preserved pool semantics from `QUERY_AND_LABEL_PROTOCOL.md` / `metrics.py` (`NOT_DEFINED_NO_POSITIVES`, `NOT_COMPUTABLE_INCOMPLETE_POOL`) remain unchanged.
2. **Per-Family & Combined Metrics (per `(candidate_id, intent_id)` cell):**
   - Grade counts across all 6 grades.
   - Within-family `modal_grades` (tie-preserving sorted tuple over `ASSESSED_GRADES`), `modal_grade` (`None` on tie or zero assessed votes), `modal_share` (`modal_count / assessed_count`), `modal_share_expected` (`modal_count / 5`).
   - Base-2 Shannon entropy over `ASSESSED_GRADES`: $H_f = -\sum_{g} p_g \log_2 p_g$ (`0.0` when unanimous, `None` when `assessed_count == 0`).
   - Within-family pairwise agreement $A_f = \frac{\sum_g c_g(c_g - 1)}{N(N - 1)}$ for $N = \text{assessed\_count} \ge 2$.
   - Cross-family Total Variation Distance ($\text{TVD} = \frac{1}{2}\sum_g |P_{\text{chatgpt}}(g) - P_{\text{gemini}}(g)|$), base-2 Jensen-Shannon Divergence ($\text{JSD}$), and ordinal relevance gap over `{IRRELEVANT: 0, BROAD_ONLY: 1, STRICT: 2}` distinguishing `ADJACENT_RELEVANCE_GAP` (`STRICT` vs `BROAD_ONLY`, distance 1) from `OPPOSED_EXTREME` (`STRICT` vs `IRRELEVANT`, distance 2; e.g., `5 STRICT` vs `5 IRRELEVANT` critical anomaly).
3. **Statistical & Decomposition Caveats:**
   - Standard inter-rater statistics (Cohen's kappa, Krippendorff's alpha) MUST NOT be reported as independent human-rater reliability because the 5+5 sessions are dependent repeated runs within two model families.
   - Separate evaluation axes (`candidate_coverage`, `rank/relevance`, `edit_utilization`) MUST remain distinct; no single `"overall AI accuracy"` metric is permitted.

---

## 7. Provisional Consensus, Seeded Random Audit, and 5-Tier Human Review Queue

1. **`AI_CONSENSUS_PROVISIONAL` Gate (Prospective Example Threshold):**  
   A cell enters `AI_CONSENSUS_PROVISIONAL` only when **both** families (`chatgpt` and `gemini`) have:
   - zero `NOT_ASSESSED`, `UNJUDGED`, or missing cells (`assessed_count == 5` per family, or zero missingness blockers under policy),
   - a unique definitive `modal_grade` in `{"STRICT", "BROAD_ONLY", "IRRELEVANT"}`,
   - identical family modes (`modal_grade_chatgpt == modal_grade_gemini`), and
   - `modal_count >= consensus_min_votes` (prospective default `4` of `5`) in **each** family.  
   These thresholds are prospective diagnostic settings, not calibrated human-acceptance guarantees.
2. **Deterministic Seeded Random Consensus Audit:**  
   Even `10/10` agreement can reflect a shared correlated error. From the canonically sorted `(candidate_id, intent_id)` pool of `AI_CONSENSUS_PROVISIONAL` cells, a local seeded PRNG (`random.Random(audit_seed)`) selects a reproducible audit sample (`k = min(N, max(min_audit_sample, ceil(N * audit_rate)))` when `N > 0` and `audit_rate > 0`). No fixed batch size (e.g., "always 3 checks") is promised.
3. **5-Tier Prioritized Human Review Queue (`HUMAN_PENDING`):**  
   Every cell requiring adjudication, inspection, or audit is deduplicated to its highest-urgency tier (`1` highest to `5` lowest):
   - **Tier 1 (`OPPOSED_FAMILY_CONSENSUS`):** High-confidence cross-family opposition (`OPPOSED_EXTREME`, e.g., `5 STRICT` vs `5 IRRELEVANT`).
   - **Tier 2 (`WITHIN_FAMILY_INSTABILITY_OR_ADJACENT_SPLIT`):** Within-family instability (`3/2` split, modal tie, high entropy, `UNCERTAIN` mode) or `ADJACENT_RELEVANCE_GAP` (`STRICT` vs `BROAD_ONLY`).
   - **Tier 3 (`INSUFFICIENT_VISUAL_OR_SEMANTIC_UNCERTAINTY`):** `NOT_ASSESSED`, `UNJUDGED`, partial missingness, semantic `UNCERTAIN` votes, or within-family model drift (`REVIEW_REQUIRED`).
   - **Tier 4 (`HIGH_EDITORIAL_IMPACT`):** High-editorial-impact Reels candidates not already in Tiers 1–3.
   - **Tier 5 (`RANDOM_CONSENSUS_AUDIT`):** Seeded random audit sample from `AI_CONSENSUS_PROVISIONAL`.
4. **Blind Human Review & Offline Owner Handling:**  
   - Human review exports project queued items at frame/candidate level with associated intents while **stripping all AI votes, AI grades, AI rationales, and retrieval ranks/scores**.
   - When the human Owner is offline or defers review, automated diagnostics complete and emit `HUMAN_PENDING` queue items without blocking or fabricating `"human review complete"`.

---

## 8. Prohibited Claims and Protocol Stop/Closeout States

- **Prohibited Labels/Claims:** `HUMAN_GOLD_ACCEPTED`, `accuracy_probability`, `"human review complete"` derived from AI consensus, `"10 independent experts"`, `"overall AI accuracy"`.
- **Closeout Report Schema:** Emitted diagnostic reports use `schema_version = "vip.ai_panel_review.v1"` with explicit `human_gold_accepted = false`, `gold_accepted = false`, `provisional_only = true`, and `dependent_repeated_sessions_notice = true`.
- **Stop & Closeout States:**
  - `READY_FROZEN`: Blind packet and 5+5 session manifest validated and digest-bound.
  - `STOP_FREEZE_MISMATCH`: Packet, manifest, intents, rubric, or response hash mismatch.
  - `STOP_INCOMPLETE_PROVENANCE`: Missing bridge/run identity or unsafe symlink/hardlink/path escape.
  - `STOP_VALIDATION_FAILED`: Schema drift, JSON injection, leakage, duplicate/undeclared ID, or unpermitted partial coverage.
  - `CLOSED_PARTIAL_DIAGNOSTIC`: Diagnostic analysis completed with `allow_partial_coverage=true` or `NOT_ASSESSED`/`UNJUDGED` cells preserved explicitly and queue items in `HUMAN_PENDING`.
  - `CLOSED_DIAGNOSTIC`: Full 5+5 diagnostic analysis completed with provisional routing, random audit selection, and `HUMAN_PENDING` queue; `human_gold_accepted=false`.
