# R272 CryptoKit Standalone Helper Amendment

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R272-CRYPTOKIT-STANDALONE-HELPER`
**Base:** `956247b7e8228656404ea83b6700ad8dbcfd0238`
**Authority:** Principal Architect R272, model-free implementation and synthetic qualification only

## Decision

Retain the installed, standalone Apple Development helper and v3 trust boundary. Replace persistent `SecKeyCreateRandomKey` Secure Enclave key storage with CryptoKit `SecureEnclave.P256.Signing.PrivateKey` and its opaque, device-bound `dataRepresentation`. Store that representation as one application-ACL-protected generic-password item in the explicitly selected file-based login Keychain. The provisioned v4 bundle path remains paused fallback and is not implemented here.

R271 established that the CryptoKit lifecycle can run on this host without a provisioning profile. R272 unit tests use only nonqualifying effect doubles: no Secure Enclave key generation, live Keychain write, native authentication, Owner key, or custody-pin creation is performed.

## Frozen compatibility surface

- Keep P-256/SHA-256, X9.63 public keys, X9.62 DER signatures, the existing fingerprint/grant domains, canonical Package 1 bytes, eight purpose labels, request/response protocol, helper identity/runtime, fixed deployment path, empty entitlements and Python verification boundary.
- Do not modify `main.swift`, v3 trust configuration/parsing, authority grants, Python contracts, other subsystems, installed artifacts, or C4 status enforcement.
- Signing continues to require the existing exact-payload terminal confirmation. Each operation uses one fresh `LAContext`, sets zero biometric reuse, supplies a localized reason, reconstructs from the exact Keychain representation, compares the public-key fingerprint to the independently protected pin and payload issuer fingerprint, signs only through the Secure Enclave key, and invalidates the context on every exit.
- The Keychain item is a generic password with fixed project service and exact existing UUID key reference as account, explicitly scoped to the user login keychain, `synchronizable=false`, and an ACL containing only the exact protected helper executable. Do not use the Data Protection Keychain, caller-controlled keychain paths, broad search lists, shared access groups, ordinary-file persistence, logging or subprocess arguments for wrapped bytes.
- Enrollment generates one in-memory CryptoKit Secure Enclave key, displays its public fingerprint, requires exact Owner terminal confirmation before an exclusive item insert, refuses duplicates, and never silently replaces an item. R272 implements but does not invoke enrollment or persist a real key.

## Independent custody commitment

Signing requires a root-owned, ACL-free, non-group/world-writable, regular non-symlink file at `/Library/Application Support/Centaurioun/VIP/owner-key-pin.json`. The closed canonical JSON object is exactly:

```json
{"fingerprint_sha256":"<64 lowercase hex>","key_ref":"vip.source-authority.owner.<lowercase UUID>","schema_id":"vip.source_authority.owner_key_pin.v1"}
```

The loader performs bounded descriptor-based reads and validates the protected path chain, file type, root ownership, write bits, ACL absence, exact fields, canonical bytes, key-reference syntax, and lowercase SHA-256. The caller and the wrapped Keychain item are never the expected fingerprint source. R272 adds only the loader; it does not create or install a custody pin. It is a local key-selection/custody record, not an authorization/trust mechanism. Future v3 trust activation must pin the same key separately.

## Enrollment and failure behavior

Reject unsupported hosts, invalid request/purpose/canonical bytes, key-reference mismatch, missing/unsafe/malformed pin, malformed or substituted key representations, fingerprint mismatch, denied/cancelled/missing user interaction, missing Keychain item, duplicate item and native errors. No error may fall back to software crypto or return a partial accepted enrollment/signing result. A successful Keychain insert is exclusive. Only an item demonstrably created by the current invocation may be considered for cleanup; never enumerate or remove unrelated items. Ambiguous persistence forbids automatic retry. Signing and verification remain separate; verification does not require local custody.

## Test seams and evidence limits

Internal test-only effect protocols isolate CryptoKit key creation/reconstruction, exact Keychain operations, authentication-context construction, terminal confirmation and protected filesystem observations. The public helper surface accepts none of these factories. Tests assert production control flow and fail-closed boundaries using nonqualifying doubles; they cannot establish hardware or deployed ACL behavior. R271 remains the sole actual hardware/authentication feasibility evidence. R272 unsigned compilation and tests do not qualify the final signed helper identity, installation, access-control deployment, revocation/rollback, C4, or operational trust.

## Six-cycle refinement

1. **Compatibility:** freeze existing crypto encodings/domains, eight purposes and wire protocol; replace only private-key storage/use.
2. **Authority separation:** require the protected root-owned fingerprint pin before key retrieval and compare it with the canonical signing payload issuer.
3. **Enrollment safety:** generate in memory; exact confirmation precedes exclusive persistence; duplicates and ambiguous writes refuse.
4. **Authentication:** reconstruct per operation with fresh zero-reuse context, preserved `privateKeyUsage`/`userPresence` and `ThisDeviceOnly`; invalidate unconditionally.
5. **Filesystem safety:** parse one bounded closed canonical pin via no-follow descriptor reads; verify root ownership, permissions, ACLs and stable bytes across the protected path chain.
6. **Operational boundary:** keep production APIs closed, test effects synthetic-only, preserve verification independence and all R272 holds; defer actual identity/deployment and C4 to their separately authorized stages.

## Writable scope

Only the native, test, Python protocol/test and documentation paths listed in R272 §6 may change. No actual key, pin, Keychain item, helper signature/installation, trust state, media, model, BUILD, admission, serving, canonical main, or Gate state may be modified.

## R271 hook reconciliation

R271 reports a commit invocation with `core.hooksPath=/dev/null`; that bypass is not approved. R272 will inspect the actual Git and Codex hook configurations, identify which hooks apply to commit publication, and safely rerun the R271 candidate's applicable checks without rewriting its receipt. Any check that cannot be reconstructed will be recorded as `NOT_OBSERVED` with its reason. All R272 commits use the configured hooks and must not disable them.
