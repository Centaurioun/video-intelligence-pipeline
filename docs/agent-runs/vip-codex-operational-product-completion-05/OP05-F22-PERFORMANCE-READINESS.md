# OP05-F22 Performance Readiness

**Disposition:** `PREPARATION_COMPLETE_WITH_BOUNDED_RESOURCE_MONITOR`
**Candidate:** branch `codex/op05-f22-performance-readiness`
**Base:** `6d8290d5e291b72699603986a6c086088301535a`
**Base tree:** `1057b22a88f937c4bfac13a9b30e06aaa0b82741`
**Scope:** model-free generated fixtures only. No real media, model, MPS, provider, archive, network, or production workload.

## Existing evidence and instrumentation

The candidate already contains `scripts/vip_prep/f22_bounded_generated_prep.py` and its preserved result at `docs/agent-runs/vip-antigravity-product-completion-03/m6-prep/F22_GENERATED_MEASUREMENT_PREP.json`. The script generates three 64x48 clips (5 seconds total) in a temporary directory and uses `fake_runtime()`. It records build duration, five index-open/retrieval samples with p50/p95/min/max, one interruption and resume duration, committed-row counts, and recovery counters. Result parity is checked against the engine query.

The preserved result reports a 293.7598 ms build, five combined open/retrieval samples (p50 5.0643 ms, p95 5.2565 ms, max 5.2957 ms), one interrupted run (210.7661 ms), and one resume (222.0483 ms). Recovery counters are 2 reused/prior-complete, 1 reindexed on resume, and 1 disconnected failure. These figures belong to that recorded run and runtime; they are not a new run or a performance guarantee.

The existing output captures one RSS sample after the recovery exercise (40,239,104 bytes in the preserved result), but does not capture peak RSS or per-phase memory. It does not record disk footprint, tool versions/identities, machine identity, or a reproducible cold-versus-warm benchmark distinction. The five fresh query handles are called “cold index-open” in the script, but OS caches are uncontrolled; they do not establish cold-disk behavior. The timings therefore remain narrow generated-fixture observations.

The demonstrated RSS/disk gap is addressed by the standalone `scripts/vip_benchmarks/op05_f22_resource_monitor.py`. The monitor caps runs at five iterations, has a 60-second default and 300-second maximum timeout, caps sampling interval at 1000 ms, and never sleeps past its deadline. On POSIX it signals the isolated process group even if the leader has exited, then escalates after a grace period; on non-POSIX it guarantees cleanup of only the direct child. Its serialized command accurately shows wrapper options and uses placeholders for local paths. The disk walk rejects symlinks and sums regular-file logical lengths, not allocated blocks. RSS and disk remain sampled high-water observations: short peaks can be missed, descendant-process RSS is excluded, and disk allocation is not measured.

## Interrupted monitor attempt

A parent attempt of the five-iteration monitor using the existing Python/ffmpeg environment remained running without emitting a result after approximately 41 seconds. The parent sent SIGTERM to the owned PIDs `40654` and `40662`; no result was saved. This attempt is `INCOMPLETE`, provides no performance/resource measurement, and its root cause is `NOT_OBSERVED`. The exact executable path and output destination of that attempted command were not present in the handoff, so they are not reconstructed here. Its command form was the five-iteration procedure below. The harness must not be rerun until this corrected monitor is reviewed.

During a bounds-test attempt, the timeout upper-bound check had not yet been implemented, so `timeout_seconds=301` was accepted and started the generated harness. The exact command was `<existing-project-python> -m pytest -q tests/scripts/test_op05_f22_resource_monitor.py`; the test process was interrupted after 73.63 seconds with no result saved. This is also `INCOMPLETE`, not a benchmark result. This incident is why the timing ceiling is now validated before subprocess creation. No further generated-harness attempt has been made.

## Procedure for reusing the existing generated harness

Do not rerun the already preserved valid measurement merely to recreate it. If a separately authorized resource-instrumented run is needed, use the monitor and keep the workload bounded:

```bash
PYTHONPATH=src:experiments:scripts VIP_REQUIRE_FFMPEG=1 \
  .venv/bin/python scripts/vip_benchmarks/op05_f22_resource_monitor.py \
  --iterations 5 \
  --interval-ms 10 \
  --timeout-seconds 60 \
  --json-out <new-run-directory>/OP05_F22_RESOURCE_MONITOR.json
```

The harness creates and removes its own temporary clips and index. It uses `ffmpeg` and the explicit deterministic fake embedder. Keep each JSON result immutable and attach the exact candidate SHA, command, Python/platform, ffmpeg and ffprobe identities, and environment to any future run record. Preserve per-iteration samples; summarize only from those raw observations. Report cold process/setup, index open, retrieval, and warm repeated retrieval separately if those phases are actually run. Do not describe a run as cold-disk unless cache state is controlled.

## Resource-monitoring status

Peak RSS and disk footprint are `NOT_OBSERVED` in the preserved F22 result. Do not infer them from the single RSS sample or from expected file sizes. The wrapper can capture sampled child RSS and temporary-tree logical bytes for a distinct reviewed run; it does not retroactively change the preserved result. Record generated index bytes separately from fixture and temporary-storage bytes in any subsequent interpretation.

## Boundaries and coverage

- `docs/benchmarks/siglip-three-way/B08_PERFORMANCE_AND_RESOURCE_PROTOCOL.md` governs comparative candidate measurements. This F22 run is not a B08 comparison and does not meet its equal-envelope or repeated-candidate requirements.
- Existing F21 integration coverage in `tests/vip_fvs/integration/test_multi_source_recovery.py` exercises interruption, blocked partial serving, resume, and exact recovery counters with generated fixtures. It is correctness coverage, not a performance/resource measurement.
- No VB23 packet was found in the candidate's tracked docs or agent-run paths during the targeted search; its requirements are therefore `NOT_OBSERVED` here.
- The F22 generated timing says nothing about real EmbeddingGemma-2, MPS, real-media decoding, concurrency/stress behavior, archive-scale performance, or production readiness. No full-archive extrapolation is made.

## Verification

The assigned worktree began clean on the exact base SHA/tree. Focused monitor tests cover timing bounds/deadline sleep, symlink rejection, command accuracy/privacy, RSS parsing, and child cleanup on timeout or monitor error, including a POSIX descendant surviving its leader; `11 passed in 2.18s` on the existing Python 3.13 project environment. The preserved F22 measurement was not rerun. Both generated-harness attempts recorded above are incomplete and are not monitor workload passes. The corrected uncommitted candidate is ready for independent read-only review; a review request was sent to the coordinating thread.
