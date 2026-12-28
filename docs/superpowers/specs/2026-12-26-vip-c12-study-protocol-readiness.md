# VIP-FIN-26 `C12` Independent Paired-Study Protocol Readiness & Template

**Status:** `PREPARED_ONLY — REQUIRES JOINT FREEZE WITH C11 + B12 AT C22`

**Gold / Execution State:** `GOLD_ACCEPTED=false` · `human_gold_accepted=false` · `STUDY_EXECUTION=NOT_AUTHORIZED` (`0` queries executed; `0` real media accessed; `0` model/MPS loads)

**Lane / Governing Scope:** `M2-StudyPrep` (`C12`) under `VIP-TW-RUL-001` (`M0_M1A_M1B_M2 = AUTHORIZED_WITHIN_DEFINED_SCOPE`, `M3_OPERATIONAL_QUALIFICATION = HELD`)

**Frozen Historical References Preserved Unmodified:**
- `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` (`4b950d07028865cc5383f6e45f3a824b790ed699`)
- `docs/agent-runs/vip-retrieval-quality-01/PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md` (`8de716edbc8bccb09ab6361ce9a6f6ced0c5e8b9`)
- `docs/agent-runs/vip-retrieval-quality-01/TOKENIZER_AND_RUNTIME_RECONCILIATION.md` (`4cb5f97a11a2462c870a645d66c38104a53385e4`)
- `RC03` (`24a2211ccfd5e75fc782b35914f704fd3ca90d47`): `src/vip_fvs/retrieval_study_run.py` (`cf53fc91ec6f5269f8dd458135efbc0b94b6c0a4`) & `src/vip_fvs/retrieval_study_adapter.py` (`b6dfafcfaf6d69202641f75048736d91c9d9f7bd`)

---

## 1. Purpose, Non-Retroactivity, and Authority Boundary

This specification delivers the `VIP-FIN-26` `C12` preparation artifact (`REQ_SUPPORTED`):
1. A **complete readiness audit** cross-checking existing `vip-retrieval-quality-01` protocol artifacts, `C12` requirements (`docs/superpowers/plans/2026-12-17-vip-discovery-finish.md` §3, `docs/superpowers/plans/2026-12-17-vip-discovery-packets.md`, `SPEC_SURFACES_AND_M2.md` §4), and the `C21` scorer implementation (`StudyRunSpec`, `ArmSpec`, `run_study`, `recompute_metrics`).
2. A **ready-to-freeze `C12` paired-study protocol template** (24–30 English intents structure, lineage/group-disjoint partitioning, blinding & zero-score-leakage invariants, ordinal rubric, and provisional thresholds) that remains **`PREPARED_ONLY`** until jointly frozen with `C11` (Custodian admission, `5–10` videos) and `B12` (bounded local EG2 runtime profile) at `C22` (`RUL-130B` / `M3-Held`).

**Strict Boundary Invariants:**
- **Non-Retroactivity:** Nothing in this document modifies, completes, or supersedes the frozen historical 12-query / 177-cell protocol (`QUERY_AND_LABEL_PROTOCOL.md`, `GOLD_ACCEPTED=false`) or the `PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md` diagnostic specification.
- **No AI-as-Gold Substitution:** Track E 5+5 AI panel consensus (`AI_CONSENSUS_PROVISIONAL`, `human_gold_accepted=false`) is strictly diagnostic and **MUST NOT** be fed into `C21` `adjudicated_labels` or counted as `C23` human gold.
- **No Study Execution / No Real Media / No Model Access:** Preparing `C12` grants zero authority to read private corpus media, generate study queries against live corpora, load EG2 weights, or invoke external providers.

---

## 2. `VIP-FIN-26` `C12` Readiness Audit & Cross-Check Against `C21` (`StudyRunSpec` / `ArmSpec`)

### 2.1 Existing Protocol Artifact Audit

