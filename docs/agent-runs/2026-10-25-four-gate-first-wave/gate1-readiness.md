# Gate 1 — First-Wave V1 / SigLIP2 Representation Readiness

**Scope:** G1.1.4 read-only exact current-model/profile/implementation inventory.  
**Baseline:** `main@f0d8d7c162cbc172c2965da477ce2d6f588d5095`.  
**Status:** `PARTIAL_BASELINE_RECONCILED`, real V2 runtime and benchmark `NOT_OBSERVED` in this audit.  
**Purpose:** identify actual missing V2 product behavior before allocating multiple independent code writers.

## Implemented interfaces verified in GitHub

| Surface | Evidence | Disposition |
|---|---|---|
| Three model-free profiles | `experiments/persistent_local_index/model_profile.py` blob `45a2201e8aa38381978cbc3e5ef7f8898e767d0f`: `ModelProfile`, `validate_model_profile`, `profile_semantic_space`, `profile_row_width_bytes`; documented **synthetic** text identity labels | `IMPLEMENTED_MODEL_FREE`, not authentic tokenizer proof |
| Width-aware indexing | `experiments/persistent_local_index/indexer.py` blob `c2a9b0a0aa028e33ece1437c4880b0bfb9fb7f69`: `_row_width_bytes(spec)`, `index_one_source`, `index_inputs` | Present; do not reimplement before checking current tests |
| Exact query handling | `experiments/persistent_local_index/search.py` blob `61ba5cb8a4b12398094eb90a25bffa9f29e68d64`: `query_generation`, `exact_top_k_indexed`, `_raise_if_sibling_space_conflicts` | Present; verify cross-space regression before rewriting |
| Checked local loader boundary | `experiments/persistent_local_index/local_model.py` blob `536ec01dc914746474e64c74dadd7a5c7b3eda39`: `validate_local_model`, `open_local_model` | Loader boundary exists; authentic V2 runtime not proven |
| Native SigLIP2 bridge | `experiments/persistent_local_index/siglip2_native.py` blob `b494379d3127e3c4600da7b7e071cc61279951d1` starts **“Model-free fake-injected boundary for synthetic SigLIP2 adapter tests.”** | `SYNTHETIC_ONLY`; no real processor/model factory or default loader |
| Product CLI | `src/vip_fvs/cli.py` blob `9a95b7078f9f238cee48657746e2de0aca18f451` supports V1 real model params and explicitly fake closed-profile identity selections | No demonstrated authentic V2 profile selected through CLI |
| Benchmark | `src/gate1/harness.py` and `src/gate1/cli.py` explicitly reject REAL benchmark execution | `SYNTHETIC_COMPATIBILITY`, not real model winner |

## Plan and authority dependencies

- Current `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md` distinguishes Task 0 refresh, T1 profile contracts, T2 storage, T3 query, T4 authentic native adapter, T5 product binding, T6/T8 bounded native acceptance, T9 synthetic end-to-end, T10 review.
- Its documented Gate-B/pre-Gate-B requirements remain relevant. Design approval and the approved WBS do not automatically authorize all V2 Task 2–10 implementation, real model acquisition, real MPS execution or three-arm benchmark.
- The preserved V1 anchor in that plan is `preservation/vip-v1-post-v2-design-20261009@3586eeaa904fc5a2e6a2745078611886f482f3de`. This audit has **not** independently checked that ref nor model artifacts on the Mac host; mark `PENDING_VERIFY`.
- Actual processing/tokenizer versions, weights digests, device precision and runtime library versions are `NOT_OBSERVED` here.

## Next independent tasks

1. **READY_READ_ONLY —** symbol/test crosswalk for G1.2.1 (indexer/storage), G1.2.2 (query/space), G1.2.3 (Base/SO400M source adapters), G1.2.4 (FVS CLI). Mark already-correct code `VERIFIED_NO_CHANGE`.
2. **DEPENDENT ON contract/readiness —** prepare a narrow TDD packet for genuine Base runtime adapter (existing fake injector stays a seam); separate source-only development from actual model use.
3. **PARALLEL_CANDIDATE ONLY AFTER ownership freeze —** width-aware storage/query tasks may overlap if tests find disjoint actual product gaps; do not spin two developers to recode existing APIs.
4. **EXPLICIT AUTH —** authentic model assets/runtime and real three-arm benchmark on fresh accepted Gate-0 data.

**Done condition:** explicit code path map, missing exact native V2 functions, preserved V1 baseline checks, and bounded authority/host dependencies. No real model runs were performed; this report does not close all of G1.1.4.
