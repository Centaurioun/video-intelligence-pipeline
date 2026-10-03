# H3-D04 Feature Review — generation 2

- Lane: `H3-D04/feature_review_final2`
- Exact candidate reviewed: `9019c3eae5c261ed4d838ae56045045b6be7fc42`
- Verdict: **NO**
- Worktree: detached, read-only for implementation

## Review summary

The prior `input_refs` / retained representation and `consumed_coverage` issues are fixed in this candidate. `_verify_records` now requires the envelope reference to equal the retained payload representation ID, resolves the declared input to the same arm and space, and reconciles expected/consumed/omitted/failed counts (`src/gate1/verify.py:190-203`). Added tests cover dangling and mismatched representation references and malformed consumed coverage (`tests/gate1/unit/test_artifacts_verifier.py:295-322`).

Two correctness issues remain:

1. **Schema validation silently ignores declared JSON Schema constraints.** `src/gate1/verify.py:41-87` handles only a subset of JSON Schema keywords. It does not enforce `maximum`, `oneOf`, `anyOf`, or `format`; `verify_schemas` only checks schema-file closure and a non-empty `required` field (`:89-115`). This is observable for `schemas/gate1/comparison_contract.json:68-74`, whose `validity_rules.max_failure_rate` is bounded to `[0,1]`: the custom instance validator checks only `minimum` at `verify.py:85-86`, so a value such as `1.5` passes the schema check. `validate_comparison` has no corresponding `validity_rules.max_failure_rate` check (`src/gate1/contracts/validator.py`). The verifier therefore does not establish schema validity for every registered artifact, contrary to the Frozen Core schema-closure requirement. Use a complete supported JSON Schema validator or explicitly implement and test all keywords used by the registered schemas; add a regression for `max_failure_rate > 1`.

2. **Valid INVALID_PROTOCOL/no-outcome artifacts cannot be verified.** D03 requires invalid protocol to yield `INVALID_PROTOCOL` with no outcome claim, and the current schemas allow that state (`schemas/gate1/run_manifest.json:87`, `schemas/gate1/benchmark_report.json:19-22`). The reference evaluator also emits `validity=INVALID_PROTOCOL`, `benchmark_status=INVALID_PROTOCOL`, and `primary_value=None` for this state (historical reference `2db80cdc...:src/gate1/evaluation.py`). The new verifier instead rejects the manifest state at `src/gate1/verify.py:358-359`, and `_independent_report` unconditionally emits `validity=VALID` with a numeric delta (`:279-323`). Thus a correctly formed invalid-protocol artifact cannot pass independent report recomputation. Preserve fail-closed behavior while recomputing the invalid report shape (no outcome/primary value) for invalid declarations, and add a regression covering INVALID_PROTOCOL plus forged outcome rejection.

## Verification evidence

- Exact HEAD: `9019c3eae5c261ed4d838ae56045045b6be7fc42`
- `PYTHONPATH=src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/gate1/unit/test_artifacts_verifier.py tests/gate1/unit/test_canonical_json.py tests/gate1/unit/test_contract_validator.py tests/gate1/unit/test_schemas.py` — **64 passed**
- `PYTHONPATH=src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate1.py --schemas` — **PASS**
- `verify_synthetic_only('.')` — **PASS**
- `git diff --check` — **PASS**

Tests do not currently exercise either remaining finding.
