# Gate 1 Remaining-Work Survey

**Portfolio:** `remaining-work-portfolio-v1`
**Goal:** `codex-remaining-work-survey-v1`
**Lane:** `gate1`
**Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Head:** pending until this report is written; expected to remain the base SHA because this lane adds only this file.
**Scope:** read-only survey of Gate-1 representation/capability state, candidate maturity, evidence gaps, dependencies and portfolio implications. No Gate-1 execution or product changes were performed.

## Question

What is the current scientifically defensible Gate-1 maturity and capability state; what work remains; what exact upstream condition and authority gate real comparisons; and which remaining items can be separate Goals or proceed in parallel?

## Inspected refs and files

- This lane checkout at `72c71b7474968fa2dc88ecf9145489226a4cc986`; branch `planning/remaining-work-survey-codex-v1`.
- `docs/INDEX.md` — current reading order and evidence-source precedence.
- `docs/project/00_PROJECT_CHARTER.md` — Gate definitions, evidence and maturity vocabulary.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — current Gate-1 handoff, current Gate-0 frontier and project-wide guardrails.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` — per-Gate maturity, frontier and sequencing table.
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` — current execution epoch and authority boundaries.
- `docs/architecture/CANONICAL_CONTRACTS.md` — shared contract boundary, read at current checkout.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` — Gate-0 dependency/receipt context.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `SUBAGENT_LANE_PROTOCOL.md`, `REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`, `MAIN_AGENT_SYNC_PROTOCOL.md`; `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` — current execution policy and concurrency constraints.
- `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md` — portfolio Goals, execution prioritization and no implicit authority expansion.
- At Gate-1 controller ref `controller/gate1/portfolio-v1` / `fdb39ea358cbf8690321df2790696669818d91d6`: `docs/gates/gate1/COORDINATOR_STATE.md`, `docs/gates/gate1/synthetic-readiness-receipt.md`, `docs/superpowers/specs/2026-09-13-gate1-representation-capability-benchmark-design.md`, `docs/superpowers/plans/2026-09-13-gate1-synthetic-benchmark-scaffolding-v2.md`, and Gate-1 source/schema/test inventory.
- Certified code ref `2db80cdc666ef28e00e078db53d107b00a2bd41c`: `src/gate1/verify.py`, `src/gate1/artifacts.py`, `src/gate1/adapters/embedding.py`, `schemas/gate1/registry.json`.

The Gate-1 controller commit is a historical evidence ref, not a claim that its branch copy of project handoffs is current. Current project handoff and process policy take precedence for present state and authority.

## VERIFIED

**Fact — maturity:** Current project state records Gate 1 at `M3_SYNTHETIC_READY`, with certified synthetic candidate `2db80cdc666ef28e00e078db53d107b00a2bd41c` and readiness receipt `docs/gates/gate1/synthetic-readiness-receipt.md` (current handoff §Gate 1; receipt §1). The receipt calls this synthetic scaffolding readiness only, not a benchmark result, winner or Gate promotion.

**Fact — synthetic capability:** The certified candidate implements a namespaced Gate-1 artifact/schema protocol with ten-artifact closure, digest/run identity binding, envelope and payload separation, deterministic ranking/report rebuild and fail-closed verification (`src/gate1/artifacts.py`, `src/gate1/verify.py`, `schemas/gate1/registry.json`). The controller receipt reports 247 Gate-1 tests and verifier success at that frozen candidate (receipt §§3–7). This is evidence recorded by the receipt; this lane did not rerun those checks.

**Fact — operation breadth:** The inspected current candidate has an offline fake embedding adapter only (`src/gate1/adapters/embedding.py`). The approved design recognizes embedding, observation, transcription and rerank operation shapes but leaves additional adapters as future extensions (design §§4, 7). No observed implementation evidence here establishes real provider/model adapters or cross-operation abstractions.

**Fact — synthetic outcome limits:** Receipt fixture scores Arm A `Hit@1 = 0.5`, Arm B `Hit@1 = 1.0`, delta `+0.5`; it explicitly classifies them as test-fixture evidence only (receipt §8). Its receipt fields report `real_benchmark_executed=false`, `provider_calls=0`, `network_egress_bytes=0`, `winner_observed=false`, `gate0_terminal_sha=null`, and `gate_promotion=false`.

**Fact — shared contract:** Gate-1 receipt binds `CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and says the synthetic implementation left that contract unchanged (receipt §§1, 3–4). The current handoff says shared contracts are immutable absent separate authority. No shared-contract change is evidenced as required for the remaining Gate-1 benchmark.

