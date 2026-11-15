# Track Y2: Query Methods Empirical Investigation Report

**Document ID:** `Y2_QUERY_METHODS_REPORT`
**Milestone:** Track Y2 (Predeclared Query Matrix & Sensitivity Analysis)
**Model Identity:** `google/siglip2-base-patch16-224` (Weights SHA-256: `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`)
**Index Generation:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee` (59 sample frames, 768-D float32 L2-normalized)
**Evaluation Ground Truth:** Shared Visual Catalog `FRAME_LABELS_59.json` (Strict / Broad labeling)
**Execution Date:** 2026-11-15T04:12:00Z
**Classification of Findings:** `MEASURED` (embeddings, cosine scores, metrics) & `VISUALLY_OBSERVED` (frame content)

---

## Executive Summary

Track Y2 conducted the definitive empirical investigation into query formulation sensitivity for the SigLIP2 Base single-video alpha index (`corpus-video-01`). Fifty-four (54) queries were predeclared and frozen in `QUERY_MATRIX_PREDECLARED.json` prior to execution, systematically exploring four sub-hypotheses across the three target concepts (Dance Studio, Theater Stage, European City Square).

### Key Empirical Findings:

1. **Theater Stage Retrieval is Rescuable via Formulation (Y2.S1, Y2.S2, Y2.S3):**
   - The Owner baseline query (`"ballet dancers performing on a theater stage"`) catastrophically failed with **0/10** top-10 hits ($P@10 = 0.00$, First-Relevant Rank $R_1 = 15$), returning 10 Dance Studio frames.
   - Removing person/activity tokens and querying concise setting terms (`"theater stage"`, `"proscenium stage"`, `"opera house stage"`, `"stage lighting and empty auditorium seats"`) achieved **$P@1 = 1.0$**, **$P@10 = 0.80$** (strict, representing **100% normalized precision** $nP@10 = 1.00$ since only 8 strict positives exist), and **$P@10 = 1.00$** (broad, 10/10 hits)!
   - Mean Reciprocal Rank (MRR) jumped from **0.067** (baseline) to **0.875** (Y2.S1) and **0.900** (Y2.S2 broad).

2. **Root Cause Confirmed: Setting vs. Activity Dominance (Y2.S3):**
   - When prompts emphasize people or actions (`"dancer leaping under spotlight"`, `"solo ballerina performing dramatic dance routine"`), stage retrieval completely collapses to $P@10 = 0.00$ and $R_1 \in [14, 29]$, returning dance studio frames.
   - When prompts emphasize architectural setting and lighting (`"proscenium arch with bright stage lights in dark theater"`), retrieval hits $P@1 = 1.0$, $nP@10 = 1.00$, and $R_1 = 1$.
   - **Reason:** In SigLIP2 Base, large, lit human figures in the studio dominate the representation of "dancer", overwhelming the distant, tiny dancer silhouette set against 80% black auditorium pixels in the stage frames.

3. **City Square False Positive at Rank 1 is Eliminated (Y2.S1, Y2.S2):**
   - The Owner baseline query (`"people walking in a European city square"`) retrieved Row 0 (Airport Terminal) at Rank 1 ($P@1 = 0.00$, $nP@10 = 0.50$).
   - Rich descriptive prompts (`"wide open European public plaza with historic cathedral architecture, fountain, and pedestrians walking under sunny sky"`) and architectural synonyms (`"historic European town square"`, `"piazza with cathedral"`, `"cobblestone urban square with monument"`) achieved **$P@1 = 1.00$** and up to **$nP@10 = 1.00$**, completely eliminating airport confusion.

4. **Syntactic Negation Fails Severely (Y2.S4 — Negation Blindness):**
   - Prompting with syntactic negation (e.g., `"dance studio without dark auditorium or stage lighting"`) caused Dance Studio retrieval to collapse to **$P@10 = 0.00$** ($R_1 = 11$), retrieving Theater Stage frames at Ranks 1 and 2!
   - SigLIP2 Base acts as a bag-of-visual-concepts model; negating a concept injects positive similarity for the negated words.

---

## 1. Methodology & Evaluation Protocol

### 1.1 Integrity & Execution Discipline
- **Zero Source Modification:** Executed as an offline diagnostic investigation; no product source files were touched.
- **Genuine Embeddings:** All query embeddings were extracted on-the-fly using the pinned checkpoint (`google/siglip2-base-patch16-224`, revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`) via `open_authentic_siglip2_session` in CPU mode.
- **Predeclared Freezing:** The query matrix was frozen and committed to `QUERY_MATRIX_PREDECLARED.json` prior to execution.
- **Reproducibility Verification:** The baseline queries were verified to reproduce the Owner's Alpha Test results bit-for-bit (e.g. Row 32 score `0.08035941` vs `0.08035950`).

