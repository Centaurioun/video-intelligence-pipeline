# Epoch 1 — Goal C: Current Candidate Convergence Analysis V1

**Activation:** RUNNABLE_AFTER_FRESH_PREFLIGHT  
**Goal class:** Planning/report writer; PRODUCT READ-ONLY

Read first:
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/COMMON_GOAL_RUNTIME_CONTRACT_V1.md`
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/EPOCH_REFINEMENT_MATRIX_V1.md`
- `docs/surveys/remaining-work-portfolio-v1/synthesis/SURVEY_SYNTHESIS.md`
- both independent remaining-work surveys.

Use Superpowers and aggressive FLAT multi-agent parallelism.

## Mission

Produce a current, evidence-backed convergence map of the noncanonical Video Intelligence Pipeline candidate branches while Goal O and Goal G0-R proceed independently.

This Goal MUST NOT:
- implement product fixes;
- merge branches;
- mutate active execution branches;
- promote any Gate;
- choose a production baseline;
- access protected/archive media or providers/models.

Its output is planning evidence for Epoch-2 frontier recomputation.

## Planning branch

Create/reuse:

`planning/current-candidate-convergence-analysis-v1`

Base it on freshly verified canonical main.

All durable writes are reports under this planning branch only.

## Required survey targets

At minimum inventory and compare, when they still exist/currently matter:

- canonical main;
- Root I/J/K/L/M implementation candidates;
- Root N integration candidate;
- Root-O historical/cold-review/remediation/final-recert/RECERT-001 lineages;
- Gate-0 live recovery/V7 continuation;
- Gate-1 synthetic-ready candidate/receipt lineage;
- Gate-2 historical synthetic-ready/reconciliation evidence;
- Gate-3 synthetic prototype and later FVS/editorial/QC lineages;
- persistent-local-index experimental/current candidate branches;
- semantic-core and multi-source candidates;
- editorial candidates including deferred D-PROV-1/D-REALPLAN-1/D-ENV-1 where evidenced;
- current durable Problem records;
- active admin/authority branches.

Do not assume a historical candidate remains live simply because its branch exists.

## First-wave flat lanes

Use approximately 12–20 genuinely distinct read-only lanes, such as:

1. Git lineage / ancestry;
2. authority/admin state;
3. Root-O lineage;
4. Gate-0 live recovery;
5. Gate-1 lineage;
6. Gate-2 lineage;
7. Gate-3/editorial lineage;
8. semantic-core;
9. multi-source;
10. persistent index;
11. VIP-FVS;
12. temporal/evidence contracts;
13. schema/API/CLI shared contracts;
14. Problem Catalog/deferred items;
15. test/verification provenance;
16. environment/resource deviations;
17. obsolete/superseded artifacts;
18. path-overlap matrix.

Each lane writes only its unique report under:

`.orchestration/surveys/current-candidate-convergence-v1/lanes/<LANE_ID>.md`

No product/test/schema/config writes.

## Required distinctions

For every branch/candidate classify:

- LIVE_EXECUTION_INPUT
- TERMINAL_CANDIDATE
- HISTORICAL_EVIDENCE
- PRESERVATION_ONLY
- SUPERSEDED
- STALE_UNADJUDICATED
- NOT_OBSERVED

For every Problem classify:

- RESOLVED_BY_LATER_LINEAGE
- STILL_OPEN
- DEFERRED
- SUPERSEDED
- STATUS_NOT_OBSERVED

Do not upgrade uncertainty.

## Semantic convergence map

Compare more than Git path overlap.

For each materially relevant pair, record:
- textual path overlap;
- public API/interface overlap;
- schema overlap;
- temporal/evidence semantic overlap;
- source/provenance identity overlap;
- authority implications;
- test/evidence provenance;
- whether one candidate consumes a contract the other changes;
- likely convergence cost: LOW/MEDIUM/HIGH;
- proposed order or independence.

## Second-wave challenge

After first-wave synthesis, dispatch fresh challenge lanes for at least:
- stale-history errors;
- missed candidate branches;
- incorrect Problem closure;
- fake independence;
- shared-contract conflict;
- authority leakage;
- convergence-cost understatement;
- duplicate/redundant future work.

Write unique files under:

`.orchestration/surveys/current-candidate-convergence-v1/challenges/<ID>.md`

The root adjudicates against Git.

## Final artifacts

Write:

1. `docs/surveys/current-candidate-convergence-v1/CONVERGENCE_ANALYSIS.md`
2. `docs/surveys/current-candidate-convergence-v1/CANDIDATE_MATRIX.json`
3. `docs/surveys/current-candidate-convergence-v1/PROBLEM_DISPOSITION_MATRIX.json`
4. `docs/surveys/current-candidate-convergence-v1/NEXT_FRONTIER_INPUT.json`
5. `docs/surveys/current-candidate-convergence-v1/HANDOFF.json`

The next-frontier input MUST NOT itself activate Goals. It supplies evidence to Epoch 2.

## Six-cycle execution refinement

1. **Freshness:** re-fetch all candidate refs and exact heads used in conclusions.
2. **Coverage:** challenge missing branches/subsystems/Problems.
3. **Dependency:** distinguish Git overlap, semantic coupling, and real hard dependency.
4. **Authority:** distinguish live executable authority from historical candidate evidence.
5. **Convergence cost:** falsify proposed merge/reconciliation order and quantify uncertainty.
6. **Adversarial final review:** fresh challenge of every load-bearing current-frontier recommendation.

## Verification

Before success:
- JSON parses;
- `git diff --check`;
- changed paths are survey-only;
- no product/test/schema/config changes;
- remote planning branch matches local head after non-force push;
- active O/G0-R branches remain untouched by this Goal.

## Terminal

Success:

`CURRENT_CANDIDATE_CONVERGENCE_ANALYSIS_COMPLETE`

Return:
- branch/head;
- final artifact paths;
- number of first-wave/challenge lanes;
- top live candidate inputs;
- top open Problems;
- highest-risk convergence surfaces;
- exact path to `NEXT_FRONTIER_INPUT.json`.
