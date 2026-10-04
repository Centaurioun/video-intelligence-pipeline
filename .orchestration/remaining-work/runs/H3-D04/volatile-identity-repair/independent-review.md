# Independent feature review — D04 volatile identity repair

- Goal: `H3-D04-VOLATILE-IDENTITY-NORMALIZATION-BOUNDED-REPAIR`
- Lane: `H3-D04-VOLATILE-IDENTITY-REVIEW-20261005`
- Frozen base: `568095a1ad3caad120abeacbdd8cf0492f1f9b35`
- Reviewed head: `e50f00ece3e2a0bd5611d952e16f96864fac5082`
- Product tree: `b78f1b44785372c625e84fa1d52b5200399ed008`
- Verdict: **PASS — no blocker or actionable defect found in requested scope.**
- Blocker state: `NONE`

## Scope and evidence

Observed the requested branch at the exact HEAD. The diff from BASE to HEAD contains only:

- `src/gate1/artifacts.py`
- `tests/gate1/unit/test_artifacts_verifier.py`

Reviewed the H3-D04 Frozen Core and field classification, artifact schemas/registry, and the changed implementation/tests. Frozen Core excludes volatile execution time observations from scientific identity. The implementation replaces global recursive key-name stripping with three artifact-relative paths: embedding envelope `wall_time_ms`, embedding envelope `resource_observations.wall_time_ms`, and failure ledger root `occurred_at`.

## Findings

No blockers, suggestions, or nits.

The path-aware recursion retains matching measurement names elsewhere and retains resource observations such as `cpu_time_ms`; policy expiration, scientific/result fields, provenance, failure semantics, and references remain included. Array traversal preserves the enclosing path, so the designated envelope paths apply to each JSONL row without broadening to unrelated records or nested objects. `identity_digest_map` applies a read-only projection after loading artifact bytes; serializer/storage code is unchanged. The tests verify accepted closures differing only in failure-ledger time, unchanged stored bytes, deterministic identity for both wall-time paths, identity sensitivity for scientific/provenance/policy fields, and continued artifact-closure refusal.

D05 remains fail-closed for measured synthetic runtime/resource values in `src/gate1/verify.py`; the added normalization tests explicitly expect rejection by the verifier while checking the identity helper separately. No verifier acceptance condition or artifact schema was weakened in this diff.

Focused tests were not run as part of this read-only review; conclusions are from static inspection of the exact immutable candidate and its tests.