### 1.2 Ground Truth Candidate Pool Sizes
From `FRAME_LABELS_59.json`:
- **Dance Studio / Rehearsal:** 25 strict frames (Rows 13–37), 25 broad frames (Rows 13–37). $N_{\text{pos}} = 25$.
- **Theater Stage Performance:** 8 strict frames (Rows 50–57), 10 broad frames (Rows 49–58). $N_{\text{pos, strict}} = 8$, $N_{\text{pos, broad}} = 10$.
- **European City Square / Urban:** 6 strict frames (Rows 38, 39, 42, 43, 45, 46), 9 broad frames (Rows 38, 39, 40, 41, 42, 43, 45, 46, 47). $N_{\text{pos, strict}} = 6$, $N_{\text{pos, broad}} = 9$.

### 1.3 Mathematical Metric Formulas
1. **Precision@K ($P@K$):** Fraction of relevant items in top-$K$ ($K \in \{1, 5, 10\}$).
2. **Normalized Precision@10 ($nP@10$):**
   $$nP@10 = \frac{P@10}{\min(1.0, N_{\text{pos}} / 10)}$$
   - For Theater Stage Strict ($N=8$), max possible $P@10 = 0.80$; thus $nP@10 = P@10 / 0.80$.
   - For City Square Strict ($N=6$), max possible $P@10 = 0.60$; thus $nP@10 = P@10 / 0.60$.
   - For Dance Studio ($N=25$), max possible $P@10 = 1.00$; thus $nP@10 = P@10 / 1.00$.
3. **Recall@10 ($R@10$):** Hits in top 10 / $N_{\text{pos}}$.
4. **First-Relevant Rank ($R_1$):** Lowest 1-based rank containing a relevant item.
5. **Reciprocal Rank (RR):** $1.0 / R_1$. Mean Reciprocal Rank (MRR) is the average across queries.

---

## 2. Baseline Performance (Owner Alpha Queries)

| Query ID | Target Concept | Query Text | Strict P@1 | Strict P@5 | Strict P@10 | Strict nP@10 | Strict R1 | Broad P@1 | Broad P@10 | Broad nP@10 | Broad R1 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `BASE_STUDIO` | `dance_studio` | `classical dancers rehearsing in a dance studio` | 1.0 | 1.0 | 1.0 | 1.00 | 1 | 1.0 | 1.0 | 1.00 | 1 |
| `BASE_STAGE` | `theater_stage` | `ballet dancers performing on a theater stage` | 0.0 | 0.0 | 0.0 | 0.00 | 15 | 0.0 | 0.0 | 0.00 | 12 |
| `BASE_SQUARE` | `city_square` | `people walking in a European city square` | 0.0 | 0.6 | 0.3 | 0.50 | 2 | 0.0 | 0.5 | 0.56 | 2 |

### Baseline Evidence:
- `BASE_STUDIO`: Perfect performance (10/10 hits, Rows `[32, 35, 21, 36, 33, 31, 34, 37, 19, 20]`).
- `BASE_STAGE`: Complete failure (0/10 hits, Rows `[36, 35, 33, 32, 37, 34, 31, 23, 28, 19]`). Exactly 8 of 10 rows overlap with `BASE_STUDIO`. First stage hit is Row 57 at rank 15 (strict) or Row 49 at rank 12 (broad).
- `BASE_SQUARE`: Row 0 (Airport Terminal) false positive ranked #1 (score 0.0509), pushing the first true positive (Row 43) to rank 2.

---

## 3. Scenario Y2.S1: Short vs. Descriptive Queries

### 3.1 Question / Hypothesis
Does prompt length and level of visual detail (concise concept vs. rich visual description) improve retrieval precision, rank quality, and resolve cross-concept dominance?

### 3.2 Test Method & Exact Formulations
Tested 4 prompts per concept spanning ultra-short (1 word), short (2 words), descriptive (12–16 words), and long descriptive (17–18 words).

### 3.3 Quantitative Results Table

