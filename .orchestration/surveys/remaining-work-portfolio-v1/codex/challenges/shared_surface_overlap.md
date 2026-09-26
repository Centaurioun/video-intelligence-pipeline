# Shared-surface overlap challenge

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=shared_surface_overlap`
- `BRANCH=planning/remaining-work-survey-codex-v1`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (before this report; no commit)
- `STATUS=COMPLETE_READ_ONLY_CHALLENGE`
- `WRITE_SCOPE=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/shared_surface_overlap.md`

## Question

Do the first-wave shared-contract and portfolio-DAG reports correctly distinguish same-file collisions from semantic dependencies, and are their candidate ownership boundaries complete enough to dispatch?

## Evidence inspected

- First-wave reports: `codex/lanes/shared_contracts.md`, `overlap_cost.md`, `portfolio_dag.md`, `gate0.md`, `authority_handoff.md`, `root_o_state.md`, `git_lineage.md`, and `temporal_provenance.md` under `.orchestration/surveys/remaining-work-portfolio-v1/`.
- Governing process: `docs/INDEX.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`.
- Candidate surfaces: `src/vip_fvs/real_source_service.py`, `real_plan.py`, `human_decision.py`, `real_preview_receipt.py`; `src/gate3/authority.py`, `refinement.py`, `plan.py`, `timeline.py`, `pts.py`; `src/gate0/cli.py`, `config.py`, `run_state.py`; `experiments/persistent_local_index/{indexer,storage,search}.py` and their imports.
- Repository `AGENTS.md` §§14, 17, 22–26, 31–36. No ChatGPT survey paths were read or used.

## Findings

### 1. “Separate package” and “independent capability” are not equivalent

**Fact:** Gate-0 code is in `src/gate0/`; the FVS/temporal path crosses package boundaries. `real_source_service.py` directly imports `gate3.authority`, `vip_fvs.local_semantic`, `persistent_local_index.model_space`, `real_source_probe`, `refinement_adapter`, and `review_bundle`. `real_plan.py` imports Gate-3 editorial, plan, placement, rational-time, timeline, refinement, and authority types, plus FVS decision/bundle types. `real_preview_receipt.py` loads FVS decision, plan, and review-bundle artifacts. These are direct import edges, not only policy-level similarity.

**Implication:** A Gate-0 code shard can be path-disjoint from FVS source changes if it only edits Gate-0-owned files and consumes frozen contracts. But “Gate-0 internals vs FVS CLI/receipts” is not sufficient ownership detail: any work that changes discovery authorization/policy serialization or identity semantics may require a contract decision and consumer regressions, even without a same-file collision. Conversely, do not combine packages merely because both cite shared invariants.

**Uncertain:** No proposed Gate-0 or semantic-index implementation diff exists in these reports, so actual import-closure regression cost for a future candidate remains unmeasured.

### 2. The B/C split has a likely exact-path collision, while D’s collision is narrower than the broad hotspot list

**Fact:** Portfolio DAG B assigns `experiments/persistent_local_index/`, `src/vip_fvs/local_semantic.py`, and `src/vip_fvs/retrieval_adapter.py`; C proposes inventory/indexing/retrieval orchestration “around `src/gate0/` and `src/vip_fvs/`” and depends on B’s interface. The shared-contract report identifies `src/vip_fvs/coordinator.py`, CLI, schemas, and receipt producers/consumers as broad hotspots. The code shows a concrete path/interface chain: `real_source_service.prepare_real_source` calls local retrieval/refinement and emits a `ReviewBundle`, then `real_plan.build_real_edit_plan` consumes that bundle with a `HumanDecisionArtifact` and Gate-3 timeline types.

**Implication:** B and C cannot both be writers to the index lifecycle, adapter, or retrieval result contract as presently described. Freeze ownership for `persistent_local_index` plus the candidate/result representation before C’s end-to-end writer starts; C may only proceed in parallel on inventory-specific files/tests if it neither edits B’s exact paths nor invents a competing source-occurrence/index-membership contract. “C is a later root” is the safer present interpretation; internal nodes can be parallelized only with named exclusive path sets.

**Fact:** D’s listed edit/preview path is downstream of retrieval, but the current receipt path reloads plan, decision, and bundle; those artifact schemas/digests are coupled to their producers and verifiers. `real_plan.py` is also both in recent Root-G/H temporal/revision changes (per `authority_handoff.md`) and D’s proposed ownership.

**Implication:** D can own human-decision/plan/preview modules only after a base/current-code map confirms its paths are untouched by an active authorization/temporal repair. It should not claim `real_plan.py` as freely independent from source-authorization repair. Candidate/evidence and typed-time interfaces are semantic dependencies even when downstream render files are disjoint.

### 3. The shared-contract inventory mixes enforceable invariants, data interfaces, and speculative product contracts

**Fact:** Repository guidance explicitly fixes source immutability, assertion-level evidence classes, typed timestamp domains, provenance, provider neutrality, and authority limits. Existing concrete seams include `schemas/vip_fvs/*.json`, `src/vip_fvs/cli.py`, Gate-0 config/schema/CLI surfaces, and Gate-3 temporal/plan/receipt modules.

**Inference:** A single “global shared contract” bucket for source identity, representation/index identity, discovery authorization, policy decision, stage attempts, evidence assertions, and retrieval candidates overstates their observed cohesion. The first-wave materials establish some as repository invariants, but do not show a common schema/API that all candidate roots must change. The stable unit of coordination should be the named contract plus consumers/tests (e.g., Gate-0 discovery-authorization envelope and its schema/loader/CLI; FVS retrieval result consumed by refinement; Gate-3 typed interval consumed by plan/receipt), not a broad umbrella owner for all schema and CLI work.

**Implication:** Assign one owner per changed contract surface and producer-consumer bundle, not one global owner for every cross-cutting schema/CLI. A read-only contract map can be shared; unrelated Gate-0 schema and FVS receipt schema edits need not serialize absent a demonstrated compatibility edge.

**Uncertain:** A machine-checked producer/consumer schema-coverage map was not observed (`shared_contracts.md` notes this). Some compatibility edges may be missing from the first-wave inventory.

### 4. Candidate A (Gate-0 T00–T11) is not reconciled to one executable base/status

**Fact:** `portfolio_dag.md` calls Gate-0 Revision-18 implementation a plausible initial root, subject to current authorization/base matching. `gate0.md` says T00–T11 is terminal `M3_SYNTHETIC_READY`, no open implementation card is identified, and Pilot 1 is unactivated. The supplied repo `AGENTS.md` §14 separately grants narrow implementation authority for plan-bounded local/synthetic T00–T11 work; the recorded approved implementation base is `bd8ddce2...`, while this survey anchor is `72c71b74...`. Those facts distinguish authority scope, historical completion evidence, and a candidate base; they do not prove the authorized plan is still incomplete or that the current branch is the approved base.

**Implication:** Do not place A on a READY DAG solely from the authorization statement, nor drop the bounded authorization as absent. Reconcile the exact approved plan/task list, its base, implementation receipt, and current candidate changes first. If all T00–T11 acceptance is already met at the selected candidate, there is no implementation shard; if an authorized task remains incomplete, bind it to its approved base/allowed paths. Pilot 1 remains a separate authority question.

### 5. Existing Root-O repair overlap is more concrete than new B/C/D roadmap overlap

**Fact:** `overlap_cost.md`, `git_lineage.md`, and `root_o_state.md` report `PROB-ROOT-O-RECERT-001` on a reviewed successor and a separate blocked/uncertain `PROB-ROOT-O-012`; the former is an exported-service authorization-bypass report. Recent HEAD changes already touched `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, `scripts/verify-workspace.sh`, and associated tests (`authority_handoff.md`). Current repair authority/status and the exact new path set are `NOT_OBSERVED` in these reports.

**Implication:** If a bounded Root-O repair is selected, first resolve its candidate SHA and Problem status, then treat service authorization, plan/temporal binding, verifier expectations, and their tests as a potentially coupled ownership packet. Avoid separate writers for `real_source_service.py` and `real_plan.py` until call/contract impacts are resolved. This is a conditional scheduling implication, not authorization to repair.

## Challenge to first-wave assumptions

- `shared_contracts.md` correctly calls its hotspots risks rather than proven collisions, but its suggested “one canonical owner for cross-cutting schemas and CLI composition” is too broad unless narrowed to each concrete producer-consumer contract.
- `overlap_cost.md` correctly identifies B/C convergence cost, but C’s domain (“around `src/gate0/` and `src/vip_fvs/`”) is not an exclusive path set and could collide with Gate-0 or D. Require exact ownership before treating its delayed launch as sufficient.
- `portfolio_dag.md`’s B → C hard edge is justified for end-to-end indexing/retrieval; a narrowed inventory-only C task could be independent, as the report itself notes. DAG should express both modes explicitly rather than classify all C work as downstream.
- Broad four/five-root counts are not evidence of READY work. Gate-0 A status/base is unresolved; B/C need interface and path freeze; D overlaps recent changed files; E can be independent only while genuinely synthetic and representation-agnostic (per `portfolio_dag.md`).

## Suggested dispatch metadata (if these capabilities are later selected)

| Capability packet | Exclusive paths to name first | Contract dependencies that must be frozen | Safe concurrency constraint |
|---|---|---|---|
| Gate-0 T00–T11 residual, if any | Exact `src/gate0/`, `tests/gate0/`, schema/config/verifier/receipt subset from approved plan | discovery authorization, policy-decision envelope, identity and artifact closure | Can be path-disjoint from FVS; serialize any shared-contract edits with consumers. First reconcile approved base and remaining tasks. |
| Semantic lifecycle B | `experiments/persistent_local_index/`, `src/vip_fvs/local_semantic.py`, `retrieval_adapter.py`, owned tests | source/revision occurrence, index generation/membership, query result/provenance, restart semantics | Heavy embedding/FFmpeg operation remains resource-serialized; no simultaneous B/C writer on these paths. |
| Multi-source C | New inventory/orchestration modules and tests must be enumerated; exclude B paths unless one integrated owner | B retrieval/index API for full C; identity/eligibility if Gate-0 consumed | Inventory-only can run independently only if its artifact/API contract is explicitly isolated; full indexing/retrieval waits for B. |
| Editorial D / Root-O repair | Exact human-decision/plan/preview or repair subset; explicitly adjudicate `real_source_service.py`, `real_plan.py`, verifier/tests | typed source-native time; candidate/bundle/decision/plan/receipt lineage; authorization and artifact digest contracts | Same-path writer conflict with current Root-O repair is possible; defer or combine after status/base/path reconciliation. |
| Synthetic evaluation E | New Gate-1-owned files/tests only; no B schema/API edits | protocol/capability identity; B representation only if actually consumed | Parallel only while synthetic and representation-agnostic. |

## Limits / open points

- No implementation diffs, runtime traces, tests, or verifier were run; this is a static challenge based on checked-in code paths and first-wave evidence.
- No live refs were fetched. Candidate SHA labels and Problem states are reproduced from first-wave reports, not refreshed.
- `NOT_OBSERVED`: the exact residual Gate-0 task list at `bd8ddce2...`; current Root-O repair authorization/disposition; full call graph for coordinator/CLI/schema validation; owner choice on capability scope.
- No Problem IDs created.

## Compact handoff

- `STATUS=COMPLETE_READ_ONLY_CHALLENGE`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/shared_surface_overlap.md`
- `CONTRACT_SHARED_SURFACE_DELTA=NONE` (analysis only)
- `TESTS=NOT_RUN` (survey task)
- `OPEN_PROBLEM_IDS=NONE_CREATED; PROB-ROOT-O-RECERT-001 and PROB-ROOT-O-012 are reported in sibling evidence, current states NOT independently verified`
- `BLOCKER=NONE_FOR_CHALLENGE`
