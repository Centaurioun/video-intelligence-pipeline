# R270-A02 — Apple Development Provisioning Feasibility Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R270-OWNER-KEY-AND-LOCAL-TRUST-QUALIFICATION`
**Directive:** `R270-A02.2`, with local-ref reconciliation under `R270-A02.3`
**Disposition:** `PERSONAL_TEAM_PROVISIONING_FEASIBILITY_ACCEPTED / BOUNDED_QUALIFICATION_ROUTE_SELECTED`

## Repository and publication identity

- Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Receipt authoring base: `5e4d5c824c48dde28f0e95db13ed6095a3506bcc`
- Base tree: `7413747d6ca90a86f37b0eb7ff683fe7d9fd60d8`
- Canonical `main` and `origin/main`: `8b726fdb38835b808deddf6a654b22575abb3889`
- The pre-existing untracked `apps/macos/VIPDesktop/.build/` and `R270_OWNER_KEY_AND_LOCAL_TRUST_QUALIFICATION_RECEIPT.md` were preserved. Neither is included in this receipt commit.

## Account and team eligibility

The Apple Developer account overview identified the account as Hobbyist/Student and offered a Join Apple Developer Program action. The Certificates, Identifiers & Profiles website refused access with the message that this resource is available only to developers enrolled in a developer program or members of an organization's enrolled team. Manual portal provisioning is therefore unavailable to this account.

Xcode exposed Yusuf Iseri's `Personal Team` and the existing Apple Development certificate. The Owner expressly prohibited using the separate organization team; it was not used. No paid membership, new certificate, organization asset, unrelated App ID or additional device was requested or created. The existing signing identity was the sole selected certificate.

## Isolated macOS provisioning experiment

An Xcode-generated disposable project outside the repository was restricted to `macosx`, with bundle identifier `org.centaurioun.vip.SourceAuthorityHelper`, the Personal Team and the existing Apple Development identity. The unrelated `RegexWorkbench` project was not modified. An initial multi-platform template configuration attempted iOS/visionOS provisioning and produced Xcode's no-registered-device diagnostic; those destinations were excluded before the single authorized macOS entitlement provisioning resolution.

The source entitlement used Xcode substitutions, not a hardcoded prefix:

```text
keychain-access-groups = ["$(AppIdentifierPrefix)$(CFBundleIdentifier)"]
```

One model-free Debug macOS `xcodebuild` build completed successfully. Xcode materialized an Xcode-managed Mac Team provisioning profile and signed the disposable scratch app with the existing Apple Development identity. The app was not launched. No actual helper source or artifact was built, changed, installed or replaced.

### Profile evidence

| Field | Observed value |
|---|---|
| Profile name | `Mac Team Provisioning Profile: org.centaurioun.vip.SourceAuthorityHelper` |
| UUID | `5900d056-1f59-4c6d-9c8b-d177b8ee2747` |
| Profile SHA-256 | `ea1c885664cbf7c8f6302fc10c9f3bbf8c5f7201f350c3fb71176b6e02f1ed24` |
| Created | `2026-12-11T20:32:45Z` |
| Expires | `2026-12-18T20:32:45Z` |
| Team identifier | `VF4LJB772J` |
| Application ID prefix | `VF4LJB772J` |
| Profile `Entitlements.com.apple.application-identifier` | `VF4LJB772J.org.centaurioun.vip.SourceAuthorityHelper` |
| Profile `Entitlements.application-identifier` | Absent |
| Profile `Entitlements.keychain-access-groups` | `["VF4LJB772J.*"]` |
| Profile `Entitlements.com.apple.developer.team-identifier` | `VF4LJB772J` |
| `DER-Encoded-Profile` | Present |
| Provisioned devices | One current Mac; device identifier/name omitted from this repository record |

The decoded external profile and the embedded profile in the scratch app have the same SHA-256. The existing Apple Development leaf certificate's DER SHA-256 is `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`; the valid signing identity was present locally and the matching certificate was included in the profile. Certificate validity observed from the certificate was 2026-09-13 through 2027-09-13. Xcode identified the current Mac as the profile's one provisioned device; its identifier is intentionally omitted.

### Scratch signature evidence

`codesign --verify --strict` reported that the scratch app is valid on disk and satisfies its designated requirement. The signed scratch entitlement dictionary was:

```text
com.apple.application-identifier = VF4LJB772J.org.centaurioun.vip.SourceAuthorityHelper
com.apple.developer.team-identifier = VF4LJB772J
com.apple.security.app-sandbox = true
com.apple.security.files.user-selected.read-only = true
com.apple.security.get-task-allow = true
keychain-access-groups = ["VF4LJB772J.org.centaurioun.vip.SourceAuthorityHelper"]
```

