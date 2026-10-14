# H3-E02 v1.2.0 Human Authority Evidence Successor Design

**Status:** Owner-authorized design and independent review only. No source implementation, production authentication, provider selection, Atlas activation, or task admission is authorized.

**Owner authorization:** The owner authorized a new, explicitly versioned E02 successor contract and independent architecture/security review before any authority-related implementation. The authorization excludes implementing or activating a real-human authentication mechanism.

## Purpose and exact boundary

This design responds to the full-range E02 review finding that `principal_kind=human` and a caller-provided `principal_ref` do not establish editorial decision authority. E02 v1.1.1 has no authorized principal registry or attestation capability. The successor must define what authority evidence is accepted and how it is independently verified, without turning this design into an operational grant.

The artifact pair proposed for review is:

- `.orchestration/remaining-work/prompts/H3-E02/v1.2.0/core.md`
- `.orchestration/remaining-work/prompts/H3-E02/v1.2.0/core.json`

Those files are a new immutable version. E02 v1.0.1, v1.1.0, and v1.1.1, their candidate identities, and their historical review records remain unchanged. No review of an earlier version transfers to v1.2.0.

## Approaches considered

### A. Caller assertion or injected callback result

The caller supplies `human=true`, an identity string, or a verifier callback that returns success. This is easy to test but does not distinguish a production authority proof from caller-controlled data. It is rejected as an authorization mechanism. A fixture callback may support synthetic tests only and must be typed and configured as test-only evidence that production policy refuses.

### B. Evidence envelope verified by a separately trusted verifier

The caller supplies an opaque authority-evidence envelope. A verifier obtained from a trusted, configured boundary independently authenticates the envelope, current validity, identity, scope, and decision context. The successful result is an internal, non-serializable verification capability issued only by that trusted verifier boundary. A mock verifier is explicitly fixture-only and cannot issue a production-trust capability. A real provider, its trust roots, key lifecycle, revocation behavior, and deployment remain unspecified and require separate owner approval.

This is the recommended contract shape. It defines a testable boundary without selecting or activating a production identity system.

### C. Application-owned identity registry

The application owns human accounts, credentials, enrollment, and role grants. This may reduce external dependencies, but introduces credential handling, account lifecycle, revocation, recovery, and operational security requirements well beyond E02's editorial lineage task. It is rejected for this successor unless separately proposed and owner-approved.

## Contract shape

The frozen core shall name a narrow injected authority-evidence verifier interface. Conceptually it receives an opaque evidence envelope and a canonical decision context, then either refuses or returns a verified authority capability. It shall not accept a caller-constructed success flag, caller-authored verification result, `principal_kind`, display name, or `principal_ref` as proof.

The canonical decision context shall include, with stable canonical encoding:

1. authenticated subject identity and authority provenance asserted by the evidence issuer;
2. exact action kind (`ACCEPT`, `REJECT`, or `MODIFY`) and editorial authority scope;
3. immutable ReviewBundle identifier and digest;
4. exact source revision/digest and refinement identity/evidence digest;
5. exact target plan revision, including an explicit no-plan value where the action contract permits one;
6. decision nonce or unique action identity to prevent evidence replay across decisions;
7. issue time, expiry, verifier policy/trust-domain identity, and revocation/freshness evidence required by the selected provider profile.

The verifier shall check authenticity, trusted issuer/provenance, subject, allowed editorial scope, all context bindings, validity interval, revocation/freshness policy, and verifier-policy version. Missing, malformed, unverifiable, expired, revoked, replayed, improperly scoped, or context-mismatched evidence must fail closed before any append-only decision artifact is published.

The resulting verified capability shall be bound to the complete canonical context above. It cannot be reused with another bundle, source/refinement, decision class, target plan revision, subject, or nonce. It shall not be represented by a freely constructible serialized object accepted by the decision writer.

## Production and test trust domains

The interface is injectable to permit deterministic tests, but injection alone is not trust. Test-only verifiers and fixture evidence shall carry an unmistakable test trust-domain identity and be rejected by any production-mode policy. Production construction shall resolve the verifier from a trusted configuration boundary unavailable to the decision caller; it must not accept a verifier instance or successful result supplied with the editorial request.