| Artifact / Source | Verified Blob / Anchor | Reusable Invariants for `C12` | Identified Gaps / Boundary Constraints for `VIP-FIN-26` `C12` |
|---|---|---|---|
| `QUERY_AND_LABEL_PROTOCOL.md` | `4b950d07...` | Pre-ranking freeze + cryptographic digest; `PRIOR_KNOWN` vs `UNSEEN` tracking; 2 independent human reviewers + 3rd adjudicator without ranks/scores; honest incomplete/no-positive handling (`UNJUDGED` != negative, `NOT_DEFINED_NO_POSITIVES`, `NOT_COMPUTABLE_INCOMPLETE_POOL`); deterministic tie order; explicit `READY_FROZEN` / `STOP_*` / `CLOSED_*` states. | Scoped to historical single-source 12-query (`Q-I01-F01`–`Q-I03-F04`), 59-frame binary strict/broad rubric. Does **not** cover paired `semantic` vs `metadata` multi-video arms, `metadata_forced_top_k_sensitivity`, 3-level ordinal usefulness (`NOT_USEFUL`/`PARTLY_USEFUL`/`USEFUL`), linear/quadratic weighted kappa, `confirmed_no_match` false-positive tracking, or small-gallery `Top-1`/`Top-3` secondary diagnostics. Preserved frozen. |
| `PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md` | `8de716ed...` | Blind permutation hygiene; strict JSON/scalar isolation; `image_observed` vs `NOT_ASSESSED`/`UNJUDGED` missingness separation; canonical 5 evidence classes vs `NOT_OBSERVED`; broad vocabulary handling (e.g., `'çocuklar'`/`children` cues without unverified age/role fabrication). | Explicitly Track E `AI_ASSISTED_DIAGNOSTIC` (`human_gold_accepted=false`). Prohibits Cohen's kappa on dependent repeated AI runs and prohibits feeding AI votes as human ground truth. Must remain decoupled from `C23` human adjudication. |
| `TOKENIZER_AND_RUNTIME_RECONCILIATION.md` | `4cb5f97a...` | Demonstrates static loader/profile digest pinning (`model_id`, `revision`, weights/processor/image-preprocessing digests, explicit attention mask, finite/unit-norm guards) and historical provenance rules for tokenizer warnings (`49406`/`49407`). | Static review targets legacy SigLIP2 path (`50a92a3f...`, `experiments/persistent_local_index/`), where `49406`/`49407` remained open on `AUTHENTIC_SESSION_REQUIREMENTS`. `VIP-FIN-26` `C12`/`C22` uses the `B11`/`B12` pinned EG2 runtime (`eg2_model_loader.py`, `eg2_runtime.py`). At `C22`, `StudyRunSpec.model_tool_identity` and `retrieval_config_digests` must bind the exact `B12` EG2 model/processor/tokenizer identity and record any active runtime/tokenizer warnings in provenance without post-hoc retuning. |
| `retrieval_study_run.py` & `retrieval_study_adapter.py` (`C21`) | `RC03` `24a2211c` (`cf53fc91...`, `b6dfafcf...`) | Pure I/O-free orchestration (`StudyRunSpec`, `ArmSpec`, `PairResult`, `run_study`, `recompute_metrics`) with HMAC-derived blind `judge_id`s, `top_k=5` primary + `top_k=10` secondary, sensitivity separation, ordinal kappa, no-match tracking, and canonical `artifact_digest`. | **Absent on `main` (`61fcf01c`) & `d2f6325f`** until `M2-Scorer` (`C21`) converges it onto the Teamwork integration branch. Detailed contract cross-check and specific `C12`/`C21` readiness findings are audited in §2.2 below. |

### 2.2 Detailed Cross-Check: `C12` Requirements vs. `C21` `StudyRunSpec` / `ArmSpec` Contract

Every requirement in `VIP-FIN-26` `C12` is audited below against the exact code in `24a2211c:src/vip_fvs/retrieval_study_run.py` and `24a2211c:src/vip_fvs/retrieval_study_adapter.py`:

1. **Comparison Arms (`ArmSpec` & `_ALLOWED_ARMS`):**
   - **Verified in `C21`:** `retrieval_study_run.py` hard-enforces `_ALLOWED_ARMS = {"semantic": "PRIMARY", "metadata": "PRIMARY", "metadata_forced_top_k_sensitivity": "SENSITIVITY"}`. `_validate_spec()` requires all three arms to be declared in `StudyRunSpec.arms` with exact roles and one unique 64-hex lowercase SHA-256 digest per arm in `retrieval_config_digests`.
   - **Metadata arm policies:** `rank_metadata_videos()` ignores `MetadataVideo.semantic_score`, normalizes with NFKC + casefold, tokenizes on `[^\W_]+`, and scores by distinct query-token intersection count across `(title, description, *tags)`. `video_candidates_from_metadata_ranking()` binds `zero_match_policy="MATCHES_ONLY"` strictly to `arm_id="metadata"` (rejecting `score == 0`) and `zero_match_policy="FORCED_TOP_K"` strictly to `arm_id="metadata_forced_top_k_sensitivity"`.
   - **Sensitivity isolation:** `run_study()` computes `primary_metrics_k5` / `primary_metrics_k10` strictly over `("semantic", "metadata")`, and `sensitivity_metrics_k5` / `sensitivity_metrics_k10` over `("metadata_forced_top_k_sensitivity",)` plus paired `semantic - metadata_forced_top_k_sensitivity` deltas. Sensitivity results never alter primary denominators or primary paired video difference.
   - **Video-only metadata constraint:** `run_study()` sets `metadata_has_moment_localization=False`. Consequently, `endpoint_applicability` reports `video_discovery="EVALUABLE"` for all arms, while `moment_usefulness`, `temporal_localization`, and `paired_moment_lift` for `metadata` are `"NOT_APPLICABLE"` (`reason="METADATA_HAS_NO_MOMENT_LOCALIZATION"`). `semantic` reports `absolute_semantic_moment_utility`, and `localization_overlap()` returns `NOT_EVALUABLE` (`reason="NO_INDEPENDENT_REFERENCE"`) unless independent gold PTS intervals exist.
   - **Readiness Gap (Owned by `M2-Scorer` `C21`, NOT `M2-StudyPrep`):** `pair_result_from_personal_local_search()` adapts a single-result shape carrying `.snapshot_sha256` and `.hits` (with `.occurrence_id`, `.source_revision_id`, `.rank`, `.score`, `.stream_index`, `.timebase_num`, `.timebase_den`, `.start_pts`, `.end_pts_exclusive`, `.window_fingerprint`), plus a frozen `video_id_by_occurrence` map. `M2-Scorer` must verify/converge adapters from `B22` `PersonalLocalLibrarySearchResult` and `B21` metadata inputs into `PairResult` so generated outputs reach `run_study()` cleanly across all three arms.

