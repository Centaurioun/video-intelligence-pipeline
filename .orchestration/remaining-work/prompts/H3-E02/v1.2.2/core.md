# H3-E02 Frozen Core h3-e02-core-v1.2.2 — authority evidence contract successor

**Status: OWNER-AUTHORIZED DESIGN/REVIEW PROPOSAL ONLY. NOT ACCEPTED, NOT LAUNCHABLE, AND NOT IMPLEMENTATION AUTHORIZATION.** Independent review of exact v1.2.2 bytes and owner review are required before any authority-related source work. Provider selection, trust bootstrap, credentials, production human authentication/activation, Atlas adoption, operational READY, Gate promotion, protected media, and export remain unauthorized.

## Immutable history and lineage

This is a new version; preserve all historical E02/E03 contracts, candidates, artifacts, decisions, and reviews unchanged. No earlier review/test transfers. Exact historical v1.1.1 is commit `57b7d3d45a9b8f78f3a565f58a893b47cb425610`: core.md blob `469ce46179109c629c8a9deaf9a6df98dc4a27cf`, SHA-256 `f8ce36336153e7481e53c05412ae6b09cc592094d439cb5ee44f6e62e76c8ee3`; core.json blob `6057a5db2b8752e88aeaf57c07e916415b2ab836`, SHA-256 `fe13b00b43f6855f51eb2c30cd7f8ce1a36268c0ec3b23d20d3f303bbab3eb16`. The v1.2.0 and v1.2.1 `REVISE` reviews remain historical. E01's hard dependency, exact request/refinement identity and source-native PTS/timebase rules remain. E03 stays unchanged and not ready.

## Canonical decision context `VIP-E02-AUTHCTX-1`

The decision writer constructs and binds these required fields in this exact order:

`profile`, `issuer_id`, `subject_id`, `evidence_id`, `action`, `editorial_scope`, `review_bundle_id`, `review_bundle_sha256`, `source_revision`, `source_sha256`, `refinement_id`, `refinement_evidence_sha256`, `target_plan`, `action_nonce`.

Exact value grammar:

- `profile` is exactly `VIP-E02-AUTHCTX-1`.
- `issuer_id`, `subject_id`, `evidence_id`, `editorial_scope`, `review_bundle_id`, `source_revision`, and `refinement_id` each match ASCII `[A-Za-z0-9][A-Za-z0-9._:-]{0,127}`. There is no Unicode normalization or case folding.
- `action` is exactly one of `ACCEPT`, `REJECT`, `MODIFY`.
- Every `*_sha256` value is exactly 64 lower-case ASCII hexadecimal characters.
- `target_plan` is exactly one nested object with keys in this order and no others: `{"state":"BOUND","revision":"<TOKEN>"}` where `revision` matches the identifier grammar above; or `{"state":"NONE"}` only for a contractually planless action. No absent/null/default target is allowed.
- `action_nonce` is exactly 22 ASCII base64url characters `[A-Za-z0-9_-]{22}`. Decoding without padding must yield exactly 16 bytes; re-encoding those bytes as unpadded base64url must reproduce the exact input, rejecting noncanonical final pad bits.

Canonical bytes are the exact ASCII serialization of one JSON object: fixed top-level field order above; nested order as defined; no whitespace; fixed ASCII keys; string values contain only permitted unescaped ASCII characters; commas, colons, braces, quotes, and the required structural bytes appear exactly as JSON requires. Numbers, booleans, nulls, duplicate/unknown/missing keys, alternate escaping, invalid encodings, and any byte sequence that does not equal canonical re-encoding are refused. The context digest is SHA-256 of ASCII `VIP-E02-AUTHCTX-1`, one NUL byte, then the canonical context bytes.

Evidence timestamps are not fields of this decision context. Signed evidence and verifier output encode `issued_at`, `expires_at`, `verified_at`, `valid_through`, and revocation-observation times as non-negative unsigned 64-bit Unix epoch seconds, serialized as canonical base-10 integers with no sign, fraction, exponent, or leading zeros (except `0`). Clock source, skew, evidence-age maximum, revocation freshness maximum, and unavailable-clock/status behavior must be specified by the separately approved provider policy. No provider or threshold is selected here.

