# Dependency falsification challenge

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=dependency_falsification`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (before memo write)
- `STATUS=COMPLETE`
- `SCOPE=Challenge proposed first-wave roots/classes against Codex lane reports and cited repository evidence; no ChatGPT survey inspected.`
- `WRITE_SCOPE=this memo only`

## Finding

The proposed A–E portfolio DAG is not a valid current execution frontier. It has two separate errors: A treats already-completed Gate-0 T00–T11 as unfinished implementation, and it omits the later, blocking Root-O direct-service authorization defect. Some dependency edges are true only for a narrowed capability (for example, full multi-source retrieval depends on index/query interfaces; inventory-only does not). Several statements about dependencies are really ownership/contract or runtime-resource constraints, not hard prerequisite edges.

The dependency classes below apply to the specifically named capability variant, not to broad area labels. `INDEPENDENT` means no required predecessor artifact was evidenced; separate exclusive paths and ordinary shared-invariant compliance still apply. `SOFT_DEPENDENCY` means work can proceed against a frozen contract/fixture while integration waits. `HARD_DEPENDENCY` means the acceptance outcome cannot be achieved without a named upstream artifact/state.

## Proposed roots challenged

| Proposed root | Evidence and classification | Correction |
|---|---|---|
| **A. Gate-0 Revision-18 T00–T11 implementation** (`portfolio_dag.md` lines 40, 51) | **Fact:** Gate-0 memo records T00–T11 complete at `M3_SYNTHETIC_READY`, with Issue #14 terminal reconciliation; no open implementation card was identified (`gate0.md` lines 31–47). Current handoff says Rev18 authorized, but that authority does not show unfinished work (`03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` lines 131, 195, 628). **Inference:** This is a stale candidate, not a READY root. | Remove A from executable roots. If Pilot-1 planning is selected, its authority/activation decision is a **HARD_DEPENDENCY** for Pilot-1 execution; do not label it T00–T11 implementation. Gate-0 is not a dependency for unrelated synthetic work. A validity-bearing accepted Gate-0 terminal receipt is a **HARD_DEPENDENCY** for Gate-1 real scored comparison (`gate1.md` lines 65, 89), not for Gate-1 synthetic preparation. |
| **B. Semantic core/index lifecycle productization** (`portfolio_dag.md` line 41) | **Fact:** persistent index and exact search already exist as an experimental package; the bounded real pilot occurred, but broad lifecycle/product readiness and general retrieval quality remain unobserved (`semantic_index.md` lines 37–72). FVS runtime integration seam exists; local runtime builder accepts explicitly supplied callables and does not load/download a model (`semantic_index.md`; `src/vip_fvs/local_semantic.py` lines 103–124). **Inference:** B bundles at least runtime ENABLE, lifecycle BUILD, and evaluation questions that need not share one dependency class. | Split B by outcome. Runtime integration is **SOFT_DEPENDENCY** on frozen already-local model/runtime and semantic-space contracts, plus environment availability; no provider/download authority follows. Synthetic lifecycle/removal/restart work can be **INDEPENDENT** of real-media authorization if it uses fake fixtures, but is coupled to the lifecycle/generation policy and index storage/API it changes. Real evaluation has a **HARD_DEPENDENCY** on fresh source/model authorization and a frozen protocol. B is **INDEPENDENT** of Gate-0 T00–T11 completion for local synthetic development, subject to consuming current identity/policy invariants. |
| **C. Multi-source local archive/retrieval path** (`portfolio_dag.md` line 42) | **Fact:** current persistent index has source/index lifecycle code; B/C proposed paths overlap in indexer/search/storage/CLI, semantic-space identity and adapters (`semantic_index.md` lines 82–95; `overlap_cost.md` lines 48, 64). **Inference:** full indexing and querying cannot be accepted against an unfrozen persistence/query interface. | Full end-to-end multi-source retrieval is **HARD_DEPENDENCY** on the selected index lifecycle/query interface (or one combined milestone owning both); this is genuine API/acceptance dependency plus substantial same-file/contract overlap, not merely a scheduling preference. An inventory-only shard is **INDEPENDENT** if it owns separate inventory files and emits a frozen identity/provenance contract. Gate-0 eligibility is not a demonstrated prerequisite for synthetic inventory; source authorization is a **HARD_DEPENDENCY** only when attempting real/protected inputs. Do not call C a sibling root while it writes B's indexer, storage, retrieval adapter, or CLI. |
| **D. Editorial/non-production edit pipeline generalization** (`portfolio_dag.md` line 43) | **Fact:** current coordinator already passes retrieval output into refinement and editorial decision/plan (`src/vip_fvs/coordinator.py` lines 101–120, 160–179); a bounded real preview was completed historically, with expired authorization and no current rerun permission (`vip_fvs.md` lines 19–42). Existing service has an exported `prepare_real_source` and a reported unresolved direct-call envelope bypass (`root_o_state.md` lines 31, 38; `alternative_designs.md` lines 18, 69). **Inference:** D's broad variant that exercises real-source preparation cannot be accepted while that blocker remains unresolved. | Synthetic editorial/plan/typed-time work against frozen existing interfaces can be **INDEPENDENT** of new semantic B/C implementation; it need not wait for a future multi-source path. Live integration to changed retrieval/refinement contracts is **SOFT_DEPENDENCY** on their freeze. Any real-source preparation/preview acceptance is **HARD_DEPENDENCY** on resolving `PROB-ROOT-O-RECERT-001` on an exact candidate and fresh task-specific authorization/runtime/source scope. Rendering/FFmpeg resource serialization is a resource constraint, not a code-DAG edge. Keep verifier allowlist qualification a separate narrow owner decision; it is not a prerequisite to synthetic editorial tests unless that verifier is in their acceptance path. |
| **E. Gate-1/measurement evaluation harness reimplementation** (`portfolio_dag.md` line 44) | **Fact:** Gate-1 synthetic protocol machinery is already certified `M3_SYNTHETIC_READY`; real benchmark remains parked pending exact valid Gate-0 receipt, frozen preregistration, corpus/reviewer and separate authorization (`gate1.md` lines 33, 65, 89). The Root-O authorization defect is unrelated to desk/synthetic preregistration preparation (`alternative_designs.md` lines 47–48, 55–56). **Inference:** E conflates completed scaffolding, optional synthetic preparation, and downstream real measurement. | Drop “harness reimplementation” unless a concrete gap is named. Optional synthetic question/estimand or reviewer-procedure preparation is **INDEPENDENT** of Root-O and B when it owns disjoint documents/fixtures and does not alter common schemas. A new evaluation implementation requiring B's representation/arm IDs is **SOFT_DEPENDENCY** on those IDs/contracts. Real scored Gate-1 evaluation is **HARD_DEPENDENCY** on accepted Gate-0 receipt + frozen protocol/data/reviewer assignments + explicit owner authorization; B is not automatically a hard predecessor. |
| **Gate-2 workload/reliability continuation** (mentioned as E consumer and in `overlap_cost.md` lines 50, 65–66) | **Fact:** Gate-2 is parked; a reliability mechanism must be justified by a declared workload and measured failure. The memo explicitly says the workload depends on a concrete accepted workflow, not merely Gate-2 maturity, and Gate-1 is not a stated prerequisite (`gate2.md`, “Remaining work, shared contracts, dependencies, parallelism”). **Inference:** a future Gate-2 root cannot be activated as an abstract mechanism project. | Workload-contract/fixture design is **INDEPENDENT** of a product implementation if it targets a frozen interface. Baseline/fault measurement has **HARD_DEPENDENCY** on owner-selected accepted workflow, authorized corpus and explicit targets. Mechanism implementation has **HARD_DEPENDENCY** on the measured gap that justifies that mechanism. B or E is not inherently a hard dependency; whichever accepted workflow is selected supplies the dependency. |
| **Immediate Root-O safety/correctness track** (omitted from A–E, identified in `alternative_designs.md` lines 18, 47, 55–63) | **Fact:** latest cited review records `PROB-ROOT-O-RECERT-001` for direct `prepare_real_source` authorization-envelope bypass; no repair candidate/authorization is evidenced and the cited remediation attempt was environment-blocked (`root_o_state.md` lines 31, 38, 67; `alternative_designs.md` lines 18, 26). Service implementation calls validation directly (`src/vip_fvs/real_source_service.py` lines 335–346); exact missing envelope fields are review-record facts, not inferred from this base's code. **Inference:** this is a true blocker for real-service-dependent outcomes but not all local/synthetic tasks. | Model as the first **HARD_DEPENDENCY** for real-source service/preview use, after authority/runtime and remote-only test-delta adjudication; one writer owns service/API/CLI/reload tests and fresh verification. It is **INDEPENDENT** of synthetic Gate-1 preparation, Gate-0 synthetic code (if a concrete authorized task existed), synthetic lifecycle fixtures, and synthetic editorial work on disjoint paths. Do not make it a portfolio-wide hard predecessor. |

## Corrected candidate dependency graph

```text
Root-O direct-service authorization repair + exact-candidate verification
  └─ HARD → any new real-source prepare/preview milestone

