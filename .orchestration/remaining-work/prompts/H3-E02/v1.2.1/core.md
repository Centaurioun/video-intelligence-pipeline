# H3-E02 Frozen Core h3-e02-core-v1.2.1 — authority evidence contract successor

**Status: OWNER-AUTHORIZED DESIGN/REVIEW PROPOSAL ONLY. NOT ACCEPTED, NOT LAUNCHABLE, AND NOT IMPLEMENTATION AUTHORIZATION.** This exact version requires independent architecture/security review and owner review before any authority-related source work. Production identity provider selection, trust bootstrap, credentials, real-human authentication, activation, Atlas adoption, operational READY, Gate promotion, protected media, and export remain unauthorized.

## Immutable version and source provenance

This is a new version. Preserve all prior E02/E03 cores, source candidates, decisions, and review records unchanged; no prior review/test transfers. The exact v1.1.1 contract is historical commit `57b7d3d45a9b8f78f3a565f58a893b47cb425610`: `core.md` blob `469ce46179109c629c8a9deaf9a6df98dc4a27cf`, SHA-256 `f8ce36336153e7481e53c05412ae6b09cc592094d439cb5ee44f6e62e76c8ee3`; `core.json` blob `6057a5db2b8752e88aeaf57c07e916415b2ab836`, SHA-256 `fe13b00b43f6855f51eb2c30cd7f8ce1a36268c0ec3b23d20d3f303bbab3eb16`. Preserve both objects as historical evidence. E02 v1.1.1's implementation-admission boundary remains in force absent separate authorization.

The v1.2.0 review returned `REVISE`; its exact candidate and review remain historical. This v1.2.1 proposal responds to that review as documented in `docs/superpowers/specs/2026-10-14-h3-e02-human-authority-evidence-v1.2.1-review-response.md`. The existing `H3-E02-CORE-001` and current E01 hard dependency, request/refinement identity, source-native PTS/timebase, bundle behavior, and E03 separation remain to be reconciled against the exact implementation base before any later admission.

## Goal and scope

Specify an independently verifiable human editorial authority-evidence boundary for append-only E02 decisions. This artifact authorizes design and review only. It defines constraints on a future verifier boundary without implementing or selecting it.

## Canonical decision context: `VIP-E02-AUTHCTX-1`

The verifier and decision writer bind the exact context using this profile:

- Required fields in this order: `profile`, `issuer_id`, `subject_id`, `evidence_id`, `action`, `editorial_scope`, `review_bundle_id`, `review_bundle_sha256`, `source_revision`, `source_sha256`, `refinement_id`, `refinement_evidence_sha256`, `target_plan`, `action_nonce`.
- All fields are mandatory. Unknown fields, duplicate keys, implicit defaults, and non-canonical input refuse. IDs and enumerations use restricted ASCII; digests are exactly 64 lower-case hexadecimal characters. `action_nonce` is 16 cryptographically random bytes encoded as unpadded base64url. Timestamps are not free-form context fields: verified issue/expiry/freshness values are carried in the signed evidence and verifier result.
- `target_plan` is a tagged union: `{"state":"BOUND","revision":"<ASCII revision>"}` or `{"state":"NONE"}`. `NONE` is accepted only for a decision class whose E02 rule is planless; it is never treated as an omitted field.
- Canonical bytes are UTF-8 compact JSON with fields emitted in the listed order, no insignificant whitespace, exact ASCII identifier values, JSON string escaping only for required control characters, no floats, and no Unicode normalization. Parsers reject invalid UTF-8, noncanonical escaping, duplicate keys, and any representation that does not byte-match re-encoding.
- Context digest is SHA-256 over the bytes `VIP-E02-AUTHCTX-1\0` followed by the canonical JSON bytes. The prefix provides domain separation. Evidence signatures and persisted records bind this digest and profile ID.

## Trusted verifier boundary

1. A request carries only an opaque authority-evidence envelope and the decision data used to construct the canonical context. It cannot provide a verifier, mode flag, verified result, or production capability.
2. The verifier authenticates a trusted issuer, subject/provenance, editorial scope, exact context digest, signed issuance/expiry, unique evidence ID, action nonce, and provider-policy revocation/freshness observations. Missing, malformed, untrusted, expired, revoked, replayed, improperly scoped, stale, or mismatched evidence refuses.
3. A successful result is usable only as an in-process capability obtained from the verifier handle established by process bootstrap. The decision writer checks that handle and policy identity against the bootstrapped trust policy. It rejects serialized results, caller-provided handles, fixture/mock trust-domain IDs, and caller-authored success booleans.
4. Production mode is not an input field, environment toggle, or caller-selectable branch. A production trust policy and verifier may exist only after a separately approved real-provider design and owner authorization. If that approved policy/verifier is absent, the real-human decision path is unavailable and fails closed.
5. Test-only injected verifiers may create synthetic evidence only in an explicit fixture trust domain. Test trust cannot be promoted, converted, or accepted by a production writer.

