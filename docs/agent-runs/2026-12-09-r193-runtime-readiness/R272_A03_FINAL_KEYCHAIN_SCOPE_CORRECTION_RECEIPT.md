# R272-A03 Keychain Scope Correction and R273 Scratch Helper Qualification

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Disposition:** `A03_CORRECTIONS_REVIEWED_AND_VERIFIED / R273_SCRATCH_SIGNED_HELPER_QUALIFIED / OWNER_KEY_AND_OPERATIONAL_USE_HELD`

## Repository and immutable candidate

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- A03 base: `7203ad4d6c3c9c7cae21becab7e7f58c0141b7de`, tree `868af5c57f2025087b3be3336f2afe5c2b51c0ce`.
- Signed correction candidate: `3b5239d803bd274a34d454c3f556e44035272bee`, tree `134f7d9d3bbca15d9e4e58f3d8130b11a56bbd57`, parent `7203ad4d6c3c9c7cae21becab7e7f58c0141b7de`.
- The candidate has a valid configured Git signature (`git show --show-signature`, status `G`).
- Direct remote execution ref was fetched at `7203ad4d6c3c9c7cae21becab7e7f58c0141b7de` before publication. The signed correction candidate was published by ordinary fast-forward; the direct remote execution ref was then observed at `3b5239d803bd274a34d454c3f556e44035272bee`. This receipt is being published as its fast-forward successor.
- Canonical `main` remains `8b726fdb38835b808deddf6a654b22575abb3889`; no integration was performed.

## A03 correction

The `SecItemCopyMatching` query now uses `kSecMatchSearchList` containing only the explicitly opened login Keychain. The `SecItemAdd` attributes continue to target it with `kSecUseKeychain`. The enrollment terminal prompt now displays the exact generated key reference and fingerprint before insertion, while retaining the exact typed `ENROLL <fingerprint>` confirmation. README semantics were corrected accordingly. No live Keychain query or enrollment operation was performed for this correction.

RED was observed before implementation: both new tests failed against the old query/prompt (five assertion failures). GREEN: both focused tests pass. A GPT-6 Luna / Medium independent reviewer inspected the exact four-file delta and returned PASS with no material findings.

## Verification

- `xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r272-build.A03 --filter 'wrappedKeySecurityQueriesAreClosedAndExplicitlyScoped|enrollmentDisplaysExactPendingReferenceAndFingerprintBeforeInsert'`: 2 passed, exit 0.
- `xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r272-build.A03`: 24 passed, 0 failed/skipped, exit 0. Existing macOS file-Keychain deprecation warnings remain visible.
- `PYTHONPATH=src:experiments <pinned Python 3.13> -m pytest -q tests/vip_fvs/unit/test_source_authority_macos_adapter.py tests/vip_fvs/unit/test_source_authority_verify.py`: 65 passed, exit 0.
- `git diff --check`: passed.
- `scripts/verify-workspace.sh --mode feature-worktree --expected-head 7203ad4d6c3c9c7cae21becab7e7f58c0141b7de`: exit 0; one reference-pack source/map check skipped as `NOT_OBSERVED` because external sources are unavailable; development source authorization reported `DISABLED_BY_OWNER`; tracked-file high-confidence secret scan found no matches.

Changed file identities in candidate tree:

| Path | Git blob | File SHA-256 |
|---|---|---|
| `native/source-authority/README.md` | `f87b7c8749263b22cb08d66224660050aee4bf8f` | `6374463c259b357b5cceff328b10ded363ca566e1db0e1ecd3e3baf8044114d3` |
| `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift` | `a6a69b5719b6902d9cd26329cf6b25558f8d98bb` | `91d0be0e099661847a2544b1933dcd7daba9887bcf4585f2974048b4113534d2` |
| `native/source-authority/Sources/SourceAuthorityCore/WrappedKeyPersistence.swift` | `1423b5f5e0fc78a68bd299e0b863caba06310087` | `97808884c9fcaa3f6d02bff9980b7bfa756cc6ad546288e9370000aa28e92904` |
| `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityKeyStoreTests.swift` | `f2921f756f2c2f2fc44174c0bf39d775b92df692` | `627a3c6982d5805a0d79b7824e7066b5974772ca6d80d7b80b901a21394a24c1` |

## R273 bounded scratch helper qualification

A Release `source-authority` executable was built with the installed Xcode/Swift toolchain in private scratch `/tmp/vip-r273-helper.mgydAt/`. One scratch copy was signed with the existing Apple Development identity; no profile, app bundle, entitlement, account change or deployment was used. Artifact digest below is over the final signed executable bytes:

- SHA-256: `22881fbeecf5090f211645863a19b03d2e10ac75bde583424a29f01fff8fe2b7`.
- Code identifier: `org.centaurioun.vip.SourceAuthorityHelper`; Team ID: `VF4LJB772J`.
- Signer: `Apple Development: yiseri@gmail.com (67CW4SFWPM)`; selected identity fingerprint selector `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`; one valid identity observed.
- Leaf certificate DER SHA-256 pinned from accepted R269 evidence: `94c1d4ed57421e3ca9f4ba861f0610a84e0e25eb9210d83631ea04fa86a8d1c2`.
- `codesign --verify --strict` succeeded. Observed CodeDirectory flags were `0x12000 (library-validation,runtime)`; the Security.framework production identity checker returned true when supplied the pinned Apple Development identity, exact artifact digest, Team ID, identifier, empty-entitlement policy and required flags.
- `file` reported thin arm64 Mach-O. The executable had no embedded entitlement dictionary; there was no profile.
- Native `capabilities` returned success, host candidate and user-presence capability true, and `secure_enclave_signing=NOT_OBSERVED`.
- Existing synthetic verification vector returned `valid=true`; the same vector with a one-byte modified message returned `valid=false`.
- The only observed human interaction for this R271 lineage was Owner-reported approval of the non-authorizing diagnostic authentication request in the preceding session. No signing, enrollment, public-key retrieval or Keychain retrieval against a project Owner key occurred in this R273 qualification.
- The candidate remained in scratch and was not installed, copied to the protected deployment path, or used for operational trust.

R271's separate previously accepted disposable-key feasibility result remains historical evidence only. This receipt does not claim new Secure Enclave key generation, authentication, Keychain persistence or `secure_enclave_signing` observation.

## Holds and preserved workspace state

No Owner authority key was created or accessed; no operational payload was signed; no trust activation, Keychain mutation, helper installation/replacement, protected media/model operation, BUILD, admission, SERVE, main integration or Gate promotion occurred. Existing untracked `apps/macos/VIPDesktop/.build/`, the R270 receipt draft and R271 plan were preserved and excluded from this candidate.

The installed R269 helper at `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper` remains untouched. Any live Keychain ACL behavior, current revocation freshness and operational signer qualification remain separate predicates.
