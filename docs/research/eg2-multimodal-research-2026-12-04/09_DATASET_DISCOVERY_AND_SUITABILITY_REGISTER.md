# Dataset Discovery & Five-Attribute Suitability Register

**Date:** 2026-12-05  
**Scope:** Lane A offline public-documentation audit (zero media downloads, zero third-party dataset processing, zero FT1/FT2 training).  
**Parity Companion:** `docs/research/eg2-multimodal-research-2026-12-04/dataset_suitability_register.json` (`schema_version: 1`, `41` evaluated entries across `5` categories).  
**Epistemic & Provenance Rule:** Every entry records five strictly orthogonal attributes without inferring one from another. Public visibility is never equated with training permission, copyright waivers are never equated with GDPR/biometric/likeness consent, and missing evidence is recorded explicitly as `NOT_OBSERVED`.

---

## 1. Executive Synthesis & Five-Attribute Gate Summary

1. **Zero Publicly Available Datasets Clear Commercial ML Training + Classical Ballet + Adult-Only (`minors_excluded`) + Derivative-Weights Rights (`derived_artifact_cleared`):**
   - **Ballet-specific video datasets (`ujannchor`, `lets_dance`, `kinetics_400_600_700`):** Rely on YouTube clips, carry `CC BY-NC-SA 4.0` or YouTube copyrights, lack performer ML consent, and either demonstrably include minors or fail `minors_excluded` verification.
   - **Multi-genre dance MoCap datasets (`finedance`, `dd100_duolando`, `imperial_dance`, `dancedb_ucy`, `aist_dance_db`, `aist_plusplus`):** Carry non-commercial restrictions (`NTU S-Lab License 1.0`, `UCY Non-Commercial`, `AIST Commercial Agreement Required`) or omit an explicit repository license (`imperial_dance`), lack RGB classical ballet imagery (`finedance`/`dd100_duolando`/`imperial_dance` are MoCap-only), or cover *Ballet Jazz* rather than classical ballet (`aist_dance_db`/`aist_plusplus`).
   - **Commercially permissive MoCap (`cmu_mocap`):** Permits commercial use (excluding raw-data resale) with NSF acknowledgment, covers ~144 subjects with only minimal modern/ballet-adjacent trials (`Subject 05`), lacks RGB video, and has `NOT_OBSERVED` pre-GDPR age/biometric releases.
2. **Stock & Federated Open-Media Platforms Explicitly Block ML Training:**
   - **Unsplash / Unsplash+**, **Pexels**, and **Pixabay (Canva Content License)** explicitly prohibit scraping, dataset creation, and ML/AI training in their Terms of Service / licenses (which also function as express Text & Data Mining reservations under EU DSM Directive Art. 4(3)).
   - **Openverse** prohibits scraping and bulk harvesting in its API Terms of Service.
   - **Wikimedia Commons**, **Smithsonian Open Access (`CC0 1.0`)**, **Library of Congress**, **Europeana**, **NYPL**, and **Internet Archive** do not waive performer personality, publicity, or GDPR Art. 4(14)/Art. 9 biometric protections via copyright tags; Wikimedia Commons explicitly warns that CC licenses do not clear identifiable-person rights (`Commons:Photographs_of_identifiable_people`), and **EDPB Opinion 28/2024** confirms that unlawfully scraped training data taints downstream model weights.
3. **Standard Pose-Estimation Benchmarks Are Non-Commercial & Non-Adult-Verified:**
   - `coco_wholebody`, `mpii_human_pose`, `human3_6m`, `amass`, `posetrack_21`, `finegym`, `penn_action`, and `sportshhi` are restricted to non-commercial/academic research; `coco_wholebody`, `mpii_human_pose`, `posetrack_21`, and `finegym` include or likely include minors.
