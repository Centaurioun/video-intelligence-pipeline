# M2 Final Exact-Head Review

**Disposition:** READY_WITH_NOTES
**Base:** `a3b3509378f965ec8e6e6978a99a95506b4428bc`
**Head:** `0487551ea9a649530aa0690a0a5bac6b03d4a2a4`

## Strengths

- The VFR integration test uses a generated decodable video, indexes and queries it through `PersistentLocalSemanticIndexEngine`, and compares every returned integer PTS and rational timebase against independent FFprobe container evidence.
- It verifies nonuniform PTS, persistent ranked results, source digest provenance, and retains the separate refinement assertion that a semantic POINT remains `MATCHED` and nonbinding.
- `sample_one_pass` now rejects duplicate decoded-frame PTS. Strictly increasing input is still accepted, and already nonmonotonic input remains refused.
- The new duplicate-PTS unit regression passed.

## Issues

### P0 — None

### P1 — None

### P2 — None

### P3 — None

## Declined to judge

- Authentic model/media execution and hosted CI were outside this Goal's authority and were not exercised.
- I did not rerun the FFmpeg-heavy integration suite while the shared fixture-resource lease was assigned to M4 repair. The worker reported the generated persistent-engine VFR integration suite as **2 passed**; the earlier M2 candidate focused suite reported **22 passed, 10 skipped**. I independently inspected the final test diff and ran the duplicate-PTS regression.
- Effective runtime model metadata was not observable.

## Verification

- `git diff --check a3b3509378f965ec8e6e6978a99a95506b4428bc..0487551ea9a649530aa0690a0a5bac6b03d4a2a4` — clean.
- `PYTHONPATH=experiments:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest experiments/persistent_local_index/tests/test_media_pts.py -q -k duplicate_pts` — **1 passed, 27 deselected**.

The initial invocation without `PYTHONPATH=experiments:src` failed during conftest import (`persistent_local_index` unavailable); this was environment setup, not a behavioral test result. The corrected invocation passed.

## Assessment

**Ready to merge?** Yes, with the verification limits above recorded.
The duplicate-PTS ambiguity gap is closed, and the source-native timing evidence is generated-fixture based, persistent-engine produced, and independently compared to container timestamps. This does not establish authentic retrieval quality or frame-accurate edit authority.
