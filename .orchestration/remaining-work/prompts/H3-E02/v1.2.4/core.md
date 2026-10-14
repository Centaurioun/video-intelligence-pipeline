# H3-E02 Frozen Core h3-e02-core-v1.2.4 — authority evidence contract successor

**Status: OWNER-AUTHORIZED DESIGN/REVIEW PROPOSAL ONLY. NOT ACCEPTED, NOT LAUNCHABLE, AND NOT IMPLEMENTATION AUTHORIZATION.** This successor records the owner's selected E02 boundary for non-scalar Unicode. Independent review of exact v1.2.4 bytes and owner review remain required before any authority-related source work. Provider selection, trust bootstrap, credentials, production human authentication/activation, Atlas adoption, operational READY, Gate promotion, protected media, and export remain unauthorized.

## Immutable history and exact parent

This is a new version based on the exact v1.2.3 core at commit `731703170e26a251e455ab6b0df27fda824ffd3b`, tree `50b9a8fd9ff170f067ef2706cd833b71ace2a271`. Parent `core.md`: Git blob `54115009ebfd1b4db1f13f250da597d806d875c5`, SHA-256 `0df2b977ba68334ff72517829058b3c9e7bf8d3805a5bc1af28bc9da17c3debd`. Parent `core.json`: Git blob `fd5c9706f40003e2406ae99c9edb0ffd4db8d076`, SHA-256 `ec4ea2216eb614d6aa12238657faef34d8dcb9d2cef7c84bbeeab40d15ff33d6`.

Preserve all prior E02/E03 cores, source candidates, decisions, artifacts, and reviews unchanged; no prior review or test transfers. Exact historical v1.1.1 is commit `57b7d3d45a9b8f78f3a565f58a893b47cb425610`: core.md blob `469ce46179109c629c8a9deaf9a6df98dc4a27cf`, SHA-256 `f8ce36336153e7481e53c05412ae6b09cc592094d439cb5ee44f6e62e76c8ee3`; core.json blob `6057a5db2b8752e88aeaf57c07e916415b2ab836`, SHA-256 `fe13b00b43f6855f51eb2c30cd7f8ce1a36268c0ec3b23d20d3f303bbab3eb16`. v1.2.0/v1.2.1 `REVISE` and v1.2.2 `ACCEPT_WITH_LIMITS` records remain historical. E01 hard dependency, request/refinement identity and source-native PTS/timebase rules remain; E03 is unchanged and not ready.

## Owner-selected Unicode boundary

The owner selected this boundary for E02: **refuse identity strings that are not sequences of Unicode scalar values encodable as strict UTF-8 at the E02 decision boundary.** This includes Python strings containing unpaired surrogate code points. Refusal occurs before verification or decision publication and leaves decision history unchanged. Do not normalize, case-fold, trim, truncate, replace, or otherwise transform the input.

This is an intentional E02 acceptance restriction even where an upstream E01/E02 validator accepts a broader Python `str` value. It does not change upstream validators or rewrite historical values. This contract makes no claim that every string accepted upstream is accepted by E02. Every identity string admitted to canonical context must first encode with strict UTF-8; its exact bytes are then represented as canonical unpadded base64url. Decode must yield valid UTF-8 Unicode scalar values, and re-encoding those exact bytes without padding must reproduce the exact input. No additional identifier length cap is introduced; implementations refuse resource exhaustion without truncating or changing an identity.

## Canonical decision context `VIP-E02-AUTHCTX-1`

The decision writer constructs exactly these required JSON fields in this top-level order:

`profile`, `issuer_id_b64u`, `subject_id_b64u`, `evidence_id_b64u`, `action`, `editorial_scope_b64u`, `review_bundle_id_b64u`, `review_bundle_sha256`, `source_revision_b64u`, `source_sha256`, `refinement_id_b64u`, `refinement_evidence_sha256`, `target_plan`, `action_nonce`.

The `*_b64u` identity fields encode the exact strict-UTF-8 bytes of the corresponding admitted original identity string using canonical unpadded base64url. The identity fields include issuer, subject, evidence, editorial scope, ReviewBundle, source revision, refinement, and any bound target-plan revision. There is no Unicode normalization, case folding, trimming, truncation, or replacement. The owner-selected Unicode refusal boundary above applies to every such input before encoding.

Other exact values:

- `profile` is exactly `VIP-E02-AUTHCTX-1`.
- `action` is exactly one of `ACCEPT`, `REJECT`, `MODIFY`.
- Every `*_sha256` field is exactly 64 lower-case ASCII hexadecimal characters.
- `target_plan` is exactly `{"state":"BOUND","revision_b64u":"<canonical base64url UTF-8 revision>"}` or exactly `{"state":"NONE"}` only for a contractually planless action. The nested key order is fixed as shown. Missing, null, or implicit target values are refused.
- `action_nonce` is exactly 22 ASCII base64url characters. Decode without padding to exactly 16 bytes, then re-encode without padding and require exact equality, including canonical final pad bits.