4. **Actionable Candidate Path (`PRIMARY_FT1_CANDIDATE` vs. `EVAL_OR_BENCHMARK_ONLY`):**
   - **`commissioned_adult_demonstrator_corpus`** (protocol specified in `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §7) is the **sole viable `PRIMARY_FT1_CANDIDATE`** capable of satisfying `contracts.RightsRecord` (`rights_cleared=True`, `training_cleared=True`, `minors_excluded=True`, `derived_artifact_cleared=True`, and `retention_deletion_ref`).
   - **`ujannchor`** (`EVAL_OR_BENCHMARK_ONLY`) and **`imperial_dance`** (`EVAL_OR_BENCHMARK_ONLY`, subject to explicit author license) are valuable strictly for separate non-commercial academic reference/benchmarking, never commercial weight training.
   - **`finedance`**, **`dd100_duolando`**, **`dancedb_ucy`**, **`aist_dance_db`**, **`aist_plusplus`**, **`cmu_mocap`**, **`human3_6m`**, and **`amass`** serve only as `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` under their respective non-commercial or MoCap-only boundaries.

---

## 2. Master Parity Matrix (1:1 with `dataset_suitability_register.json`)

| ID | Category | Doc'd | Accessible | Training Permission | Consent / Minors / Deriv. Rights | Tier / Domain / Usefulness |
|---|---|---|---|---|---|---|
| `ujannchor` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `HIGH` / `HIGH` / `EVAL_OR_BENCHMARK_ONLY` |
| `imperial_dance` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `MEDIUM` / `LOW` / `EVAL_OR_BENCHMARK_ONLY` |
| `finedance` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `MEDIUM` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `dd100_duolando` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `MEDIUM` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `aist_dance_db` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `aist_plusplus` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `dancedb_ucy` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `motorica_dance` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `choreomaster` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `lets_dance` | `academic_ballet_dance` | `true` | `BROKEN_OR_UNAVAILABLE` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `MEDIUM` / `REJECTED` |
| `dancetrack` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `REJECTED` |
| `aioz_gdance` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `wholodance` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `LOW` / `MEDIUM` / `REJECTED` |
| `phantomdance` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `transpondancer` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `kinetics_400_600_700` | `academic_ballet_dance` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `REJECTED` |
| `ntu_rgb_d_120` | `academic_ballet_dance` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `VERIFIED` / `VERIFIED_ADULT_ONLY` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `cmu_mocap` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `VERIFIED_CLEARED` | `NOT_OBSERVED` / `NOT_OBSERVED` / `VERIFIED_CLEARED` | `LOW` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `sfu_mocap` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `REJECTED` |
| `motion_bank_cla` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `REJECTED` |
| `labanotation_xml_tooling` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `VERIFIED_CLEARED` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `LOW` / `NONE` / `REJECTED` |
| `nypl_digital_collections` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `MEDIUM` / `REJECTED` |
| `europeana` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `jacobs_pillow_dance_interactive` | `movement_choreography_cultural` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `MEDIUM` / `REJECTED` |
| `wikimedia_commons_ballet` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `MEDIUM` / `HIGH` / `REJECTED` |
| `smithsonian_open_access` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `VERIFIED_CLEARED` | `NOT_OBSERVED` / `CONTAINS_MINORS_DISQUALIFIED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `library_of_congress` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `internet_archive` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `UNSPECIFIED_OR_AMBIGUOUS` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `openverse` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `NOT_OBSERVED` | `LOW` / `LOW` / `REJECTED` |
| `unsplash` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `MEDIUM` / `REJECTED` |
| `pexels` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `MEDIUM` / `REJECTED` |
| `pixabay` | `open_licensed_media` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `LOW` / `REJECTED` |
| `coco_wholebody` | `pose_estimation_mocap_benchmark` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `NONE` / `REJECTED` |
| `mpii_human_pose` | `pose_estimation_mocap_benchmark` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `human3_6m` | `pose_estimation_mocap_benchmark` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `VERIFIED_ADULT_ONLY` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `NONE` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `amass` | `pose_estimation_mocap_benchmark` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `NOT_OBSERVED` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `MEDIUM` / `LOW` / `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` |
| `posetrack_21` | `pose_estimation_mocap_benchmark` | `true` | `GATED_APPROVAL_REQUIRED` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `finegym` | `pose_estimation_mocap_benchmark` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `CONTAINS_MINORS_DISQUALIFIED` / `SHAREALIKE_OR_RESTRICTED` | `LOW` / `LOW` / `REJECTED` |
| `penn_action` | `pose_estimation_mocap_benchmark` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `sportshhi` | `pose_estimation_mocap_benchmark` | `true` | `ACCESSIBLE_PUBLIC` | `PROHIBITED_OR_NC_CONFLICT` | `INADEQUATE` / `NOT_OBSERVED` / `SHAREALIKE_OR_RESTRICTED` | `UNSUITABLE` / `NONE` / `REJECTED` |
| `commissioned_adult_demonstrator_corpus` | `commissioned_adult_demonstrator` | `false` | `NOT_OBSERVED` | `NOT_OBSERVED` | `NOT_OBSERVED` / `NOT_OBSERVED` / `NOT_OBSERVED` | `HIGH` / `HIGH` / `PRIMARY_FT1_CANDIDATE` |

---

## 3. Detailed Five-Attribute Evaluations by Category

### Category 1: Academic Ballet & Dance Datasets (`academic_ballet_dance`)

#### `ujannchor` — UJAnnChor (AnnChor Dataset)
1. **`publicly_documented`:** `true` | Citation: Bowditch & van der Haar, ICPR 2024 | URL: `https://github.com/dvanderhaar/UJAnnChor` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Annotations (JSON/CSV) and YouTube manifests are public on GitHub; raw 720p videos are fetched externally via YouTube identifiers rather than hosted directly.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — `CC BY-NC-SA 4.0` (annotations/dataset); underlying videos governed by YouTube ToS and uploader copyrights.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED` — Public competition/rehearsal YouTube ballet clips include minors and lack ML consent.
5. **`scientific_suitability`:** `HIGH` | Modalities: `["video"]` | Coverage: 100% classical ballet, 1,020 videos from 51 solos (20 variations each), 24,600+ temporal annotations across 11 core classical ballet classes (curated from 20 initial classes by ballet SMEs) | Granularity: `segment` | Quality: SME-curated 11-class classical ballet taxonomy with temporal start/end action boundaries in VGG VIA format; formal IAA kappa `NOT_OBSERVED` | Groups: `51` | Diversity: High (real stage, competition, rehearsal RGB solo video) | Domain match: `HIGH` | Usefulness: `EVAL_OR_BENCHMARK_ONLY` (strictly non-commercial academic reference only if separately authorized).

#### `imperial_dance` — ImperialDance (DanceMVP)
1. **`publicly_documented`:** `true` | Citation: Zhong & Demiris, AAAI 2024 | URLs: `https://github.com/YunZhongNikki/ImperialDance-Dataset`, `https://github.com/YunZhongNikki/DanceMVP` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Motion arrays hosted via Google Drive link in README; music references are YouTube/Bilibili IDs.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — `NOT_OBSERVED` (no `LICENSE` file in either repository root; default copyright applies).
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `MEDIUM` | Modalities: `["mocap_pose"]` | Coverage: Ballet + K-pop/Jazz/Hip-Hop/Urban (20 choreographies, up to 5 ballet `ch0`–`ch4`) across 3 skill tiers (Expert, Intermediate, Beginner) | Granularity: `clip` | Quality: OptiTrack 21-joint 100 fps captures with skill-tier/choreography tags; ballet step-level IAA `NOT_OBSERVED` | Groups: `5` | Diversity: None (OptiTrack studio skeleton only; zero RGB video) | Domain match: `LOW` | Usefulness: `EVAL_OR_BENCHMARK_ONLY` (requires explicit author permission).

#### `finedance` — FineDance
1. **`publicly_documented`:** `true` | Citation: Li et al., ICCV 2023 (`arXiv:2212.03741`) | URLs: `https://github.com/li-ronghui/FineDance`, `https://arxiv.org/abs/2212.03741` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct Google Drive and Baidu Yun links in GitHub README.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Non-commercial scientific research license (NTU S-Lab License 1.0 pattern).
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `MEDIUM` | Modalities: `["mocap_pose", "audio"]` | Coverage: ~14.6h across 346 dances and 22 fine-grained genres; Ballet is 1 of 22 genres | Granularity: `sequence` | Quality: Optical MoCap SMPL-H (body+hands) + `.wav` audio + genre tags; no step-level ballet rubric | Groups: `27` | Diversity: None (MoCap studio only; no RGB video) | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` (non-commercial MoCap prior only).

#### `dd100_duolando` — DD100 (Duolando)
1. **`publicly_documented`:** `true` | Citation: Siyao et al., ICLR 2024 | URL: `https://github.com/lisiyao21/Duolando` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — GitHub instructions plus separate registration at `smpl-x.is.tue.mpg.de` for SMPL-X models.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — `NTU S-Lab License 1.0` + SMPL-X non-commercial license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `MEDIUM` | Modalities: `["mocap_pose", "audio"]` | Coverage: 117 min (~6.5h individual motion, 167 takes / 100 choreographies) across 10 duet genres including classical ballet (*Pas de deux*) | Granularity: `sequence` | Quality: 55-joint duet SMPL-X + `.mp3` audio + genre tags; no step-level ballet taxonomy | Groups: `NOT_OBSERVED` | Diversity: None (MoCap only; no RGB video) | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`.

#### `aist_dance_db` — AIST Dance Video Database
1. **`publicly_documented`:** `true` | Citation: Tsuchida et al., ISMIR 2019 | URL: `https://aistdancedb.ongaaccel.jp/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Portal application form required; raw redistribution prohibited.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Research-free; commercial product/model deployment requires separate AIST commercial agreement.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED` (40 pro dancers; age/ML-weight clearance `NOT_OBSERVED`).
5. **`scientific_suitability`:** `LOW` | Modalities: `["video", "audio"]` | Coverage: 13,939+ videos across 10 genres including *Ballet Jazz* (`gJB`/`mJB`), zero classical ballet | Granularity: `clip` | Quality: Calibrated studio camera/tempo/genre tags; no classical ballet steps | Groups: `40` | Diversity: Studio multi-view (up to 9 cameras + dolly) | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` (non-ballet dance distractor if non-commercial access applied for).

#### `aist_plusplus` — AIST++ Dance Motion Dataset
1. **`publicly_documented`:** `true` | Citation: Li et al., ICCV 2021 | URL: `https://google.github.io/aistplusplus_dataset/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — 3D annotations direct on GitHub; RGB videos gated via AIST Dance DB form.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Annotations `CC BY 4.0`, but paired video/audio training bound by AIST commercial-restricted ToS.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video", "mocap_pose", "audio"]` | Coverage: 1,408 sequences across 10 AIST genres (*Ballet Jazz*, not classical ballet) | Granularity: `keypoint` | Quality: 2D/3D keypoints, SMPL, 9-view cameras | Groups: `30` | Diversity: Studio 9-camera multi-view | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`.

#### `dancedb_ucy` — DanceDB (University of Cyprus)
1. **`publicly_documented`:** `true` | Citation: Aristidou et al., UCY | URL: `https://dancedb.cs.ucy.ac.cy/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Portal registration and click-through license acceptance required.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — UCY Non-Commercial Scientific Research license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["mocap_pose", "video"]` | Coverage: Cypriot/Greek folk, expressive contemporary, limited ballet-infused contemporary | Granularity: `sequence` | Quality: Optical MoCap (FBX/C3D) + reference `.mp4` + emotion/style tags | Groups: `NOT_OBSERVED` | Diversity: MoCap studio + reference video | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`.

#### `motorica_dance` — Motorica Dance Dataset
1. **`publicly_documented`:** `true` | Citation: Alexanderson & Ericsson, SIGGRAPH 2023 | URL: `https://github.com/simonalexanderson/MotoricaDanceDataset` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct download via GitHub.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Motorica AB non-commercial academic research only; prohibits commercial ML training.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["mocap_pose", "audio"]` | Coverage: Zero ballet (8 styles: Hip-hop, Krumping, Popping, Locking, Jazz, Charleston, Tap, Casual) | Granularity: `sequence` | Quality: 120 fps OptiTrack MoCap | Groups: `NOT_OBSERVED` | Diversity: None (MoCap studio only) | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `choreomaster` — ChoreoMaster
1. **`publicly_documented`:** `true` | Citation: Chen et al., SIGGRAPH 2021 | URL: `https://github.com/NetEase-GameAI/ChoreoMaster` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — GitHub links (1.48h / 160,136 frames at 30 fps).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Non-commercial scientific research license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["mocap_pose", "audio"]` | Coverage: Zero classical ballet (paper explicitly states ballet and waltz unsupported) | Granularity: `sequence` | Quality: FBX + music + rhythm/style JSON | Groups: `NOT_OBSERVED` | Diversity: None (MoCap only) | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `lets_dance` — Let's Dance
1. **`publicly_documented`:** `true` | Citation: Castro et al., 2018 (`arXiv:1801.07388`) | URLs: `https://arxiv.org/abs/1801.07388`, `https://github.com/xrenaa/Skeleton_Dance_Dataset` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `BROKEN_OR_UNAVAILABLE` — Original Georgia Tech download link degraded; third-party skeleton scripts remain.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — `CC BY-NC-SA 4.0` + online YouTube copyrights.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video"]` | Coverage: 100 ~10s clips labeled `Ballet` of 1,000 clips (clip-level genre tag only) | Granularity: `clip` | Quality: Coarse genre label only; 75% multi-person frames | Groups: `NOT_OBSERVED` | Diversity: In-the-wild online videos | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

#### `dancetrack` — DanceTrack
1. **`publicly_documented`:** `true` | Citation: Sun et al., CVPR 2022 | URL: `https://github.com/DanceTrack/DanceTrack` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct download via GitHub.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Annotations `CC BY 4.0`, code `MIT`, dataset non-commercial research only.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video"]` | Coverage: Uniform-outfit group dance tracking (no ballet step taxonomy) | Granularity: `segment` | Quality: High MOT bounding boxes/IDs; zero ballet labels | Groups: `NOT_OBSERVED` | Diversity: Stage/rehearsal group clips | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `aioz_gdance` — AIOZ-GDANCE
1. **`publicly_documented`:** `true` | Citation: Le et al., CVPR 2023 | URLs: `https://aioz-ai.github.io/AIOZ-GDANCE/`, `https://github.com/aioz-ai/AIOZ-GDANCE` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — GitHub & Hugging Face (`aiozai/AIOZ-GDANCE`).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Non-commercial scientific research license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["mocap_pose", "audio"]` | Coverage: Commercial/pop/electronic/Zumba group dances (negligible ballet) | Granularity: `sequence` | Quality: Estimated SMPL from in-the-wild videos | Groups: `NOT_OBSERVED` | Diversity: In-the-wild sources (SMPL + audio) | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `wholodance` — WhoLoDancE
1. **`publicly_documented`:** `true` | Citation: EU H2020 #688865 (2016–2018) | URL: `https://cordis.europa.eu/project/id/688865` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Zenodo deliverables `CC-BY 4.0`, but raw multi-TB MoCap repository restricted to consortium partners.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Consortium-restricted raw dataset.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["mocap_pose"]` | Coverage: Ballet, contemporary, flamenco, Greek folk with LMA in deliverables (raw data inaccessible) | Granularity: `segment` | Quality: Expert LMA ontology design in docs; raw files inaccessible | Groups: `NOT_OBSERVED` | Diversity: Consortium studio (inaccessible) | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

#### `phantomdance` — PhantomDance (DanceFormer)
1. **`publicly_documented`:** `true` | Citation: Li et al., AAAI 2022 (`arXiv:2103.10206`) | URLs: `https://github.com/libuyu/PhantomDanceDataset`, `https://arxiv.org/abs/2103.10206` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Google Drive / Baidu NetDisk links + Unity3D toolkit in GitHub README.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — Repo utilities under MIT License; paired music/dataset commercial rights `NOT_OBSERVED`.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["mocap_pose", "audio"]` | Coverage: 13 stylized genres (Urban, Chinese Classical, anime/idol; ~9.5h SMPL 24-joint animations); zero classical ballet | Granularity: `sequence` | Quality: Animator-crafted synthetic key poses | Groups: `NOT_OBSERVED` | Diversity: None (synthetic 3D animation only) | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `transpondancer` — Transpondancer (AlphaPose-to-Ballet Code Pipeline)
1. **`publicly_documented`:** `true` | Citation: `Yuning-J/Transpondancer` | URL: `https://github.com/Yuning-J/Transpondancer` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Code/classifier repository on GitHub (no media corpus).
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — `NOT_OBSERVED` cleared media dataset license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["text_metadata"]` | Coverage: Classifier target labels for ballet terms (not a dataset) | Granularity: `none` | Quality: Unverified heuristic pipeline; IAA `NOT_OBSERVED` | Groups: `NOT_OBSERVED` | Diversity: None (code repo only) | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `kinetics_400_600_700` — Kinetics-400 / 600 / 700 (Dance Subsets)
1. **`publicly_documented`:** `true` | Citation: Kay et al., 2017 / Carreira et al., 2018–2019 | URL: `https://github.com/cvdfoundation/kinetics-dataset` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — CSV annotations of YouTube IDs (subject to YouTube link rot).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Metadata `CC BY 4.0`; YouTube videos third-party copyrighted.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video"]` | Coverage: Coarse `'dancing ballet'` clip class only | Granularity: `clip` | Quality: 10s crowd-verified YouTube labels | Groups: `NOT_OBSERVED` | Diversity: Unconstrained YouTube | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `ntu_rgb_d_120` — NTU RGB+D & NTU RGB+D 120
1. **`publicly_documented`:** `true` | Citation: Shahroudy et al., CVPR 2016; Liu et al., TPAMI 2019 | URL: `https://rose1.ntu.edu.sg/dataset/actionRecognition/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Institutional registration and signed release agreement with NTU ROSE Lab.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Non-commercial academic/research agreement.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: VERIFIED`, `minors_exclusion_status: VERIFIED_ADULT_ONLY`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED` (explicitly excludes children/vulnerable subjects, but commercial weights barred).
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["video", "mocap_pose"]` | Coverage: Zero ballet (120 daily/health/mutual actions) | Granularity: `clip` | Quality: High Kinect lab benchmark; irrelevant domain | Groups: `106` | Diversity: Indoor Kinect lab | Domain match: `NONE` | Usefulness: `REJECTED`.

---

### Category 2: Publicly Documented Movement, Choreography & Cultural Collections (`movement_choreography_cultural`)

#### `cmu_mocap` — CMU Graphics Lab Motion Capture Database
1. **`publicly_documented`:** `true` | Citation: Carnegie Mellon University (NSF EIA-0196217) | URL: `http://mocap.cs.cmu.edu/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct download (`ASF/AMC`, `C3D`, `BVH`).
3. **`training_permission_status`:** `VERIFIED_CLEARED` (`commercial_training_allowed: true`) — Free for all uses including commercial & ML training (NSF acknowledgment required; direct raw resale barred).
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: VERIFIED_CLEARED` (pre-GDPR skeletal data without RGB faces).
5. **`scientific_suitability`:** `LOW` | Modalities: `["mocap_pose"]` | Coverage: 2,605 sequences across 144 subjects; minimal dance (`Subject 05` modern/ballet-adjacent trials) | Granularity: `sequence` | Quality: Vicon 3D markers; no step-level ballet labels | Groups: `144` | Diversity: None (MoCap studio only; no RGB video) | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`.

#### `sfu_mocap` — SFU Motion Capture Database
1. **`publicly_documented`:** `true` | Citation: SFU & NUS | URL: `http://mocap.cs.sfu.ca/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct download (`BVH`, `C3D`, `FBX`, `HDF`).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Academic/research only; commercial use prohibited.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["mocap_pose"]` | Coverage: 30 subjects, small general dance category | Granularity: `sequence` | Quality: Optical MoCap without ballet taxonomy | Groups: `30` | Diversity: None (MoCap only) | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `motion_bank_cla` — Motion Bank (Forsythe) & Choreographic Language Agent (CLA)
1. **`publicly_documented`:** `true` | Citation: Motion Bank / Hochschule Mainz & OpenEnded Group | URL: `https://motionbank.org/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Web-viewable digital scores (`Piecemaker`, `PM2GO`); bulk media varies.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Educational viewing only; choreographies copyrighted IP.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video", "text_metadata"]` | Coverage: Contemporary Forsythe/McGregor idioms (not classical ballet) | Granularity: `segment` | Quality: Time-aligned score visualizations | Groups: `NOT_OBSERVED` | Diversity: Multi-angle studio scores | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `labanotation_xml_tooling` — Labanotation / Kinetography XML & Tooling
1. **`publicly_documented`:** `true` | Citation: Microsoft `LabanotationSuite`, `LabanXML`, `MovementXML`, MPI `ELAN` | URL: `https://github.com/microsoft/LabanotationSuite` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Software/schemas downloadable on GitHub; large Labanotation classical ballet video corpora `NOT_OBSERVED`.
3. **`training_permission_status`:** `VERIFIED_CLEARED` (`commercial_training_allowed: false` as dataset — code/tooling only) — `MIT License` for `LabanotationSuite`; ethnographic corpora vary (`CC BY-NC`).
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["text_metadata"]` | Coverage: Schema/tiering patterns (ELAN `.eaf`, XML notation), not a media corpus | Granularity: `segment` | Quality: Formal schema tooling | Groups: `NOT_OBSERVED` | Diversity: None (software/schema only) | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `nypl_digital_collections` — NYPL Digital Collections (incl. Jerome Robbins Dance Division)
1. **`publicly_documented`:** `true` | Citation: New York Public Library Digital Collections | URL: `https://www.nypl.org/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — REST API & IIIF endpoints.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Metadata `CC0 1.0`, media assets per-item restricted; API non-commercial guidelines.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "video", "text_metadata"]` | Coverage: Historical ballet photos/programs without step labels | Granularity: `unlabeled` | Quality: Archival bibliographic metadata only | Groups: `NOT_OBSERVED` | Diversity: Historical theatrical prints | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

#### `europeana` — Europeana Cultural Heritage / IIIF
1. **`publicly_documented`:** `true` | Citation: Europeana Foundation | URL: `https://www.europeana.eu/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — REST & IIIF APIs.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — Mixed institutional media rights (`CC0`/`CC-BY`/in-copyright); IIIF is a protocol, not a license.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "text_metadata"]` | Coverage: Historical European ballet paintings/costumes/stills | Granularity: `unlabeled` | Quality: Curatorial metadata only | Groups: `NOT_OBSERVED` | Diversity: Museum scans/ephemera | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `jacobs_pillow_dance_interactive` — Jacob's Pillow Dance Interactive
1. **`publicly_documented`:** `true` | Citation: Jacob's Pillow Dance Interactive | URL: `https://danceinteractive.jacobspillow.org/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Web streaming only; downloading/scraping barred.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — All rights reserved; Terms of Use explicitly prohibit downloading/scraping.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["video"]` | Coverage: Archival dance excerpts (legally barred) | Granularity: `clip` | Quality: Curatorial notes only | Groups: `NOT_OBSERVED` | Diversity: Archival stage footage | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

---

### Category 3: Openly Licensed Image & Video Resources & Stock Platforms (`open_licensed_media`)

#### `wikimedia_commons_ballet` — Wikimedia Commons (`Category:Ballet`)
1. **`publicly_documented`:** `true` | URLs: `https://commons.wikimedia.org/wiki/Category:Ballet`, `https://commons.wikimedia.org/wiki/Commons:Photographs_of_identifiable_people` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — MediaWiki API & direct downloads.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — Per-file `CC0`/`CC BY 4.0`/`CC BY-SA 4.0`/PD copyright licenses; `CC BY-SA` weight-copyleft risk; Wikimedia explicitly warns CC does not waive personality/GDPR rights.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `MEDIUM` | Modalities: `["image"]` | Coverage: High volume of still ballet photos (minimal high-FPS video), crowd titles only | Granularity: `unlabeled` | Quality: Unstandardized uploader tags requiring expert review | Groups: `NOT_OBSERVED` | Diversity: High | Domain match: `HIGH` | Usefulness: `REJECTED` (disqualified for commercial/adult ML training under EDPB Opinion 28/2024 & minors-exclusion policy).

#### `smithsonian_open_access` — Smithsonian Open Access
1. **`publicly_documented`:** `true` | URLs: `https://www.si.edu/openaccess`, `https://github.com/Smithsonian/OpenAccess` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Bulk JSON metadata on GitHub & `api.data.gov` Content API.
3. **`training_permission_status`:** `VERIFIED_CLEARED` (`commercial_training_allowed: true`) — `CC0 1.0` copyright waiver on Open Access items (privacy/publicity caveats noted for living persons).
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "text_metadata"]` | Coverage: Historical ballet stills, costumes, portraits, scarce film | Granularity: `unlabeled` | Quality: Museum catalog descriptions only | Groups: `NOT_OBSERVED` | Diversity: Historical archival prints | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `library_of_congress` — Library of Congress (Dance & Ballet Collections)
1. **`publicly_documented`:** `true` | URL: `https://www.loc.gov/collections/african-american-ballet-in-washington-dc-a-legacy-in-motion/about-this-collection/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Web & JSON API.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — Mixed US Public Domain vs in-copyright/donor-restricted holdings.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "video", "text_metadata"]` | Coverage: Historical US dance/ballet stills and reels | Granularity: `unlabeled` | Quality: Finding-aid metadata only | Groups: `NOT_OBSERVED` | Diversity: Historical photos/films | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `internet_archive` — Internet Archive
1. **`publicly_documented`:** `true` | URL: `https://archive.org/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Web & S3-like API.
3. **`training_permission_status`:** `UNSPECIFIED_OR_AMBIGUOUS` (`commercial_training_allowed: false`) — Mixed PD/CC/orphaned/copyrighted items.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video", "image", "audio"]` | Coverage: Historic broadcasts/films without step taxonomy | Granularity: `unlabeled` | Quality: Uploader/archival metadata | Groups: `NOT_OBSERVED` | Diversity: Low-res archival broadcasts | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `openverse` — Openverse
1. **`publicly_documented`:** `true` | URLs: `https://openverse.org/`, `https://api.openverse.org/v1/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Rate-capped REST API (20/min, 200/day anonymous).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — API ToS explicitly prohibits scraping and bulk harvesting.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: NOT_OBSERVED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "audio"]` | Coverage: Noisy web CC tags | Granularity: `unlabeled` | Quality: Upstream alt-text | Groups: `NOT_OBSERVED` | Diversity: Mixed web photos | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `unsplash` — Unsplash / Unsplash+
1. **`publicly_documented`:** `true` | URLs: `https://unsplash.com/terms`, `https://unsplash.com/license` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Public portal & API.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Explicitly prohibits ML/AI datasets and model training.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["image"]` | Coverage: Stock aesthetics without technical pose taxonomy | Granularity: `unlabeled` | Quality: Stock keywords | Groups: `NOT_OBSERVED` | Diversity: Stock photography | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

#### `pexels` — Pexels
1. **`publicly_documented`:** `true` | URL: `https://www.pexels.com/terms-of-service/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Public portal & API.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Explicitly prohibits scraping/extraction including for ML purposes.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["image", "video"]` | Coverage: Generic stock dance | Granularity: `unlabeled` | Quality: Stock tags | Groups: `NOT_OBSERVED` | Diversity: Stock media | Domain match: `MEDIUM` | Usefulness: `REJECTED`.