2. **Cutoffs: `top_k=5` Primary, `top_k=10` Secondary, & Small-Gallery `Top-1` / `Top-3` Diagnostics:**
   - **Verified in `C21`:** `run_study()` validates `1 <= rank <= 10` (`INVALID_CANDIDATE_RANK`, `CANDIDATE_LIMIT_EXCEEDED`) and emits four metric bundles on `StudyRunResult`: `primary_metrics_k5` (`top_k=5`), `primary_metrics_k10` (`top_k=10`), `sensitivity_metrics_k5` (`top_k=5`), and `sensitivity_metrics_k10` (`top_k=10`). Primary video success per query is `>= 1` `USEFUL` video in top 5 (`video_useful_lower` / `query_success`), with `top_k=10` as secondary.
   - **Verified Gap (`Small-Gallery Top-1 / Top-3`):** Under `C11`, an admitted pilot corpus has **5–10 videos** (`< 5` eligible videos is inconclusive). With `|G| = 5`, `top_k=5` can return up to the entire gallery (`100%` gallery coverage), blunting discrimination between arms. `2026-12-17-vip-discovery-finish.md` §3 requires: *"With only five videos Top-5 may exhaust the gallery. Preregister Top-1 and Top-3 as secondary diagnostics and show gallery size and returned counts. If the endpoint cannot discriminate, record inconclusive, never switch the primary post hoc."*
   - **Finding:** `StudyRunResult` in `24a2211c:src/vip_fvs/retrieval_study_run.py` does **not** currently populate `k=1` (`Top-1`) or `k=3` (`Top-3`) summaries directly in `run_study()`, although `retrieval_study_adapter.recompute_metrics(top_k=k, ...)` supports any positive integer `k` when passed `rank <= k` subsets.
   - **Readiness Disposition:**
     1. `C12` freezes `top_k=5` as the **immutable primary endpoint** (`primary_metrics_k5`) and forbids post-hoc primary switching to `Top-1` or `Top-3`.
     2. `C12` preregisters `top_k=10` (`primary_metrics_k10`) plus **`Top-1` (`top_k=1`) and `Top-3` (`top_k=3`) secondary small-gallery diagnostics**, together with disclosed gallery size `|G|` and returned video/moment counts per `(query_id, arm_id)`.
     3. Before `C22` freeze, `M2-Scorer` (`C21`) or the `C24` deterministic analysis wrapper computes `recompute_metrics(top_k=1, ...)` and `recompute_metrics(top_k=3, ...)` over the same sealed `private_rankings` (`rank <= 1` and `rank <= 3`) and frozen `adjudicated_labels` without altering `primary_metrics_k5`/`k10` semantics.

3. **Ordinal Labels, Consistency Rules, & Linear / Quadratic Weighted Kappa:**
   - **Verified in `C21`:** `recompute_metrics()` enforces the 3-level ordinal scale `{"NOT_USEFUL": 0, "PARTLY_USEFUL": 1, "USEFUL": 2}` coupled with `judgeability in {"JUDGEABLE", "CANNOT_JUDGE"}`:
     - Video judgments (`video_judgments[judge_id]`): `judgeability="JUDGEABLE"` requires `usefulness in {"NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"}`; `judgeability="CANNOT_JUDGE"` requires `usefulness is None`.
     - Moment labels (`labels[candidate_id]`): `judgeability="JUDGEABLE"` requires `useful: bool` AND `moment_usefulness in {"NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"}` (or `0/1/2`) with strict equality `useful == (score == 2)` (`CONFLICTING_USEFULNESS_BOOLEAN_AND_ORDINAL` otherwise). `CANNOT_JUDGE` forbids non-`None` ordinal values on paired labels (`ORDINAL_LABEL_ON_UNJUDGEABLE_PAIR`).
     - Agreement metrics: `judgeability_agreement`, `ordinal_exact_agreement`, 3×3 `ordinal_agreement_counts` (with marginals, `valid_pair_count`, `excluded_pair_count`), and `ordinal_weighted_agreement`:
       - **`LINEAR` (`ordinal_agreement_designation["primary"] = "LINEAR"`):** $w_{ij} = 1 - |i - j| / 2$.
       - **`QUADRATIC` (`ordinal_agreement_designation["sensitivity"] = ("QUADRATIC",)`):** $w_{ij} = 1 - (i - j)^2 / 4$.
       - Exact `Fraction` arithmetic; returns `"NOT_EVALUABLE"` (`reason="DEGENERATE_KAPPA_DENOMINATOR"`) when $P_e = 1$ or `ordinal_pairs` is empty.
   - **Important `C21` Observation for `C12`/`C23`:** In `24a2211c:retrieval_study_run.py`, `ordinal_weighted_agreement` is accumulated over `labels` (moment-level rows carrying `judgeability_labels` and `usefulness_labels`), whereas `video_judgments` accepts adjudicated single labels (`{"judgeability", "usefulness"}`) and `StudyLabels.independent` is frozen separately by `freeze_study_labels()`. For `C12`/`C23`, independent reviewer pairs `(Judge A, Judge B)` MUST be preserved in `StudyLabels.independent` for **both** video-level and moment-level `judge_id`s so `C24` reports exact agreement and linear/quadratic weighted kappa at both video and moment levels (not moment-only).

