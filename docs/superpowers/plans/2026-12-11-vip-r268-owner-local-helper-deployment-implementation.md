# Owner-Controlled Local Helper Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task after the Architect approves it and issues the exact Stage A writable scope.

**Goal:** Qualify model-free enforcement of the approved single-owner Apple Development helper identity profile while preserving historical verification, TEST_ONLY seams, exact signed payloads, and all operational holds.

**Architecture:** Extend the existing deployment-rooted trust configuration so an independently protected, closed deployment commitment supplies the expected helper identity to both ordinary V2 trust snapshots and pilot trust consumers. Extend the existing `HelperIdentity` and Security.framework policy adapter to enforce that commitment; keep synthetic tests explicitly nonqualifying and defer actual macOS certificate-class/launch qualification and Owner-key use to separately authorized stages.

**Tech Stack:** Python 3.12 project environment, `pytest`, Swift 6.3.3 selected by Xcode for the existing native package baseline, macOS Security.framework/CoreFoundation bindings, canonical JSON and SHA-256.

**Spec:** `docs/superpowers/specs/2026-12-11-vip-r267-owner-local-helper-deployment-design.md` (approved by Architect at R268 issuance; the document's stale approval-state footer is superseded by that explicit adjudication).

## Global Constraints

- Stage A is model-free and nonqualifying; synthetic fixtures do not establish real Apple certificate-class verification.
- The selected profile is single-owner, single-Mac, local-only Apple Development; Developer ID remains a fallback.
- Bind the Apple Development leaf certificate SHA-256, Team ID, bundle identifier, canonical helper path, final signed executable SHA-256, exact entitlements, and code-signing options.
- Keep the expected deployment commitment independently protected from caller-controlled startup data; missing or legacy operational pins fail closed.
- Preserve existing root-owned path components, no group/world write, no extended ACL, Security.framework signature check, and the same verified-artifact launch boundary.
- Preserve historical signed payload bytes/domain, all four ordinary purposes, Secure Enclave key handling, exact payload display, grant/purpose reconciliation, and explicit terminal confirmation.
- No source/test changes may begin until the Architect approves this plan and issues the exact Stage A writable scope.
- No helper signing, installation, permission changes, key enrollment, trust activation, model/media execution, external transfer, canonical-main integration, or Gate promotion.
- Use only the existing offline pinned Python environment and Xcode-selected Swift toolchain; no dependency or toolchain downloads/upgrades.

## Review Focus

- Caller supplies both expected and observed helper identity — test startup changes cannot alter the independently loaded pin.
- Legacy operational config omits deployment pins — reject before helper invocation; retain it only in explicitly historical or TEST_ONLY paths.
- Apple-chain-valid but wrong signer class or leaf — synthetic policy tests refuse; real Security.framework proof remains Stage B.
- Correct signature but altered final executable, unexpected entitlement, or `get-task-allow=true` — refuse before launch.
- Helper path replacement between verification and execution — assert the existing protected resolved path is used and document residual privileged-host/path-race limits.

## Exact Future Stage A File Map

This is the proposed implementation map for Architect adjudication, not an active write grant. The current R268 grant permits writing only this plan.

- Modify `src/vip_fvs/pilot_trust_config.py`: add a new closed operational trust schema version carrying the approved helper deployment commitments; retain existing v1/v2 parsing semantics and fixed root-owned config plus separately pinned digest loading.
- Modify `src/vip_fvs/local_v2_authority.py`: extend only the operational trust schema version and loader path needed to obtain the independently pinned deployment identity; retain historical/TEST_ONLY schema behavior and BUILD deadline context.
- Modify `src/vip_fvs/source_authority/macos_identity.py`: extend the immutable helper identity and signer-class/certificate/artifact/entitlement policy validation; preserve the existing explicit Developer ID behavior for its historical profile.
- Modify `src/vip_fvs/source_authority/macos_runtime.py`: carry the verified deployment identity into pre-launch validation and preserve the protected-path and resolved-executable lifecycle.
- Modify `src/vip_fvs/source_authority/macos.py`: construct/consume the expanded identity without changing request/response bytes or verifier behavior.
- Modify `tests/vip_fvs/unit/test_pilot_trust_config.py`: closed-schema, independent-digest, compatibility and refusal regressions.
- Modify `tests/vip_fvs/unit/test_local_v2_authority.py`: pinned-identity propagation, legacy/test-only isolation and BUILD deadline regressions.
- Modify `tests/vip_fvs/unit/test_source_authority_macos_adapter.py`: signer/profile/pin/path/artifact/entitlement refusals and verified-artifact launch assertions.
- No Swift source or test modification is expected for Stage A: R266 already closed its ordinary-purpose allowlist correction. Run and preserve the seven-test Swift package baseline only.
- Do not add a module, deployment file, trust store, registry, signer, or configuration path. If the existing fixed trust config cannot carry an independent pin for every consumer, stop and request a precise path/interface amendment.

## Closed Interfaces and Schema Decision

1. Add operational trust schema `vip_fvs.operational_trust_config.v3` while preserving v1 BUILD-only and v2 role-policy parsing exactly. V3 uses the current v2 closed top-level shape and adds no role beyond `BUILD`, `OUTPUT_ATTESTATION`, and `RETRIEVAL`; it adds the deployment profile inside the existing `helper` object.
2. V3 `helper` has exactly these fields: `path: str`, `bundle_identifier: str`, `team_identifier: str`, `signer_profile: str`, `leaf_certificate_sha256: str`, `executable_sha256: str`, `entitlements: dict[str, object]`, and `code_signing_options: list[str]`. `signer_profile` is exactly `APPLE_DEVELOPMENT_LOCAL_V1`; both SHA-256 values are lowercase 64-character digests (leaf digest is over certificate DER; executable digest is over final signed file bytes); path equals fixed `HELPER_PATH`; bundle and Team retain current validation. Stage A approved defaults are an empty entitlement mapping and exactly sorted flags `["CS_REQUIRE_LV", "CS_RUNTIME"]`; `get-task-allow` must be absent/false. Unknown flags/entitlements refuse. Any compatibility exception requires separate Architect adjudication before implementation.
3. Preserve the existing independent trust pin: canonical v3 bytes at `CONFIG_PATH`, SHA-256 independently supplied by the root-protected `APPROVED_DIGEST_PATH`; neither caller startup input nor a parsed config digest can replace that source. The loader validates the root-protected config, digest record and helper path before minting its sealed verified config.
4. Extend `HelperIdentity` to represent the closed signer profile and exact pins. Production macOS verification must require the Apple Development designated signer class, exact leaf fingerprint, Team ID, bundle ID, final executable SHA-256, entitlement policy and required signing options. Validate signature validity with certificate expiration considered, and inspect signing information only after successful Security.framework validity checking. No generic Apple-chain acceptance may satisfy this profile.
5. Ordinary V2 `load_local_v2_trust_snapshot` obtains helper deployment identity from the same no-argument fixed-path pinned trust loader, not from `raw_config`, startup arguments, or caller-computed digests. The ordinary trust config continues to pin project-authority issuer/public-key/status and purpose; it does not independently redefine helper identity. Pilot BUILD, output-attestation and serving consumers keep using the same verified deployment-rooted trust object.
6. Test-only injection remains private to existing test seams, and a TEST_ONLY or legacy identity cannot produce the production `HelperRuntime` identity. No changes to Package 1 bytes or Swift purpose/signing contracts.

## Dependency DAG and Ownership

`T0 baseline evidence -> T1 v3 deployment commitment contract (single serialized contract owner) -> T2 fixed-root trust propagation -> T3 macOS identity/runtime enforcement -> T4 deterministic synthetic regressions -> T5 integrated R264/R265 regression and Swift baseline -> T6 independent review -> signed Stage A candidate and receipt`.

All Stage A contract and implementation files share the trust/identity boundary; assign one serialized writer to T1–T3. Tests may be prepared only after the field contract is frozen and must not overlap files. No independent parallel task is currently justified. Independent Architect review starts only on the immutable integrated candidate. R268 itself grants no Stage A write authority; the plan must be approved and a scoped directive received before this DAG can start.

## Tasks

### Task 0: Freeze observed baselines and scope

**Files:** No repository file changes in this task.

- [ ] Record the exact Stage A base SHA/tree and confirm the Architect-issued path allowlist before implementation.
- [ ] Run the existing native helper baseline with an isolated scratch directory: `xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r268-swift-baseline`; require seven tests, zero failures/skips, and do not invoke `sign` or `enroll`.
- [ ] Record current focused Python selection and exact pinned interpreter/environment provenance from the R264 receipt before changing code; do not substitute system Python.

### Task 1: Add the closed operational deployment commitment

**Files:** `src/vip_fvs/pilot_trust_config.py`; `tests/vip_fvs/unit/test_pilot_trust_config.py`.

**Produces:** `vip_fvs.operational_trust_config.v3` and immutable parsed deployment identity; existing `load_pinned_operational_trust_config() -> VerifiedOperationalTrustConfig` remains a no-argument fixed-path loader.

- [ ] Add a positive RED test for a canonical v3 fixture asserting it yields every exact typed deployment pin; add refusal tests for missing/extra fields, malformed digest/path/profile/entitlements/options, caller-changed bytes against the separate digest, and an attempt to treat the parsed fixture as a loader-issued operational trust object.
- [ ] Run the positive v3 contract test against the current parser and record its unsupported-schema refusal as behavioral RED; do not use an absent symbol/import failure as RED. Record pre-existing refusal tests separately from the new unmet positive predicate.
- [ ] Implement v3 parsing with exact field allowlists and existing root-owned `CONFIG_PATH` / `APPROVED_DIGEST_PATH` checks; preserve v1/v2 fixtures and classifications unchanged.
- [ ] Assert sealed verified config carries the exact profile, leaf certificate digest, Team ID, bundle, fixed path, executable digest, empty entitlement set and exact `CS_REQUIRE_LV`/`CS_RUNTIME` flags, and that config bytes cannot self-authorize their own digest.
- [ ] Run `pytest tests/vip_fvs/unit/test_pilot_trust_config.py -q`; require existing compatibility tests and new v3 acceptance/refusal tests to pass.

### Task 2: Propagate pinned identity into ordinary V2 trust snapshots

**Files:** `src/vip_fvs/local_v2_authority.py`; `tests/vip_fvs/unit/test_local_v2_authority.py`.

**Consumes:** Task 1 sealed verified deployment identity. **Produces:** loader-created `LocalV2TrustSnapshot` whose `TrustStore` verifier uses that identity, without public identity injection arguments.

- [ ] Add RED tests proving ordinary V2 cannot substitute helper identity through trust config, startup config, expected issuer/fingerprint, or TEST_ONLY fixtures; add a positive model-free loader test that the pinned v3 deployment identity reaches `HelperRuntime` exactly.
- [ ] Implement fixed-loader propagation without changing existing snapshot seal semantics, project key/status verification, purpose handling, or `_ordinary_v2_build_helper_budget` lifetime.
- [ ] Verify legacy operational helper configs fail before any helper runner call, while historical and explicit TEST_ONLY verification seams retain their existing nonqualifying behavior.
- [ ] Run `pytest tests/vip_fvs/unit/test_local_v2_authority.py -q`; assert BUILD helper timeout remains clipped to the remaining deadline and unchanged outside BUILD context.

### Task 3: Enforce signer class and exact artifact identity before launch

**Files:** `src/vip_fvs/source_authority/macos_identity.py`, `src/vip_fvs/source_authority/macos_runtime.py`, `src/vip_fvs/source_authority/macos.py`; `tests/vip_fvs/unit/test_source_authority_macos_adapter.py`.

**Consumes:** Task 1 verified deployment identity and Task 2 verifier construction. **Produces:** existing `resolve_helper(runtime) -> Path` and `MacOSSignatureVerifier` fail-closed behavior backed by all required pins.

- [ ] Add RED cases for wrong signer profile, leaf fingerprint, Team ID, bundle ID, fixed path, final executable digest, expired certificate, unexpected entitlement, `get-task-allow=true`, missing identity and broad Apple-chain-only substitution. Assert each fails before runner execution.
- [ ] Add a behavioral regression showing the checked resolved executable bytes/path are the same object subsequently passed to the runner; preserve protected path and ACL ordering.
- [ ] Implement Apple Development-specific Security.framework requirement and pin checks; require expiry-aware validity, then inspect the leaf certificate, final executable digest, entitlements and `CS_REQUIRE_LV`/`CS_RUNTIME` flags. Keep Developer ID explicit/historical profile behavior separate. Production identity checking must not accept injected checker/factory seams.
- [ ] Preserve request bytes, message size limits, helper protocol, error mapping, 10-second default timeout, and BUILD deadline clipping.
- [ ] Run `pytest tests/vip_fvs/unit/test_source_authority_macos_adapter.py -q`; require all identity refusals before helper invocation and existing exact-message/signature behavior unchanged.

### Task 4: Integrated compatibility and scope regression

**Files:** Existing tests only; no additional implementation paths.

- [ ] Run the focused trust/authority/adapter sets: `pytest tests/vip_fvs/unit/test_pilot_trust_config.py tests/vip_fvs/unit/test_local_v2_authority.py tests/vip_fvs/unit/test_source_authority_macos_adapter.py -q`.
- [ ] Run `pytest tests/vip_fvs/unit/test_source_authority_contracts.py tests/vip_fvs/unit/test_ordinary_v2_build_authority.py tests/vip_fvs/unit/test_ordinary_v2_build.py tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py tests/vip_fvs/unit/test_ordinary_v2_admission.py tests/vip_fvs/unit/test_local_v2_session.py -q` using the exact offline pinned interpreter/environment recorded at Task 0.
- [ ] Re-run `xcrun swift test --package-path native/source-authority --scratch-path /tmp/vip-r268-swift-final`; require seven tests, no signing/enrollment operations, and no Swift source change.
- [ ] Record exact commands, interpreter/tool versions, environment, exit statuses and selection counts. If any named path is absent or deselected, report it as NOT_OBSERVED/BLOCKED and do not claim it passed.

### Task 5: Review, candidate and receipt

**Files:** The authorized Stage A implementation/test paths plus the existing R268/R266 sole receipt path only if an Architect-issued Stage A scope explicitly grants it.

- [ ] Create a signed substantive candidate on the existing execution branch after the path and secret checks; use ordinary fast-forward publication only after direct remote-ref verification.
- [ ] Request independent review of that exact immutable candidate, focused on trust-source independence, closed schema compatibility, cert-class enforcement, verified-artifact launch identity, test-only refusal, canonical payload preservation and deadline behavior.
- [ ] Apply receiving-code-review/systematic-debugging only to justified findings inside the later exact writable scope; any material correction gets a new candidate and affected regressions rerun.
- [ ] Publish a consolidated Stage A receipt only at an explicitly authorized existing receipt path; include exact commit/tree, changed paths, test evidence and limitations. State clearly that real Security.framework certificate validation, actual helper signing/installation and Owner-key enrollment remain unobserved and unauthorized.

## Verification and Acceptance Conditions

- Every required certificate, helper, entitlement and signing-option pin is independently rooted in the fixed protected v3 trust config plus its separately protected digest; caller-provided content alone never controls expected identity.
- Ordinary V2 source-rights, BUILD, output-attestation and serving consumers obtain the same deployment identity contract; TEST_ONLY and historical paths remain nonqualifying and do not bypass production checks.
- Wrong/missing/legacy/substituted pins, unsupported profiles, altered helper bytes, bad entitlements, debugger-enabled helper, unsafe path/ACL and invalid signature all refuse before process invocation.
- Exact Package 1 signing bytes, purpose split, human confirmation, Secure Enclave design, protected helper deadline, existing R264 evidence/admission semantics, and seven Swift baseline tests remain unchanged.
- The Stage A result is only deterministic model-free implementation evidence. No result is described as real certificate-class verification, deployment readiness, authority activation or pilot authorization.
- Independent review is against the exact signed immutable candidate. No canonical-main integration or Gate promotion.

## Explicit Subsequent Boundaries

- **Stage B, not authorized by this plan:** Yusuf separately approves real helper signing, root-protected installation, actual macOS Security.framework certificate-class/fingerprint/entitlement/flag verification, and non-signing helper launch. Evidence must pin the final signed executable and approved certificate. No project-key signing or enrollment.
- **Stage C, not authorized by this plan:** Yusuf personally enrolls/selects the Secure Enclave project key, reviews its fingerprint and trust configuration, and separately authorizes any source-rights, BUILD, output-attestation or SERVE proof. No such activity is implied by Stage A or B.
- Keep single-owner authority explicit; Architect review is technical independence, not a claim of independent third-party governance.

## Plan Self-Review

- **Spec coverage:** explicit profile and pins (Tasks 1–3); independent fixed trust root and four consumer roles (Task 2); Security.framework identity, path and final executable lifecycle (Task 3); legacy/TEST_ONLY/historical compatibility and exact proof-contract preservation (Tasks 1–4); deterministic RED/GREEN and offline focused regression (Tasks 1–4); review/publication/receipt (Task 5); Stage B/C held boundaries (above).
- **Step scan:** each checkbox names one test, implementation action, command or durable review/publication result; no open-ended “handle edge cases” task remains.
- **Type/interface consistency:** the sealed `VerifiedOperationalTrustConfig` remains the fixed-loader product; its closed v3 helper projection feeds `HelperIdentity`, which flows through `HelperRuntime` into the existing `MacOSSignatureVerifier` used by both trust loaders.
- **Review focus coverage:** caller substitution (Tasks 1–2), legacy/TEST_ONLY (Tasks 1–2), wrong signer/leaf (Task 3), altered executable/entitlements/debugger (Task 3), verified-path launch (Task 3).
- **Proportion:** six sequential tasks cover one shared trust/identity surface; independent parallel implementation is not justified. No general PKI or speculative Stage B/C infrastructure is planned.
