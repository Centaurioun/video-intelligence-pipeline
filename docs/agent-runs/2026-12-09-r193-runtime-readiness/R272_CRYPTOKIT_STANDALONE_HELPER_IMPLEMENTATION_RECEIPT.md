# R272 CryptoKit Standalone Helper Implementation Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Campaign:** `VIP07-R272-CRYPTOKIT-STANDALONE-HELPER`
**Disposition:** MODEL-FREE IMPLEMENTATION COMPLETE; LIVE KEY, TRUST AND DEPLOYMENT PREDICATES REMAIN HELD

## Repository and publication identities

- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Accepted R272 base: `956247b7e8228656404ea83b6700ad8dbcfd0238` (tree `70cfc1f7977659e291ee3dc436438eacc743cc1e`)
- First signed substantive candidate: `8997de4bdc0455cecadcdbd992228cc025ccf9a5`, tree `fc5ef30e881fa3045e56b9cf6af2cc41cb7af071`, parent `956247b7e8228656404ea83b6700ad8dbcfd0238`.
- Final reviewed implementation candidate: `44e0bc47b58d4cd66ac98292d79f99ca1b7e4c01`, tree `e65f72c0da5f1b116291cd2cd5758d87b66ab350`, parent `8997de4bdc0455cecadcdbd992228cc025ccf9a5`.
- Both candidate commits have valid configured SSH signatures (`git show --show-signature`, status `G`).
- The final candidate changed three paths after the first review candidate: this receipt's technical test seam in `WrappedKeyPersistence.swift` / `AuthorityKeyStoreTests.swift`, and a plan checklist update. The reviewer verified that delta atop the exact first candidate and confirmed the finding resolved; no other changes were made after that verification.
- Canonical main observation: `8b726fdb38835b808deddf6a654b22575abb3889` (unchanged; no integration performed).
- Direct remote execution ref was observed at `8997de4bdc0455cecadcdbd992228cc025ccf9a5` after candidate publication. The final receipt commit and final remote ref are recorded in the handoff accompanying this file; push is performed only after the final signed receipt commit.

## Implemented contract

R272 replaces persistent `SecKeyCreateRandomKey` key storage with CryptoKit Secure Enclave P-256 wrapped-key representations stored as a fixed-service generic-password item in the explicitly opened user login file-based Keychain. The supported public helper API and native request/response contract stay closed and unchanged. P-256/SHA-256, X9.63 public keys, DER signatures, the existing canonical Package 1 signing bytes, fingerprint/grant domains, eight purpose labels, helper identity and fixed deployment path are retained.

Signing requires the independent root-owned custody-pin file at the fixed protected path. Its exact canonical schema binds one lower-case UUID key reference to one lowercase SHA-256 public-key fingerprint. The loader uses bounded descriptor reads through no-follow directory/file opens, checks root ownership, forbidden group/world write bits, ACL absence, regular-file type, stable identity and canonical closed JSON. Key reference and issuer fingerprint are reconciled before key retrieval; after exact-payload terminal confirmation, a fresh zero-reuse `LAContext` is used to retrieve and reconstruct the exact wrapped representation. A round-trip representation and the reconstructed public-key fingerprint must match the independent pin and signed payload before one signature is produced. Context invalidation is unconditional.

Enrollment creates one in-memory CryptoKit Secure Enclave key, requires exact terminal confirmation of its fingerprint before an exclusive Keychain insert, and returns an accepted public identity only after the insert succeeds. Duplicate insertion fails closed. No pin creation, key replacement, silent regeneration or software fallback is implemented.

The production `SecItemCopyMatching` and `SecItemAdd` paths call the tested closed request builders. Tests assert exact allowed attribute keys, generic-password class, fixed service and UUID account, explicit login-Keychain target, fresh authentication-context target, `synchronizable=false`, single-result data retrieval, trusted-application ACL slot, representation-only insert data and duplicate refusal mapping. The ACL path is fixed to `/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper`; the Keychain representation is bounded to 4,096 bytes. The v4 provisioned Data Protection Keychain route remains paused as fallback.

## Verification evidence

Environment observed:

- Swift: `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/swift`, Apple Swift 6.4.2; Xcode 27.2 SDK, arm64 host.
- Python focused adapter environment: `/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python3.13`, Python 3.13.18, pytest 8.3.3.
- R264 regression environment: existing recovered EG2 Python 3.13 environment plus existing R215 site-packages, offline; no dependency installation or download.
- Swift scratch: `/tmp/vip-r272-build.RlxrLi`, outside the repository.

