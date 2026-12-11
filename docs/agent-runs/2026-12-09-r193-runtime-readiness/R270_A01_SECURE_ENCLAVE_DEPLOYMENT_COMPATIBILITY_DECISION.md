# R270-A01 — Secure Enclave Deployment Compatibility Decision

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R270-OWNER-KEY-AND-LOCAL-TRUST-QUALIFICATION`
**Directive:** `R270-A01`
**Disposition:** `ROOT_CAUSE_CATEGORY_ESTABLISHED / LOCAL_PROFILE_NOT_AVAILABLE / RECOVERY_DESIGN_READY_FOR_ADJUDICATION`
**Verified base:** `3cb7e3e5670cd7425f576e605beb5290cae1856d`
**Base tree:** `cf6cd75a181b52b7a5f05325e5311ddb06c5169e`

## 1. Repository and operation boundary

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Local HEAD/tree: `3cb7e3e5670cd7425f576e605beb5290cae1856d` / `cf6cd75a181b52b7a5f05325e5311ddb06c5169e`.
- Direct `git ls-remote origin refs/heads/codex/vip07-r193-runtime-readiness-20261209` returned `3cb7e3e5670cd7425f576e605beb5290cae1856d`. The local `origin/codex/...` tracking ref remained stale at `48ea972ab79543f50b106971f07fa062edd81fde` after fetch; it is not used as remote evidence.
- Local `main` and `origin/main` are both `8b726fdb38835b808deddf6a654b22575abb3889`; direct remote `main` observation matched.
- Preserved pre-existing untracked `apps/macos/VIPDesktop/.build/` and `R270_OWNER_KEY_AND_LOCAL_TRUST_QUALIFICATION_RECEIPT.md`. This record is the only path written under A01. No source, test, package, entitlement or accepted historical record was modified.
- The installed R269 helper was not rebuilt, re-signed, reinstalled, replaced, or retried. No Apple account was accessed. No key or trust activation was attempted. All model, media, operational grant, BUILD, admission, SERVE, main-integration and Gate holds remain effective.

## 2. Observed failure and causal boundary

The retained R270 evidence records one authorized enrollment call to the pinned R269 standalone executable. `SecKeyCreateRandomKey` returned nil; macOS unified logging for that invocation reported `NSOSStatusErrorDomain -34018`, “failed to add key to keychain.” The installed Xcode 27.2 SDK maps `-34018` to `errSecMissingEntitlement` (“A required entitlement is not present”) in `SecBase.h:341`. R269 independently observed an empty entitlement dictionary. The helper translated the creation failure to `UNSUPPORTED_SECURE_ENCLAVE`, which conflates missing entitlement with absent hardware.

This establishes a missing-entitlement failure category on this operation, not the exact missing signed claim, the exact keychain implementation selected by the helper call, or whether a profile would resolve the failure. The helper used `SecKeyCreateRandomKey` with the Secure Enclave token, persistent key attributes, `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`, and `privateKeyUsage` plus `userPresence`; it does not explicitly request a keychain access group. The operation failed before fingerprint creation or the Owner's terminal confirmation. No public key or key reference was returned. Any partial Keychain state is `NOT_OBSERVED`; no broad enumeration, deletion, or retry was performed. This is not evidence of Secure Enclave hardware failure.

The existing Owner challenge remains prepared but unsigned. Its challenge ID and message digest are recorded in the R270 receipt. No signature was produced. The ordinary V2 status-authentication, freshness, and anti-rollback gap (C4) remains a separate held issue and is not part of this helper deployment amendment.

## 3. Documented platform requirements and exact minimum design

Apple TN3137 states that Secure Enclave-protected keys use the Data Protection Keychain; on macOS that keychain is available in a user login context, and its available access groups are derived from code-signing entitlements authorized by a provisioning profile. Apple TN3125 explains that restricted entitlements must be allowed by a provisioning profile, and that a standalone executable cannot embed the profile needed for such a claim; its documented pattern is an app-like bundle containing `Contents/embedded.provisionprofile`. Apple's daemon-signing guidance describes that bundle pattern. Apple's Keychain sharing documentation and the installed `SecItem.h` explain that the application's own identifier supplies a private default access group; an explicit shared `keychain-access-groups` entry is only needed for cross-app sharing.

Therefore the minimum recommended authority shape is:

1. Retain the existing user-context helper protocol and use the documented Data Protection Keychain path for the persistent Secure Enclave key lifecycle.
2. Package the helper as a minimal app-like bundle so an applicable signed provisioning profile can be embedded. Keep it a user-context helper; do not convert it to a launch daemon.
3. Use only the helper's private, identifier-derived access group. Do not add Keychain Sharing or an explicit shared access group. Do not set `kSecAttrAccessGroup` to a shared value. An explicit group claim should be added only if the chosen supported API/profile demonstrably requires one, and then it must be exactly the helper's private application identifier.
4. The exact macOS `com.apple.application-identifier` must be the actual App ID authorized by the profile and bundle identifier. Apple describes the App ID as an App ID prefix plus bundle ID. The certificate Team ID `VF4LJB772J` is observed, but the App ID prefix is not: do not assume the two are equal. Derive and pin the App ID from the actual profile and signed bundle.
5. If the selected implementation explicitly claims `keychain-access-groups`, the profile must authorize precisely the one private group used. The code signature must contain only the frozen expected entitlements; empty, missing, extra, wildcard, shared, or substituted values must fail identity verification. Hardened runtime and library validation remain required; no debugger entitlement or unrelated privilege is added.

The exact entitlement/profile tuple cannot yet be declared deployable. No suitable local provisioning profile was present to establish the profile's actual `Entitlements`, `ApplicationIdentifierPrefix`, `TeamIdentifier`, certificate list, UUID, validity interval, or device restrictions. The profile must be inspected before freezing any exact App ID prefix or deciding whether an explicit private-group entitlement claim is required. Do not infer the signing contract from Team ID alone.

## 4. Bounded local feasibility inventory

Observed host: arm64 MacBook Pro `Mac17,9`, Apple M5 Pro, macOS `27.0.1` build `26A434`; Xcode `27.2` build `27B52`, Swift `6.4.2`.

`security find-identity -v -p codesigning` exposed one valid Apple Development identity, `Apple Development: yiseri@gmail.com`, with certificate SHA-1 selector `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`. Its public leaf DER SHA-256 is `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`, Team ID `VF4LJB772J`, and the R269 receipt records validity through 2027-09-13. The certificate remains a plausible development signer because Apple Development certificates can be authorized by a matching development profile, but this certificate/profile pairing was not established.

The two relevant local profile locations inspected were `~/Library/MobileDevice/Provisioning Profiles/` (absent) and `~/Library/Developer/Xcode/UserData/Provisioning Profiles/` (present but empty). No suitable profile or embedded profile was found in the current standalone helper. No unrelated Keychain entries or credentials were enumerated. Local files therefore do not establish that the current Apple team/account can create or supply a profile with the necessary exact App ID and restricted Keychain authorization. No external account action was attempted.

**Minimum external prerequisite if no matching profile is already available to Yusuf:** Yusuf, through his own Apple Developer account, must confirm that the team can create/download a development provisioning profile for the chosen exact macOS App ID which authorizes the existing Apple Development certificate and only the required private Keychain access. Whether the account/team is eligible, and whether Apple requires App ID registration or another account-side capability, remains `NOT_OBSERVED`; no purchase or certificate enrollment is presently justified by evidence. If a profile cannot authorize this contract, return that exact account/profile limitation before choosing the Developer ID fallback.

## 5. Recovery design amendment

### Packaging, pinning, and fixed path

Retain the existing Apple Development signer class, certificate fingerprint where still valid, eight purpose labels, canonical signing bytes, explicit Owner-versus-Controller roles, exact terminal confirmation, Secure Enclave P-256, `ThisDeviceOnly`, `privateKeyUsage`, `userPresence`, hardened runtime, and library validation.

The next helper candidate should be a minimal app-like bundle beneath the existing protected vendor directory, with a fixed bundle identifier and executable relative path, `Contents/Info.plist`, and `Contents/embedded.provisionprofile`. Preserve the currently installed standalone R269 executable and evidence until a distinct successor is qualified and approved. Do not silently overwrite the current path.

The future approved identity record must pin, at minimum: exact bundle ID; actual profile-derived App ID prefix and complete `com.apple.application-identifier`; Team ID separately; Apple Development leaf certificate DER SHA-256; profile UUID and SHA-256; profile creation/expiration; profile-authorized certificate identity; exact permitted entitlement values; signed entitlement values; final executable SHA-256; embedded profile SHA-256; Info.plist SHA-256; and the sealed bundle resource/signature identity. Verify the protected root-owned, ACL-free, symlink-free path chain and exact helper executable path before invocation. Profile and bundle resources must be checked before launch and again at the accepted invocation boundary. Do not downgrade to a generic Team ID, bundle-name match, or executable-only digest.

### Native lifecycle consistency

The creation, lookup, public-key, and signing code must all address the same private Data Protection Keychain group and exact persistent key tag. Keep authentication/user-presence checks on each sensitive access. Reconcile cancellation and error cleanup so a cancelled Owner confirmation cannot leave an unreported usable key. Map `errSecMissingEntitlement`/`-34018` to a distinct typed entitlement/deployment refusal; reserve `UNSUPPORTED_SECURE_ENCLAVE` for affirmative platform/hardware capability evidence. Preserve the exact signed bytes and signature encoding.

## 6. Six-cycle refinement record

1. **Failure classification:** separated OSStatus entitlement failure from hardware capability; retained uncertainty about which claim/API condition caused it.
2. **Keychain target:** selected Data Protection Keychain as the documented Secure Enclave path; retained user-context execution and the existing ThisDeviceOnly/user-presence policy.
3. **Least privilege:** selected the helper's private identifier-derived group; removed shared Keychain access from the candidate design.
4. **Identity:** made the App ID prefix/profile authoritative and distinct from the observed Team ID; excluded assumptions based on the certificate alone.
5. **Artifact boundary:** extended the identity concept from a standalone executable to the signed bundle, embedded profile, Info.plist, exact entitlements and executable, all bound by fixed path and digests.
6. **Evidence closure:** required future owner-confirmed persistent enrollment, post-restart lookup, user-presence signing, verifier success and modified-message refusal; retained installation approval as a separate gate and kept ordinary trust/C4 out of scope.

## 7. Finite qualification sequence and acceptance predicates

**A — Minimal model-free implementation (future separately scoped grant).** Add closed entitlement/profile/bundle identity parsing; test exact private-group selection, profile/App ID/Team ID mismatch, expired or unauthorized profile, changed bundle resource/executable, unsafe path, signature invalidation, and typed `errSecMissingEntitlement` refusal. Test key creation/cancellation/cleanup bookkeeping with nonqualifying doubles. Preserve all eight purposes and signing bytes. Do not claim hardware lifecycle qualification from these tests.

**B — Supported local signing/provisioning (after local profile availability is established).** Build in isolated scratch; sign only with the observed Apple Development certificate and exact profile; independently inspect the profile payload and final bundle signature/entitlements/resources; verify certificate/profile/App ID/certificate authorization and validity; prove that verification works offline as allowed and report revocation freshness limits. No actual project key is used in this phase.

**C — Exact artifact approval and protected replacement (future explicit artifact approval).** Show Yusuf the exact profile identity, App ID, entitlement list, final bundle/executable/profile/Info.plist digests, signer, expiry, and protected target in plain language. Only after exact approval and separately authorized installation, preserve old R269 helper and install candidate without destructive overwrite; verify root ownership, modes, ACL/symlink state, signature, profile, entitlements, resources and exact invoked executable.

**D — Owner-controlled lifecycle qualification (future explicit enrollment release).** Yusuf personally enters the exact terminal enrollment confirmation and any OS user-presence authentication. Record the returned public key/fingerprint only after confirmed creation. Restart the helper and independently retrieve the same key reference/fingerprint; perform one non-authorizing signed challenge, verify the signature with the established verifier, then demonstrate altered-message/signature refusal. Reconcile user-cancel, missing/expired entitlement, missing-key and partial-creation states. Do not create operational trust or sign grants in this qualification.

No step above is authorized by A01 beyond this design record and read-only local inventory. A01 grants no code/test work, profile/account action, helper rebuild/resign, installation, key operation, or trust operation.

## 8. Evidence and references

- Prior failed enrollment and unsigned challenge evidence: `R270_OWNER_KEY_AND_LOCAL_TRUST_QUALIFICATION_RECEIPT.md`.
- Installed SDK: `MacOSX27.2.sdk/.../Security.framework/Headers/SecBase.h:341` (`errSecMissingEntitlement = -34018`) and `SecItem.h:201–217` (default application identifier access group versus explicit shared groups).
- Apple TN3137, *On Mac keychain APIs and implementations*: <https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains>
- Apple TN3125, *Inside Code Signing: Provisioning Profiles*: <https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles>
- Apple, *Signing a daemon with a restricted entitlement*: <https://developer.apple.com/documentation/xcode/signing-a-daemon-with-a-restricted-entitlement>
- Apple, *Sharing access to keychain items among a collection of apps*: <https://developer.apple.com/documentation/security/sharing-access-to-keychain-items-among-a-collection-of-apps>
- Apple, *Protecting keys with the Secure Enclave*: <https://developer.apple.com/documentation/security/protecting-keys-with-the-secure-enclave>
- Apple, *errSecMissingEntitlement*: <https://developer.apple.com/documentation/security/errsecmissingentitlement>

**A01 disposition:** failure category established; precise entitlement/profile tuple and Apple account eligibility not established because no matching profile is locally available. Recommended path is a minimally provisioned Apple Development app-like helper bundle with only its private identifier-derived Keychain group, subject to profile and signed-artifact verification. Await independent Architect adjudication. All enrollment, signing, trust activation and real-operation holds remain active.
