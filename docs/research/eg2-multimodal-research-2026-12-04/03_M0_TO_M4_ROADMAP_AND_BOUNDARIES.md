# M0–M4 Dependency-Aware Roadmap, Integration Boundaries & Deferred Alternatives

**Date:** 2026-12-04  
**Anchors:** VIP `main@92788977033515770c58444592dbcc65fde31ae6` | Spike `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` & `origin/main@78a34995af8521955924200ae314b7d474107b02` | Cookbook `39627b14abf983c1493770e7ac93e6dec83e6731`

---

## 1. Dependency-Aware M0–M4 Roadmap & DAG

```text
[M0: Discovery, Critique, O01-O28, Roadmap]  (THIS MILESTONE - Offline Docs Only)
   |
   +--> [M1: Working Experiment Foundation & FT0 Dry-Run Package] (Offline Python stdlib+numpy)
   |       |  (O01 provenance/spaces, O02 FR/EN/TR aliases, O04 FTS5+RRF, R0 contract, eval_harness, ft0_package)
   |       v
   +--> [M2: Non-Interfering Synthetic Prep & Authorized Pilot Readiness]
           |  (M2 deterministic multi-video synthetic suite + Owner R3.1 doc reconciliation + O22 human rubric prep)
           |
           +------------------------------+------------------------------+
           | (Lane A: Product Research)                                  | (Lane B: Fine-Tuning Research)
           v  [Requires local media/model authority]                     v  [Requires consolidated FT0 Owner auth]
        [M3-A: Bounded Real Retrieval Ablations]                      [M3-B: Authorized FT0 -> FT1 -> FT2]
           |  O03 Simple Visual RAG, O05/O06 ref search,                 |  O08 FT0 GPU BF16 smoke -> FT1 image triplets
           |  O09 mixed query, O10 multi-scale, O11 MediaPipe ROI,       |  -> FT2 video collator; isolated space_id only;
           |  O14 temporal follow-up, O16 audio, O18 MRL, O19 R0         |  negative/inconclusive results preserved
           +------------------------------+------------------------------+
                                          |
                                          v  [Only validated integration candidates]
        [M4: Integration Candidate Handoff (Shared VIP Core / Independent MCP / Agents / Desktop UX)]
              O07 bounded Agentic RAG, O13 selected visual review, O15 guarded text sidecars,
              O17 exploratory clustering, O21 cached previews, O26 policy/egress audit
```

### Milestone Entry, Execution & Exit Gates

| Milestone | Scope & Active Opportunities | Execution Mode / Authority | Exit Criteria |
|---|---|---|---|
| **M0** *(Active)* | Reconciliation, Reuse Audit, Workstreams A–F Critique, `O01`–`O28` Register (MD + JSON), M0–M4 Roadmap, Handoff Ledger | Offline docs-only inside isolated worktree | All 6 M0 docs reconciled with exact SHAs; `opportunities_o01_o28.json` valid & 1:1 with MD; `R3.1` missing docs formally requested; Critic/Challenger/Auditor pass. |
| **M1** *(Current Exec Scope)* | `experiments/eg2_research/{provenance,contracts,mediapipe_boundary,baselines,eval_harness,ft0_package,cli}.py` (`O01`, `O02`, `O04`, `R0`/`FT0` dry-run) | Offline `Python 3.11/3.14 stdlib + numpy`, zero installs, zero real models/media | `unittest` suite passes offline; `ft0-dry-run` emits blocked receipt + Owner auth packet; zero `src/*` or `vip_fvs/*` duplication/mutation. |
| **M2-Prep & M2** | `experiments/eg2_research/synthetic_fixtures.py` (deterministic multi-video CFR/VFR suite) + `O12` processor receipt prep + `O22` human-judgment intake prep + Owner `R3.1` doc reconciliation | M2-prep: offline synthetic only. Real pilot prep: requires Owner `R3.1` docs + human rubric freeze | Two independent `verify-m2-fixtures` runs produce bit-identical digests; `R3.1` SHA-256 digests reconciled before any M3/FT0 unlock. |
| **M3** *(Planned — Not Activated)* | **Lane A:** `B0` vs `B1` vs `R0` vs `O05`/`O06`/`O09`/`O10`/`O11`/`O14`/`O16`/`O18` on held-out human labels.<br>**Lane B (`O08`):** `FT0` Colab BF16 GPU smoke -> `FT1` image triplets -> `FT2` video collator smoke/pilot | **BLOCKED pending explicit Owner authorization:** local model/media grant (Lane A) and consolidated `FT0` data/rights/compute/egress grant (Lane B) | Group-disjoint holdout `P@5(strict)`, `nDCG@10`, `MRR`, group-bootstrap CI, and modality-regression reports logged with negative results preserved. |
| **M4** *(Planned — Not Activated)* | Candidate handoff specs for VIP shared core, independent MCP (`O07`), client visual review (`O13`), guarded sidecars (`O15`), clustering (`O17`), preview cache (`O21`), policy audit (`O26`) | **BLOCKED pending M3 evidence + Owner integration/VIP-07 convergence approval** | Candidate handoff packages accepted by canonical VIP maintainer review without auto-merging or breaking local offline fallback. |

