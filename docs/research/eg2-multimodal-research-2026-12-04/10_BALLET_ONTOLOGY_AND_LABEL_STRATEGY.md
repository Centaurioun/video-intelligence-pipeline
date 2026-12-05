# Ballet Concept Ontology v2 & Reviewed-Label Acquisition Strategy

**Date:** 2026-12-05  
**Companion Machine-Readable Ontology:** `docs/research/eg2-multimodal-research-2026-12-04/ballet_concept_ontology_v2.json` (`schema_version: 2`, `32` concepts validating cleanly into `experiments/eg2_research/contracts.py:ConceptSpec`).  
**Scope:** Reconciles repository ballet vocabularies, surveys external expert-validated ontologies/terminologies, enforces strict FT1-static vs. FT2-dynamic evidence boundaries, and defines the `O22` reviewed-label, active-learning, 6-axis leakage-prevention, synthetic-boundary, and commissioned adult (`18+`) demonstrator protocols.

---

## 1. Survey of External Expert-Validated Terminology & Movement Ontologies

> **Legal & IP Boundary Rule:** Generic classical French ballet step names (e.g., *plié*, *tendu*, *arabesque*, *pirouette*) and general movement-analysis methodologies are **not copyrightable**. By contrast, exact textbook prose definitions, pedagogical progressions, illustrations, examination syllabus manuals, and choreographic scores are **copyrighted works** (and institutional names are often trademarked). Our ontology adopts generic domain vocabulary and open Linked Data URIs, and never copies copyrighted syllabus text verbatim.

| External Resource | Primary Documentation / Host | License / IP Status | Scope & Suitability for Ballet Ontology v2 | Unverified / `NOT_OBSERVED` Boundaries |
|---|---|---|---|---|
| **Gail Grant (*Technical Manual and Dictionary of Classical Ballet*)** | Dover Publications (1967 / 1982 rev.) | Copyrighted book (prose & illustrations copyrighted; underlying French terms public domain) | Gold-standard reference for >800 classical ballet terms, positions, and French spellings across schools. | Internal proprietary pedagogical diagrams not reproduced. |
| **ABT National Training Curriculum (NTC) & Online Ballet Dictionary** | `https://www.abt.org/explore/learn/ballet-dictionary/` | Copyrighted & trademarked (`ABT®`, `American Ballet Theatre®`); NTC manuals restricted to certified teachers | 9-level codified classical technique synthesizing French, Italian, and Russian schools with anatomical alignment. | Certified-only NTC syllabus rubrics `NOT_OBSERVED` publicly. |
| **Royal Academy of Dance (RAD)** | `https://www.royalacademyofdance.org/` | Copyrighted (`RAD Enterprises`); *Dictionary of Classical Ballet Terminology* commercial | Graded and vocational progression hierarchy; useful reference for skill-tier granularity and school-variant notes. | Full paid examination rubric wording `NOT_OBSERVED`. |
| **Vaganova Method** | Agrippina Vaganova, *Basic Principles of Classical Dance* | Modern translations/editions copyrighted; structural principles (*épaulement*, 8 directions, *croisé*/*effacé*/*écarté*) are global heritage | Rigorous biomechanical framing of head/torso/arm/leg coordination and arm-position numbering (1st–3rd). | Specific conservatory examination scripts `NOT_OBSERVED`. |
| **Cecchetti Method (ISTD)** | Cecchetti Society Classical Ballet Faculty (`ISTD`); historical Beaumont & Idzikowski texts | ISTD graded/vocational syllabi, class notes, and textbooks are copyrighted IP | Distinct Italian anatomical line, 5-position arm numbering, and strict *relevé* vs *élevé* distinction. | Proprietary ISTD syllabus notes `NOT_OBSERVED`. |
| **Laban Movement Analysis (LMA) & Labanotation** | Rudolf Laban / LIMS; `https://github.com/microsoft/LabanotationSuite` (`MIT`); `LabanXML` / `MovementXML` | Methodology/framework uncopyrightable; specific books/manuals/scores copyrighted; `LabanotationSuite` is `MIT` | Four-factor analytical framework (**Body, Effort, Shape, Space**) orthogonal to named ballet steps; XML tiering pattern useful for temporal annotation. | Large public Labanotation-annotated classical ballet video corpora `NOT_OBSERVED`. |
| **Benesh Movement Notation (BMN)** | Benesh International at RAD (`https://www.royalacademyofdance.org/`) | Symbolic notation literacy functions as a movement writing system; RAD *Encyclopedia of BMN*, software editors, and registered scores are copyrighted/licensed | Legal/historical choreographic score system; informs multi-part body-alignment tracking without copying proprietary score assets. | Proprietary RAD Benesh score archives `NOT_OBSERVED` without Educational Declaration. |
| **Getty Art & Architecture Thesaurus (AAT)** | `http://vocab.getty.edu/page/aat/300054145` (*ballet (discipline)*), `300054144` (*dance*) | **`ODC-By 1.0`** (Open Data Commons Attribution License) | Persistent multilingual Linked Open Data URIs for top-level cultural/artistic indexing, disciplines, and garments; too coarse for step-level kinematics. | Step-level kinematic URIs absent in AAT. |
| **`DanceOntology.owl` (`DanceOWL` / CretaDance)** | El Raheb & Ioannidis (2011, DOI:`10.1007/978-3-642-34182-3_10`); Barbounaki et al. (Jan 2025, Zenodo DOI:`10.5281/zenodo.14641847`) | **`CC-BY-4.0`** (2025 Zenodo release) | Formal OWL ontology linking Labanotation-inspired movement structure, choreography, and cultural metadata; directly reusable with attribution. | Classical-ballet-specific static pose sub-axioms require SME review (`PENDING_BALLET_SME_REVIEW`). |
| **Schema.org (`DanceEvent`)** | `https://schema.org/DanceEvent` | **`CC BY-SA 3.0`** | Performance/event metadata markup only; no movement, step, or pose semantics. | Step-level semantics absent. |

