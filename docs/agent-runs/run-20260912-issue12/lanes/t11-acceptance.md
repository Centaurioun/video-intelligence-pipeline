# T11 synthetic acceptance lane

- Run/lane: `run-20260912-issue12/t11-acceptance`
- Branch: `agent/run-20260912-issue12/t11`
- Base SHA: `d6154ecca6552c801c1bdafc11b837065046b8c6`
- Model/reasoning: `gpt-5.6-luna`, medium
- Write scope: T11 acceptance test, fixture README/catalog documentation, implementation receipt, this memo

## TDD evidence

RED was observed with the required repository-local Python 3.11.9 runtime:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
...F
1 failed, 3 passed
FileNotFoundError: docs/gate0/implementation-receipt.md
```

GREEN after adding only the bounded receipt and fixture documentation:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_synthetic_acceptance.py -q
4 passed in 0.01s
```

Regression:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
134 passed in 0.50s
```

Verifier projection:

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --synthetic-only --deny-network --schemas --foreign-keys --artifact-count=13 --secrets --redaction --prohibited-artifacts --no-provider --repeatability --repeat-comparison-closure
repeatability=PASS
repeat_comparison_closure=PASS
synthetic_only=PASS
deny_network=PASS
secrets=PASS
redaction=PASS
prohibited_artifacts=PASS
no_provider=PASS
artifact_count=13
foreign_keys=PASS (structural gate)
schemas=PASS
```

## Changes

- Added `tests/gate0/integration/test_synthetic_acceptance.py` with exact
  seven-entry catalog, six minimum-role, closed 13-artifact, no-duplicate
  policy path, and receipt boundary projections.
- Added `tests/gate0/fixtures/README.md` documenting the seven checked-in
  synthetic entries and their six minimum v1.1 roles.
- Added `docs/gate0/implementation-receipt.md` with observed synthetic
  evidence and explicit `NOT_OBSERVED` runtime/model/archive boundaries.

No production behavior, dependency, model, provider, network, real media, or
runtime artifact was added.

## Handoff

Status: DONE. The lane is ready for main-agent review/integration. The main
agent must rerun whole-branch certification, workspace verification, push, and
the pushed-state verifier before making the final completion claim.

## Fix round 1

Added two temporary-root acceptance tests covering the previously implicit
policy-path boundary:

- a `policy.json` placed below a synthetic run output root is rejected;
- a second `config/gate0/policy.json` control file alongside `default.json` is
  rejected.

TDD evidence:

```text
RED: 4 passed, 2 failed (undefined acceptance rejection predicate)
GREEN: 6 passed
REGRESSION: 136 passed (`tests/gate0`)
```

The rejection predicate is test-only; no verifier or production behavior was
changed. No unrelated paths were modified.
