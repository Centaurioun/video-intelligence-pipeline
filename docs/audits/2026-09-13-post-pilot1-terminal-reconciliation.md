# Post-Pilot-1 Terminal Reconciliation

**Date:** 2026-09-13  
**Canonical main observed before reconciliation:** `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`  
**Pilot branch observed:** `pilot-1/issue15-20260913@f545d24c7cd5271319383cb2c255caaf854e3bad`  
**Terminal verdict:** `PILOT_1_NEEDS_WORK`  
**Topology disposition:** `KEEP_2_CONTROLLERS`

## Independently verified

- canonical `main` remained unchanged at `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` throughout Pilot 1;
- Pilot 1 durable evidence exists under `docs/portfolio-runs/run-20260913-issue15-pilot1/` on the pilot branch;
- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- Controller A candidate `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3` and Controller B candidate `94114153d88660e7054cf750ee30090cc3b66397` are recorded with durable receipt bindings;
- fresh recertification reviewed immutable target `da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- fresh recertifier A passed; fresh recertifier C passed within scope; fresh recertifier B returned `NEEDS_WORK`;
- no `CERTIFIED_CANDIDATE_SHA` was established;
- terminal disposition commit is `324d4464bf06263a3648c52962690caedabadfe6`;
- the pilot branch later advanced to bookkeeping head `f545d24c7cd5271319383cb2c255caaf854e3bad`; this later bookkeeping SHA is not a certified candidate.

## Remaining blocker

`B-RECERT-01`: the corrected threaded overlap measurement is not reproducible from the committed immutable Controller B fixture. `controllers/B/synthetic_characterization.py --mode two` remains sequential, while the corrected overlap result exists only as a separately recorded threaded/barrier experiment. The corrected claim therefore remains receipt-only rather than artifact-reproducible.

The Issue #15 remediation budget is exhausted. A second remediation under the same Goal is not authorized.

## Matched Pilot-1 measurements

Committed Pilot evidence records: 3 useful children for the single-controller comparator, 6 useful children for the two-controller characterization, corrected threaded rerun times of approximately `0.025204 s` versus `0.025227 s`, ready-frontier width 1 versus 2, integration backlog high-water 0 versus 1, injected recovery latency `0.012534 s`, and zero remaining stale-base or semantic conflicts after remediation.

These measurements were not re-executed by this GitHub-only reconciliation and therefore remain `MATCHED`, not newly `MEASURED` here.

## Disposition

Do not expand to three controllers. Preserve the measured topology disposition `KEEP_2_CONTROLLERS` pending closure of reproducibility.

The next step is a new bounded planning continuation, separate from Issue #15, limited to closing the Controller B concurrency-fixture reproducibility gap and defining the minimum fresh measurement/recertification needed to obtain a terminal Pilot-1 disposition. Do not rerun or redesign the whole pilot unless the new plan shows that broader replay is technically required.

No architecture rewrite is implied. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` remains current.

Real process-boundary execution, real archive/corpus outcomes, model/provider behavior, heavy local-process contention, archive-scale performance, production promotion, and canonical-main integration remain `NOT_OBSERVED`.

`POST_PILOT1_RECONCILIATION_CONFIRMS_NEEDS_WORK_KEEP_2_CONTROLLERS`