Index lifecycle/interface freeze
  └─ HARD → full multi-source indexing + retrieval acceptance

Frozen editorial/refinement interface
  └─ SOFT → downstream synthetic editorial implementation/integration
Root-O repair + fresh per-attempt authorization
  └─ HARD → real-source editorial/preview acceptance

Accepted Gate-0 terminal receipt + frozen Gate-1 protocol + explicit authorization
  └─ HARD → real scored Gate-1 comparison

Selected accepted workflow + authorized workload + declared target
  └─ HARD → Gate-2 baseline/fault measurement
Measured target failure
  └─ HARD → mechanism implementation justified by that failure

Optional synthetic Gate-1 prep, inventory-only fixture work, synthetic editorial work,
and synthetic index lifecycle tests can proceed on disjoint paths without those real-run edges.
```

The graph has no evidence-backed hard edge from Gate-0 T00–T11 completion to local semantic or synthetic editorial work. Root-O repair, although the highest safety priority, is not a hard predecessor for wholly synthetic work that avoids the real-source service and owns disjoint paths. Resource policy's max-one heavy local/FFmpeg operation is a serialized resource lease, not a software dependency edge.

## Same-file overlap versus dependency

- **B/C:** confirmed semantic contract and likely same-file overlap is high. `overlap_cost.md` line 48 already notes its precise path ownership was not inspected; the semantic-index memo names shared `indexer.py`, `search.py`, `storage.py`, `cli.py`, model-space and retrieval-adapter seams (`semantic_index.md` lines 82–95). Treat full C as downstream of/folded into B unless a path-level ownership map proves a distinct implementation package. Inventory-only may be separable.
- **Root-O and D:** real-source API, CLI/reload, authorization, temporal/refinement, verifier and receipt paths form a coupled repair surface (`root_o_state.md` lines 63; `overlap_cost.md` lines 46, 62). Same-file ownership forbids parallel edits there. D's synthetic downstream files can still be independent or soft-dependent against fixtures.
- **A/E/Gate-1:** A is not remaining implementation. Gate-1 synthetic prep can be separate from any future Gate-0 pilot activation. Gate-1 *real comparison* has a hard receipt/protocol/authorization dependency; that does not imply shared files or make synthetic prep dependent.
- **D/receipt verifier qualification:** verifier allowlist is a known narrow qualification (`vip_fvs.md` lines 35–37), but no evidence shows it blocks synthetic D. Treat as separate repair/enabler unless D's declared acceptance explicitly runs the workspace verifier.
- **Gate-2:** shared schemas/interfaces can require contract coordination, but a product code dependency is not established until the workload and accepted workflow are selected. Measurement execution is serialized by heavy-resource policy, independently of root count.

## Open Problems and blockers

- `PROB-ROOT-O-RECERT-001` — **OPEN / load-bearing for real-source service outcomes**; repair authority and sanctioned runtime path not observed (`alternative_designs.md` lines 18, 26, 76; `root_o_state.md` lines 31, 38, 67).
- `PROB-ROOT-O-012` — successor temporal issue present in reviewed lineage but final independent closure not observed; retain as a verification dependency/question for exact selected candidate, not a general Gate blocker (`root_o_state.md` lines 57, 67).
- `PROB-ROOT-O-001` — Gate-2 semantic validation repair candidate merged in cited lineage, final acceptance/closure not observed; do not label active blocker absent fresh candidate evidence (`root_o_state.md` lines 67).
- `PROB-ROOT-O-002` — cited SOURCE-AUTH remediation/ratification accepted; monitor only, not an open dependency absent contradiction (`alternative_designs.md` lines 76–78).
- `PROB-ROOT-O-007` — deferred/outside cited repair authority; not a dependency of proposed roots (`alternative_designs.md` lines 76–78).
- No stable Problem IDs were found for semantic lifecycle, Gate-0 readiness, Gate-1 prep, Gate-2 workload contract, or verifier qualification in the inspected lane reports. IDs/status for these remain `NOT_OBSERVED`; do not fabricate.
- Blocker for this challenge: none. Product readiness/authority is distinct from the read-only challenge result.

## Fact versus inference

**Facts:** maturity, named Problems, expired historical authorization, current hard Gate-1 receipt condition, existing code paths, and surveyed process/resource policy are claims attributed to the cited records/source. No tests or runtime workflows were executed here.

**Inferences:** the proposed corrections to capability partitioning and dependency classes follow from those facts and from the definitions of acceptance outcomes. They are recommendations for portfolio bootstrap, not execution authorization, refreshed ref validation, or a claim that a root is currently READY.

## Handoff

- `STATUS=COMPLETE`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (no commit)
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/dependency_falsification.md`
- `CONTRACT_SHARED_SURFACE_DELTA=NONE` (challenge memo only)
- `TESTS=NOT_RUN` (read-only challenge)
- `OPEN_PROBLEM_IDS=PROB-ROOT-O-RECERT-001; PROB-ROOT-O-012; PROB-ROOT-O-001; PROB-ROOT-O-002 (closed/monitor); PROB-ROOT-O-007 (deferred)`
- `BLOCKER=NONE_FOR_CHALLENGE; no roots are made READY by this memo`
