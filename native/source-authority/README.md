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

## Release Blocker: Deferred Phase 2 Enrollment & Lifecycle Hardening

The Python adapter enforces strict nested `Security.framework` validation (`kSecCSCheckAllArchitectures | kSecCSCheckNestedCode | kSecCSStrictValidate`) with Developer ID Application OIDs, checks `kSecCodeInfoFlags` (`kSecCodeSignatureRuntime | kSecCodeSignatureLibraryValidation`) on the static code's host/default architecture slice, scrubs the helper environment (including explicit `env` mappings), preserves bounded subprocess waits/output/reaping, and rejects unsafe terminal controls and misleading line boundaries before launch. Pure native `/dev/tty` display escaping (`AuthorityCrypto.sanitizeTerminalText`, `SigningDisplay.terminalDisplayPayloadText`, and `AuthorityKeyStore.validDisplayText`) is isolated in source while preserving canonical signed bytes, and requires macOS Swift build/test verification (`NOT_OBSERVED` where no macOS SDK/toolchain is available). Positive Developer ID and multi-architecture qualification likewise remain `NOT_OBSERVED` until verified on macOS with a signed universal binary.

Phase 2 enrollment lifecycle hardening is implemented in `Sources/SourceAuthorityCore/AuthorityKeyStore.swift` and `Sources/SourceAuthorityCore/EnrollmentSignalGuard.swift` (pending local macOS verification):

1. **Pre-confirmation enrollment ordering**: `AuthorityKeyStore.enroll` now confirms `ENROLL <keyReference>` on `/dev/tty` before calling `SecKeyCreateRandomKey`, so interactive timeouts, `SIGTERM`/`SIGINT`, or mismatched confirmation inputs create no permanent Secure Enclave key.
2. **Async-signal-safe `SIGTERM` / `SIGINT` cleanup**: `EnrollmentSignalGuard` installs `sigaction` handlers for `SIGTERM` and `SIGINT` without `SA_RESTART`, records signals only via a `sig_atomic_t` flag, fails closed with `NATIVE_FAILURE` (restoring any already-installed handler in `defer`) if installation fails, and rolls back any newly created key via `deleteNewKey` (returning `CANCELLED`, or `KEYCHAIN_FAILURE` if deletion fails) when a signal or error occurs after key creation.
3. **Synthetic vs. native verification boundary**: Unit tests include (a) synthetic injected-dependency hook tests in `AuthorityKeyStoreEnrollmentTests.swift` covering ordering, rollback, refusal mapping, handler-restoration sequencing, and the `@convention(c)` handler's `sig_atomic_t` flag, and (b) an isolated child-process Darwin regression test in `AuthorityKeyStoreLiveSignalTests.swift` (`EnrollmentSignalProbe`) using fake enrollment dependencies with real live `sigaction` installation and cross-process `SIGTERM` delivery, handler/mask restoration checks, and a watchdog bound. Passing these tests does **not** prove `/dev/tty` `fgets` `EINTR` interruption, real Secure Enclave key creation, or live Keychain cleanup (all remain `NOT_OBSERVED`).

**Production signing activation and native enrollment remain BLOCKED and Owner-gated** until local macOS verification (`xcrun swift build`/`swift test`, interactive `/dev/tty` `SIGTERM`/`SIGINT` checks, and Secure Enclave qualification) completes and is reviewed by the Owner and Principal Architect (`NOT_OBSERVED` in Linux CI).

