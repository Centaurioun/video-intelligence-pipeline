# T03 split/labels lane

- run_id: run-20260912-issue12
- lane_id: t03-split-labels
- base_sha: 82cc9f4aca366ad1ca52e8ebbddfc5b0d8ae341c
- model: gpt-5.6-luna
- reasoning: medium
- write_mode: exclusive (`src/gate0/split.py`, `src/gate0/labels.py`, `tests/gate0/unit/test_split_labels.py`, `tests/gate0/fixtures/golden/labels.json`, this memo)
- preflight: T00/T01 accepted; synthetic/local only; no network/provider/model/archive access; exact existing `.venv-gate0`.

## Evidence

- RED: exact T03 pytest command initially failed at collection with `ModuleNotFoundError: No module named 'gate0.labels'`.
- GREEN: exact T03 pytest command passed `5 passed`.
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit -q` passed `46 passed`.
- Static: `git diff --check` passed.
- Verifier: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --split --labels` is NOT_OBSERVED/unsupported (exit 2; verifier currently exposes only T00/T01 flags). No verifier files changed.
- Scratch correction: removed untracked `TEST_PATCH_MARKER` before handoff.
- implementation commit: `3b8471991511576b0236ebb9d0bd910c454054b4`
- status: DONE; candidate requires main-agent review/integration.


## Fix round 1 report

- Reviewer findings addressed: post-freeze relation crossing now returns immutable `PostFreezeValidation(valid=False, requires_new_version=True)` without mutating frozen rows/version; typed gold groups require exactly two distinct reviewers per query/revision/interval, reject empty/incomplete sets, and require consistent adjudication metadata for disagreement; `ranking_inputs` now hard-projects only query ID/text/version execution fields and excludes presence/family/split/gold labels.
- RED observed: new regression tests failed with missing `validate_post_freeze_relations`, incomplete reviewer error, and forbidden `labels_access` projection field.
- GREEN/regression: exact T03 command passed `8 passed`; unit suite passed `49 passed`; `git diff --check` passed.
- fix commit: `bba54cf8b34a0d541235d7c0ba696d2be4b72c24`
- status: DONE_WITH_REVIEW; candidate requires scoped re-review and main-agent disposition.
