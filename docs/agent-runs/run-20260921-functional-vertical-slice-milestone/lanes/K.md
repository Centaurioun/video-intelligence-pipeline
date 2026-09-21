# Lane K — CLI subprocess acceptance

- **Lane/base:** K / `e722a7828a0dd850f6528ecdad032731b6d5f157`
- **Branch:** `agent/run-20260921-functional-vertical-slice-milestone/lane-k-cli`
- **Effective model/reasoning:** GPT-5.6 Luna / Medium (coordinator-assigned)
- **Write scope:** `tests/vip_fvs/integration/test_cli_acceptance.py`; this memo.

## Status

`IMPLEMENTED_PENDING_INTEGRATION`

Added a parametrized subprocess acceptance test for `cfr_4s_shape` and
`vfr_nonuniform`. It invokes the developer command through
`PYTHONPATH=src:experiments:. python -m vip_fvs.cli run`, requires exit code 0
and exactly one JSON summary, checks `all_checks_passed is True`, checks the
synthetic plan is explicitly `export_eligible is False`, verifies every
reported `artifact_paths` entry exists, and verifies the source descriptor is
unchanged.

## Verification

- `python3 -m py_compile tests/vip_fvs/integration/test_cli_acceptance.py` — PASS
- `git diff --check` — PASS
- `python3 -m pytest tests/vip_fvs/integration/test_cli_acceptance.py -q` — NOT RUN: pytest is not installed in the available Python runtime (`No module named pytest`).

## Coordinator dependency

The base coordinator intentionally fails closed until the later integration
service is registered. The subprocess test therefore becomes executable only
after the coordinator/integration lane wires the service and publishes the
documented `artifact_paths`, `all_checks_passed`, and `export_eligible` result
fields. No production files were changed.

## Handoff

Commit this lane after review; parent may cherry-pick the commit onto the
canonical integration branch. The test file and this memo are the only lane
paths.