4. **Query Answerability & No-Match False Positives:**
   - **Verified in `C21`:** `StudyQuery` has `confirmed_no_match: bool = False`, and `StudyRunSpec` has `query_answerability: tuple[tuple[str, str], ...] = ()` accepting `{"ANSWERABLE", "CONFIRMED_NO_MATCH", "UNKNOWN_OR_NOT_EVALUABLE"}`. `_validate_spec()` rejects any `confirmed_no_match=True` query whose `query_answerability` is not `"CONFIRMED_NO_MATCH"`.
   - **Critical Readiness Check (`query_answerability` Exhaustiveness):** In `recompute_metrics()`, `answerable_query_universe` filters strictly on `answerability.get(qid) == "ANSWERABLE"` (lines 796 & 857). Because `StudyRunSpec.query_answerability` defaults to `()`, omitting `"ANSWERABLE"` entries would yield `answerable_query_universe == []` (`denominator=0` on `query_success`, `false_abstention`, and `answerable_query_empty_result_failure`).
     - **Mandate for `C12`:** Every frozen query in `StudyRunSpec.queries` MUST have an explicit entry in `StudyRunSpec.query_answerability` (`0` omitted queries).
   - **No-Match False-Positive Metrics (`C21`):**
     - `confirmed_no_match_any_result_rate`: fraction of completed no-match queries returning `>= 1` candidate.
     - `confirmed_no_match_judged_useful_slot_count` & `confirmed_no_match_judged_useful_rate`: fraction of `|no_match| * top_k` slots judged `USEFUL`.
     - `abstention` (explicit abstention rate on `CONFIRMED_NO_MATCH` queries) and `confirmed_no_match_completed_empty_rate`.
     - Note: in `recompute_metrics()` line 871, `no_match_judged_useful` increments on **moment** slot labels (`labels`), while `confirmed_no_match_any_result_rate` checks `has_any_result(pair)` (which includes `video_rankings`). Video-level false positives on no-match queries (`video_useful_lower > 0` on `CONFIRMED_NO_MATCH`) should also be tabulated explicitly in `C24` per-query reporting.

5. **Missing / Abstained / `CANNOT_JUDGE` Denominator Preservation:**
   - **Verified in `C21`:**
     - `PairLedgerRow` materializes every `(query_id, arm_id)` in `|Q| × |A|` with distinct states: `COMPLETED_WITH_RESULTS`, `COMPLETED_EMPTY`, `EXPLICIT_ABSTENTION`, `FAILED`, `NOT_RUN`, `MISSING`.
     - `COMPLETED_EMPTY` never becomes `explicit_abstention`; `FAILED`/`NOT_RUN`/`MISSING` never become `0` hits; incomplete execution universes force `NOT_EVALUABLE` (`INCOMPLETE_EXECUTION_UNIVERSE` / `INCOMPLETE_PAIRED_EXECUTION`).
     - Fixed-K denominators stay `len(expected_pairs) * top_k` regardless of unfilled slots (`unfilled_slots = top_k - len(rows)`).
     - Missing labels and `CANNOT_JUDGE` labels are never coerced to `NOT_USEFUL`; `recompute_metrics()` preserves `missing_label_count`, `unjudgeable_count`, `video_missing_judgment_count`, `video_unjudgeable_count`, and emits exact `[lower, upper]` uncertainty brackets (`useful_lower`..`useful_upper`, `difference_lower`..`difference_upper`, status `"EVALUABLE_WITH_UNCERTAINTY"`).
     - `recall` remains `{"status": "NOT_EVALUABLE", "reason": "RELEVANT_RESULT_UNIVERSE_NOT_ESTABLISHED"}`.

6. **Blinding, HMAC Isolation, & Zero-Score-Leakage Rules:**
   - **Verified in `C21`:** `run_study()` requires a caller-supplied 32-byte CSPRNG `run_seed` (`INVALID_RUN_SEED` otherwise; verified never returned or persisted in `StudyRunResult` or `repr`), derives separate HMAC keys (`b"vip-study-judge-id-v1"` for opaque `judge_id`s and `b"vip-study-public-order-v1"` for public presentation sorting), and outputs `public_judgments` containing **only** `{"judge_id", "query_id", "query", "kind", "video_label", "moment_label"}` — stripping `arm_id`, `rank`, `score`, `video_id`, `source_occurrence_id`, `source_revision_id`, `locator`, and timestamps into `private_resolvers` / `private_rankings`.
   - Overlapping `TemporalCandidate`s from multiple arms on the same `(query_id, video_id, source_occurrence_id, source_revision_id, stream_id, timebase_num, timebase_den)` are pooled deterministically via `cluster_moments()` (`2 * intersection >= shorter` and `2 * span <= 3 * longest`), preserving `duplicate_burden` privately while presenting judges a single deduplicated moment view (`representative_start_pts`, `representative_end_pts_exclusive`).
   - **Gap / Operational Guard for `C22`/`C23`:** `public_judgments` exposes `judge_id` + `query` text + `kind`, so the `C22`/`C23` blind media-viewing harness must resolve `judge_id -> (video_id / PTS window)` via `private_resolvers` **server-side / locally** to render neutral unannotated clips/frames without leaking `video_id` filenames, `arm_id`, `rank`, `score`, or `candidate_locators` onto the judge screen.

---

## 3. Ready-to-Freeze `C12` Paired-Study Protocol Template

