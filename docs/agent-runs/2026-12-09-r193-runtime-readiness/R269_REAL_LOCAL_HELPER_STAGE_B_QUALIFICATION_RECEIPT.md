# R269 Real Local Helper Stage B Qualification Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R269-OWNER-LOCAL-HELPER-STAGE-B`
**Disposition:** `STAGE_B_DEPLOYED_AND_NON_SIGNING_QUALIFICATION_PASSED / REVOCATION_STATUS_NOT_OBSERVED`
**Stage A base:** R268 final receipt commit `ff09dbd5f0dbd2bd7bfe5400710b8a14df1eb160`, tree `c00b861c2c18a00208463de42fadfc2aa33ade43`
**Accepted implementation:** `ed0fe148e692c6f814413f2ba041f72f61667262`

## Repository and execution provenance

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Stage B started from local HEAD `ff09dbd5f0dbd2bd7bfe5400710b8a14df1eb160`, tree `c00b861c2c18a00208463de42fadfc2aa33ade43`.
- Direct GitHub execution ref matched `ff09dbd5f0dbd2bd7bfe5400710b8a14df1eb160`; canonical `main` was `8b726fdb38835b808deddf6a654b22575abb3889`.
- Pre-existing untracked `apps/macos/VIPDesktop/.build/` was preserved untouched. No Stage A source or test path changed.
- Native executable was built in an isolated temporary scratch directory outside the repository. The signed artifact and qualification scratch evidence remain local; no model, media, certificate private key or credentials were committed.

## Native build and test results

Toolchain and package evidence:

- Xcode: `27.2`, build `27B52`.
- Swift: `6.3.3 (swift-6.3.3-RELEASE)`, host architecture `arm64`.
- Package: `native/source-authority`; executable product `source-authority`; no third-party Swift package dependencies.
- Commands:

```sh
xcrun swift build --package-path native/source-authority --scratch-path "$SCRATCH/build"
xcrun swift test --package-path native/source-authority --scratch-path "$SCRATCH/test"
```

Both commands exited 0. Build completed successfully. Swift Testing ran 7 tests, 7 passed, 0 failed, 0 skipped. Existing tests include ordinary-purpose allowlist compatibility, exact canonical payload verification, ephemeral nonpersistent test-key cryptography and signature rejection. No Owner key or persistent key operation was invoked by the test run.

## Apple Development identity and signed executable

Read-only Keychain identity inventory found one valid codesigning identity. No certificate was enrolled and no signing key was created. The selected existing identity was used only to sign the exact local helper artifact under R269 authorization.

Certificate facts independently inspected from the public leaf certificate:

- Signer class: Apple Development; certificate chain: Apple WWDR G3 and Apple Root CA.
- Team ID from certificate `subject.OU`: `VF4LJB772J`.
- Leaf certificate DER SHA-256: `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`.
- Validity: 2026-09-13 12:19:52 GMT through 2027-09-13 12:19:51 GMT; valid at the Stage B evaluation time.
- The Keychain display-name suffix `67CW4SFWPM` is a different developer/member identifier; it is not the Team ID. The certificate OU is the Team ID.
- Public certificate chain verification command, with both local-certificate-only and offline-revocation modes:

```sh
security verify-cert -c "$CERT_PEM" -p codeSign -L -R offline -v
```

Result: `certificate verification successful`, exit 0. The trust output contained no cached OCSP response (`checkOCSP=0`); therefore current revocation status is **NOT_OBSERVED**. This result does not establish current comprehensive revocation knowledge.

Final signed executable:

- Code-signing identifier: `org.centaurioun.vip.SourceAuthorityHelper`.
- Final signed Mach-O SHA-256: `d8ad47774ce703f8939d467ab813122dfd994b5d76eae9172d4db8dbfddc4bf5`.
- Actual CodeDirectory options: `0x12000 (library-validation,runtime)`; hardened runtime and library validation are present.
- Runtime version: `13.0.0`; executable is thin `arm64` Mach-O.
- Entitlements: none embedded; accepted Security.framework extraction and the pinned empty-entitlement comparison both passed.
- No secure timestamp was requested (`--timestamp=none`); `Signed Time` is local signing metadata, not a secure timestamp.
- Signing command (identity selected by its Keychain SHA-1 certificate lookup value):

```sh
/usr/bin/codesign --force --sign B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7 \
  --identifier org.centaurioun.vip.SourceAuthorityHelper \
  --options runtime,library --timestamp=none --verbose=4 \
  "$SCRATCH/final/SourceAuthorityHelper"
```

The command exited 0. The source code came from the accepted Stage A candidate; the final digest above is over the signed executable bytes, not the unsigned build output.

## Owner approval and protected installation

Before installation, Yusuf was shown the actual signer class and Team ID, certificate DER SHA-256 and validity, executable identifier, final signed artifact SHA-256, security options, entitlement state, timestamp choice, revocation limitation and exact fixed installation target. Yusuf explicitly approved installing that exact artifact to:

