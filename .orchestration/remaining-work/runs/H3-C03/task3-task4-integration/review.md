# H3-C03 Task3 + Task4 Integration Review

- Lane: `VERIFY-C03-T3T4-01`
- Base: `786b5a14b8d40452e74edb0e1fc903cc821d533b`
- Candidate: `d9d37c616ba38d30b3981af6123e81c5f881ca58`
- Candidate tree: `60061a680c4b94853383edd5d8827bca856972d6`
- Scope: assigned five source/test paths only; review was read-only for product and test paths.

## Strengths

- `put_revocation` serializes decision validation, the one-revocation-per-decision scan, record creation, and authority-event publication under a per-store lock. This closes the simultaneous-distinct-revocation race while leaving a pre-event crash unresolved rather than silently completing it.
- Typed record identity now maps explicitly from kind to identity field, avoiding accidental selection of `decision_id` for a revocation.
- Policy resolution binds exact scope/view fields, checks issuer role/configuration, trusted-time effectiveness, revocation status, and before/after registry and authority generations.
- Source-view acquisition fails closed on caller-forged stability leases, mismatched generation observations, malformed captures, and digest mismatch. It does not enumerate members, and refusals retain `NOT_OBSERVED` availability/completeness.
- Tests exercise the public store revocation API for idempotence, identity conflicts, concurrent publication, and crash-before-event behavior. Task4 tests cover immutable-snapshot success, lease refusal, exact-view binding, time, revocation, unresolved state, drift, and no-enumeration behavior.

## Critical / Important / Minor issues

No critical or important correctness/security defect found in the reviewed paths.

🟡 **Minor — Add an end-to-end Task4 revocation-path test**
`tests/vip_fvs/unit/test_source_view_and_policy.py:365-385`: this policy-resolution test seeds a revocation record and event through lower-level synthetic primitives, because the test store does not expose the production `put_revocation` API. The production store API is independently covered in `test_enumeration_store.py`, but the integration seam is not exercised together. Consider adapting the synthetic store fixture to use the public writer and assert that `resolve_scope_policy` refuses the policy after public revocation.

## Recommendations

- Keep the authority-generation snapshot as the consumption boundary: downstream execution should compare its resolved generation with current authority before materializing enumeration work, so a revocation committed after resolution cannot be treated as current authorization.
- Add the combined public-writer-to-policy-resolver test described above when the synthetic fixture supports the production writer contract.

## Declined-to-judge behaviors

- Whether every legitimate source adapter can provide a truly immutable snapshot token is adapter/runtime-specific and is not established by these unit tests.
- Whether all downstream Task5 consumers enforce the resolved authority generation is outside this candidate's five-path scope.

## Assessment

**APPROVE WITH MINOR SUGGESTION.** No blocker. Candidate diff is limited to the five expected source/test paths. Tests were inspected but not executed in this review lane.