**Fact — exact blocker:** Current handoff and orchestration plan both park real Gate-1 outcome work until an exact validity-bearing Gate-0 terminal milestone/receipt SHA exists; the Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8` is expressly not acceptable (current handoff §Gate 1; next plan §6). Current Gate-0 status is still before implementation Phase A: owner approval of revised C² plan is pending, and Task 9 live signed probe requires separate authorization (next plan §8; current handoff §Gate 0). No qualifying Gate-0 terminal SHA was observed in the inspected current records.

**Fact — additional real-run prerequisites:** Gate-1 design requires a frozen preregistration and binds the exact upstream receipt; it records corpus authority and two label reviewers as `NOT_ASSIGNED`, and provider/cloud execution as `NOT_AUTHORIZED` (design §§3, 5). Design requires question, estimand, one changed axis, controls, eligible arm identities/configurations, source-disjoint corpus/query/judgment versions, metric and decision rule, validity/failure/coverage rules, policies, resource budgets, dependency SHAs and owner approval to be frozen before a real scored comparison (design §5.2).

## PENDING / NOT_OBSERVED

- **Fact:** real Gate-1 benchmark execution, measured model/provider capability, real local-model identity/execution, and any model/provider winner remain `NOT_OBSERVED` (current handoff §Gate 1; receipt §8).
- **Fact:** an exact accepted Gate-0 terminal milestone/receipt SHA remains unavailable in the inspected current handoff. Gate-0 continuation base is invalid for this role.
- **Fact:** real corpus authority, two label reviewers, and a benchmark question/preregistration are not assigned/frozen in the inspected Gate-1 design/receipt (receipt §8; design §§3, 5).
- **Fact:** provider/cloud execution is not authorized by the design/receipt; protected/archive media, model download/change, Gate promotion and broader execution are not authorized by this survey (design §§3, 5; project handoff authority boundaries).
- **Fact:** operation-class adapters beyond the synthetic embedding seam, ANN/vector-service comparison, production persistence/scale, Gate-2 infrastructure, and Gate-3 editing/render/QC semantics remain out of Gate-1's observed implementation/evidence or belong to downstream gates (receipt §8; design §§3–4).
- **NOT_OBSERVED:** whether the Gate-1 fixture tests still pass at the present overall repository head; the receipt verifies its frozen candidate, while this survey did not execute tests.
- **NOT_OBSERVED:** whether changes to current shared contracts will eventually be necessary. Nothing inspected makes such a change a present prerequisite.

## Stale or superseded records

- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` explicitly supersedes its older controller/process snapshots with current-state overlays. Its older Gate-1 details are useful only where consistent with its current §Gate 1 status; controller-local `COORDINATOR_STATE.md` predates the 2026-09-24 execution policy and still names DeepSeek as preferred executor and `resource-policy-v2.yaml`. Do not use those process fields as current authority.
- The Gate-1 design header labels the design “WRITTEN SPECIFICATION PENDING OWNER REVIEW” and records earlier maturity `M1_CONTRACTED`; later synthetic-readiness receipt and current handoff supersede those maturity labels. The design remains useful for scientific structure, scope and real-run prerequisites.
- Older four-Gate topology and Stage-B instructions are not current process authority where overridden by current Execution Portfolio handoffs. This finding does not change Gate-1 scientific maturity.

## Remaining work, dependencies, parallelism and candidate Goals

**Fact — hard dependency chain:** (1) Gate 0 must reach a valid, accepted terminal milestone/receipt; (2) Gate 1 must bind that exact SHA; (3) an owner-authorized, protocol-frozen real comparison must exist before real scored execution. A generic “Gate 0 complete” statement or the continuation base SHA is insufficient (current handoff §Gate 1; Gate-1 design §5.1).

