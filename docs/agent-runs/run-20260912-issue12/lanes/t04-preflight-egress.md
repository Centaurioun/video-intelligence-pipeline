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

## Fix round 1 report

Review blockers addressed:

1. Added `SandboxAttestation.from_mapping`, `matches`, and
   `observe_sandbox()` to compute resolved bwrap/interpreter versions and
   SHA-256 digests, exact configured mount lists, argv/mount-policy digests,
   and clearenv/network/sentinel flags. Missing runtime paths or subprocess
   observation errors return `SANDBOX_ATTESTATION`; preflight validates an
   optional expected mapping and exits 20 on mismatch. No fallback was added.
2. Added injectable `EgressGuard.child_network_sentinel()` covering DNS,
   HTTP proxy, provider, and loopback routes through the same typed request
   context. Every receipt is DENY/BLOCKED, has zero transmitted bytes, no
   payload, and preserves attempt/policy references. Launcher exports the
   explicit `GATE0_CHILD_NETWORK_SENTINEL=1` contract inside bwrap.
3. Preflight now converts malformed/naive clock failures raised by the
   existing policy checker into named `POLICY_DENIED` exit-20 results.

TDD/verification:

- RED observed after adding tests: collection failed because `observe_sandbox`
  was not yet present.
- GREEN: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q` → `9 passed`.
- Regression: same locked command against `tests/gate0` → `67 passed`.
- `git diff --check` passed.

Constraint note: direct normalization of malformed/naive `PolicyDecision`
constructor timestamps to `PolicyDenied` would require editing `src/gate0/policy.py`,
outside this lane's exclusive write set. The preflight boundary is fail-closed
and maps those checker exceptions to `POLICY_DENIED`; the direct constructor
surface remains a main-agent integration decision.

## Fix round 2 report (final bounded round)

- Preflight now accepts a canonical `sandbox_config` plus injectable observer,
  invokes observation itself, compares every attestation field (resolved paths,
  versions/digests, mount lists, flags, argv and mount-policy digests), and
  carries the exact attestation in `PreflightResult`. Missing/mismatched
  observations fail closed with exit 20; no fallback is introduced.
- When an `EgressGuard` is injected, preflight invokes its child-network
  sentinel and publishes all four joinable receipts in `PreflightResult`.
  Receipts remain DENY/BLOCKED, payload-free, and zero transmitted bytes.
- Preflight now safely coerces policy mappings through the T02 constructor and
  converts malformed constructors/checker exceptions into `POLICY_DENIED`.
  Direct constructor behavior remains outside this lane's permitted paths.

TDD/verification:

- RED observed: newly added tests failed with unexpected `sandbox_config` and
  `egress_guard` arguments and raw dict policy handling.
- GREEN: focused T04 command → `12 passed`.
- Full regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `70 passed`.
- `git diff --check` passed.
