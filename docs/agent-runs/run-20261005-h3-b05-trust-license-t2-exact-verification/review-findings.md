# H3-B05 T2 Exact-Candidate Verification

## Disposition

`VERIFIED_FAIL_INTERFACE`

The T2 candidate's pending record is internally aligned with the required pending 224 semantics. The T2 schema cannot represent the positive source-trust state that the approved T4 interface explicitly needs for independent-gate tests. No T2 product file was changed.

## Git identity

- T1 verified contract/base: `3e50d77f3bfebd4d212a5ab7015fa3e2744d9564` (tree `3ad7d88fe81e4fe7ade21c972f38c5c21224dd4b`).
- T2 candidate: `007049681d9fb24133f9a1d8bd626eef58829053` (tree `2a0626cbe757e0171eaf00a9001a087504cd6ab7`).
- Merge base of T1 and T2: exactly the T1 commit.
- T2 parent: `5805623908dc37da940cc21e2c47f55ca7a22d6f`.
- Exact product delta: the requested schema and record only. No other candidate, run evidence, or product path appears in the T1-to-T2 diff.
- `origin/implementation/h3-b05-trust-license-t2-trust-root-20261005` resolves to the exact T2 candidate SHA; its tree is the exact T2 candidate tree.

## T1 policy alignment

The record fixes `trust_model=B_PLUS_D` and `purpose=LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. It binds the owner decision reference, explicitly represents owner identity as `NOT_OBSERVED` and decision time as null, and binds `huggingface.co`, canonical repository `google/siglip-base-patch16-224`, exact model identity and 40-hex revision, candidate ID, digest evidence slots, historical evidence references, and historical acquisition receipt/provenance. The repository namespace is explicitly insufficient by itself.

The digest interpretation is `BYTE_INTEGRITY_ONLY_NOT_PUBLISHER_AUTHENTICATION_OR_IDENTITY_AUTHORITY`. Non-claims include cryptographic publisher attestation, publisher signature and intent, legal clearance, production/deployment/redistribution permission, and current byte verification. Authority fields explicitly deny download and protected-media authority as well as production, deployment, redistribution, and candidate admission authority. Supplemental A/C evidence, review state, revocation triggers, and successor references are represented.

## Pending 224 semantics

The actual record is `PENDING_CANDIDATE_EVIDENCE`, `current_byte_verification=NOT_OBSERVED`, and `owner_approval_for_candidate=false`. Historical evidence references and artifact/acquisition digests are expressly historical. The identity digest and closed file-list digest remain `NOT_OBSERVED`; therefore no current 224 `SOURCE_TRUST PASS` can be inferred.

## Validation

- `python3 -m json.tool` passed on the schema, record, and refusal-probe result.
- No installed Draft 2020-12 validator was found; no dependency was installed. The verification-local probe uses a dependency-free evaluator for the schema keywords used here and passes the legitimate pending record plus all bounded refusal cases.
- Bounded refusal cases passed: broader purpose; each prohibited authority true; malformed revision; malformed digest; wildcard candidate binding; historical receipt promoted to current; removal of the cryptographic-publisher non-claim; and repository namespace treated as sufficient.
- `git diff --check` against T1 passed.
- Gitleaks over the T2 product directory found no leaks.
- No external evidence was gathered, no model was run or downloaded, and no Hugging Face/license-site access occurred.

## T4 interface review

The record has the fields T4 can consume as a pending trust-root input: candidate ID and identity digest state, exact repository/model/revision, purpose, authority, evidence/digest references, acquisition receipt, assumptions/non-claims, and review state. A T4 source-trust refusal can consume it without a T2 schema change.

However, the approved T4 plan also requires independent-gate behavior in which valid source-trust and license results can pass while processor or manifest-v2 fails. T2's schema makes a passing trust record unrepresentable: `review_state.status` is const `PENDING_CANDIDATE_EVIDENCE`; `current_byte_verification` is const `NOT_OBSERVED`; candidate owner approval is const false; owner identity may only be `NOT_OBSERVED`/null; and closed file-list/identity digests can remain absent with no schema-valid successor state that updates those fields. `immutable_record_id` is also fixed to this v1 ID despite the successor-link fields. T4 cannot construct a schema-valid positive trust-root fixture or consume a later evidence-complete successor under this schema.

This is a contract/interface blocker, not a claim that the pending 224 record is wrong. T2 must remain frozen under this verification task. The T1 owner must authorize a successor-capable schema contract before T4 can satisfy its planned pass-independence tests without bypassing the T2 schema.