---

## 2. Ontology Reconciliation & `ConceptSpec` Schema (`ballet_concept_ontology_v2.json`)

`ballet_concept_ontology_v2.json` unifies four repository/spike artifacts into **32 controlled concepts**, each carrying all 7 required `experiments/eg2_research/contracts.py:ConceptSpec` fields (`concept_id`, `canonical_fr`, `family` in `{"static_pose","dynamic_motion","setting_garment","non_ballet","unknown","object"}`, `en_description`, `tr_aliases`, `required_visible_evidence`, `hard_negatives`) alongside explicit **temporal-evidence requirements** (`still_frame_sufficient: bool`, `experiment_scope`, `temporal_evidence_requirement`), `school_variation_notes`, `turkish_ambiguity_notes`, and cross-references:

1. **`<vip-eg2-spike-repo>@78a34995:docs/research/ballet/concepts-v1.md` (`C01`–`C28`) & `ballet-vocabulary-en-tr.csv` (248 entries):**
   - All 28 `v1` concepts map cleanly into v2 (`v1_concept_ids`), preserving operational visual-evidence boundaries, non-ballet controls (`C24`–`C25`), abstention states (`C26`–`C27`), and unresolved-object (`C28`).
2. **`experiments/eg2_research/baselines.py:BALLET_ALIAS_TABLE` (`12` concepts):**
   - Every alias entry maps to an exact v2 concept (`arabesque`, `attitude_derriere`, `plie`, `tendu`, `degage`, `developpe`, `pirouette`, `releve`, `retire`, `saute`, `passe`, and `pointe_demi_pointe` linked via `alias_table_concept_id="pointe"`).
   - Preserves critical Turkish normalization/ambiguity notes: `arabesk` vs. `arabesk_music` (*arabesk* music concerts), `pile` / `pliye` vs. `plié`, `atitüd` / `atitud`, `puant` / `yarım puant`, `piruet` / `pirüet`, `röleve` / `roleve`.