Results on final source tree `e65f72c0...`:

| Check | Result | Exit |
|---|---:|---:|
| `xcrun swift build --package-path native/source-authority --scratch-path /tmp/vip-r272-build.RlxrLi` | Unsigned arm64 Mach-O helper built successfully; `file` confirmed executable architecture | 0 |
| `xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r272-build.RlxrLi` | 23 tests passed | 0 |
| Focused Python source-authority suites: `test_source_authority_macos_adapter.py`, `test_source_authority_contracts.py`, `test_source_authority_verify.py`, `test_pilot_trust_config.py`, `test_local_v2_authority.py` | 176 passed | 0 |
| Frozen 14-file R264 affected regression selection documented in `R268_OWNER_LOCAL_HELPER_STAGE_A_IMPLEMENTATION_RECEIPT.md` | 342 passed, 0 skipped | 0 |
| `git diff --check` / `git diff --cached --check` | Passed | 0 |
| `scripts/verify-workspace.sh --mode feature-worktree --expected-head <candidate>` at base, first candidate and first-candidate staged remediation | Passed; one external reference-pack source/map integrity check was `SKIPPED / NOT_OBSERVED` because the external sources are unavailable in this isolated worktree | 0 |
| Workspace verifier high-confidence secret scan | No tracked/cached-index matches; no tracked credential environment file | 0 |

The R264 selection used the exact file list from the accepted R264 receipt. An initial exploratory invocation used nonexistent provisional test paths and exited 4 before collection; no tests ran. It was corrected by reading the accepted manifest and rerunning the exact 14-file selection above, which passed. That failed path lookup is not included in the successful test count.

The Swift build emits SDK deprecation warnings for `SecTrustedApplicationCreateFromPath`, `SecAccessCreate` and `SecKeychainOpen` (deprecated since macOS 10.10); the selected file-based Keychain ACL mechanism is retained as the bounded R271-supported route. No warnings were hidden.

## Independent review

One independent read-only code review was performed by a GPT-6 Luna / Medium reviewer on candidate `8997de4b...` and the exact three-path successor delta. The reviewer found one medium test-coverage issue: tests checked identity/static settings but did not assert the exact Security request dictionaries. The implementation centralized the production read/add dictionaries in `readQuery` and `insertAttributes`, production calls those same builders, and a synthetic test asserts the closed key sets and all required request values, including duplicate refusal mapping. The reviewer then confirmed the finding resolved against the successor delta and reported no remaining material finding. No key, live Keychain, authentication, or deployment operation was performed by the reviewer.

## R271 Git-hook reconciliation

R271's receipt disclosed a previous commit command that set `core.hooksPath=/dev/null`. R272 did not rewrite that receipt. Inspection found no configured `core.hooksPath`, no global override, and no default Git hooks directory in the shared repository common directory; therefore no executable Git commit hook was configured to be bypassed. `.codex/hooks.json` contains Codex SessionStart/SessionEnd/Subagent lifecycle registry hooks, not Git commit hooks. No applicable Git commit hook was omitted. The R271 candidate's workspace verifier and cached-index high-confidence secret scan were replayed against exact R271 HEAD `956247b7...`: exit 0, one external reference-pack integrity check skipped/NOT_OBSERVED, no high-confidence tracked secret match. All R272 commits used the normal configured signing behavior and no hook-path override.

## R271 feasibility evidence retained; limits

The accepted R271 diagnostic established on this host that one disposable Secure Enclave P-256 CryptoKit key could be created, its opaque device-bound `dataRepresentation` persisted in private scratch and reconstructed in a fresh process without a provisioning profile. The public-key fingerprint remained stable. A fresh authentication operation refused when interaction was disallowed, Yusuf reported cancelling the native authentication prompt and the process returned authentication cancellation without a signature, and Yusuf reported approving the exact non-authorizing positive diagnostic prompt; the resulting DER signature verified with the existing verifier while a modified message was rejected. These Owner UI actions are classified as owner-reported, paired with measured process outcomes; the Controller did not claim direct visual observation of the prompts. R271 also observed an unrelated executable's exact test Keychain read refused after Yusuf selected Deny. The receipt preserves the detailed identities and test boundaries.

This historical evidence is not R272 operational authority. R272 performed only model-free tests and unsigned compilation. The unit tests use injected synthetic effects and never generate a Secure Enclave key, access a live Keychain item, display native authentication, create/install the custody pin, sign an operational payload or invoke the installed helper.

## Remaining holds and minimum next predicates

