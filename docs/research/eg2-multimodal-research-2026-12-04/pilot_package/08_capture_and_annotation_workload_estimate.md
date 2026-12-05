# Capture, Legal Clearance & Annotation Workload Estimate
*(Transparent Operational Effort Model — Stage 1A -> Stage 1B / Tier 1 -> Conditional Tier 2)*

> **Epistemic Status Notice:** All time, throughput, and person-hour rates below are **`ASSUMED_PLANNING_ESTIMATE`** (`NOT_OBSERVED` empirically in this repository). Zero real shoots, performer outreach, or human labeling runs have been executed. This worksheet makes every scheduling assumption explicit so Owner and coordinators can test them during Stage 1A before committing larger resources.

---

## 1. Staged Pilot Scope & Exact Mathematical Group/Image Counts

| Stage / Tier | Independent Groups (`performer_group_id` / `session_id` / `source_id`) | Split Allocation | Target Kept Stills | What This Stage Establishes |
|---|---|---|---|---|
| **Stage 1A — Eval-Only Benchmark Pilot** | **`12–15` groups** | `test` only (`0` `train`, `0` `val`; validated via `validate_group_disjoint_splits(..., required_splits=frozenset({"test"}))`) | **`72–120` stills** *(~6–8 kept stills/group across 6 poses + controls)* | Tests SME ontology signoff, real capture logistics, dual-reviewer IAA (`kappa >= 0.75`, `alpha >= 0.75`), and frozen `B0`/`B1`/`R0` headroom **before** commissioning any `train`/`val` shoots. **Explicitly NOT powered for `+0.10` efficacy claims.** |
| **Stage 1B / Tier 1 — Minimum 3-Split `FT1` Plumbing Pilot** | **`44–48` groups** *(+29–36 new groups beyond Stage 1A)* | `train >= 24`, `val >= 10`, `test = 10–14` *(passes `validate_dataset_bundle(..., require_training_rights=True)`)* | **`180–280` stills** *(~4–6 kept stills/group across `train`/`val`/`test`)* | Verifies end-to-end 3-split `FT1` training, `val` tuning, MNRL batching, and `B0`/`B1`/`R0`/`FT1` plumbing. **Exploratory only — NOT powered for `+0.10` efficacy claims.** |
| **Conditional Tier 2 — Primary Efficacy Scale-Up** | **`105–145` groups** *(+61–97 new groups beyond Tier 1)* | `train >= 60–90`, `val >= 20–25`, **`test >= 25–30`** | **`750–1,080` stills** *(~7–8 kept stills/group)* | Target scale **contingent on** passing Stage-1A/1B gates and confirming empirical paired cluster variance $\hat{\sigma}_\Delta$ via `assess_statistical_power`. |

---

## 2. Explicit Planning Rate Assumptions (`ASSUMED_PLANNING_ESTIMATE` — `NOT_OBSERVED`)

| Work Activity | Assumed Rate (`ASSUMED_PLANNING_ESTIMATE`) | Who Performs It | Notes & Why It Varies |
|---|---|---|---|
| **Pre-shoot coordination & consent prep** | `0.50 hr` per session group + `2.0 hr` one-time setup | Shoot Coordinator | One-time template setup + scheduling/forms per studio session. |
| **On-set `18+` ID check, briefing, multi-angle capture & wrap** | `1.25–1.75 hr` per session group *(~30–45 min active posing + setup/wardrobe change)* | Dancer + Photographer/Coordinator | Faster if 2–3 independent dancers are scheduled sequentially on separate `session_id` blocks at one studio; slower if traveling between studios/stages. |
| **Post-shoot ingestion, SHA-256 logging, opaque ID mapping & QA** | `0.40–0.50 hr` per session group (`~4 min` per kept image) | Data Coordinator | Includes vaulting raw media, filling `06_*` rights CSV, and dropping motion-blurred frames. |
| **Ballet SME Concept Review (One-time Gate)** | `3.0–5.0 hr` total (`~20 min` per static pose + boundary/Turkish check) | Senior Ballet SME | Executed once via `01_ballet_sme_concept_review_worksheet.md` prior to Stage 1A label freeze. |
| **Primary Human Judgment (`O22` 5-state rubric)** | `1.5–2.0 min` per `(query, image)` judgment (`~3–4` query checks per kept image on average in pooled review) | Primary Dataset Reviewer | `~6–8 min` total primary review per kept image across relevant + hard-negative queries (`ASSUMED_PLANNING_ESTIMATE`). |
| **Blind Dual Review (`20%` stratified + `100%` boundary/hard-negative)** | `~35–40%` of primary review pairs re-reviewed blindly (`~1.5–2.0 min` / pair) | Second Blind Reviewer | Higher dual-review coverage reflects deliberate hard-negative pairs in `03_*`. |
| **SME Tie-Break Adjudication** | `~10–15%` of dual-reviewed pairs require SME tie-break (`~3.0 min` / disagreement) | Senior Ballet SME | Produces `adjudication_ref` and checks IAA (`kappa >= 0.75`, `alpha >= 0.75`). |