---

## 2. Mandatory Integration Boundaries

### 2.1 MediaPipe Geometric / Pose Evidence Boundary (`Workstream D` / `O11`)
Implemented as pure contracts in `experiments/eg2_research/mediapipe_boundary.py` (zero `mediapipe` import at module level):
1. **Auxiliary Evidence Only:** MediaPipe Pose Landmarker outputs (`PoseObservation`) attach to frames via `full_frame_sample_id` and integer `frame_pts` (`source_revision_sha256` bound). They are geometric aids, never ballet classification ground truth.
2. **No Absence Claims from Zero Detections:** Because dark/distant theatrical stage clips yielded `0/60` detections in the spike diagnostic (`wp4-capability.md`), `PoseObservation` strictly enforces `absence_claim_permitted = False` (`__post_init__` fails closed if `True`).
3. **No Implicit Multi-Frame Identity:** Raw single-frame Pose Landmarker outputs must retain `performer_identity_established = False` unless a separately validated multi-person tracker proves cross-frame identity.
4. **Reversible ROI Transforms & Full-Frame Retention:** Every `CropTransform` requires `full_frame_sample_id`, `source_width`, `source_height`, `source_frame_pts`, `timebase_num/den`, strict `[0.0, 1.0]` normalized coordinates (`xmin < xmax`, `ymin < ymax`), and `padding_ratio >= 0.0`. Full-frame context is never replaced by a crop, and M3 ROI ablations (`O11`) must freeze blinded rectangles on identical PTS before scoring.

### 2.2 AI Agent & Independent MCP Boundary (`Workstream F` / `O03`, `O07`, `O13`, `O26`)
1. **Read-Only Discovery & Opaque IDs:** The independent MCP surface exposes only read-only discovery capabilities (`search_text`, `search_reference_image`, `search_reference_video`, `search_multi_query`, `get_candidate_evidence`, `get_preview`, `get_pose_evidence`, `get_index_status`). It never exposes raw local filesystem paths, arbitrary SQL, shell execution, source edits, or media export.
2. **Bounded Tool Budgets (Design Controls):** Default bounded loop limits: `<= 4` query variants per intent, `<= 20` candidates per arm, `<= 12` unique candidate preview inspections, `<= 2` search-refine rounds, terminating immediately when budget is exhausted or no material new candidates appear.
3. **Local MCP != Local AI Inference:** Remote AI client reasoning transmits tool outputs off-host. All preview images and derived text (`O13`, `O15`) cross an explicit `gate0.egress`-style policy/disclosure gate before leaving localhost.
4. **Prompt-Injection Defense:** OCR strings, AI captions, and source metadata are untrusted data payloads, strictly delimited and length-capped; data payloads can never trigger tool calls or escalate permissions.
5. **Mandatory Local Offline Fallback:** Direct local semantic + FTS5/RRF search (`B0`/`B1`) and visual archive browsing must remain 100% operational without any connected AI client, API key, or network connection.

### 2.3 Shared VIP Core & VIP-07 Candidate Handoff Boundary
1. **Zero Duplication of `src/vip_fvs/*`:** Research modules under `experiments/eg2_research/` must reuse `persistent_local_index.model_space`, `persistent_local_index.search.pts_instant`, `retrieval_quality.{metrics,review_input}`, `gate0.{split,temporal,labels}`, and `gate1.{canonical_json,contracts.types}` rather than re-implementing storage, preview caching (`O21`), temporal handles (`O14`), or CLI/UI layers.
2. **Zero Coupling to Unpublished `codex/vip07-*` Branches:** M0–M2-prep depend solely on VIP `main@92788977033515770c58444592dbcc65fde31ae6`.
3. **Candidate-Only Promotion:** Successful M3 research components (e.g., `B1` alias + FTS5/RRF, `O05`/`O06` reference adapters, or an isolated `FT1` checkpoint) are delivered at M4 as documented **integration candidates** for maintainer review against canonical VIP / VIP-07 — never auto-merged or silently promoted into `space_id` defaults.

