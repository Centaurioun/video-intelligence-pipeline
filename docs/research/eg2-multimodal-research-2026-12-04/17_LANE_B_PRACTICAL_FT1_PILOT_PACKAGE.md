# Lane B Practical FT1 Pilot Package & Asset-by-Asset Source Reconsideration

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Status:** `OFFLINE_OPERATIONAL_PACKAGE_READY_FOR_OWNER_DECISION` *(Zero real media acquired, zero performers contacted, zero shoots commissioned, zero model training executed)*  
**Upstream Anchors:**  
- `docs/research/eg2-multimodal-research-2026-12-04/09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md` & `dataset_suitability_register.json` (`41` audited sources — preserved unmodified)  
- `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` & `ballet_concept_ontology_v2.json` (`32` concepts — preserved unmodified)  
- `docs/research/eg2-multimodal-research-2026-12-04/11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md`  
- `experiments/eg2_research/{contracts,cli}.py`  

---

## 1. Executive Summary & Pilot Package Index

This package turns the Lane A dataset/ontology research (`09_*`, `10_*`, `11_*`) into **ready-to-use operational materials** for ballet instructors, photographers, videographers, shoot coordinators, legal reviewers, and dataset annotators, without requiring software-engineering expertise.

| Artifact (`docs/research/eg2-multimodal-research-2026-12-04/pilot_package/`) | Target User(s) | Operational Purpose |
|---|---|---|
| `01_ballet_sme_concept_review_worksheet.md` | Ballet instructors / SMEs | Plain-language review & signoff of the `6` static FT1 concepts, `FT2` still-frame exclusions, school variants (`Vaganova`, `RAD`, `Cecchetti`, `French`, `ABT`), and Turkish word collisions (`arabesk`, `pile`, `puant`). |
| `02_performer_capture_checklist.md` | Shoot coordinators, photographers, videographers | Pre-shoot, on-set, and post-shoot checklist enforcing visual `18+` ID verification (zero ID scans retained), 4-part consent/GDPR release, opaque group/session coding, and raw-vault custody. |
| `03_pose_by_pose_shot_list.md` | Photographers, videographers, dancers | Shot-by-shot menu for all `6` static poses + paired near-neighbor hard negatives + studio/stage/tutu/barre/non-ballet controls with mandatory floor-line and knee-line framing rules. |
| `04_positive_and_hard_negative_matrix.md` | Dataset reviewers & adjudicators | Desk reference translating `contracts.RELEVANCE_STATES` (`STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN` with blank grade) into unmistakable visual criteria. |
| `05_annotation_and_adjudication_template.csv` | Dataset reviewers & SMEs | Spreadsheet matching `contracts.JudgmentRecord` columns (`query_id`, `sample_id`, `reviewer_id`, `relevance_state`, `grade`, `evidence_class`, `evidence_status`, `rubric_version`, `uncertainty`, `adjudication_ref`, `reviewer_notes`) with worked `UNKNOWN -> blank grade` examples. |
| `06_asset_rights_and_training_permission_checklist.csv` | Legal reviewers & coordinators | Per-asset clearance ledger separating **Copyright**, **Performer Consent**, **Privacy/GDPR & 18+ Verification**, and **Project Policy**, mapping 1:1 to `contracts.RightsRecord`. |
| `07_pilot_dataset_manifest_template.json` | Data engineers / verification CLI | Validated synthetic-placeholder JSON manifest passing `cli.load_dataset_bundle_json` + `contracts.validate_dataset_bundle(..., require_training_rights=True)` across `train`/`val`/`test`, documenting Stage 1A -> Stage 1B -> Tier 2. |
| `08_capture_and_annotation_workload_estimate.md` | Owner & project leads | Transparent effort model across Stage 1A (`12–15` groups), Stage 1B/Tier 1 (`44–48` groups), and Conditional Tier 2 (`105–145` groups), with every rate marked `ASSUMED_PLANNING_ESTIMATE` (`NOT_OBSERVED` empirically). |
| `source_reconsideration_matrix.json` | Legal/dataset leads | Machine-readable reconsideration of all **`41`** sources from `dataset_suitability_register.json` across the **4 separated governance dimensions**. |

---

## 2. Four-Dimension Legal & Governance Separation Framework

To avoid treating a missing dataset-level file or a platform-level restriction as automatic proof that no individual asset could ever be licensed—and equally to avoid treating a copyright tag (`CC0` / `CC BY`) as permission to train on identifiable dancers—every source and every acquired asset is audited across **four strictly independent dimensions**:

| Dimension | What It Governs | Key Legal / Contract Anchors |
|---|---|---|
| **1. Copyright Permission** | Ownership of the photograph, video, audio, or annotation file, platform Terms of Service (scraping/mining bans), EU DSM Art. 4(3) TDM opt-outs, and ShareAlike (`CC BY-SA`) copyleft exposure on downstream artifacts. | `RightsRecord.rights_cleared`, `RightsRecord.training_cleared`, `RightsRecord.license_or_grant_ref` |
| **2. Performer Consent** | Identifiable dancer's explicit permission for image/video capture, evaluation, commercial ML training, and model weight derivation (distinct from the photographer's copyright!). | Signed adult performer release (`performer_consent_verified`, `consent_doc_ref`) |
| **3. Privacy, GDPR & Biometric Requirements** | GDPR Art. 4(14) / Art. 6(1)(a)/(b) / Art. 9(2)(a) explicit consent, Art. 13 pre-capture notice, Art. 17 withdrawal/erasure workflow, `18+` government-ID verification without keeping ID scans (Art. 5(1)(c)), and **EDPB Opinion 28/2024** (tainted training data taints weights; model memorization check required). | `gdpr_art9_consent`, `age_verified_18_plus`, `RightsRecord.pii_redacted`, `RightsRecord.cloud_transfer_cleared` |
| **4. Project-Specific Policy** | Non-negotiable VIP program rules: zero minors (`minors_excluded=True`), explicit derivative model-weight clearance (`derived_artifact_cleared=True`), versioned raw-media TTL/deletion binding (`retention_deletion_ref`), non-synthetic gold evaluation (`synthetic_only=False`), and commercial deployability. | `RightsRecord.minors_excluded`, `RightsRecord.derived_artifact_cleared`, `RightsRecord.retention_deletion_ref`, `DatasetBundle.human_gold_accepted` |

---

## 3. Asset-by-Asset Source Reconsideration (All 41 Register Entries)

Rather than discarding all `40` public sources with one blanket label or assuming any public repository is bulk-usable, `pilot_package/source_reconsideration_matrix.json` evaluates **all `41` entries** from `dataset_suitability_register.json` individually and places each into one of four operational dispositions:

### 3.1 Summary of the 41 Reconsidered Sources

