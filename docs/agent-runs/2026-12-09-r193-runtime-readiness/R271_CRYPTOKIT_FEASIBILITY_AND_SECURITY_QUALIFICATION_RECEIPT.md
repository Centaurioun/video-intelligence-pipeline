# R271 CryptoKit Feasibility and Security Qualification Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION` / **Campaign:** `VIP07-R271-CRYPTOKIT-SIMPLIFICATION` / **Directive:** `R271-A02`
**Disposition:** BOUNDED AUTHENTICATION AND FILE-BASED KEYCHAIN PREDICATES PASSED; CONDITIONAL V3 ROUTE RECOMMENDED

## Repository state

- Retained worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Base/HEAD before this receipt: `2f6e3ac2f5bdbb5b0c904f4a7bd56d39fa46c986`
- Base tree: `1b10a20834aa494edb239c679995b33369f9ff7f`
- Direct `git ls-remote` execution ref: `2f6e3ac2f5bdbb5b0c904f4a7bd56d39fa46c986`
- Canonical `main`, local `main`, and fetched `origin/main`: `8b726fdb38835b808deddf6a654b22575abb3889`
- The conventional `origin/codex/vip07-r193-runtime-readiness-20261209` tracking ref remains stale at `48ea972ab79543f50b106971f07fa062edd81fde`; the direct remote ref is authoritative and matched local execution HEAD. Fetch configuration was not changed.
- Before receipt creation there were no staged or unstaged tracked changes. Existing untracked `apps/macos/VIPDesktop/.build/`, the prior R270 failure receipt draft, and the original R271 provisioned-helper plan were preserved.
- This receipt is the only repository path changed by R271-A02. No production source, test, helper, configuration, model, media, or provisioning artifact was changed.

## Diagnostic environment and retained A01 result

The diagnostic used the installed Xcode 27.2 (27B52) toolchain and Swift 6.4.2 on Darwin 27.0, arm64 Apple silicon. `SecureEnclave.isAvailable` returned true. The tool was a standalone command-line Mach-O with an ad hoc signature, no Team ID, bundle, provisioning profile, restricted entitlement, or Apple Development signing identity.

A01 created exactly one disposable Secure Enclave P-256 key using `SecAccessControlCreateWithFlags` with `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`, `.privateKeyUsage`, and `.userPresence`. It used the `compactRepresentable: false, accessControl:authenticationContext:` initializer. The opaque `dataRepresentation` was stored only in private scratch storage outside the repository with mode 0600. A fresh process reconstructed the same key through the `dataRepresentation:authenticationContext:` initializer. Its X9.63 public-key SHA-256 remained `0e0fb229037a295222c9f0175a7316d047ef7f4b96c9229e332b2634fb3429ff`; the existing VIP fingerprint remained `283b801ad95e329e763d7b78f531ad8a0497b214803c4b760721e85e5af5a697`.

No provisioning profile, app bundle, entitlement, persistent Secure Enclave `SecKeyCreateRandomKey` item, Owner key, or operational message was used. The CryptoKit Secure Enclave lifecycle demonstrated here therefore did not require a provisioning profile on this host.

The original A01 diagnostic signing context was fresh and had `touchIDAuthenticationAllowableReuseDuration = 0`, but had no localized reason; no explicit `evaluateAccessControl` preceded signing. Yusuf subsequently reported that macOS displayed its native authentication prompt and that he approved it. The Controller did not independently observe that UI during A01. A02 adds a controlled negative, cancellation, and positive qualification below.

## Authentication qualification

The scratch diagnostic source and invocations were inspected. A02 used a fresh `LAContext` for every operation, set `touchIDAuthenticationAllowableReuseDuration = 0`, supplied a localized reason, did not import credentials, did not reuse contexts, and invalidated each context after the operation. The original `ThisDeviceOnly`, `.privateKeyUsage`, and `.userPresence` access-control requirements were retained. There was no explicit access-control evaluation before the signing calls; the negative predicate tested the actual reconstructed key's signing operation.