> **FREEZE GATE BANNER:** `PREPARED_ONLY — REQUIRES JOINT FREEZE WITH C11 + B12 AT C22`
>
> `GOLD_ACCEPTED = false` · `EXECUTION_STATUS = NOT_STARTED`
>
> Do **not** populate private corpus identifiers, real file paths, or final query text into versioned Git artifacts. Freeze exact query strings and `C11` source mappings inside the restricted `C22` freeze manifest immediately prior to paired execution.

### 3.1 Study Scope & Joint Freeze Preconditions (`C22`)

The study may transition from `PREPARED_ONLY` to `READY_FROZEN` at `C22` **only** when all four inputs are jointly verified and SHA-256 digest-bound before any scored ranking is inspected:
1. **`C11` Custodian Admission Sheet:** 5–10 eligible, rights-cleared local videos (`< 5` eligible -> study aborted/marked `INCONCLUSIVE`), immutable source hashes, retention/viewing limits, expiry, resource ceiling, and **lineage/group assignments** (§3.3).
2. **`B12` Bounded Local Runtime Profile (`B23`-verified):** Exact `model_tool_identity`, EG2 weights/processor/tokenizer digests, sampling profile (window length, stride, decoding/PTS contract), and `retrieval_config_digests` for all 3 `ArmSpec` entries.
3. **`C12` Frozen Query & Answerability Manifest (§3.2):** 24–30 predeclared English intents (`StudyQuery` + exhaustive `query_answerability` map), `0` overlap with `B23` smoke/negative queries.
4. **Independent Approvals:** Signed off before execution by Study Lead, `C11` Custodian, and Principal Architect/Owner (`RUL-130B`), with two qualified human judges (`Judge A`, `Judge B`) and one adjudicator (`Adjudicator`) named in private study governance.

### 3.2 24–30 English Intents Matrix Template (5 Categories)

Target size: **24 to 30 English intents** (recommended nominal target: **28 intents**, hard bounds `[24, 30]`). Every intent slot MUST be assigned a stable `query_id` (`C12-Q01` .. `C12-Q{N}`), a single `category`, an explicit `query_answerability` (`"ANSWERABLE"`, `"CONFIRMED_NO_MATCH"`, or `"UNKNOWN_OR_NOT_EVALUABLE"`), `confirmed_no_match: bool`, a `novelty_status` (`"PRIOR_KNOWN"` or `"UNSEEN"`), and an exact frozen English query string (stored in the restricted `C22` manifest, **not** tuned after inspecting candidate hits).

| Category Code | Category Description & Evaluation Purpose | Target Slot Count (Band `[24..30]`) | Required `query_answerability` & `confirmed_no_match` | Design Rules & Anti-Leakage Constraints |
|---|---|---|---|---|
| `CTX` — **Visual Context & Setting** | Queries defined by scene environment, lighting, stage vs. rehearsal studio, spatial layout, props, or costume/group context. | **5–6** (nominal `6`) | `"ANSWERABLE"`, `confirmed_no_match=False` | Must specify observable visual setting cues (`VISUALLY_OBSERVED`) without copying source filenames, folder names, or `C11` tag strings verbatim. |
| `MOV` — **Movement & Temporal Action** | Queries defined by choreographic action, locomotion, turns, lifts, floorwork, entries/exits, or body-dynamics transitions requiring temporal window evidence. | **6–7** (nominal `7`) | `"ANSWERABLE"`, `confirmed_no_match=False` | Must describe action/movement across time rather than static nouns alone; probes `VIDEO_WINDOW` temporal utility (`absolute_semantic_moment_utility`) in addition to video discovery. |
| `PAR` — **Paraphrase & Lexical-Gap** | Natural English descriptions of scenes present in `C11` using everyday synonyms, perceptual phrasing, or indirect phrasing that deliberately avoids literal metadata words (`title`/`description`/`tags`). | **5–6** (nominal `5`) | `"ANSWERABLE"`, `confirmed_no_match=False` | Constructed **from visual intent / domain concept**, or from blind non-overlapping phrasing, without reading `MetadataVideo` strings to game lexical failure; tests semantic lift where literal keyword overlap is sparse. |
| `AMB` — **Ambiguity & Fine-Grained Contrast** | Queries combining an in-domain visual/movement motif with a disambiguating constraint (e.g., solo vs. ensemble, specific posture/setting pairing, or contrast between visually confusable scenes such as music vs. dance or rehearsal vs. performance). | **4–5** (nominal `5`) | `"ANSWERABLE"`, `confirmed_no_match=False` | Defines clear strict (`USEFUL`) vs. partial (`PARTLY_USEFUL`) boundary criteria in the rubric so judges distinguish exact constraint satisfaction from near-miss context. |
| `NEG` — **Negative Controls (`CONFIRMED_NO_MATCH`)** | Pre-verified absent intents: (a) **out-of-domain** controls (e.g., non-performing-arts scenes) AND (b) **plausible in-domain near-miss** controls (performing-arts actions/costumes/settings confirmed absent across 100% of `C11` videos before freeze). | **4–6** (nominal `5`: e.g., `2` out-of-domain + `3` in-domain near-miss) | `"CONFIRMED_NO_MATCH"`, `confirmed_no_match=True` | Custodian + Study Lead must verify absence against the full `C11` video set *before* `C22` freeze (recording verification method in restricted provenance). Measures false-positive rate (`confirmed_no_match_any_result_rate`, `confirmed_no_match_judged_useful_rate`) and abstention behavior. |
| **Total** | **Balanced Paired-Study Intent Set** | **24–30** (nominal `28`) | **100% of queries explicitly mapped in `StudyRunSpec.query_answerability`** | **Zero** overlap with `B23` smoke/negative queries; **zero** post-freeze slot replacement or wording edits. |