#### `pixabay` — Pixabay
1. **`publicly_documented`:** `true` | URL: `https://pixabay.com/service/terms/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Public portal & API.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Canva Content License Agreement prohibits ML/AI purposes and person identification.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["image", "video"]` | Coverage: Generic stock dance | Granularity: `unlabeled` | Quality: Stock tags | Groups: `NOT_OBSERVED` | Diversity: Stock media | Domain match: `LOW` | Usefulness: `REJECTED`.

---

### Category 4: Pose-Estimation & Motion-Capture Benchmark Datasets (`pose_estimation_mocap_benchmark`)

#### `coco_wholebody` — COCO-WholeBody
1. **`publicly_documented`:** `true` | Citation: Jin et al., ECCV 2020 | URL: `https://github.com/jin-s13/COCO-WholeBody` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Annotations + MS COCO 2017 Flickr images.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Annotations `CC BY 4.0` restricted to non-commercial research only; Flickr images.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["image", "mocap_pose"]` | Coverage: 133 whole-body keypoints, zero ballet labels | Granularity: `keypoint` | Quality: High general pose benchmark | Groups: `NOT_OBSERVED` | Diversity: In-the-wild Flickr | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `mpii_human_pose` — MPII Human Pose
1. **`publicly_documented`:** `true` | Citation: Andriluka et al., CVPR 2014 | URL: `https://human-pose.mpi-inf.mpg.de/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct MPI download.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — 2-clause BSD annotations; non-commercial only due to YouTube frames.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["image", "mocap_pose"]` | Coverage: Everyday activities, no ballet | Granularity: `keypoint` | Quality: Legacy 2D 16-joint annotations | Groups: `NOT_OBSERVED` | Diversity: YouTube everyday clips | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `human3_6m` — Human3.6M
1. **`publicly_documented`:** `true` | Citation: Ionescu et al., IEEE TPAMI 2014 | URL: `https://vision.imar.ro/human3.6m` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Registration and IMAR academic agreement required.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Academic use only.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: VERIFIED_ADULT_ONLY` (11 adult actors), `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video", "mocap_pose"]` | Coverage: 17 everyday lab scenarios, zero ballet | Granularity: `keypoint` | Quality: Calibrated Vicon 3D ground truth | Groups: `11` | Diversity: Single indoor MoCap lab | Domain match: `NONE` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR` (non-commercial 3D human pose prior only).

