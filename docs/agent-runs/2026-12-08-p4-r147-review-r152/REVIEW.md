# P4 R147 Successor Independent Review

**Goal:** `VIP07-SUCCESSOR-20261208-R152`  
**Lane:** `VIP07-P4-R147-REVIEW-R152`  
**Candidate:** `192c825de3826a7155f0013f46d73fed642da276`  
**Tree:** `6fbdb252718d6d4fd3a0268145212dc3066c15b2`  
**Base reviewed-but-rejected candidate:** `c83d64df758f2e282f296fbed31ef772ac4b9bcd`  
**Disposition:** `PASS_FOR_NARROW_R147_COMPATIBILITY_SCOPE` — the prior review finding is repaired in the reviewed scope; this does not accept integration, composed R145+R147 behavior, or any Gate/production status.

## Review result

The successor restores `_exact_object` to its original shallow field copy followed by canonical JSON validation. Recursive detachment now occurs only in `_video_identity_expected_coverage`, called from `VideoBuildSpec` identity validation before expected coverage is canonicalized. The identity path can therefore project nested immutable occurrence bindings while append-time and temporal-binding callers continue through the original canonical serializer/error path.

Mutable fixture specs and recursively immutable equivalents produce equal `VideoBuildIdentity` values and expected-coverage digests. The test also compares canonical bytes to the mutable fixture baseline and verifies the immutable authority objects remain unchanged. Scalar values are passed through without coercion; malformed nested mappings are rejected by canonical serialization.

The added append-time regression exercises a malformed nested `authorization_ref`. It observes `CANONICAL_JSON_VALUE_INVALID` and verifies vector bytes and committed generation counters remain unchanged. The temporal-binding regression observes the same original error category. These results support the narrow behavior correction. They do not establish that a previously unauthorized binding could be persisted; no such claim is made.

The original independent R147 review identified shared `_exact_object` detachment as a scope expansion and noted that append authorization comparison still existed. The successor addresses the helper-scope issue without changing that authority comparison. The receipt records the earlier rejected candidate's append-time and temporal-binding category regressions as RED. I reviewed that record and the prior review memo; I did not independently rerun the old candidate's RED tests.

## Scope and evidence

The candidate diff contains exactly the three authorized paths:

- `experiments/persistent_local_index/video_persistence.py`
- `tests/vip_fvs/unit/test_video_build_spec_compatibility.py`
- `docs/agent-runs/2026-12-08-p4-r147-build-spec-compat/RECEIPT.md`

The canonical serializer, schema, and public API are unchanged in the candidate diff. The code change is limited to identity validation helper wiring. The receipt correctly describes the R145 loader/composed paths as unedited and R145+R147 composed verification as deferred. Its optional external reference-pack source/map integrity check is recorded as `SKIPPED / NOT_OBSERVED`; I did not rerun that workspace verifier.

## Verification performed

Using the candidate checkout as the project source (`PYTHONPATH` pointed at that checkout) and the existing project pytest executable at `/Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/pytest`:

- `tests/vip_fvs/unit/test_video_build_spec_compatibility.py` — **7 passed**
- `experiments/persistent_local_index/tests/test_video_persistence.py` — **59 passed**
- `tests/vip_fvs/unit/test_video_retrieval.py` — **23 passed**
- `tests/vip_fvs/integration/test_video_reference_qualification.py` — **10 passed**
- `test_synthetic_identity_and_manifest_match_independent_golden_digests` — **1 passed**

The candidate commit signature verified successfully. `origin/codex/vip07-p4-r147-build-spec-compat-20261208` resolved to the exact candidate SHA `192c825de3826a7155f0013f46d73fed642da276`. `git diff --check` passed for the candidate commit, and its changed-path list matched the three files above.

No candidate edits were made. No media, provider, model, archive, production, Gate, integration, or main-branch activity was performed.
