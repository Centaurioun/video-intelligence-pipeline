# P008 Product Code Review

- Run: `H3-C02-LOCATOR-OBSERVATION-P008-PRODUCT-REPAIR`
- Lane: `VERIFY-P008-CODE-REVIEW`
- Base: `33cfc22825970c1839e118a6f5769b593587245c`
- Candidate: `9fda5902049a29da2f88425cad46e89a3196f373`
- Candidate tree: `3efa07f17516145df335a250c810860b4a27233c`
- Changed paths: `experiments/persistent_local_index/indexer.py`; `tests/vip_fvs/integration/test_multi_source_indexing.py`
- Disposition: **BUILD_REVIEW_CLEAR**

## Findings

No blocking defect found in this candidate diff.

- **Snapshot identity and observations:** `indexer.py:175-199` hashes the private copied snapshot and records the locator's size/mtime from the surrounding stat observation; `:202-212` checks locator metadata and bytes against the captured values. `_upsert_location` at `:323-338` consumes that immutable observation and does not re-stat, preventing a digest from being paired with later size/mtime/time metadata. The check is explicitly best-effort; a locator change after the final check and before commit remains possible (`:247-250`, `:285-300`). No filesystem-plus-SQLite atomicity guarantee is made by this new code.
- **Private snapshot consumption:** probe and sample receive `snapshot` (`:259-260`); embedding receives frame paths derived by sampling that snapshot (`:281`). Persisted source metadata and in-progress metadata are also read from the snapshot (`:288`, `:294`). `source_locations.path` remains a locator/provenance association; no changed code uses it to supply bytes for indexing.
- **Lifecycle and duplicate cases:** the complete-object fast path still upserts distinct locator paths independently (`:241-255`); removal uses the stored path-to-digest association rather than hashing the path's current bytes (`:341-390`). Last-location removal deactivates the object and its samples in one SQLite transaction; remaining duplicate locations keep the object active. The new test covers both states.
- **Schema and external consumers:** no schema/storage migration or external-consumer file changed. The existing `source_locations` columns already hold the captured observation fields. Search's path selection remains a metadata lookup, outside this diff.

## Test review and verification

- `test_indexer_refuses_locator_change_after_snapshot_without_persisting_source_rows` (`test_multi_source_indexing.py:285-322`) is behavioral: it mutates the locator after snapshot capture, expects a failure before association, and confirms a later independent source still indexes. It exercises the duplicate/reuse recheck path.
- `test_association_write_uses_pre_mutation_snapshot_observation` (`:325-368`) is behavioral: it replaces the locator inside the upsert seam after the final guard, confirms probe/sample read a different private path with original bytes, and checks the stored digest/size/mtime/time reflect the earlier observation. This intentionally documents the post-guard race boundary.
- Duplicate-locator coverage (`:370-401`) checks one committed sample row and two associations across restart. Historical-observation and last-location coverage (`:404-451`) mutates a path, reopens the generation without rewriting the stored observation, removes one duplicate, then removes the last association and verifies deactivation. These cover the requested C/D lifecycle cases; no duplicate-locator collapse or restart rewrite regression is apparent.

Commands run:

- `git diff --stat 33cfc22825970c1839e118a6f5769b593587245c..9fda5902049a29da2f88425cad46e89a3196f373`
- `git diff --name-only 33cfc22825970c1839e118a6f5769b593587245c..9fda5902049a29da2f88425cad46e89a3196f373`
- `git diff --find-renames --find-copies 33cfc22825970c1839e118a6f5769b593587245c..9fda5902049a29da2f88425cad46e89a3196f373 -- experiments/persistent_local_index/indexer.py tests/vip_fvs/integration/test_multi_source_indexing.py`
- Targeted `rg`/`nl` source and consumer inspection.
- `pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py` — unavailable (`pytest: command not found`).
- `python3 -m pytest -q tests/vip_fvs/integration/test_multi_source_indexing.py` — unavailable (`No module named pytest`).

## Deferred / open concerns

- The final locator guard cannot bind mutable filesystem state atomically to the subsequent SQLite commit. Current comments accurately describe this as bounded, best-effort change detection; stricter identity would require a separately designed contract.
- Runtime execution of the tests was not possible in this lane because pytest is absent. The review is based on diff and static path/lifecycle inspection.
