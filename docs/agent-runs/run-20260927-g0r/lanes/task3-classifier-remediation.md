# Task3 classifier remediation handoff

- Run/lane: `G0R-20260927-T3-CLASSIFIER-REMEDIATION`
- Requested model/reasoning: `gpt-5.6-luna / medium`
- Exact base SHA: `d46ce5244808604813f5e7d7d1b2349b4ca59d0d`
- Candidate head SHA: recorded by the parent after this memo commit
- Write scope: `src/gate0/feasibility/macos_stage_b_evidence_runtime.py`, `tests/gate0/unit/test_evidence_runtime.py`, and this unique lane memo

## Finding and contract basis

The existing `isinstance(data, bytes)` guard already rejected `bytearray` and
`memoryview`, so the original mutable-buffer reproduction did not occur on the
requested base. A `bytes` subclass can still override `__len__` and slicing,
allowing the classifier to observe a caller-controlled snapshot that differs
from its underlying bytes. The immutable Task3 contract requires
`M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)` to consume one immutable byte image;
the concrete-type check closes this remaining mutable-observation path without
changing the callable signature, classifications, parser policy, or public
schemas.

## TDD evidence

1. Added the regression assertion inside the existing parameterized
   `test_rr18_2_n01_short_bytes_never_enter_parser` node, preserving the frozen
   48 collected Task3 test IDs.
2. RED before the production change: the malicious `bytes` subclass did not
   raise (`1 failed, 48 deselected`).
3. Minimal fix: changed the guard from `isinstance(data, bytes)` to
   `type(data) is not bytes`.
4. GREEN: the focused Task3 file passed `48 passed`; the complete Gate-0 unit
   suite passed `1341 passed`.

## Verification

- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_runtime.py` -> `48 passed`
- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest --collect-only -q tests/gate0/unit/test_evidence_runtime.py` -> `48 tests collected`
- `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/pytest -q tests/gate0/unit` -> `1341 passed`
- `git diff --check` -> pass

## Disposition

- Contract/shared-surface delta: exact concrete `bytes` input enforcement in the
  existing classifier; no API, schema, fixture inventory, or ownership change.
- Open Problem IDs: none created by this lane.
- Blocker: none.
- Parent must verify the candidate commit against the exact base and record the
  acceptance disposition before integration.
