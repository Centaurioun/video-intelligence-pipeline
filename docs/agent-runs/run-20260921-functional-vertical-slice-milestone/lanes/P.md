# Lane P — cross-subsystem import/regression check

## Envelope

- Run/lane: `run-20260921-functional-vertical-slice-milestone` / `P`
- Branch/worktree: `agent/run-20260921-functional-vertical-slice-milestone/lane-p-regressions` / `/Users/yusuf/Repos/fvs-lane-p-regressions`
- Base: `e722a7828a0dd850f6528ecdad032731b6d5f157`
- Effective executor settings: `gpt-5.6-luna` / `medium` (the lane dispatch contract; no local override was used)
- Scope: memo-only; no production paths changed

## Commands and results

All commands below were run from the isolated worktree at the base above.

1. Gate-0 focused regression (the approved source-adapter overlap subset):

   `PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/gate0/unit/test_identity.py tests/gate0/integration/test_inventory_policy.py -q`

   **PASS — 22 passed in 0.02s.**

2. Persistent-index planned suite, exact historical command:

   `PYTHONPATH=experiments:src uv run --with pytest==8.3.3 python -m pytest -q experiments/persistent_local_index/tests`

   **BLOCKED at collection — `numpy` is not available in the bare uv environment.**

   Available local uv dependency path was then exercised without changing the repository:

   `PYTHONPATH=experiments:src uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest -q experiments/persistent_local_index/tests`

   **BLOCKED at collection — the integrated closure does not contain `persistent_local_index.cli` or `persistent_local_index.embedding`, required by `test_cli_e2e.py` and `test_embedding.py`.**

   The runnable seven-file subset was executed explicitly:

   `PYTHONPATH=experiments:src uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest -q experiments/persistent_local_index/tests/test_indexer.py experiments/persistent_local_index/tests/test_media_pts.py experiments/persistent_local_index/tests/test_model_space.py experiments/persistent_local_index/tests/test_search.py experiments/persistent_local_index/tests/test_search_materialization.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_storage.py`

   **PASS — 138 passed, 10 skipped in 4.86s.**

3. Gate-3/FVS regression subset, plan command with the required import roots:

   `PYTHONPATH=experiments:src:. uv run --with pytest==8.3.3 --with numpy --with Pillow python -m pytest tests/vip_fvs -q`

   **NEEDS_WORK — 1 failed, 10 passed.** The failure is
   `tests/vip_fvs/unit/test_editorial_plan.py::test_decision_requires_rationale_and_fixture_scope`:
   the test expects a case-sensitive `fixture` substring while
   `src/vip_fvs/editorial_plan.py` raises `synthetic-human decisions require SYNTHETIC_FIXTURE scope`.
   This is a test/message contract mismatch, not an environment collection failure.

4. Import/syntax checks:

   `python3 -m compileall -q src/gate0 src/gate3 src/vip_fvs experiments/persistent_local_index` — **PASS**.

   `PYTHONPATH=experiments:src:. uv run --with numpy --with Pillow python3 - <<'PY' ... import gate0, gate3, gate3.functional_prototype, persistent_local_index.indexer, persistent_local_index.search, vip_fvs, vip_fvs.coordinator, vip_fvs.retrieval_adapter, vip_fvs.refinement_adapter, vip_fvs.editorial_plan ... PY` — **PASS (`IMPORT_SMOKE_PASS`)**.

   `git diff --check` — **PASS**.

## Disposition

`P_NEEDS_WORK`: Gate-0 and the runnable persistent-index regression subset pass; import/compile checks pass. The full persistent-index command is collection-blocked by intentionally unimported closure modules, and the Gate-3 FVS subset has one actionable assertion/message mismatch. No production edits were made in this lane.

CHANGED_PATHS=docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/P.md
TESTS=Gate-0 22 passed; persistent available subset 138 passed/10 skipped; Gate-3 10 passed/1 failed; compile/import/diff checks passed
BLOCKERS=persistent-index missing cli.py and embedding.py for two planned tests; editorial-plan fixture error message does not satisfy case-sensitive test regex
