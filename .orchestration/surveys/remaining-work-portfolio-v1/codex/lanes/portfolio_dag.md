# Candidate Capability DAG Survey — Codex Lane

**Portfolio:** `remaining-work-portfolio-v1`
**Goal:** `codex-remaining-work-survey-v1`
**Lane:** `portfolio_dag`
**Base / observed HEAD:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
**Status:** COMPLETE (read-only survey; one report file written)

## Question

What 3–6 capability-sized milestone roots and dependency classes are supported by current repository evidence for remaining executable work? What acceptance signals, blockers, and follow-up decisions should the bootstrap resolve before dispatch?

## Inspected refs/files

- `docs/INDEX.md` — current reading order and status of portfolio design vs historical records.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (current execution-epoch and superseding overlays) — current product evidence, limitations, and process state.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` (top current override) — intended portfolio sequence and deprecation of fixed Gate topology.
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` — current authority limits, four candidate capability hypotheses, retained Gate-1/Gate-2 dispositions, and Problem handling.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md` — Goal sizing, DAG classes, execution and durability constraints.
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` — concurrency and heavy-resource constraints.
- `docs/architecture/CANONICAL_CONTRACTS.md` — identity, evidence, interval, and policy shared-contract surfaces.
- `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md` and `docs/agent-runs/run-20260921-real-source-fvs-mainline-integration-v1/ledger.md` — accepted bounded real-source FVS/preview state and verifier qualification.
- `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md` — bounded real local semantic pilot, exact-refinement results, and proposed next integration boundary.
- Current source/test paths enumerated (no execution): `src/gate0/`, `src/vip_fvs/`, `src/gate3/`, `experiments/persistent_local_index/`, `tests/gate0/`, `tests/vip_fvs/`, `tests/gate3/`.

## VERIFIED (repository-documented state)

