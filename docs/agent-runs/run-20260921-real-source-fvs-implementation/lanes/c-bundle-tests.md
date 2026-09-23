# Lane C — Task 2 ReviewBundle schema/tests

## Preflight

- run_id: `run-20260921-real-source-fvs-implementation`
- lane_id: `c-bundle-tests`
- base_sha: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- branch: `agent/run-20260921-real-source-fvs-implementation/c-bundle-tests`
- effective_model: `gpt-5.6-luna`
- reasoning: `medium`
- write scope: `schemas/vip_fvs/review_bundle.json`, `tests/vip_fvs/unit/test_review_bundle.py`, `tests/vip_fvs/integration/test_review_bundle_persistence.py`, and this memo
- authorization boundary: synthetic payloads only; no real media, provider, model, network, dependency installation, or source mutation
- initial status: clean worktree at the pinned base; no pre-existing changes

## Work performed

Added a closed JSON Schema for the exact five-field ReviewBundle record envelope. The payload schema pins the `AWAITING_EDITORIAL_DECISION` state, null decision, source/probe/timebase identity, authorization, query, generation/index identity, non-binding `MATCHED` candidate, measured source-PTS refinement, display-only presentation, and dependency digest.

Added RED unit contracts for canonical record creation, record/dependency digest projections, dependency staleness/idempotency, and sealed-bundle lookup. Added RED persistence contracts for atomic save, fresh-process readback, and tamper rejection. Fixtures are deterministic synthetic mappings and do not materialize media.

## Verification

- `.../venv/bin/python -m json.tool schemas/vip_fvs/review_bundle.json`: PASS.
- `git diff --check`: PASS.
- `PYTHONPATH=src:experiments:. .../venv/bin/python -m pytest tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q`: expected RED; collection fails with `ModuleNotFoundError: No module named 'vip_fvs.review_bundle'` because Task 2 implementation is intentionally out of this lane.

## Handoff

The parent implementation lane should add `src/vip_fvs/review_bundle.py` against these exact public imports and behaviors, then rerun the focused suite. No implementation was added here.