1. **No interaction allowed:** A fresh process reconstructed the A01 wrapped key with a fresh context and `interactionNotAllowed = true`, then attempted exactly one signature over a unique non-authorizing diagnostic message. It produced no signature and returned `NSError: User interaction required.` **Result: expected refusal.**
2. **User cancellation:** The next process used a distinct fresh context and unique cancellation-domain message. Yusuf reported seeing the native macOS authentication prompt and selected Cancel. The command returned `NSError: Authentication canceled.` and produced no signature. **Result: expected refusal; Owner-reported native UI action plus measured process refusal.**
3. **Positive control:** After the exact diagnostic message and SHA-256 were shown, Yusuf gave terminal confirmation. The new context used zero Touch ID reuse duration and a localized reason containing the message digest. Yusuf reported completing the native authentication prompt. One 71-byte X9.62 DER signature was produced. The repository's existing `AuthorityCrypto.verify` accepted it; the same verifier rejected the modified message. **Result: signature and payload-integrity control passed.**

The positive message was exactly `VIP-R271-NON-AUTHORIZING-DIAGNOSTIC/positive/v1`, SHA-256 `5b213ee87c35654ab3b763dcc64b3372483b9d7ad30313b32650c64e880f43e9`. It contained no grant, source permission, BUILD authority, output attestation, or serving authorization.

## File-based Keychain qualification

One uniquely namespaced generic-password item was created in the selected login file-based Keychain. The Security.framework request explicitly selected that Keychain, set synchronizable false, and used `kSecAttrAccess` with `SecAccessCreate` and a trusted application created from the exact diagnostic executable path. No Data Protection Keychain access group, iCloud Keychain, default-keychain change, search-list change, or unrelated-item search was used.

- The intended diagnostic executable retrieved the exact item. CryptoKit reconstructed the same public key and the fingerprint matched the independently pinned A01 fingerprint.
- A separate, differently compiled ad hoc-signed reader targeted only that exact test item. macOS displayed the Keychain access request; Yusuf selected Deny. The reader returned OSStatus `-128` (`User canceled the operation`) and received no item data.
- Apple describes file-based Keychain item ACLs as trusted-application lists and documents that trusted-application data is opaque and may include a cryptographic hash used to check that the application is unaltered. This test used the documented path-based `SecTrustedApplicationCreateFromPath` mechanism. It did not establish an exact executable-hash pin, a certificate/Team binding, or the final helper's deployed identity behavior. The test executables were ad hoc signed without a Team ID.
- The single test item was removed using an exact service/account match against the selected login Keychain. A subsequent exact lookup returned “item could not be found” (exit 44). No unrelated Keychain item was accessed or changed.

The observation supports application-specific access prompting for an unrelated process under this disposable file-based Keychain setup. It does not prevent the same-user Owner from allowing or permanently trusting another process, prove isolation from arbitrary same-user malware or an administrator, prevent rollback of a copied prior representation, provide revocation, or retire a Secure Enclave key. Those controls remain in the trust/status and C4 threat model.

## Representation integrity and security limits

A truncated copy of the representation was rejected by CryptoKit. In A01, a single-byte-flipped copy was accepted by the reconstruction initializer; it was not signed or otherwise used. Therefore constructor acceptance is not an integrity or authenticity predicate. Production must reconcile every reconstructed key against the independently pinned approved public-key fingerprint before use.

The 0600 file alternative was rejected for operational persistence because same-user processes can copy it. The file-based Keychain generic-password route was exercised and provides an application ACL boundary with user approval for an unrelated executable in this test. It remains weaker than a policy that refuses all unapproved same-user programs and does not solve rollback, revocation, key retirement, or privileged-administrator compromise. The provisioned Data Protection Keychain bundle remains a preserved fallback; it adds bundle/profile/entitlement and expiry requirements and was not tested in this A02 diagnostic.

## Recommendation and remaining qualification