---

## 3. Deferred Alternatives & Quantitative Reconsideration Triggers

| Alternative (`Opportunity`) | Current Disposition | Reason Deferred / Excluded | Concrete Reconsideration Trigger |
|---|---|---|---|
| **Gemma 4 generative SFT/QLoRA (`O24`)** | `DEFER` (Rejected per `2026-12-01` Owner spec) | Existing Codex/Claude clients perform reasoning without hosting/fine-tuning a separate generative VLM. | Reconsider **only** if an evidenced capability/offline-reasoning failure in supported AI clients cannot be solved by bounded retrieval + MCP and Owner approves a new ADR. |
| **Qdrant / Chroma / ANN Vector Services (`O27`)** | `DEFER` | VIP `exact_top_k_indexed` already measured `47.69 ms` median / `48.52 ms` p95 at `320k` rows (`Attempt 4`), preserving exact deterministic total-order ties. | Reconsider **only** if measured `exact_top_k_indexed` p95 latency exceeds `250 ms` or RSS exceeds host budget on an actual `>= 1.0M–1.872M`-row workload after `O18` MRL shortlisting, AND candidate ANN maintains `>= 98%` recall@100 against the exact 768-D oracle. |
| **Google ADK / LangChain / Opik / HDP (`O07`, `O26`)** | `DEFER` / `DELIBERATELY_EXCLUDED` | Cookbook demo frameworks duplicate VIP's policy/egress contracts and introduce cloud/telemetry lock-in. | Reconsider **only** if VIP's native MCP tool-call + `EgressGuard` boundary exhibits a documented protocol failure unresolvable in Python stdlib. |
| **LiteRT Edge Runtime (`O20`)** | `DEFER` | `EmbeddingGemma2_LiteRT_RAG.ipynb` lacks verified video/audio encoder parity and fine-tuned checkpoint conversion against HF SentenceTransformers/MPS. | Reconsider **only** if measured HF MPS cold-load (`> 10 s`) or peak RSS (`> 16 GB` / MPS recommended limit) blocks local desktop UX AND LiteRT passes `>= 0.999` cosine parity across text/image/video. |
| **TPU / Torch-XLA / JAX Training (`O25`)** | `DEFER` | Cookbook TPU notebooks target generative Gemma 2 / older dependencies; EG2 `SentenceTransformerTrainer` TPU compatibility is `NOT_OBSERVED`. | Reconsider **only** after `FT0` passes on L4/A100 BF16 GPU, GPU compute proves insufficient for `FT1`/`FT2`, and a tiny Torch/XLA smoke passes finite-gradient + MPS-checkpoint-portability checks. |
| **Text-only Contrastive Adaptation (`O23`)** | `DEFER` | `B1` French/EN/TR aliases + FTS5/RRF (`O02`/`O04`) address vocabulary gaps without risking cross-modal space drift. | Reconsider **only** if `B1` fails to close terminology misses on held-out FR/TR/EN queries AND `FT1` multimodal adaptation is blocked or underperforms. |
| **Full-Archive Re-Indexing (`O10`)** | `DEFER` | `400 h` across `CONTEXT`+`ACTION`+`FINE` yields `~1.872M` windows (`~5.36 GiB` raw FP32 vectors); blind re-indexing wastes compute before proving useful retrieval gains. | Reconsider **only** after M3 held-out human-labeled ablations show `>= +0.10` `P@5` (or Owner-approved threshold) over baseline `CONTEXT` with acceptable storage/latency cost. |
| **Domain-Specific Data Expansion (`O28`)** | `DEFER` | Requires verified asset-specific licensing, minors exclusion, and proven `FT1`/`FT2` transfer value. | Reconsider **only** after `FT1`/`FT2` pilot demonstrates positive held-out transfer and all candidate sources pass `RightsRecord` (`rights_cleared`, `training_cleared`, `minors_excluded`). |
| **Gate-3 Automated Editing, Reels & Render/Export** | `DEFER` (Parked per `2026-12-01` Owner spec) | Active product finish line is discovery, not automated cutting/NLE/Reels export. | Reconsider **only** upon explicit new Owner scope directive restoring editing/export to active scope. |
