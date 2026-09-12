# T04 preflight/egress lane

repository_root=/private/tmp/issue12-t04
worktree_path=/private/tmp/issue12-t04
branch=agent/run-20260912-issue12/t04
base_sha=6118d752a18385802b84d39d1968176ca4ce233e
head_sha=6118d752a18385802b84d39d1968176ca4ce233e
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/egress.py,src/gate0/stages/preflight.py,scripts/gate0-run.sh,tests/gate0/integration/test_preflight_egress.py,tests/gate0/fixtures/golden/policy.json,docs/agent-runs/run-20260912-issue12/lanes/t04-preflight-egress.md

## Governing scope

T04 implements the approved two-authorization policy boundary, deny-by-default
egress receipt seam, and literal bwrap launcher. Source, provider, model, cloud,
archive-scale, and dependency changes are out of scope.

## TDD evidence

- RED observed before implementation:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q`
  failed during collection with `ModuleNotFoundError: No module named
  'gate0.egress'`.
- GREEN observed after minimal implementation: same command passed, `5 passed`.
- Regression/refactor observed: `PYTHONPATH=src ... -m pytest tests/gate0 -q`
  passed, `63 passed`.

## Implementation

- `EgressRequestContext` and `EgressDecision` carry run/attempt/policy/tool/time
  provenance, attempted/transmitted byte separation, redacted destination, and
  `payload=None`; `EgressGuard` appends blocked events and never permits by
  default.
- `preflight` requires an effective PROCESS decision separately from discovery
  authorization and fail-closes absent or invalid sandbox attestation with exit
  20. Synthetic attestation is an explicit test seam only.
- `scripts/gate0-run.sh` uses the exact `/usr/bin/bwrap --die-with-parent
  --unshare-net --clearenv` contract and read-only/writable mount split, with no
  fallback. Missing runtime executables exit 20.
- `policy.json` is a test-only golden, not a runtime artifact.

## Checks and limitations

- `git diff --check`: PASS.
- Requested verifier invocation `python scripts/verify-gate0.py --deny-network
  --no-provider --secrets` is NOT_OBSERVED/unsupported by the current verifier;
  it rejects those flags as unknown and exits with argparse usage error. No
  verifier behavior was weakened or substituted.
- Real bwrap enforcement, child DNS/proxy runtime denial, and host Python/model
  feasibility remain NOT_OBSERVED; no network or provider access was attempted.

## Candidate state

Candidate implementation is ready for main-agent review and integration.
