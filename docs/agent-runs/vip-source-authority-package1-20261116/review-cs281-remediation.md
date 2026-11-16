# PR #281 Focused Remediation Review

- Run: `vip-source-authority-package1-cs281-20261116`
- Lane: `review-final-remediation`
- Base: `c4916d87bef33cccba4ca960f7a03d817a6fc799`
- Candidate: `c01a33a8f6efd1d54cf844edbe22aa24ab3b86a0`
- Disposition: no blocking correctness or security regression found in the remediation diff.

## Review

The verification split is cohesive and preserves the public four-argument `verify_grant` API. `verify.py` retains the same order: require an explicitly configured verifier, parse the grant, match exact purpose/operations/artifact/retention/scope, validate issue/expiry, resolve the issuer/fingerprint, then verify the exact domain-separated payload bytes. The exception type remains importable from `vip_fvs.source_authority.verify` because it is imported there from `verification_policy.py`. `VerifiedGrant` still reports `UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER` and `revocation_checked=False`. Imports are acyclic; the new modules perform no source or network access.

The DISCOVER constructor now rejects non-`DiscoverMember` entries with `GrantContractError` before dereferencing `occurrence_id`. The malformed-member regression test is meaningful and covers `None`, string, and dictionary members.

## Non-blocking existing typed-input gap

`ProcessScope.__post_init__` (`contracts.py:102`) and `CacheReadScope.__post_init__` (`contracts.py:121`) call `_HEX.fullmatch` without first checking that the digest is a string. Constructing either scope with `None` raises Python `TypeError` rather than `GrantContractError`. This behavior predates this diff and still fails closed, but strict malformed typed-scope refusal coverage would be stronger with a type guard and focused tests. This does not enable verification or widen authority.

## Verification

- `PYTHONPATH=src:experiments /tmp/vip-source-authority-package1-venv/bin/python -m pytest -q tests/vip_fvs/unit/test_source_authority_contracts.py tests/vip_fvs/unit/test_source_authority_verify.py` — **53 passed**.
- `git diff --check c4916d87bef33cccba4ca960f7a03d817a6fc799..c01a33a8f6efd1d54cf844edbe22aa24ab3b86a0` — passed.
- Manual malformed-input probe reproduced the existing digest `TypeError` for `ProcessScope` and `CacheReadScope`.
- No implementation/test changes made by reviewer.