3. **`docs/research/embeddinggemma2-cookbook-2026-12-01/FINE_TUNING_RESEARCH.md` §3 (`6` static + `4` dynamic concepts):**
   - Reconciles the 6 core static postures for FT1 (`arabesque`, `attitude_derriere`, `retire`, `plie`, `tendu`, `pointe_demi_pointe`) and the 4 core dynamic concepts for FT2 (`developpe` vs `grand_battement`, `pirouette`, `saute`, plus transitional `passe` and `releve`).
4. **`experiments/eg2_research/synthetic_fixtures.py` (`10` fixture concepts):**
   - Retains `barre_practice` (`setting_garment`), `arabesk_music` (`non_ballet` disambiguation control), and `non_visible_inconnu` (reconciling `C26` and `unknown_pose`).

> **Expert Validation Gate:** All 32 definitions currently carry `expert_validation_status = "PENDING_BALLET_SME_REVIEW"`. No supervised label set may freeze for gold evaluation or FT1 training until a ballet subject-matter expert (SME) confirms school-variant boundaries and operational definitions.

---

## 3. Strict Separation: FT1 Static-Image Scope vs. FT2 Dynamic-Action Scope

A single still photograph cannot establish temporal transitions (e.g., passing through a position, rising from flat foot, unfolding a leg, or completing a rotation). `ballet_concept_ontology_v2.json` enforces this boundary mechanically via `still_frame_sufficient` and `experiment_scope`:

| Scope | Count | Concept IDs | `still_frame_sufficient` | Labeling Rule |
|---|---|---|---|---|
| **FT1 Core Static Poses** (`FT1_STATIC_IMAGE`) | `6` | `arabesque`, `attitude_derriere`, `retire`, `plie`, `tendu`, `pointe_demi_pointe` | `true` | Valid for single-frame image labeling **only when** required support, foot-ground contact, and knee-line anatomy are unoccluded. Note: `tendu` in FT1 means held full-extension grounded posture (`C07` continuous slide/return belongs to FT2). |
| **FT1 Visual & Abstention Controls** (`FT1_CONTROL`) | `10` | `studio_de_danse`, `theatre`, `tutu`, `barre_practice`, `danse_non_ballet`, `aucun_indice_de_ballet`, `arabesk_music`, `non_visible_inconnu`, `mouvement_ambigu`, `objet_non_identifie` | `true` | Evaluates broad-scene noninferiority (`studio_de_danse`, `theatre`), guards against costume/setting shortcuts (`tutu`, `barre_practice`), tests cultural/lexical disambiguation (`arabesk_music`), and preserves epistemic abstention (`non_visible_inconnu`, `mouvement_ambigu`). |
| **FT2 Dynamic Actions** (`FT2_DYNAMIC_VIDEO`) | `16` | `passe`, `demi_plie`, `grand_plie`, `degage`, `developpe`, `grand_battement`, `releve`, `pirouette`, `chaines`, `saute`, `grand_jete`, `assemble`, `pas_de_chat`, `sissonne`, `cabriole`, `port_de_bras` | `false` | **STRICTLY BARRED** from confirmed gold labeling in single still images (`FINE_TUNING_RESEARCH.md` §3). If a single still frame captures an ambiguous mid-transition phase of `passe` or `releve`, reviewers **must** label `mouvement_ambigu` / `UNKNOWN` (`grade=None`), never force a dynamic action label. |

---

## 4. Reviewed-Label Acquisition Strategy (`O22`) & Five-State Rubric

All human relevance judgments implement `contracts.RELEVANCE_STATES` and `contracts.JudgmentRecord`:

