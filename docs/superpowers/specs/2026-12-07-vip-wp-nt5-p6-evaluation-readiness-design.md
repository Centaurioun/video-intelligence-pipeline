# VIP-07 WP-NT5-P6 — Evaluation Architecture and Readiness Design

**Task:** `VIP07-WP-NT5-P6-EVALUATION-ARCHITECTURE-AND-EXECUTABLE-PLAN-073`  
**Governing Ruling:** Principal Architect Ruling 073 (`NT5-P6_DESIGN_AND_IMPLEMENTATION_PLANNING_ONLY`)  
**Engineering Branch:** `antigravity/vip07-shared-product-retrieval-recovery-20261206`  
**Base Commit:** `d8b0d238e23332f2c5526270bab858dc168d9c94` (tree `8932b742fd95115449db73be32227a774fd9d95d`)  
**Pinned Workbench Research Snapshot:** `dataset_workbench_research` @ `ddc591f7e2179c1b5b81607f2c4796833615b686`  
**Scope:** Documentation and implementation planning only (`0` production source changes, `0` test source changes, `0` model loads, `0` real dataset registration/media access).

---

## 1. P6-D01 — Workbench Reuse Architecture & Fine-Tuning vs Retrieval-Eval Distinction

### 1.1 Fine-Tuning Splits vs Query/Gallery Retrieval Evaluation
The pinned `dataset_workbench_research` package (`experiments/dataset_workbench/`) was built for **EG2 fine-tuning dataset curation** (`TripletRecord` / MNRL batch packing in `curation.py` and `export_eg2.py`). Query/gallery retrieval evaluation has structurally different requirements:
1. **Asymmetric Role Assignment:** Fine-tuning assigns each sample to `train` / `val` / `test` for gradient updates. Retrieval evaluation assigns **query items** and **gallery items** (which may span `POINT` and `VIDEO_WINDOW` units) and evaluates ranked retrieval lists against graded relevance judgments.
2. **Leakage Surface:** Fine-tuning prevents `group_id` / `performer_group_id` / `dup_cluster_id` overlap across `train`/`val`/`test`. Retrieval evaluation must **additionally** prevent trivial identity/near-duplicate leakage between a query and its target gallery items unless explicitly testing `Duplicate sanity check`, while **intentionally** constructing `Performer-confound` and `Background-confound` challenge partitions.
3. **Judgment Provenance:** Fine-tuning consumes `ConsensusReport` silver labels for triplet mining. Retrieval evaluation must separate **Track E** (exploratory AI-assisted judgments) from **Track C** (pending human gold judgments) and preserve `UNKNOWN` / `NOT_OBSERVED` states without collapsing them into `IRRELEVANT`.

### 1.2 Architecture Alternatives for Reusing `dataset_workbench`
| Alternative | Description | Pros | Cons | Decision |
| :--- | :--- | :--- | :--- | :--- |
| **A — Direct Import** | Import `experiments/dataset_workbench/*` directly into `src/vip_fvs/` retrieval-eval runtime. | Zero adapter code. | Couples `src/vip_fvs/` to `experiments/`, `sqlite3` workbench schemas, `eg2_research.contracts.TripletRecord`, and fine-tuning split semantics. | **Rejected** |
| **B — Thin Adaptation into Retrieval-Eval Contracts** | Define clean, immutable retrieval-eval contracts in `src/vip_fvs/eval_contracts.py` and adapt/port only pure-function primitives (e.g., `relation_components`, `hamming_distance_hex`, rights/lineage/consensus schemas) via a thin adapter layer. | Preserves `src/vip_fvs/` package boundaries, decouples from `experiments/` & `sqlite3`, enforces retrieval-specific invariants (`Track E` vs `Track C`, `UNKNOWN` rank preservation). | Requires explicit adapter/porting tests. | **Selected** |
| **C — Independent Subsystem** | Reimplement all hashing, connected-component lineage, and consensus math from scratch. | Complete independence. | Duplicates tested `gate0.split.relation_components` and `dedup.hamming_distance_hex` logic; risks drift. | **Rejected** |

