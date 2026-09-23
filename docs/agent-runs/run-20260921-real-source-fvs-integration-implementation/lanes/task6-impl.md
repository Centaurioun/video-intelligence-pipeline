# Task 6 implementation lane

```text
run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=task6-impl
task=authorization-gated local-only preview adapter
executor=Codex
effective_model=gpt-5.6-luna
effective_reasoning=medium
base_sha=3cf379db
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/vip_fvs/local_preview.py,tests/vip_fvs/unit/test_local_preview.py,docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task6-impl.md
real_media/provider/model/network_activity=NO
dependency_installation=NO
```

## Implementation

Added `LocalPreviewAdapter`, `PreviewAuthorization`, `PreviewArtifact`, and
`PreviewRefusal` in `src/vip_fvs/local_preview.py`. Admission is bound to a
sealed `RealPlanArtifacts` set and exact plan, placement, mapping, source
revision/digest, non-production scope, output-root, expiry, and tool-identity
pins. Refusal occurs before subprocess invocation for invalid or stale
authority, path/protocol locators, export/production scope, invalid timing, or
source mismatch.

The adapter uses only explicit argv arrays with injected `ffprobe`/`ffmpeg`
runner calls. The source-native half-open integer PTS interval and rational
timebase are carried into an allow-listed trim command; no nominal-FPS or
semantic-seconds arithmetic is used. Source bytes are hashed before and after
tool execution. Output is written to an atomic sibling temporary file, probed,
hashed/measured, and published through a no-overwrite hard link. Failures
remove the unaccepted temporary file and emit no artifact. The resulting
receipt is explicitly `production_eligible=False`, `export_eligible=False`,
and keeps rendered-output mapping as `NOT_OBSERVED`.

## Verification

```text
PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python
PYTHONPATH=src:experiments:. $PY -m pytest tests/vip_fvs/unit/test_local_preview.py -q
3 passed in 0.09s
git diff --check
PASS
```

Tests use synthetic bytes and an injected subprocess double only. No real
media, provider, model, network, or dependency installation was used.

status=IMPLEMENTED
verdict=READY_FOR_REVIEW
candidate_head_sha=PENDING
