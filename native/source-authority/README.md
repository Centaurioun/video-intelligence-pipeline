# VIP Source Authority native helper

This Swift package implements the version-1 macOS Security.framework boundary. Build and test with the Xcode-selected toolchain:

```sh
xcrun swift build --package-path native/source-authority
xcrun swift test --package-path native/source-authority
```

The executable reads one bounded, canonical JSON request from standard input and writes one bounded JSON response to standard output. Version 1 supports `capabilities`, `verify`, `public-key`, `sign`, and `enroll`. Errors use `{ "version": 1, "ok": false, "code": "..." }` and a nonzero exit. No operation takes grant content in argv.

`verify` consumes the exact message bytes supplied by Python. Package 1's domain prefix and canonical payload are not rebuilt in Swift. Public keys use uncompressed ANSI X9.63 (`04 || X || Y`, 65 bytes); signatures use ASN.1 DER ECDSA as selected by Security's `ecdsaSignatureMessageX962SHA256` message algorithm. The message algorithm hashes once with SHA-256. Python's existing fingerprint rule is SHA-256 of `VIP-SOURCE-AUTHORITY-KEY/v1\0 || public-key-bytes`.

`capabilities` does not create a key and reports Secure Enclave host eligibility separately from actual signing evidence. `sign` and `enroll` require a terminal confirmation. Enrolled keys are generated only with `kSecAttrTokenIDSecureEnclave`, P-256, `privateKeyUsage`, and `userPresence`; signing refuses a missing key or a key without the Secure Enclave token. Neither operation is invoked by the Package 2 test run. Tests generate only in-memory, non-persistent software fixtures and never label them Owner keys.

The Python adapter requires a pinned helper bundle identifier and Apple Team ID, a resolved root-owned helper path whose path components are not group/world writable and have no extended ACLs, and validates the Developer ID code requirement with Security.framework before each process launch. This prevents an unprivileged path replacement between validation and launch under the stated filesystem permission model. This repository has no release signing identity or installed application bundle configured. A locally built unsigned helper therefore works only in explicit test-only adapter setups; the production adapter refuses it. Do not configure a Team ID from an untrusted writable setting or treat the test identity checker as production authentication.

## Release Blocker: Deferred Phase 2 Swift Helper Hardening

Phase 1 hardens the Python adapter boundary (strict nested `Security.framework` validation with Developer ID Application OIDs and Hardened Runtime / library-validation checks, scrubbed `env` invocation, interactive timeout separation, and Python-side pre-launch rejection of DEL/C1/BiDi control characters).

**Production signing activation remains BLOCKED** until Phase 2 Swift helper hardening in `Sources/SourceAuthorityCore/AuthorityKeyStore.swift` (lines 43–95) is completed and verified on macOS:

1. **Swift-side `/dev/tty` sanitization**: `AuthorityKeyStore.sign` currently prints `display.exactPayloadText` directly to `/dev/tty` without rejecting or escaping DEL (`U+007F`), C1 controls (`U+0080-U+009F`), or Unicode BiDi controls (`U+202A-U+202E`, `U+2066-U+2069`, `U+061C`, `U+200E`, `U+200F`), leaving direct invocations of the native binary unguarded.
2. **Pre-confirmation enrollment ordering**: `AuthorityKeyStore.enroll` currently persists a permanent Secure Enclave key before `confirmOnTerminal`, so an interactive timeout or abrupt termination can orphan a permanent key.
3. **`SIGTERM` / cancellation cleanup**: The native helper must handle `SIGTERM` and cleanup safely before production signing activation.

