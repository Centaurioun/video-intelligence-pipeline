# Lane handoff — preview-cli-isolated

```text
run_id=run-20260921-real-source-fvs-compliance-remediation
lane_id=preview-cli-isolated
task=public preview-real CLI dispatch plus independent verifier/QC/receipt seam
executor=Codex
effective_model=gpt-5.6-luna
effective_reasoning=medium
base_sha=2af808cf1a16a0fb8384bc45569e6a20ea6e0f66
branch=agent/run-20260921-real-source-fvs-compliance-remediation/preview-cli-isolated
worktree=/private/tmp/remediation-preview-cli-isolated
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/vip_fvs/cli.py,tests/vip_fvs/integration/test_real_preview_cli.py,docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/lanes/preview-cli-isolated.md
real_media/provider/model/network/dependency_activity=NO
```

## Change

Added public `preview-real` dispatch with sealed REAL plan and exact preview
authorization loading, `LocalPreviewAdapter` invocation, independent byte/hash
readback verification, fail-closed technical QC, and a distinct compact
`vip_fvs.real_preview_receipt.v1` record scoped as
`LOCAL_REAL_NON_PRODUCTION_PREVIEW`. Receipt fields bind source, plan,
placement/mapping, authorization, preview output, verifier/QC, run/attempt, and
non-production flags. Existing synthetic `run` and lifecycle `prepare-real` /
`resume-real` branches remain separate.

## TDD and verification

RED was established by adding `tests/vip_fvs/integration/test_real_preview_cli.py`
before the parser/dispatch existed. The focused suite then passed:

```text
PYTHONPATH=src:experiments:. .../venv/bin/python -m pytest \
  tests/vip_fvs/integration/test_real_preview_cli.py -q
2 passed in 0.09s

PYTHONPATH=src:experiments:. .../venv/bin/python -m pytest \
  tests/vip_fvs/unit/test_local_preview.py \
  tests/vip_fvs/adversarial/test_local_preview_authority.py \
  tests/vip_fvs/integration/test_real_preview_cli.py -q
8 passed in 0.07s

python3 -m py_compile src/vip_fvs/cli.py tests/vip_fvs/integration/test_real_preview_cli.py
PASS
git diff --check
PASS
```

No real media, provider, model, network, FFmpeg, or dependency installation
was used. The tests use dispatch doubles only.

status=IMPLEMENTED
verdict=READY_FOR_REVIEW
candidate_head_sha=9a52af30a863db589b9bc5f5b74f648de5bbc453