**Slot Manifest Schema (Restricted `C22` Freeze JSON/Record):**
```json
{
  "schema_version": "vip_fvs.c12_query_manifest.v1",
  "status": "PREPARED_ONLY",
  "study_id": "<frozen-study-id>",
  "corpus_manifest_digest": "<64-hex-sha256>",
  "source_snapshot_digest": "<64-hex-sha256>",
  "b12_runtime_profile_digest": "<64-hex-sha256>",
  "queries": [
    {
      "query_id": "C12-Q01",
      "category": "CTX | MOV | PAR | AMB | NEG",
      "text": "<restricted-english-intent-string>",
      "query_answerability": "ANSWERABLE | CONFIRMED_NO_MATCH | UNKNOWN_OR_NOT_EVALUABLE",
      "confirmed_no_match": false,
      "novelty_status": "PRIOR_KNOWN | UNSEEN",
      "strict_useful_criteria": "<visual-and-temporal-acceptance-rule>",
      "partly_useful_criteria": "<partial-relevance-rule>",
      "not_useful_criteria": "<exclusion-and-near-miss-rule>"
    }
  ]
}
```

### 3.3 Lineage / Group-Disjoint Partitioning Rules

To prevent cross-take, cross-camera, or re-encode leakage between development/smoke checks and confirmatory evaluation:
1. **Lineage Group Definition (`C11` Binding):** Every source recording admitted in `C11` is assigned an immutable `lineage_group_id` covering all files derived from the same physical event/session, multi-camera shoot, performer-costume-venue run, or source-file lineage/transcode family.
2. **All-Together Partition Invariant:** All recordings sharing a `lineage_group_id` MUST remain in the **same** partition (`EVALUATION` vs. `DEV_OR_SMOKE`). Never split clips or alternate angles from the same `lineage_group_id` across tuning/smoke (`B23`) and confirmatory evaluation (`C22`), or across `PRIOR_KNOWN` and `UNSEEN` intent verification sets.
3. **Query Disjointness:** `B23` non-scored smoke queries and negative controls MUST NOT appear in `C12-Q01..Q{N}` (exact or minor-edit duplicates forbidden).
4. **No Tuning on Held-Out `C11`/`C22` Material:** Once `C11` groups are designated for `C22`, sampling parameters, window durations, thresholds, and query wordings MUST NOT be tuned against those videos.

### 3.4 Arms, Metadata Fields, Sampling Profile, & Deterministic Tie Rules

| Parameter | Frozen `C12` Specification | `C21` Enforcement Anchor |
|---|---|---|
| **Primary Arms** | `"semantic"` (`role="PRIMARY"`, B22/EG2 local `VIDEO_WINDOW` + video pooling) vs. `"metadata"` (`role="PRIMARY"`, lexical `MATCHES_ONLY` video-only baseline over frozen `MetadataVideo` fields). | `ArmSpec`, `_ALLOWED_ARMS`, `rank_metadata_videos(..., zero_match_policy="MATCHES_ONLY")` |
| **Sensitivity Arm** | `"metadata_forced_top_k_sensitivity"` (`role="SENSITIVITY"`, `FORCED_TOP_K` returning up to `top_k` videos even at 0 token matches). Isolated from primary denominators. | `video_candidates_from_metadata_ranking(..., zero_match_policy="FORCED_TOP_K")`, `sensitivity_metrics_k5`/`k10` |
| **Metadata Fields** | Strictly frozen `MetadataVideo(video_id, revision_id, title, description, tags)` captured prior to semantic indexing; `semantic_score` MUST be `None` or ignored. No LLM-generated captions or semantic tags added post hoc. | `MetadataVideo` docstring & `rank_metadata_videos` |
| **Sampling Profile** | Exact `B12` pinned sampling window duration, stride, frame/PTS extraction (`ffprobe` + `ffmpeg` integer PTS + rational timebase `gcd(num, den)==1`), and EG2 image/text preprocessing configuration. Single profile per study; no post-hoc window search. | `TemporalCandidate` validation, `source_snapshot_digest`, `retrieval_config_digests["semantic"]` |
| **Tie-Break Rules** | **Metadata arm:** `(-matched_distinct_token_count, video_id, revision_id)` ascending.<br>**Semantic arm:** unrounded `(-score, window_fingerprint, occurrence_id, source_revision_id)` ascending (videos pooled by best qualifying candidate / earliest rank). Applied deterministically before `top_k` truncation. | `rank_metadata_videos`, `personal_local_library_search` |
| **Cutoffs (`K`)** | **Primary:** `top_k = 5`. **Secondary:** `top_k = 10` plus preregistered small-gallery diagnostics **`Top-1` (`top_k=1`)** and **`Top-3` (`top_k=3`)**. | `primary_metrics_k5`, `primary_metrics_k10`, plus `recompute_metrics(top_k=1/3, ...)` |

### 3.5 Blinding, Equal-Opportunity Pooling, & Zero-Score-Leakage Rules

1. **Equal-Opportunity Pooling & Clustering:**
   - All returned `VideoCandidate`s across arms for a query are pooled per `(video_id, source_revision_id)`.
   - All returned `TemporalCandidate`s (`semantic` arm) are clustered in source-native PTS via `cluster_moments()` (`2 * intersection >= shorter` and `2 * span <= 3 * longest`).
