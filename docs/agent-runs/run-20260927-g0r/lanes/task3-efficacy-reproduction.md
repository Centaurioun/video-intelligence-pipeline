# Task 3 efficacy reproduction

Run/lane: `G0R-20260927-T3-EFFICACY-REPRO-LANE`
Base SHA: `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`
Scope: read-only reproduction; no product or test edits.
Requested runtime: `gpt-5.6-luna / medium`.

## Frozen contract anchor

The immutable package ref is `01b5d31584143eaefbc2fc9fec7e36ebce8d7b53`.
Its frozen V7 plan blob for
`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`
is `aad90adfedd616eee25b8302ce4f937130462bd6`. The plan's Task 3 command
is the exact repository-root invocation of
`${GATE0_PY} -m pytest tests/gate0/unit/test_evidence_runtime.py -q` for
`T03_RED` and `T03_GREEN`; the exact construction row for `CENSUS-20` names
`build_census_transient_state_fixture`, governing callable
`serialize_native_manifest`, and probe observer `observe_census_trace`.
The accepted Task 3 inventory is 48 collected nodes (36 singleton nodes plus
the `4 + 4 + 4` parameter families).

## Environment and baseline

Commands were run from the isolated worktree at the base SHA above, with the
existing repository environment only:

```text
Python 3.11.9
pytest 8.3.3
```

```text
PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_runtime.py
................................................                         [100%]
48 passed in 0.12s
```

The optimized form also reports 48 passes, but emits pytest's expected
optimization warning:

```text
PYTHONOPTIMIZE=1 PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/gate0/unit/test_evidence_runtime.py
48 passed, 1 warning in 0.11s
PytestConfigWarning: assertions not in test modules or plugins will be ignored ... python -O?
```

## Finding 1: optimized pytest run

The prior review's observation that optimized execution is green is
reproducible, including the warning. Its stronger claim that this removes the
Task 3 oracle assertions is **not reproduced** under pytest 8.3.3: pytest
assertion rewriting keeps assertions in the test module active even when the
interpreter uses `-O`.

I used a temporary plugin outside the repository to replace
`runtime.serialize_native_manifest` with `lambda result: b"MUTATED_SERIALIZER_RETURN"`
and ran the plan's materialization test:

```text
normal:    1 failed in 0.02s
optimized: 1 failed, 1 warning in 0.02s
```

Both failures were at the rewritten test assertion requiring the native
digest bytes in `result.native_manifest_bytes`. Therefore optimized mode did
not make this concrete test oracle pass. A test-session guard against
optimization could still be useful as a repository discipline, especially
for non-test/plugin assertions, but it is not required to repair the claimed
Task 3 false-green mechanism on this runtime. `rg` found no executable bare
`assert` in `macos_stage_b_evidence_runtime.py` itself.

## Finding 2: CENSUS-20 governing return is discarded

The prior review's CENSUS-20 concern is **confirmed**. In
`tests/gate0/unit/evidence_dag_fixtures.py`, `_serialize_governing_call`
captures a result, invokes `runtime.serialize_native_manifest(result)`,
discards that return value, and returns the capture result. The observer then
checks `result.native_manifest_bytes`, which was populated by the serializer
call internal to `capture_stable_census`, rather than the explicit governing
call's returned bytes.

Exact reproduction, with no workspace edits:

```python
from gate0.feasibility import macos_stage_b_evidence_runtime as rt
from tests.gate0.unit.evidence_dag_fixtures import (
    census_construction, execute_stable_census_construction,
)
original = rt.serialize_native_manifest
rt.serialize_native_manifest = lambda result: b"garbage"
try:
    observations = execute_stable_census_construction(
        census_construction("CENSUS-20")
    )
finally:
    rt.serialize_native_manifest = original
```

Observed output:

```text
success=True
failure_code=None
trace=('TRANSIENT_NAMESPACE_RAWLINK_PATH_STATE_IN_SERIALIZED_BYTES=0',)
governing_call_count=1
```

Thus an arbitrary explicit governing return is accepted as long as the
capture result's internally populated bytes satisfy the transient-state
observer. This is a real test efficacy gap. The parent should open a bounded
Task 3 test-hardening Problem (suggested id:
`P-G0R-T3-CENSUS20-GOVERNING-RETURN`) and repair the fixture/executor so the
explicit serializer return is retained and the observer validates those
bytes, including the required digest/absence properties. The fix should
remain in the Task 3 fixture/test ownership scope and preserve the frozen
48-node inventory.

## Disposition

- Optimized-mode concern: `NOT_REPRODUCED` as a false-green oracle claim;
  baseline optimized pass and warning are recorded.
- CENSUS-20 governing-return concern: `CONFIRMED`, load-bearing for the
  independent governing-call observation.
- No product change made or proposed in this lane.
- No external network, dependency installation, model/provider call, archive
  access, or protected-media access used.