| Disposition | Count | Source IDs (`dataset_suitability_register.json`) | Practical Actionability & 4-Dimension Reasoning |
|---|---|---|---|
| **`PRIMARY_COMMISSIONED_PATH`** | **1** | `commissioned_adult_demonstrator_corpus` | **Primary FT1 Pilot Path.** Natively engineered so Copyright, Performer Consent, GDPR/18+ Privacy, and Project Policy (`minors_excluded`, `derived_artifact_cleared`, `retention_deletion_ref`) are all signed prior to capture via `02_*` and `06_*`. |
| **`BILATERAL_OUTREACH_CANDIDATE`** | **10** | • **Ballet video/MoCap:** `ujannchor`, `imperial_dance`<br>• **Dance MoCap / non-ballet multi-view:** `finedance`, `dd100_duolando`, `aist_dance_db`, `aist_plusplus`, `dancedb_ucy`<br>• **MoCap / lab priors:** `cmu_mocap`, `human3_6m`, `amass` | **Bulk scraping or NC-SA ingestion remains barred**, *but* targeted bilateral contracts could unlock specific subsets:<br>• **`ujannchor`:** Do *not* scrape YouTube IDs or copy `CC BY-NC-SA 4.0` labels. Instead, contact identifiable adult (`18+`) soloists/companies directly to license their original raw videos under `06_*` and apply fresh `O22` labels.<br>• **`aist_dance_db` / `aist_plusplus`:** High-feasibility bilateral commercial contract with AIST strictly for **non-ballet studio hard negatives** (`danse_non_ballet`, since AIST has Ballet Jazz, not classical ballet), contingent on 18+ confirmation.<br>• **`imperial_dance`, `finedance`, `dd100_duolando`, `dancedb_ucy`, `cmu_mocap`, `human3_6m`, `amass`:** Primarily 3D MoCap (`mocap_pose`), lacking RGB classical ballet stills; pursue bilateral commercial agreements only if future FT2/MoCap priors or non-ballet reference videos (`dancedb_ucy`) are authorized. (`cmu_mocap` already has commercial copyright clearance, but pre-GDPR skeletal data lacks 18+ manifests and provides zero RGB images.) |
| **`ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT`** | **6** | `wikimedia_commons_ballet`, `smithsonian_open_access`, `library_of_congress`, `europeana`, `internet_archive`, `nypl_digital_collections` | **Disqualified for human ballet poses in bulk**, *but* individual **non-identifiable control assets** can pass per-item audit:<br>• Specifically: individually verified `CC0 1.0`, `CC BY 4.0`, or confirmed Public Domain photographs depicting **zero living identifiable people and zero minors**—for example, empty rehearsal studios (`studio_de_danse`), unoccupied theatre stages (`theatre`), isolated tutu/costume objects (`tutu`), or non-ballet musical instruments (`arabesk_music` / `objet_non_identifie`).<br>• **Strict exclusions:** Reject every `CC BY-SA` item (weight-copyleft ambiguity) and every image containing living performers or children (`EDPB Opinion 28/2024`, `Commons:Photographs_of_identifiable_people`).<br>• Alternatively, individual Wikimedia Commons ballet photographers + adult dancers may be approached bilaterally off-platform for signed `06_*` releases. |
| **`CATEGORICALLY_DISQUALIFIED`** | **24** | • **ToS-barred stock/archives (5):** `unsplash`, `pexels`, `pixabay`, `openverse`, `jacobs_pillow_dance_interactive`<br>• **YouTube/crowd/minors or zero-ballet/broken/non-corpus (19):** `motorica_dance`, `choreomaster`, `lets_dance`, `dancetrack`, `aioz_gdance`, `wholodance`, `phantomdance`, `transpondancer`, `kinetics_400_600_700`, `ntu_rgb_d_120`, `sfu_mocap`, `motion_bank_cla`, `labanotation_xml_tooling`, `coco_wholebody`, `mpii_human_pose`, `posetrack_21`, `finegym`, `penn_action`, `sportshhi` | **Do not pursue for media acquisition:**<br>• `unsplash`, `pexels`, `pixabay`, `openverse`, `jacobs_pillow_dance_interactive` impose explicit contractual/ToS prohibitions against ML training, scraping, or downloading (EU DSM Art. 4(3) reservation). *(Only independent off-platform commissioning with a photographer + 18+ dancer outside platform licenses avoids those ToS.)*<br>• `kinetics_400_600_700`, `lets_dance`, `coco_wholebody`, `mpii_human_pose`, `posetrack_21`, `finegym` rely on unconsented YouTube/Flickr media containing minors.<br>• `choreomaster`, `motorica_dance`, `aioz_gdance`, `phantomdance`, `ntu_rgb_d_120`, `penn_action`, `sportshhi`, `sfu_mocap`, `dancetrack` have zero/negligible classical ballet vocabulary (`phantomdance` is synthetic CG; `wholodance` raw library is consortium-locked; `transpondancer` and `labanotation_xml_tooling` are code/schemas, not media corpora). |

### 3.2 Practical Acquisition Strategy Recommended for This Pilot

1. **Primary Core (100% of FT1 static pose positives & paired anatomical hard negatives):** Commission `12–15` independent adult (`18+`) demonstrator/session groups (`Stage 1A`) with 2–3 partner ballet studios, university dance programs (`18+`), or freelance pre-professional/professional dancers and independent photographers using `02_*`, `03_*`, and `06_*`.
2. **Low-Cost Auxiliary Controls (Optional Secondary Supplement):** Audit up to `10–20` individually verified `CC0 1.0` / `CC BY 4.0` / Public Domain **non-person** control stills (`smithsonian_open_access` / `wikimedia_commons_ballet`) for empty studio, empty theatre stage, and isolated costume/concert controls, logging every asset in `06_*` with `performer_consent_verified = true` (cleared non-person status), `consent_doc_ref = NOT_APPLICABLE_NO_LIVING_PERSON`, and `minors_excluded = true`.
3. **Zero Scraping / Zero YouTube Downloads:** Never fetch YouTube manifests (`ujannchor`, `kinetics_400_600_700`, `lets_dance`) or stock platforms (`unsplash`, `pexels`, `pixabay`, `openverse`).

---

## 4. Reconciled Staged Pilot Design & Independent Evaluation Strategy