### 1.3 Pinned Workbench Crosswalk (`ddc591f7e2179c1b5b81607f2c4796833615b686`)
| Workbench Module | Key Symbols Inspected | Retrieval-Eval Disposition |
| :--- | :--- | :--- |
| `schema.py` | `assets` (`asset_id`, `original_sha256`, `source_id`, `source_revision_sha256`, `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id`, `dup_cluster_id`, `dhash_hex`, `phash_hex`, `ahash_hex`), `asset_rights` (`catalogue_eligible`, `eval_eligible`, `third_party_ai_processing_eligible`, `training_eligible`, `minors_excluded`, `pii_redacted`, `license_or_grant_ref`) | **Adapt schema fields** into frozen dataclass `EvalAssetRecord` and `EvalRightsRecord`; enforce `eval_eligible=True` and `minors_excluded=True` at admission. |
| `splitting.py` | `SplitAssignment`, `validate_group_disjoint_splits`, `gate0.split.relation_components` | **Reuse `relation_components` pattern** for connected-component lineage across `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id`, `dup_cluster_id` to build the 5 retrieval partitions. |
| `dedup.py` | `ImageFingerprints`, `compute_image_fingerprints`, `hamming_distance_hex`, `cluster_duplicates` | **Reuse `hamming_distance_hex`** (and `ImageFingerprints` contract) for `Duplicate sanity check` partition and near-duplicate leakage guards. |
| `consensus.py` | `ConsensusConfig`, `CellConsensus`, `ConsensusReport`, `compute_panel_consensus` | **Adapt** `ConsensusReport` / `CellConsensus` outputs as **Track E** exploratory judgment inputs only; never promote to Track C human gold. |
| `review_ingest.py` | `ReviewValidationError`, `ReviewImportResult`, `import_review_response` | **Not reused in P6** (AI review ingestion remains in workbench; retrieval eval consumes validated judgment manifests). |
| `curation.py` | `CuratedTripletPlan`, `generate_mnrl_candidates` | **Not reused** (MNRL fine-tuning triplet packing; out of scope for retrieval evaluation). |
| `export_eg2.py` | `ExportPreview`, `export_silver_bundle` | **Not reused** (fine-tuning bundle exporter; retrieval eval defines its own manifest schema). |

### 1.4 Canonical Source Crosswalk (`9302ba0048d630370e1ceaf6b6865c4e76375205`)
| Canonical Source | Key Symbols | P6 Reuse / Adaptation Decision |
| :--- | :--- | :--- |
| `src/vip_fvs/visual_rag_contracts.py` | `RationalTimebase`, `PointCandidateIdentity`, `VideoWindowCandidateIdentity` | **Direct reuse** in `eval_contracts.py`; no competing temporal/candidate identity types. |
| `src/gate0/identity.py` | `opaque_id`, `digest_json`, `validate_digest`, `validate_opaque_id` | **Direct reuse** for deterministic `movement_instance_id` and manifest digest generation. |
| `src/gate0/canonical_json.py` | `canonical_bytes`, `canonical_text` | **Direct reuse** for versioned canonical identity serialization. |
| `src/gate0/split.py` | `relation_components` | **Preserve for P6-T2** connected-component leakage graph; do not reimplement union-find. |
| `src/gate0/evaluation.py` & `src/gate1/evaluation.py` | Judgment provenance & temporal evaluation conventions | **Reference conventions**; P6-T3 implements `UNKNOWN`-preserving retrieval metrics. |
| `experiments/retrieval_quality/metrics.py` | `evaluate()` | **Not directly interchangeable**: requires all ranked candidates to be judged; P6-T3 preserves `UNKNOWN` ranks. |

---

## 2. P6-D02 — Representation-Independent Movement-Instance Unit & Candidate Mapping (Amended per F74-01)