The final scratch executable SHA-256 was `29b18e78ef9681ddcce6f004011124deca3c943649ca1af22ec2f3fb504c07c6`. The scratch-only sandbox, user-selected-file and debugger entitlements are not approved helper entitlements. In particular, `com.apple.security.get-task-allow` must be absent or false in any operational helper. The signed Keychain group is exact and contains no wildcard or additional group.

## Binding entitlement adjudication and limits

The Principal Architect accepts the profile-side authorization `VF4LJB772J.*` together with the exact signed executable claim `VF4LJB772J.org.centaurioun.vip.SourceAuthorityHelper`. This is the distinction between a provisioning profile's permitted range and the entitlements actually claimed by a signed executable; no second profile is to be sought solely to remove the profile wildcard.

The broad profile allowance does not itself add groups to the executable. Another appropriately authorized application signed by the same team could potentially claim the same group, however; the group is not cryptographically exclusive to this helper executable. Exact signer/executable/entitlement pinning, the protected deployment path, Secure Enclave constraints and user-presence controls remain necessary.

The relevant profile fields were inspected directly after `security cms` decoding. Top-level `ApplicationIdentifierPrefix`, `TeamIdentifier` and `DER-Encoded-Profile` are present. `Entitlements.com.apple.application-identifier` and `Entitlements.keychain-access-groups` are present with the values above; the differently named `Entitlements.application-identifier` field is absent. Absence of a nonstandard top-level `ApplicationIdentifier` field is not treated as a failure. These decoded plist observations are distinguished from platform validation and runtime qualification: this experiment did not exercise Security.framework validation of an installed helper or Secure Enclave behavior.

## Recommended future implementation and test scope

This receipt grants no source or test changes. If a later directive authorizes implementation, the narrow existing interfaces identified by the accepted R267 design are:

- `src/vip_fvs/source_authority/macos_identity.py` — closed Apple Development signer class, certificate fingerprint, Team ID, bundle ID, final signed executable digest, exact entitlement and signing-option checks through Security.framework.
- `src/vip_fvs/source_authority/macos_deployment.py` and `src/vip_fvs/source_authority/macos_runtime.py` — protected bundle/path resolution and launch of the same artifact whose identity was verified.
- `src/vip_fvs/pilot_trust_config.py` — existing protected deployment commitment/loading boundary, only if it can carry the exact independently approved profile/artifact commitments without adding a parallel trust subsystem.
- Existing focused regression suites: `tests/vip_fvs/unit/test_source_authority_macos_adapter.py` and `tests/vip_fvs/unit/test_pilot_trust_config.py`.
- Existing native key lifecycle/API: `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift`; relevant established test target: `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityCryptoTests.swift`.
- A bundle packaging project and entitlement file do not currently exist. Candidate paths for a future, explicitly granted packaging change are `native/source-authority/SourceAuthorityHelper.xcodeproj/project.pbxproj` and `native/source-authority/SourceAuthorityHelper/SourceAuthorityHelper.entitlements`. They are proposals only; no new path or implementation authority is granted here.

The minimum candidate operational signed entitlement contract is the exact `com.apple.application-identifier`, exact `com.apple.developer.team-identifier`, and only the exact private `keychain-access-groups` value established above if the approved implementation requires that explicit claim. No wildcard signed group, extra group, cross-application sharing, App Group, debugger privilege or unrelated entitlement is allowed. Hardened runtime and library validation remain required. The exact final signed helper digest, certificate pin, canonical protected bundle path, allowed entitlement set and code-signing flags must be independently committed and checked; the currently installed standalone helper does not satisfy this newly evidenced profile/entitlement contract.

## Expiry and renewal boundary

The Personal Team profile is valid for seven days, through `2026-12-18T20:32:45Z`. The Principal Architect accepts it for a bounded local qualification campaign, not as an indefinitely valid operational trust root. No membership purchase is necessary for this stage. Any renewed profile or replacement signed helper must be reconciled against the retained Owner key and exact Keychain group, and the artifact must be requalified. No automatic renewal, certificate replacement, helper resigning or reinstall is authorized. The user-held provisioning profile remains local in Xcode's protected profile storage; neither profile bytes nor private device/account identifiers are committed here.

## Prior qualification state and remaining predicates

R269's installed standalone helper remains unchanged at `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper`, signed artifact SHA-256 `d8ad47774ce703f8939d467ab813122dfd994b5d76eae9172d4db8dbfddc4bf5`, with no embedded entitlements. Its prior non-signing capabilities and synthetic signature-verification observations remain historical R269 evidence only.

