# Lane G — synthetic fixture recipes

- **Run/lane:** `run-20260921-functional-vertical-slice-milestone / G`
- **Base:** `c3c7420dd14004451ef6d827369ad72176065972`
- **Executor:** Codex, requested/effective policy `gpt-5.6-luna`, reasoning `medium` (Luna Medium)
- **Status:** COMPLETE

## Scope and implementation

Added only the assigned test fixture paths:

- `tests/vip_fvs/fixtures/README.md`
- `tests/vip_fvs/fixtures/cfr_4s_shape.json`
- `tests/vip_fvs/fixtures/vfr_nonuniform.json`
- `tests/vip_fvs/fixtures/materialize.py`

Recipes are deterministic JSON timing oracles. They retain presentation-order
integer PTS, exact rational timebase, explicit final-sample duration, frame
identity/ordinal, and expected coverage. The CFR control is the approved
`1/25` sequence `(0,13,25,38,50,63,75,88)` with a 12-tick tail (exactly four
seconds). The VFR recipe is the approved nonuniform `1/1000` sequence
`(0,40,80,160,280)` with a 500-tick tail and deltas `(40,40,80,120)`.

`materialize_fixture` writes only a disposable digest-bound source descriptor
under a caller-provided `tmp_path`; no generated media, index, database, or
runtime artifact is checked in.

## Verification

```text
python3 recipe-load/materialization smoke: PASS
git diff --check: PASS
```

Commit: `9c60b6aabb261df4109a19124b29c770d78a868a`

No blockers. Parent should cherry-pick this commit; no canonical-main merge or
remote push was performed by this lane.