The contract does not select an identity provider, trust root, clock service, key lifecycle, revocation source, freshness threshold, credential policy, or deployment. Each belongs in a provider-specific design and requires separate owner approval. A documentary reviewer cannot grant it.

## Validity and freshness at publication

The verifier result includes trusted `verified_at`, `valid_through`, verifier identity/version, trust-policy ID, and revocation/freshness observation identity. Under the publication lock, immediately before append, the writer requires the result to be valid through the atomic publication point. The provider-specific policy must define maximum evidence age, clock source and skew/failure rules, revocation freshness maximum, and behavior when the status source is unavailable. Missing policy, unavailable/stale status, failed clock check, expiry, or revoked status refuses. No threshold or provider is implied here.

The writer does not contact an unapproved provider or network service. Any required provider interaction is outside this authorization and must be separately approved. Until the approved verifier can supply current signed freshness evidence under its policy, production editorial decisions cannot publish.

## Atomic replay consumption and append-only publication

The trusted envelope contains issuer-scoped unique `evidence_id`; the bound context contains a unique 128-bit action nonce. Both are single-use. Under the existing collection-wide publication lock, the writer:

1. validates existing history and indexes fail-closed;
2. checks that `(issuer_id, evidence_id)` and `(issuer_id, action_nonce)` are unused;
3. performs final verifier, expiry, clock, and revocation/freshness checks;
4. atomically publishes one immutable no-clobber decision record containing both consumption keys, the context digest and bytes, evidence digest, verifier/policy/trust identity, subject/provenance, validity observations, and decision artifact identity.

That single decision record is the linearization and consumption point. Do not maintain a separately committed nonce reservation that can disagree with decision publication. Under the same lock, exact same-record replay returns the existing record idempotently; use of either key by any different record refuses. An index is rebuildable only from complete authoritative decision records; it is never authority itself. Missing, corrupt, truncated, or unreadable authoritative history blocks publication pending explicit recovery; do not repair by deleting or rewriting records.

Before atomic publication, refusal or conflict writes no decision and changes no consumption state. After publication, acknowledgement loss or process crash is resolved by rereading the exact record; the same record is idempotent, a different record is refused. This preserves append-only decisions, no-clobber, fork/cycle/dangling/cross-bundle/source/refinement rejection, and race-safe one-head lineage. A new verification never retroactively authorizes an older decision.

## Authority separation and E02 behavior

The capability permits only one editorial act for the exact context. It does not imply an owner grant, lease, controller admission, READY, protected/archive-media access, source mutation, production/export/publication/distribution permission, Gate promotion, provider access, or model authority.

Retain the existing E02 behavior: immutable ReviewBundle with no embedded decision; v1 read compatibility without rewriting old bytes and v2 creation; distinct ACCEPT/REJECT/MODIFY; REJECT terminal/planless; MODIFY planless and requiring a new/refined review; only verified ACCEPT eligible for E03; exact target-plan revision binding; model/tool principals cannot decide; no automatic ACCEPT/PASS. Preserve the H3-E01 hard dependency, exact request/refinement identity, and source-native PTS/timebase semantics. Do not infer frame authority from nominal FPS or seconds conversion.

Legacy decisions without v1.2.1 evidence remain historical and do not satisfy this authority contract. Do not rewrite, upgrade, or reinterpret historical artifacts. Preserve E03's existing core and pins; only reconcile a versioned E03 successor after a separately accepted exact E02 candidate exists.

## Threat limits and unresolved owner decisions

The contract addresses caller-forged identity/success, context substitution, replay of evidence or nonce, stale/expired/revoked evidence under a provider policy, scope confusion, mock-to-production confusion, publication races, and crash ambiguity. It does not certify resistance to trusted-provider/verifier compromise, credential theft before revocation, host compromise, or whole-state rollback.

Still requiring separate explicit owner approval: the real authority provider; trust bootstrap and policy owner; credential and key lifecycle; authoritative clock and skew policy; maximum evidence and revocation freshness; provider interaction/network authority if required; residual threat acceptance; and any production activation. Until then, there is no production-authenticated human-decision capability.

## Independent review and later gates

Fresh independent architecture/security review must bind exact v1.2.1 core bytes and assess the canonical encoding, replay/atomic append semantics, freshness boundary, bootstrap/mode enforceability, refusal/crash behavior, compatibility, and all authorization separations. Documentary review runs no tests. Review acceptance alone does not authorize source implementation. Source work requires owner review of the exact reviewed version, a separate controller admission, a versioned implementation plan, exact dependency/base/path/lease binding, and explicit implementation authority. Provider design/activation requires a separate owner decision.

## Prohibited scope and disposition

No real-human authentication implementation, provider/key/credential operation, operational grants/leases/READY, protected/archive media, source mutation, production export/publication, provider/cloud request, model download/inference, Gate promotion, canonical-main mutation, remote push, destructive Git, or historical contract/artifact rewrite is allowed by this proposal.

Current disposition: `DESIGN_REVIEW_PENDING`. No source implementation, Atlas update, E02 adoption, E03 readiness, or operational capability is asserted.
