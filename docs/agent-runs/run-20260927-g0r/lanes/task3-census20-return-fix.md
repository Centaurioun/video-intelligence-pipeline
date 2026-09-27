# Task3 CENSUS-20 return-observation fix

- Run/lane: `G0R-20260927-T3-CENSUS20-RETURN-FIX`
- Base SHA: `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`
- Requested model/reasoning: `gpt-5.6-luna / medium`
- Write scope: `tests/gate0/unit/evidence_dag_fixtures.py` plus this lane memo.

## Disposition

The CENSUS-20 fixture oracle now observes the explicit byte return from
`serialize_native_manifest(result)`. The prior executor discarded that return
and checked `result.native_manifest_bytes`, allowing a serializer return
mutation to pass the comparator. The fixture-only change preserves the frozen
production API and node inventory.

## Evidence

- Pre-fix disposable mutation: monkeypatching the governing serializer to
  return `b"SAFE"` still produced a passing CENSUS-20 comparator, demonstrating
  the returned artifact was ignored.
- Post-fix disposable mutation: monkeypatching it to return `b"../transient"`
  produced `VIOLATION:TRANSIENT_NAMESPACE_RAWLINK_PATH_STATE_IN_SERIALIZED_BYTES=0`
  and comparator `False`.
- Normal CENSUS-20 observation remained passing (`comparator=True`).
- Focused command:
  `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_runtime.py`
  Result: `48 passed in 0.06s`.
- Collection command reported `48 tests collected`.
- `git diff --check` passed.

## Contract delta and problems

- Contract delta: CENSUS-20's observer is now bound to the governing callable's
  explicit serializer return; no frozen node IDs, production API, or shared
  schema were changed.
- Open Problem IDs: none introduced by this lane.
- Blocker: none.