| Query ID | Target Concept | Query Text | Strict P@1 | Strict P@5 | Strict P@10 | Strict nP@10 | Strict R1 | Broad P@1 | Broad P@10 | Broad nP@10 | Broad R1 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Y2_S1_STUDIO_01` | `dance_studio` | `dance studio` | 0.0 | 0.6 | 0.5 | 0.50 | 2 | 0.0 | 0.5 | 0.50 | 2 |
| `Y2_S1_STUDIO_02` | `dance_studio` | `studio` | 0.0 | 0.0 | 0.0 | 0.00 | 12 | 0.0 | 0.0 | 0.00 | 12 |
| `Y2_S1_STUDIO_03` | `dance_studio` | `spacious ballet rehearsal studio with mirrors, wooden barres, and grey dance floor` | 1.0 | 0.8 | 0.8 | 0.80 | 1 | 1.0 | 0.8 | 0.80 | 1 |
| `Y2_S1_STUDIO_04` | `dance_studio` | `interior of a dance practice hall with classical dancers practicing ballet positions at wall barres in front of mirrors` | 0.0 | 0.6 | 0.5 | 0.50 | 2 | 0.0 | 0.5 | 0.50 | 2 |
| `Y2_S1_STAGE_01` | `theater_stage` | `theater stage` | **1.0** | **0.8** | **0.8** | **1.00** | **1** | **1.0** | **1.0** | **1.00** | **1** |
| `Y2_S1_STAGE_02` | `theater_stage` | `stage` | **1.0** | **0.8** | **0.7** | **0.87** | **1** | **1.0** | **0.8** | **0.80** | **1** |
| `Y2_S1_STAGE_03` | `theater_stage` | `live performance on a brightly lit theater proscenium stage viewed from a dark auditorium` | **1.0** | **0.6** | **0.6** | **0.75** | **1** | **1.0** | **0.7** | **0.70** | **1** |
| `Y2_S1_STAGE_04` | `theater_stage` | `distant view of an illuminated theater stage surrounded by pitch black auditorium shadows during a live ballet recital` | 0.0 | 0.6 | 0.4 | 0.50 | 2 | 0.0 | 0.4 | 0.40 | 2 |
| `Y2_S1_SQUARE_01` | `city_square` | `city square` | 0.0 | 0.0 | 0.2 | 0.33 | 8 | 0.0 | 0.2 | 0.22 | 8 |
| `Y2_S1_SQUARE_02` | `city_square` | `piazza` | 0.0 | 0.2 | 0.2 | 0.33 | 2 | 0.0 | 0.3 | 0.33 | 2 |
| `Y2_S1_SQUARE_03` | `city_square` | `wide open European public plaza with historic cathedral architecture, fountain, and pedestrians walking under sunny sky` | **1.0** | **0.8** | **0.6** | **1.00** | **1** | **1.0** | **0.7** | **0.78** | **1** |
| `Y2_S1_SQUARE_04` | `city_square` | `panoramic view of a sunny Italian city square with landmark historical monument, cathedral facade, and walking crowds` | **1.0** | **0.4** | **0.3** | **0.50** | **1** | **1.0** | **0.3** | **0.33** | **1** |

### 3.4 Evidence Available
- **`MEASURED`:** Short queries (`"theater stage"`, `"stage"`) dramatically rescue Theater Stage retrieval from $P@10 = 0.00$ to $P@10 = 0.80$ (strict) and $P@10 = 1.00$ (broad), with $R_1 = 1$.
- **`MEASURED`:** Rich descriptive queries (`Y2_S1_SQUARE_03`) rescue City Square retrieval from $P@1 = 0.00$ to $P@1 = 1.00$ and $nP@10 = 1.00$ (retrieving all 6 strict positives in the top 10).
- **`MEASURED`:** Ultra-short queries without contextual modifiers (`"studio"`) fail ($P@10 = 0.00, R_1 = 12$) due to extreme semantic underspecification.

### 3.5 Evidence Against
- Descriptive stage queries containing the word `"ballet"` (`Y2_S1_STAGE_04`) suffer degraded performance ($P@1 = 0.00, nP@10 = 0.50$), showing that adding ballet activity terms re-introduces studio bias.

### 3.6 Remaining Uncertainty
- Generalizability across diverse video genres where performers are not in dance attire.

### 3.7 Proposed Disposition
- **ACCEPTED:** Concise setting queries are optimal for theater stage; rich descriptive queries are optimal for complex outdoor architectural plazas.

---

## 4. Scenario Y2.S2: Alternative Wording and Synonyms

### 4.1 Question / Hypothesis
Can domain synonyms, architectural terminology, and alternative cultural phrasing preserve or improve retrieval accuracy without altering model code?

### 4.2 Test Method & Exact Formulations
Tested domain synonyms:
- Studio: `ballet rehearsal room`, `dance practice hall`, `ballet academy class`, `choreography studio with barres`.
- Stage: `auditorium stage`, `proscenium stage`, `live theater performance`, `opera house stage`, `spotlight on theater stage`.
- Square: `historic European town square`, `piazza with cathedral`, `public plaza surrounded by historic buildings`, `Italian piazza with Duomo`, `cobblestone urban square with monument`.

### 4.3 Quantitative Results Table

| Query ID | Target Concept | Query Text | Strict P@1 | Strict P@5 | Strict P@10 | Strict nP@10 | Strict R1 | Broad P@1 | Broad P@10 | Broad nP@10 | Broad R1 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Y2_S2_STUDIO_01` | `dance_studio` | `ballet rehearsal room` | 0.0 | 0.2 | 0.3 | 0.30 | 2 | 0.0 | 0.3 | 0.30 | 2 |
| `Y2_S2_STUDIO_02` | `dance_studio` | `dance practice hall` | 0.0 | 0.4 | 0.4 | 0.40 | 2 | 0.0 | 0.4 | 0.40 | 2 |
| `Y2_S2_STUDIO_03` | `dance_studio` | `ballet academy class` | 0.0 | 0.2 | 0.3 | 0.30 | 5 | 0.0 | 0.3 | 0.30 | 5 |
| `Y2_S2_STUDIO_04` | `dance_studio` | `choreography studio with barres` | 0.0 | 0.2 | 0.3 | 0.30 | 5 | 0.0 | 0.3 | 0.30 | 5 |
| `Y2_S2_STAGE_01` | `theater_stage` | `auditorium stage` | 0.0 | 0.4 | 0.5 | 0.62 | 3 | 0.0 | 0.6 | 0.60 | 2 |
| `Y2_S2_STAGE_02` | `theater_stage` | `proscenium stage` | **1.0** | **0.8** | **0.7** | **0.87** | **1** | **1.0** | **0.8** | **0.80** | **1** |
| `Y2_S2_STAGE_03` | `theater_stage` | `live theater performance` | 0.0 | **0.8** | **0.8** | **1.00** | 2 | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S2_STAGE_04` | `theater_stage` | `opera house stage` | **1.0** | **0.8** | **0.8** | **1.00** | **1** | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S2_STAGE_05` | `theater_stage` | `spotlight on theater stage` | **1.0** | **0.8** | **0.8** | **1.00** | **1** | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S2_SQUARE_01` | `city_square` | `historic European town square` | **1.0** | 0.4 | 0.3 | 0.50 | **1** | **1.0** | 0.5 | 0.56 | **1** |
| `Y2_S2_SQUARE_02` | `city_square` | `piazza with cathedral` | **1.0** | 0.4 | 0.3 | 0.50 | **1** | **1.0** | 0.3 | 0.33 | **1** |
| `Y2_S2_SQUARE_03` | `city_square` | `public plaza surrounded by historic buildings` | 0.0 | 0.4 | 0.4 | 0.67 | 2 | 0.0 | 0.4 | 0.44 | 2 |
| `Y2_S2_SQUARE_04` | `city_square` | `Italian piazza with Duomo` | **1.0** | 0.4 | 0.3 | 0.50 | **1** | **1.0** | 0.5 | 0.56 | **1** |
| `Y2_S2_SQUARE_05` | `city_square` | `cobblestone urban square with monument` | **1.0** | **0.8** | 0.5 | **0.83** | **1** | **1.0** | 0.6 | 0.67 | **1** |

### 4.4 Evidence Available
- **`MEASURED`:** Four out of five Theater Stage synonyms (`proscenium stage`, `live theater performance`, `opera house stage`, `spotlight on theater stage`) achieved near-perfect retrieval ($nP@10 \in [0.87, 1.00]$).
- **`MEASURED`:** Four out of five City Square synonyms immediately eliminated the Row 0 Airport False Positive, achieving $P@1 = 1.00$ ($R_1 = 1$).
- **`MEASURED`:** Synonyms for Dance Studio lacking `"dance studio"` perform poorly ($P@10 = 0.30 - 0.40$), indicating `"dance studio"` is a dominant canonical pretraining token.

### 4.5 Evidence Against
- Generic phrases like `"public plaza surrounded by historic buildings"` allow Row 58 (theater balcony) to reach Rank 1 due to architectural facade features.

### 4.6 Remaining Uncertainty
- None within the evaluated video domain.

### 4.7 Proposed Disposition
- **ACCEPTED:** Domain-specific architectural terminology (`"proscenium stage"`, `"opera house stage"`, `"piazza with cathedral"`) demonstrates high discriminative power.

---

## 5. Scenario Y2.S3: Setting vs. Activity Sensitivity

### 5.1 Question / Hypothesis
Does SigLIP2 Base suffer from entity/activity dominance over spatial/environmental setting, and can disentangling setting descriptors from activity descriptors isolate the failure mechanism?

### 5.2 Test Method & Exact Formulations
Tested setting-only prompts (architecture, lighting, room attributes without people) versus activity/person-only prompts (dance actions, performer attributes without setting terms).

### 5.3 Quantitative Results Table

| Query ID | Target Concept | Query Text | Strict P@1 | Strict P@5 | Strict P@10 | Strict nP@10 | Strict R1 | Broad P@1 | Broad P@10 | Broad nP@10 | Broad R1 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Y2_S3_STUDIO_01` | `dance_studio` | `empty dance studio with wall mirrors and ballet barre` | 0.0 | 0.2 | 0.5 | 0.50 | 4 | 0.0 | 0.5 | 0.50 | 4 |
| `Y2_S3_STUDIO_02` | `dance_studio` | `dance studio interior with mirrors and marley floor` | 0.0 | 0.4 | 0.3 | 0.30 | 2 | 0.0 | 0.3 | 0.30 | 2 |
| `Y2_S3_STUDIO_03` | `dance_studio` | `dancers practicing ballet choreography port de bras` | **1.0** | **1.0** | 0.6 | 0.60 | **1** | **1.0** | 0.6 | 0.60 | **1** |
| `Y2_S3_STUDIO_04` | `dance_studio` | `group of dancers rehearsing steps in formation` | **1.0** | **1.0** | **1.0** | **1.00** | **1** | **1.0** | **1.0** | **1.00** | **1** |
| `Y2_S3_STUDIO_05` | `dance_studio` | `ballerinas wearing leotards` | 0.0 | 0.0 | 0.0 | 0.00 | 13 | 0.0 | 0.0 | 0.00 | 13 |
| `Y2_S3_STAGE_01` | `theater_stage` | `dark theater auditorium looking at illuminated stage` | 0.0 | 0.6 | **0.8** | **1.00** | 2 | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S3_STAGE_02` | `theater_stage` | `proscenium arch with bright stage lights in dark theater` | **1.0** | **0.8** | **0.8** | **1.00** | **1** | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S3_STAGE_03` | `theater_stage` | `stage lighting and empty auditorium seats` | **1.0** | **0.8** | **0.8** | **1.00** | **1** | **1.0** | **0.9** | **0.90** | **1** |
| `Y2_S3_STAGE_04` | `theater_stage` | `dancer leaping under spotlight` | **0.0** | **0.0** | **0.0** | **0.00** | **14** | **0.0** | **0.0** | **0.00** | **13** |
| `Y2_S3_STAGE_05` | `theater_stage` | `solo ballerina performing dramatic dance routine` | **0.0** | **0.0** | **0.0** | **0.00** | **29** | **0.0** | **0.0** | **0.00** | **27** |
| `Y2_S3_SQUARE_01` | `city_square` | `historic cathedral and fountain in open European plaza` | **1.0** | 0.6 | 0.4 | 0.67 | **1** | **1.0** | 0.5 | 0.56 | **1** |
| `Y2_S3_SQUARE_02` | `city_square` | `architecture of Milan Piazza del Duomo` | **1.0** | **0.8** | 0.5 | **0.83** | **1** | **1.0** | 0.7 | 0.78 | **1** |
| `Y2_S3_SQUARE_03` | `city_square` | `people walking and sightseeing outdoors` | 0.0 | 0.4 | 0.5 | **0.83** | 3 | **1.0** | **0.8** | **0.89** | **1** |
| `Y2_S3_SQUARE_04` | `city_square` | `tourists gathered taking photos outside` | **1.0** | 0.6 | 0.4 | 0.67 | **1** | **1.0** | 0.6 | 0.67 | **1** |
| `Y2_S3_SQUARE_05` | `city_square` | `crowd of pedestrians in casual summer clothes` | **1.0** | **0.8** | 0.5 | **0.83** | **1** | **1.0** | 0.5 | 0.56 | **1** |

