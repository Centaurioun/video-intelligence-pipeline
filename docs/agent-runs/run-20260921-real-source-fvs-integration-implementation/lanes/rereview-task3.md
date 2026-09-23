# Task 3 re-review — bounded real-source preparation service

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=rereview-task3
task=Re-review Task 3 blocker remediation after fix e6a177a1
effective_model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-rereview-task3/video-intelligence-pipeline
branch=detached-state
base_sha=d19908380d2fd33ecb629b2bf7666f424473216a
reviewed_prior_head=51fb24aa
fix_commit=e6a177a1
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/rereview-task3.md

## Scope and evidence

Reviewed the Task 3 remediation in `src/vip_fvs/real_source_service.py`, the
measured probe boundary in `src/vip_fvs/real_source_probe.py`, and the local
semantic adapter in `src/vip_fvs/local_semantic.py`. No real/archive media,
model download, provider request, network request, or dependency installation
was performed.

The three prior blockers are addressed in the service code:

- `RealSourceRequest.probe_executable` and `probe_runner` are forwarded as
  `executable=` and `runner=` to `probe_real_source`; the probe retains its
  explicit-path and `shell=False` boundary.
- The fabricated `0..1` source-PTS interval and `_fallback_candidate` are
  removed. `_source_pts_interval` requires the hit PTS to be an explicitly
  observed integer member and uses the next observed tick as the half-open
  endpoint.
- Retrieval/index exceptions become `SEMANTIC_RETRIEVAL_FAILED`, and empty
  retrieval becomes `NO_SEMANTIC_MATCH`; neither produces a `MATCHED` fallback.

## Residual finding

### 🔴 Blocker — production probe does not measure PTS required by the service

`src/vip_fvs/real_source_probe.py:155` invokes ffprobe with only
`-show_streams -show_format`. That payload establishes stream identity and
timebase but does not include frame or packet PTS. The service's new
`_observed_pts()` function only reads `pts_ticks`, `frames[*].pts`, or
`packets[*].pts`; those fields are absent from the production probe output.

Therefore an ordinary unmocked real-source invocation can forward the
executable and complete retrieval, but then always refuses at
`_source_pts_interval()` with `SOURCE_PTS_NOT_OBSERVED` instead of publishing
the intended measured bundle. The added integration test injects a
`RealSourceProbeBinding` containing `pts_ticks=[40, 80]`, so it proves the
interval derivation but not that the production measurement populates the
required evidence. This is fail-closed and avoids fabricated timing, but the
real-source preparation path remains non-executable for successful preparation.

**Suggestion:** extend the measured probe contract to collect the selected
video stream's frame/packet PTS (with explicit stream selection and the same
source-integrity checks), or introduce a separately measured PTS artifact and
bind it to the probe digest. Add an integration/unit seam that exercises the
actual probe command shape and verifies the observed PTS evidence reaches the
service. Preserve refusal on missing, malformed, non-monotone, or ambiguous
PTS rather than synthesizing endpoints.

## Verification

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q` — PASS (27 tests).
- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/adversarial/test_temporal_authority.py -q` — PASS (28 tests).
- `git diff --check` — PASS.
- Static review confirmed the production argv is `[-show_streams, -show_format]` and no `-show_frames`, `-show_packets`, or equivalent PTS extraction is present.

## Verdict

`NEEDS_WORK` — the three original blockers are materially remediated and the
focused suites pass, but the production probe does not supply the measured PTS
evidence now required by the service, so successful real-source preparation is
still impossible without an injected probe binding.

## Handoff

status=COMPLETE
run_lane=run-20260921-real-source-fvs-integration-implementation/rereview-task3
base_sha=d19908380d2fd33ecb629b2bf7666f424473216a
head_sha=d19908380d2fd33ecb629b2bf7666f424473216a
memo_path=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/rereview-task3.md
verdict=NEEDS_WORK
blockers=production ffprobe invocation omits frame/packet PTS evidence required by _source_pts_interval
details_persisted=YES
