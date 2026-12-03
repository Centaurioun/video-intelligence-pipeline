# VIP-07 P3–P4 Visual Library and Native Readiness Implementation Plan

> Execute only from an admitted successor and under a package-specific grant. Synthetic qualification does not grant native launch or source-media access.

**Goal:** Let a person inspect attributable retrieval candidates in the dedicated visual library while binding storage, runtime, authority and operator identity to the process serving each request.

**Architecture:** Reuse accepted desktop workspace, bridge, collection, preview catalog/cache and playback policies. Add only startup-bound configuration and qualification needed to safely connect the library to the admitted shared core. Keep manifest browsing useful when AI search is unavailable. Keep VIP06-PROBLEM-W06-A-001 OPEN until its bounded evidence and authority requirements are met.

**Tech Stack:** Python VIP FVS bridge/workspace/preview services, existing SwiftUI macOS app, existing subprocess boundary, pytest and Swift package tests, authorized local sources only.

**Spec:** Approved VIP-07 design §§6–7 and §11.

## Global Constraints

- P3 requires P2 contracts; process/storage/operator controls from P4 are hard dependencies where this route relies on native state.
- No native app launch under current authority. Future launch requires a specific grant.
- Do not invent PID-bound CUA capability. Prove supported process/operator identity before claiming native attribution.
- Config resolves and validates at startup; no per-request store/runtime/config substitution.
- No protected archive access or real source playback without specific source authority.
- Semantic time is distinct from source-native PTS/timebase; missing evidence stays unavailable.

## Review Focus

- Missing/malformed/changed collections path cannot fall back to ambient host default: test refusal before effect.
- Different bridge processes cannot silently share mutable runtime/model state: test process-scoped synthetic stores.
- Preview failure or malformed optional metadata does not remove valid library entries.
- Unverified occurrence identity blocks playback but does not hide the source/index record.
- Native operator identity cannot be inferred from process ID alone; actual qualification remains gated and W06 open.

## Verified Reuse and Ownership

Accepted candidate paths at 8fcae9665f34b6952899a730fd8c4567516f1f2a:

- Python: src/vip_fvs/bridge.py, desktop_workspace.py, collections.py, discovery_service.py, preview_catalog.py, preview_cache.py, local_preview.py, source_playback_policy.py, trusted_discovery_context.py.
- Native app: apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift and LibraryWorkspaceViews.swift; tests under apps/macos/VIPDesktop/Tests/VIPDesktopTests.
- Tests: tests/vip_fvs/unit/test_bridge.py, test_desktop_workspace.py, test_collections.py, test_preview_cache.py, test_source_playback_policy.py, test_trusted_discovery_context.py, tests/vip_fvs/integration/test_bridge_discovery.py.

P3 exclusively owns library/playback wiring. P4 owns process/startup/store/authority admission and qualification evidence. Assign exactly one writer to bridge configuration and one to the native call surface; do not run concurrent writers where these contracts change together.

## P4 Tasks

### Task 1: Bind explicit configuration at process startup

Define supported launcher/subprocess config for collection store, runtime profile, authorization context and immutable config identity. Missing, malformed or contradictory settings fail before reads/writes. Remove ambient default-store behavior on this product path.

**Planned tests:** extend test_bridge.py, test_collections.py and integration test_bridge_discovery.py for missing/malformed/contradictory/changed startup settings, no writes and no host-default use.

### Task 2: Isolate process runtime and data paths

Record process/run identity and config fingerprint. Synthetic and real states do not share mutable model/index state. Restart creates a new run identity and invalidates ephemeral references without destroying durable records.

**Planned tests:** bridge restart with temporary stores; stale reference refuses while durable source entries remain.

### Task 3: Bind operator authority to supported native control

Identify from current native APIs the supported operator/session signal and trusted authority path. Preserve NOT_OBSERVED if no reliable process-bound signal exists. Caller-supplied PID or simulated identity is not native proof.

**Qualification:** source review and synthetic tests may run before launch. Actual launch and operator action require a later grant and evidence capture. Keep W06 OPEN if attribution remains unresolved.

### Task 4: Native evidence and stop rule

When separately authorized, capture startup config fingerprint, process identity, store path identity, runtime selection, operator identity evidence, and allow/refusal decisions. Stop after one bounded attempt if attribution is ambiguous; no repetitive launch attempts without a materially changed supported mechanism.

## P3 Tasks

### Task 5: Render evidence-complete result rows

Expose source revision, occurrence identity state, index evidence, preview/playback availability and typed temporal evidence. Label semantic time approximate; exact claims require source-native PTS/timebase. Missing evidence is explicit.

**Planned tests:** test_desktop_workspace.py and test_source_playback_policy.py for point/interval/unavailable, uncertain source and mismatched identity.

### Task 6: Preserve listing under partial failure

Manifest browsing remains independent from search/preview success. Preview errors/malformed optional metadata keep entries visible and show unavailable state. Playback remains gated by identity and source authority.

**Planned tests:** test_preview_cache.py, test_bridge_discovery.py and SwiftUI tests for visible error/refusal state, synthetic fixtures only.

### Task 7: Wire existing shared results to the library

Use P2 evidence contracts and existing bridge API, not a second search implementation. Verify underlying evidence through trusted parity mapping; do not expose private mappings as identity proof.

**Planned tests:** synthetic bridge discovery with same underlying evidence but differing opaque refs; mismatched source/revision refuses playback while retaining row.

### Task 8: Review and qualification

Independent feature review binds to exact candidate SHA. Report implementation, synthetic qualification, native qualification, authority-blocked and NOT_OBSERVED separately.

## Planned Verification Commands

After grant and exact successor checkout, run the synthetic Python gate from repository root: PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_desktop_workspace.py tests/vip_fvs/unit/test_collections.py tests/vip_fvs/unit/test_preview_cache.py tests/vip_fvs/unit/test_source_playback_policy.py tests/vip_fvs/unit/test_trusted_discovery_context.py tests/vip_fvs/integration/test_bridge_discovery.py. Run the package tests with swift test --package-path apps/macos/VIPDesktop only when the grant permits and the native build environment is available. These commands are planned verification only; neither grants app launch nor source access.

## Acceptance

- Library resolves source/revision identity, evidence/preview availability and typed time evidence.
- Invalid startup store/runtime/authority config fails before effect and cannot use ambient defaults.
- Preview failure does not hide a valid row; playback remains gated by identity and authority.
- Synthetic checks do not upgrade native qualification.
- W06 stays OPEN until specific startup storage, runtime isolation and process-bound operator evidence is accepted under separate authority.

**Not executed:** No desktop launch, native operator action, source playback or test was run while drafting.
