# R273 Standalone Helper Signed Candidate Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R273-STANDALONE-HELPER-PLATFORM-QUALIFICATION`
**Disposition:** `SCRATCH_SIGNED_CANDIDATE_QUALIFIED / PROTECTED_INSTALLATION_AND_OWNER_KEY_OPERATIONS_HELD`

## Repository provenance

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Corrected source candidate: `3b5239d803bd274a34d454c3f556e44035272bee`; tree `134f7d9d3bbca15d9e4e58f3d8130b11a56bbd57`; parent `7203ad4d6c3c9c7cae21becab7e7f58c0141b7de`.
- A03 receipt checkpoint: `d0f98b1f0e0cb2fa499a8f6d8bdc63b06dc727a3`; tree `2d00e963bb07a8c1c81854e20c9bd887d3e063bc`; parent `3b5239d803bd274a34d454c3f556e44035272bee`.
- A03 source candidate and receipt checkpoint were signed with the configured Git identity and published by ordinary fast-forward. Direct execution ref was last verified at `d0f98b1f0e0cb2fa499a8f6d8bdc63b06dc727a3` before this receipt commit. Canonical `main` remains `8b726fdb38835b808deddf6a654b22575abb3889`.
- Existing unrelated untracked `.build/`, R270 receipt draft and R271 plan remain preserved and excluded.

The detailed A03 correction, RED/GREEN evidence, exact file blobs and independent review are recorded in [R272_A03_FINAL_KEYCHAIN_SCOPE_CORRECTION_RECEIPT.md](R272_A03_FINAL_KEYCHAIN_SCOPE_CORRECTION_RECEIPT.md).

## Toolchain, build and final signed artifact

Observed toolchain: Xcode 27.2 (build 27B52); Swift 6.4.2 (`swift-driver 1.168.6`, target arm64-apple-macosx27.0.0); host arm64. No package dependencies were installed or downloaded.

The corrected Release executable was built from the exact source candidate in private scratch `/tmp/vip-r273-helper.mgydAt/`, then one scratch artifact was signed using the existing identity selector `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`. No profile, app bundle or entitlement was used. The final signed executable SHA-256 (measured after signing) is:

`22881fbeecf5090f211645863a19b03d2e10ac75bde583424a29f01fff8fe2b7`

Observed identity and security facts:

- Identifier: `org.centaurioun.vip.SourceAuthorityHelper`.
- Signer class/name: Apple Development, `Apple Development: yiseri@gmail.com (67CW4SFWPM)`.
- Team ID: `VF4LJB772J`.
- Leaf certificate DER SHA-256: `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`.
- `security find-identity -v -p codesigning`: one valid identity observed. The signer certificate fingerprint is pinned to the accepted R269/R273 identity record; certificate expiry is 2027-09-13. The earlier accepted offline validation limitation remains: no current cached OCSP response was observed, so current revocation status is not established.
- `codesign --verify --strict --verbose=4`: passed; the candidate satisfies its designated requirement.
- `codesign -dvvv`: `CodeDirectory flags=0x12000 (library-validation,runtime)`, runtime 13.0, Team ID as above, no embedded entitlement dictionary, no sealed resources or app bundle.
- `file`: thin arm64 Mach-O.
- The production `check_code_identity` Security.framework checker returned `True` when given the independently computed executable digest and exact pinned Apple Development identity profile (certificate digest, identifier, Team ID, empty entitlement dictionary and required flags). This verifies the signed scratch binary identity; it does not bypass or claim the fixed protected-path deployment check.

Build/sign/verification command sequence:

```sh
xcrun swift build --package-path native/source-authority --scratch-path "$SCRATCH/build" -c release
cp "$SCRATCH/build/release/source-authority" "$SCRATCH/final/SourceAuthorityHelper"
/usr/bin/codesign --force --sign B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7 \
  --identifier org.centaurioun.vip.SourceAuthorityHelper \
  --options runtime,library --timestamp=none --verbose=2 "$SCRATCH/final/SourceAuthorityHelper"
/usr/bin/codesign --verify --strict --verbose=4 "$SCRATCH/final/SourceAuthorityHelper"
```

The scratch artifact received only non-key operations:

| Operation | Observation |
|---|---|
| `capabilities` | Exit 0; macOS supported, Secure Enclave host candidate and user-presence capability true; `secure_enclave_signing=NOT_OBSERVED`. |
| Existing synthetic P-256 verification vector | Exit 0; `ok=true`, `valid=true`. |
| Same signature with one-byte modified message | Exit 0; `ok=true`, `valid=false`. |

No `enroll`, `public-key`, `sign`, actual Keychain retrieval, Owner-key operation or protected pin operation was invoked. The diagnostic key's prior R271 evidence is not upgraded by this candidate qualification.

## Installed R269 helper and replacement safety

The installed helper was checked read-only after scratch qualification:

- Fixed path: `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper`.
- SHA-256: `d8ad47774ce703f8939d467ab813122dfd994b5d76eae9172d4db8dbfddc4bf5` (unchanged from accepted R269).
- Mode/owner/group: `0755`, `root:wheel`.
- `codesign --verify --strict`: valid on disk and satisfies its designated requirement.
- Identifier: `org.centaurioun.vip.SourceAuthorityHelper`; Team ID `VF4LJB772J`; signer Apple Development `yiseri@gmail.com (67CW4SFWPM)`; flags `0x12000` (runtime, library validation).

No write was made to this helper or its parent directories. Proposed later replacement procedure, subject to a separate exact-artifact Owner approval and installation release:

1. Revalidate the old installed digest/identity and confirm a unique root-owned backup/staging name is absent; refuse any unexpected existing path.
2. Copy the approved candidate to a root-owned, non-writable sibling staging path; compare its final executable SHA-256 and all identity facts against the exact reviewed receipt, then run strict signature and protected-path checks on the staged bytes.
3. Preserve the existing helper as an exact-digest, uniquely named root-owned backup before an atomic same-filesystem rename of the staged candidate into the fixed location. Do not overwrite an unrecognized artifact.
4. Recheck installed digest, signature, ownership, modes, ACLs, symlinks and executable identity. If verification fails, restore only the verified backup using an atomic rename and verify its original digest; retain both artifacts and stop if rollback state is ambiguous.
5. Do not perform any step until the separate protected-installation authorization names this exact candidate digest and destination.

This procedure was prepared as text only; no staging, backup, installation or replacement occurred.

## Remaining predicates and operational holds

This receipt establishes scratch build/signature identity and non-key verification only. It does not establish final deployed-path invocation, live Keychain ACL behavior under the corrected matching selector, exact trusted-application executable binding on the installed candidate, Owner key enrollment/use, custody-pin creation/installation, C4 status enforcement, operational trust, live source rights, or actual model/media operation. Those remain separate authorized and verified predicates.

No helper install/replacement, Owner-key create/read/sign/delete, live Keychain mutation, custody pin, operational trust, operational grant/attestation, C4 remediation, Apple account/provisioning action, media/model access, inference, BUILD, admission, SERVE, rendering/export, canonical-main integration or Gate promotion occurred. The installed R269 helper, v4 fallback evidence and unrelated worktree state were preserved.
