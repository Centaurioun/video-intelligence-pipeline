# R274 Owner-Key Lifecycle Qualification Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Disposition:** `DEPLOYMENT_AND_KEY_CUSTODY_QUALIFIED / SIGNING_CONTROLS_PARTIAL_AFTER_UNEXPECTED_NEGATIVE_CONTROL_SIGNATURE`

## Repository provenance

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Accepted source: `3b5239d803bd274a34d454c3f556e44035272bee`, tree `134f7d9d3bbca15d9e4e58f3d8130b11a56bbd57`.
- A03 receipt checkpoint: `d0f98b1f0e0cb2fa499a8f6d8bdc63b06dc727a3`.
- R273 receipt checkpoint: `1adf9b084e95017655fcd1870f0a037d74e31eba`, tree `c01004e916656b04ee098478966dc86cc2e2e366`, parent `d0f98b1f0e0cb2fa499a8f6d8bdc63b06dc727a3`; signed and accepted by the Principal Architect.
- Canonical `main` remained `8b726fdb38835b808deddf6a654b22575abb3889`.
- Detailed source correction and platform candidate evidence remain in [R272 A03 receipt](R272_A03_FINAL_KEYCHAIN_SCOPE_CORRECTION_RECEIPT.md) and [R273 signed-candidate receipt](R273_STANDALONE_HELPER_SIGNED_CANDIDATE_RECEIPT.md).

## Protected helper deployment

The exact Owner-approved executable SHA-256 `22881fbeecf5090f211645863a19b03d2e10ac75bde583424a29f01fff8fe2b7` was installed at `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper`. The deployed identity checker and protected-path resolver accepted the installed executable. Direct observations: strict code-signature verification passed; identifier `org.centaurioun.vip.SourceAuthorityHelper`; Team `VF4LJB772J`; pinned leaf certificate DER SHA-256 `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`; arm64; empty entitlements; hardened runtime and library validation flags; root ownership and mode `0755`.

The prior R269 executable was preserved at the approved recovery location. Its digest remains `d8ad47774ce703f8939d467ab813122dfd994b5d76eae9172d4db8dbfddc4bf5`; strict signature verification passed; root ownership and mode `0755` were observed. The recovery copy was not deleted.

The installed helper's non-key capabilities operation and known synthetic P-256 verification passed; the altered-message verification returned false. No replacement rollback was needed.

## Owner key and custody pin

Yusuf personally completed the exact fingerprint confirmation for one Owner Secure Enclave key enrollment. The helper returned a closed successful response with X9.63 public-key encoding. The independently recomputed public-key fingerprint matched the personally confirmed value: `abe2c980463b44c71f8285efa9a429138ab6dc7ae0880453cd9c980a3d293d6d`. The public-key SHA-256 is `2f95ba143f57097e3fc55a77f24413134f5e14adaa5e6d78c2610ca7d7f83e40`.

The protected custody pin was created without overwriting an existing file. Its canonical schema is `vip.source_authority.owner_key_pin.v1`; the file is root-owned, regular, mode `0644`, readable to the Owner, and has no symlink, extended ACL or group/world write permission. Its SHA-256 is `6a48d26d45b4956cd28827d6b8eafc21108b079ba5b0ccb6c2da39d49dad1a73`.

In a separate process, the installed helper's public-key operation reconciled the pin and reconstructed the same public key and fingerprint. One disposable unrelated reader targeted only this exact Keychain item. The Owner reports selecting Deny; the process measured `errSecUserCanceled` (`-128`) and returned no item bytes. This is a bounded negative observation only: it does not prove absolute same-user isolation or executable-hash binding by the Keychain ACL.

Private evidence is retained outside Git under `/Users/yusuf/.codex/private-evidence/R274-2026-12-12/`. No key reference, Keychain locator, wrapped representation, credential or signature bytes are included here.

## Signing-control deviation and disposition requested

The mismatched issuer-fingerprint control refused with `OWNER_KEY_PIN_INVALID` before signing and returned no signature.

For the planned cancellation control, the helper displayed the exact diagnostic digest and Yusuf entered the required terminal confirmation. Yusuf reports that he accidentally accepted the subsequent local authentication prompt with his PIN instead of cancelling it. The process therefore returned a signature during the intended negative control. This was an unexpected signature under R274 §9.

The signature was independently verified against the pinned public key using the existing verification algorithm. Verification of a modified message failed. The production closed grant parser rejected the deliberately incomplete diagnostic envelope before invoking signature verification. The artifact is therefore recorded as `NON_AUTHORIZING_DIAGNOSTIC_ONLY`; no operational grant or trust was created or activated.

As explicitly required by R274 §9, all signing stopped immediately after this unexpected signature. The distinct intended positive control was not run; no additional signature attempt was made. Native authentication cancellation refusal and the separate positive-control procedure remain `NOT_OBSERVED`. This is a procedural deviation and a partial qualification, not a complete signing-control pass. The Principal Architect was asked to adjudicate this disposition. No biometric dialog is treated as approval of the exact payload.

## Verification and holds

Controller-observed outcomes above are distinguished from Owner-reported native UI actions. Private diagnostic inputs, responses and verification outputs remain local and mode-restricted; none are published.

No operational trust was activated, no operational grant or attestation was issued, and no C4 remediation, source-media access, model loading, inference, BUILD, admission, SERVE, rendering, export, canonical-main integration or Gate promotion occurred. No source or test path was changed. Existing unrelated untracked worktree items were preserved.

This receipt documents the completed protected deployment, Owner-key custody and bounded persistence controls, and the precise incomplete signing-control disposition. Final R274 acceptance remains subject to Principal Architect adjudication.
