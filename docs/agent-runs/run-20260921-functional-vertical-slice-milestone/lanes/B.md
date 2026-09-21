# Lane B — persistent-index dependency extraction/import

## Scope and authority

- Run: `run-20260921-functional-vertical-slice-milestone`
- Lane: `B`
- Base: `c3c7420dd14004451ef6d827369ad72176065972`
- Immutable source: `93f5d362091555937bf00ed221bb8dc24d656573`
- Worktree: `/Users/yusuf/Repos/fvs-lane-b-index`
- Ownership: persistent local semantic-index implementation closure only; no FVS adapter, Gate-0 rewrite, search-engine rewrite, or governance/history transplant.

## Implemented closure

Imported byte-for-byte from the pinned ref:

- `experiments/persistent_local_index/__init__.py`
- `experiments/persistent_local_index/model_space.py`
- `experiments/persistent_local_index/storage.py`
- `experiments/persistent_local_index/indexer.py`
- `experiments/persistent_local_index/media.py`
- `experiments/persistent_local_index/search.py`
- the pinned package regression tests under `experiments/persistent_local_index/tests/`

The closure includes deterministic semantic-space/generation identity, SQLite lifecycle and committed-prefix storage, source discovery/indexing, measured-PTS media sampling, exact rational-P​​TS ordering, read-only exact top-k search, and bounded metadata materialization. No model weights, media, databases, caches, or provider code were imported.

## Evidence

- `cmp` against `git show 93f5d362091555937bf00ed221bb8dc24d656573:<path>` passed for every imported source and test file (`immutable-ref-byte-match`).
- Python AST parsing passed for all imported Python files.
- `python3 -m compileall -q experiments/persistent_local_index` passed.
- A direct deterministic `exact_top_k` smoke passed with `PYTHONPATH=experiments`, preserving rank, score, and measured PTS fields.
- `git diff --check` passed before commit.
- Focused pytest regressions were attempted but could not start because this host has no `pytest` module (`python3 -m pytest` → `No module named pytest`). The imported media/index path also requires Pillow, which is absent in this host. No test result is represented as PASS on that basis.

## Integration note

The historical package uses absolute imports such as `persistent_local_index.model_space`; because it is retained under `experiments/`, callers/tests must expose `experiments` on `PYTHONPATH` (or the FVS adapter must provide an explicitly owned import shim). This lane intentionally did not alter package imports or rewrite the engine.

## Commit

`86b98c2eb9cbf8ec85cdabbe9a44748597f05da4` — `feat: import persistent local index closure for fvs`

