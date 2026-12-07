# P1 Video Identity Compatibility Repair — 110A

## Scope and disposition

Architect Ruling 110 confirmed that the VIDEO_REFERENCE branch reads nonexistent
`VideoIdentity.generation_id` and `.revision_id` attributes when a startup
`VideoBuildSpec` is supplied. This repair changes only those two accesses in
`src/vip_fvs/reference_admission.py`, to the actual fields
`video_generation_id` and `video_revision_id`. It adds one supplementary
integration test module. No identity type, runtime identity, admission policy,
refusal code, or frozen acceptance module was changed.

## Test-first evidence

The new tests use the persisted synthetic target and registered two-frame
reference fixture from the frozen P3-A module, an actual non-null
`VideoBuildSpec`, `build_video_identity`, and the checked synthetic runtime.
On unchanged P1 source, the new module produced **3 failed, 1 passed; exit 1**.
The valid, wrong-generation, and wrong-revision cases all reached
`AttributeError: 'VideoIdentity' object has no attribute 'generation_id'` at
`reference_admission.py:790`; the wrong-space case refused at its existing
space check before reaching the defect. Full baseline output is in
`evidence/f110-01-red.txt`. Chronological RED predates the original P3-C work
and remains `NOT_OBSERVED`; this is genuine 110A pre-fix RED.

## Verification

All commands used the existing cached CPython 3.13.18 environment, with
`PYTHONPATH=src:experiments:/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages`.

| Command group | Result |
| --- | --- |
| `test_p1_video_build_identity_110a.py`, `test_reference_consumption_integration.py`, `test_reference_admission.py` | **60 passed**, exit 0 |
| `test_image_reference_retrieval.py`, `test_video_retrieval_persistence.py` | **31 passed**, exit 0 |
| `git diff --check` | exit 0 |

Raw test outputs are preserved in `evidence/`. The frozen P3-A test blob remains
`e57f125b6db9eef92236b75f7fa93e8792f48721`. The composed P3 acceptance suite
will be rerun after the approved repair is integrated with P3-B/P3-C; P3-C
remains paused pending the signed checkpoint's independent review.

## Checkpoint boundaries

This is an isolated repair candidate only. Do not publish it directly to the
established engineering branch. Integrate through the controlled P3 feature
branch path only after independent review. `P3-C`'s paused changes remain in its
separate worktree.