`MovementInstanceUnit` is an **immutable, representation-independent** annotated movement interval. It is **not** a `POINT` or `VIDEO_WINDOW` retrieval candidate, and `POINT` candidates **never** fabricate `end_pts = start_pts + 1`.
- `movement_instance_id`: deterministic `opaque_id("mov", ...)` derived from versioned canonical JSON (`identity_schema_version = "vip.eval.movement_instance.v1"`) over `(source_id, source_sha256, source_revision_id, occurrence_id, selected_stream_index, timebase.num, timebase.den, start_pts, end_pts_exclusive, coordinate_domain)`.
- `annotation_manifest_version` & `annotation_manifest_digest`: provenance of the annotation manifest, kept distinct from the stable `movement_instance_id`.
- **Deterministic Mapping Boundary (`map_candidate_to_movement_instances`):**
  - Requires explicit `VerifiedSourceOccurrenceBinding(source_id, source_sha256, source_revision_id, occurrence_id)` (never inferred from `VideoWindowCandidateIdentity.revision_id` or `generation_id`).
  - `POINT` (`PointCandidateIdentity`): `start_pts <= source_sample_pts < end_pts_exclusive` (half-open, no fabricated duration).
  - `VIDEO_WINDOW` (`VideoWindowCandidateIdentity`): exact `Fraction` overlap and IoU `>= frozen_iou_threshold`.
  - Outcomes: `UNIQUE_MAPPED`, `UNMAPPED`, `AMBIGUOUS`, `INVALID_OR_INCOMPATIBLE` (never silently picks among multiple overlapping instances; never coerces `UNMAPPED`/`AMBIGUOUS` to `IRRELEVANT`).

---

## 3. P6-D03 — Five Evaluation Partitions & Leakage Lineage

Using `relation_components` over `(group_id, performer_group_id, session_id, derived_from_asset_id, dup_cluster_id)`:
1. **`Primary group-disjoint`**: Query and gallery share **no** connected component across `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id`, or `dup_cluster_id`.
2. **`Performer-confound`**: Query and gallery share `performer_group_id` (same performer, different movement/session/background) to test whether retrieval overfits to performer identity.
3. **`Background-confound`**: Query and gallery share `session_id` or `group_id` (same background/setting, different movement) to test background shortcutting.
4. **`Temporal`**: Query and gallery come from different temporal windows/sessions of the same `source_id` (testing temporal generalization).
5. **`Duplicate sanity check`**: Query and gallery are known near-duplicates (`dup_cluster_id` match or `hamming_distance_hex <= threshold`) to verify that the index/retriever ranks near-identical media at `Rank 1`.

**Unknown-Group Handling (Fail-Closed):** Any asset with missing/null `group_id` or `performer_group_id` is quarantined into `UNKNOWN_GROUP` and **excluded** from `Primary group-disjoint` (never silently merged).

---

## 4. P6-D04 — Two-Track Judgment Governance & Relevance Taxonomy

- **Track E (Exploratory AI-Assisted):** Judgments derived from `dataset_workbench` AI panel consensus (`ConsensusReport`). Explicitly tagged `track="TRACK_E_EXPLORATORY"`. Cannot be used for final Gate promotion.
- **Track C (Human Gold — Pending):** Judgments verified by human annotators. Explicitly tagged `track="TRACK_C_HUMAN_GOLD"`. Required for authoritative benchmark claims.

**Relevance Taxonomy:**
- `STRICT` (grade `2`): Exact/unambiguous movement match.
- `BROAD_ONLY` (grade `1`): Related/partial movement match (counts toward broad metrics, not strict).
- `IRRELEVANT` (grade `0`): Explicitly judged non-matching.
- `UNKNOWN` (`None` / unjudged): Item was retrieved but has no judgment in the active track.

**`NOT_OBSERVED` Rule:** `NOT_OBSERVED` is an **observation status** (e.g., track not yet collected, or metric undefined because `denominator == 0`), **never** a relevance label and **never** coerced to `IRRELEVANT` (`0`).

---

## 5. P6-D05 — Exact Metric Formulas, Denominators, Undefined Cases & Toy Examples

For a query $q$ with ranked retrieval list $R_q = [d_1, d_2, \dots, d_m]$ (preserving original ranks even when `UNKNOWN` items appear):
- Let $G_q^{\text{strict}}$ and $G_q^{\text{broad}}$ be the sets of known `STRICT` and `STRICT ∪ BROAD_ONLY` items for $q$ in the gallery.
- **Original-Rank Preservation with `UNKNOWN`:** `UNKNOWN` items remain at their retrieved rank $r \in \{1, \dots, k\}$; they are **not** filtered out before computing `@k` ranks (filtering would artificially inflate ranks of lower items).

### 5.1 Formulas & Undefined Cases
1. **Precision@k (Strict / Broad):**
   $$\text{P@}k = \frac{|\{d_r \in R_q[:k] : d_r \in \text{Rel}\}|}{k}$$
   Undefined (`NOT_OBSERVED`) if $k \le 0$ or $|R_q| = 0$.