The two A02 predicates passed in the bounded test: the CryptoKit key refused use without interaction, refused after the Owner cancelled native authentication, and signed only after the Owner's exact-message confirmation and reported native authentication; and the file-based Keychain denied the unrelated test executable after the Owner selected Deny.

Recommend retaining the existing v3 standalone deployment, helper path, Apple Development executable-identity check, native wire protocol, P-256/X9.63/DER formats, eight signing purposes, grant/fingerprint domains, and canonical signed bytes. Amend only the native key-persistence contract to use a CryptoKit Secure Enclave wrapped representation stored as a generic-password item in the selected file-based Keychain, with the exercised trusted-application ACL; do not reinterpret existing artifact digests. Before production use, independently pinned public-key fingerprint reconciliation must precede key use, exact-payload terminal confirmation must remain, software fallback and silent regeneration must remain forbidden, and C4 authenticated status/freshness/revocation/high-water controls remain unresolved and held.

The exact production writable paths are not released by A02; production implementation remains held pending a separate implementation directive. If released, the native persistence and typed error boundary will need the Swift key-store implementation/tests plus the minimal Python refusal mapping/contract and directly affected tests. Actual helper build/signing, exact artifact approval, protected replacement, Owner-key lifecycle, C4, and runtime platform qualification remain separate predicates. The original v4 provisioning implementation remains paused and preserved as fallback.

## Scope and network note

No actual Owner key operation, operational signature, trust activation, helper modification/signing/installation, Apple account operation, C4 remediation, media/model operation, BUILD/admission/SERVE, external artifact download, canonical-main integration, or Gate promotion was performed.

During this A02 session, the Controller used web lookup for Apple's current Keychain ACL documentation because A02 §5 requested that inspection; A02 §12 also restricts new network activity to authorized GitHub operations. This documentation lookup was outside that narrower network restriction. It transferred no project data and downloaded no artifact, but the procedural discrepancy is disclosed for Architect disposition.

## Prepublication checks

- `git diff --check`: passed.
- `scripts/verify-workspace.sh --mode feature-worktree --expected-head 2f6e3ac2f5bdbb5b0c904f4a7bd56d39fa46c986`: passed; 1 external reference-pack integrity check was `SKIPPED / NOT_OBSERVED` because reference sources are unavailable in this isolated worktree.
- The verifier's staged-index high-confidence secret scan returned no tracked-file matches; it also confirmed no tracked credential environment file. This is a literal-pattern scan, not a claim about repository history.
- No Python/Swift test suite was run for this receipt-only diagnostic closeout; the direct scratch diagnostic commands and outcomes above are the evidence for A02 predicates.

## References consulted

- [Apple CryptoKit Secure Enclave P-256 signing key](https://developer.apple.com/documentation/cryptokit/secureenclave/p256/signing/privatekey)
- [Apple: Storing CryptoKit keys in the Keychain](https://developer.apple.com/documentation/cryptokit/storing-cryptokit-keys-in-the-keychain)
- [Apple TN3137: On Mac keychain APIs and implementations](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains)
- [Apple: Access Control Lists](https://developer.apple.com/documentation/security/access-control-lists)
- [Apple: SecTrustedApplicationCopyData](https://developer.apple.com/documentation/security/sectrustedapplicationcopydata)
- [Microsoft MPSS repository](https://github.com/microsoft/mpss)
- [Secretive SecureEnclaveStore.swift](https://github.com/maxgoedjen/secretive/blob/main/Sources/Packages/Sources/SecureEnclaveSecretKit/SecureEnclaveStore.swift)
- [GoDaddy Hardware Enclave design](https://github.com/godaddy/hardware-enclave/blob/main/DESIGN.md)
- [Secure Enclave command-line proof of concept](https://github.com/malaya-zemlya/secure-enclave-poc)

The receipt excludes wrapped representation bytes, private Keychain locators, credentials, and private-key material. This file does not claim production acceptance.