The previous single R270 enrollment attempt failed with `NSOSStatusErrorDomain -34018` (`errSecMissingEntitlement` in the selected SDK); it produced no Owner key or public key, did not reach the Owner confirmation prompt, and was not retried. A non-authorizing challenge/parser check and the separate C4 ordinary-status provenance gap remain as recorded in `R270_OWNER_KEY_AND_LOCAL_TRUST_QUALIFICATION_RECEIPT.md`.

Still not observed: a bundle-aware helper built from authorized production source, deployment signing with the accepted profile, protected replacement/install, runtime Security.framework verification of that exact bundle, actual Secure Enclave P-256 enrollment, biometric/user-presence flow, displayed Owner fingerprint confirmation, key retention across profile renewal, key-bound trust configuration, operational proofs and trust activation. C4 status provenance/freshness remediation remains separately held. Any later implementation, actual helper deployment, key enrollment, trust activation, grant issuance, source/media/model operation, BUILD, admission, SERVE, main integration or Gate promotion requires its own applicable directive/authorization.

No Apple account activity beyond this provisioning acquisition, no additional key operation, no actual helper operation, no source/test change, no protected media/model activity and no operational trust action occurred under this receipt.

## External technical references

- Apple, [TN3125: Inside Code Signing: Provisioning Profiles](https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles) — restricted entitlement/profile relationship and profile-vs-signed-code entitlement behavior.
- Apple, [TN3137: On Mac Keychains](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains) — macOS Data Protection Keychain and code-signing entitlement groups.
- Apple, [About your developer account](https://developer.apple.com/help/account/basics/about-your-developer-account/) — Personal Team resource/expiry limits.
- Apple Developer Forums, [DTS discussion of Personal Team keychain access groups](https://developer.apple.com/forums/thread/821896) — useful iOS example, not evidence of macOS eligibility; this machine's Xcode result is the direct macOS evidence.
- GitHub examples reviewed: [Kessa enclave runbook](https://github.com/Gneiss-Group/Kessa/blob/main/docs/enclave-runbook.md) and [AuthBox handoff](https://github.com/MARUCIE/authbox/blob/main/HANDOFF.md). These are corroborating implementation reports, not authoritative Apple policy.
- No directly relevant Reddit evidence was found; no Reddit report is relied on for this disposition.

## R270-A02 disposition

`PERSONAL_TEAM_PROVISIONING_FEASIBILITY=ACCEPTED`
`PROFILE_SIDE_WILDCARD=ACCEPTED`
`EXACT_SIGNED_PRIVATE_GROUP=OBSERVED_AND_ACCEPTED_FOR_FUTURE_QUALIFICATION`
`PERSONAL_TEAM_PROFILE_VALIDITY=7_DAYS`
`DURABLE_OPERATIONAL_DEPLOYMENT=NOT_ESTABLISHED`
`SOURCE_TEST_IMPLEMENTATION=HELD`
`ACTUAL_HELPER_REPLACEMENT=HELD`
`SECURE_ENCLAVE_ENROLLMENT=HELD`
`C4_STATUS_ENFORCEMENT_REMEDIATION=HELD_SEPARATELY`
`OPERATIONAL_TRUST_ACTIVATION=HELD`
`MODEL_MEDIA_BUILD_ADMISSION_SERVE=HELD`
`CANONICAL_MAIN_INTEGRATION_GATE_PROMOTION=HELD`

## Local ref discrepancy reconciliation

The local worktree and its Git common directory are the expected worktree and `/Users/yusuf/Repos/video-intelligence-pipeline/.git`. The repository is not shallow; no replacement refs or grafts were present. Effective `origin` fetch/push URLs resolve to the configured Centaurioun GitHub repository, with no URL rewrite observed. GitHub's authenticated API ref response, raw `git ls-remote --refs origin refs/heads/codex/vip07-r193-runtime-readiness-20261209`, local `HEAD`, and `HEAD^{tree}` all agreed at `5e4d5c824c48dde28f0e95db13ed6095a3506bcc` / `7413747d6ca90a86f37b0eb7ff683fe7d9fd60d8`. Local ancestry contains `48ea972ab79543f50b106971f07fa062edd81fde` as the common ancestor, with `5e4d5c8` twelve commits ahead and zero behind.

The contradictory `refs/remotes/origin/codex/vip07-r193-runtime-readiness-20261209` value `48ea972...` was a stale remote-tracking ref, not the GitHub branch head. The repository's effective `remote.origin.fetch` refspec tracks only `codex/vip07-evidence-first-discovery`; consequently `git fetch --prune origin` did not refresh this execution branch tracking ref. The discrepancy is resolved without changing Git configuration, refs, shallow boundaries, replacements, worktrees or history. Direct GitHub observations, not this stale tracking ref, are the publication authority.
