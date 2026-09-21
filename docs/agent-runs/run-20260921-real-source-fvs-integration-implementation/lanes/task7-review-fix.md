# Task 7 review-fix handoff

- lane_id: `task7-review-fix`
- base_sha: `c824862a`
- model: `gpt-5.6-luna`
- reasoning: `medium`
- verdict: `PASS_WITH_GUARDRAILS`

## Changes

- Closed the REAL receipt runtime envelope to an explicit source/authorization/
  artifact/decision/plan/refusal field vocabulary.
- Rejected nested Gate-3, synthetic, render, verification, QC, and production
  claims even when presented under an otherwise known receipt section.
- Tightened the checked-in JSON schema from open top-level/nested objects to a
  closed top-level contract with source and authorization mappings and digest /
  scalar constraints.
- Added adversarial receipt tests and a CLI dispatch isolation matrix. The
  matrix patches `SyntheticVerticalSliceServices`, `gate3.receipt.build_receipt`,
  and `SyntheticRenderAdapter` to fail and exercises both explicit REAL command
  branches; neither branch crosses those symbols.

## Verification

`PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_receipt.py tests/vip_fvs/adversarial/test_real_cli_isolation.py -q`

Result: `7 passed`.

`git diff --check`: PASS.

No real media, provider, model download, network, or cloud execution was used.

## Certification blocker fix (task7-cert-fix)

- Base requested by parent: `ad24be57` (implemented on the task7 review-fix
  lane head containing the Task7 receipt changes).
- Closed `schemas/vip_fvs/real_receipt.v1.json` for emitted artifact,
  decision, plan, and refusal envelopes, including required base artifact refs
  and digest/scalar constraints.
- Removed the runtime's contradictory minimal `source` and `authorization`
  forms. `RealReceipt.create` now requires and validates every schema-required
  source/authorization field, nested timebase bounds, and decision/plan digest
  fields.
- Added schema-subset regression coverage for missing authorization fields and
  unknown nested artifact properties.

Verification:

`PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_receipt.py tests/vip_fvs/adversarial/test_real_cli_isolation.py -q`

Result: `8 passed`.

`git diff --check`: PASS. No real media, provider, model download, network,
or cloud execution was used.