```text
/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper
```

The destination and both `Centaurioun` / `VIP` directory components were confirmed absent before the operation. The approved bytes were installed through macOS administrator authorization using `install`; no existing artifact was overwritten. Installed SHA-256 exactly matches the approved artifact. Observed installed mode and ownership: executable `0755`, `root:wheel`; created directory components `0755`, `root:wheel`. Existing `/Library/Application Support` is root-owned and not group/world writable. No extended ACLs were found. The accepted `root_protected_deployment_path()` returned `True` for the installed path.

Only the fixed helper and its two missing parent directories were created. No unrelated system paths or permissions were changed.

## Actual Security.framework and non-signing helper qualification

The installed helper was verified through the accepted production low-level identity and runtime boundary, not through a caller-supplied identity checker or a synthetic operational trust object. `resolve_helper(HelperRuntime(executable=..., identity=...))` independently checked the protected resolved path and invoked `check_code_identity()` before each operation. For the Apple Development profile that implementation:

1. Recomputed the installed executable SHA-256.
2. Applied the closed Apple Development designated requirement (Apple anchor, exact bundle identifier, certificate OU Team ID, Apple Development leaf CN prefix and WWDR issuer marker).
3. Ran `SecStaticCodeCheckValidity` with certificate-expiration checking.
4. Retrieved Security.framework signing information and compared actual leaf DER SHA-256, code identifier, Team ID, entitlements and signing flags to the selected identity commitments.

All exact comparisons passed for the installed executable. This confirms the actual selected helper against the authorized local identity profile; it does not qualify an operational project-authority key or grant.

Operations exercised through the accepted protected runtime path:

| Operation | Observed result |
|---|---|
| `capabilities` | Exit 0; `ok=true`; macOS supported; Secure Enclave host candidate and user-presence capability reported true; `secure_enclave_signing=NOT_OBSERVED`. |
| `verify` with the existing synthetic known-valid P-256 vector | Exit 0; `ok=true`, `valid=true`. This is cryptographic test-vector evidence only, not an operational proof. |
| `verify` with one signature byte changed | Exit 0; `ok=true`, `valid=false`; invalid signature was refused. |

No `sign`, `enroll` or `public-key` operation was invoked. No Owner project key or synthetic placeholder project-authority key was created or accessed.

## Network and revocation boundary

- The Apple Development local signing operation used `--timestamp=none`, so it did not request Apple’s secure timestamp service. Notarization and Developer ID distribution signing were not used.
- The leaf certificate contains an OCSP responder URL. The certificate chain check explicitly used `security verify-cert -L -R offline`, which only consults local certificates and cached revocation responses and makes no network requests. It succeeded for chain and validity, but the output showed no cached OCSP response. Revocation status is therefore `NOT_OBSERVED`, not “not revoked”.
- The accepted `SecStaticCodeCheckValidity` call supplies `kSecCSConsiderExpiration` and does not set `kSecCSAllowNetworkAccess` or force revocation checking. The installed SDK documents `kSecCSAllowNetworkAccess` as the explicit network-enabling flag and `kSecCSNoNetworkAccess` as the explicit no-network flag. No external validation service was requested by this run. Network packet telemetry was not collected, so this receipt does not claim host-wide network isolation or comprehensive revocation freshness.
- Apple’s certificate and code-signing documentation likewise distinguishes local development signing from Developer ID timestamp requirements and cautions that offline validation cannot establish fresh revocation status.

## Remaining Stage C prerequisites and holds

Stage B does not authorize or establish:

- Secure Enclave project-authority key enrollment or private-key use.
- Operational trust configuration, status/revocation state, grants or attestations.
- Source-rights, BUILD, output-attestation or SERVE proof issuance.
- Protected source/prepared media access, actual indexing/admission/serving, model loading or inference.
- External transfer, canonical-main integration or Gate promotion.

Stage C remains separately held. Future owner-key enrollment, exact trust configuration, key-fingerprint review and any operational proof require their own applicable authorization and local Owner confirmation. The Apple executable-signing identity remains separate from the project-authority key.

## Verification disposition

The first manually prepared capabilities request was rejected because the scratch JSON included a trailing newline; the helper requires exact canonical bytes. The next two manually prepared `verify` requests initially used descriptive encoding labels instead of the protocol’s exact `X963` and `X962_DER` constants. These were scratch request-construction errors, not source defects. After correcting only the scratch requests, the protected-path capabilities, valid-vector and invalid-signature operations all passed with the results above.

The final workspace verifier, receipt-only commit identity/tree/blob/file hash/signature, direct post-push execution ref and Architect review disposition are recorded in the Controller’s publication report. The sole repository change for R269 is this receipt. All prior operational holds remain in force.
