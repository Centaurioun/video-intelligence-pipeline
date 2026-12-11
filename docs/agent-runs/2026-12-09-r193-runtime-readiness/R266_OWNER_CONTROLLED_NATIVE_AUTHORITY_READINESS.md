# R266 Owner-Controlled Native Authority Readiness

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Base:** `2cdb1733b64576c48c7ae8d09dc8ddd1e976afdc`
**Branch:** `codex/vip07-r193-runtime-readiness-20261209`
**Worktree:** `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`

## Disposition

`NATIVE_PACKAGE_BUILD_AND_TEST_READY / ORDINARY_PURPOSE_ALLOWLIST_CORRECTED / PRODUCTION_HELPER_DEPLOYMENT_BLOCKED_ON_DEVELOPER_ID`

R264 and R265 acceptance remains unchanged. Yusuf is the sole human operational signing authority and key custodian. The Principal Architect retains technical decision and independent engineering review authority; the Controller performs technical preparation only. This is not third-party governance.

## Exact repository state

At execution start, HEAD was `2cdb1733b64576c48c7ae8d09dc8ddd1e976afdc`, tree `0ea9991e058c4043bb54eaee6850a042bd6cac88`. The live execution remote ref matched that HEAD. The separate canonical-main observation was `8b726fdb38835b808deddf6a654b22575abb3889` (tree `b3fc67c198965342993b29386118047158b7bcd8`). The retained macOS desktop `.build/` directory was already untracked and was left untouched. R266 source/test edits are limited to the existing native signer-purpose validation and its directly relevant Swift test; this document uses the sole optional R266 documentation path.

## A — Native helper build and deployment feasibility

Observed host tools: Xcode `27.2` (build `27B52`), Xcode-selected Swift `6.3.3`, target arm64, macOS SDK `27.2`. `xcrun swift` builds and tests the native source-authority package using isolated `/tmp` scratch paths and no package dependencies. Exact verification command and result:

```text
xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r266-swift-green
exit 0; build complete; 7 Swift Testing tests passed, 0 failures, 0 skips
```

This includes the package's existing in-memory, non-persistent software-key signature vector test. No Owner key was created or accessed, and neither helper `sign` nor `enroll` was invoked.

The prior `unknown argument '-target-arch-variant'` failure was reproduced only through `/Users/yusuf/.swiftly/bin/swift` (Swiftly's default Swift `6.3.3` shim) on the unchanged VIPDesktop package. Running the same selected desktop suite with the Xcode-selected compiler avoids that argument failure and reaches tests, but its existing `testLaunchConfigurationUsesSharedLocalV2StartupContractOnlyWhenSelected` fails five assertions (10 tests executed). No desktop code was changed; that result is outside the native helper package and does not qualify desktop behavior. No toolchain was installed, upgraded, or globally reconfigured.

Read-only code-sign identity inspection (`security find-identity -v -p codesigning`) found one valid `Apple Development: yiseri@gmail.com (67CW4SFWPM)` identity and no `Developer ID Application` identity. The native helper's production adapter requires the Developer ID code requirement, pinned bundle identifier and Team ID, root-owned protected installation path, non-writable path components and no extended ACLs. The repository has no release signing identity or installed production helper bundle. Therefore native source-authority development tests are feasible, but production helper deployment is not currently established. No deployment check was weakened.

## B — Ordinary V2 signing compatibility

Python Package 1 uses the unchanged `VIP-SOURCE-AUTHORITY-GRANT/v1\0` prefix followed by canonical JSON bytes. The Swift `AuthorityCrypto.signingDisplay` parses those exact bytes, rejects noncanonical or malformed payloads, and returns the exact payload text. `AuthorityKeyStore.sign` reconciles the parsed `purpose` and `grant_id` to the separately supplied display values before terminal confirmation; the prompt includes the payload digest and exact signed payload. It then requests the existing Secure Enclave P-256 key through LocalAuthentication and produces the existing X9.62 DER ECDSA/SHA-256 signature. Python verifies the same exact message with the existing X963 public key and X962_DER signature contract.

Python's `_PURPOSE_SCOPE` and `_PURPOSE_OPS` already validate all four ordinary purposes and their purpose-specific scopes/operations. The defect was isolated to the Swift pre-sign allowlist, which accepted only `DISCOVER`, `PROCESS`, `CACHE_READ`, and `PROJECTION_READ`. Added the four existing ordinary purpose identifiers to that allowlist. Unknown, `TEST_ONLY`, whitespace-substituted, and newline-substituted values remain rejected. No signing domain, canonical bytes, payload display, confirmation, key handling, signature encoding, or verifier contract changed.

TDD evidence:

```text
RED: xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r266-swift-red --filter signingPurposeAllowlistIncludesOrdinaryV2WithoutAcceptingUnknownPurposes
exit 1; compile-time missing supportsSigningPurpose symbol (expected pre-implementation failure)

GREEN/full package: xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r266-swift-green
exit 0; 7 tests passed, 0 failures, 0 skips
```

The new test exercises only the pure allowlist predicate; it does not call the signer, keychain, user-presence prompt, or a signing operation. The separate existing software fixture remains synthetic and nonqualifying.

## C — Short Owner-operated path after readiness

1. Establish a production helper build signed under the expected Developer ID identity and install it only through the existing protected deployment procedure. Current minimum prerequisite: an eligible Developer ID Application identity for the intended Team/bundle requirement; the observed Apple Development identity is not a substitute.
2. Yusuf personally enrolls/selects his Secure Enclave P-256 key through the native helper. The key stays non-exportable and user-presence protected.
3. Yusuf verifies the returned public-key fingerprint and reviews the exact canonical trust config/status bytes and pinned identities before approving their use.
4. Yusuf separately reviews source-use scope and personally authorizes the ordinary source-rights proof and the exact bounded BUILD proof. Their scopes and ceilings remain separate.
5. After execution, the Controller preserves evidence and the Architect independently reviews the immutable output. Yusuf then makes the final independent output decision and, if satisfied, personally signs the output-attestation proof.
6. Yusuf separately reviews and authorizes the bounded SERVE proof. SERVE is not implied by source-rights, BUILD, or output attestation.

This is a preparation sequence, not permission to enroll, sign, activate trust, deploy, or execute. No private key, password, token, or confidential source evidence is to be sent in chat or committed.

## Remaining prerequisites and holds

- Owner action needed before production deployment: provide/enable the expected Developer ID Application signing identity in the appropriate local signing environment, without sharing its private key. Protected deployment identity and filesystem checks remain mandatory.
- Later, Yusuf must separately authorize and personally perform key enrollment/selection, trust fingerprint/config approval, source-rights and BUILD issuance, final output attestation, and SERVE issuance. Each future operation still requires its exact reviewed scope and applicable grant; none is authorized by this readiness result.
- No operational signing, trust activation, media/model execution, index creation, admission, serving, external transfer, canonical-main integration, or Gate promotion occurred.

## Outstanding verification / publication

The focused native source-authority build/test is green. The unchanged Swiftly-shim desktop failure and five unrelated desktop launch-configuration assertions are recorded above; no desktop remediation is within R266 scope. The implementation candidate still requires normal workspace/secret checks, signed execution-branch publication, and independent Architect review before acceptance.