Canonical context bytes are exact ASCII JSON with fixed field order, fixed nested order, no whitespace, fixed keys, and permitted values that require no escaping. Numbers, booleans, nulls, unknown/duplicate/missing keys, alternate encodings, invalid values, and any byte string that does not equal canonical re-encoding are refused. Context digest is SHA-256 of ASCII `VIP-E02-AUTHCTX-1`, one NUL byte, then canonical context bytes. This binds admitted opaque identity strings without changing upstream validators.

Evidence timestamps are not context fields. Signed evidence/verifier output encodes `issued_at`, `expires_at`, `verified_at`, `valid_through`, and revocation-observation times as non-negative unsigned 64-bit Unix epoch seconds, canonical base-10 integers with no sign, fraction, exponent, or leading zeros except `0`. Clock source/skew, evidence-age maximum, revocation freshness maximum, and unavailable-status behavior require a separately approved provider profile; none is selected here.

## Trusted verifier and fail-closed checks

The request carries only opaque authority evidence and decision context. It cannot choose a verifier, mode, trust policy, handle, or success result. Production trust can be established only at process bootstrap under a separately owner-approved immutable policy. The writer accepts results only from that bootstrapped verifier handle with matching policy identity. Fixture/mock trust is test-only and rejected by production mode. Without an approved provider/policy, production human decisions are unavailable.

The verifier authenticates trusted issuer and subject/provenance, editorial scope, exact canonical context digest, evidence ID and nonce, signed issue/expiry, and policy-required revocation/freshness. Immediately under the collection lock before append, the writer checks trusted `verified_at` and `valid_through` plus current validity and freshness. Missing, malformed, untrusted, expired, revoked, stale, replayed, improperly scoped, or mismatched evidence refuses without publication. No unapproved provider/network call is authorized.

## Atomic evidence consumption and publication

Issuer-scoped evidence ID and action nonce are each single-use. Under the collection-wide lock, validate complete authoritative history, reject reuse by a different decision, perform final verifier/freshness checks, then publish one immutable no-clobber decision containing both consumption keys and the bound context. That record is the logical consumption/lineage linearization point; a separate nonce reservation is forbidden. Exact same-record replay is idempotent; any different reuse refuses. Derived indexes are non-authoritative. Corrupt, missing, truncated, or unreadable history blocks publication until explicit recovery. Pre-publication refusal leaves history unchanged; after publication, acknowledgement loss resolves by rereading the exact record.

This is a logical contract invariant and not a claim of crash-safe storage. The filesystem/database backend, lock identity/ownership, cross-process exclusion, atomic no-clobber primitive, durability and recovery behavior are not established here. A later separately authorized implementation design must verify all of them for the actual backend; otherwise publication refuses. This contract review authorizes no source implementation.

## Authority separation and preserved E02 behavior

This capability authorizes one editorial act for one exact context. It does not grant owner authority, operational lease, controller admission, READY, protected/archive media access, source mutation, production/export/publication/distribution permission, Gate promotion, provider access, or model authority.

Preserve immutable ReviewBundle behavior; v1 read compatibility without rewriting historical bytes and v2 creation; distinct ACCEPT/REJECT/MODIFY; planless terminal REJECT; planless MODIFY requiring a new/refined review; verified ACCEPT as sole E03-eligible class; exact plan revision; no model/tool decision or automatic ACCEPT/PASS; E01 hard dependency; exact source/refinement/request identity; source-native PTS/timebase semantics; and all historical E03 pins. Historical upstream strings remain unchanged; E02 refuses non-scalar Unicode inputs as specified above. Legacy decisions without this evidence remain historical only. Reconcile E03 only after an independently accepted E02 candidate.

## Limitations, owner decisions, and review gate

The contract addresses caller-asserted identity/success, context substitution, evidence/nonce replay, expiry/revocation/freshness under a future approved policy, scope confusion, mock/production trust-domain confusion, and publication races. It does not prove storage crash safety or defend against trusted provider/verifier compromise, credential theft before revocation, host compromise, or whole-state rollback.

Owner approval remains required for provider and trust bootstrap/policy owner, credential/key lifecycle, clock/skew source, evidence/revocation freshness limits, any network authority, residual threat acceptance, and production activation. Request fresh independent architecture/security review bound to exact v1.2.4 core bytes, covering canonical encoding, the explicitly narrowed Unicode acceptance boundary, replay/atomicity, freshness, trust bootstrap, and honest storage limits. Documentary review runs no tests and cannot authorize source implementation. Owner agreement to the Unicode boundary is recorded separately; it is not acceptance of the full design, implementation authority, provider approval, Atlas adoption, or E03 readiness.

Prohibited: real authentication implementation/activation; provider/key/credential operation; owner grants, leases, admission or READY; protected media, source mutation, export; provider/cloud calls, model downloads/inference, Gate promotion; canonical-main mutation, remote push, destructive Git; historical contract/artifact rewrite.

Current disposition: `DESIGN_REVIEW_PENDING`; no implementation, Atlas adoption, E02 acceptance, E03 readiness, or operational capability is asserted.