2. **Pooled Recall@k:**
   $$\text{PooledRecall@}k = \frac{|\{d_r \in R_q[:k] : d_r \in \text{Rel}\}|}{|\text{Rel}_{\text{pooled}}|}$$
   where $\text{Rel}_{\text{pooled}}$ is the set of judged relevant items in the pooled judgment set. Undefined (`NOT_OBSERVED`) if $|\text{Rel}_{\text{pooled}}| = 0$.
   *(Distinguished from **Exhaustive Recall@k**, which requires complete gallery judgments; Exhaustive Recall is `NOT_OBSERVED` whenever `judgment_coverage < 1.0`.)*
3. **MRR (Strict / Broad):**
   $$\text{MRR} = \frac{1}{r_{\text{first}}}$$
   where $r_{\text{first}}$ is the 1-based rank of the first relevant item in $R_q$, or `0.0` if none retrieved. Undefined if $|\text{Rel}_{\text{pooled}}| = 0$.
4. **Graded nDCG@10:**
   $$\text{DCG@10} = \sum_{r=1}^{\min(10, |R_q|)} \frac{2^{\text{rel}(d_r)} - 1}{\log_2(r + 1)}, \quad \text{nDCG@10} = \frac{\text{DCG@10}}{\text{IDCG@10}}$$
   with $\text{rel}(\text{STRICT})=2$, $\text{rel}(\text{BROAD\_ONLY})=1$, $\text{rel}(\text{IRRELEVANT})=0$, $\text{rel}(\text{UNKNOWN})=0$. Undefined if $\text{IDCG@10} = 0$.
5. **Coverage Diagnostics:**
   - `judgment_coverage@k` $= \frac{|\{d_r \in R_q[:k] : \text{label}(d_r) \neq \text{UNKNOWN}\}|}{\min(k, |R_q|)}$
   - `unknown_label_coverage@k` $= 1 - \text{judgment\_coverage@}k$
6. **Breakdowns & Uncertainty:** Per-movement-class, per-challenge-partition, paired per-query deltas ($\Delta = M_A(q) - M_B(q)$), and group-aware bootstrap confidence intervals (resampling by `group_id` / `performer_group_id` connected component, never i.i.d. over correlated clips).

### 5.2 Numerical Toy Example
Suppose $k=5$, $R_q = [d_1:\text{STRICT}, d_2:\text{UNKNOWN}, d_3:\text{BROAD\_ONLY}, d_4:\text{IRRELEVANT}, d_5:\text{STRICT}]$, and $|\text{Rel}_{\text{pooled}}^{\text{strict}}| = 3$, $|\text{Rel}_{\text{pooled}}^{\text{broad}}| = 4$:
- `P@5 (Strict)` $= 2 / 5 = 0.40$; `P@5 (Broad)` $= 3 / 5 = 0.60$.
- `PooledRecall@5 (Strict)` $= 2 / 3 \approx 0.6667$; `PooledRecall@5 (Broad)` $= 3 / 4 = 0.75$.
- `MRR (Strict)` $= 1 / 1 = 1.0$; `MRR (Broad)` $= 1 / 1 = 1.0$.
- `judgment_coverage@5` $= 4 / 5 = 0.80$; `unknown_label_coverage@5` $= 1 / 5 = 0.20$.
- `DCG@5` $= \frac{2^2-1}{\log_2 2} + \frac{0}{\log_2 3} + \frac{2^1-1}{\log_2 4} + \frac{0}{\log_2 5} + \frac{2^2-1}{\log_2 6} = 3.0 + 0 + 0.5 + 0 + \frac{3}{2.58496} \approx 4.6606$.

---

## 6. P6-D06 — Pure-Dense Baseline Order & Diagnostic Failure Interpretation

Evaluation executes pure-dense baselines in fixed order before any hybrid/reranked variants:
1. `Text -> POINT`
2. `Text -> VIDEO_WINDOW`
3. `Image -> POINT`
4. `Video -> VIDEO_WINDOW`

**Diagnostic Failure Interpretation:**
- High `Duplicate sanity check` + low `Primary group-disjoint` $\rightarrow$ embedding space is intact, but model overfits to visual/performer/background cues.
- High `Performer-confound` error rate $\rightarrow$ performer identity dominates movement semantics.
- Low `judgment_coverage@10` $\rightarrow$ evaluation pool is under-judged; report `NOT_OBSERVED` for exhaustive recall rather than penalizing the retriever.

---