- Owner key enrollment, creation or replacement and custody-pin creation/installation remain held.
- Actual helper signing/installation or replacement, owner trust provisioning/activation, C4 status enforcement, operational signing, protected media, model inference, BUILD, admission, SERVE, canonical-main integration and Gate promotion remain held.
- Synthetic query-builder and effect tests do not establish live Keychain ACL behavior. The supported APIs used are deprecated macOS file-based Keychain APIs; a future separately authorized platform qualification must observe the final helper's actual ACL behavior and executable identity before operational use.
- Same-user same-account access, biometric confirmation granularity, authentication caching, rollback/revocation, key retirement, privileged-admin compromise and certificate revocation freshness retain the limitations in the accepted R271 receipt. The exact-payload terminal confirmation remains distinct from native biometric authentication.
- The custody pin is a key-selection/custody commitment, not source authorization, operational trust or a substitute for separately configured issuer trust.

No external provider request, package/model/media download, media/model access or production operation was performed for R272. Authorized Git fetch/push operations were used solely to reconcile and publish the execution branch. No canonical main ref was changed.

## R272 artifacts

The 12 substantive paths are the two approved design documents, native README, native CryptoKit/helper implementation, three native test files, Python refusal-code mapping and its adapter test. The receipt is the only additional path. For each substantive file below, the blob is from the final implementation candidate tree `e65f72c0...`; the SHA-256 is over the checked-out file bytes.

| Path | Git blob | File SHA-256 |
|---|---|---|
| `docs/superpowers/plans/2026-12-12-vip-r272-cryptokit-standalone-helper-implementation.md` | `6a9fe4c8e2a9502a84e7d96192b6fbddcf8480a4` | `734cbb4de37f295bb7e624590a8a052e9f24f15d6edf095eb1c581a25c6d20f9` |
| `docs/superpowers/specs/2026-12-12-vip-r272-cryptokit-standalone-helper-amendment.md` | `4e556d63d0057e3e08839a70df77f66f74c175ca` | `a816f42e18a81dcfa0184a4830bcf50d515e81b5350983530178a4a3d9feb84a` |
| `native/source-authority/README.md` | `cc5aac2a055c5a94ca8a2d93efc431f2b3097c97` | `2f9ff3123dd02f4954d344815fbb3b043d59d34a68c8924d25af6c72c2d8e9a0` |
| `native/source-authority/Sources/SourceAuthorityCore/AuthorityCrypto.swift` | `ca34e921c4928895311683320a5564d40ae41f60` | `d650438cefae69eb264dc4836762ad348c7bb6eb43059c802e6398081df208a1` |
| `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift` | `ef0388c8508c1b5cf0bb4b6ba7af331aa79fa609` | `5dce9ae9806325653d677fd03d2c0b1ef5469de3d5a61f6400b629f19caac5c2` |
| `native/source-authority/Sources/SourceAuthorityCore/OwnerKeyPin.swift` | `bf97e0660c62cc9b11091a9455d1a53ffa822045` | `5343098d6c522de72353045c03352af7a2c1cc3dd9b83170cab4f35ab6e74438` |
| `native/source-authority/Sources/SourceAuthorityCore/WrappedKeyPersistence.swift` | `0f0af865197826930a78dd0532de90fb36e7494c` | `733dc0d915cff40a763e93df8548f89e7a59cd78e5383e3c1b0dfb4405190a1b` |
| `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityCryptoTests.swift` | `983ffc8652f492cc318ab16955ac6e3e138705fb` | `fe1838cfb413de42dcf9a6dabbee29fa615808c939a2362471d0e0f995643943` |
| `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityKeyStoreTests.swift` | `621eb3369b0e0b318d9041c11b92e91858ed2921` | `01edfbe66a36a8199c31316d144e978a0302e5607ecdd66478e8d111947333ba` |
| `native/source-authority/Tests/SourceAuthorityCoreTests/OwnerKeyPinTests.swift` | `28a094c31e3ee443709deae0c1e66b8adfbab5a9` | `8525abddb0886bad034f64fdb2562b9d6202abfb1007f20e285fe17615fd77ac` |
| `src/vip_fvs/source_authority/macos_protocol.py` | `285f16b225b7419ccf79a667088bfd15d7b5191e` | `d021a918d992c8aaca49cee72c7873af162177c61b528064372cdd48b3b7270f` |
| `tests/vip_fvs/unit/test_source_authority_macos_adapter.py` | `6fcbbc936df19a0bdb3b3a89e3470bcf48bc584c` | `36576692228913af0690d9456b5b53484242e5fdb3c33e0210f7dc357d018cd4` |
