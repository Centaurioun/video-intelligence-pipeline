# T03 scoped re-review

- run_id: run-20260912-issue12
- lane_id: t03-rereview
- branch: agent/run-20260912-issue12/t03-rereview
- base_sha: cbaeb786e5167f186d115527e2413d2c539c01c2
- fix_head_sha: 3bbc5884cec1a2c8889d12a1d0b88a81776cd190
- model: gpt-5.6-luna
- reasoning: medium
- write_mode: REVIEW_ONLY; only this memo is writable

## Scope and evidence

Reviewed the complete scoped fix range `cbaeb786..3bbc588`, including the
implementation changes in `src/gate0/split.py` and `src/gate0/labels.py`, the
new regression tests, and the prior finding record in
`docs/agent-runs/run-20260912-issue12/lanes/t03-review.md`.

Focused verification:

```
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_split_labels.py -q
8 passed in 0.02s
```

No network, package installation, provider/model, or archive activity was
performed. The worktree was clean before this memo was created.

## Prior findings

### 1. Post-freeze edge crossing invalidation/version preservation — ADDRESSED

`validate_post_freeze_relations()` reconstructs revision-to-allocation from the
frozen component rows and returns an immutable `PostFreezeValidation` with
`valid=False`, `requires_new_version=True`, and the unchanged frozen
`split_version` when a later edge crosses allocations (or references an
unknown revision). It does not mutate frozen rows or silently reallocate them.
The regression test exercises a development/evaluation crossing and checks the
original rows remain `VALID` and retain `split-v1`.

### 2. Exactly two distinct reviewers per assertion and disagreement handling — ADDRESSED

`build_gold_events()` now rejects empty input, requires `reviewer_count == 2`,
groups events by `(query_id, revision_id, start, end)`, requires exactly two
rows from distinct reviewers per group, and rejects grade disagreement unless
both events carry the same non-null adjudication reference and adjudicated
grade. The focused regression test covers incomplete review, unresolved
disagreement, and a valid two-reviewer group.

### 3. Ranking projection excludes labels/gold — ADDRESSED

`ranking_inputs()` now hard-projects each query to exactly
`query_id`, `text`, `query_version`, and `query_version_digest`; it no longer
returns the source query payload or the `labels_access` sentinel. The focused
regression test asserts the exact projection and excludes presence, family,
split, and gold fields.

## New breakage

None observed in the scoped fix range. The three prior findings are addressed;
no additional Critical or Important issue was introduced by these changes.

## Verdict

- SPEC: PASS for the three scoped findings.
- QUALITY: PASS for the scoped fix; focused tests pass and the changes are
  bounded to the reviewed T03 surfaces.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t03-rereview
BRANCH: agent/run-20260912-issue12/t03-rereview
BASE_SHA: cbaeb786e5167f186d115527e2413d2c539c01c2
HEAD_SHA: 3bbc5884cec1a2c8889d12a1d0b88a81776cd190
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t03-rereview.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t03-rereview.md
VERDICT: PASS; all three prior findings addressed; no new breakage.
BLOCKERS: none
DETAILS_PERSISTED: YES
