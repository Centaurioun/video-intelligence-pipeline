# Lane O-fix — semantic representation identity remediation

## Preflight

- Run: `run-20260921-local-semantic-pilot-implementation`
- Lane: `O-fix`
- Branch: `agent/run-20260921-local-semantic-pilot-implementation/O-fix`
- Starting HEAD: `12bc6ba994253b59159c437ae2fa334b25dd9c3a`
- Requested base: `35818c19605785fa6157efb8dc5c71ae8eb2e79f`
- Effective executor: `gpt-5.6-luna`
- Effective reasoning: `medium`
- Write mode: `CANDIDATE_WRITE`
- Requested exclusive production path was `experiments/persistent_local_index/model_space.py`; the failing `_representation_id` seam is instead in `src/gate0/arms/semantic.py` on the downstream integration HEAD.

## Remediation

Updated `_representation_id` without changing its public call contract at the
embedding boundary. The deterministic ID now binds revision, window, attempt,
model identity, processor digest, preprocessing digest, and sampling-manifest
digest using canonical sorted-key JSON before hashing. This prevents reuse when
the source/window and vectors are unchanged but semantic-generation identity
changes. No model, media, network, or provider runtime was used.

## Verification

- Initial adversarial run could not start because `pytest` was not installed on
  PATH; the available `uv` runtime was used instead.
- `PYTHONPATH=src uv run --with pytest==8.3.3 --with numpy pytest -q tests/vip_fvs/adversarial/test_local_semantic_identity.py`: **8 passed**.
- `PYTHONPATH=src uv run --with pytest==8.3.3 pytest -q tests/gate0/unit/test_arms.py tests/gate0/unit/test_ranking.py`: **16 passed**.
- The broader local-semantic unit set was not runnable in the minimal runtime:
  first `persistent_local_index` required `experiments` on `PYTHONPATH`, then
  collection required unavailable `PIL`; no dependency was installed into the
  repository.
- `git diff --check`: PASS (before commit).

## Verdict

`READY_FOR_INTEGRATION` — focused adversarial and representation-arm tests pass.
Parent integration must explicitly accept the production-path scope correction.