## 7. P6-D07 — Model-Free Synthetic Fixture Readiness Plan

All P6 contracts, partition builders, metric calculators, and baseline runners must be **100% verifiable model-free** using deterministic synthetic fixtures (`tests/fixtures/eval_p6_synthetic.py` or inline test builders):
- Synthetic `EvalAssetRecord` + `EvalRightsRecord` graphs covering all 5 partitions + `UNKNOWN_GROUP` quarantine.
- Synthetic `MovementInstanceUnit` items for both `POINT` and `VIDEO_WINDOW` with exact rational timebases.
- Synthetic `Track E` and `Track C` judgment manifests including `STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN`, and `NOT_OBSERVED` edge cases.
- Zero model weights, zero GPU/MPS/CUDA, zero real archive media.

---

## 8. Deferred P1 Architectural Review Appendix (`F73-01..F73-03`)

Per Ruling 073, `NT5-P1` is **held** at `d8b0d238e23332f2c5526270bab858dc168d9c94` and must **not** be modified in Task 073. The following three architectural findings are recorded for future P1 resolution:
- **`F73-01` (Runtime Capability Authority):** `ActivatedReferenceQuery` / `TrustedReferenceConsumptionContext` must bind capability activation to server-side runtime/index state rather than caller-supplied envelopes alone.
- **`F73-02` (Reference Media Admission Boundary):** `reference_admission.py` must enforce strict immutable digest/rights/media-type provenance before any downstream encoder touches reference bytes.
- **`F73-03` (Cross-Modality Contract Coupling):** `query_modality.py` and `reference_admission.py` share validation responsibilities that should be cleanly separated before P2–P5 encoder integration.

**Comparison of Future P1 Resolution Approaches (Not Selected or Implemented Here):**
1. *Approach 1 — Capability-Token Injection:* Issue signed/opaque runtime capability tokens from the index/runtime layer; `ReferenceCapabilityGate` verifies token + envelope.
2. *Approach 2 — Two-Phase Admission Pipeline:* Split `query_modality.py` (pure syntactic envelope) from `reference_admission.py` (runtime capability + rights + digest verification) with no shared mutable state.
3. *Approach 3 — Unified Policy-Decision Envelope:* Route all query modalities through a single `PolicyDecision` gate returning `ADMITTED` / `DENIED` / `DEGRADED`.

### Historical Ruling Reconciliation (F74-06)
*Appended per Ruling 074 without altering the historical text above:*
The authoritative meanings of `F73-01..F73-03` from Ruling 073 are:
- **`F73-01`:** Admission authenticity and consumption integration.
- **`F73-02`:** Canonical runtime identity reconciliation.
- **`F73-03`:** Missing execution evidence for 42 required runtime tests.


---

## 9. Ruling 075 Binding Reconciliation (`F75-04`)

### 9.1 Future T2 Partition & Leakage Conditions (Binding)
- Connected components must include all lineage axes: `source_id`, `source_revision_id`, `occurrence_id`, `event_id`, `session_id`, `performer_group_id`, `group_id`, `derived_from_asset_id`, `dup_cluster_id`, and `exact_dup_sha256`.
- Ineligible intermediate nodes (`eval_eligible=False`) must remain in the lineage graph so transitive bridges are never broken.
- Unresolved required grouping identities (`group_id=None`, `performer_group_id=None`, `session_id=None`, or `event_id=None`) quarantine assets from `Primary group-disjoint` into `UNKNOWN_GROUP`.
- Explicit challenge exceptions (`Performer-confound`, `Background-confound`, `Temporal`, `Duplicate sanity check`) never enter primary generalization metrics.
- `Background-confound` requires verified background/setting labels; `session_id` or `group_id` alone is insufficient.
- Near-duplicate threshold policy is versioned and diagnostic, not ground truth.

### 9.2 Future T3 Metric & Uncertainty Conditions (Binding)
- Preserve original submitted ranks; award positive credit to each `MovementInstanceUnit` only at its **first** eligible retrieved rank (subsequent duplicates receive `0` credit without compressing ranks).
- Separate `Pooled Recall` (over frozen pooled judgments) from `Exhaustive Recall` (eligible only when complete gallery universe and complete judgments are established).
- Label `Pooled nDCG` explicitly; never present it as exhaustive nDCG or a conservative bound.
- Distinguish `RR` (per-query) from `MRR` (aggregate over declared eligible query population); separate `known-positive`, `confirmed-no-positive`, and `insufficient-judgment` populations; separate successful empty retrieval from failed/unexecuted retrieval; use fixed `K` denominator for `P@K`; freeze tie-breaking, cutoff, deduplication, and undefined-case policies.
- Resample paired connected components for uncertainty analysis; report `insufficient independent groups` rather than manufacturing CIs.

