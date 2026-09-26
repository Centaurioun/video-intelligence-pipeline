# Coverage challenge — missing subsystems, current-state joins, and DAG effects

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=coverage_gap`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (memo-only write)
- `STATUS=COMPLETE_READ_ONLY`
- `BLOCKER=NONE_FOR_SURVEY`

## Scope and evidence

Consumed every first-wave Codex lane memo under `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/` (18 reports). Independent ChatGPT survey material was not inspected. Checked repository paths selectively against `docs/INDEX.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`, the Root-H implementation plan, current `src/`, `tests/`, and `schemas/` path inventories. No commands, tests, media, network, provider, model, or cloud operations were run. Repository code/docs cited below are observations at the frozen base; historical status statements remain attributed to their records.

## Coverage findings

### 1. Current Root-G/H work is not joined to the proposed capability DAG

**Verified:** HEAD `72c71b7` includes Root-G and Root-H plan/spec/source/test changes, including `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, `scripts/verify-workspace.sh`, and associated tests (also recorded in `authority_handoff.md`). The frozen Root-G plan names `D-PROV-1` and `D-REALPLAN-1`; the Root-H plan is a bounded verifier/source-authorization implementation. `editorial_pipeline.md` explicitly leaves Root-G Problem dispositions `NOT_OBSERVED`; `test_matrix.md` says current-base behavior/results are not established.

**Gap:** The proposed roots describe broad future capabilities A–E but do not include a small, explicit *current-branch reconciliation* node that binds Root-G/H specs, plans, changed paths, owner authority, terminal receipts, and Problem dispositions to HEAD. The old bootstrap's “no substantive product Goal has started” is superseded by the checked-in work, while this survey has no exact terminal Root-G/H handoff/receipt tying all design-time Problems to closure. Treating the old candidates as fresh work risks redoing completed code; treating source presence as closure risks false-green status.

**DAG effect (inference):** Add a read-only `R0: current-head reconciliation` prerequisite to any candidate selection. It resolves whether `D-PROV-1`, `D-REALPLAN-1`, and Root-H scope are closed, still open, or superseded and records exact candidate/receipt SHAs. It should precede overlapping VIP-FVS editorial, verifier, or source-authorization writers. This is a survey/reconciliation task, not new product implementation authority.

### 2. Gate-0 Rev18 cannot be assumed READY at this portfolio base

**Verified:** `problems.md` found a separate owner implementation authorization for V7 Tasks 1–16 at base `bd8ddce2...`; the portfolio base here is `72c71b7...`. `gate0.md` reports T00–T11 as synthetic-ready/closed and no currently activated implementation goal. Gate-0 Rev18 has narrower no-install/no-download limits. The AGENTS erratum grant is narrow and does not authorize real-archive or later-gate work.

**Gap:** The DAG memo calls Gate-0 Rev18 a possible initial root, while the problem memo says implementation progress at the authorized base is `NOT_OBSERVED`; no receipt or current execution branch was identified. The exact authorized start base is older than this survey anchor. The packet/authority relationship to the current base has not been resolved here.

**DAG effect (inference):** Keep `A/Gate-0` as `CONDITIONAL_NOT_READY` until the owner packet, start SHA, implementation ledger, and any allowed continuation/rebase relationship are reconciled. Do not schedule it from the generic Gate-0 candidate label alone. If already completed on its exact task branch, mark the capability complete at that branch and preserve its receipt; if not, require an authorized exact-base continuation decision.

### 3. Root-O is a separate, more recent load-bearing blocker omitted by the broad product roots

**Verified from first-wave records:** `root_o_state.md`, `git_lineage.md`, and `alternative_designs.md` identify `PROB-ROOT-O-RECERT-001`: direct `prepare_real_source` entry bypasses required owner-envelope/selected-stream checks on the reviewed subject. The subsequent remediation attempt `30ba5837...` is `BLOCKED_ENVIRONMENT`, has no implementation candidate, and records behavioral RED as `NOT_OBSERVED`; a remote-tracking delta `13e42a16...` adds tests whose authority and target candidate are unresolved. Its task-specific Python 3.11.9/no-substitution constraint is not overridden by general routine-dependency policy. These are branch/run findings and do not prove a current-main defect disposition.