## Trusted verifier and refusal behavior

The request contains an opaque evidence envelope and decision context only. It cannot supply a verifier, production-mode setting, trust policy, handle, success value, or serialized verified capability. Process bootstrap may install a production verifier only under an immutable trust policy that has separately received owner approval. The decision writer accepts a result only through that bootstrapped verifier handle and checks its policy identity. Fixture/mock verifiers are test-domain-only and are rejected by a production writer. Without an approved provider/policy, the real-human E02 path is unavailable.

The verifier checks trusted issuer and subject/provenance, editorial scope, exact canonical context digest, evidence ID, nonce, signed issue/expiry, and provider-policy revocation/freshness. Under the publication lock immediately before append, the writer checks verifier-measured `verified_at`/`valid_through` and current validity, clock, and revocation/freshness status. Missing, malformed, unverifiable, untrusted, expired, revoked, stale, replayed, improperly scoped, or mismatched evidence refuses without publication. No unapproved provider/network call is authorized.

## Single-use evidence, append, and crash boundary

Issuer-scoped `evidence_id` and `action_nonce` are each single-use. Under a collection-wide lock, the writer validates complete authoritative history, rejects either key if used by a different decision, performs final verification/freshness checks, then publishes one immutable decision record containing both keys and all bound identities with no clobber. That one record is the **logical** consumption/lineage linearization point; an independent nonce reservation is forbidden. Exact same-record replay returns the existing record; different use of either key refuses. Rebuildable indexes are never authoritative. Missing, corrupt, truncated, or unreadable history blocks publication pending explicit recovery. Pre-publication refusal changes no record or consumption state; post-publication acknowledgement loss resolves by rereading the exact record.

These are contract invariants, not a claim that any particular filesystem or database satisfies crash-safe atomicity. No backend, lock identity, or lock ownership mechanism is selected here. Any later, separately authorized implementation design must identify and verify the actual backend's lock identity/ownership, atomic no-clobber publication primitive, durability boundary, and crash/recovery semantics. If those properties cannot be established, decision publication must refuse. This documentary review does not authorize that implementation design.

## Authority separation and retained E02 behavior

The capability permits one editorial act for its bound context only. It grants no owner grant, operational lease, controller admission, READY, protected/archive media, source mutation, production/export/publication/distribution permission, Gate promotion, provider access, or model authority.

Retain immutable ReviewBundle semantics, v1 readability without rewrite, v2 creation, distinct ACCEPT/REJECT/MODIFY, terminal planless REJECT, planless MODIFY requiring a new/refined review, verified ACCEPT as the sole E03-eligible outcome, exact target-plan revision binding, no model/tool decisions or automatic ACCEPT/PASS, E01 hard dependency, and source-native PTS/timebase identity. Historical decisions without v1.2.2 evidence remain historical and do not infer current authority. Preserve all E03 pins; reconcile E03 only after separate E02 candidate acceptance.

## Owner decisions, limitations, and review gate

Separate owner decisions remain necessary for the actual provider and trust bootstrap/policy owner, credential/key lifecycle, clock/skew source, evidence/revocation freshness limits, network authority if any, residual threat acceptance, and production activation. The contract does not protect against provider/verifier compromise, credential theft before revocation, host compromise, or whole-state rollback.

Request a fresh independent architecture/security review bound to exact v1.2.2 core.md/core.json bytes, including canonical byte grammar, replay/idempotency, locked freshness, trust bootstrap enforcement, and logical-vs-physical storage guarantees. Documentary review runs no tests and grants no source implementation. Any source work requires owner review of exact accepted contract, separate controller admission and implementation authorization, versioned implementation planning, and exact dependency/base/path/lease binding.

Prohibited: real authentication implementation/activation; provider/key/credential operation; owner grants, leases, admission or READY; protected media, source mutation, export; provider/cloud calls, model downloads/inference, Gate promotion; canonical-main mutation, remote push, destructive Git; historical contract/artifact rewrite.

Current status: `DESIGN_REVIEW_PENDING`; no source implementation, Atlas adoption, E02 acceptance, E03 readiness, or operational capability is asserted.
