# Pilot 1 measurement table

All values below are `MEASURED` in this run unless marked otherwise.

| metric | value | evidence |
|---|---:|---|
| single-controller canary useful children | 3 | Controller B synthetic characterization |
| single-controller canary wall-clock | 0.073922 s (original comparator); 0.025204 s concurrent rerun | Controller B receipt and remediation-1 |
| two-controller useful children | 6 | Controller B synthetic characterization |
| two-controller wall-clock to pair completion | 0.077828 s (original sequential fixture); 0.025227 s concurrent rerun | Controller B receipt and remediation-1 |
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

The original sequential fixture is superseded for concurrency claims. The
corrected synchronized fixture observed overlap and completed 6 useful
synthetic children in 0.025227 s versus 3 in 0.025204 s; this is effectively
equal wall-clock at this host, with twice the useful work. This is an
orchestration measurement, not product capability.