### 4.1 Five-State Relevance Rubric (`contracts.RELEVANCE_STATES`)
| `relevance_state` | `grade` | When Assigned |
|---|---|---|
| **`STRICT`** | `3` | All `required_visible_evidence` criteria for the target concept are directly visible and unoccluded, and all listed `hard_negatives` are ruled out. |
| **`BROAD_ONLY`** | `1` or `2` | Clearly relevant to classical ballet / parent setting or closely related broader pose (e.g., `attitude` variant outside `attitude_derriere`, or clear ballet rehearsal matching `studio_de_danse` without confirming the strict target step). |
| **`IRRELEVANT`** | `0` | Required anatomy/scene is sufficiently visible to judge, and the target concept is demonstrably absent (or a distinct `hard_negative` / `non_ballet` activity is present). |
| **`UNKNOWN`** | `None` *(mandatory)* | Body part, foot-floor contact, knee bend, or temporal phase is occluded, too small, dark, out of frame, or indistinguishable from a neighbor (`non_visible_inconnu` / `mouvement_ambigu`). **Never coerced to `0`.** |
| **`UNJUDGED`** | `None` *(mandatory)* | Item has not yet completed human review (`eval_harness.py` preserves positional rank slots without silently dropping or penalizing as `0`). |

### 4.2 Mandatory `JudgmentRecord` Provenance Fields
Every non-synthetic judgment serialized for `O22` must populate:
- `query_id`, `sample_id` (opaque IDs only; no raw paths), `reviewer_id` (pseudonymized annotator ID),
- `relevance_state` and `grade` (`None` iff `UNKNOWN`/`UNJUDGED`),
- `evidence_class` ∈ `{"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"}` (`VISUALLY_OBSERVED` for visual pose/setting judgments; `None` prohibited when `synthetic_only=False`),
- `evidence_status` = `"OBSERVED"` (never `"SYNTHETIC_*"` on real data),
- `rubric_version` (pinned version matching frozen `ballet_concept_ontology_v2.json` digest),
- `uncertainty` (explicit reason string when `UNKNOWN`, `BROAD_ONLY`, or boundary hesitation occurs),
- `adjudication_ref` (immutable reference ID for dual-reviewer tie-break / SME adjudication).

### 4.3 Positive, Negative, and Hard-Negative Sampling Rules
1. **Multi-Factor Positive Diversity:** Positives per FT1 concept must span distinct performers, viewpoints (front, oblique, profile), lighting (studio daylight vs. theatrical stage), attire (leotard/tights, practice skirt, classical/romantic tutu, warm-ups), and scale (full-frame vs. medium shot), preventing shortcut learning on costume or room background.
2. **Structured Hard-Negative Pairs (Explicitly Adjudicated):**
   - *Anatomical Pose Neighbors:* `arabesque` vs. `attitude_derriere`; `retire` vs. `passe` (dynamic transition); `tendu` (grounded foot) vs. `degage` (airborne foot); `plie` (turned-out stance) vs. non-ballet squat; `pointe_demi_pointe` vs. flat-foot stance in pointe shoes.
   - *Context/Costume Shortcuts:* `tutu` / `barre_practice` / `studio_de_danse` frames exhibiting non-target poses or standing rest (`aucun_indice_de_ballet` for movement queries) so models do not equate tutu/barre with every ballet pose.
   - *Lexical/Cultural Collisions:* `arabesk_music` concert clips as hard negatives for `arabesque`/`arabesk` queries.
3. **Multi-Label Awareness:** Because one image can legitimately satisfy multiple concepts (e.g., `arabesque` + `pointe_demi_pointe` + `tutu` + `theatre`), hard negatives must be verified negative for the anchor concept before inclusion in `TripletRecord` or `MultipleNegativesRankingLoss` batches (`validate_mnrl_batches` prevents same-concept collisions inside a batch).