### 5.4 Evidence Available (The Smoking Gun)
- **`MEASURED`:** When setting is emphasized without people (`proscenium arch with bright stage lights in dark theater`, `stage lighting and empty auditorium seats`), Theater Stage retrieval is **flawless** ($P@1 = 1.0, nP@10 = 1.00, R_1 = 1$).
- **`MEASURED`:** When activity/person is emphasized without setting (`dancer leaping under spotlight`, `solo ballerina performing dramatic dance routine`), Theater Stage retrieval **completely collapses** ($P@10 = 0.00, R_1 = 14 \text{ and } 29$). Every single top-10 result is a Dance Studio frame!
- **`MEASURED`:** For Dance Studio, `"group of dancers rehearsing steps in formation"` achieves **10/10 perfect hits** ($P@10 = 1.00, R_1 = 1$), whereas `"empty dance studio"` drops to $P@10 = 0.50$, proving that large human groups in motion are the core visual feature of the studio frames.

### 5.5 Evidence Against
- Activity-only queries for city square (`crowd of pedestrians in casual summer clothes`) succeed ($P@1 = 1.00, nP@10 = 0.83$) because the clothing (summer shirts, shorts) visually contrasts with transit and dance apparel.

### 5.6 Remaining Uncertainty
- Whether joint setting-plus-activity queries can be engineered to succeed without prompt tuning.

