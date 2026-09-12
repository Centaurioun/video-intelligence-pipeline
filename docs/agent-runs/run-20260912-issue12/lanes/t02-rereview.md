# T02 scoped re-review lane memo

## Preflight tuple

- RUN_ID: `run-20260912-issue12`
- LANE_ID: `t02-rereview`
- BRANCH: `agent/run-20260912-issue12/t02-rereview`
- WORKTREE: `/private/tmp/issue12-t02-rereview`
- BASE_SHA: `ba2946ca14fbab21c1d5d7e820d012fb6d99f885`
- HEAD_SHA: `32fb0630b596cfee4a19fc1ec66b440a2562fe99`
- MODEL: `gpt-5.6-luna`
- REASONING: `medium`
- WRITE_MODE: review-only; unique lane memo only
- SCOPE: fix diff re-review only; prior T02 findings and new breakage in the fix diff

## Verification

- Exact focused command: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_inventory_policy.py -q` → `8 passed`.
- `git diff --check ba2946ca14fbab21c1d5d7e820d012fb6d99f885..32fb0630b596cfee4a19fc1ec66b440a2562fe99` → clean.
- Injected failure at the second staged-file rename: `output_root` remained present with only `policy_decisions.jsonl`, demonstrating that the implementation is not all-or-nothing if publication fails after the first rename.

## Scoped findings

### Finding 1 — resolved typed stream selection reaches the payload: ADDRESSED

`RevisionRef` now carries non-null `selected_stream_index` and
`selection_source`, and `build_inventory()` populates
`InventoryPayload.revision_refs` for each source revision. The focused test
asserts both values for configured selection. This is reachable from the
returned payload rather than only the legacy `selected_streams` tuple.

### Finding 2 — prepublication FK/cardinality/scope validation and atomic publication: NOT ADDRESSED

The fix adds purpose, exact discovery-artifact allowlist, and ordered
revision-scope checks before writing. It also constructs the policy row and
authorization rows using the same scalar ID. However, publication still
renames the three staged files individually:

```python
for name in (...):
    (staging_path / name).replace(output_root / name)
```

An injected failure on the second rename leaves `output_root/policy_decisions.jsonl`
published while the other two artifacts are absent. Thus a write/rename
failure can still expose a partial discovery set, contrary to the required
atomic publication guarantee. The added test exercises only policy rejection
before the directory exists and does not cover a mid-publication failure.

The generated rows do use one scalar decision ID and the ordered scope check
is present, but no independent envelope/FK/cardinality validator is invoked
before publication; those checks are construction-by-convention rather than
validated at the publication boundary.

### Finding 3 — stage result shape: ADDRESSED (shape-compatible)

`InventoryResult` retains `stage_status`, `exit_code`, `attempt_id`,
`output_artifact_refs`, `failure_refs`, and `payload`, and the payload now
contains the resolved revision references. No fix-diff regression was found
in the result fields. The repository still does not expose the planned shared
`StageResult` symbol, but that is pre-existing cross-task integration state,
not a regression introduced by this fix diff.

## Verdict

`NEEDS_WORK`: Finding 2 remains open due to non-atomic directory publication.
No additional fix-diff breakage was found beyond that unresolved prior
finding.
