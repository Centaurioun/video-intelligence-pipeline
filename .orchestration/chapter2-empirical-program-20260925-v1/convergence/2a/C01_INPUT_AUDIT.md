# Chapter 2A Convergence — C01 Input Audit

Program: `chapter2-empirical-program-20260925-v1`  
Phase: `2A_CONVERGENCE`  
Stage: `C01 — terminal-intake-input-pinning`

## Authority checked

- Launcher commit: `d3ad22e53d547c0ebb25d9c5445bd939728d9061`
- C01 prompt blob: `74bd3c4a4f52069ca7a4df3dd9259e3ddf16d806` — exact match.
- Frozen convergence anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`.
- Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`.
- Binding orchestration-plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`.
- Binding convergence-decomposition blob: `1ca7a5909e44d3d13e26a61ae635873b3e53ec6a`.

Before the first write, remote branch
`planning/chapter2-empirical-program-20260925-v1/2a-convergence`
compared **identical** to the frozen convergence anchor: ahead 0, behind 0.
The exact C01 receipt did not exist at prompt start, so this was not a duplicate execution.

Canonical `main` observed before C01 writes:
`72c71b7474968fa2dc88ecf9145489226a4cc986`.

## Sealed terminal-root verification

| Root | Remote terminal head | Remote tip check | Anchor ancestry | Handoff blob | Stage-06 receipt |
|---|---|---|---|---|---|
| P | `d8e189314736b282e2bcdb840273d1f7ad87989e` | identical | merge-base = frozen anchor; ahead 20; behind 0 | `dd37d1327948dda13ee701921f6f9352b4558e56` | `cfb93759b0d1d865c351f4d23e942c0d852eb8b7`, COMPLETE |
| Q | `67f16630a750193949f74cb64033cf810fb628f6` | identical | merge-base = frozen anchor; ahead 18; behind 0 | `9f2f32feec549cf7558f513a07a6a7f3caf31ad4` | `26b38b3d3997cee373757aed8851cf5cc8c55abf`, COMPLETE |
| R | `8adf04772d40d6dd1087deb442b7cb5a2ff82f16` | identical | merge-base = frozen anchor; ahead 11; behind 0 | `f0ed052a63d6b57b8af6ccff1342ad15a9e3d67b` | `ed9b4beaae528238aa4fa0db457ce9630996b37b`, COMPLETE |
| S | `90a624ffb43b596a71c5dfdd60deb8838f384c69` | identical | merge-base = frozen anchor; ahead 11; behind 0 | `e244a7fdc7270abdbb91582d0d74d7578b0ba6d3` | `73522f135087c84cc1af30e15695236fadbd3d6b`, COMPLETE |
| T | `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` | identical | merge-base = frozen anchor; ahead 8; behind 0 | `cd2e480612b736ceaa02491b29d41d4d4807ca9e` | `9c389c23f0b5dd396a90cb16b5f2b968de934848`, COMPLETE |

Every anchor-to-terminal diff stayed inside the root's authorized family:
the matching `.orchestration/.../goals/root-*/**` family plus exactly one of
`docs/chapter2/2a/gate0/**`, `gate1/**`, `gate2/**`, `gate3/**`, or
`common/**`.

## Terminal artifact blob verification

All 16 sealed terminal artifact blobs matched the convergence-decomposition table.

### P
- `GATE0_DIAGNOSTIC_PROTOCOL.md` → `51267178741da77464153a2cd8776c2a7abd806c`
- `GATE0_PREREGISTRATION_CONTRACT.json` → `f8fba9b6dc2035ac21c57ab0bec4ad35939d9fbe`
- `GATE0_FALSIFICATION_MATRIX.md` → `32152ecb39d2076640ee35782ccb294fefbeaea9`

### Q
- `GATE1_BENCHMARK_PROTOCOL.md` → `12f8d94719f1018537fd4e193905be448b94f2bb`
- `GATE1_TREATMENT_MATRIX.json` → `8ba7fa76b51ed1db75d6b1f9bb736ee14e3b2a79`
- `GATE1_FALSIFICATION_MATRIX.md` → `71ff72ab64ee934c7d4935348d23b8eeb35bc207`

### R
- `GATE2_SCALE_RELIABILITY_PROTOCOL.md` → `47c1266ee83408a3b0b427e2831cd8df5e1aefe7`
- `GATE2_WORKLOAD_MATRIX.json` → `ca576a9169e4d55e8ee0ab629a06134507d21118`
- `GATE2_FALSIFICATION_MATRIX.md` → `0c594b1c99a7052c84aa9494049aa6ebc60cd54e`

### S
- `GATE3_EDITORIAL_QC_PROTOCOL.md` → `88f6eb0b6a95f67b49f87ae2cba6259faf9cc55f`
- `GATE3_REVIEW_RUBRIC.json` → `80103021cb25e5fa3e7f997ae9c51b2027265b1f`
- `GATE3_FALSIFICATION_MATRIX.md` → `7473699cb4d7d0cfa8ca12f20648a48b6c08098a`

### T
- `CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md` → `08a092ea41767c68d5bf8f59978e6632c186c0e7`
- `STATISTICAL_CONVENTIONS.md` → `bd5752f48327dccbac30a582eda04f7fa19b455d`
- `EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json` → `04d6aa3a80dd18b220a719ff34a500e487b712a0`
- `CROSS_GATE_FALSIFICATION_MATRIX.md` → `97581f4426e6fc35b70902c84116950fcf49656e`

All five expected JSON terminal artifacts parsed successfully.

## Open items carried forward without adjudication

C01 performs no scientific conflict resolution. It only preserves the terminal-root open items for later convergence stages.

- P: `P-CONV-01`, `P-CONV-02`, `P-CONV-03`.
- Q: `Q-T-UNCERTAINTY-MULTIPLICITY`, `Q-T-BROADER-STUDY-ADEQUACY`,
  `Q-P-GATE0-PREREQUISITE`, `Q-R-SHARED-METHOD-SURFACE`,
  `Q-S-SHARED-METHOD-SURFACE`.
- R: `R06-CM-01` through `R06-CM-06`.
- S: `S-T-IRR-01`.
- T: no self-adjudicated sibling conflicts; Root-T explicitly states that its empty
  gate-specific list is `NOT_OBSERVED`, not evidence that cross-root conflicts are absent.

Deferred interface and prior-evidence conditions remain carried forward from the sealed
handoffs. C01 does not convert them into completed facts or blockers.

## Root-T authority separation

Root R's Stage-04 Root-T snapshot is explicitly **HISTORY_ONLY**:

- statistical conventions: `11be9f1bf0b08dab2406755ee3bc648b2c1a7afe`
- preregistration/evidence contract: `6b39f86fb5b2c18024295e8c2b001a7b5918a594`
- experiment-ID/lineage contract: `c84e13b4338a0c20e695fa8a893941bacf15cff6`
- observed stages: 01–04
- Stage-06 handoff: absent in that historical snapshot
- cross-gate falsification matrix: absent in that historical snapshot

The **CURRENT_CONVERGENCE_AUTHORITY** is terminal Root T:

- head: `a7bcb67b37e238d5c1b2d21d9004074da13d65d5`
- handoff: `cd2e480612b736ceaa02491b29d41d4d4807ca9e`
- terminal artifacts:
  `08a092ea41767c68d5bf8f59978e6632c186c0e7`,
  `bd5752f48327dccbac30a582eda04f7fa19b455d`,
  `04d6aa3a80dd18b220a719ff34a500e487b712a0`,
  `97581f4426e6fc35b70902c84116950fcf49656e`.

No stale Root-T snapshot is used as current convergence authority.

## C01 integrity disposition

- Missing terminal root artifacts: 0.
- Corrupt expected JSON artifacts: 0.
- Terminal heads mismatched: 0.
- Handoff blob mismatches: 0.
- Stage-06 receipt failures: 0.
- Unauthorized root changed paths: 0.
- Scientific conflicts adjudicated in C01: 0.
- Root history rewritten: NO.
- Provider activity: NONE.
- Model download: NONE.
- Protected-media activity: NONE.
- Scored empirical execution: NONE.
- Chapter 2B started: NO.
- Canonical-main mutation by this stage: NO.
- Force push used: NO.

The immutable machine-readable pin is
`.orchestration/chapter2-empirical-program-20260925-v1/convergence/2a/TERMINAL_INPUT_MANIFEST.json`.