2. **Cryptographic Blinding (`run_seed`):**
   - Generate a fresh 32-byte CSPRNG `run_seed` at `C22` execution time; keep `run_seed` strictly in memory/ephemeral process scope (never write to Git, `StudyRunResult`, or judge packets).
   - `build_judgment_bundles()` and `run_study()` assign HMAC-SHA256 `judge_id`s and sort `public_judgments` by HMAC presentation order (`vip-study-public-order-v1`).
3. **Zero-Leakage Judge Interface Contract:**
   - Judges see **only**: opaque `judge_id`, `query_id` + English `query` text, `kind` (`"video"` or `"moment"`), and the neutral visual stimulus (whole-video review player or fixed-context source-native PTS segment).
   - Judges **MUST NOT** see: `arm_id` (`semantic` vs `metadata` vs `metadata_forced_top_k_sensitivity`), `rank`, raw `score`, `matched_token_count`, `video_id`, original filename/path, `source_occurrence_id`, `source_revision_id`, `candidate_locators`, or the other human judge's labels.
   - **Zero AI Score Leakage:** No Track E AI panel vote, rationale, or self-reported confidence may be shown to `Judge A`, `Judge B`, or `Adjudicator`.
4. **Two-Judge Independence & Lock Ordering:**
   - `Judge A` and `Judge B` evaluate all `public_judgments` independently in parallel (each receives an independent per-judge random presentation or the blinded HMAC order without rank correlation).
   - Freeze both raw `StudyLabels.independent` sets before revealing disagreements to `Adjudicator`.
   - `Adjudicator` resolves every `(judge_id)` where `Judge A != Judge B` (judgeability or ordinal level) without access to `private_rankings`, `arm_id`, `rank`, or `score`.
   - Freeze `adjudicated_labels` with SHA-256 digest **before** unblinding `private_rankings` and running `C24` `run_study(..., adjudicated_labels=...)`.

### 3.6 Ordinal Rubric & Missingness Rules

Every judgment record (`video` and `moment`) records two mandatory fields:

1. **Judgeability (`judgeability`):**
   - `JUDGEABLE`: Visual content and fixed context are observable and sufficient to evaluate against the query's criteria.
   - `CANNOT_JUDGE`: Media failed to load, was corrupted/occluded, or lacked observable evidence (never coerced to `NOT_USEFUL`). Requires `usefulness = None` (`moment_usefulness = None`, `useful = None`).
2. **3-Level Ordinal Usefulness (`JUDGEABLE` items only):**
   - `USEFUL` (`2`, `useful=True`): Direct, unambiguous match satisfying all defining intent criteria (including disambiguating constraints in `AMB` queries).
   - `PARTLY_USEFUL` (`1`, `useful=False`): Defensible partial or contextual match (e.g., matching subject/setting but missing a required movement or secondary constraint) that does not satisfy full `USEFUL` criteria.
   - `NOT_USEFUL` (`0`, `useful=False`): Clearly irrelevant, wrong subject/action/context, or violated negative constraint.

**Evidence & Missingness Discipline:**
- Keep the 5 canonical evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) distinct from `NOT_OBSERVED` (status marker only).
- `EDITORIAL_INFERENCE` alone cannot silently promote a borderline case to `USEFUL`; preserve disagreement for adjudication.
- **No-imputation rule:** `MISSING`, `NOT_RUN`, `FAILED`, `EXPLICIT_ABSTENTION`, `UNJUDGED`, and `CANNOT_JUDGE` remain explicitly counted and bracketed (`[lower, upper]`); never drop failed/empty pairs or coerce missing labels to `NOT_USEFUL`.

### 3.7 Metrics, Small-Gallery Diagnostics, & Provisional Decision Thresholds

| Metric / Diagnostic | Role in `C24` Decision | Calculation & `C21` Mapping |
|---|---|---|
| **Primary Video-Discovery Endpoint (`top_k=5`)** | **Primary confirmatory endpoint** (immutable; never switched post hoc). | `paired_video_difference` at `k=5`: mean across completed paired queries of `(semantic_video_useful_lower - metadata_video_useful_lower)` (`>= 1` `USEFUL` video in Top-5). Report bracket `[difference_lower, difference_upper]`, absolute counts, and `|G|`. |
| **No-Match False-Positive Guardrail** | **Primary safety/specificity guardrail** on `NEG` (`CONFIRMED_NO_MATCH`) queries. | `confirmed_no_match_any_result_rate`, `confirmed_no_match_judged_useful_rate`, `confirmed_no_match_completed_empty_rate`, `abstention`, plus per-query video-level `USEFUL` false positives on `CONFIRMED_NO_MATCH`. |
| **Small-Gallery Secondary Diagnostics (`Top-1`, `Top-3`, `top_k=10`)** | **Preregistered secondary diagnostics** for `5 <= |G| <= 10`. | `recompute_metrics(top_k=1, ...)` (`Top-1`), `recompute_metrics(top_k=3, ...)` (`Top-3`), and `primary_metrics_k10` (`top_k=10`), reported with exact gallery size `|G|` and returned count per `(query_id, arm_id)`. |
| **Inter-Rater Agreement** | **Label reliability gate** across `Judge A` vs. `Judge B` (video + moment). | `judgeability_agreement`, `ordinal_exact_agreement`, 3×3 contingency matrix, **Linear weighted kappa** (`primary`), and **Quadratic weighted kappa** (`sensitivity`). |
| **Sensitivity Comparison (`FORCED_TOP_K`)** | **Secondary sensitivity check** ensuring lexical filtering does not artificially hide baseline capability. | `sensitivity_metrics_k5` & `sensitivity_metrics_k10` (`paired_video_difference_semantic_vs_forced_top_k`). |
| **Semantic Moment Utility** | **Exploratory/descriptive arm-specific metric** (no paired lift vs. video-only metadata). | `semantic` `moment_usefulness` / `absolute_semantic_moment_utility` (`k=5`, `k=10`), `duplicate_burden`. `paired_moment_lift` remains `NOT_APPLICABLE`. |
| **Recall** | Explicitly non-estimable unless full-pool relevance is independently proven. | `recall = {"status": "NOT_EVALUABLE", "reason": "RELEVANT_RESULT_UNIVERSE_NOT_ESTABLISHED"}`. |