#### `amass` — AMASS
1. **`publicly_documented`:** `true` | Citation: Mahmood et al., ICCV 2019 | URL: `https://amass.is.tue.mpg.de/` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — MPI registration required.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — MPI Non-Commercial Scientific Research License + SMPL/MANO terms.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `MEDIUM` | Modalities: `["mocap_pose"]` | Coverage: 300+ subjects, 11,000+ SMPL/SMPL-X motions (incl. DanceDB & CMU dance subsets, no step labels) | Granularity: `sequence` | Quality: Unified SMPL/SMPL-X fits | Groups: `300` | Diversity: None (MoCap only; no RGB video) | Domain match: `LOW` | Usefulness: `AUXILIARY_HARD_NEGATIVE_OR_POSE_PRIOR`.

#### `posetrack_21` — PoseTrack / PoseTrack21
1. **`publicly_documented`:** `true` | Citation: Andriluka et al., CVPR 2018; Doering et al., CVPR 2022 | URLs: `https://posetrack.net/`, `https://github.com/anDoer/PoseTrack21` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `GATED_APPROVAL_REQUIRED` — Signed agreement + email token.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Non-commercial scientific research only.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["video", "mocap_pose"]` | Coverage: Multi-person tracking, zero ballet | Granularity: `keypoint` | Quality: 2D pose tracking | Groups: `NOT_OBSERVED` | Diversity: Sports/crowds | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `finegym` — FineGYM
1. **`publicly_documented`:** `true` | Citation: Shao et al., CVPR 2020 | URL: `https://sdolivia.github.io/FineGym` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Annotations direct + YouTube links.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — `CC BY-NC-SA 4.0` / non-commercial + YouTube copyrights.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: CONTAINS_MINORS_DISQUALIFIED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `LOW` | Modalities: `["video"]` | Coverage: Gymnastics elements only (taxonomy design pattern inspiration; zero ballet) | Granularity: `segment` | Quality: High hierarchical temporal boundaries | Groups: `NOT_OBSERVED` | Diversity: Broadcast gymnastics | Domain match: `LOW` | Usefulness: `REJECTED`.

