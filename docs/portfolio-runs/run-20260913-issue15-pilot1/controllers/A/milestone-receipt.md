# Controller A immutable milestone receipt

- `run_id`: `run-20260913-issue15-pilot1`
- `controller`: `A`
- `packet_id`: `A-M3-READINESS-001`
- `decision`: `READY`
- `milestone`: `A-M3-SYNTHETIC-READY`
- `PILOT_BASE_SHA`: `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` (frozen portfolio base)
- `lane_base_sha`: `abb3af7928466ab434ecbedcf2bd12a93fa4d13e`
- `candidate_sha`: `f772fc41cdeb4ec19ff2a46a0f2362d31b7172e3`
- `authorization_result`: PASS for local/synthetic documentation and static checks; all forbidden surfaces remain denied
- `evidence_classes`: `MEASURED` for local checks; `MATCHED` for carried-forward M3; `NOT_OBSERVED` for real runtime/corpus/provider/scale facts
- `contract_bindings`: all five manifest/registry bindings resolved exactly; no epoch change
- `write_scope_result`: PASS; only Controller A cone changed
- `side_effect_result`: PASS; no archive/media/model/provider/network/destructive operation performed
- `RED/GREEN/regression`: baseline-GREEN characterization; no behavior change and therefore no RED test was applicable

## Checks and observations

| command / observation | result | class |
|---|---|---|
| `git diff --check` | PASS | `MEASURED` |
| `python3 -m compileall -q src tests` | PASS | `MEASURED` |
| `bash scripts/verify-workspace.sh` | FAIL with 3 pre-existing lane/environment checks: non-main branch, reference-pack source/map integrity, prototype `.env.local` check | `MEASURED` |
| contract `git hash-object` verification | PASS for all five frozen hashes | `MEASURED` |
| carried-forward Gate-0 M3 state | `M3_SYNTHETIC_READY` | `MATCHED` |

The workspace verifier failures are not caused by this documentation-only
change and include the expected non-main lane condition. They do not alter
the readiness decision; canonical-main verification is owned by the main
agent during integration/closeout.

## Boundary statement

No real/protected archive or media was accessed. No model was downloaded or
run. No provider, cloud, or external network call was made. No later Gate,
production promotion, destructive action, or shared-contract edit occurred.
Actual Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` execution, real corpus
outcomes, model feasibility, provider behavior, and archive-scale performance
remain `NOT_OBSERVED`.