### 4.4 Active Learning, Blind Dual-Reviewer Adjudication & IAA
1. **Candidate Mining Only (`B0`/`B1`/`R0`):** Retrieval rankings from frozen `B0`, `B1` (`O02`+`O04`), or `R0` may prioritize unjudged candidates for human review (active learning / pooled evaluation), **never** auto-promote model scores or AI panel consensus into gold labels (`O13`/`O22` firewall).
2. **Blinding & Dual Review:** Reviewers see only randomized opaque `sample_id` media clips/stills without model rank, retrieval score, or candidate source provenance. At minimum **20% stratified sample + 100% of boundary/hard-negative/low-margin candidates** undergo independent blind dual review.
3. **Inter-Annotator Agreement (IAA) & Adjudication:** Track **Cohen's kappa** (pairwise binary/ordinal) and **Krippendorff's alpha** (ordinal across `STRICT`/`BROAD_ONLY`/`IRRELEVANT`, plus nominal agreement tracking `UNKNOWN` abstentions). Minimum pilot acceptance target: `kappa >= 0.75` (`alpha >= 0.75`) per concept before freezing FT1 labels; concepts below threshold return for SME rubric clarification. Disagreements resolve via a third senior ballet SME recorded in `adjudication_ref`.

---

## 5. Six-Axis Cross-Split Leakage Prevention (`contracts.validate_group_disjoint_splits`)

