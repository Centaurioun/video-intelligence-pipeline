# Packet B-TWO-CONTROLLER — synthetic rolling-frontier characterization

| field | value |
|---|---|
| packet_id | `B-TWO-CONTROLLER` |
| objective | Compare the bounded two-controller synthetic frontier with the canary |
| controller | `B` measurement owner; Controller A is represented only as a synthetic peer |
| gate/maturity | Pilot 1 / orchestration characterization |
| authorization | `AUTHORIZED` for local/synthetic fixture and receipts only |
| hard dependencies | `B-CANARY` terminal; frozen shared bindings; authorization matrix |
| shared bindings | exact SHAs recorded in parent manifest; read-only |
| exclusive write paths | `controllers/B/**` |
| resource lease | one local Python process; bounded sleeps only |
| interruption | deterministic injected checkpoint/recovery sleep |
| GREEN/regression | `python3 controllers/B/synthetic_characterization.py --mode two` |
| forbidden effects | network, archive/media, model/provider, destructive Git operations |
| handoff | immutable milestone receipt + lane memo |
| READY decision | `READY` after `B-CANARY`; all hard dependencies terminal and no overlap detected |

The synthetic peer does not claim Controller A’s implementation or Gate-0
outcome evidence. It measures only the orchestration shape requested by the
Pilot-1 characterization.
