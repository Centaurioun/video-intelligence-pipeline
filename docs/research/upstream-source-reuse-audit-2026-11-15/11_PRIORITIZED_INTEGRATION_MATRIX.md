# Consolidated integration priority matrix

See [machine-readable matrix](priority-matrix.csv). **No P0 integration** is justified by measured current deficiency; P0 remains the existing authentic SigLIP2 Base one-video alpha acceptance path. Below, impact is a **hypothesis**, not measured value.

| ID | External source / historical pin | VIP symbol or location | Candidate benefit vs implementation cost | Gate / risk | Priority & action |
|---|---|---|---|---|---|
| R01 | VDF `6576054` → `4ab0e82` | `src/gate0/inventory.py`, source matching contract | Match transcodes/resolution variants via optional CLI; low–medium adapter, medium+ runtime | pre-inventory/Gate2; false family, AGPL, external tool, consent | **P2 — DIRECT_REUSE_CANDIDATE** (CLI only, not now) |
| R02 | VDF same | candidate relations, no equivalent discovered | Chromaprint partial with offset and visual check; medium integration | future scale; music false matches; native decode | **P2 — USE_AS_DESIGN_REFERENCE** |
| R03 | VDF same | `src/vip_fvs/multi_source_recovery.py` | Crash-suspect quarantine/failed decode negative cache; targeted low–medium implementation | Gate2, transient failures and stale cache | **P2 — REIMPLEMENT_BEHAVIOR** after measured failures |
| R04 | VDF same | `src/vip_fvs/review_bundle.py` | Two-up reviewer/metadata diffs, medium UX work | Gate3, permissions/privacy | **P2 — USE_AS_DESIGN_REFERENCE** |
| R05 | VDF same | `src/gate3/refinement.py` / `src/gate3/pts.py` | Replace source-native timing with approx seconds: **negative value** | severe correctness failure | **REJECT — KEEP_CURRENT_VIP_IMPLEMENTATION** |
| R06 | Google prototype internal | `src/vip_fvs/review_bundle.py` | Click-to-seek semantic markers; medium GUI | after CLI alpha; provider key risk | **P3 — REIMPLEMENT_BEHAVIOR** |
| R07 | TWLV evaluation `4efffd3` | Gate0/1 evaluation | tIoU/segment F1 metric references; low-medium after approved labels | future Gate1, benchmark mismatch | **P2 — ADAPT_SOURCE_ALGORITHM** |
| R08 | SAGE `fe6facc` | review/compare flow | Paired viewer, explicit distance vs description; medium | future Gate3, provider/browser security | **P3 — USE_AS_DESIGN_REFERENCE** |
| R09 | multi-modal-video-search `9f6dc2e` | `search.py::query_generation` | Multi-modal RRF/ranking; medium-high implementation/inference cost | Gate1, model space / attribution | **P3 — DEFER** |
| R10 | video2reel `08ec169` | `render_adapter.py` | Reel/caption render shape only; portability/precision worse | Gate3, MoviePy/VFR risk | **REJECT — KEEP_CURRENT_VIP_IMPLEMENTATION** |
| R11 | Qdrant/LanceDB (post-Phase0 radar) | `storage.py` and `search.py` | Filtered vector+metadata retrieval; costly migration; exact backend already available | Gate2, model-space migration | **P3 — DEFER** until measured baseline deficit |
| R12 | crop-seek `b57bdbc` | candidate UI | Image crop query input; moderate provider-neutral implementation | Gate1/UX, SSRF and privacy | **P3 — REIMPLEMENT_BEHAVIOR** only later |
| R13 | creator-discovery `80a61f8` | multi-source search | Query-by-example clip candidates; similar movement can be hard negative | Gate1, false duplicate inference | **P3 — DEFER** |
| R14 | Recurser `9cda1a2` | QC/review loop | Bounded iteration/status presentation | Gate3, speculative complexity | **P3 — USE_AS_DESIGN_REFERENCE** |
| R15 | VDF `6576054`→`4ab0e82` | `experiments/persistent_local_index/indexer.py` | Adopt VDF path/mtime as content ID: negative value | source identity corruption | **REJECT — KEEP_CURRENT_VIP_IMPLEMENTATION** |

**Priority definitions:** P0 only measured correctness/current mandatory issue; P1 measured/high-confidence benefit; P2 plausible and testable with future Owner authorization; P3 premature/outside alpha; REJECT incompatible or inferior. High confidence **that upstream supports a feature** is not high confidence **that VIP needs it**. No P1 awarded without a workload benefit.

## Required comparison columns

The CSV contains: ID, external repository, original upstream commit, VIP location, capability, historical adoption status, current VIP status, upstream improvement, verified evidence, expected value, integration effort, runtime/operational cost, risk, test required, Gate relevance, priority and action. The markdown view is intentionally narrower for reading. **Action classifications do not authorize code changes.**

## Frozen gates and review points

- **Now:** complete original Owner alpha A00–A06, with independent authentic SigLIP2 Base receipt and explicit permitted media/model operations. No new VDF/backend/GUI work.
- **After alpha, if archive duplicates are material:** authorize a small synthetic/consented VDF-vs-current-inventory classification trial, *not* 130-video production dedupe by default.
- **If evidence shows sustained loss from repeated derived copies:** promote a Gate2 architecture design proposal for source relation graph; do not auto-collapse source records.
- **If repeated native decode failures or storage pressure measured:** separately compare existing VIP restart/caching vs narrow VDF-inspired mechanisms.