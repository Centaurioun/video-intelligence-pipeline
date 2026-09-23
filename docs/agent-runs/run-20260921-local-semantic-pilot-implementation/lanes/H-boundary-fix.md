# Lane H — production boundary fix

- Status: COMPLETE
- Lane: `H-boundary-fix`
- Base SHA: `3371cf041c63135ca7199faef9941d242fa66216`
- Effective model/reasoning: `gpt-5.6-luna` / `medium`
- Scope: `src/vip_fvs/retrieval_adapter.py`, `src/vip_fvs/coordinator.py`

## Changes

1. An explicitly supplied local image/text embedding runtime and
   `SemanticSpace` now take precedence over the compatibility
   `fake_embedder=True` flag. The adapter forces `fake_embedder_used=False`
   and preserves the supplied semantic-space identity; partial explicit
   configuration fails closed.
2. Real-mode coordinator invocations now load/check owner authorization before
   source-file validation and before runtime/service/model/decode/index work.
   Missing authorization therefore reports `REAL_MEDIA_AUTHORIZATION_REQUIRED`
   even when the source path does not exist. Existing fake-mode behavior is
   unchanged.

## Verification

- `python3 -m compileall -q src/vip_fvs/retrieval_adapter.py src/vip_fvs/coordinator.py` — PASS.
- `git diff --check` — PASS.
- Pytest was unavailable in this lane (`pytest` and `python3 -m pytest` are not installed).

## Commit

This memo and the two source changes are committed in the lane commit reported
in the handoff.