- **Fact:** Current process authority is execution-first milestone portfolios. Roots use isolated branches/worktrees and do not integrate to canonical `main`; formal review/certification is deferred. The old four permanent Gate topology is historical, not a mandatory execution topology. Refs: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §0; `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` §0; `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §§1–5.
- **Fact:** The real-source FVS integration record documents local real semantic retrieval, source-native exact refinement, explicit human acceptance, real plan lineage, bounded non-production preview, verifier and TechnicalQC PASS, receipt revalidation PASS, and source immutability. It explicitly excludes production export, protected/archive expansion, provider/cloud inference, and Gate promotion. Ref: `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`.
- **Fact:** That reconciliation records a legacy workspace-verifier allowlist qualification: `src/vip_fvs/real_receipt.py` is accepted source but reported unexpected. Ref: same reconciliation; implementation run index `docs/agent-runs/run-20260921-real-source-fvs-mainline-integration-v1/ledger.md`.
- **Fact:** The bounded local semantic pilot records one developer-local source, frozen local SigLIP, seven rubric queries rated STRONG, and 7/7 Top-1 source-native refinement candidates binding-eligible. It explicitly does not establish archive-wide quality, Gate-1 winner status, production readiness, or Gate promotion. Ref: `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`.
- **Fact:** Gate-1 retained-controller concepts are to be reimplemented against current contracts; the controller is not to be integrated as-is. Real benchmark/provider/cloud/multimodal expansion remains deferred. Gate-2 likewise is not to be integrated as-is; a bounded measurement/schema port may be evaluated, while preregistration, evidence/verifier/CLI and recovery apparatus need current-frontier reimplementation. Refs: `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §§13–14.
- **Fact:** Canonical shared surfaces include source/revision identity, derived-artifact provenance, stage attempts, assertions/evidence classes, typed intervals, policy/egress decisions, and representation/index identity. Ref: `docs/architecture/CANONICAL_CONTRACTS.md` §§1–5.
- **Fact:** Heavy local execution and FFmpeg/model-heavy execution are each max one concurrent operation absent new accepted measurement/authority; logical coding concurrency remains adaptive. Refs: `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §0.

## Candidate capability roots (inference/recommendation, not frozen assignment)

| Candidate root | Capability outcome and acceptance signal | Dependency / parallelism | Expected domain and shared surfaces | Current blockers / bounds |
|---|---|---|---|---|
| **A. Gate-0 Revision-18 implementation** | Complete the already-authorized local/synthetic T00–T11 evidence-DAG implementation. Accept when its approved plan checks, tests, schemas, verifier wiring, and receipt close on its own frozen authority. | **SOFT_DEPENDENCY** on canonical identity/policy/evidence contracts; largely independent of FVS user-flow work if contracts are consumed unchanged. Can be an initial root if the authorization/base match remains current. | `src/gate0/`, `tests/gate0/`, Gate-0 schemas/fixtures/verifier and its receipt. Shared surfaces: policy-decision and discovery-authorization envelope, identity, evidence artifacts. | Narrow v1.1.1 erratum only. No real archive, provider/cloud, model download, egress, or later-Gate execution. Long V7 plan is task-specific, not a prerequisite for unrelated roots. Ref: `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §3 and AGENTS.md §14 (owner authorization); `docs/implementation-spec-v1.1.1-erratum.md`. |
| **B. Semantic core / index lifecycle productization** | Establish a stable local product-facing semantic retrieval/index lifecycle (persist, reopen, exact search, update/resume/recovery) with deterministic synthetic acceptance and provenance. Accept only after lifecycle and retrieval contracts work without adopting unjustified ANN/service infrastructure. | **SOFT_DEPENDENCY** on identity, provenance, representation/index and retrieval-adapter contracts. Independent from A; feeds C. Heavy embedding/FFmpeg runs serialize under resource policy. | `experiments/persistent_local_index/`, `src/vip_fvs/local_semantic.py`, `src/vip_fvs/retrieval_adapter.py`, related tests. Shared surfaces: source revision, representation/index build, query/candidate evidence. | Existing benchmark/pilot evidence does not establish archive scale or a production architecture; do not infer vector DB, queue, distributed leases, daemon, or provider dependency. Real source/model continuation requires existing narrow authority and local assets. Refs: pilot reconciliation; `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` candidate B and §14.
| **C. Multi-source local archive/retrieval path** | Provide deterministic multi-source inventory, indexing, incremental update and restart/resume, then natural-language retrieval whose output remains candidate evidence. Accept with multi-source synthetic fixtures, idempotent/restart checks, provenance checks, and explicit candidate-only status before refinement. | **HARD_DEPENDENCY** on B’s stabilized indexing/query interfaces, unless bootstrap narrows C to inventory only. **SOFT_DEPENDENCY** on Gate-0 eligibility/identity contracts. Therefore likely prepare as the fourth slot, not launch concurrently with B as a writer to the same semantic core. | Source inventory/identity and retrieval orchestration around `src/gate0/` and `src/vip_fvs/`; own separate orchestration modules/tests. Shared surfaces: source occurrence/revision, index membership, candidate evidence, policy. | “Archive” scope must be resolved to synthetic/developer-local authorized samples; no protected/archive media or full archive indexing by default. No provider/cloud/model expansion. Refs: bootstrap candidate C and authority boundaries §§4–5; canonical contracts.
| **D. Editorial and non-production edit pipeline generalization** | Generalize candidate → measured source-native refinement → explicit human decision → versioned plan → non-production render/QC/receipt. Accept with synthetic CFR/VFR integration, exact stream/timebase/PTS binding, authority-denial tests, and end-to-end receipt verification. | **SOFT_DEPENDENCY** on current retrieval/refinement contracts; can run beside B/C only with strict ownership around retrieval adapters. It consumes existing candidate APIs and owns downstream editorial/render surfaces. | `src/vip_fvs/human_decision.py`, `editorial_plan.py`, `real_plan.py`, `local_preview.py`, `real_preview_*`, `real_receipt.py`; related FVS/Gate-3 tests. Shared surfaces: typed intervals, editorial decision, plan, QC and receipt. | Bounded real non-production preview is evidenced, but production export/publication and protected media require separate authority; semantic timestamps never bind cuts. Existing verifier allowlist qualification may require a tightly owned enable/repair node; scope/owner remains to resolve. Refs: FVS reconciliation; canonical contracts §4; source tree. |
| **E. Gate-1/measurement evaluation harness reimplementation** | Build a local synthetic capability/evaluation harness: capability descriptors, one-axis comparisons, pinned controls, source disjointness, label firewall, explicit omissions/failures, validity/outcome separation, artifact verifier. Accept with deterministic fixtures and verifier tests that distinguish invalid protocol from outcome. | **SOFT_DEPENDENCY** on B’s stable retrieval representation/arm identity only where the comparison uses it; otherwise **INDEPENDENT** synthetic harness work may start separately. Gate-2 workload/measurement may consume E’s frozen identity when actually needed. | New/current Gate-1 evaluation schemas, runner/evaluation/artifact-verifier code and tests; optional bounded port of `src/gate2/measure.py` and `schemas/gate2/measurement.json` after compatibility review. Shared surfaces: capability, arm/config identity, benchmark judgment and policy. | No real winner or benchmark claim follows from the single local pilot. Real provider/cloud/multimodal experiments remain deferred; do not import retained Gate controllers wholesale. Refs: bootstrap §§13–14; candidate A–D section; canonical contracts §1. |

### Suggested DAG and four-root bootstrap implication

```text
A Gate-0 Rev-18 ──soft contract dependency──> C Multi-source path
B Semantic lifecycle ──hard interface dependency──> C Multi-source path
B ──soft, use only if needed──> E Evaluation harness
B / existing FVS adapters ──soft contract dependency──> D Editorial pipeline
```