**Gap:** Candidate roots B–E do not represent this current Root-O state, and the first-wave DAG's Root-O recommendation is not reconciled with Root-G/H current-main work or candidate A's Gate-0 scope. Without a state join, the portfolio could either ignore the latest reported load-bearing issue or incorrectly treat an execution-branch finding as accepted mainline state.

**DAG effect (inference):** Add a distinct `R1: Root-O authority/runtime/test-delta adjudication` node after `R0`. It must resolve exact branch/candidate and authority before any repair; if authorized and runtime constraint is satisfied, a single-owner `R2` direct-service envelope repair precedes exact-candidate verification/recertification. Otherwise park those descendants. This does not authorize the repair itself. Do not merge this writer with Gate-0, Gate-2, or editorial work.

### 4. Gate-2 and formal Problem coverage are documentation dependencies, not ready executable roots

**Verified:** `problems.md` lists Gate-2 `DEP-1,2,3,4,5,6,7,9,10` as parked and `DEP-8` resolved only for synthetic artifacts; C-1…C-10 are queued, unauthorized hardening. It says detailed Gate-local records are absent from this checkout and `NOT_OBSERVED`. Selective file inventory confirms there is no `src/gate2/` or `schemas/gate2/` implementation tree at this base. `shared_contracts.md` and `portfolio_dag.md` mention only a possible bounded measurement/schema port from retained controller sources.

**Gap:** The portfolio DAG describes Gate-2 via possible E-harness/measurement work without the dependency catalog, current owner direction, or an inspected implementation/compatibility target. Likewise, survey reports use several Problem namespaces (`D-*`, `PROB-ROOT-O-*`, `DEP-*`) with different persistence locations/status meanings; no unified current catalog ties them to the checked-out candidate roots.

**DAG effect (inference):** Gate-2 is `PARKED_UNTIL_CONTROLLER_EVIDENCE_AND_OWNER_DIRECTION`, not an executable node. A read-only retrieval of its authoritative controller dependency records may be included in `R0` if reachable from already-local refs; do not infer or recreate a Gate-2 implementation from absent paths. Preserve each Problem namespace and source; create no synthetic IDs in this challenge memo.

### 5. Mission-level multi-source and evaluation capabilities remain hypotheses with unclosed contracts

**Verified:** `inventory_archive.md` finds one-occurrence-at-a-time inventory/probe seams and no observed archive root, source census, multi-source walk, incremental/resume product service, or archive-scale validation. `semantic_index.md` finds bounded persistent-index experiments, not a settled product persistence/index contract. `gate1.md` and `vip_fvs.md` keep Gate-1 real comparison and any real-source continuation behind distinct receipts/authorization. Current source/test tree has Gate-0, Gate-3, and VIP-FVS packages; no root-level product runtime manifest was identified by `shared_contracts.md`.

**Gap:** Candidates B/C/E are plausible capability hypotheses, but their interfaces, write boundaries, product persistence contract, corpus, acceptance criteria, and predecessor receipts are not frozen. The bootstrap correctly labels candidates provisional; the DAG table can nevertheless be misread as implementation-ready. There is also no current machine-readable cross-root Problem/receipt index in the surveyed checkout.

**DAG effect (inference):** Keep semantic lifecycle `B`, multi-source path `C`, and evaluation harness `E` as `UNFROZEN_CANDIDATES`. Before any implementation packets, reconcile current receipts and freeze the identity/index/query/arm interfaces and synthetic acceptance fixtures. `C` remains downstream of B for retrieval and must not share B's writer paths. Real corpus/provider/model execution remains outside the current authorization. This challenge does not establish that these capabilities are required by the owner.

### 6. Editorial production and archive operations are explicitly deferred boundaries, not uncovered READY backlog