#### `penn_action` — Penn Action
1. **`publicly_documented`:** `true` | Citation: Zhang et al., ICCV 2013 | URL: `https://dreamdragon.github.io/PennAction` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — Direct tarball (`Penn_Action.tar.gz`).
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — Academic/research only.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["video", "mocap_pose"]` | Coverage: 15 sports/fitness actions, zero ballet | Granularity: `keypoint` | Quality: 2D sports keypoints | Groups: `NOT_OBSERVED` | Diversity: Consumer YouTube | Domain match: `NONE` | Usefulness: `REJECTED`.

#### `sportshhi` — SportsHHI
1. **`publicly_documented`:** `true` | Citation: Wu et al., CVPR 2024 | URL: `https://github.com/MCG-NJU/SportsHHI` | Access date: `2026-12-05`.
2. **`actually_accessible`:** `ACCESSIBLE_PUBLIC` — GitHub & Hugging Face links.
3. **`training_permission_status`:** `PROHIBITED_OR_NC_CONFLICT` (`commercial_training_allowed: false`) — `CC BY-NC 4.0` annotations.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: INADEQUATE`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: SHAREALIKE_OR_RESTRICTED`.
5. **`scientific_suitability`:** `UNSUITABLE` | Modalities: `["video"]` | Coverage: Basketball & volleyball HHI, zero ballet | Granularity: `segment` | Quality: Ball-sport bounding boxes | Groups: `NOT_OBSERVED` | Diversity: Broadcast sports | Domain match: `NONE` | Usefulness: `REJECTED`.

