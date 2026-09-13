# Gate-0 Real Diagnostic Prerequisite Preflight

**Date:** 2026-09-13  
**Branch:** `planning/superpowers-orchestration-v2`  
**Scope:** non-invasive prerequisite resolution only; this is not Issue #17 activation.  
**Run:** `run-20260913-gate0-prereq-preflight`  
**Base:** `5ff21c8b68ce8af3e181656d3df77c24795e6e3d`

## Safety and authority boundary

No protected/archive media path was opened, enumerated, probed, hashed, decoded,
or otherwise accessed. No model was loaded or executed. No package, runtime,
tool, container, VM, Linux environment, or model was installed or downloaded.
No provider/cloud/API request or external network request was made. No scored
Gate-0 run, label pass, or Issue #17 tracker action occurred. Production/runtime
behavior and canonical `main` were not modified.

## Exact anchor verification

The supplied Git blob IDs were verified with `git hash-object`:

| Artifact | Expected blob | Observed blob | Result |
|---|---|---|---|
| `docs/superpowers/plans/2026-09-13-gate0-real-diagnostic-activation-readiness.md` | `0020d78f91cd50eac59acb33705453f848e86465` | `0020d78f91cd50eac59acb33705453f848e86465` | MATCHED |
| `docs/goals/issue-17-gate0-real-diagnostic-activation-goal.md` | `3664fac54dfb792153fd273e9a7de736ace75db7` | `3664fac54dfb792153fd273e9a7de736ace75db7` | MATCHED |
| `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` | `55a90e54580f116119103e4d8231f73dfc1d7f0d` | `55a90e54580f116119103e4d8231f73dfc1d7f0d` | MATCHED |

Start synchronization fetched/pruned `origin`; planning head was
`5ff21c8b68ce8af3e181656d3df77c24795e6e3d`, and `origin/main` was the supplied
`2dcea7bed61c81657e8d6372b7b7a79a8fcbf9d1`. Pre-existing untracked
`.agents/` and `video-intelligence-pipeline-prompt.md` were preserved.

## Current-host inventory

| Fact | Observation | Classification |
|---|---|---|
| OS | macOS 26.6.2, Darwin 25.6.0 | MEASURED |
| Architecture | arm64 | MEASURED |
| Installed RAM | 25,769,803,776 bytes (24 GiB); provisional 80% ceiling ≈19.2 GiB | MEASURED |
| Candidate workspace storage | 448 GiB available on `/System/Volumes/Data` and `/` | MEASURED |
| CPU | Apple M5 Pro; 15 logical and 15 physical CPUs reported | MEASURED |
| Accelerator | Apple M5 Pro 16-core GPU; Metal 4 | MEASURED |
| Shell | `/bin/zsh` | MEASURED |
| Git | `/opt/homebrew/bin/git`, version 2.55.0 | MEASURED |
| Python | `/opt/homebrew/bin/python3`, 3.14.7; `/usr/bin/python3`, 3.9.6 | MEASURED |
| Required `/usr/bin/python3.11` | absent | MEASURED |
| Required `/usr/bin/bwrap` | absent; no `bwrap` on PATH | MEASURED |
| FFmpeg/ffprobe | neither executable present | MEASURED |
| `uv` / pip | `/opt/homebrew/bin/uv` 0.12.10; `/opt/homebrew/bin/pip3` 26.2.1 | MEASURED |
| Lock/config | `requirements/gate0.lock` exists and contains only `pytest==8.3.3`; config binds `/usr/bin/python3.11` 3.11.9 and local-only bwrap | MATCHED |

No unsupported throughput, indexing duration, warm latency, or peak-RSS claim
was made from these hardware facts.

## Frozen Linux/bwrap boundary determination

The current host cannot satisfy the frozen requirement as configured. The
contract names literal `/usr/bin/bwrap`, a required `/usr/bin/python3.11` child,
`--clearenv`, network namespace denial, and a child-network sentinel. A macOS
process boundary, Metal capability, Homebrew Python, or an alternate executable
path is not equivalent. No existing local Linux environment was observed.
Therefore an already-existing eligible Linux execution environment/host is
required, subject to separate user authorization; installing or creating one is
outside this preflight.

## Model and runtime findings

`config/gate0/default.json` remains placeholder-bound (`model_identity` and
`space_id` `NOT_OBSERVED`, null weights digest, zero processor digest, dimension
0). The lock has no embedding framework or processor runtime. Standard local
Hugging Face cache namespaces were inspected by name only; none was a
verifiable Gate-0 text-to-image embedding checkpoint with processor, weights,
license, and compatible runtime. Available interpreters lack `torch`,
`transformers`, `sentence-transformers`, `open_clip`, `onnxruntime`, and PIL
metadata. No embedding adapter/model loader or `src/gate0/cli.py` is present.

Required model outcome:
`MODEL_PREREQUISITE_REQUIRES_SEPARATE_AUTHORIZATION`.

The later authorization must identify an already-local complete model/runtime,
immutable weights and processor provenance, license/notice, dimension and
preprocessing, or explicitly authorize acquisition/installation. No inference
smoke is feasible under the present evidence.

## Non-media implementation preflight

Structural evidence passed:

- `python3 scripts/verify-gate0.py --schemas` → `schemas=PASS`.
- `python3 scripts/verify-gate0.py --artifact-count 13` → `artifact_count=13`.
- `python3 scripts/verify-gate0.py --config --digests` → config digest
  `13c8dd57782fe0587861842d6f3dd85c131d2a12f99bec2ff745e7e2ecec1de6` and
  lock digest `bfe36fb15e17f245e9cd8f133e25d6939546c63d0ded7d11868b26bbd3c2e9ec`.

The plan’s claimed executable surface is not present at the reviewed head:
`scripts/gate0-run.sh`, `src/gate0/cli.py`, the T00–T11 stage modules,
source-native decoder/PTS implementation, and `docs/gate0/implementation-receipt.md`
are absent. The verifier is a minimal T01 structural bootstrap. Therefore
synthetic contract evidence is `MATCHED` only and cannot establish executable
or real-run readiness. This factual discrepancy is recorded; no authority-bearing
plan or Goal was amended.

## Resource-envelope interpretation

RAM and free storage are `MEASURED`, but the provisional peak-RSS, indexing-time,
and warm-p95 gates remain `NOT_OBSERVED`. A 60–120 minute experiment workspace
cannot be certified from free-space alone. No resource estimate was substituted
for a real/model measurement.

## Prerequisite matrix

| Prerequisite | State | Evidence source | Evidence kind | Exact next action | New authorization? |
|---|---|---|---|---|---|
| Corpus identity/local availability | REQUIRES_USER_INPUT | Frozen plan; no corpus path accessed | MATCHED | User identifies an already-local owner-approved corpus root; later discovery may inspect only under authorization | Yes |
| Corpus processing policy | REQUIRES_USER_AUTHORIZATION | v1.1.1 policy boundary; current task forbids processing | MATCHED | Owner supplies distinct DISCOVER and PROCESS decisions, scope, retention, expiry/revocation, and zero-egress policy | Yes |
| Development/evaluation split | REQUIRES_USER_INPUT | No corpus relation/session inventory | NOT_OBSERVED | User supplies corpus context; authorized inventory freezes relation components and split | Yes |
| Two independent labelers/adjudicator | REQUIRES_USER_INPUT | No named commitment | NOT_OBSERVED | User names independent labelers, adjudicator, rubric, and availability | Yes |
| Frozen query sets | REQUIRES_USER_INPUT | No real-corpus queries | NOT_OBSERVED | User supplies/freezes 24 positive + 8 absent evaluation and 8 development queries in source language | Yes |
| Local semantic model identity | BLOCKED_PREREQUISITE | Config placeholder; cache/package inspection | MEASURED + MATCHED | Identify a complete already-local compatible model, or request model acquisition authority | Yes |
| Model license | BLOCKED_PREREQUISITE | No local license/notice tied to candidate | NOT_OBSERVED | Provide locally retained license/notice and compatibility decision | Yes |
| Model weights/runtime completeness | BLOCKED_PREREQUISITE | No compatible checkpoint/framework metadata | MEASURED | Provide immutable local weights, processor, runtime, and provenance; otherwise authorize installation/download | Yes |
| Model smoke feasibility | BLOCKED_PREREQUISITE | No model/runtime; no inference run | NOT_OBSERVED | After model and host authorization, run media-free local synthetic smoke only | Yes |
| Exact Python/dependency environment | BLOCKED_PREREQUISITE | Config/lock vs host inventory | MEASURED + MATCHED | Provide eligible host with literal Python 3.11.9 and approved lock satisfaction; do not install during this task | Yes |
| Linux bwrap/child boundary | BLOCKED_PREREQUISITE | Host inventory; frozen contract | MEASURED + MATCHED | Observe literal `/usr/bin/bwrap` + `/usr/bin/python3.11` child, mounts, clearenv, net-deny, sentinel on eligible Linux host | Yes |
| Storage/RAM/compute gates | NOT_OBSERVED | Host inventory only | MEASURED | On intended host/model, measure RSS, indexing, latency, storage growth, thermal state | Yes |
| Source-native PTS/time-base probing | NOT_OBSERVED | No protected source accessed | NOT_OBSERVED | After discovery authorization, probe authorized sources with ffprobe/decoder and record typed coverage | Yes |
| Network-deny behavior | BLOCKED_PREREQUISITE | Config flags and static verifier only; no host boundary | MATCHED | Observe denied DNS/proxy/loopback/provider attempts and zero transmitted bytes inside literal sandbox | Yes |
| Artifact/verifier/runtime paths | BLOCKED_PREREQUISITE | T01 verifier/schema checks; tracked-file search | MEASURED + MATCHED | Implement/authorize the missing runtime surface, then validate exact 13-artifact real-run output | Yes |

## Verdict

`GATE0_REAL_PREFLIGHT_BLOCKED_HOST_AND_MODEL_AND_IMPLEMENTATION`

The current machine cannot satisfy the frozen Linux/bwrap boundary, and no
Gate-0-compatible local semantic model/runtime is established. The repository
also contains only the structural T01 scaffold rather than the plan’s claimed
T00–T11 executable implementation. Issue #17 remains inactive, maturity remains
`M3_SYNTHETIC_READY`, and no protected media/model download/scored run occurred.

## Durable lane evidence

Independent review memos are preserved under
`docs/agent-runs/run-20260913-gate0-prereq-preflight/lanes/` and were integrated
from isolated Luna Medium lanes. The run ledger records the base and preserved
pre-existing untracked state.