**Inference — preparation that may precede dependency closure:** Reversible local/synthetic benchmark preparation can be separately scoped: draft candidate comparison questions/estimands/changed-axis alternatives, define a corpus/query/judgment acquisition and review plan, and map candidate arms to existing operation-specific contracts. These tasks cannot claim a selected scientific question, corpus authority, real-run eligibility, or winner. Because Gate-1 design says reversible synthetic preparation is allowed while real execution is gated (design §§1, 3), each execution Goal still needs explicit scope/authorization and must avoid provider/cloud and protected media.

**Recommendation — portfolio partition:** Keep any remaining Gate-1 preparation as an independent, bounded ENABLE/BUILD Goal only if it produces concrete preregistration-ready artifacts without consuming real data or selecting a winner. Schedule it independently of Gate-0 implementation if it has no writes to shared contracts and no heavy runtime contention. Real comparison execution is a later Goal whose entry criteria are the exact Gate-0 receipt SHA, frozen owner-approved preregistration, assigned corpus authority/reviewers, and distinct execution authorization. Do not make Gate-1 a blocker for unrelated Gate-2/other portfolio work where dependency DAGs do not require it.

**Inference — shared contracts and write ownership:** Synthetic candidate already projects canonical identity fields and has a certified contract blob binding. Current remaining evidence gaps concern actual benchmark inputs and outcome, not an evidenced contract incompatibility. Therefore no shared-contract edit should be included in a candidate Goal absent a concrete, cited incompatibility and the required separate approval. Gate-1 implementation paths should remain isolated from Gate-0, Gate-2, Gate-3 and shared architecture paths.

**Recommendation — parallelism/resource envelope:** Independent desk/synthetic preparation lanes may be parallelized where they have disjoint artifacts (e.g., comparison-design options versus corpus/judgment protocol). Heavy local/model/FFmpeg execution is max one absent new accepted measurement under resource-policy v4; Gate-1 real execution is not currently ready or authorized. Do not treat logical parallelism as expanded real-data/provider authority.

## Open Problem IDs

**Fact:** No Gate-1-specific durable `Problem ID` was found in the inspected current handoff, controller state, receipt or portfolio records. Do not invent one. The exact missing Gate-0 receipt and missing real benchmark authority/input assignments are dependency/status conditions documented above, not asserted here as registered Problems. Gate-2 dependency IDs `DEP-1`, `DEP-5`, `DEP-6`, `DEP-9` and Gate-0 remediation IDs are not Gate-1 Problems and are not transcribed as such.

## Follow-up questions for portfolio adjudication

1. Should the remaining Gate-1 prep Goal produce only alternative preregistration candidates, or also develop synthetic comparison harness extensions for candidate operations? Select before assigning overlapping implementation paths.
2. Who will hold corpus authority and assign two independent label reviewers when a real comparison becomes eligible, and which eligible corpus/source policy applies?
3. Which candidate question/estimand/changed axis should be owner-selected and frozen after the Gate-0 dependency closes?
4. What exact owner authorization artifact and validity-bearing Gate-0 receipt will establish Gate-1 real-run entry, and does that authorization include any local model execution or provider activity?
5. Are shared-contract changes out of scope unless the preregistration exercise demonstrates a specific contract defect? Current evidence supports keeping them out.

## Disposition

**Status:** Gate 1 is `M3_SYNTHETIC_READY`; synthetic protocol machinery has a certified candidate and receipt. Real benchmark/outcome work remains `PARKED_UPSTREAM_DEPENDENCY` and `NOT_OBSERVED`, with no winner. The principal exact upstream dependency is a validity-bearing Gate-0 terminal milestone/receipt SHA; subsequent real execution also needs a frozen comparison, corpus/reviewer assignments and explicit authorization. No blocker to separately authorized, reversible synthetic/local preparation was established by the inspected evidence.

**Blocker:** none for this read-only survey. Real Gate-1 benchmark execution remains blocked/gated as stated above.
