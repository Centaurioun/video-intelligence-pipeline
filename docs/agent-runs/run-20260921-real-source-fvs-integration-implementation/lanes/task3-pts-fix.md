# Task 3 residual PTS-measurement fix

run_id=run-20260921-real-source-fvs-integration-implementation  
lane_id=task3-pts-fix  
task=Extend the measured real-source ffprobe boundary with observed frame/packet PTS required by source-native refinement.  
effective_model=gpt-5.6-luna  
reasoning=medium  
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline  
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task3-pts-fix  
base_sha=f5976c9e  
write_mode=CANDIDATE_WRITE  
allowed_write_paths=src/vip_fvs/real_source_probe.py,src/vip_fvs/real_source_service.py,tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py,tests/vip_fvs/unit/test_real_source_service.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task3-pts-fix.md

## Change

The production probe argv now requests `-show_frames` and `-show_packets` in
addition to stream/format metadata.  The service consumes explicit integer PTS
forms from `pts_ticks`, frame `best_effort_timestamp`/`pts`/`pkt_pts`, and
packet `pts`; ffprobe string-encoded integer timestamps are accepted without
float coercion.  Frame/packet records from a different stream are ignored.
Missing or malformed PTS remains fail-closed through the existing
`SOURCE_PTS_NOT_OBSERVED` and `SOURCE_PTS_INTERVAL_NOT_OBSERVED` refusals.

Tests added first for the command shape and measured frame/packet evidence,
then for service parsing and wrong-stream rejection.  All test inputs are
generated/injected fixtures; no real media, providers, models, network, or
dependency installation was used.

## Verification

```text
PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py tests/vip_fvs/integration/test_real_source_prepare.py -q
18 passed

PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q
18 passed

git diff --check
passed

PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m compileall -q src/vip_fvs/real_source_probe.py src/vip_fvs/real_source_service.py
passed
```

## Handoff

status=COMPLETE  
head_sha=b72bdb034f6538bb10778aca6878e30713d1db16  
verdict=READY_FOR_MAIN_REVIEW  
blockers=none  
details_persisted=YES
