# R272 CryptoKit Standalone Helper Implementation Plan

> **For agentic workers:** Execute the approved R272 contract task-by-task using Superpowers executing-plans. The retained Controller is the sole writer and integrator.

**Goal:** Implement the narrow CryptoKit Secure Enclave persistence correction while retaining the v3 standalone helper contract.
**Architecture:** Keep public wire and trust APIs fixed. Add closed Keychain persistence and a root-protected independent key-pin loader behind internal effect seams; the production adapters exclusively use CryptoKit SEP and macOS Security APIs.
**Tech Stack:** Swift 6.4.2, CryptoKit, LocalAuthentication, Security.framework, Darwin, Python 3.13, pytest.
**Spec:** `docs/superpowers/specs/2026-12-12-vip-r272-cryptokit-standalone-helper-amendment.md`

## Global Constraints

- Use only the existing Xcode 27.2 / Swift 6.4.2 and pinned Python 3.13 environments.
- Do not modify `main.swift`, helper identity/runtime, v3 trust, grants, C4, installed helper or other subsystems.
- Do not create/use real SEP keys, authenticate, mutate production Keychain, or create/install the custody pin.
- Keep Keychain service, account validation, selected login Keychain, application ACL, synchronization and representation handling closed.
- Do not modify paths outside R272 §6.
- Preserve all pre-existing untracked data.

---

### Task 1: Establish baseline and hook evidence

**Files:** No code writes. Record facts in the final authorized receipt.

- [ ] Confirm current worktree, branch, HEAD/tree, status, direct remote ref and canonical main; retain existing untracked paths.
- [ ] Inspect Git `core.hooksPath`, effective hooks directory and executable hooks, repository `.codex/hooks.json`, and registry-hook behavior.
- [ ] Re-run the R271 receipt candidate's applicable workspace and secret checks against commit `956247b7e8228656404ea83b6700ad8dbcfd0238`; do not rewrite R271.
- [ ] Record non-applicable or unreconstructable hooks/checks explicitly.

### Task 2: Specify testable pin and effect boundaries

**Files:**
- Create: `native/source-authority/Tests/SourceAuthorityCoreTests/OwnerKeyPinTests.swift`
- Create: `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityKeyStoreTests.swift`

- [ ] Write failing tests for exact key-pin schema, canonical bytes, root ownership, permissions, ACL, symlinks, bounded/no-follow reads, missing or malformed pin, and key reference/fingerprint mismatch.
- [ ] Write failing tests for closed service/account/login-keychain queries, application-specific ACL construction, sync false, no broad search, no save before exact confirmation, duplicate refusal and exact-current-item cleanup.
- [ ] Run the new Swift tests in isolated scratch and confirm failures are behavioral/compile failures caused by missing APIs.

### Task 3: Implement protected custody-pin loader

**Files:**
- Create: `native/source-authority/Sources/SourceAuthorityCore/OwnerKeyPin.swift`
- Modify: `native/source-authority/Tests/SourceAuthorityCoreTests/OwnerKeyPinTests.swift`

- [ ] Implement a fixed-path, bounded, descriptor-based read; do not accept a caller path or write the pin.
- [ ] Reject unsafe path components, symlinks, nonregular files, non-root ownership, writable modes, ACLs, oversized/unstable data, duplicate/unknown JSON fields, noncanonical bytes, malformed references and fingerprints.
- [ ] Run pin tests GREEN; do not alter filesystem ownership/ACLs in test environment.

### Task 4: Implement fixed file-based Keychain adapter

**Files:**
- Create if required: `native/source-authority/Sources/SourceAuthorityCore/WrappedKeyPersistence.swift`
- Modify: `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift`
- Modify: `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityKeyStoreTests.swift`

- [ ] Add internal effects for Security queries, CryptoKit key construction, LAContext, pin reading and terminal confirmation; public calls expose no injectable factories.
- [ ] Implement exact generic-password service/account in the computed user `login.keychain-db`, explicit keychain targeting, synchronizable false, trusted-app ACL restricted to the fixed helper executable and bounded representation-only payload.
- [ ] Exercise the exact production read/add attribute dictionaries through their shared builders, including explicit keychain/context, closed key sets, trusted-app ACL slot, synchronization policy and duplicate refusal.
- [ ] Ensure duplicate insert fails and no broad search or unrelated cleanup is possible.
- [ ] Run focused tests GREEN without invoking live Security/CryptoKit key-management effects.

### Task 5: Replace signing and enrollment flow

**Files:**
- Modify: `native/source-authority/Sources/SourceAuthorityCore/AuthorityKeyStore.swift`
- Modify: `native/source-authority/Sources/SourceAuthorityCore/AuthorityCrypto.swift`
- Modify: `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityCryptoTests.swift`
- Modify: `native/source-authority/Tests/SourceAuthorityCoreTests/AuthorityKeyStoreTests.swift`
- Modify: `src/vip_fvs/source_authority/macos_protocol.py`
- Modify: `tests/vip_fvs/unit/test_source_authority_macos_adapter.py`

- [ ] Add failing controls for issuer fingerprint parsing and pin-to-keyRef/payload identity matching.
- [ ] Implement SEP-only create/reconstruct using the R271-qualified access-control attributes and CryptoKit P-256 API; emit X9.63 and DER representations without changing digest domains or canonical bytes.
- [ ] For sign, require exact terminal confirmation, then load pin/item, construct fresh zero-reuse LAContext, reconstruct, reconcile both fingerprints, sign once, invalidate on all exits, and fail closed.
- [ ] For enroll, create once in memory, display/confirm fingerprint before exclusive Keychain insert, return no accepted result on refusal/failure and never overwrite/regenerate an existing item.
- [ ] Preserve verification-only behavior and all eight signing purposes. Add only typed refusals required to preserve exact failure meaning through the existing Python protocol.
- [ ] Run targeted Swift and Python RED/GREEN tests after each behavior slice.

### Task 6: Documentation and compatibility review

**Files:**
- Modify: `native/source-authority/README.md`
- Modify: spec and plan above as needed.

- [ ] Document the R272 persistence/pin contract, the nonqualifying unit-test boundary and unresolved platform predicates.
- [ ] Verify existing crypto vectors, eight purposes, public helper API and wire protocol remain byte-compatible.

### Task 7: Integrated qualification

**Files:** No source outside the above.

- [ ] Record `xcrun --find swift`, `xcrun swift --version`, Python executable/version and isolated scratch paths.
- [ ] Run `xcrun swift test --package-path native/source-authority --scratch-path <isolated path>`.
- [ ] Compile unsigned executable with the same isolated scratch; do not sign, install, or invoke key operations.
- [ ] Run focused Python source-authority suites and existing authorized BUILD/admission/output-evidence/serving regressions selected from current manifests.
- [ ] Run workspace verifier, staged secret scan, static checks and `git diff --check`; distinguish skips and baseline failures.

### Task 8: Independent review, receipt and publication

**Files:**
- Create: `docs/agent-runs/2026-12-09-r193-runtime-readiness/R272_CRYPTOKIT_STANDALONE_HELPER_IMPLEMENTATION_RECEIPT.md`

- [ ] Submit one immutable signed implementation candidate for focused independent review.
- [ ] Resolve material findings only within R272 writable scope and rerun affected qualification.
- [ ] Record exact SHAs, tree/parent/blob identities, paths, commands/counts/exits, test provenance, review, final security contracts, open platform predicates and R271 hook reconciliation.
- [ ] Stage only R272 paths, allow configured Git hooks to run, sign normally, verify the candidate, fetch and fast-forward-push only the authorized execution branch, then confirm direct remote HEAD/tree and unchanged main.