**Verified:** `editorial_pipeline.md` documents a bounded synthetic/local non-production chain and notes no evidence for production renderer/export, human-principal authority, broad editorial quality, audiovisual QC, timeline interchange, or archive scale. `inventory_archive.md`, `vip_fvs.md`, and `gate3.md` record archive/protected media, new model/provider execution, and Gate-3 continuation as unauthorized or owner-direction gated. Gate-3 is parked at the functional finish line.

**Gap classification:** These are real capability absences, but not omissions that should be promoted to the current execution DAG absent fresh owner scope/authority. In particular, production render/export, archive indexing, and visual/audio quality are not implied by FVS completion.

**DAG effect:** Keep them in a deferred capability register with explicit authorization/owner-decision dependencies; do not put them on the READY frontier.

## Problem/receipt coverage reconciliation

- **Explicit open in Root-O records:** `PROB-ROOT-O-RECERT-001` (latest cited blocker); `PROB-ROOT-O-012` and `PROB-ROOT-O-001` have candidate fixes but final disposition is not observed; `PROB-ROOT-O-007` is excluded/deferred. `PROB-ROOT-O-002` has accepted remediation/ratification in the cited record.
- **Root-G design-time IDs whose HEAD disposition is not observed in the survey records:** `D-PROV-1`, `D-REALPLAN-1`.
- **Gate-2 parked dependencies:** `DEP-1`–`DEP-7`, `DEP-9`, `DEP-10`; `DEP-8` is synthetic-scope resolved only. Detailed records unavailable in this checkout's inspected paths.
- **Other lane findings:** `test_matrix.md` notes possible verifier/test-coverage gaps but opens no formal Problem; `vip_fvs.md` records the legacy `real_receipt.py` source-allowlist qualification without a durable Problem ID. These must stay candidate findings until tied to a current assertion and owner disposition.
- **Inference:** Do not collapse those namespaces into one “open Problem count.” First-wave reports differ because some inspect the frozen mainline files while Root-O memos inspect execution refs; those are complementary state scopes, not necessarily contradictory claims.

## Recommended DAG correction (inference)

```text
R0 current-HEAD / receipt / authority reconciliation
├── R1 Root-O authority, runtime, and test-delta adjudication
│   └── R2 (conditional) direct-service repair -> candidate-bound verification/recertification
├── A Gate-0 Rev18 (conditional on exact authorized-base continuation)
├── G/H closure disposition (after R0; no duplicate implementation by default)
└── parked until owner/dependency evidence:
    Gate-1 real comparison, Gate-2 real outcome/measurement, Gate-3 continuation,
    production export, broad archive indexing, provider/model work

Unfrozen optional candidates after R0 and explicit packet freeze:
B semantic/index lifecycle -> C multi-source retrieval
B or existing frozen adapter -> E synthetic evaluation harness
D editorial generalization only after Root-G disposition and authority contract freeze
```

This is a coverage challenge, not the final portfolio selection. Root `R0` is an evidence/authority join; it creates no product-write authority. Independent substantive work should be dispatched only after the scheduler verifies exact branch/base/status and exclusive-path ownership, then resolves stale/candidate boundaries and receipt/test references. If the portfolio's owner-directed goal differs, preserve these findings and replace the DAG explicitly rather than treating this recommendation as authority.

## Open Problem IDs / blocker

No Problem was created by this read-only challenge. Open or unresolved IDs observed in surveyed durable records: `PROB-ROOT-O-RECERT-001`, `PROB-ROOT-O-012` (final disposition not observed), `PROB-ROOT-O-001` (final disposition not observed), `PROB-ROOT-O-007` (excluded/deferred), `D-PROV-1`, `D-REALPLAN-1` (current disposition not observed), and Gate-2 `DEP-1`–`DEP-7`, `DEP-9`, `DEP-10` (parked; details absent here). `DEP-8` is synthetic-scope resolved only. `PROB-ROOT-O-002` is recorded as accepted/ratified and is not proposed as open.

`BLOCKER=NONE_FOR_SURVEY`. Candidate portfolio implementation readiness is not established: current Root-G/H terminal joins, Gate-0 exact-base continuation, Root-O task authority/runtime/test-delta adjudication, and Gate-2 controller detail remain `NOT_OBSERVED` or conditional as specified above.
