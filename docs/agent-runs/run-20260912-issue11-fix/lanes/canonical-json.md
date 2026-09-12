# Lane canonical-json

- Run: `run-20260912-issue11-fix`
- Lane: `canonical-json`
- Base: `b473022`
- Effective model/reasoning: VERIFIED `gpt-5.6-luna` / medium
- Scope: `src/gate0/canonical_json.py` and this lane memo only

## Change

Added `canonical_json_bytes` as a direct compatibility alias to the existing
`canonical_bytes` function. A direct alias preserves callable identity,
annotations, return type, and the existing canonical serialization behavior
used by current callers.

## Verification

- Before the change, the focused test collection failed with:
  `ImportError: cannot import name 'canonical_json_bytes' from
  'gate0.canonical_json'`.
- `PYTHONPATH=src .venv-gate0/bin/python -m pytest
  tests/gate0/unit/test_canonical_json.py -q` — **PASS** (6 passed).
- `PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit -q` —
  **BLOCKED by pre-existing worktree/base issues** (23 failed, 13 passed).
  Failures are outside this lane: missing `schemas/gate0/registry.json`,
  identity contract mismatches, and validator expectations. The focused
  canonical JSON tests remain green.