Before any active-learning mining, hyperparameter tuning, or triplet generation, samples are partitioned via `contracts.validate_group_disjoint_splits(samples, split_by_sample_id)` into `train`, `val`, and `test`. Splitting is **fail-closed** across all **6 connected-component axes**:
1. `source_id` (no frames/clips from the same underlying video/photo shoot across splits),
2. `source_revision_sha256` (exact byte revision isolation),
3. `group_id` (choreographic/event/recording batch),
4. `performer_group_id` (same dancer/ensemble stays strictly in one split — preventing identity memorization from inflating holdout metrics),
5. `session_id` (same studio session / multi-camera synchronized takes locked to one split),
6. `derived_from_asset_id` (crops, frames, color/lighting variants, or trimmed segments remain bound to their parent asset's split).

**Operational Invariants:**
- Hard-negative mining and `R0`/`FT1` training draw **strictly from `train`**.
- Hyperparameter and stopping thresholds use **`val` only**.
- **`test` remains sealed and uninspected** until the candidate checkpoint is frozen.

---

## 6. Synthetic Augmentation & Domain-Shift Boundaries

1. **Tooling & Plumbing Only for Gold Evaluation:** Synthetic geometric/silhouette assets (e.g., `lane_b_fixtures.py`, CG renders, or diffusion/AI-generated ballet pictures) **MUST NEVER** be labeled `human_gold_accepted=True` or mixed into real-domain `val`/`test` evaluation (`contracts.validate_dataset_bundle` rejects `synthetic_only=True` paired with `human_gold_accepted=True`).
2. **Prohibition on Generative AI Ballet Images as Ground Truth:** Diffusion/AI-generated images frequently hallucinate impossible turnout, fused toes, hyperextended knees, or malformed pointe alignment and **must not** be treated as anatomically valid classical ballet references (`FINE_TUNING_RESEARCH.md` §3).
3. **Permitted Auxiliary Augmentation (`train`-only, Explicitly Tagged):** Photometric/geometric augmentations (crop, slight brightness/contrast, horizontal flip where pose semantics remain symmetric and `derived_from_asset_id` preserves split lock) or explicitly tagged synthetic MoCap-rendered ablations are permitted **only** inside `train` as a controlled ablation arm, with mandatory verification on the **real-domain human-reviewed `test` split**.

---

## 7. Commissioned Adult (`18+`) Demonstrator Capture & Legal Protocol

Because `09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md` establishes that zero public datasets satisfy commercial ML training + adult-only exclusion + derivative-weights clearance, primary FT1 training/evaluation media relies on **commissioned adult (`18+`) classical ballet demonstrators**.

### 7.1 Legal, Biometric & EDPB Opinion 28/2024 Compliance
- **GDPR Art. 4(14), Art. 6 & Art. 9(2)(a) Explicit Consent:** Although movement classification avoids biometric identification templates, high-resolution RGB dance footage depicts identifiable faces and bodies. Commissioning therefore operates under **GDPR Art. 6(1)(a)/(b) + Art. 9(2)(a) Explicit Informed Consent**, supported by a documented **Data Protection Impact Assessment (DPIA)** and UK ICO 2024 Biometric Guidance principles.
- **EDPB Opinion 28/2024 (Model Weights Are Not Automatically Anonymous):** Trained weights derived from unlawfully obtained data are legally tainted, and weights can retain personal data unless extraction/membership-inference risk is negligible. Written commissioning agreements explicitly authorize neural network training and require post-training memorization/leakage risk assessment prior to any external weight release.
- **EU AI Act Art. 10 Governance:** Document dataset lineage, demonstrator skill/attire/viewpoint balance, and bias-evaluation checks without retaining unlawful special-category profiling.

### 7.2 Mandatory `RightsRecord` & Age-Verification Gate
Every commissioned sample ingested into `contracts.SampleRecord` must pass `contracts.RightsRecord` and `validate_dataset_bundle(..., require_training_rights=True)`:
1. **Strict `18+` Adult Verification (`minors_excluded=True`):** Pre-capture government-ID age check (`>= 18` at capture date), recorded via a non-PII-exposing attestation (`age_verified_adult=True`, verifier role, date) without retaining raw ID scans (GDPR Art. 5(1)(c) data minimization).
2. **Written Commercial ML & Derivative-Weights Release (`rights_cleared=True`, `training_cleared=True`, `derived_artifact_cleared=True`):** Explicitly separates access-controlled raw media (non-redistributable) from trained model weights and de-identified evaluation metrics (`derived_artifact_cleared=True`). Sets `cloud_transfer_cleared` explicitly (`True` only if the demonstrator signed off-host GPU compute transfer).
3. **Mandatory Retention & Erasure Binding (`retention_deletion_ref`):** Non-empty versioned policy reference specifying: (a) raw identifiable video TTL and cold-vault/purge schedule, (b) GDPR Art. 13 pre-capture notice of Art. 17 withdrawal mechanics (immediate erasure of raw files from active storage and exclusion from *future* training runs, alongside transparent disclosure regarding non-reversible statistical weights), and (c) `pii_redacted=True` for opaque manifest IDs (`sample_id`, `group_id`, `performer_group_id`, `session_id` carry zero names or filesystem paths).

### 7.3 Capture Script & Multi-Camera Diversity Protocol
To prevent single-studio overfitting and maximize independent `group_id` power (`>= 20–30` independent groups in `test`):
- **Cohort & Location Spread:** Recruit diverse adult pre-professional/professional dancers across multiple independent studios, lighting setups (bright studio daylight, warm tungsten, dark stage theatrical lighting), and outfits (leotards, practice skirts, tutus, warm-ups).
- **Multi-Angle & Paired Hard-Negative Takes:** Capture synchronized or sequential frontal, 45-degree oblique, and profile viewpoints, explicitly pairing each FT1 static pose (`arabesque`, `attitude_derriere`, `retire`, `plie`, `tendu`, `pointe_demi_pointe`) with deliberate near-neighbor hard negatives (e.g., transitioning straight-to-bent rear leg, flat-foot vs. demi-pointe, grounded *tendu* vs. lifted *dégagé*) and non-ballet/control frames.
- **Multi-Camera Session Locking:** All simultaneous camera angles and continuous takes from a single session share `session_id` and `performer_group_id`, guaranteeing via `validate_group_disjoint_splits` that multi-view captures never split across `train`/`val`/`test`.
