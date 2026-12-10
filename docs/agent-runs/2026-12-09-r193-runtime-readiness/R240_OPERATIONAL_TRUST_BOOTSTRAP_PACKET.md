# R240 Minimal Operational Trust Bootstrap Packet

**Status:** proposal only; no trust root, key, issuer enrollment, or operational release exists.

## Proposed first-pilot trust boundary

Use one narrowly scoped issuer configuration for one permission-cleared source set and one BUILD operation. Do not build a general issuer registry or PKI service. An issuer fingerprint must be pinned through a separately governed trust anchor, and its provenance must be independently verified outside the project repository. The evidence record should identify the anchor owner, provenance record, fingerprint algorithm/value, approval record, and exact effective date.

## Independent approval and rights

An independent authority must approve the issuer identity and exact source-specific rights. The signed scope must identify source and corpus IDs, authorization references, permitted ordered workload, attempt/reservation namespace, operation, resource ceilings, validity interval, and revocation authority. Repository signatures, standing technical delegation, and signing-key possession prove neither source ownership nor permission to process source media.

## Verification and custody

The supervised local process should load a pinned trust snapshot from a locally controlled, access-restricted location; verify its provenance and fingerprint before any model construction; and record the snapshot digest with the attempt. Define revocation status freshness and fail-closed behavior for unavailable status, expired authority, rollback, mismatched issuer fingerprint, changed source/workload, or altered application/runtime identity. Keep private signing material outside the repository under the issuer's own custody. No secret, private key, real media, or trust activation belongs in the R240 commit.

## Decisions required before a future operational grant

1. Identify the independent trust-anchor owner and auditable provenance source.
2. Identify the independent approving authority and approval record.
3. Establish the issuer fingerprint and key-custody mechanism outside Git.
4. Define signed validity, revocation, status freshness, and outage semantics.
5. Bind exact permission-cleared sources and ordered source-native PTS workload.
6. Verify local process, repository checkout, runtime, command, configuration, reservation, and evidence namespace.
7. Issue a bounded attempt-specific release only after all preceding evidence is verified.

This packet makes no claim that any prerequisite has been satisfied and authorizes no model or media operation.
