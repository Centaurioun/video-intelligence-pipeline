# R267 — Owner-Controlled Local Helper Deployment Design

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Design checkpoint:** R267-A01
**Design base:** `e96fdfd99b5d9ae0ba4bb3f7921c9cfb69c6857c`
**Status:** Option B selected; design approval pending; implementation and deployment remain unauthorized.

## Decision and scope

For this single-owner, single-Mac, local-only system, the preferred deployment profile is an explicitly approved Apple Development-signed native helper. Developer ID remains the fallback if the local profile fails its qualification predicates. This choice does not make the helper operationally deployable yet. The existing documented Developer ID policy remains binding until this design is expressly approved. Distribution to other Macs or users is outside this profile.

The helper's Apple code-signing identity authenticates the executable. Yusuf's separate Secure Enclave P-256 key remains the project authority for source-rights, BUILD, output-attestation and serving proofs. Reissuing or replacing the Apple Development certificate must never rotate, replace or implicitly authorize the project authority key.

Unsigned or ad hoc helpers, TEST_ONLY promotion, caller-supplied expected identity, identity-check bypasses, and additional trust/signing subsystems are excluded. This design authorizes no implementation, code signing, installation, key enrollment, trust activation, operational proof, model/media execution or serving.

## Local deployment identity contract

The local profile must select the Apple Development signer class explicitly. The current generic Apple-chain, bundle identifier and Team ID requirement does not by itself establish that class and must not be treated as approval. The production verifier must use a closed profile selected from independently approved trust configuration; it must not infer the profile from whichever certificate happens to validate.

The independently approved deployment commitments must bind all of:

- SHA-256 fingerprint of the exact Apple Development leaf certificate;
- explicit Apple Development signer class, Team ID and helper bundle identifier;
- fixed canonical helper installation path;
- SHA-256 of the exact final signed helper executable artifact installed at that path; and
- the approved entitlement set and code-signing options for that artifact.

The executable digest is computed over the final signed artifact, after signing. Source revision, unsigned build output, bundle identifier, Team ID, or a valid Apple chain alone is insufficient as the deployed executable identity. The protected expected commitments must be independently approved and stored in the existing closed deployment/trust configuration, protected from the unprivileged controller and helper caller. The running process may present an artifact for checking but may not set its own expected certificate, digest, path or signer class.

Preserve the existing resolved-path checks: root-owned helper, protected path components, no group/world write access, no extended ACLs, and Security.framework signature verification before each launch. The verifier must check the closed signer class and all exact pins, and launch only the same protected artifact that it verified. Document the residual path-race assumptions; do not claim resistance to a privileged administrator or root able to replace both executable and trust configuration.

## Entitlements and executable hardening

Apple Development signing must not implicitly grant development privileges to the operational helper. The approved signed artifact must have `com.apple.security.get-task-allow` absent or false and must reject unexpected entitlements. The exact allowed entitlement set and code-signing options are pinned with the artifact commitments and reviewed by Yusuf before deployment.

The implementation design should prefer the existing platform hardening options, including hardened runtime and library validation where compatible, without adding unnecessary entitlements. Qualification must inspect the final signed helper's actual entitlements and flags, and demonstrate the relevant helper operations work with the selected settings. Any dynamic-code loading or injection exception must be identified, justified and narrowly pinned; no blanket dynamic-code entitlement is permitted. Do not claim that code signing alone prevents code injection.

## Authority, expiry and revocation

The Apple signer is only executable identity. It does not grant source rights or authorize BUILD, output attestation or serving. Preserve the four exact purpose-separated project proofs, their current canonical signing bytes and domain, grant-ID reconciliation, exact-payload display and explicit human terminal confirmation.

Certificate expiry, revocation, replacement or re-signing invalidates the deployed identity until Yusuf deliberately reviews and approves a new certificate fingerprint, final signed executable digest, entitlements and protected deployment commitments. Requalification is required after replacement. Renewal of this Apple certificate does not renew or replace Yusuf's Secure Enclave project key.

Offline status has limits: a local verifier cannot establish that an issuer has not revoked a certificate after the last available status observation. Record the source and freshness of any status evidence; fail closed when the approved policy requires a current status and it is unavailable. This local-only design provides no hardware-enforced host binding and no rollback defense against a privileged actor who can restore both old executable and old trust state. A compromised verifier or privileged host can defeat local checks; these are explicit residual risks.

## Minimal implementation boundaries (not an implementation grant)

If a later directive authorizes implementation, prefer the existing identity and trust-loading path:

- Extend the existing closed helper identity/deployment commitment and trust snapshot contract to represent the explicit signer class, certificate fingerprint, Team ID, bundle identifier, canonical path, signed artifact digest and approved entitlement/code-signing commitments.
- Extend the existing `HelperIdentity` / Security.framework requirement path to enforce the selected Apple Development class and exact pins. Do not retain acceptance through the broad generic Apple-chain predicate.
- Keep helper path resolution, ownership and ACL checks in the existing runtime boundary and ensure the verified artifact is the artifact launched.
- Preserve established historical and TEST_ONLY behavior only in their existing explicit nonproduction seams; those seams must not be accepted by production identity verification.

These are candidate existing interfaces, not authorization to change them. No new generic PKI, certificate registry, parallel trust store, generalized signing purpose, or new authority subsystem is in scope. If the closed trust configuration cannot independently protect the expected commitments, stop and request an exact path/interface amendment before writing elsewhere.

## Qualification stages and release gates

These stages are distinct. This design releases none of them.

**A — Model-free implementation qualification.** Deterministic synthetic fixtures cover exact Apple Development selection, wrong signer class, certificate fingerprint, Team ID, bundle ID, artifact digest, entitlement and path mismatch; unsigned, altered, caller-substituted, legacy and TEST_ONLY refusal; and preservation of historical and purpose-separated contracts. Synthetic identity fixtures establish parser and refusal behavior only. They do not substitute for actual macOS certificate-class verification.

**B — Separately authorized real helper verification and launch.** Yusuf separately authorizes code signing and protected installation. Evidence must identify the exact final signed helper artifact and its SHA-256, valid Apple Development signer class and certificate pin, Team ID and bundle ID, canonical protected path and permissions/ACL evidence, exact entitlements and signing options, actual Security.framework signature/class verification, and successful non-signing helper operations. No operational grant signing or Owner-key enrollment occurs in this stage.

**C — Separately authorized Owner key and operational trust qualification.** Yusuf personally performs any Secure Enclave enrollment and reviews the displayed key fingerprint and trust commitments. Evidence must establish non-exportable key custody, P-256 attributes, user-presence behavior and explicit confirmation before any operational proof is issued. Source-rights, BUILD, output-attestation and SERVE remain separately authorized purposes.

## Evidence and known limitations

Apple TN3127 documents distinct Apple Development and Developer ID designated requirements. Its Apple Development example identifies the leaf by its Apple Development common name and WWDR issuer; its Developer ID example uses Developer ID certificate extensions. Apple's Xcode guidance says development-signed software must be re-signed for distribution. This supports selecting a deliberately separate local profile for this non-distribution deployment, but does not establish that this particular helper has passed local signing, launch or Security.framework qualification.

At the R267 base, an Apple Development code-signing identity was previously observed in local identity metadata; the inventory is a prior Controller observation and was not repeated for this design closure. A Developer ID Application identity was not observed. No private-key material was inspected. The native helper remains undeployed; actual signing and launch behavior are unverified.

## References

- Apple, [TN3127: Inside Code Signing: Requirements](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements/)
- Apple, [Creating distribution-signed code for macOS](https://developer.apple.com/documentation/xcode/creating-distribution-signed-code-for-the-mac/)
- Apple, [TN3161: Inside Code Signing: Certificates](https://developer.apple.com/documentation/technotes/tn3161-inside-code-signing-certificates/)
- Existing project deployment contract: `native/source-authority/README.md`
- Accepted readiness evidence: `docs/agent-runs/2026-12-09-r193-runtime-readiness/R266_OWNER_CONTROLLED_NATIVE_AUTHORITY_READINESS.md`

## Repository endpoint reconciliation note

The configured `origin` fetch URL and push URL both identify `https://github.com/Centaurioun/video-intelligence-pipeline.git`. A direct `git ls-remote --heads origin` observed execution branch `e96fdfd99b5d9ae0ba4bb3f7921c9cfb69c6857c` and `main` `8b726fdb38835b808deddf6a654b22575abb3889`. The local `refs/remotes/origin/codex/vip07-r193-runtime-readiness-20261209` remains at `48ea972ab79543f50b106971f07fa062edd81fde`; its ancestry confirms it is five commits behind local `e96fdfd` with zero divergence. The repository's configured fetch refspec fetches `codex/vip07-evidence-first-discovery`, not the active execution branch, explaining why an ordinary fetch did not refresh this remote-tracking ref. This is a stale tracking ref, not evidence that the direct GitHub execution ref is behind. No refspec, remote setting or ref was modified.

## Approval state

`R267_OPTION_B=SELECTED`
`R267_A01_DESIGN_CLOSURE=AUTHORIZED`
`R267_GOVERNING_DESIGN=AWAITING_ARCHITECT_APPROVAL`
`R267_IMPLEMENTATION=NOT_AUTHORIZED`
`R267_CODE_SIGNING_AND_DEPLOYMENT=NOT_AUTHORIZED`
`OWNER_KEY_ENROLLMENT=HELD`
`ALL_OPERATIONAL_HOLDS_PRESERVED=TRUE`
