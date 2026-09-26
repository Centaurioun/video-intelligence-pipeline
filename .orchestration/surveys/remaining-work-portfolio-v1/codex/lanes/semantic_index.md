# Semantic retrieval, persistent index, and local model survey

**Lane:** `semantic_index`
**Portfolio:** `remaining-work-portfolio-v1`
**Goal:** `codex-remaining-work-survey-v1`
**Base / observed HEAD:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Worktree branch:** `planning/remaining-work-survey-codex-v1`
**Scope:** read-only repository survey; this report is the sole permitted write.

## Question

What semantic retrieval and persistent-index capabilities are evidenced today, what is still pending or not observed (especially model-space lifecycle, evidence maturity, and operational limits), and what bounded remaining work could become a candidate Goal?

## Inspected refs and files

- `docs/INDEX.md` — current reading order and links to preserved semantic-retrieval evidence.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (current/superseding overlays) and `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` — current product state and authorization boundaries.
- `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md` — throwaway single-video spike evidence and caveats.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md` — experimental persistent-index implementation reconciliation.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md` — one-file smoke and synthetic target-scale measurements.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md` — metadata/result-materialization optimization evidence.
- `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md` and `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md` — bounded real-media pilot and reconciled disposition.
- `docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md` — synthetic FVS closure and explicit non-claims.
- `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/ledger.md` — integration lineage and reported test summary.
- `experiments/persistent_local_index/{model_space.py,local_model.py,indexer.py,search.py,storage.py,cli.py}` — current checked-out implementation surfaces for model identity, loader boundary, indexing/search, storage, and CLI.
- `src/vip_fvs/{retrieval_adapter.py,local_semantic.py}` — FVS retrieval boundary and injected checked-runtime contract.
- `docs/architecture/{CANONICAL_CONTRACTS.md,GATE_0_EXPERIMENT_CONTRACT.md,ASTRA_DECISION_REGISTER.md}` and `docs/implementation-spec-v1.1.md` — evidence/temporal invariants and Gate-0 boundaries.
- `.orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json` — historical branch preservation pointers; used only as a recovery index, not as evidence of current branch execution state.

## VERIFIED

“Verified” here means directly visible in the named repository files at this survey HEAD or a claim explicitly reconciled by the cited repository reconciliation. Historical runtime measurements are reported as prior evidence, not freshly rerun in this survey.

1. **There is an implemented persistent local index package.** The repository contains a modular indexer, SQLite/vector storage, exact search, semantic-space identity, model-boundary code, CLI, and tests under `experiments/persistent_local_index/`. The 2026-09-15 reconciliation records the implementation as an isolated experimental vertical slice with no Gate effect.

2. **Index identity is explicit and fail-closed by design.** `model_space.py` binds semantic-space identity to model identity, frozen revision, weights digest, processor digest, image preprocessing digest, text preprocessing contract, dimension, dtype, and normalization. Generation identity also binds schema and sampling-policy fields. Incompatible identity is meant to require a distinct generation rather than silent mixing.

3. **The persistent query design separates media work from text search.** The reconciliation reports SQLite as commit authority, append-only float32 vectors, incremental source lifecycle behavior, and a read-only exact-search path with source digest/location and measured PTS/timebase metadata. The query path is documented/tested to avoid video decode and image re-embedding. Those properties are prior implementation evidence; this survey did not execute the suite.

4. **A bounded one-file real local-model pilot passed.** The reconciled 2026-09-21 pilot processed exactly one developer-local source with an already-present frozen SigLIP model on MPS; it recorded 59 samples at 4.5-second spacing, repeatable results for two equivalent seven-query invocations, and 7/7 anchor-rubric STRONG outcomes. It also refined each Top-1 candidate using measured source-native PTS. The report explicitly says this is anchor reproduction, not a general benchmark or exact-boundary metric.

5. **The semantic candidate and edit-time evidence remain separate.** Pilot and project contracts retain semantic timestamps as candidate evidence. Source-native measured PTS/timebase is required for refinement; the evidence classes distinguish `MATCHED` retrieval candidates from `MEASURED` source coordinates, with `NOT_OBSERVED` as a status rather than an evidence class.

6. **FVS synthetic completion is distinct from real-model readiness.** The FVS reconciliation records a functional synthetic/local chain and explicitly lists real local semantic inference as not observed in that FVS run. The `src/vip_fvs/local_semantic.py` interface accepts an explicitly checked runtime; it is not itself a model loader. `experiments/persistent_local_index/local_model.py` has a loader seam whose bundled runtime raises `LOCAL_MODEL_RUNTIME_UNAVAILABLE`.

7. **Target-scale exact search has synthetic evidence, not archive qualification.** Attempt 3/4 report a synthetic 320,000-row benchmark and a behavior-preserving reduction in full metadata/search median from about 3,044 ms to 47.69 ms. The report attributes prior latency/memory costs to materializing per-row Python objects and says fresh-process model loading remains the dominant fixed cost. These figures are historical reported measurements and do not establish real archive ingest or end-to-end archive operations.

8. **Local pilot fixes exist on historical experiment lineage, not automatically in the checked-out contract.** The pilot reconciliation attributes parser/runtime fixes to `0a1c1a0218643b05d6c3652d1d08ac6d201d7094` and says they are durable on an experiment branch but not automatically merged into canonical main or Gate authority. Use the exact cited candidate lineage when depending on them; do not assume every preserved branch/ref is active.

## PENDING / NOT_OBSERVED

- General retrieval quality, held-out-query quality, cross-video quality, corpus diversity, calibration/threshold behavior, and robustness across model/device/runtime revisions: **NOT_OBSERVED** by the single-file anchor pilot.
- Gate-1 model/arm winner selection and Gate-2 scale/reliability promotion: **NOT_OBSERVED** / deferred. The one-file run is not either Gate.
- Archive-wide indexing duration, storage and thumbnail growth, restart/recovery under sustained operation, multi-process/multi-host coordination, and operational feasibility at the intended archive size: **NOT_OBSERVED**. `fcntl.flock` is described as local single-writer coordination only.
- End-to-end local model-runtime packaging in the currently wired FVS path: **NOT_OBSERVED**. The checked runtime injection is present, but the repository `local_model` default has no production runtime implementation. Pilot execution used a local model/runtime that was already available; acquisition is outside this lane and owner authorization boundary.
- A supported model-space migration/reindex/retention workflow, including coexistence policy for old generations, cleanup/garbage collection, and operator-visible lifecycle UX: **NOT_OBSERVED** as a completed product capability. Identity validation exists; operational policy is not thereby complete.
- Reconciliation when the last source location referencing a digest is removed without indexing a new source is explicitly recorded as a v1 lifecycle gap in the spike findings; current CLI reportedly does not expose location deletion, making it unreachable through that command surface.
- OS/process-level egress denial during the pilot: **NOT_OBSERVED**. Structural offline controls were reported, but they do not prove kernel-level egress denial.
- No fresh test, model load, index run, provider request, or media access was performed in this lane.

## Stale or superseded evidence

- The 2026-09-15 spike and index records are experimental historical evidence, not current architecture authority. `docs/INDEX.md` says the implementation and planning refs are preserved history and that no Gate promotion follows from those experiments.
- The older FVS completion reconciliation's suggested “next Local Semantic Pilot” is superseded by the later 2026-09-21 real-pilot pass and reconciliation. It remains useful for its explicit FVS non-claims, not as evidence that the pilot has not happened.
- The 2026-09-15 320k benchmark's pre-optimization latency is superseded for the same synthetic query path by Attempt 4's optimized result. Do not present the earlier ~3.04 s median as current optimized latency.
- Branch names/pointers in preservation ledgers are historical recovery metadata. The current-state handoff and exact reconciled SHA govern claims about the real pilot; a name in the recovery ledger does not prove a ref remains checked out or runnable.

## Remaining-work implications

### Facts from evidence

- The main gap is breadth and integration maturity: one positive single-source retrieval pilot and a synthetic FVS end-to-end slice exist; no archive-wide quality/reliability claim exists.
- The FVS runtime boundary deliberately depends on a checked runtime being supplied. A usable local capability needs a versioned, already-local model-space configuration/runtime path to connect model availability, digest/revision validation, text/image embedding callables, and provenance to the existing retrieval interface.
- Persistent identity and exact search have substantial implementation evidence, so rebuilding that subsystem from scratch is not supported by the evidence reviewed here.
- Semantic hits must remain candidate-level `MATCHED` evidence until source-native temporal refinement produces measured coordinates; no sampling/model timestamp can become an exact cut by implication.

### Inference

- A candidate follow-on milestone can likely reuse the current FVS coordinator plus persistent-index package and focus on the missing runtime/configuration integration and a narrowly controlled, explicitly authorized local-media evaluation harness. Whether that is the highest-priority Goal depends on other lanes' findings and the owner-selected base/authority.
- The index can be operationally useful before Gate-1/2 promotion if scoped to developer-local inputs and already-present assets, but packaging and corpus/evaluation selection must be resolved first. This is a planning inference, not approval to run on media or acquire a model.

### Recommendation / candidate Goal slices

1. **Local runtime integration (candidate ENABLE/BUILD slice):** provide explicit configuration for an already-present frozen model, complete runtime construction at the adapter boundary, bind runtime and semantic-space identity, fail closed on unavailable/mismatched assets, and preserve offline/no-fallback behavior. Include synthetic/fake tests for selection/provenance and deterministic identity checks. Do not download weights or call providers.
2. **Authorized pilot/evaluation harness (candidate separate slice):** only after source/model authorization is explicit, create a small consented/developer-local corpus and frozen query/anchor protocol; report retrieval quality, coverage, failure/NOT_OBSERVED states, PTS refinement eligibility, and reproducibility separately. Avoid selecting winners or claiming Gate evidence unless separately governed.
3. **Index lifecycle/operations (candidate later slice):** specify and test generation rollover, retained-generation behavior, source-location removal/reconciliation, restart/crash recovery, and storage accounting. Assess archive-scale needs with measurement before introducing ANN, a service, or distributed coordination.

## Shared-contract, dependency, and parallelism implications

- **Shared contracts:** semantic-space/generation identity (`experiments/persistent_local_index/model_space.py`); local model validation/loading (`local_model.py`); FVS runtime injection (`src/vip_fvs/local_semantic.py`); retrieval provenance (`retrieval_adapter.py`); source-native PTS/refinement and canonical evidence classes. Changes across these surfaces need one named contract owner before parallel implementation.
- **Dependencies:** model runtime integration depends on a frozen already-available model contract and environment/runtime availability. Any real-media evaluation depends on explicit media authorization, frozen queries/labels, and the selected runtime. Lifecycle work can proceed against synthetic fixtures independently of real-media authorization.
- **Safe parallelism:** synthetic lifecycle tests/design and runtime-boundary/API mapping may be separate owners if they write disjoint files. Runtime/config/model-space contracts are coupled; do not split writers across those files. Real-media evaluation is a serial, resource-constrained activity and is outside this survey's authorization.
- **Candidate-Goal ordering:** reconcile the selected implementation base and pilot parser fixes; then choose whether the next Goal prioritizes local runtime integration or the broader source/authorization/evaluation foundation. Run lifecycle hardening as a dependency-safe parallel slice only after agreeing on generation/removal policy. Gate-1/2 benchmark or scale claims should remain separate owner-directed work.

## Open Problem IDs

- No semantic-index Problem ID was found in the inspected current survey ledger/hand-off material. This is **not evidence that none exists**: this lane did not inspect every historical run ledger or independent ChatGPT survey path.
- Known unresolved topics from the evidence above are not assigned new IDs here: local runtime unavailable in the checked-out loader boundary; general retrieval quality; archive-scale reliability; final-location removal reconciliation; model-space rollover/retention policy. The portfolio integrator should map these to the authoritative Problem register or create IDs under portfolio rules.

## Follow-up questions for portfolio integration

1. Which exact execution candidate/base contains both the intended FVS path and pilot-discovered parser fixes, and is this Goal expected to continue that lineage or merge selected fixes first?
2. Is the immediate remaining-work priority a shippable local runtime path, broader product wiring, or a governed retrieval-quality evaluation? Which existing corpus/query authorities can be used without expanding media permissions?
3. What owner authority will govern already-present model selection and any developer-local media evaluation? No new download or real-media run is implied by this survey.
4. Is generation retention/removal in scope for the first usable local workflow, or can the current CLI's immutable/no-delete surface remain a documented limitation for one milestone?
5. Where is the authoritative Problem register for the active portfolio, and should the four unresolved technical topics above be entered as separate Problems or grouped by dependency/root cause?

## Open blocker

No repository access blocker encountered. Product execution remains bounded by unobserved model/corpus availability and explicit authorization requirements; this survey itself required neither.
