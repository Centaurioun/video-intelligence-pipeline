# Controller B immutable milestone receipt

**Run:** `run-20260913-issue15-pilot1`  
**Controller:** `B`  
**Branch:** `agent/pilot1-controller-b`  
**PILOT_BASE_SHA:** `abb3af7928466ab434ecbedcf2bd12a93fa4d13e`  
**CANDIDATE_SHA:** `94114153d88660e7054cf750ee30090cc3b66397`  
**Write cone:** `docs/portfolio-runs/run-20260913-issue15-pilot1/controllers/B/**`

## READY and authorization

- `B-CANARY`: `READY → TERMINAL_PASS`
- `B-TWO-CONTROLLER`: `READY → TERMINAL_PASS`
- frozen shared bindings: `PASS` (read-only parent registry)
- exclusive writer ownership: `PASS`
- authorization matrix: `PASS`; only local/synthetic work was attempted
- forbidden side effects: `PASS`; no network, archive/media, model/provider, or destructive operation

## MEASURED characterization

| metric | single canary | two-controller synthetic |
|---|---:|---:|
| wall-clock seconds | 0.073922 | 0.077828 |
| useful-child count | 3 | 6 |
| ready-frontier high-water | 1 | 2 |
| writer-backlog high-water | 1 | 1 |
| integration-backlog high-water | 0 | 1 |
| injected interruption | no | yes |
| recovery latency seconds | 0.000000 | 0.012534 |

The two-controller fixture produced 6 useful synthetic child completions in
0.077828 s (77.09 useful children/s) versus 3 in 0.073922 s (40.58/s) for the
single-controller comparator. This is a synthetic orchestration measurement,
not product or archive-scale performance evidence. The small absolute timing
is host-dependent; the fixture's task count, frontier, backlog, and recovery
events are the durable characterization facts.

## Handoff fields

| field | value |
|---|---|
| candidate base | `PILOT_BASE_SHA` above |
| candidate SHA | `94114153d88660e7054cf750ee30090cc3b66397` |
| shared-contract bindings | frozen parent registry; no changes |
| maturity | orchestration characterization complete; no Gate-0 outcome claim |
| authorization blockers | none |
| durable memo | `controllers/B/lane-memo.md` |
| terminal verdict | `CONTROLLER_B_MILESTONE_ACCEPTED` |

Real/protected archive behavior, model feasibility, provider behavior, heavy
local-process contention, and `/usr/bin/bwrap` + `/usr/bin/python3.11` remain
`NOT_OBSERVED`.