---

## 3. Rolled-Up Effort Totals by Stage (`ASSUMED_PLANNING_ESTIMATE`)

*(All ranges combine the low and high bounds from Section 1 and Section 2.)*

### A. Stage 1A — Eval-Only Benchmark (`12–15` groups, `72–120` stills)
| Role / Workstream | Formula (`ASSUMED_PLANNING_ESTIMATE`) | Estimated Effort (Hours) |
|---|---|---|
| **Ballet SME Concept Signoff (one-time)** | `3.0–5.0 hr` | `3.0–5.0 hr` |
| **Coordinator & Legal/Rights Logging** | `(0.50 + 0.45) hr × 12–15 groups + 2.0 hr` one-time | `13.4–16.3 hr` |
| **On-Set Capture (Dancers + Photographer)** | `1.25–1.75 hr × 12–15 groups` | `15.0–26.3 hr` *(studio/photographer session time)* |
| **Primary Review (`~3.5` queries/still)** | `(72–120 stills) × 3.5 × (1.5–2.0 min) / 60` | `6.3–14.0 hr` |
| **Blind Dual Review (`~38%` of pairs) + Adjudication** | `~0.42 ×` primary review hours + SME tie-break | `2.6–6.0 hr` |
| **Total Stage 1A Human Effort (All Roles Combined)** | Sum of above | **`~40–68 person-hours`** *(split across SME, coordinator, photographer/dancer, and reviewers)* |

### B. Stage 1B / Tier 1 — Minimum 3-Split Plumbing Pilot (`44–48` groups total, `180–280` stills)
*(If Stage-1A `test` groups are frozen and reused, incremental new work is **`+29–36` groups** and **`+108–160` stills**.)*

| Scope Basis | Coordinator & Ingestion | On-Set Capture | Primary + Dual Review + Adjudication | Total Cumulative Effort (`ASSUMED_PLANNING_ESTIMATE`) |
|---|---|---|---|---|
| **Full Tier 1 (`44–48` groups, `180–280` stills)** | `44–50 hr` | `55–84 hr` | `22–47 hr` *(plus 3–5 hr one-time SME)* | **`~124–186 person-hours`** |
| **Incremental After Stage 1A (`+29–36` groups)** | `+28–34 hr` | `+36–63 hr` | `+13–27 hr` | **`~77–124 incremental person-hours`** |

### C. Conditional Tier 2 — Primary Efficacy Scale-Up (`105–145` groups total, `750–1,080` stills)
*(Triggered **only** if Stage 1A/1B pass all Go/No-Go gates.)*

| Scope Basis | Coordinator & Ingestion | On-Set Capture | Primary + Dual Review + Adjudication | Total Cumulative Effort (`ASSUMED_PLANNING_ESTIMATE`) |
|---|---|---|---|---|
| **Full Tier 2 (`105–145` groups, `750–1,080` stills)** | `102–140 hr` | `131–254 hr` | `94–182 hr` | **`~330–580 person-hours`** |
| **Incremental After Tier 1 (`+61–97` groups)** | `+58–90 hr` | `+76–170 hr` | `+72–135 hr` | **`~206–395 incremental person-hours`** |

---

## 4. Practical Bottleneck & Cost-Control Levers

1. **Batch Sessions by Studio, Never Share `session_id` Across Splits:** Scheduling 3–4 independent adult dancers back-to-back in one rented studio afternoon keeps studio travel low while keeping each dancer as a genuinely independent `performer_group_id` / `session_id` (provided backgrounds/lighting or outfits also vary, and any shared studio background risk is tracked!). Better yet, split shoots across **2–3 different partner studios** so `test` groups do not share the same wall/floor as `train`.
2. **Stage-1A Stop-Early Savings:** Running Stage 1A (`~40–68 person-hours`) **before** Stage 1B/Tier 2 prevents spending `330–580 hours` if frozen `B1` + `R0` already achieves high `P@5` or if dual-reviewer IAA reveals an ambiguous concept definition.
3. **Zero Unbudgeted Cloud Spend:** Because `07_pilot_dataset_manifest_template.json` supports `cloud_transfer_cleared = false` (local-only `LOCAL_MPS`), Stage 1A and Stage 1B do not require paid cloud GPU compute or off-host media hosting.
