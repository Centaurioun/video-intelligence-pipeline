# V5 RED evidence

- Base under test: `f2480ddf13a0c7e6f779eaebc84f4edca5dd6a75`
- Test added before product edits: `tests/vip_fvs/adversarial/test_v5_semantic_identity.py`
- Command:

  ```text
  PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/pytest -q tests/vip_fvs/adversarial/test_v5_semantic_identity.py
  ```

- Result before implementation: `1 failed, 2 passed`.
- Failing behavior: `test_service_rejects_revision_alias_and_accepts_canonical_id` reported
  `Failed: DID NOT RAISE` because `_validate_prepare_authorization()` accepted
  `semantic_space_id == frozen_revision` and did not accept the canonical semantic-space
  identity path.
- This established the V5 service identity defect before the product implementation was edited.
