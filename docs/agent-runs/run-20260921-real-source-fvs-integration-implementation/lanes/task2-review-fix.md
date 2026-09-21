# Task 2 review remediation — ReviewBundle

## Preflight

- run_id: `run-20260921-real-source-fvs-integration-implementation`
- lane_id: `task2-review-fix`
- base_sha: `15be130e`
- branch: `agent/run-20260921-real-source-fvs-implementation/task2-review-fix`
- effective_model: `gpt-5.6-luna`
- reasoning: `medium`
- write scope: `src/vip_fvs/review_bundle.py`, Task 2 review regression tests, this memo
- initial worktree: clean at the pinned base
- authorization boundary: local deterministic synthetic payloads only; no real media, provider, model, network, dependency installation, or third-party source mutation

## Findings addressed

The review identified two blockers in the first Task 2 implementation:

1. Runtime validation checked only key sets and a few invariants, allowing malformed typed values to be sealed when their digests were recomputed.
2. Check-then-`os.replace` publication allowed a concurrent writer to clobber a different sealed bundle.

## Remediation

- Added complete equivalent runtime validation for the checked-in schema: bounded IDs, lowercase SHA-256 digests, integer/non-negative fields, finite numeric fields, interval/timebase shapes, and source/refinement identity invariants. `from_record()` validates the complete payload before digest calculation.
- Replaced check-then-replace publication with same-directory fsynced temporary output plus exclusive OS-level hard-link finalization. A losing writer compares the immutable winner and raises on a different digest without changing the target.
- Added regressions for malformed self-consistent records and two-thread different-bundle contention.

## Verification

- `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q`: **21 passed**.
- `PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m py_compile src/vip_fvs/review_bundle.py`: **PASS**.
- `git diff --check`: **PASS**.

## Handoff

- status: `HANDOFF_READY`
- changed paths: `src/vip_fvs/review_bundle.py`, `tests/vip_fvs/integration/test_review_bundle_persistence.py`, this memo
- verdict: `CANDIDATE_READY`
- blockers: none
