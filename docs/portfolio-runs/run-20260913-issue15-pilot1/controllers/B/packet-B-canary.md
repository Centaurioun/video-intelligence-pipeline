# Packet B-CANARY — bounded controller characterization

| field | value |
|---|---|
| packet_id | `B-CANARY` |
| objective | Measure a bounded single-controller canary before the two-controller synthetic characterization |
| controller | `B` |
| gate/maturity | Pilot 1 / `M3_SYNTHETIC_READY` input; orchestration evidence only |
| design/plan | frozen Pilot-1 Goal and approved plan blobs |
| authorization | `AUTHORIZED` for local/synthetic fixture and receipts only |
| hard dependencies | frozen manifest, shared-contract registry, authorization matrix |
| shared bindings | exact SHAs recorded in parent manifest; read-only |
| exclusive write paths | `controllers/B/**` |
| dependency paths | parent manifest, registry, authorization matrix (read-only) |
| resource lease | one local Python process; bounded sleeps only |
| RED expectation | baseline-GREEN characterization; no product behavior change |
| GREEN/regression | `python3 controllers/B/synthetic_characterization.py --mode single` |
| forbidden effects | network, archive/media, model/provider, destructive Git operations |
| handoff | immutable milestone receipt + lane memo |
| READY decision | `READY` — all hard dependencies resolve, bindings are frozen, path lease is exclusive, and exact base is `abb3af7928466ab434ecbedcf2bd12a93fa4d13e` |

This packet is useful work on the orchestration cone; no work was created to
fill an artificial child quota.
