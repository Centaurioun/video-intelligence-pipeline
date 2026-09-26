# Remaining-work survey — Problems and blockers

- Portfolio: `remaining-work-portfolio-v1`
- Goal: `codex-remaining-work-survey-v1`
- Lane: `problems`
- Survey base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Survey head: `72c71b7474968fa2dc88ecf9145489226a4cc986` (report-only working tree change)
- Scope: durable Problem Catalogs, open blocker/deferred-work records, dependency impact. Read-only except this assigned report.

## Question

Which durable Problem IDs and blocker/deferred records are currently open, what states/evidence locations are recorded, and how do they affect the remaining-work DAG and candidate Goals?

## Inspected refs/files

- `AGENTS.md` (workspace bounds and authority; especially §§14, 17, 21–30, 37–58).
- `docs/INDEX.md` (repository reading order and authority hierarchy).
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (current-state override, Gate 0–3 frontiers, Gate-2 dependency IDs, historical/stale labels).
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` (per-Gate frontiers and dependency summary).
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §9 (Problem Catalog requirements and bounded remediation; no concrete Problem ID catalog there).
- `docs/agent-runs/run-20260923-gate0-rev18-plan-v7-final-review-v1/owner-final-implementation-plan-approval.md`.
- `docs/agent-runs/run-20260923-gate0-rev18-implementation-authorization-v1/owner-implementation-authorization.md`.
- Targeted `rg --files` and `rg` searches across `docs/portfolio`, `docs/project`, `docs/agent-runs`, `docs/audits`; no dedicated current Problem Catalog or dependency ledger file was found in this checkout. Gate-local controller state is cited by the handoff but not present under `docs/gates/` here.

## VERIFIED

- **Fact:** The current mutable handoff is dated 2026-09-24 and explicitly states the execution-first policy; it says Problems are expected to use bounded remediation and durable records. Source: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §§0, 3 and `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §9.
- **Fact:** No concrete durable Problem Catalog entries or `PROB-*` IDs were found in the inspected repo files. This is a bounded search result, not proof no such record exists in an uninspected controller repository/ref or untracked workspace state.
- **Fact:** The current handoff lists Gate-2 real-outcome blockers `DEP-1`, `DEP-5`, `DEP-6`, `DEP-9`; related parked Gate-0 remediation dependencies `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10`; and real-outcome protocol bound `DEP-7`. It records all as parked in Gate-local state. `DEP-8` is `RESOLVED` only for the synthetic Gate-2 artifact surface. Evidence location: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §4, Gate 2; repeated in §9 of `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`.
- **Fact:** Gate-1 real benchmark/winner work is `PARKED_UPSTREAM_DEPENDENCY` pending an exact validity-bearing Gate-0 terminal milestone/receipt SHA, followed by new authorization. Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8` is explicitly not an acceptable prerequisite. Evidence: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §4, Gate 1; `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` §§9–10.
- **Fact:** Gate-2 is `M3_SYNTHETIC_READY`, but real workload measurement and M4 are not authorized/ready. `C-1`…`C-10` are `QUEUED_NON_BLOCKING_HARDENING`, unexecuted and unauthorized. Evidence: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §4, Gate 2, and §8.
- **Fact:** Gate-3 local synthetic functional prototype is independently accepted at code SHA `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`, with evidence head `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`; current frontier is `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` / `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`. Its deferred-hardening marker is `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`; static-security record remains `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`. New owner direction is required to continue. Evidence: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §§4, 9; `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` Gate 3 entry.
- **Fact:** Gate-0 V7 plan approval and separate implementation authorization both exist. Approved plan blob `aad90adfedd616eee25b8302ce4f937130462bd6`, implementation base `bd8ddce2eb024d927b2c8715d8545105479ae01c`; authorized tasks are V7 Tasks 1–16 only. Profile-freeze measurement, dependency provisioning/download, `otool`/`file`/host scan, build/sign, Generation B, live Stage B, provider/model/network, protected media, Gate promotion, and canonical-main mutation are explicitly not authorized. Evidence: the two owner decision files listed above.

## PENDING / NOT_OBSERVED

- **NOT_OBSERVED:** Current contents and exact per-ID states of Gate-local dependency records for `DEP-1`…`DEP-10`; handoff points to “Gate-local state” but those controller records are not in this checkout. Do not infer status detail beyond the explicit project handoff statements.
- **NOT_OBSERVED:** Whether any new Problem records were created after the 2026-09-24 mutable handoff or in separate controller repositories/refs; no network or independent ChatGPT survey path was inspected under this lane's restriction.
- **NOT_OBSERVED:** Gate-0 V7 implementation progress at the authorized base/branch; owner authorization establishes scope, not that implementation started or completed. No task ledger/implementation receipt for this Goal was inspected.
- **NOT_OBSERVED:** Whether deferred Gate-3 static-security status is still an actionable blocker for any future owner-directed scope; the handoff says stop at the functional finish line and forbids further campaign absent new direction.

## Stale / superseded records

- **Superseded:** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §8–9 (and repeated in `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`) says Gate-0 is awaiting owner approval of the revised C² plan and Phase A is unauthorized. This is stale relative to the later dated 2026-09-23 approval and separate implementation-authorization records. The later records authorize Tasks 1–16 from exact base `bd8ddce2...` subject to explicit exclusions. Preserve the old text as reconciliation history; do not use it as current Gate-0 authorization state.
- **Historical only:** Gate-0 snapshot `0ed4ae84...`, Gate-1/Gate-2 controller refs recorded in the 2026-09-15 reconciliation section, and Gate-3 older plan-remediation frontier are dated snapshots, not independently refreshed live refs. Current handoff explicitly labels these historical/snapshot context.
- **Historical lane blockers:** older run memos with `BLOCKERS` or `NEEDS_WORK` are evidence at their cited candidate SHA and do not establish current open Problems without a current-state linkage. In particular, do not reopen prior FVS/preview/local-semantic lane defects merely because old memos remain in `docs/agent-runs/`.

## Remaining-work, shared-contract, dependency, and parallelism implications

- **Inference:** Gate 1 real benchmarking depends on a valid Gate-0 terminal receipt, then separate real-benchmark authorization. It can remain parked independently while authorized Gate-0 plan implementation proceeds; no benchmark work should be represented as READY.
- **Inference:** Gate 2 real-outcome work has a larger dependency set: `DEP-1`, `DEP-5`, `DEP-6`, `DEP-9`, plus `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10`, `DEP-7`. Exact edges/details need the Gate-2 dependency catalog before constructing executable tasks. `DEP-8` is closed only for synthetic artifacts and must not be mistaken for real-outcome closure.
- **Inference:** Gate 3 contributes no current executable product work under the handoff; owner direction is its gate. The deferred-hardening marker is a deliberate stop-line, not a READY queue.
- **Recommendation:** Main scheduler should classify only tasks inside the exact Gate-0 V7 authority as potentially READY and must inspect the implementation Goal's file-backed ledger/current branch state before dispatching. Keep Gate 1/2 parked and Gate 3 stopped. Parallel research/plan-only tasks can be considered if genuinely independent and explicitly authorized; no child should edit shared Gate contracts or canonical main based on this survey.
- **Recommendation:** Before promoting any Gate-2 dependency into a scheduler DAG, obtain/read its authoritative Gate-local dependency ledger and bind precise prerequisite artifact/receipt SHAs. Current project handoff supports a high-level park state, not executable dependency closure.

## Open Problem IDs

- Dedicated Problem Catalog IDs: **none observed** in inspected files.
- Explicit dependency blocker IDs named by current handoff: `DEP-1`, `DEP-2`, `DEP-3`, `DEP-4`, `DEP-5`, `DEP-6`, `DEP-7`, `DEP-9`, `DEP-10` (parked; per-ID definitions/status details reside in unavailable Gate-local state, except the summaries stated above).
- Explicitly resolved scope-limited dependency: `DEP-8` (`RESOLVED` for synthetic Gate-2 artifact surface only).
- Non-ID deferred marker: `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` (Gate-3); do not reinterpret as authorization to continue.
- Gate-2 queued work: `C-1`…`C-10`, `QUEUED_NON_BLOCKING_HARDENING`, not executed/authorized.

## Follow-up questions for root

1. Can the root resolve/read the Gate-2 controller ref `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d` and locate the exact dependency records for `DEP-1`…`DEP-10`?
2. Is there a current Gate-0 V7 execution branch/ledger and implementation receipt newer than the owner-authorization record, and what is its exact HEAD/status?
3. Should an aggregate machine-readable Problem Catalog be created in this portfolio Goal, or is the intended durable source distributed among Goal-local ledgers and Gate controller records?

## Blocker

No blocker to this bounded survey/report. For this lane, authoritative per-ID dependency detail is `NOT_OBSERVED` because the referenced Gate-local state is absent from the inspected checkout.

## Evidence vs inference vs recommendation

Statements are tagged in their sections. This report makes no product-state or Gate-promotion claim beyond the cited repository records and does not equate historical lane blocker text with a current open Problem.