This design aligns `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §2.3 with `experiments/eg2_research/contracts.py` and `eval_harness.py` while respecting scientific safeguards:

### Stage 1A — Evaluation-Only (`B0` / `B1` / `R0` / `O22`) Benchmark Pilot
- **Scope & Splits:** **`12–15` independent performer/session groups**, **`~72–120` still images** (`test` split **only**; zero `train` or `val` shoots yet, zero `FT1` training).
- **Contract Validation:** Because `contracts.validate_dataset_bundle` requires all three splits (`train`, `val`, `test`) to be non-empty, Stage 1A validates split integrity via:
  ```python
  contracts.validate_group_disjoint_splits(
      samples, split_by_sample_id, required_splits=frozenset({"test"})
  )
  ```
  (plus per-sample `RightsRecord` checks via `06_*` and `JudgmentRecord` checks via `05_*`).
- **What Stage 1A Evaluates:**
  1. SME ontology freeze (`01_*` transitions `ballet_concept_ontology_v2.json` from `PENDING_BALLET_SME_REVIEW` to SME-approved).
  2. Real-world shoot logistics, framing compliance (`03_*`), and blind dual-reviewer `O22` IAA (`Cohen's kappa >= 0.75`, `Krippendorff's alpha >= 0.75`).
  3. Frozen `B0` vs. `B1` (terminology + FTS5 + RRF) vs. `R0` baseline performance on real adult ballet photos.
- **Explicit Power Limit:** `12–15` `test` groups clears `eval_harness.py`'s `n_groups < 10` bootstrap error floor (`UNDERPOWERED_EXPLORATORY` hard floor), **but Stage 1A is explicitly exploratory and NOT powered for `+0.10` efficacy claims**.

### Stage 1B / Tier 1 — Minimum 3-Split `FT1` Plumbing Pilot
- **Scope & Splits:** **`44–48` total independent groups** (`train >= 24`, `val >= 10`, `test = 10–14` from `11_*` §2.3), **`~180–280` still images**. (If a `12–15`-group Stage 1A `test` split is frozen unchanged while adding `>= 34` new independent `train + val` groups from distinct dancers/studios, the resulting 3-split total is `46–49` groups—i.e., `49` when `test = 15`.)
- **Contract Validation:** Passes full 3-split `contracts.validate_dataset_bundle(bundle, require_training_rights=True)` (enforcing `rights_cleared=True`, `training_cleared=True`, `minors_excluded=True`, `derived_artifact_cleared=True`, `retention_deletion_ref` non-empty, `train`-only `TripletRecord`s, and 6-axis disjointness).
- **What Stage 1B Evaluates:** End-to-end `FT1` training plumbing (`S1` selective last-N vision layers on `LOCAL_MPS`), `validate_mnrl_batches` multi-label compatibility, `val` early stopping, modality retention (`audio_config` intact), and `B0`/`B1`/`R0`/`FT1` comparison mechanics. **Still exploratory only — efficacy claims remain withheld.**

### Conditional Tier 2 — Primary Efficacy Scale-Up
- **Scope & Splits:** **`105–145` total independent groups** (`train >= 60–90`, `val >= 20–25`, **`test >= 25–30`**), **`~750–1,080` still images**.
- **Conditional Power Safeguard:** `25–30` `test` groups is **NOT** claimed as unconditional proof of 80% statistical power. It achieves `CONDITIONAL_POWER_ASSUMPTIONS_MET` in `eval_harness.assess_statistical_power` **only** if empirical paired cluster-level variance $\hat{\sigma}_\Delta$ satisfies the stated `PowerAssumptionSpec` (e.g., `sigma_delta <= 0.18–0.20` for one-sided `alpha=0.05`, whereas two-sided `alpha=0.05` at `sigma_delta = 0.20` requires `32` groups and at `sigma_delta = 0.22` requires `38` groups).

---

## 5. Performer / Session / Source Separation Strategy

All assets enter `07_pilot_dataset_manifest_template.json` strictly obeying the **6 leakage axes** enforced by `contracts.validate_group_disjoint_splits`:

1. **`performer_group_id`:** One dancer stays strictly inside one split (`train`, `val`, or `test`). Never put the same dancer in both `train` and `test`.
2. **`session_id`:** Simultaneous multi-camera angles (e.g., front + 45° + profile shot together) and continuous shoot blocks share one `session_id` and stay in one split.
3. **`source_id` & `source_revision_sha256`:** Original media files and exact byte SHA-256 digests remain locked to one split.
4. **`group_id`:** Recording batch / studio-day cluster used as the independent cluster unit.
5. **`derived_from_asset_id`:** Any cropped ROI, extracted frame, or photometric edit carries its parent's ID and is mechanically locked to the parent's split.
6. **Studio Background Confounding Control:** Avoid recording all `test` dancers in Studio A and all `train` dancers in Studio B. Distribute lighting/studio backgrounds across splits while keeping every individual dancer/session disjoint.

---

## 6. Measurable Go / No-Go Gates Before Larger Dataset Investment

Advancing from **Stage 1A -> Stage 1B (Tier 1)** and from **Stage 1B -> Conditional Tier 2** requires **all** measurable gates below to pass:

| Transition Gate | Measurable Criteria (Must All Pass) | Stop / Pivot Action If Failed |
|---|---|---|
| **Gate G1: Pre-Shoot Readiness -> Stage 1A** | 1. Ballet SME signs `01_*` (`APPROVED_AS_WRITTEN` or `APPROVED_WITH_EDITS` incorporated into `ballet_concept_ontology_v2.json`).<br>2. Legal/Owner signs commissioning forms & `RETENTION-POLICY-V1`.<br>3. `0` unresolved `RightsRecord` gaps (`18+` attestation, consent, deletion notice ready). | Do not schedule shoots or collect media until SME & legal signoffs are recorded. |
| **Gate G2: Stage 1A -> Stage 1B / Tier 1** *(`44–48` groups)* | 1. **IAA Gate:** Blind dual review (`20%` stratified + `100%` boundary/hard-negative) reaches **`Cohen's kappa >= 0.75`** and **`Krippendorff's alpha >= 0.75`** per static concept.<br>2. **Headroom Gate:** Frozen `B1` and `R0` do **not** already saturate Stage-1A `test` performance — actionable headroom exists (`B1 P@5(strict) <= 0.85` or `>= +0.10` room below ceiling, and `R0` does not already close the gap).<br>3. **Integrity Gate:** `0` `SplitLeakageError`s, `0` rights/GDPR incidents, and empirical capture/review hours in `08_*` stay within Owner-approved bounds. | If IAA `< 0.75`, refine `01_*`/`04_*` rubric before shooting more data. If frozen `B1` or `R0` already solves the benchmark (`P@5` near ceiling), deploy `B1`/`R0` instead of funding `FT1` fine-tuning! |
| **Gate G3: Stage 1B / Tier 1 -> Conditional Tier 2** *(`105–145` groups)* | 1. **Plumbing & Learning Signal (`val` only):** `FT1` (`S1`) trains cleanly (`validate_mnrl_batches` passes, `audio_config` intact, zero frozen-control drift) and shows positive non-shortcut improvement over `B1` and `R0` on **`val`** without `tutu`/studio shortcutting or broad-scene/video degradation.<br>2. **Empirical Power Feasibility:** Observed paired variance $\hat{\sigma}_\Delta$ plugged into `eval_harness.assess_statistical_power` yields a `required_groups` target within Owner budget (`cost_per_cleared_group`).<br>3. **Zero Rights/Leakage Failures:** `validate_dataset_bundle(..., require_training_rights=True)` passes with `0` errors. | If `S1` shows no `val` gain over `R0`/`B1`, overfits shortcuts, or required `G_test` exceeds Owner budget, stop at Tier 1 and preserve negative findings (`11_*` §5.3). |

---

## 7. Workload Summary & Manifest Caveat

- **Estimated Effort (`ASSUMED_PLANNING_ESTIMATE` — `NOT_OBSERVED` empirically):** See `pilot_package/08_capture_and_annotation_workload_estimate.md` for full role-by-role math: **`~40–68` person-hours** for Stage 1A (`12–15` groups), **`~124–186` cumulative hours** (`+77–124` incremental) for Stage 1B/Tier 1 (`44–48` groups), and **`~330–580` cumulative hours** (`+206–395` incremental) for Conditional Tier 2 (`105–145` groups).
- **Important Engineering Note on `07_pilot_dataset_manifest_template.json` & `cli.py`:** `experiments/eg2_research/cli.py:_parse_rights` currently reads the 6 original `RightsRecord` booleans/strings and leaves `derived_artifact_cleared` and `retention_deletion_ref` as `None`. For the synthetic template (`synthetic_only=true`), `cli.load_dataset_bundle_json` + `contracts.validate_dataset_bundle(..., require_training_rights=True)` passes cleanly as-is. When ingesting **real non-synthetic** data (`synthetic_only=false`), either construct `RightsRecord` directly in Python with `derived_artifact_cleared=True` and `retention_deletion_ref` populated, or extend `cli._parse_rights` under a separate Owner-approved code change.