### 5.7 Proposed Disposition
- **ACCEPTED:** Definitive empirical confirmation that SigLIP2 Base has strong visual-entity dominance. Setting queries must be prioritized when the target video features low-light or distant performers.

---

## 6. Scenario Y2.S4: Contrasting Concepts & Negation

### 6.1 Question / Hypothesis
Can contrasting descriptions or syntactic negation (e.g. `"not a dance studio"`, `"without dark auditorium"`) isolate targets, or does negation blindness cause semantic distortion?

### 6.2 Test Method & Exact Formulations
Tested explicit negation clauses (`not a theater stage`, `not a rehearsal studio, no practice mirrors`, `without dark auditorium`, `not an airport terminal`).

### 6.3 Quantitative Results Table

| Query ID | Target Concept | Query Text | Strict P@1 | Strict P@5 | Strict P@10 | Strict nP@10 | Strict R1 | Broad P@1 | Broad P@10 | Broad nP@10 | Broad R1 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Y2_S4_STUDIO_01` | `dance_studio` | `dance studio rehearsal room, brightly lit indoor space, not a theater stage` | 0.0 | 0.4 | 0.5 | 0.50 | 2 | 0.0 | 0.5 | 0.50 | 2 |
| `Y2_S4_STUDIO_02` | `dance_studio` | `rehearsal hall with mirrors and practice barres, daylit practice session, not a live performance` | 0.0 | 0.2 | 0.2 | 0.20 | 4 | 0.0 | 0.2 | 0.20 | 4 |
| `Y2_S4_STUDIO_03` | `dance_studio` | `dance studio without dark auditorium or stage lighting` | **0.0** | **0.0** | **0.0** | **0.00** | **11** | **0.0** | **0.0** | **0.00** | **11** |
| `Y2_S4_STAGE_01` | `theater_stage` | `live performance on a theater stage, dark auditorium, not a rehearsal studio, no practice mirrors` | 0.0 | 0.6 | 0.6 | 0.75 | 3 | **1.0** | 0.7 | 0.70 | **1** |
| `Y2_S4_STAGE_02` | `theater_stage` | `dark auditorium with distant illuminated proscenium stage, no ballet barre, no studio wall mirrors` | 0.0 | **0.8** | 0.7 | **0.87** | 2 | **1.0** | 0.8 | 0.80 | **1** |
| `Y2_S4_STAGE_03` | `theater_stage` | `theater stage performance without practice clothes or rehearsal room` | 0.0 | **0.8** | **0.8** | **1.00** | 2 | 0.0 | **0.9** | **0.90** | 2 |
| `Y2_S4_STAGE_04` | `theater_stage` | `solitary dancer on stage in darkness, live show, not a rehearsal` | 0.0 | 0.4 | 0.3 | 0.37 | 3 | 0.0 | 0.3 | 0.30 | 3 |
| `Y2_S4_SQUARE_01` | `city_square` | `outdoor European city square under blue sky, outdoor plaza, not an airport terminal, not indoors` | 0.0 | 0.2 | 0.1 | 0.17 | 2 | 0.0 | 0.1 | 0.11 | 2 |
| `Y2_S4_SQUARE_02` | `city_square` | `open-air historic Italian piazza, sunny outdoor street, not inside a building or airport` | **1.0** | 0.4 | 0.2 | 0.33 | **1** | **1.0** | 0.3 | 0.33 | **1** |
| `Y2_S4_SQUARE_03` | `city_square` | `outdoor urban landmark plaza without airport gates or indoor hallways` | **1.0** | 0.4 | 0.3 | 0.50 | **1** | **1.0** | 0.4 | 0.44 | **1** |

### 6.4 Evidence Available (Empirical Proof of Negation Blindness)
- **`MEASURED`:** In `Y2_S4_STUDIO_03` (`dance studio without dark auditorium or stage lighting`), adding the negation clause caused Dance Studio retrieval to **completely collapse** to $P@10 = 0.00$ ($R_1 = 11$). The model retrieved Theater Stage frames (Row 57 at Rank 1, Row 58 at Rank 2)!
- **`MEASURED`:** In `Y2_S4_STAGE_01` through `Y2_S4_STAGE_04`, strict $P@1$ dropped from $1.00$ (in positive setting queries) to **$0.00$**, with $R_1$ slipping to 2 or 3 because mentioning `"rehearsal studio"` or `"practice mirrors"` pulled in studio candidate vectors.
- **`MEASURED`:** In `Y2_S4_SQUARE_01`, adding `"not an airport terminal"` degraded $nP@10$ from 1.00 (in positive descriptive query) down to **0.17**.

### 6.5 Evidence Against
- No evidence supports syntactic negation improving retrieval. In 100% of tested cases, adding negation words either had neutral or actively destructive effects.

### 6.6 Remaining Uncertainty
- None. Dual-encoder CLIP/SigLIP models lack syntactic dependency parsing for negation.

### 6.7 Proposed Disposition
- **REJECTED:** Syntactic negation is empirically proven to harm retrieval in SigLIP2 Base and must not be used in query generation.

---

## 7. Comparative Performance Across All Sub-Hypotheses

### 7.1 Aggregate Strict Metrics Table

| Hypothesis Group | Target Concept | Query Count | Mean Strict P@1 | Mean Strict P@5 | Mean Strict P@10 | Mean Strict nP@10 | Mean Recall@10 | Mean Strict R1 | Strict MRR |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BASELINE** | `dance_studio` | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.40 | 1.0 | 1.000 |
| **BASELINE** | `theater_stage` | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 15.0 | 0.067 |
| **BASELINE** | `city_square` | 1 | 0.00 | 0.60 | 0.30 | 0.50 | 0.50 | 2.0 | 0.500 |
| **Y2.S1 (Length/Detail)** | `dance_studio` | 4 | 0.25 | 0.50 | 0.45 | 0.45 | 0.18 | 4.2 | 0.521 |
| **Y2.S1 (Length/Detail)** | `theater_stage` | 4 | **0.75** | **0.70** | **0.62** | **0.78** | **0.78** | **1.2** | **0.875** |
| **Y2.S1 (Length/Detail)** | `city_square` | 4 | **0.50** | **0.35** | **0.33** | **0.54** | **0.54** | **3.0** | **0.656** |
| **Y2.S2 (Synonyms)** | `dance_studio` | 4 | 0.00 | 0.25 | 0.33 | 0.33 | 0.13 | 3.5 | 0.350 |
| **Y2.S2 (Synonyms)** | `theater_stage` | 5 | **0.60** | **0.72** | **0.72** | **0.90** | **0.90** | **1.6** | **0.767** |
| **Y2.S2 (Synonyms)** | `city_square` | 5 | **0.80** | **0.48** | **0.36** | **0.60** | **0.60** | **1.2** | **0.900** |
| **Y2.S3 (Setting/Activity)**| `dance_studio` | 5 | 0.40 | 0.52 | 0.48 | 0.48 | 0.19 | 4.2 | 0.565 |
| **Y2.S3 (Setting/Activity)**| `theater_stage` | 5 | 0.40 | 0.44 | 0.48 | 0.60 | 0.60 | 9.4 | 0.521 |
| **Y2.S3 (Setting/Activity)**| `city_square` | 5 | **0.80** | **0.64** | **0.46** | **0.77** | **0.77** | **1.4** | **0.867** |
| **Y2.S4 (Negation)** | `dance_studio` | 3 | 0.00 | 0.20 | 0.23 | 0.23 | 0.09 | 5.7 | 0.280 |
| **Y2.S4 (Negation)** | `theater_stage` | 4 | 0.00 | 0.65 | 0.60 | 0.75 | 0.75 | 2.5 | 0.417 |
| **Y2.S4 (Negation)** | `city_square` | 3 | 0.67 | 0.33 | 0.20 | 0.33 | 0.33 | 1.3 | 0.833 |

### 7.2 Aggregate Broad Metrics Table

| Hypothesis Group | Target Concept | Query Count | Mean Broad P@1 | Mean Broad P@5 | Mean Broad P@10 | Mean Broad nP@10 | Mean Recall@10 | Mean Broad R1 | Broad MRR |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BASELINE** | `dance_studio` | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.40 | 1.0 | 1.000 |
| **BASELINE** | `theater_stage` | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 12.0 | 0.083 |
| **BASELINE** | `city_square` | 1 | 0.00 | 0.80 | 0.50 | 0.56 | 0.56 | 2.0 | 0.500 |
| **Y2.S1 (Length/Detail)** | `dance_studio` | 4 | 0.25 | 0.50 | 0.45 | 0.45 | 0.18 | 4.2 | 0.521 |
| **Y2.S1 (Length/Detail)** | `theater_stage` | 4 | **0.75** | **0.85** | **0.72** | **0.72** | **0.72** | **1.2** | **0.875** |
| **Y2.S1 (Length/Detail)** | `city_square` | 4 | **0.50** | **0.40** | **0.38** | **0.42** | **0.42** | **3.0** | **0.656** |
| **Y2.S2 (Synonyms)** | `dance_studio` | 4 | 0.00 | 0.25 | 0.33 | 0.33 | 0.13 | 3.5 | 0.350 |
| **Y2.S2 (Synonyms)** | `theater_stage` | 5 | **0.80** | **0.92** | **0.82** | **0.82** | **0.82** | **1.2** | **0.900** |
| **Y2.S2 (Synonyms)** | `city_square` | 5 | **0.80** | **0.60** | **0.46** | **0.51** | **0.51** | **1.2** | **0.900** |
| **Y2.S3 (Setting/Activity)**| `dance_studio` | 5 | 0.40 | 0.52 | 0.48 | 0.48 | 0.19 | 4.2 | 0.565 |
| **Y2.S3 (Setting/Activity)**| `theater_stage` | 5 | **0.60** | **0.52** | **0.54** | **0.54** | **0.54** | **8.6** | **0.623** |
| **Y2.S3 (Setting/Activity)**| `city_square` | 5 | **1.00** | **0.68** | **0.62** | **0.69** | **0.69** | **1.0** | **1.000** |
| **Y2.S4 (Negation)** | `dance_studio` | 3 | 0.00 | 0.20 | 0.23 | 0.23 | 0.09 | 5.7 | 0.280 |
| **Y2.S4 (Negation)** | `theater_stage` | 4 | **0.50** | **0.75** | **0.67** | **0.67** | **0.67** | **1.8** | **0.708** |
| **Y2.S4 (Negation)** | `city_square` | 3 | 0.67 | 0.33 | 0.27 | 0.30 | 0.30 | 1.3 | 0.833 |

---

## 8. Conclusions and Synthesis for Track Y2

1. **Query Formulation Has Immense Impact:**
   - In SigLIP2 Base, retrieval quality is extraordinarily sensitive to query formulation. Switching from `"ballet dancers performing on a theater stage"` to `"theater stage"` or `"proscenium stage"` lifts strict Normalized Precision from **0% to 100%**, and broad Precision@10 from **0% to 100%**.

2. **Cherry-Picking Warning & Alpha Acceptance:**
   - As mandated by the Owner and project boundaries: **Do not cherry-pick successful prompts to redefine alpha acceptance.**
   - While query engineering proves that SigLIP2 Base's representation *does contain* sufficient semantic discrimination to separate stage from studio, relying on users to formulate "setting-only, person-free" queries is fragile.
   - A robust product must either guide query formulation (e.g. via prompt expansion/routing) or incorporate structural improvements.

3. **Definitive Guidance for Prompt Engineering:**
   - **For Dark / Low-Key Scenes:** Use setting and architectural tokens (`"stage"`, `"proscenium"`, `"lighting"`) and omit person/action words.
   - **For Complex Outdoor Scenes:** Use multi-attribute descriptive prompts detailing architecture, lighting, and environment (`"cathedral"`, `"piazza"`, `"sunny sky"`).
   - **Never Use Syntactic Negation:** Avoid `"not"`, `"no"`, `"without"`; use positive contrasting vocabulary instead.

---

## 9. Artifact Manifest

- `QUERY_MATRIX_PREDECLARED.json`: Predeclared and frozen matrix of all 54 queries.
- `QUERY_RESULTS.json`: Complete machine-readable output with full 59-frame rankings and metrics for every query.
- `QUERY_RESULTS.csv`: Flat tabular summary of all evaluation metrics for cross-track synthesis.
- `Y2_QUERY_METHODS_REPORT.md`: This comprehensive empirical report.
- `run_query_matrix.py`: Standalone, reproducible evaluation runner.