No verifier implementation, provider, credential, key, trust root, account, production-mode activation, or deployment is selected or authorized here. The selected real authority provider and its trust bootstrap, credential lifecycle, revocation source, and operational owner remain separate owner decisions. Independent review may recommend a design but cannot grant that approval.

## Editorial authority versus other permissions

The verified capability grants only the scoped editorial act for the exact context. It does not establish or imply:

- an operational owner grant, resource lease, controller admission, or task READY state;
- protected/archive-media access;
- source mutation authority;
- production, export, publication, or distribution permission;
- Gate promotion, provider/cloud activity, or model authority.

These remain separate authorization domains and require their own current evidence and explicit authority.

## Persistence and lineage

After verification succeeds, E02 shall preserve append-only decision publication and the existing lineage invariants. The published record shall retain the evidence-envelope digest, verifier identity/version and trust domain, verified subject/provenance, exact bound decision context, validity/revocation observation metadata, and resulting decision identity. It shall not persist secrets or raw credentials. A verifier refusal or publication conflict writes no decision and leaves existing records unchanged. Existing race-safe publication, idempotency, no-clobber, malformed-artifact fail-closed, fork, cycle, dangling-reference, and cross-lineage protections remain required.

Decision history remains immutable. A later authorization does not rewrite or retroactively bless a prior decision. Re-verification is required for a distinct decision action and its exact context.

## Threat model and limitations

The contract protects against missing or forged caller assertions, evidence replay across decision contexts, stale/expired/revoked evidence under the selected verifier policy, scope confusion, and treating fixture success as production authority. The implementation must fail closed if trust configuration or revocation/freshness state is missing.

This design does not claim protection against compromise of the trusted verifier/provider, theft of a valid human credential before revocation, host compromise, or whole-state rollback. Those risks need a provider-specific security review and explicit owner decision; they are not solved by append-only local files or digest binding.

## Compatibility and migration

Historical v1.0.1, v1.1.0, and v1.1.1 artifacts and acceptance records remain byte-for-byte historical evidence. The successor shall not rewrite them or imply that their human-shaped records meet the new authority contract. A future reader may classify legacy records as lacking v1.2.0 authority evidence; it must not infer authority from their principal string. Compatibility behavior for existing records must be explicitly covered in the exact successor review and any later implementation plan.

E03's v1.0.1 consumer pin remains unchanged by this design. E03 compatibility and any E03 successor require a separate exact consumer reconciliation after an E02 candidate is independently accepted. E02 v1.2.0 review alone does not adopt E02 or make E03 READY.

## Alternatives rejected

- Boolean, string, or caller-asserted identity as authority evidence: unverifiable and replay-prone.
- Caller-supplied successful verifier result: the caller controls the claimed trust outcome.
- Test mock accepted in production: collapses the test/production trust boundary.
- Application-owned credential system in this task: expands into identity lifecycle and security operations not authorized by the owner.
- Conflating editorial authority with owner grants, leases, or production/export permissions: crosses independent authorization domains.
- Rewriting old E02 cores, decisions, or review records: destroys historical identity and invalidates provenance.

## Review and implementation gates

1. Independently review these exact v1.2.0 core bytes for architecture and security, including interface completeness, trust-boundary enforceability, replay/expiry/revocation semantics, compatibility, and separation of editorial and operational authority.
2. Record reviewer acceptance, limits, tests run (expected: none for this documentary review), and unresolved provider/owner decisions against immutable Git identities for both core files.
3. Revise/version again if the review finds material defects; never mutate reviewed bytes in place.
4. No authority-related source implementation begins from this document. It requires owner review of the exact reviewed contract plus a separate controller admission, a versioned implementation plan, exact source/dependency binding, and a fresh implementation authorization.
5. Any production authority provider, production verifier configuration, credential/key operations, or activation requires an additional explicit owner decision after the provider-specific security design is reviewed.

## Current disposition

`DESIGN_REVIEW_PENDING`. This document and the v1.2.0 core proposal do not authorize source implementation, production authentication, provider selection, Atlas adoption, controller admission, operational READY, or E03 work. No tests were run for this design.