**Recommendation:** Four plausible initial lanes exist only if E is explicitly scoped to synthetic, interface-independent harness foundations: A, B, D, and E. C should be prepared as the fourth-slot packet or a later replacement and launched when B’s indexing/retrieval interface is frozen. If E requires unsettled B arm/representation identity, launch A, B, D plus one non-overlapping synthetic-enabler lane, and keep E/C queued. Root count is conditional; the code surface overlap between B and C is material. Heavy model/FFmpeg work is serialized independently of logical root concurrency.

## PENDING / NOT_OBSERVED

- **Not observed in this lane:** live GitHub/origin state; execution of any tests/verifiers; current dependency graph inferred from runtime traces; package/environment readiness; actual model availability/effective child model; exact authorization digest and current Gate-0 owner packet; protected-media state; any provider or archive execution. This is a repository-document survey only.
- **Not observed:** a canonical machine-readable Problem Catalog with IDs for the candidate roots, root-specific open Problem IDs, or whether the `real_receipt.py` verifier qualification has been remediated since its reconciliation. Report `OPEN_PROBLEM_IDS=NOT_OBSERVED`; track the allowlist qualification as a known issue requiring disposition, not as an invented ID.
- **Pending:** exact interfaces and exclusive write-path ownership for B/C/D/E; whether Gate-0’s authorized T00–T11 work conflicts with the currently assigned base; whether a narrow verifier allowlist repair should be included in D or separately enabled.
- **Pending:** capability scope for “multi-source/archive” (synthetic only, authorized developer-local, or a future broader milestone), acceptance corpus and resource budget, and whether any real-source continuation is separately authorized.
- **Pending:** whether the owner intends Gate-1 evaluation work now or after product retrieval/index interfaces settle; whether the bounded Gate-2 measurement/schema port is in scope.

## Stale / superseded evidence

- Older four-Gate, permanent-worktree and Gate-by-Gate sequencing text in `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` §§1–6 is superseded for ordinary orchestration by §0 and current portfolio protocols.
- `Video_Intelligence_Pipeline_Raporu_v1.0.md` is historical design evidence, not current architecture authority (`docs/INDEX.md`). Do not reuse its provider/model/pricing/FPS/schema/vector-store choices as settled.
- Retained Gate-1/Gate-2 controller branches and their old real-mode eligibility are not direct integration targets; see bootstrap §§13–14.
- The accepted FVS reconciliation is a bounded local-real non-production result, not Gate promotion, production readiness, broad archive quality, or provider/model authorization.

## Remaining-work, shared-contract and follow-up implications

- Freeze the initial base, current policy and model resolution before dispatch; record each root’s PARALLEL_CLASS, exclusive path domain, consumed shared contracts, prohibited scope and observable milestone acceptance.
- A and B are the cleanest parallel starts. D can run as a downstream consumer against frozen current APIs if it owns only downstream editorial/render code. E is independent only while synthetic and not changing B’s representation contract. C is downstream of B for end-to-end retrieval and should not be a simultaneous writer to B’s files.
- Make identity/provenance, evidence taxonomy, typed temporal domains, local/provider policy and CLI/config/lockfile ownership explicit before any cross-root contract change. Record an unplanned shared-surface delta and consumers rather than silently adopting a branch-local interpretation.
- Keep review/certification swarms deferred; use focused TDD, regression, deterministic verification and source/temporal/authority checks inside each execution Goal.
- Preserve `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED` and `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` from the current bootstrap handoff; do not convert missing evidence into readiness.
- **Open follow-up questions for portfolio bootstrap:** (1) Is the exact Gate-0 Revision-18 T00–T11 packet/base still valid at this anchor? (2) Can B’s API and write boundary be frozen before C starts? (3) Is D intended to generalize only synthetic/non-production behavior, or also use the separately authorized developer-local source? (4) Should E begin with synthetic protocol infrastructure now, or wait for B’s representation identity? (5) What narrow scope and owner should resolve the `real_receipt.py` verifier qualification? (6) What corpus, resource lease, and authorization would be required for future multi-source real validation?

## Problems and blocker

- `OPEN_PROBLEM_IDS=NOT_OBSERVED` (no canonical ID catalog was found in inspected current handoff/evidence; no IDs are fabricated).
- Known unresolved qualification: legacy workspace verifier flags accepted `src/vip_fvs/real_receipt.py` as unexpected; current remediation state not observed. Likely narrow repair/enabler, but milestone ownership should be decided at bootstrap.
- **Blocker:** none for this read-only survey. Candidate implementation Goals remain bounded by the existing source, Gate, provider, model, and production authority described above.

## Fact / inference / recommendation key

“Fact” items in VERIFIED reproduce repository-documented dispositions, not a new runtime verification. Candidate milestones, dependency edges, launch order and follow-up implications are explicitly survey inferences/recommendations and must be validated against exact frozen code contracts before root assignment. No hidden reasoning is included.
