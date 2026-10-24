# Gate 2 H3-F03 baseline reproduction at current base

Status: independent baseline, **MEASURED local synthetic observation**, not
reproducible identity and not production performance. Read-only lane; the only
repo write is this memo.

## Scope and parameters

Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.gate2-worktrees/g2-reliability-20261025`
Branch: `implementation/g2-reliability-workloads-20261025`
Base: `fe2e5352a284f0ce39012eb42f062cd3a47681e2`
Historical bundle: `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/`
(recorded at stale base `17edacbe64983ae284f09a8386377200bf538ec3`).

Frozen inputs: `jobs=4`, `stages=3`, `artifact_bytes=64`, `cost_units=5`,
`fault_position=1`, `seed=20261024`, `concurrency=1`, `repetitions=2`,
fault `after_side_effect_before_completion`; `gate2.workload.generate` timed
with `time.perf_counter_ns`; `gate2.recovery.RecoveryHarness` with the
historical in-memory adapter (state dict, completed set,
`application_attempts`, `reconcile_calls`). Bindings:
`resolve_accepted_heads(REPO_ROOT)["F01"]["sha"]`,
C04 `5d482a1016b97d663c57ad31d8bac21c19c8c799`,
E05 `e52b91d38a9f9c6651a4203eccbe59b03d908905`,
`canonical_digest` manifest digests, generation ids
`generation:h3-f03-metrics-003-<n>`, semantic space `space:h3-f03-synthetic`,
receipt `receipt:h3-f03-metrics-003-001`. Checkpoints written only under a
`/tmp` `mktemp` directory.

## Commands run

```sh
cd /Users/yusuf/Repos/video-intelligence-pipeline/.gate2-worktrees/g2-reliability-20261025
PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/g2-baseline-current-base.py > /tmp/g2-baseline-invocation-1.json
PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/g2-baseline-current-base.py > /tmp/g2-baseline-invocation-2.json
```

Throwaway script: `/tmp/g2-baseline-current-base.py`
SHA-256 `1a4aedd95ed116091e7e035705cfdb721559a53a86b9239ed29fefe80926419b`
(reconstructed from the measurement path in `experiments/gate2_evidence_rebuild.py`,
which still hashes to the historical
`evidence_rebuild_script_sha256=d8778282e319e96945efe62a4a3b118dc0655ec92dbe862717c8dac310e9a56a`).

## Host identity

- Platform: `macOS-27.0.1-arm64-arm-64bit-Mach-O` (`macOS 27.0.1`, build `26A434`)
- Machine: `arm64`
- Python: `CPython 3.14.9`
- Interpreter: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
- `peak_memory` instrument: `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss`
  after the workload (bytes on macOS; process-lifetime maximum)

## Observations, invocation 1

| Metric | Rep 1 | Rep 2 | Median |
|---|---:|---:|---:|
| `fixture_generation_wall_time` (ms) | 0.1375 | 0.128167 | 0.1328335 |
| `restart_recovery_wall_time` (ms) | 1.260791 | 1.336292 | 1.2985415 |
| `idempotent_duplicate_applications` (applications) | 1.0 | 1.0 | 1.0 |

Peak RSS: `27066368` bytes (25.8125 MiB). Fixture digest:
`9c2e44eb93bcacc7c54879b8b6ed706d2b899b8e523a7d01f10b130674ffff1b`.
Config digest: `14363dae238030d77388e045b94c8f758a56bfc2285b5749e717309143b4bcca`.

## Observations, invocation 2

| Metric | Rep 1 | Rep 2 | Median |
|---|---:|---:|---:|
| `fixture_generation_wall_time` (ms) | 0.144875 | 0.102792 | 0.1238335 |
| `restart_recovery_wall_time` (ms) | 1.004542 | 1.269291 | 1.1369165 |
| `idempotent_duplicate_applications` (applications) | 1.0 | 1.0 | 1.0 |

Peak RSS: `27066368` bytes (25.8125 MiB, same process-lifetime maximum).
Fixture digest and config digest identical to invocation 1.

Recovery transcript matched the historical trace in both invocations:
`attempts=2`, `checkpoints=7`, `reconcile_calls=2`,
`application_attempts={op:stage-0:4, op:stage-1:1, op:stage-2:1}`,
`applications={op:stage-0:1, op:stage-1:1, op:stage-2:1}`,
`pre_state_digest=e6c9b273...73e9`,
`post_state_digest=d423d75c...216d`, `crash_observed=true`.

## Comparison: historical bundle vs current-base reproduction

Historical raw JSON re-read and verified; the values quoted in the task are
exact (`[0.135, 0.101041]`, `[1.097417, 1.026208]`, `[1.0, 1.0]`).

| Metric | Historical (17edacbe) median | Current inv 1 median | Current inv 2 median | Delta inv 1 / inv 2 |
|---|---:|---:|---:|---:|
| `fixture_generation_wall_time` (ms) | 0.1180205 | 0.1328335 | 0.1238335 | +12.6% / +4.9% |
| `restart_recovery_wall_time` (ms) | 1.0618125 | 1.2985415 | 1.1369165 | +22.3% / +7.1% |
| `idempotent_duplicate_applications` (applications) | 1.0 | 1.0 | 1.0 | 0% / 0% |
| `peak_memory` (bytes) | `NOT_OBSERVED` | 27066368 | 27066368 | newly observed |

Fixture digest: historical `5f78830bf40adcec2f3336747bcdb397cc425aaa10a1e845481b80ff87254436`;
current `9c2e44eb93bcacc7c54879b8b6ed706d2b899b8e523a7d01f10b130674ffff1b`.
This is expected, not fixture-content drift: `WorkloadSpec.config_digest` salts
generation and embeds `base_sha`. Recomputing the spec with the historical
config digest `f89fe558...a7ce` reproduces exactly the historical workload
digest `94046d37...e96e` and fixture digest `5f78830b...4436`, proving the
fixture-generation code path is byte-identical for the same configuration
identity. Current config digest differs solely because `base_sha` is
`fe2e5352...`.

Historical `preregistration.json` declares `peak_memory: MEASURED`, but
`measurement.json`/`evidence.json` record both repetitions as `NOT_OBSERVED`
with `reason_code: SOURCE_UNAVAILABLE` and no carrier; the decision is `BR-7`
("one or more preregistered metric carriers are absent"). This lane measured
`ru_maxrss` directly, so the current-base figure is a new observation, not a
reproduction of a historical measurement.

## What remains unmeasured

- Throughput (jobs or stages per second); only single-operation wall times.
- Disk-space growth; the synthetic fixture is in-memory and never lands on disk.
- Artifact-to-disk execution; no real archive/media/ffmpeg/artifact writes.
- Restart integrity beyond the in-memory adapter; no SQLite tail, no durable
  journal, no process kill, no checkpoint corruption at current base.
- Real-archive reliability/scale, protected media, provider/model behavior,
  and production performance (all remain `NOT_OBSERVED`).