**Additional T3 Toy Examples:**
1. *Duplicate credit:* $R_q = [m_1(\text{STRICT}), m_1(\text{STRICT}), m_2(\text{STRICT})]$ -> credit at ranks `1` and `3` only (`P@3 = 2/3`).
2. *Leading `UNKNOWN`:* $R_q = [u_1(\text{UNKNOWN}), m_1(\text{STRICT})]$ -> `RR = 1/2 = 0.5` (rank `1` not compressed).
3. *Incomplete gallery:* `10/10` top-10 judged (`top-10 coverage = 1.0`), `10/1000` gallery judged -> `ExhaustiveRecall = NOT_OBSERVED`, `PooledRecall` reported.
4. *Empty retrieval:* `R_q = []` with `status=SUCCESS` -> `P@5 = 0.0` (if `known_positives > 0`); `status=FAILED` -> `NOT_OBSERVED`.
5. *Zero known positives:* `|Rel_pooled| = 0` -> `PooledRecall = NOT_OBSERVED`, `MRR = NOT_OBSERVED`.

### 9.3 Original Ruling 073 Deferred P1 Alternatives (Restored)
1. Single server-owned preparation-to-consumption operation.
2. Typed immutable admission receipt consumed through a validated runtime boundary.
3. Combined startup-bound reference service composing existing contracts.
*(No P1 architecture is selected or implemented in Task 075.)*


### 9.4 Deferred T1 Mapping Integration Findings (Ruling 076)
- **`F76-01` (Annotation provenance commitment):** `MovementAnnotationManifest.manifest_digest` does not currently commit each unit's `annotation_manifest_digest`. Before T4 mapping integration, define the provenance relationship between annotation payload digest and enclosing manifest commitment without circular hashing.
- **`F76-02` (Coordinate origin compatibility):** `VerifiedSourceOccurrenceBinding` does not yet establish common coordinate origin for cross-timebase comparison within the same `coordinate_domain`. Closed before T4 mapping integration.
*(Both findings are independent of P6-T2 partition & leakage governance.)*


### 9.5 Deferred T2 Integration Reservations (Ruling 078)
- **`F78-01` (Manifest consumer verification):** `verify_partition_manifest_commitment()` currently compares stored digest fields rather than recomputing the digest of actual manifest content. Must be closed before T4.
- **`F78-02` (Challenge isolation & evidence projection):** Primary role construction does not explicitly reconcile challenge-only assignments, and `PartitionManifest` does not project direct relation type, diagnostic distance, setting provenance, or exception reasons. Must be closed before T4.
- **`F78-03` (Fingerprint syntax):** `int(fp, 16)` is not a strict hexadecimal-character validator; must reject signs, separators, and prefixes before T4.
- **`F78-04` (Evidence completeness):** Task 077's 158 published passing results are retained as Controller evidence, with missing Six-Cycle record and line-level references documented as evidence limitations.


---

## P6 Integration Hold & Remaining Findings (Ruling 081, `F81-01..F81-06`)
- **Status:** P6-T1/T2/T3 core implementations preserved; P6 final integration qualification **HELD**; P6-T4 **NOT ACTIVATED**.
- **`F81-01`:** Coordinate-origin fields are defaulted and not committed in `MovementAnnotationManifest.manifest_digest`; `F76-02` remains `OPEN`.
- **`F81-02`:** Positive integration test uses self-derived expected commitments rather than independent fixture authority.
- **`F81-03`:** Integration test constructs metric gallery manually rather than deriving/reconciling against admitted partition membership.
- **`F81-04`:** Returned rank count is not reconciled with `declared_ranking_depth` and `SUCCESS_EXHAUSTED` vs `SUCCESS`.
- **`F81-05`:** `PartitionManifest` does not project direct duplicate relation type, distance, threshold, setting provenance, or exception reasons.
- **`F81-06`:** `AggregateMetricsReport` and paired uncertainty contracts remain incomplete.
