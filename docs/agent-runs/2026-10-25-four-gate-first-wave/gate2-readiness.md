# Gate 2 — First-Wave Representative Workload and Measurement Design

**Scope:** G2.1.3 + G2.1.4, read-only evidence-based workload and resource readiness.  
**Baseline:** `main@f0d8d7c162cbc172c2965da477ce2d6f588d5095`.  
**Status:** `PROFILE_TEMPLATE_READY`, true archive workload and host measurements `NOT_OBSERVED`.

## Existing substrate

- `src/gate2/workload.py` blob `dcba4d5163f36a118a2095b198b4310b17f9899a` provides `WorkloadSpec`, `SyntheticStage`, `SyntheticJob`, `SyntheticFixture`, and `generate(spec)`. It supports bounded generated workload evaluation, not observed archive throughput.
- `src/gate2/faults.py` blob `a5313492798ea7701f8335b7ae17799411da3049` provides `FaultClass`, `Capability`, `InjectionResult`, `inject`.
- `src/gate2/decision.py` blob `82ff6ef81c06f3630b11c9099a65d02bfc3f409b` provides `DeficitClass`, `Disposition`, `DecisionResult`, `decide`, and guarded evidence classification.
- Gate-2 PR #137/#142 delivered synthetic convergence/errata. Their evidence is not automatically real-archive reliability, storage/restart SLAs or production permission.
- Resource policy `docs/portfolio/portfolio-v1/resource-policy-v5.yaml` controls heavy CPU/FFmpeg/MPS leases where actually authorized. Do not assume all available hosts or agents share one machine.

## Frozen *template*, no fabricated field measurements

| Field | Proposed recorded value |
|---|---|
| Corpus source count / source minutes / bytes | `NOT_OBSERVED` — requires exact permitted source inventory |
| Codec/container/stream mix, VFR prevalence | `NOT_OBSERVED`; measure rather than guess |
| Hardware/OS/RAM/disk/MPS capacity | `NOT_OBSERVED` in GitHub-only audit; capture on target host |
| Selected representation and vector dimensions | V1 executable scope exists; final Gate-1 winner `NOT_OBSERVED` |
| Cold vs warm ingest/query latency | `NOT_OBSERVED`; measure on frozen real/synthetic scenario |
| Index disk growth and peak RSS | `NOT_OBSERVED`; record during runs |
| Interruption/restart/recovery outcome | Synthetic injector exists; real workload `NOT_OBSERVED` |
| Throughput and queue saturation | `NOT_OBSERVED`; do not install queue/cache/ANN on speculation |
| Idempotence, failed attempt and rebuild receipts | Specify typed receipt fields and exact source/generation hashes before execution |

**Proposed measurement structure:** `run_id`, `attempt_id`, `scope=SYNTHETIC|AUTHORIZED_LOCAL_REAL`, `source_set_digest`, `model_space_id`, `workload_config_digest`, `host_identity/evidence_state`, `start/end`, `ingest throughput`, `p50/p95 search latency`, `peak_rss`, `index_bytes`, `interruption_event`, `recovery_identity`, `failure_class`, `rebuildable`, and `evidence_class`. **This is a planning schema, not an adopted production data format**; existing Gate-2 contract must be checked before code writes.

## Next tasks

1. **READY_READ_ONLY —** reconcile current Gate-2 workload/metric API with frozen protocol and identify exact synthetic measurement runner commands.
2. **READY_SYNTHETIC when environment is verified —** execute bounded generated workload and recovery tests with accepted work packet, capture actual timing/host environment separately from arbitrary synthetic fixture values.
3. **DEPENDENT + A —** freeze authorized V1 real workload and target host, then capture real indexing/query/restart evidence.
4. **C after observed failure —** authorize only necessary cache, checkpoint, scheduler, ANN or scale mechanics, then re-measure.

**Done condition:** workload and environment *templates* have explicit known versus unknown fields; follow-up runtime measurement remains pending. G2.1.3/4 are not marked complete because representative source/runtime facts were not supplied.
