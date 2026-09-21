# Task 6 certification lane

```text
run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=cert-task6
task=certify separately-authorized LocalPreviewAdapter at exact integrated head
executor=Codex
effective_model=gpt-5.6-luna
effective_reasoning=medium
base_sha=ad24be577c280c2852ff1afac03c5bf194c733aa
head_sha=ad24be577c280c2852ff1afac03c5bf194c733aa
write_mode=REVIEW_ONLY
real_media/provider/model/network_activity=NO
dependency_installation=NO
```

## Scope and evidence

Reviewed `src/vip_fvs/local_preview.py`, focused unit/adversarial tests, Task
6 analysis/implementation memos, and the objective preview contract at the
exact integrated head above. `src/gate3/render_adapter.py` has no diff from
the milestone base, so this path does not weaken or alias the synthetic
renderer.

The adapter consumes sealed `RealPlanArtifacts` plus immutable,
digest-bound `PreviewAuthorization` with exact scope
`NON_PRODUCTION_PREVIEW`. It refuses revoked/expired/stale authority and
production/export eligibility before subprocess invocation. Plan, source
revision/SHA, placement, mapping, output-root, executable SHA, and closed
argv configuration are pinned. Explicit absolute local tool paths are
required; URL/protocol and source/output role escapes fail closed.

Timing derives only from the retained integer source-PTS half-open interval
and exact rational timebase. The selected video stream must occur exactly
once in probe output and its timebase must match. Nominal FPS, semantic
seconds, caller filters, and arbitrary options are not admitted. ffprobe and
ffmpeg use explicit argv arrays with `shell=False`, bounded timeouts, and an
injected runner seam. Source SHA/byte count is measured before and after tool
execution. Output is created in an authorized sibling temporary path,
output-probed, size/hash measured, and published with a no-overwrite hard
link; rejected temporary output is removed. The receipt is explicitly
`production_eligible=False`, `export_eligible=False`, with rendered mapping
`NOT_OBSERVED`.

## Verification

```text
PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python
PYTHONPATH=src:experiments:. $PY -m pytest tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/adversarial/test_local_preview_authority.py -q
6 passed in 0.09s

git diff --check
PASS

git diff b1784038e3f5a3e648ce5c8d5470c41fd286e2a9 ad24be57 -- src/gate3/render_adapter.py
no output (SyntheticRenderAdapter unchanged)
```

Focused tests cover successful rational PTS argv/publication and non-
production flags, stale/expired authority before tool calls, executable and
configuration pin drift before tool calls, and duplicate selected-stream
refusal with no output. Tests use synthetic bytes and injected subprocess
doubles only; no real media, ffmpeg/ffprobe process, provider, model, network,
or dependency installation was used.

## Verdict

`PASS_WITH_FOLLOWUPS` — no Task 6 blocking finding at this head. The adapter
meets the objective preview boundary and preserves the synthetic renderer.
Non-blocking future hardening may add explicit subprocess stdout/stderr byte
caps and measured executable version metadata; neither is needed for this
injected-fixture-only milestone contract or current focused test surface.

candidate_files_changed=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/cert-task6.md
memo_commit_sha=PENDING
