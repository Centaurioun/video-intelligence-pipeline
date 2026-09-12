# Pilot 1 measurement table

All values below are `MEASURED` in this run unless marked otherwise.

| metric | value | evidence |
|---|---:|---|
| single-controller canary useful children | 3 | Controller B synthetic characterization |
| single-controller canary wall-clock | 0.073922 s | Controller B receipt |
| two-controller useful children | 6 | Controller B synthetic characterization |
| two-controller wall-clock to pair completion | 0.077828 s | Controller B receipt |
| ready-frontier width | 1 single / 2 pair | Controller B receipt |
| integration backlog high-water | 0 single / 1 pair | Controller B receipt |
| candidate-writer backlog | 1 | Controller B receipt |
| injected interruption recovery latency | 0.012534 s | Controller B receipt |
| stale-base/revalidation count | 0 | intake checks |
| semantic conflict count | 0 | intake checks |
| rejected/parked candidates | 0 | intake checks |
| manual interventions | 0 | run ledger |
| portfolio integration elapsed | to be recorded at closeout | closeout timing |
| certification elapsed | to be recorded at closeout | certifier receipts |

The two-controller canary completed approximately 6.4% slower wall-clock than
the one-controller comparator while processing twice the useful synthetic
children. This is an orchestration measurement, not product capability.