---

### Category 5: Commissioned Adult Demonstrator Strategy (`commissioned_adult_demonstrator`)

#### `commissioned_adult_demonstrator_corpus` — Commissioned Adult (`18+`) Classical Ballet Demonstrator Corpus (Target Strategy)
1. **`publicly_documented`:** `false` | Internal governance specification: `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §7 (informed by GDPR Art. 4(14)/6/9/17, EDPB Opinion 28/2024, EU AI Act Art. 10) | Access date: `2026-12-05`.
2. **`actually_accessible`:** `NOT_OBSERVED` — Planned commissioning target; zero demonstrator media captured or stored locally.
3. **`training_permission_status`:** `NOT_OBSERVED` (`commercial_training_allowed: null`) — Target contract mandates written commercial ML, cloud-transfer (where enabled), and derivative-weights rights (`RightsRecord.rights_cleared=True`, `training_cleared=True`); ingestion fails closed in `contracts.validate_dataset_bundle(require_training_rights=True)` until executed.
4. **`consent_minors_and_derivative_rights`:** `performer_consent_status: NOT_OBSERVED`, `minors_exclusion_status: NOT_OBSERVED`, `derivative_model_rights_status: NOT_OBSERVED` — Target protocol requires GDPR Art. 6(1)(a)/(b) + Art. 9(2)(a) explicit consent, government-ID `18+` age attestation (`minors_excluded=True`), `derived_artifact_cleared=True`, and versioned `retention_deletion_ref` prior to capture.
5. **`scientific_suitability`:** `HIGH` | Modalities: `["image", "video"]` | Coverage: Designed 1:1 against `ballet_concept_ontology_v2.json` (6 FT1 static poses + FT1 controls + deliberate hard-negative sequences + FT2 dynamic actions) | Granularity: `segment` | Quality: Planned blind dual-reviewer adjudication under `O22` 5-state rubric with Cohen's kappa / Krippendorff's alpha tracking and ballet SME verification | Groups: `NOT_OBSERVED` (target `>= 20–30` independent performer/session groups in `test`) | Diversity: Multi-viewpoint, studio/stage lighting, attire diversity, group-disjoint session tracking | Domain match: `HIGH` | Usefulness: `PRIMARY_FT1_CANDIDATE`.
