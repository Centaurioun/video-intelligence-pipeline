# H3-D04 Exact Candidate Independent Review

- Candidate: `e50f00ece3e2a0bd5611d952e16f96864fac5082`
- Tree: `b78f1b44785372c625e84fa1d52b5200399ed008`
- Evidence HEAD reviewed separately: `58902f92bd21127c2110dfec01d8bb243568028f`
- Review scope: `src/gate1/artifacts.py`, `tests/gate1/unit/test_artifacts_verifier.py`, Gate-1 verifier/schema, and the H3-D05 frozen core.
- Review mode: read-only.

## Finding

**Blocker — D05 fixture determinism is not enforced.** In `tests/gate1/unit/test_artifacts_verifier.py:193-196`, the candidate changes `failure_ledger.json.occurred_at` to two real ISO timestamps and asserts that `verify_artifact_set` accepts both. H3-D05 requires generated benchmark fixtures to use `occurred_at="SYNTHETIC_FIXED"`. The current verifier constrains synthetic embedding runtime/resource observations but does not constrain the failure-ledger timestamp. Thus the test blesses a measured timestamp in a generated synthetic closure. This exceeds identity-only normalization and makes the candidate unsuitable for D05 re-adoption without a bounded repair.

Suggested remedy for the next repair candidate: preserve the path-specific identity projection, require the D05 synthetic fixed value during synthetic verification, and change this test to assert that non-fixed timestamps are refused while separately demonstrating identity projection behavior without treating such measured timestamps as valid generated fixtures.

## Checks with no finding

- Exclusions are scoped to three artifact-relative paths: embedding envelope `wall_time_ms`, embedding resource-observation `wall_time_ms`, and root-level failure-ledger `occurred_at`.
- `cpu_time_ms`, `peak_memory_bytes`, `bytes_read`, scientific fields, references, and policy expiry remain identity-relevant.
- Identity calculation builds a projection and does not mutate stored bytes; independent reconstruction confirmed unchanged serialized bytes.
- Arbitrary top-level and nested `occurred_at` fields remained identity-relevant in adversarial reconstruction.
- Candidate SHA/tree were confirmed from Git metadata; the distinct evidence HEAD was not mistaken for the product candidate.

## Verdict

**NEEDS WORK.** No other actionable findings. Declined to judge: none.