**Provisional Practical Thresholds (Subject to Explicit Confirmation at `C22` Joint Freeze):**
- **Provisional Positive Utility Signal:** Paired video-discovery success lift (`semantic - metadata` at `top_k=5`, lower bound) **$\ge +10$ percentage points** (`+0.10`), **AND** `CONFIRMED_NO_MATCH` false-positive rate increase **$\le +5$ percentage points** (`+0.05`), with no unresolved `STOP_*` condition and coarse small-sample resolution (`1 / |Q_answerable|` granularity) explicitly disclosed.
- **Small-Gallery Non-Discrimination Rule:** If `|G| <= 5` (or Top-5 ceiling saturation prevents the primary `top_k=5` endpoint from discriminating), **record `INCONCLUSIVE` on the primary endpoint** alongside the preregistered `Top-1`/`Top-3` diagnostics; **never** promote `Top-1` or `Top-3` post hoc to declare a primary win.
- **Negative vs. Inconclusive Disposition:** A negative `C24` outcome closes the trial cleanly (`CLOSED_COMPLETE`) while leaving the useful-search product objective open; an incomplete pool, missing second human judge, broken blind, or unresolvable gallery ceiling yields `INCONCLUSIVE` / `STOP_*` (`CLOSED_PARTIAL`).

### 3.8 Stop & Closeout State Machine

| State | Trigger Condition | Effect / Required Action |
|---|---|---|
| `PREPARED_ONLY` *(current)* | Protocol template audited & ready; `C11`/`B12`/`C22` not frozen. | Zero query execution, zero real media access. |
| `READY_FROZEN` | Joint `C11` + `B12` + `C12` freeze manifest digest-pinned & approved by Study Lead, Custodian, and Principal Architect/Owner at `C22`. | Permits single paired execution of declared `|Q| × |A|` pairs under `C22` authorization. |
| `STOP_INCOMPLETE_PROVENANCE` | `< 5` eligible `C11` videos, broken lineage grouping, missing `source_snapshot_digest` / `corpus_manifest_digest` / `retrieval_config_digests`, or incomplete `query_answerability`. | Halt before unblinding/scoring; preserve artifacts. |
| `STOP_LABELING` | Missing 2nd independent human judge, missing adjudication on disagreements, or compromised blind (arm/rank/score/AI vote leaked). | Pause `C23`/`C24`; record bias risk / `INCONCLUSIVE`; no AI fallback substitution. |
| `STOP_FREEZE_MISMATCH` | Consumed query, metadata, runtime digest, or label set mutated post-freeze, or results exposed prior to freeze. | Invalidate run; require fresh versioned freeze. |
| `CLOSED_COMPLETE` | 100% of declared pairs executed/accounted for, dual human judgments + adjudication locked, `C24` metrics + `Top-1`/`Top-3` diagnostics recomputed, disposition recorded. | Delivers `POSITIVE`, `NEGATIVE`, or `INCONCLUSIVE` utility decision. |
| `CLOSED_PARTIAL` | Execution or labeling terminated early with preserved ledger, explicit `NOT_EVALUABLE` / bracketed intervals, and `HUMAN_PENDING` / missingness accounting. | Preserves evidence without re-tuning or silent imputation. |

---

## 4. `C22` Joint Freeze Sign-Off Checklist (Blank — To Be Completed Only at `C22`)

- [ ] `C11` Custodian admission decision ID & `corpus_manifest_digest`: `PENDING_C11`
- [ ] `B12` Runtime / EG2 weights / processor / tokenizer / sampling profile digest (`model_tool_identity` + `retrieval_config_digests`): `PENDING_B12`
- [ ] `C12` Restricted query & `query_answerability` manifest digest (`24–30` English intents, `0` `B23` overlap, all `lineage_group_id`s disjoint): `PENDING_C22_JOINT_FREEZE`
- [ ] `C21` Scorer convergence verified (`M2-Scorer`, including `B22` `PersonalLocalLibrarySearchResult` & `B21` metadata arm adapters + `Top-1`/`Top-3` diagnostic hook): `PENDING_C21`
- [ ] Independent human judges (`Judge A`, `Judge B`) and `Adjudicator` assigned & briefed on zero-score-leakage rules: `PENDING_C23_STAFFING`
- [ ] Independent pre-result approvals recorded (Study Lead, Custodian, Principal Architect/Owner under `RUL-130B`): `HELD_FOR_C22`
